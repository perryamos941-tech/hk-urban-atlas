from rail_sync import *
from rail_geo import validate_geo
from shapely.geometry import shape,Point,LineString
def pack(put,site):
 data=load('updates');geo=load('geometry')
 validate(data);validate_geo(geo)
 zones={k:shape(g)for k,g in json.loads((site/'zones.json').read_bytes()).items()}
 index=[];stats=[]
 for k,r in data['rows'].items():
  g=geo['layers'].get(k,dict(points=[],tracks={}))
  pts=g['points']
  items=[Point(s['p'])for s in pts]+[LineString(c)for c in g['tracks'].values()]
  r['zones']=[z for z,area in zones.items() if any(area.intersects(i)for i in items)]
  stationindex=[[s['order'],s['n'],s['en'],s.get('old','')]for s in pts]
  index.append([k,r['name'],r['aliases']+[r['parent']]+r['stations'],stationindex,r['phase']])
  stats.append([k,len(pts),len(g['tracks'])])
 # Public attribution and full downloadable ODbL adaptation kept separate from press observations.
 data['coverage']=stats
 data['credit']='香港特別行政區政府 · 政府新聞處 · DATA.GOV.HK 新聞公報。相關知識產權屬香港特別行政區政府及有關機構。'
 put('rail-news',data);put('rail-osm',geo)
 for ext,name in [('js','atlas.js'),('css','plus.css')]:
  with (site/name).open('a') as dest:
   dest.write('\n;'+Path('rail_entry.js').read_text().replace('/*INDEX*/[]',json.dumps(index,ensure_ascii=False,separators=(',',':'))) if ext=='js' else '\n'+Path('rail.css').read_text())
