"""Text-only lot search and conservative LandsD cross-check. No property IDs or geometry exported."""
from collections import defaultdict
from pathlib import Path
import json, re, unicodedata

# Published CSDI table schemas. Refuse partial downloads, e.g. an API response capped at 1,000 rows.
TABLES={
 'CT_LotCode':(700,'Code Description'),
 'LandInformation':(337000,'LotCSUID LotCode LotNumber LotNumberAlpha SectionCode'),
 'PRNLotCSUID':(335000,'PRN LotCSUID'),
 'Subdivision':(66900,'ParentLotPRN SubdividedLotPRN SubdivisionDate'),
 'Amalgamation':(1440,'ParentLotPRN ChildLotPRN AmalgamatingDate')}
def check(ok,table):
 if not ok:raise ValueError('Unverified lot source '+table)

def features(folder,name):
 """Bounded-memory GeoJSON reader. Decode each complete JSON feature, never use prefixes of partial streams."""
 minimum,fields=TABLES[name]
 fields=fields.split()
 decoder=json.JSONDecoder()
 with (Path(folder)/name).open(encoding='utf-8-sig') as f:
  buf=f.read(32768)
  start=re.search(r'"features"\s*:\s*\[',buf)
  check(start,name)
  header=json.loads(buf[:start.end()]+']}')
  check(header.get('name')==name and header.get('type')=='FeatureCollection',name)
  pos=start.end()
  n=0
  while True:
   if len(buf)-pos<32768:
    buf=buf[pos:]+f.read(1024*1024)
    pos=0
   pos=WS.match(buf,pos).end()
   if buf[pos:pos+1]==']':
    check(n>=minimum and buf[pos+1:].strip()=='}' and not f.read(1),name)
    break
   if n:
    check(buf[pos:pos+1]==',',name)
    pos=WS.match(buf,pos+1).end()
   item,pos=decoder.raw_decode(buf,pos)
   check(item['type']=='Feature' and item['geometry'] is None,name)
   r=item['properties']
   for k in fields:
    v=r[k]
    if k in ('LotCode','LotNumber','Code'):check(type(v)is int and v>=0,name)
    elif k in ('LotNumberAlpha','SectionCode'):check(v is None or type(v)is str,name)
    else:check(type(v)is str and v.strip(),name)
   n+=1
   yield r
WS=re.compile(r'\s*')

# Generic lot series. Codes are looked up in the official table, never inferred from the district name.
TITLES={
 '新九龍內':('NKIL','NEW KOWLOON INLAND LOT'),
 '新九龍海旁':('NKML','NEW KOWLOON MARINE LOT'),
 '九龍內':('KIL','KOWLOON INLAND LOT'),
 '九龍海旁':('KML','KOWLOON MARINE LOT'),
 '紅磡內':('HHIL','HUNG HOM INLAND LOT'),
 '紅磡海旁':('HHML','HUNG HOM MARINE LOT'),
 '觀塘內':('KTIL','KWUN TONG INLAND LOT'),
 '油塘內':('YTIL','YAU TONG INLAND LOT'),
 '油塘海旁':('YTML','YAU TONG MARINE LOT'),
 '鰂魚涌內':('QBIL','QUARRY BAY INLAND LOT'),
 '柴灣內':('CWIL','CHAI WAN INLAND LOT'),
 '香港仔內':('AIL','ABERDEEN INLAND LOT'),
 '鴨脷洲內':('ALCIL','AP LEI CHAU INLAND LOT'),
 '筲箕灣內':('SKWIL','SHAU KEI WAN INLAND LOT'),
 '屏山內':('PSIL','PING SHAN INLAND LOT'),
 '鄉郊建屋':('RBL','RURAL BUILDING LOT'),
 '內':('IL','INLAND LOT'),
 '海旁':('ML','MARINE LOT'),
 '馬灣':('MWL','MA WAN'),
 '竹篙灣':('CKWL','CHOK KO WAN LOT'),
 '上水':('SSL','SHEUNG SHUI LOT'),
 '赤柱':('SL','STANLEY LOT'),
 '赤柱內':('SIL','STANLEY INLAND LOT')}
for prefix,short,full in (
 ('元朗','YL','YUEN LONG'),('屯門','TM','TUEN MUN'),('青衣','TY','TSING YI'),
 ('葵涌','KC','KWAI CHUNG'),('沙田','ST','SHA TIN'),('荃灣','TW','TSUEN WAN'),
 ('大埔','TP','TAI PO'),('東涌','TC','TUNG CHUNG'),('將軍澳','TKO','TSEUNG KWAN O'),
 ('天水圍','TSW','TIN SHUI WAI'),('粉嶺上水','FSS','FANLING SHEUNG SHUI'),
 ('洪水橋','HSK','HUNG SHUI KIU'),('青山','CP','CASTLE PEAK')):
 TITLES[prefix+'市']=(short+'TL',full+' TOWN LOT')
SHORT={name:abbr for abbr,name in TITLES.values()}
CN={name:zh for zh,(_,name) in TITLES.items()}
SERIES={s:name for abbr,name in TITLES.values() for s in (abbr,name)}
SERIES.update({'KUN TONG INLAND LOT':'KWUN TONG INLAND LOT','MA WAN LOT':'MA WAN'})
def alternatives(values):return '|'.join(re.escape(v)for v in sorted(values,key=lambda v:(-len(v),v)))
ZH=re.compile(r'(?:(?:(?P<dd>丈量|測量)約份?第?(?P<n>[0-9]{1,3}[A-Z]?)[約號]?|第(?P<dd2>[0-9]{1,3}[A-Z]?)約)(?:內的|內|的|土地)?|(?P<urban>'+alternatives(TITLES)+r'))地段')
EN=re.compile(r'(?<![A-Z])('+alternatives(SERIES)+r')S?\b(?:\s*\([A-Z]{2,6}\))?\s*(?:NOS?\.?\s*)?(?=[0-9])')
DD=re.compile(r'\bLOTS?\s+((?:(?!\bLOTS?\b).){1,18000}?)\s+(?:ALL\s+)?IN\s+(D\.?\s*D\.?|S\.?\s*D\.?|SURVEY DISTRICT|DEMARCATION DISTRICT)\s*(?:NO\.?\s*)?([0-9]{1,3}[A-Z]?)\b(?:\s+(TC|MW|L|LI)\b)?')
ZNUMBER=re.compile(r'第?([0-9]{1,5})([A-Z]{0,2})(?![0-9A-Z]|小?分段)(?:號)?((?:第?(?:[A-Z]{1,3}|[0-9]{1,4})小?分段)*)(餘段|餘下部分)?')
ENUMBER=re.compile(r'(?:LOTS?\s+)?(?:NOS?\.?\s*)?([0-9]{1,5})([A-Z]{0,2})((?:\s+(?:S{1,2}\.|SECTIONS?\s+|SUBSECTION\s+)\s*(?:[A-Z]{1,3}|[0-9]{1,4}))*)(?:\s+(R\.?\s*P\.?|REMAINING PORTION))?(?=$|[\s,()&])')
SECT=re.compile(r'(?:S{1,2}\.|SECTIONS?\s+|SUBSECTION\s+)\s*([A-Z]{1,3}|[0-9]{1,4})')
RISK_Z=re.compile(r'部分|部份|毗連|毗鄰|政府|多個|交界|附近|對面|鄰近|相連|[0-9號段]\s*(?:至|[-–~～])|樓層|地下|平台|天台|[0-9一二三四五六七八九十]+樓')
RISK_E=re.compile(r'\b(?:PARTS?|PORTIONS?|ADJOINING|GOVERNMENT|VARIOUS|NEAR|ADJACENT|FLOORS?|PODIUM|ROOF)\b|[0-9]\s*(?:-|–|TO\b)\s*[0-9]|/F\b')
ZSEP=re.compile(r'(?:\((?:部分|部份)\))?(?:、|,|及|和|與|暨|及其)+(?=第?[0-9])')
ESEP=re.compile(r'\s*(?:\((?:PARTS?|PORTIONS?)\)\s*)?(?:,\s*(?:AND\s+)?|AND\s+|&\s*)(?=(?:LOTS?\s+)?(?:NOS?\.?\s*)?[0-9])')
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s or '').upper().split())
def dd_series(number,sd,source,region=''):
 n=number.lstrip('0') or '0'
 if sd:return 'SURVEY DISTRICT '+n+' LOT'
 if n.endswith('L'):n=n[:-1];region='L'
 if region=='TC' or '東涌丈量'in source:extra=' TUNG CHUNG'
 elif region=='MW' or '梅窩丈量'in source:extra=' MUI WO'
 elif region=='LI' or '南丫島'in source or 'LAMMA ISLAND'in source:extra=' LAMMA ISLAND'
 elif region=='L' or '大嶼山'in source or 'LANTAU'in source:extra=' LANTAU'
 else:extra=''
 return 'DEMARCATION DISTRICT '+n+extra+' LOT'

def numbers(t,series,eng=False):
 result=[]
 t=t.lstrip()
 pos=0
 while pos<len(t):
  m=(ENUMBER if eng else ZNUMBER).match(t,pos)
  if not m or not int(m[1]):break
  sections=SECT.findall(m[3]) if eng else re.findall('[A-Z]+|[0-9]+',m[3])
  suffix=','.join(sections+(['RP'] if m[4] else []))
  result.append((series,int(m[1]),m[2],suffix))
  pos=m.end()
  j=(ESEP if eng else ZSEP).match(t,pos)
  if not j:break
  pos=j.end()
 return result,t[pos:].strip()

def parse(zh,en):
 z=norm(zh).replace(' ','')
 e=norm(en)
 e=re.sub(r'(?<=[0-9])RP\b',' RP',e)
 e=re.sub(r'\b(SS?\.\s*[A-Z0-9]+)\.(?=\s|,|$)',r'\1',e)
 a=[];b=[];incomplete=False
 markers=list(ZH.finditer(z))
 for j,m in enumerate(markers):
  name=TITLES[m['urban']][1]if m['urban'] else dd_series(m['n']or m['dd2'],m['dd']=='測量',z)
  t=z[m.end():markers[j+1].start() if j+1<len(markers) else None]
  rows,tail=numbers(t,name)
  a.extend(rows)
  if not rows or tail.strip('),、及和與('):incomplete=True
 for m in DD.finditer(e):
  rows,tail=numbers(m[1],dd_series(m[3],m[2].startswith('S'),e,m[4]),True)
  b.extend(rows)
  if not rows or tail.strip(' ,'):incomplete=True
 for m in EN.finditer(e):
  # Do not absorb a street number following a comma as another urban lot.
  rest=e[m.end():]
  street=re.search(r',\s*(?:NOS?\.?\s*)?[0-9]+[A-Z]?\s+(?!SS?\.|R\.?P\b|AND\b|SECTIONS?\b|REMAINING\b)[A-Z]',rest)
  if street:rest=rest[:street.start()]
  rows,tail=numbers(rest,SERIES[m[1]],True)
  if m[1] in ('INLAND LOT','MARINE LOT') and m.start() and re.search('[A-Z] $',e[:m.start()]) and not e[:m.start()].endswith((' OF ',' AND ')):incomplete=True
  # Section preceding the lot series (e.g. Section A of ...) requires explicit reconstruction.
  pre=re.search(r'\bSECTION\s+([A-Z]{1,3}|[0-9]{1,4})\s+OF\s+(?:THE\s+)?$',e[:m.start()])
  if pre and len(rows)==1 and not rows[0][3]:rows=[(*rows[0][:3],pre[1])]
  if not rows or tail and tail[0] not in ',)' and not re.match(r'AND (?:LOT|[A-Z]{2,6} [0-9])',tail):incomplete=True
  b.extend(rows)
 if not a and not b and '地段'not in z and not re.search(r'\bLOTS?\b',e):return None
 partial=bool(RISK_Z.search(z)or RISK_E.search(e))
 cn=set(a);eng=set(b)
 same=bool(cn and cn==eng)
 conflict=bool(cn and eng and cn!=eng)
 keys=sorted(cn or eng)
 if conflict:keys=sorted(cn & eng)
 if not cn and '地段'in z:keys=[]
 if len(markers)!=z.count('地段') or len(a)!=len(cn) or len(b)!=len(eng):incomplete=True
 status='partial' if partial else 'ambiguous' if conflict or incomplete or len(keys)>64 else 'unknown'
 return status,keys,same and status=='unknown'

def aliases(keys):
 out=[]
 for series,n,alpha,section in keys[:64]:
  if series in SHORT:
   prefix=SHORT[series]
   cn=CN[series]+'地段'
  else:
   m=re.fullmatch(r'(DEMARCATION|SURVEY) DISTRICT ([0-9]{1,3}[A-Z]?)(.*?) LOT',series)
   if not m:continue
   dd=m[1]=='DEMARCATION'
   region={' TUNG CHUNG':'TC',' MUI WO':'MW',' LANTAU':'L',' LAMMA ISLAND':'LI'}.get(m[3],'')
   prefix=('DD ' if dd else 'SD ')+m[2]+region+' LOT'
   cn={'TC':'東涌','MW':'梅窩','L':'大嶼山','LI':'南丫島'}.get(region,'')+('丈量' if dd else '測量')+'約份第'+m[2]+'約地段'
  value=str(n)+alpha
  eng=prefix+' '+value
  zh=cn+'第'+value+'號'
  for i,part in enumerate(section.split(',') if section else []):
   if part=='RP':eng+=' RP';zh+='餘段'
   else:
    eng+=(' SS.' if i%2 else ' S.')+part
    zh+=('第' if part.isnumeric() else '')+part+('小分段' if i%2 else '分段')
  out.extend([eng,zh])
 return out

def lookup(folder,wanted):
 codes={}
 for r in features(folder,'CT_LotCode'):
  name=norm(r['Description'])
  check(name not in codes,'CT_LotCode')
  codes[name]=r['Code']
 ids=defaultdict(set)
 by_code={(codes[name],n,a,s):(name,n,a,s)for name,n,a,s in wanted if name in codes}
 check(len(by_code)==sum(k[0] in codes for k in wanted),'CT_LotCode')
 for r in features(folder,'LandInformation'):
  key=by_code.get((r['LotCode'],r['LotNumber'],r['LotNumberAlpha'] or '',r['SectionCode'] or ''))
  if key:ids[key].add(r['LotCSUID'])
 selected={i for subset in ids.values()for i in subset}
 links=defaultdict(set);linked=set()
 for r in features(folder,'PRNLotCSUID'):
  uid=r['LotCSUID']
  if uid in selected:
   links[r['PRN']].add(uid)
   linked.add(uid)
 changed=set()
 for layer,child in [('Subdivision','SubdividedLotPRN'),('Amalgamation','ChildLotPRN')]:
  for r in features(folder,layer):
   for field in ('ParentLotPRN',child):
    changed.update(links.get(r[field],()))
 return ids,linked,changed

def match(apps,folder=None):
 """apps maps each planning ID to its latest public (Chinese, English) text. No cross-case inference."""
 candidates={}
 for app,(z,e)in apps.items():
  parsed=parse(z,e)
  if parsed:candidates[app]=parsed
 if folder is not None:
  ids,linked,changed=lookup(folder,{k for _,keys,strict in candidates.values()if strict for k in keys})
 result={}
 for app,(status,keys,strict)in candidates.items():
  search=aliases(keys)
  if folder is not None and strict:
   uid={i for k in keys for i in ids[k]}
   if any(len(ids[k])>1 for k in keys):status='ambiguous'
   elif uid & changed:status='history'
   elif any(not ids[k] for k in keys)or not uid<=linked:status='unknown'
   elif len(uid)!=len(keys)or len(search)!=2*len(keys):status='ambiguous'
   else:status='single' if len(keys)==1 else 'multi'
  row=dict(status=status,count=len(keys),aliases=search)
  if status in ('single','multi'):row['keys']=search[::2]
  result[app]=row
 return result
