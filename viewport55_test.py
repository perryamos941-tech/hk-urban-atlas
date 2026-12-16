"""D prototype only. Exercise synthetic polygons in the shipped Leaflet engine.

No app runtime, map tiles, real coordinates or GIS source. Browser feasibility
test, independent of the server-side synthetic metric index in boundary55.py.
"""
from pathlib import Path
import re
import shutil
import sys
from playwright.sync_api import sync_playwright

PAGE = """
<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {margin:0}
#stage {width:100vw;height:360px;overflow:hidden;position:relative;touch-action:none}
.leaflet-pane,.leaflet-pane canvas {position:absolute;left:0;top:0}
button {min-height:44px;padding:10px}
</style>
<div id="stage"></div><div id="choices"></div><output id="detail"></output>
"""
EXPERIMENT = """
const stage = document.querySelector('#stage')
const choices = document.querySelector('#choices')
const detail = document.querySelector('#detail')
const map = L.map(stage,{crs:L.CRS.Simple,preferCanvas:true,zoomControl:false,
  zoomAnimation:false,attributionControl:false,doubleClickZoom:false,inertia:false})
map.setView([0,0],0)
const rect=(x,y,u,v)=>[[y,x],[y,u],[v,u],[v,x]]
const one='A/TEST/1', two='Y/TEST/2', three='A/TEST/3'
const rows=[
  [one,[[rect(-120,-80,-20,80),rect(-90,-20,-55,20)],[rect(35,40,95,95)]]],
  [two,[[rect(-40,-55,22,20)]]],
  [three,[[rect(340,-30,420,30)]]]
]
const regions=rows.map(([id,rings])=>({id,rings,
  bounds:rings.map(p=>L.latLngBounds(p[0]))}))
let generation=0, hits=[], layer=L.layerGroup().addTo(map)
const clear=()=>{choices.replaceChildren();detail.value=''}
const select=id=>{clear();detail.value=id}
function request(){
  const ticket=++generation, area=map.getBounds()
  // Model an overlapping tile response, including a repeated feature.
  const batch=regions.filter(row=>row.bounds.some(box=>area.intersects(box)))
  if(batch.length)batch.push(batch[0])
  clear()
  hits=[]
  layer.clearLayers()
  return ()=>{
    if(ticket!==generation)return false
    const unique=new Map(batch.map(row=>[row.id,row]))
    for(const {id,rings} of unique.values()){
      L.polygon(rings,{interactive:false,stroke:false,fill:true,fillRule:'evenodd',
        fillOpacity:.45,smoothFactor:0}).addTo(layer)
      const path=new Path2D()
      for(const part of rings)for(const ring of part){
        ring.forEach((pos,i)=>{
          const p=map.latLngToContainerPoint(pos)
          if(i)path.lineTo(p.x,p.y)
          else path.moveTo(p.x,p.y)
        })
        path.closePath()
      }
      hits.push({id,path})
    }
    return true
  }
}
const test=document.createElement('canvas').getContext('2d')
map.on('movestart',()=>{generation++;hits=[];clear()})
map.on('moveend',()=>request()())
map.on('click',e=>{
  clear()
  const {x,y}=e.containerPoint
  const ids=hits.filter(row=>test.isPointInPath(row.path,x,y,'evenodd'))
  if(ids.length===1)return select(ids[0].id)
  for(const {id} of ids){
    const b=document.createElement('button')
    b.textContent=id
    b.onclick=()=>select(id)
    choices.append(b)
  }
})
request()()
function filled(x,y){
  const c=stage.querySelector('canvas')
  if(!c)return false
  const p=map.latLngToContainerPoint([y,x]),box=c.getBoundingClientRect()
  return c.getContext('2d').getImageData((p.x-box.left)*c.width/box.width,
    (p.y-box.top)*c.height/box.height,1,1).data[3]>0
}
"""


def run(browser, leaflet, width):
    p = browser.new_page(viewport=dict(width=width, height=700), has_touch=True,
                         device_scale_factor=2, is_mobile=True, service_workers='block')
    errors, requests = [], []
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.on('request', lambda r: requests.append(r.url))
    p.route('**/*', lambda route: route.abort())
    p.set_default_timeout(5000)
    p.set_content(PAGE)
    p.add_script_tag(content=leaflet)
    p.add_script_tag(content=EXPERIMENT)
    ev = p.evaluate

    def touch(x, y, expected=''):
        pos = ev('([x,y])=>map.latLngToContainerPoint([y,x])', [x, y])
        assert 0 <= pos['x'] < width and 0 <= pos['y'] < 360
        p.touchscreen.tap(pos['x'], pos['y'])
        assert ev('detail.value') == expected, (x, y, ev('detail.value'))

    p.wait_for_function('filled(-110,0)&&filled(50,60)&&filled(-30,0)&&!filled(-70,0)')
    assert ev('hits.map(h=>h.id)') == ['A/TEST/1', 'Y/TEST/2']
    assert ev('layer.getLayers().length') == 2
    touch(-110, 0, 'A/TEST/1')
    touch(-70, 0)  # inside the hole
    assert not p.locator('button').count()
    touch(50, 60, 'A/TEST/1')  # separate island, same ID
    touch(30, 20)  # between islands
    touch(12, 0, 'Y/TEST/2')
    touch(-30, 0)
    assert p.locator('button').all_text_contents() == ['A/TEST/1', 'Y/TEST/2']
    p.get_by_role('button', name='Y/TEST/2').tap()
    assert ev('detail.value') == 'Y/TEST/2'
    ev('window.late=request();map.panBy([380,0],{animate:false});true')
    p.wait_for_function('filled(380,0)')
    assert ev('late()') is False and ev('hits.map(h=>h.id)') == ['A/TEST/3']
    assert ev('!detail.value&&!choices.children.length')
    touch(380, 0, 'A/TEST/3')
    ev('map.setView([0,-50],1,{animate:false});true')
    p.wait_for_function('filled(-110,0)&&!filled(-70,0)')
    assert not ev('detail.value')
    touch(-30, 0)
    p.get_by_role('button', name='A/TEST/1').tap()
    assert ev('detail.value') == 'A/TEST/1'
    assert ev('document.documentElement.scrollWidth<=innerWidth')
    assert not errors and not requests, (errors, requests)
    p.close()
    print('PASS synthetic Leaflet canvas', width, 'holes, parts, tap, overlaps, pan, zoom, stale result')


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('dist')
    # The bundled Leaflet distribution is inline in index.html.
    scripts = re.findall(r'<script>(.*?)</script>', (root/'index.html').read_text(), re.S)
    leaflet, = [src for src in scripts if src.startswith('/* @preserve\n * Leaflet ')
                and src.rstrip().endswith('window.L=t});')]
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),
                               args=['--no-sandbox'])
        for width in (320, 390):
            run(b, leaflet, width)
        b.close()
