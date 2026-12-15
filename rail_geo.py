"""Independent ODbL layer. IDs select reviewed objects, never generate missing alignments."""
from rail_sync import *
from shapely.geometry import LineString,Point,Polygon,box
from shapely.ops import unary_union
ids={
 'nol':[1435932413,1435932414,1435941306,1435941307],
 'spur':[1436212250,1436212251],
 'hswrl':[1561408634,1561748187,1561748186],
 'tmse':[646939988,646939989,1061167577,1061167578,1061203347,1061203348],
 'tcle':[454648305,454648308,1176509260,1176509261,1176509650,1558652641,1558652642],
 'sho':[1558740024,1558740025],
 'silw':[648423551,648423552,648423554,1561926650,1561926651],
 'kai':[1046839046,1381021036],
 'sgmts_ek':[646933003,1485608054,1485608055,1560963630,1560963639,1560963640]}
def features(path):
 import osmium
 class Scan(osmium.SimpleHandler):
  def node(self,x):
   if 'construction:railway' in x.tags or 'proposed:railway' in x.tags or x.tags.get('railway') in ('construction','proposed'):
    raw.append(['node',x.id,dict(x.tags),[[x.location.lon,x.location.lat]]])
  def way(self,x):
   if 'construction:railway' in x.tags or 'proposed:railway' in x.tags or x.tags.get('railway') in ('construction','proposed'):
    raw.append(['way',x.id,dict(x.tags),[[p.lon,p.lat] for p in x.nodes]])
 raw=[]
 Scan().apply_file(str(path),locations=True)
 return raw
def line(c):return LineString(c)
def label(t):return t.get('name:zh') or t.get('name:zh-Hant') or t.get('name','')
def build(raw,state,old,stamp):
 check(stamp>=old.get('stamp',''),'outdated rail geometry')
 rows=state['rows'];stations={};ways={};missing=[];watch=[];changes=old.get('history',[])[:]
 for typ,i,t,c in raw:
  n=label(t);ref=typ[0]+str(i);c=[[round(x,6),round(y,6)] for x,y in c]
  if not c or not all(113.75<x<114.55 and 22.13<y<22.59 for x,y in c):continue
  if 'station' in [t.get(k)for k in ['construction','proposed','construction:railway','proposed:railway']] and clean(n):
   p=c[0] if typ=='node' else list(Polygon(c).representative_point().coords[0]) if len(c)>=4 and c[0]==c[-1] else None
   if p:
    en=t.get('name:en','')[:64]
    stations[ref]=dict(ref=ref,n=n.removesuffix('站'),en=en if re.fullmatch("[a-zA-Z0-9 .'-]+",en) else '',p=[round(v,6) for v in p])
  elif typ=='way' and t.get('railway') in ('construction','proposed') and len(c)>1 and clean(n):
   ways[i]=(n,c)
 check(len(stations)>25 and len(ways)>15,'partial rail extract')
 layers={}
 used=set()
 for k,r in rows.items():
  prev=old.get('layers',{}).get(k,{});tracks={};points=[]
  for i in ids.get(k,[]):
   if i in ways:tracks[str(i)]=ways[i][1];used.add(i)
  if not ids.get(k) and r['kind']!='station':
   matches=[(i,c)for i,(n,c)in ways.items()if normalize(n).removeprefix('港鐵')==normalize(r['name'])]
   for i,c in matches:
    # Newly discovered routes need matching official name and at least two nearby stations.
    nearby=[s for s in stations.values() if Point(s['p']).distance(line(c))<.002]
    if len(set(s['n'] for s in nearby))>=2:tracks[str(i)]=c;used.add(i)
  paths=unary_union([line(c) for c in tracks.values()]) if tracks else None
  if prev.get('tracks'):
   before=unary_union([line(c)for c in prev['tracks'].values()])
   if not paths or paths.hausdorff_distance(before)>.0035 or not .75<=paths.length/before.length<=1.35:
    missing.append([k,'走線變動待核']);tracks=prev['tracks'];paths=before
   elif tracks!=prev['tracks']:changes.append([stamp[:10],k,'參考走線修訂'])
  oldpts=prev.get('points',[])
  for j,n in enumerate(r['stations']):
   cand=[s for s in stations.values() if normalize(s['n'])==normalize(n)]
   if n=='洪水橋':cand=[s for s in cand if s['ref']==('n12953968309' if k=='hsk' else 'n14206976337')]
   was=next((p for p in oldpts if p['order']==j),None)
   if was and was['ref'] in stations:cand=[stations[was['ref']]]
   cand.sort(key=lambda s:(s['ref'][0]!='n',s['ref']))
   s=cand[0] if cand else None
   if s and paths and Point(s['p']).distance(paths)>.006:s=None
   if was and (not s or math.dist(s['p'],was['p'])>.002):
    missing.append([k,n+'位置待核']);s=was
   if s:
    point=dict(s,order=j)
    if was and s['n']!=was['n']:
     point['old']=was['n'];changes.append([stamp[:10],k,was['n']+' → '+s['n']+'（OSM 名稱）'])
    elif was and was.get('old'):point['old']=was['old']
    if was and point['p']!=was['p']:changes.append([stamp[:10],k,n+'位置修訂'])
    points.append(point)
  if paths and not r['stations'] and k.startswith('new'):
   for was in oldpts:
    s=stations.get(was['ref'])
    if not s or math.dist(s['p'],was['p'])>.002:
     missing.append([k,was['n']+'位置待核']);s=was
    points.append(dict(s,order=was['order']))
   for s in sorted(stations.values(),key=lambda x:x['ref']):
    if Point(s['p']).distance(paths)<.002 and not any(p['n']==s['n'] for p in points):
     points.append(dict(s,order=max((x['order'] for x in points),default=-1)+1))
  if tracks or points:layers[k]=dict(tracks=tracks,points=points)
 for i,(n,c) in ways.items():
  if i not in used and n not in watch and re.search('鐵路|運輸|線|綫',n) and '深圳' not in n:watch.append(n)
 for k,v in old.get('layers',{}).items():
  if k not in layers and k in rows:layers[k]=v;missing.append([k,'資料缺項'])
 return dict(stamp=stamp,layers=layers,review=missing,unmatched=watch,history=changes[-500:],licence='© OpenStreetMap contributors · Geofabrik Hong Kong · ODbL 1.0 https://www.openstreetmap.org/copyright')
def validate_geo(d):
 check('ODbL' in d['licence'] and {'nol','hsk','kt','tmse','tcle','hswrl','spur'}<=set(d['layers']),'missing rail references')
 check(sum(len(x['points'])for x in d['layers'].values())>=32,'station coverage')
 for k,l in d['layers'].items():
  for p in l['points']:check(clean(p['n']) and 113.75<p['p'][0]<114.55 and 22.13<p['p'][1]<22.59,'station')
  for c in l['tracks'].values():check(len(c)>1 and all(113.75<x<114.55 and 22.13<y<22.59 for x,y in c),'invalid track')
def refresh(f,stamp):
 new=build(features(f),load('updates'),load('geometry'),stamp)
 validate_geo(new)
 save('geometry',new)
 print('rail geometry',[(k,len(x['points']),len(x['tracks']))for k,x in new['layers'].items()])
if __name__=='__main__':
 import osmium
 f=sys.argv[1];reader=osmium.io.Reader(f);stamp=reader.header().get('osmosis_replication_timestamp');reader.close()
 refresh(f,stamp)
