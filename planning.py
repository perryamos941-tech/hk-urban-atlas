"""Quarterly TPB open facts only. Never fetch planning GIS, attachments or personal fields."""
from pathlib import Path
from collections import defaultdict
import datetime as dt, json, hashlib, re, subprocess, unicodedata, xml.etree.ElementTree as ET
DB=Path('planning.json')
LINKS=Path('planning-bd.json')
LEGACY_16=('20212','20213')
class Unlisted(ValueError):
 """The catalogue was fetched and checked but does not list this quarter."""
import catalogue52 as catalog
CREDIT='資料來源及知識產權歸屬：香港特別行政區政府、城市規劃委員會、屋宇署及相關機構 · DATA.GOV.HK。用途及地區由本站推算。'
def require(ok,msg):
 if not ok:raise ValueError(msg)
def dump(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def save(p,v):
 t=p.with_suffix('.next');t.write_text(dump(v));t.replace(p)
def text(s):return ' '.join((s or '').split())
def norm(s):return re.sub('[^a-z0-9一-鿿]','',unicodedata.normalize('NFKC',s).lower())
def street(s):
 # A candidate is a building address, never a presumed project identity.
 s=re.sub(r'\s*\d\.\d\.\d/\(\d+\)$','',s).strip()
 m=re.fullmatch(r'(?:No[s]?\.?\s*)?(\d+[A-Z]?)\s+([A-Za-z .\x27-]+(?:Street|Road|Avenue|Lane|Path|Drive|Way|Terrace|Square|Place|Crescent|Rise|Close|Circuit|Walk|Boulevard|Parade|Hill))(?:,.*)?',s,re.I)
 return hashlib.sha256(norm(m[1]+m[2]).encode()).hexdigest()[:20] if m else ''
def decision(s):
 s=text(s).lower()
 if s in ('expired','lapsed','revoked','已失效','已撤銷','已屆滿'):return 'expired'
 if 'reject' in s or '拒絕' in s or s=='not agreed':return 'no'
 if 'partially' in s or '部分批給' in s:return 'partial'
 if 'temporary' in s or '臨時' in s:return 'temp'
 if 'deferred' in s or s=='延期':return 'wait'
 if 'with condition' in s or '有條件' in s:return 'cond'
 if s in ('approved','approved/agreed','agreed','批給許可/同意'):return 'yes'
 if '撤回' in s or 'withdraw' in s:return 'withdraw'
 if s in ('noted','not be considered','not to consider','not to be considered/no further action'):return 'check'
 raise ValueError('unrecognised decision')
def tags(s,sec):
 s=unicodedata.normalize('NFKC',s)
 # Section 12A descriptions often contain the old zoning. Only use proposed destination.
 if sec=='12A':s=re.split('改劃為|改劃作|改劃至',s)[-1]
 out=[k for k,p in [('安老','安老|護老|長者住宿'),('學校','學校|幼稚園|小學|中學'),('醫療','診所|醫院|醫療|醫務'),('福利','社會福利|社福|康復服務'),('商場','商場|購物中心'),('商舖','商店|零售|店舖'),('住宅','住宅|分層住|屋宇|洋房|公營房屋|公屋|居屋|住用發展'),('酒店','酒店|旅館'),('交通','停車場|運輸|鐵路|車站'),('倉儲','倉庫|貯物|貯存|物流'),('文康','康體|遊樂|休憩|運動場') ] if re.search(p,s)]
 for label,pattern in [('小型屋宇','小型屋宇|丁屋'),('分層／私人住宅','分層住宅|私人住宅')]:
  if re.search(pattern,s):out.append(label)
 return out or ['其他']
def iso(s):return dt.datetime.strptime(text(s).replace('.','/'),'%d/%m/%Y').date().isoformat()
def case(num,sec,z,en,use,date,status):
 k=re.sub(r'\s+','',num.upper());require(re.fullmatch('[AY]/[A-Z0-9/-]+',k),'bad id '+k)
 require(not re.search(r'[<>@]|\d{8}|https?://|PRIVATE_CANARY',z or en,re.I),'unsafe address')
 require(date and status and (z or en),'empty application')
 return [k,sec,date,decision(status),text(z or en),tags(use,sec),street(en or '')]
def apps(blob,q,excel=None,*,published_sections=False):
 r=ET.fromstring(blob);require(r.tag=='Planning_Applications','wrong feed');events=[]
 partial=published_sections and q in LEGACY_16
 for sec in ['16','12A','17']:
  # The legacy S16 supplement is not an approved XML observation.
  if partial and sec=='16':continue
  items=r.findall('S'+sec+'/Application')
  if excel is not None and sec=='16' and not items:
   import xlrd
   book=xlrd.open_workbook(file_contents=excel)
   sheet=book.sheet_by_name('s.16')
   for i in range(1,sheet.nrows):
    row=sheet.row_values(i)
    events.append(case(row[0],sec,row[4],row[5],row[2],xlrd.xldate_as_datetime(row[7],book.datemode).date().isoformat(),row[9]))
   continue
  require(len(r.findall('S'+sec))==1,'missing or repeated section')
  for i in items:
   f=i.findtext
   events.append(case(f('ApplicationNo'),sec,f('Address_Land_Lot_CHT'),f('Address_Land_Lot_ENG'),f('Applied_Use_Description_CHT')or f('Rezoning_Amendment_To_Restriction_CHT')or '',iso(f('Decision_Date')),f('Decision_ENG')or f('Decision')))
 require(bool(events) if partial else len(events)>=80 and any(r[1]=='16' for r in events),'short applications')
 for r in events:
  require(r[2][:4]==q[:4] and (int(r[2][5:7])-1)//3+1==int(q[-1]),'decision outside quarter '+q+' '+r[2])
 return sorted(events)
def plans(blob):
 root=ET.fromstring(blob);require(root.tag=='Statutory_Plans','plan feed')
 out=[]
 for sec in root:
  require(sec.tag in ('Draft_Statutory_Plans_Gazetted','Approved_Statutory_Plans_Gazetted'),'plan schema')
  for row in sec:
   no=text(row.findtext('Plan_No'));name=text(row.findtext('Plan_Name'))
   if name=='NIL' and not no:continue
   require(no and name,'missing plan')
   out.append([no,iso(row.findtext('Exhibition_Date')),int(sec.tag.startswith('Approved')),name.split()[-1]])
 require(out,'empty gazette')
 return sorted(out)
def group(db):
 groups=defaultdict(list)
 for q,events in sorted(db['apps'].items()):
  for k,s,d,v,a,t,b in events:groups[k].append([d,s,v,q,a,t,b])
 for v in groups.values():v.sort()
 return groups
def validate(db):
 require(db['credit']==CREDIT and len(db['apps'])>=30 and len(db['plans'])>=30,'incomplete baseline')
 groups=group(db)
 require(len(groups)>5400,'insufficient records')
 for source in ('apps','plans'):
  quarters=sorted(db[source])
  require(quarters[0]=='20191' and all(nextq(a)==b for a,b in zip(quarters,quarters[1:])),'quarter gap')
  require(all(db[source].values()),'empty quarter')
 require(all(rows[-1][5] for rows in groups.values()),'missing uses')
 return groups
def seed(folder):
 db={'credit':CREDIT,'apps':{},'plans':{},'checked':{},'issues':[]}
 for f in sorted(folder.glob('q?????')):
  q=f.name[1:];x=folder/('x'+q)
  db['apps'][q]=apps(f.read_bytes(),q,x.read_bytes() if x.exists() else None)
  db['plans'][q]=plans((folder/('plan'+q)).read_bytes())
 validate(db);save(DB,db)
 print(len(group(db)),sum(map(len,db['apps'].values())),sum(map(len,db['plans'].values())))
def pull(kind,q):
 return subprocess.check_output(['curl','--disable','--proto','=https','-fsS','--connect-timeout','6','--max-time','25','--retry','1','--max-filesize','8000000',catalog.endpoint(kind,q)],timeout=55)
def nextq(q):return str(int(q)+1 if q[-1]!='4'else int(q)+7)
def verified_quarter(kind,q,raw,prev,*,complete=False):
 # Replace a complete quarter only. Repeated outcomes on different dates
 # are distinct events. A changed outcome for the same hearing is a revision.
 if kind=='apps':
  rows=apps(raw,q,published_sections=not complete)
  if q in LEGACY_16 and complete:
   # Lower bounds come from the previously observed hearing sets. Do not
   # publish a token section returned by an incomplete endpoint.
   require(sum(r[1]=='16' for r in rows)>={'20212':260,'20213':303}[q],'short section 16')
  if q in LEGACY_16 and not complete:
   rows=sorted(rows+[x for x in prev if x[1]=='16'])
  require(all((x[1]=='12A')==x[0].startswith('Y/') for x in rows),'case and section mismatch')
  require(len({(x[0],x[2])for x in rows})==len(rows),'conflicting or duplicate hearing')
 else:
  rows=plans(raw)
  require(all(x[1][:4]==q[:4] and int(q[4])==(int(x[1][5:7])-1)//3+1 for x in rows),'wrong plan quarter')
  require(all(not re.search(r'[<>@]|https?://|PRIVATE_CANARY',x[0]+x[3],re.I)for x in rows),'unsafe plan')
 keys={tuple(x[:3])for x in rows}
 require(len(keys)==len(rows) and len(rows)>=len(prev),'duplicate or truncated quarter')
 require(all(tuple(x[:3])in keys for x in prev),'quarter lost data')
 return rows

def xml16_receipt(uid,rows):
 # Only the normalised XML rows are fingerprinted. No personal columns,
 # raw feed, address dictionary or geometry are copied into the receipt.
 part=sorted(r for r in rows if r[1]=='16')
 require(part and uid,'missing XML section or catalogue resource')
 return dict(resource=uid,count=len(part),sha256=hashlib.sha256(dump(part).encode()).hexdigest())

def verified16(db,ledger,q):
 proof=db.get('verified16',{}).get(q)
 if not proof or q not in LEGACY_16:return False
 try:return proof==xml16_receipt(ledger['apps'][q],db['apps'][q])
 except (ValueError,KeyError):return False

def public_gaps(issues,raw):
 # Only an explicit allow-list of codes is exposed. In particular, never
 # report the contents of an XML parser exception or unverified observations.
 gaps={}
 # A previous lookup cannot explain today's catalogue failure.
 reasons={} if 'catalogue' in issues else raw.get('quarterReasons',{})
 for key in sorted(issues):
  if key=='catalogue':
   gaps['catalogue']=dict(kind='catalogue',q='',reason='catalogue')
   continue
  if key.startswith('legacy16:') and key[9:] in LEGACY_16:
   gaps[key]=dict(kind='apps',q=key[9:],reason='section16')
   continue
  m=re.fullmatch('(withheld:)?(apps|plans)(20[0-9]{2}[1-4])',key)
  if not m:continue
  prefix,kind,q=m.groups()
  reason=reasons.get(kind+q)
  if reason not in ('unlisted','offline','validation'):reason='withheld' if prefix else 'pending'
  gaps[kind+q]=dict(kind=kind,q=q,reason=reason)
 return list(gaps.values())

def historical_checks(quarters,failed,day):
 # A scheduled run never replays the entire archive because of one outage.
 # Keep a rotating slot even while previously failed quarters are outstanding.
 if not quarters:return []
 n=day.toordinal()
 first=quarters[n%len(quarters)]
 retry=[q for q in quarters if q in failed and q!=first]
 return [first]+([retry[n%len(retry)]]if retry else [])

def sync(db,today,fetch,prior=None,*,ledger=None):
 import copy
 result=copy.deepcopy(db)
 issues={s for s in db.get('issues',[]) if re.fullmatch(r'(apps|plans)20[0-9]{2}[1-4]',s)}
 reasons=result.setdefault('quarterReasons',{})
 result['catalogueAttempt']=today.isoformat()
 last=str(today.year*10+(today.month-1)//3+1)
 for kind in ['apps','plans']:
  start=max(db[kind])
  def check(q):
   try:
    prev=(prior or db)[kind].get(q,[])
    raw=fetch(kind,q)
    legacy=kind=='apps' and q in LEGACY_16 and ledger is not None
    complete=False
    if legacy:
     # Recheck the authorised XML itself. Missing sections never promote
     # the old XLS supplement, even when the other two sections validate.
     whole=ET.fromstring(raw)
     complete=bool(whole.findall('S16/Application'))
     if not complete:require(not verified16(db,ledger,q),'previously verified section missing')
    rows=verified_quarter(kind,q,raw,prev,complete=complete)
    if complete:
     receipt=xml16_receipt(ledger[kind][q],rows)
     result.setdefault('verified16',{})[q]=receipt
     print('TPB section 16 XML verified',q,receipt['count'])
   except Exception as exc:
    reason='unlisted' if isinstance(exc,Unlisted) else 'offline' if isinstance(exc,(OSError,subprocess.SubprocessError)) else 'validation'
    reasons[kind+q]=reason
    if reason=='unlisted':print('TPB awaiting open XML catalogue entry',kind,q)
    else:print('::warning::Retained previous planning data',kind,q,reason,type(exc).__name__)
    issues.add(kind+q)
    return False
   if rows!=prev:print('TPB revised',kind,q,len(prev),'->',len(rows))
   result[kind][q]=rows
   issues.discard(kind+q)
   reasons.pop(kind+q,None)
   if q>=start:result['checked'][kind]=today.isoformat()
   return True
  if start>=last:continue
  check(start)
  # Catch up at most two completed quarters per run. Never jump a gap.
  q=nextq(start)
  for _ in range(2):
   if q>=last or not check(q):break
   q=nextq(q)
  if q<last:issues.add(kind+q)
  failed={i[len(kind):] for i in issues if i.startswith(kind)}
  historical=historical_checks(sorted(db[kind])[:-1],failed,today)
  if kind=='apps' and ledger is not None:
   # Rotate one legacy quarter per date independently of the long history
   # sweep. A repaired XML resource will be picked up in at most two runs
   # on consecutive dates. Preserve the original hearing-key coverage.
   legacy=[q for q in LEGACY_16 if q in db[kind] and not verified16(db,ledger,q)]
   if legacy:historical.append(legacy[today.toordinal()%len(legacy)])
  for q in dict.fromkeys(historical):check(q)
 result['issues']=sorted(issues)
 validate(result)
 return result
def links(db,raw):
 from tracking import parse
 wanted={v[-1][-1]for v in group(db).values()}-{''}
 links=defaultdict(set)
 for n in range(53,57):
  for e in parse(n,raw['bd'+str(n)].decode('utf8'),json.loads(raw['cnt'+str(n)])['count']).values():
   k=street(e['addr'])
   if k in wanted:links[k].add((e['date'],n))
 v={k:sorted(x)for k,x in links.items()}
 if LINKS.exists():require(len(v)>=.8*len(json.loads(LINKS.read_bytes())),'BD regression')
 save(LINKS,v)
def listed(db,ledger):
 return dict(db,**{k:{q:r for q,r in db[k].items() if q in ledger[k]} for k in catalog.DATASETS})
def public_db(db):
 # Gate before grouping, so a withheld event cannot affect search, status or links.
 ledger=catalog.read()
 d=listed(db,ledger)
 issues=list(db.get('issues',[]))
 for k in catalog.DATASETS:
  for q in sorted(set(db[k])-set(d[k])):issues.append('withheld:'+k+q)
 for q in LEGACY_16:
  if verified16(db,ledger,q):continue
  old=d['apps'][q]
  d['apps'][q]=[r for r in old if r[1]!='16']
  issues.append('legacy16:'+q)
 d['issues']=sorted(set(issues))
 return d
def update(db,today,lookup=catalog.refresh,download=pull):
 old=catalog.read()
 try:
  allowed=lookup()
  require(all(allowed[k].get(q)==uid for k in old for q,uid in old[k].items()),'catalogue changed')
 except Exception as e:
  print('::warning::TPB catalogue unavailable or changed, retaining verified snapshot',type(e).__name__)
  return dict(db,issues=sorted(set(db.get('issues',[]))|{'catalogue'})),old
 def checked(k,q):
  if q not in allowed[k]:raise Unlisted('not an open catalogue resource')
  return download(k,q)
 active=listed(db,old)
 new=sync(active,today,checked,db,ledger=allowed)
 # Retain pre-existing unverified observations separately. Never promote them
 # just because an endpoint appeared: require a successful fresh fetch first.
 accepted={k:{q:allowed[k][q] for q in new[k]} for k in catalog.DATASETS}
 for k in catalog.DATASETS:
  require(set(old[k])<=set(accepted[k]),'incomplete catalogue')
  new[k]={**db[k],**new[k]}
 validate(new)
 return new,accepted
def refresh(raw,ok):
 db=json.loads(DB.read_bytes())
 try:
  db,ledger=update(db,dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date())
  save(DB,db)
  if ledger!=catalog.read():save(catalog.LEDGER,ledger)
 except Exception as e:print('::warning::Retained planning history',type(e).__name__)
 if ok:
  try:links(public_db(db),raw)
  except Exception as e:print('::warning::Retained planning address history',type(e).__name__)
DISTRICTS={'中西':'H1 H2 H3 H4 H11 H24','灣仔':'H5 H6 H7 H12 H14 H25','東':'H8 H9 H20 H21','南':'H10 H15 H17 H18 H19','油尖旺':'K1 K2 K3','深水埗':'K4 K5 K16 K20','九龍城':'K7 K9 K10 K18 K22','黃大仙':'K8 K11 K12','觀塘':'K13 K14 K14S K15','屯門':'TM','元朗':'YL TSW','北':'FSS FLN KTN NE-FTA NE-HLH NE-LYT NE-MKT NE-MUP NE-STK NE-TKL NE-TKLN NE-HT NE-LK NE-KTS NE-MTL NE-LCW NE-SLP NE-LMH NE-KP NE-PK NE-WKS','大埔':'TP NE-TK NE-LT NE-KLH NE-SSH NE-TT NE-SLT NE-TKP NE-YSO NE-YTT','荃灣':'TW TWW TWK I-MWI','葵青':'KC TY','西貢':'SK TKO','沙田':'ST MOS','離島':'I SLC'}
PREFIX={k:d+'區' for d,ps in DISTRICTS.items()for k in ps.split()}
def district(code,a):
 if '元朗' in a and '屯門' not in a:return '元朗區'
 if '屯門' in a and '元朗' not in a:return '屯門區'
 if '西貢北' in a and '泥涌' in a:return '大埔區'
 if '安達臣道石礦場' in a:return '待核實'
 # Planning areas can straddle council districts. Use locality cues for
 # Kai Tak, and leave cross-boundary streets unassigned without a site.
 if code=='K22':
  if re.match(r'^(?:香港)?(?:九龍)?(?:九龍灣|觀塘渡輪碼頭|臨澤街)',a.replace(' ','')):return '觀塘區'
  if re.search('承啟道|承啓道',a):return '待核實'
 if code=='K9' and re.search('紅樂道|紅鸞道',a):return '待核實'
 if code=='HSK':return '待核實'
 if code in PREFIX:return PREFIX[code]
 if code.split('-')[0] in PREFIX:return PREFIX[code.split('-')[0]]
 for d in ['葵青','荃灣','沙田','西貢','大埔']:
  if d in a:return d+'區'
 return '待核實'
def reference(a,pts):
 a=''.join(a.split())
 if re.search('丈量|地段|附近|毗|鄰近|政府土地|交界|對面|以[東西南北]|旁|相連|及|或|、|至|[-–]',a):return ''
 keys=set()
 for i in range(len(a)):
  for j in range(i+4,min(i+28,len(a))+1):
   if a[i:j] in pts:keys.add(a[i:j])
 keys={n for n in keys if not n.endswith('號')}
 if len(keys)!=1:return ''
 return next(iter(keys))
def package(put):
 db=public_db(json.loads(DB.read_bytes()));groups=validate(db)
 side=json.loads(LINKS.read_bytes())
 osm=json.loads(Path('plan-osm.json').read_bytes())
 require('ODbL' in osm['licence'] and osm['points'],'OSM attribution or points')
 # Pre-upgrade snapshots contain only broad uses. Match the same decision, never a later review.
 subtypes=json.loads(Path('housing51.json').read_text())
 items=[];refs={}
 for k,events in groups.items():
  date,s,v,q,a,t,h=events[-1]
  require(not re.search(r'[<>@]|\d{8}|https?://|PRIVATE_CANARY',a,re.I),'unsafe address')
  name=reference(a,osm['points'])
  if name:refs[name]=osm['points'][name]
  extra=subtypes.get(k+'|'+date+'|'+s,[]) if q<='20263' else []
  if extra and '住宅' in t and not any(x in t for x in ('小型屋宇','分層／私人住宅')):
   t=[x for x in t if x!='其他']+extra
  items.append([k,a,t,district(k.split('/')[1],a),[x[:4] for x in events],name,side.get(h,[])])
 items.sort(key=lambda x:x[4][-1][0],reverse=True)
 plans=sorted([r+[q]for q,v in db['plans'].items()for r in v],key=lambda r:r[1],reverse=True)
 require(len(set(r[3] for r in items)-{'待核實'})==18,'district coverage')
 print('PLANNING',len(items),len(refs),sum(bool(r[-1])for r in items),len(plans))
 put('plan-points',dict(date=osm['date'],licence=osm['licence'],points=refs,nodes={}))
 put('planning',dict(credit=CREDIT,items=items,plans=plans,through=[max(db[k])for k in ('apps','plans')],checked=db['checked'],issues=db['issues']))
