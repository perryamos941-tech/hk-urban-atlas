"""Quarterly TPB open facts only. Never fetch planning GIS, attachments or personal fields."""
from pathlib import Path
from collections import defaultdict
import datetime as dt, json, hashlib, re, subprocess, unicodedata, xml.etree.ElementTree as ET
DB=Path('planning.json')
LINKS=Path('planning-bd.json')
API='https://www.ozp.tpb.gov.hk/api/'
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
def apps(blob,q,excel=None):
 r=ET.fromstring(blob);require(r.tag=='Planning_Applications','wrong feed');events=[]
 for sec in ['16','12A','17']:
  items=r.findall('S'+sec+'/Application')
  if excel is not None and sec=='16' and not items:
   import xlrd
   book=xlrd.open_workbook(file_contents=excel)
   sheet=book.sheet_by_name('s.16')
   for i in range(1,sheet.nrows):
    row=sheet.row_values(i)
    events.append(case(row[0],sec,row[4],row[5],row[2],xlrd.xldate_as_datetime(row[7],book.datemode).date().isoformat(),row[9]))
   continue
  require(r.find('S'+sec) is not None,'missing section')
  for i in items:
   f=i.findtext
   events.append(case(f('ApplicationNo'),sec,f('Address_Land_Lot_CHT'),f('Address_Land_Lot_ENG'),f('Applied_Use_Description_CHT')or f('Rezoning_Amendment_To_Restriction_CHT')or '',iso(f('Decision_Date')),f('Decision_ENG')or f('Decision')))
 require(len(events)>=80 and any(r[1]=='16' for r in events),'short applications')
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
 require(db['credit']==CREDIT and len(db['apps'])>=31 and len(db['plans'])>=31,'incomplete baseline')
 groups=group(db)
 require(len(groups)>5400,'insufficient records')
 require(any(r[:3]==['2021-02-05','16','cond'] and '安老' in r[5] for r in groups['A/YL/263']),'care home')
 require(any(r[:3]==['2025-01-10','12A','partial'] and '住宅' in r[5] for r in groups['Y/YL/19']),'housing')
 require(any(r[:3]==['S/YL/29','2026-04-10',1]for r in db['plans']['20262']),'gazette')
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
 path='APPStatistic' if kind=='apps' else 'OZPStatistic'
 return subprocess.check_output(['curl','--proto','=https','-fsS','--max-time','25','--retry','1','--max-filesize','8000000',API+path+'?year='+q[:4]+'&quarter='+q[4]+'&type=xml'])
def nextq(q):return str(int(q)+1 if q[-1]!='4'else int(q)+7)
def sync(db,today,fetch=pull):
 import copy
 result=copy.deepcopy(db);issues=[]
 last=str(today.year*10+(today.month-1)//3+1)
 for kind in ['apps','plans']:
  q=max(db[kind]);start=q
  failed=[i[len(kind):] for i in db.get('issues',[]) if i.startswith(kind) and i[len(kind):] in db[kind]]
  if failed:q=min(q,min(failed))
  while q<last:
   try:
    raw=fetch(kind,q)
    rows=apps(raw,q) if kind=='apps' else plans(raw)
    prev=db[kind].get(q,[])
    require({tuple(x[:3])for x in prev}<={tuple(x[:3])for x in rows},'quarter lost data')
    require(len(rows)>=len(prev),'quarter shrank')
    if kind=='plans':require(all(x[1][:4]==q[:4] and int(q[4])==(int(x[1][5:7])-1)//3+1 for x in rows),'wrong plan quarter')
    result[kind][q]=rows;result['checked'][kind]=today.isoformat()
   except Exception as exc:
    print('::warning::Retained previous planning data',kind,q,type(exc).__name__)
    issues.append(kind+q)
    if q>start:break
   q=nextq(q)
 result['issues']=issues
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
def refresh(raw,ok):
 db=json.loads(DB.read_bytes())
 try:
  db=sync(db,dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date())
  save(DB,db)
 except Exception as e:print('::warning::Retained planning history',type(e).__name__)
 if ok:
  try:links(db,raw)
  except Exception as e:print('::warning::Retained planning address history',type(e).__name__)
DISTRICTS={'中西':'H1 H2 H3 H4 H11 H24','灣仔':'H5 H6 H7 H12 H14 H25','東':'H8 H9 H20 H21','南':'H10 H15 H17 H18 H19','油尖旺':'K1 K2 K3','深水埗':'K4 K5 K16 K20','九龍城':'K7 K9 K10 K18 K22','黃大仙':'K8 K11 K12','觀塘':'K13 K14 K14S K15','屯門':'TM','元朗':'YL TSW','北':'FSS FLN KTN NE-FTA NE-HLH NE-LYT NE-MKT NE-MUP NE-STK NE-TKL NE-TKLN NE-HT NE-LK NE-KTS NE-MTL NE-LCW NE-SLP NE-LMH NE-KP NE-PK NE-WKS','大埔':'TP NE-TK NE-LT NE-KLH NE-SSH NE-TT NE-SLT NE-TKP NE-YSO NE-YTT','荃灣':'TW TWW TWK','葵青':'KC TY','西貢':'SK TKO','沙田':'ST MOS','離島':'I SLC'}
PREFIX={k:d+'區' for d,ps in DISTRICTS.items()for k in ps.split()}
def district(code,a):
 if '元朗' in a and '屯門' not in a:return '元朗區'
 if '屯門' in a and '元朗' not in a:return '屯門區'
 if '西貢北' in a and '泥涌' in a:return '大埔區'
 if '安達臣道石礦場' in a:return '待核實'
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
 db=json.loads(DB.read_bytes());groups=validate(db)
 side=json.loads(LINKS.read_bytes())
 osm=json.loads(Path('plan-osm.json').read_bytes())
 require('ODbL' in osm['licence'] and set(osm['nodes'])=={'3064088746','3063938224'},'OSM attribution or anchors')
 # Pre-upgrade snapshots contain only broad uses. Match the same decision, never a later review.
 subtypes=json.loads(Path('housing51.json').read_text())
 items=[];refs={}
 for k,events in groups.items():
  date,s,v,q,a,t,h=events[-1]
  require(not re.search(r'[<>@]|\d{8}|https?://|PRIVATE_CANARY',a,re.I),'unsafe address')
  name=reference(a,osm['points'])
  if name:refs[name]=osm['points'][name]
  extra=subtypes.get(k+'|'+date+'|'+s,[]) if q<='20263' else []
  if extra and not any(x in t for x in ('小型屋宇','分層／私人住宅')):
   t=[x for x in t if x!='其他']+extra
  items.append([k,a,t,district(k.split('/')[1],a),[x[:4] for x in events],name,side.get(h,[])])
 items.sort(key=lambda x:x[4][-1][0],reverse=True)
 plans=sorted([r+[q]for q,v in db['plans'].items()for r in v],key=lambda r:r[1],reverse=True)
 require(len(set(r[3] for r in items)-{'待核實'})==18,'district coverage')
 print('PLANNING',len(items),len(refs),sum(bool(r[-1])for r in items),len(plans))
 put('plan-points',dict(osm,points=refs))
 put('planning',dict(credit=CREDIT,items=items,plans=plans,through=[max(db[k])for k in ('apps','plans')],checked=db['checked'],issues=db['issues']))
