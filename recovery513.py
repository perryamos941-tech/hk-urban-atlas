"""One bounded HTTP reader and a validated retry queue. Never log payloads or URLs."""
import json
import os
import random
import re
import subprocess
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit

HK = timezone(timedelta(hours=8))
DB = Path('recovery513.json')
PROJECTS = set('bd ce de ha ho los noise north plan rd walk water work'.split())
SALES = set('res_pending res_grant res_exit consent_cancel'.split())
LAND = SALES | {'land_sale', 'land_notice'}
EXTRA = {'lease', 'exchange', 'slope'}
ENV = {'cnp', 'eia'}
ROAD = {'permits', 'closures'}
ALL = PROJECTS | LAND | EXTRA | ENV | ROAD
LINKS = [SALES, {'ho', 'los'}, {'work', 'plan'}]
TRANSIENT = {'timeout', 'network', 'gateway', 'budget', 'rate_limit', 'response', 'service', 'unknown'}
REASONS = TRANSIENT | {'schema', 'http', 'validation', 'partial'}
LOCK = threading.Lock()
SLOTS = threading.BoundedSemaphore(3)
events, results, cooldown = {}, {}, {}
deadline = None
MAX_RECOVERIES = 2

def now():
    return datetime.now(HK).replace(microsecond=0)

def stamp(d):
    return d.astimezone(HK).isoformat(timespec='seconds')

def reason(exc):
    if exc is None:
        return ''
    if isinstance(exc, FetchError):
        return exc.reason
    if isinstance(exc, (json.JSONDecodeError, UnicodeError)):
        return 'response'
    if isinstance(exc, (KeyError, TypeError, IndexError)) or 'schema' in str(exc).lower() or 'field drift' in str(exc):
        return 'schema'
    if isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)):
        return 'timeout'
    if isinstance(exc, subprocess.CalledProcessError):
        return 'timeout' if exc.returncode == 28 else 'network'
    if re.search(r'partial|incomplete|count drop|missing layer', str(exc), re.I):
        return 'partial'
    return 'validation'

class FetchError(ValueError):
    def __init__(self, why, delay=0):
        self.reason = why if why in REASONS else 'unknown'
        self.delay = delay
        super().__init__(self.reason)

def retry_after(headers, when):
    found = re.findall(rb'(?im)^retry-after:\s*([^\r\n]+)', headers)
    if not found:
        return 0
    value = found[-1].strip().decode('ascii','ignore')
    try:
        delay = int(value) if value.isdecimal() else (parsedate_to_datetime(value)-when).total_seconds()
        return int(min(max(0,delay), 86400*365))
    except (OverflowError, ValueError, TypeError):
        return 0

def request(url, timeout, limit):
    with tempfile.TemporaryDirectory() as temp:
        raw, hdr = Path(temp)/'body', Path(temp)/'headers'
        args = ['curl','--disable','--proto','=https','-s','--compressed','--connect-timeout',
                str(min(10,timeout)), '--max-time', str(timeout), '--max-filesize',str(limit),
                '-D',str(hdr),'-o',str(raw),'-w','%{http_code}']
        if urlsplit(url).hostname == 'www.td.gov.hk':
            args += ['-L','--proto-redir','=https','--max-redirs','3']
        try:
            resp = subprocess.run(args+[url], capture_output=True, timeout=timeout+4)
        except subprocess.TimeoutExpired:
            return 28,0,b'',0
        status = int(resp.stdout) if resp.stdout.isdigit() else 0
        wait = retry_after(hdr.read_bytes(),now()) if hdr.exists() else 0
        if raw.exists() and raw.stat().st_size > limit:
            return 63,status,b'',wait
        return resp.returncode,status,raw.read_bytes() if raw.exists() else b'',wait

def classify(code, status, body, fmt):
    if status == 429:
        return 'rate_limit'
    if 500 <= status < 600:
        return 'gateway'
    if code == 28:
        return 'timeout'
    if code:
        return 'network' if code in (5,6,7,16,18,35,52,55,56,92) else 'validation'
    if status != 200:
        return 'http'
    if not body.strip() or body.lstrip()[:15].lower().startswith((b'<!doctype html', b'<html')):
        return 'response'
    if fmt=='json':
        try:
            obj=json.loads(body)
        except (ValueError, UnicodeError):
            return 'response'
        if not isinstance(obj,(dict,list)) or obj=={}:
            return 'response'
        if isinstance(obj,dict) and 'error' in obj:
            num=str(obj['error'].get('code','')) if isinstance(obj['error'],dict) else ''
            if num=='429':
                return 'rate_limit'
            return 'http' if num.startswith('4') else 'service'
    if fmt=='csv' and body.lstrip().startswith((b'<',b'{')):
        return 'response'
    return ''

def fetch(url, source, stage, timeout=40, limit=20000000, fmt='json'):
    parts=urlsplit(url)
    if source not in ALL or not re.fullmatch('[A-Za-z0-9_-]{1,24}',stage):
        raise ValueError('unregistered source or stage')
    if parts.scheme!='https' or parts.hostname not in ('portal.csdi.gov.hk','www.archsd.gov.hk','www.td.gov.hk'):
        raise ValueError('unexpected endpoint')
    for attempt in (1,2):
        with SLOTS:
            with LOCK:
                paused = cooldown.get(parts.hostname)
            if paused and paused>now():
                raise FetchError('rate_limit', int((paused-now()).total_seconds())+1)
            budget = int(deadline-time.monotonic()) if deadline else timeout
            if budget<2:
                raise FetchError('budget')
            start=time.monotonic()
            code,status,raw,delay = request(url,min(budget,timeout),limit)
            why=classify(code,status,raw,fmt)
            msg=dict(stage=stage,tryNo=attempt,http=status,curl=code,ms=round((time.monotonic()-start)*1000),
                     bytes=len(raw),reason=why,at=stamp(now()))
            with LOCK:
                events.setdefault(source,[]).append(msg)
                if why=='rate_limit' or (why=='gateway' and delay):
                    cooldown[parts.hostname]=max(cooldown.get(parts.hostname,now()),now()+timedelta(seconds=delay or 60))
            print('feed',source,json.dumps(msg,separators=(',',':')),flush=True)
        if not why:
            return raw
        if attempt==2 or why not in TRANSIENT or why=='rate_limit' or delay:
            raise FetchError(why,delay)
        time.sleep(random.uniform(1.0,3.0))
    raise AssertionError('attempts')

def note(source, exc=None):
    if source not in ALL:
        raise ValueError('unknown feed')
    why=reason(exc)
    # Safe, conventional column identifiers only. Never dump exception text.
    field=''
    if isinstance(exc,KeyError) and exc.args:
        key=str(exc.args[0])
        if key in ('count','features','properties','objectIds','fields','geometry','type','coordinates','rows','items','maxRecordCount') or key in ('OBJECTID','NAME_TC','ADDRESS_TC','PERMIT_NO','VALIDITY','PERMIT_TYPE_CHIN','ISSUE_ON','PLAN_ID','SEARCH01_TC','NSEARCH01_TC','BD_TYPE','PROJECT_TITLE_TC'):
            field=key
    when=now()
    hold=getattr(exc,'delay',0) if isinstance(exc,FetchError) else 0
    with LOCK:
        results[source]=(when,why,hold,field)
    print('source',source,stamp(when),why or 'ok',field,flush=True)

def loaded(p):
    return json.loads(Path(p).read_bytes())

def seed(when):
    # Migrate failed sources without inventing sub-day source timestamps.
    state={}
    def remember(k,good,checked,failed):
        state[k]=dict(ok=good,checked=checked,status='fallback' if failed else 'ok',
                      failures=int(failed),reason='unknown' if failed else '',
                      next=stamp(when) if failed else '',day='',retries=0)
    for k,v in loaded('site/projects.json')['meta']['sources'].items():
        remember(k,v['ok'],v['check'],v['status']=='fallback')
    for k,v in loaded('extra511.json')['sources'].items():
        remember(k,v['ok'],v['checked'],v['status']=='fallback')
    for v in loaded('observations.json').values():
        for k in v['counts']:
            remember(k,v['checked'],v.get('fallback') or v['checked'],bool(v.get('fallback')))
    for k in ENV:
        v=loaded('environment/'+k+'.json')
        remember(k,v['ok'],v['checked'],v['status']=='fallback')
    for k,f in [('permits','excavations.json'),('closures','closures.json')]:
        t=loaded(f)['checked']
        remember(k,t,t,False)
    return state

def validate(s):
    if set(s)!=ALL:
        raise ValueError('source set changed')
    for k,r in s.items():
        if set(r)!=set('ok checked next status failures reason day retries'.split()):
            raise ValueError('unexpected recovery fields')
        if r['status'] not in ('ok','fallback') or r['reason'] not in REASONS|{''}:
            raise ValueError('recovery status')
        for key in ('ok','checked','next'):
            if key=='next' and not r[key]:
                continue
            if not re.fullmatch(r'\d{4}-\d\d-\d\d(?:T\d\d:\d\d(?::\d\d)?\+08:00)?',r[key]):
                raise ValueError('timestamp')
            datetime.fromisoformat(r[key])
        if (r['ok'][:10]>r['checked'][:10] or type(r['failures'])!=int or r['failures']<0
            or type(r['retries'])!=int or not 0<=r['retries']<=MAX_RECOVERIES
            or (r['day'] and not re.fullmatch(r'\d{4}-\d\d-\d\d',r['day']))
            or (bool(r['reason']) != (r['status']=='fallback'))
            or (r['status']=='ok' and (r['failures'] or r['next']))):
            raise ValueError('inconsistent recovery state')
    return s

def read_state():
    return validate(loaded(DB) if DB.exists() else seed(now()))

def publish():
    return {'sources':{k:{n:v for n,v in row.items() if n not in ('day','retries')}
                       for k,row in read_state().items()}}

def linked(keys):
    expanded=set(keys)
    for group in LINKS:
        if group & expanded:
            expanded |= group
    return expanded

def due(s, when):
    ready=set()
    for k,row in s.items():
        if row['status']!='fallback' or not row['next']:
            continue
        if datetime.fromisoformat(row['next'])>when:
            continue
        if row['day']==when.date().isoformat() and row['retries']>=MAX_RECOVERIES:
            continue
        ready.add(k)
    # Honour the latest cooldown among linked sources.
    for group in LINKS:
        if ready & group and not group <= ready:
            ready-=group
    return ready

def finish(s, retrying):
    fresh=dict(s)
    for k,(when,why,delay,field) in results.items():
        prev=s[k]
        day=when.date().isoformat()
        n=(prev['retries'] if day==prev['day'] else 0)+int(k in retrying)
        if n>MAX_RECOVERIES:
            raise ValueError('retry limit')
        fails=prev['failures']+1 if why else 0
        if stamp(when)<prev['checked']:
            raise ValueError('clock rollback')
        again=''
        if why in TRANSIENT and n<MAX_RECOVERIES:
            wait=max(delay,1800 if not n else 7200)
            again=stamp(when+timedelta(seconds=wait))
        fresh[k]=dict(ok=prev['ok'] if why else stamp(when),checked=stamp(when),
                      failures=fails,reason=why,next=again,day=day,retries=n,
                      status='fallback' if why else 'ok')
    for group in LINKS:
        if group.intersection(results):
            if not group<=set(results):
                raise ValueError('incomplete linked update')
            if len({fresh[k]['status'] for k in group})!=1:
                raise ValueError('non-atomic linked update')
            times=[fresh[k]['next'] for k in group]
            for k in group:
                fresh[k]['next']=max(times) if all(times) else ''
    return validate(fresh)

def save(s):
    data=json.dumps(validate(s),separators=(',',':'),sort_keys=True,allow_nan=False)
    path=DB.with_suffix('.tmp')
    path.write_text(data+'\n')
    path.replace(DB)

def start(seconds=540):
    global deadline
    results.clear()
    events.clear()
    cooldown.clear()
    deadline=time.monotonic()+seconds
