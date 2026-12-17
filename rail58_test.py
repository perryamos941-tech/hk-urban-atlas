"""Run the release's Leaflet / HK grid circle test, without external requests."""
from pathlib import Path
import json
import re
import shutil
import sys
from playwright.sync_api import sync_playwright

CASE = """async ([geo,news])=>{
 const check=(value,message)=>{if(!value)throw Error(message)}
 const centre=['天盛苑',22.448403,114.001168]
 const {collect,records,lines}=Rail58
 const query=(m,center=centre,g=geo,n=news)=>collect({center,m,load:key=>key==='rail-osm'?g:n},{dev:true})
 let requests=0
 for(const opts of [{dev:false},{rail:false}]){
  const d=await collect({load:()=>requests++},opts)
  check(!requests&&d.status==='off'&&!records(d).length&&!lines(d).length,'disabled')
 }
 for(const load of [()=>Promise.reject(Error('offline')),()=>({}),()=>{throw Error('missing')} ]){
  const result=await collect({center:centre,m:1000,load})
  check(result.status==='unavailable'&&lines(result)[0].includes('未載入'),'no false negative')
 }
 const pair=await Promise.all([query(500),query(700),query(1000)])
 for(const data of pair){
  check(data.status==='ok'&&data.checked===news.checked&&data.stamp===geo.stamp,'snapshot')
  check(data.items.length===new Set(data.items.map(r=>r.id)).size,'duplicate project')
  check(lines(data).length<=3,'caption overflow')
 }
 const item=d=>d.items.find(r=>r.id==='hswrl')
 if(geo.stamp==='2026-12-15T21:21:14Z'&&news.rows.hswrl.phase==='plan'){
  check(!item(pair[0]),'no track at 500m')
  const mid=item(pair[1]),r=item(pair[2])
  check(mid&&mid.tracks.length===2&&!mid.stations.length,'tracks but no station at 700m')
  check(r.tracks.length===2&&Math.abs(r.distance-571.5)<1,'nearest track')
  check(r.stations.length===1&&r.stations[0].name==='廈村'&&Math.abs(r.stations[0].distance-932.8)<1,'nearest station')
  const out=records(pair[2]).filter(rec=>rec.id===r.id)
  check(out.length===2&&out[0].k==='railLine'&&out[1].k==='railStation'&&out[1].name==='廈村站','separate symbols')
  check(lines(pair[2]).join(' ').includes('570 米')&&lines(pair[2]).join(' ').includes('930 米'),'caption distances')
 }
 // Independently check every active station in the current copy, also after
 // the snapshot changes and the fixed-distance regression no longer applies.
 let tested=0
 for(const [id,g] of Object.entries(geo.layers)){
  if(!['build','plan','approved','study'].includes(news.rows[id]?.phase))continue
  for(const {p:[x,y]}of g.points){
   const d=await query(100,['test',y,x])
   check(d.items.find(r=>r.id===id)?.stations[0]?.distance===0,id+' missing from own circle')
   tested++
  }
 }
 check(tested>0,'no live stations')
 const [x,y]=[114.1,22.25],point={n:'新站',p:[x,y]},border={n:'邊站',p:[x+.002,y]}
 const cross={tracks:{a:[[x-.02,y],[x+.02,y]],b:[[x+.04,y],[x+.05,y]]},points:[]}
 const g={layers:{a:cross,b:{points:[point,point,border]},c:cross,d:cross,e:cross,f:cross,g:cross,orphan:cross}}
 const n={rows:{}}
 for(const [id,phase]of Object.entries({a:'approved',b:'build',c:'open',d:'done',e:'cancelled',f:'withdrawn',g:'unconfirmed',gap:'study'})){
  n.rows[id]={id,name:'同名線',phase,year:2032,milestone:'預計主體結構大致完成',source:'javascript:invalid'}
 }
 const loc=['test',y,x],m=distance({g:[{type:'Point',coordinates:border.p}]},y,x)
 const d=await query(m,loc,g,n),a=d.items.find(r=>r.id==='a'),b=d.items.find(r=>r.id==='b')
 check(d.items.length===2&&d.missing===1&&a&&b,'same name / open / missing / unverifiable')
 check(a.tracks.length===1&&a.distance<1&&!a.stations.length,'line crosses without interior vertex')
 check(b.distance===null&&b.stations.length===2&&!b.source,'deduplication and exact radius')
 check((await query(m-.01,loc,g,n)).items.find(r=>r.id==='b').stations.length===1,'outside by one centimetre')
 check(Rail58.era(a).includes('主體結構')&&!Rail58.era(a).includes('通車'),'preserve milestone')
 const far=await query(200,['test',22.453,114.01],g,n)
 check(!far.items.length&&lines(far).join('').includes('位置待核'),'no false absence')
 return [tested,lines(pair[2])]
}"""

if __name__ == '__main__':
    root = Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
    html = (root/'index.html').read_text()
    leaflet = next(s for s in re.findall(r'<script>(.*?)</script>',html,re.S) if 'LineUtil' in s)
    plus = (root/'plus.js').read_text()
    grid = plus[plus.index('function grid04('):plus.index('function watchMatch(')]
    data = [json.loads((root/(key+'.json')).read_bytes()) for key in ('rail-osm','rail-news')]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
        page = browser.new_page()
        page.add_script_tag(content=leaflet)
        page.add_script_tag(content=grid)
        page.add_script_tag(path=str(Path(__file__).with_name('rail58.js')))
        results = page.evaluate(CASE,data)
        browser.close()
    print('PASS rail project IDs, line crossings, lifecycle, fallback and station circles',*results)
