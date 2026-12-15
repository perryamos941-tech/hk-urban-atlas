"""Conservative state transitions and bounded archive replay. Never publish release text."""
import re,datetime as dt,subprocess,json,urllib.parse,concurrent.futures
root='https://app.data.gov.hk/v1/historical-archive/'
rss='http://www.info.gov.hk/gia/rss/general_zh.xml'
def get(method,**params):
 url=root+method+'?'+urllib.parse.urlencode(dict(url=rss,**params))
 return subprocess.check_output(['curl','--proto','=https','--proto-redir','=https','--retry','1','--retry-max-time','25','-fsSL','--max-time','20','--max-filesize','5000000',url],stderr=subprocess.DEVNULL)
def recover(s,live,day,parse,fetch=get):
 today=dt.date.fromisoformat(day)
 prior=s.get('through','')
 prev=s.get('window',[])
 gap=prior and (live[0][0]>prior or prev and not set(prev).intersection(i[1] for i in live))
 if gap:s['gap']=prior[:10]
 s['window']=[i[1] for i in live]
 if s.get('audit')==day and not gap and not s.get('missing'):return live
 n=30 if today.weekday()==6 or gap or s.get('missing') else 7
 start=max(today-dt.timedelta(days=n),dt.date.fromisoformat(s['baseline']))
 if start>=today:return live
 cache=s.setdefault('archives',{})
 want={(start+dt.timedelta(days=i)).strftime('%Y%m%d')for i in range((today-start).days)}
 try:
  versions=json.loads(fetch('list-file-versions',start=min(want),end=max(want)))['timestamps']
  stamps=sorted({v for v in versions if re.fullmatch(r'\d{8}-\d{4}',v)and v[:8] in want and v not in cache})
  def read(v):
   try:
    a=parse(fetch('get-file',time=v))
    if abs((dt.date.fromisoformat(a[-1][0][:10])-dt.datetime.strptime(v[:8],'%Y%m%d').date()).days)>4:return []
    return a
   except Exception:return []
  rows=[]
  with concurrent.futures.ThreadPoolExecutor(3)as pool:
   for stamp,a in zip(stamps,pool.map(read,stamps)):
    if not a:continue
    cache[stamp]=[a[0][0],a[-1][0],len(a)]
    rows.extend(a)
  s['audit']=day
  s['archives']={k:v for k,v in cache.items() if k[:8]>=(today-dt.timedelta(days=31)).strftime('%Y%m%d')}
  s['missing']=sorted((want-{v[:8]for v in cache})|{d for d in s.get('missing',[]) if d<min(want)})[-31:]
  if s['missing']:print('::warning::Rail archive dates missing',s['missing'])
  print('Archive replay',len(rows),'items')
  return sorted({a[1]:a for a in rows+live}.values())
 except Exception:
  print('::warning::Archive offline, retaining live RSS and retrying')
  s['missing']=sorted(want-{v[:8]for v in cache}) or s.get('missing',[])
  return live
def event(title,body,row,normalize):
 names={normalize(x) for x in [row['name']]+row['aliases'] if len(x)>=3}
 name=next((n for n in sorted(names,key=len,reverse=True) if title.startswith(n)),None)
 if not name:return ('相關公報',None,None)
 t=re.sub('附圖|附短片|附影片|及短片','',title[len(name):]).strip('：')
 if re.search('接駁|巴士|車站上蓋|配套|演習|試車|前期|典禮|道路|取消|否認|謠言|更正|不實|尚未|暫停|測試|服務調整|局部|部分|首期|首段|分段|首階段|第一期|分階段',t):
  return '相關公報',None,None
 conflict=re.search('部分路段|分階段通車|局部通車|分段通車|未有通車|尚未通車|取消通車|未投入服務|暫緩通車|首段通車|並未通車|並非今日|否認|通車消息不實',body)
 if re.fullmatch('(?:全線)?(?:(?:今日|今天|昨日|已於今日|已經|現已|已)(?:正式)?|正式)(?:通車|開通|投入服務)',t):
  # A major transition requires explicit confirmation of the same subject in the RSS text.
  confirmed=any(re.search(re.escape(n)+'(?:全線)?(?:(?:今日|今天|昨日|現已|已於今日|已經|已)(?:正式)?|正式)(?:通車|開通|投入服務)(?!典禮|前|日期|目標|時間|儀式|安排)',clause) and not re.search('預計|預期|擬於|將於|計劃|可能|有望|明年|明日|不會|未能|未曾|接駁|暫緩|尚未|推遲|延期|否認|取消|待定|如能|有關.{0,15}消息',clause) for clause in re.split('[。！？；\\n]',body) for n in names)
  return ('正式投入服務','open',None) if confirmed and not conflict else ('通車消息待核',None,None)
 if re.fullmatch('(?:工程)?(?:今日|現已|已經|正式)(?:正式)?(?:動工|展開建造工程)',t) and not re.search('尚未動工|暫緩動工',body):return '工程動工','build',None
 if re.fullmatch('(?:香港段)?鐵路方案(?:獲授權進行|獲批准)',t):return '方案獲授權','approved',None
 if re.search('延遲|延期|推遲|押後|修訂時間表|提前|提早',t):
  m=re.fullmatch('(?:工程)?(?:將|預計)?(?:延遲|延期|推遲|押後|提前|提早)至(20[2-9]\\d)年(?:底|初|或之前|起)?(?:正式)?(?:通車|開通|投入服務)',t)
  return ('改期',None,int(m[1])) if m and not conflict else ('時間表待核',None,None)
 for word,label in [('刊憲','方案刊憲'),('招標','招標消息'),('研究','研究消息')]:
  if word in t:return label,None,None
 return '相關公報',None,None
