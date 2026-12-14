"""Build a separate HK DPO ALS place index. No unit, occupant or premises identifiers."""
import sys,json,zipfile,collections,math,unicodedata,re
from pathlib import Path
source='https://www.als.gov.hk/data/ALS-GeoJSON.zip'
def tidy(s):return ' '.join(unicodedata.normalize('NFKC',s or '').split())
def build(path):
 towers=collections.defaultdict(set)
 groups=collections.defaultdict(set)
 with zipfile.ZipFile(path) as z:
  files=[n for n in z.namelist() if n.startswith('als_addresses_(') and n.lower().endswith(('.json','.geojson'))]
  if len(files)<18:raise ValueError('incomplete archive')
  for file in files:
   for f in json.loads(z.read(file))['features']:
    p=f['properties']['Address']['PremisesAddress']
    c=p.get('ChiPremisesAddress',{});e=p.get('EngPremisesAddress',{})
    name=tidy(c.get('ChiEstate',{}).get('EstateName'))
    if not name:continue
    en=tidy(e.get('EngEstate',{}).get('EstateName'))
    st=c.get('ChiStreet',{});se=e.get('EngStreet',{})
    num=tidy(st.get('BuildingNoFrom'))
    if not re.fullmatch('[0-9]{1,5}[A-Za-z]?',num):num=''
    street=tidy(st.get('StreetName'));eng=tidy(se.get('StreetName'))
    if not street or not re.search('[一-鿿]',name):continue
    if re.search(r'[<>@]|\d{8}|\b[A-Z]\d{6}\(',name+en+street+eng):continue
    x,y=f['geometry']['coordinates'][:2]
    if 113.7<x<114.6 and 22.13<y<22.61:groups[name,en,street,num,eng].add((y,x))
    b=tidy(c.get('BuildingName'));ph=tidy(c.get('ChiEstate',{}).get('ChiPhase',{}).get('PhaseName',''))
    if re.fullmatch(r'(?:第)?[A-Z0-9一二三四五六七八九十百東西南北-]{1,6}[座幢棟](?:\([0-9A-Z]{1,4}\))?',b) and 113.7<x<114.6 and 22.13<y<22.61:
     if not re.fullmatch('第?[一二三四五六七八九十0-9A-Z]{1,5}期',ph):ph=''
     towers[name,en,street,num,eng].add((ph+b,y,x))
 out=[]
 for (name,en,st,num,eng),pts in sorted(groups.items()):
  y,x=[sum(t)/len(t) for t in zip(*sorted(pts))]
  if any(math.hypot(a-y,b-x)>.008 for a,b in pts):continue
  alias=' · '.join(filter(None,[en,st+(num+'號' if num else ''),(num+' '+eng.title()).strip()]))
  row=[name,round(y,6),round(x,6),'屋苑／地標',alias]
  if towers[name,en,st,num,eng]:row.append(sorted(towers[name,en,st,num,eng]))
  out.append(row)
 return out
if __name__=='__main__':
 out=build(sys.argv[1])
 print(len(out),[x for x in out if x[0]=='朗天峰'])
 if not any(x[0]=='朗天峰' and x[4].startswith('HAVA · 十八鄉路39號') for x in out):raise ValueError('missing reference')
 Path(__file__).with_name('site').joinpath('landmarks.json').write_text(json.dumps(dict(source=source,credit='香港特別行政區政府 · 數字政策辦公室 · DATA.GOV.HK · 地址搜尋服務，屋苑位置為本站概算',places=out),ensure_ascii=False,separators=(',',':')))
