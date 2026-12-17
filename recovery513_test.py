"""No network. Validate real migration, bounded schedules, error handling and privacy."""
import contextlib
from copy import deepcopy
from datetime import datetime,timedelta
from io import StringIO
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

import recovery513 as r
import refresh513 as flow

def rejected(fn):
    try: fn()
    except (ValueError,AssertionError,KeyError): return
    raise AssertionError('unsafe input accepted')

def main():
    t=datetime(2026,12,17,16,0,tzinfo=r.HK)
    state={k:dict(ok=r.stamp(t),checked=r.stamp(t),failures=0,retries=0,next='',reason='',day='',status='ok') for k in r.ALL}
    assert not r.due(r.validate(state),t)
    assert flow.mode('push','')=='release'
    assert {flow.mode('schedule',v) for v in flow.SCHEDULES}=={'daily','evening','roads','rail','retry'}
    yaml=Path('.github/workflows/pages.yml').read_text()
    assert all('cron: '+repr(v) in yaml for v in flow.SCHEDULES)
    assert r.linked({'ho','consent_cancel'})==r.SALES|{'ho','los'}
    output=StringIO()
    with patch.object(r,'now',return_value=t), patch.object(r.random,'randint',return_value=0), contextlib.redirect_stdout(output):
        r.start()
        url='https://portal.csdi.gov.hk/test?PRIVATE_CANARY'
        def read():return r.fetch(url,'cnp','page')
        with patch.object(r,'request',side_effect=[(28,0,b'',0),(0,200,b'{"count":2}',0)]),patch.object(r.time,'sleep'):
            assert read() and len(r.events['cnp'])==2
        with patch.object(r,'request',return_value=(0,429,b'PRIVATE_CANARY',4000)) as call:
            rejected(read);rejected(read)
            assert call.call_count==1
        assert r.retry_after(b'HTTP/1.1 429\r\nRetry-After: 61\r\n',t)==61
        assert r.retry_after(b'Retry-After: Thu, 17 Dec 2026 08:02:00 GMT',t)==120
        for code,content,why in [(504,b'','gateway'),(403,b'','http'),(200,b'<html>','response'),
                                 (200,b'{}','response'),(200,b'{','response'),(200,b'{"error":{"code":503}}','service')]:
            assert r.classify(0,code,content,'json')==why
        r.note('cnp',r.FetchError('timeout'))
        r.note('lease',KeyError('PRIVATE_CANARY'))
        r.note('exchange',r.FetchError('rate_limit',4000))
        s=r.finish(state,set())
        assert r.due(s,t+timedelta(minutes=29))==set() and not s['lease']['next']
        assert r.due(s,t+timedelta(minutes=30))=={'cnp'}
        assert r.due(s,t+timedelta(seconds=4000))=={'cnp','exchange'}
        before=deepcopy(s['ha'])
        for n in (1,2):
            when=t+timedelta(minutes=30 if n==1 else 150)
            r.start()
            with patch.object(r,'now',return_value=when):
                r.note('cnp',r.FetchError('gateway'))
            s=r.finish(s,{'cnp'})
            assert s['cnp']['ok']==state['cnp']['ok'] and s['cnp']['retries']==n
            if n==1:
                assert s['cnp']['next']==r.stamp(t+timedelta(minutes=150))
        assert not s['cnp']['next'] and s['ha']==before
        r.start()
        with patch.object(r,'now',return_value=t+timedelta(hours=4)):
            r.note('cnp')
        s=r.finish(s,set())
        assert s['cnp']['status']=='ok' and not s['cnp']['failures'] and not s['cnp']['next']
        with tempfile.TemporaryDirectory() as tmp,patch.object(r,'DB',Path(tmp)/'q.json'):
            r.save(s)
            assert r.read_state()==s and 'PRIVATE_CANARY' not in r.DB.read_text()
            assert r.publish()['sources']['cnp']['ok']==s['cnp']['ok']
            bad=deepcopy(s);bad['land_sale']['reason']='example'
            rejected(lambda:r.save(bad))
            assert r.read_state()==s
        r.start()
        r.note('cnp',r.FetchError('rate_limit',86400))
        delayed=r.finish(state,{'cnp'})
        assert delayed['cnp']['next']==r.stamp(t+timedelta(days=1))
        assert not r.due(delayed,t+timedelta(hours=12))
        r.start();r.note('ho')
        rejected(lambda:r.finish(state,set()))
    assert 'PRIVATE_CANARY' not in output.getvalue()
    print('PASS timeout, 429, 504, malformed, no private details, 30/120 min, cap, dependency groups and recovery')
    if Path('site/projects.json').is_file() and Path('observations.json').is_file():
        raw=r.seed(r.now())
        assert set(r.validate(raw))==r.ALL
        assert r.due(raw,r.now())=={k for k,v in raw.items() if v['status']=='fallback'}
        print('PASS actual snapshot migration',sorted(r.due(raw,r.now())))

if __name__=='__main__': main()
