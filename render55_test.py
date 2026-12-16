"""Render the six poster layouts in Chromium using public-format synthetic fixtures.
Check actual QR modules even without zxing-cpp, then decode the PNG when available.
"""
from base64 import b64decode
from io import BytesIO
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

try:
    import zxingcpp
    from PIL import Image
except ImportError:
    zxingcpp = None

here = Path(__file__).resolve().parent
long_link = ('https://example.invalid/atlas/#atlas=' + 'JF0a' * 120)[:460]

fixture = r"""link=>{
 const t='2026-12-16',center=['臨海新發展區中央公園',22.3,114.1,'屋苑／地標'],m=500
 const g=(type,coordinates)=>({type,coordinates})
 const records=Array.from({length:34},(_,i)=>{
   const end=i===0?t:i<5?'2026-12-21':'2027-03-31'
   const shapes=[
    // A crossing with no interior vertex, two coincident points and a polygon.
    g('LineString',[[114.09,22.301],[114.11,22.301]]),
    g('Point',[114.1,22.3]),g('MultiPoint',[[114.1,22.3]]),
    g('MultiPolygon',[[[[114.098,22.301],[114.099,22.302],[114.098,22.302],[114.098,22.301]]]])
   ]
   return {k:i===1?'cnp':'permits',name:'DEMO-'+(100+i)+'　'+(i===1?'一般建築工程':'電纜及管道'),
     c:i===1?'#823e85':'#b34c16',order:end,sections:[{start:'2026-12-01',end}],
     sub:'工期 2026-12-01 至 '+end,g:[shapes[i]||g('Point',[114.102,22.298])]}
 })
 const credits=['香港特別行政區政府 · DATA.GOV.HK · CSDI · 知識產權','非官方整理 · 路政署','© OpenStreetMap contributors · ODbL 1.0']
 const d={t,metric:'34 筆',title:'工程影響圖',subtitle:'目前有效 · '+t,credits,sources:['噪音許可證 2026-12-16'],
          legend:[['挖掘准許證',33,'#b34c16'],['噪音許可證',1,'#823e85']],period:{x:t,y:t},
          stats:[],records,detail:records}
 const network=[['key',4,null,null,'試驗路',[[114.096,22.302],[114.104,22.302]]]]
 const ctx={center,m,privateNote:'NEVER_INCLUDE_THIS'}
 const opts={time:'now',permits:true,cnp:true,qr:true,qrLabel:'掃碼查看篩選'}
 const proto=CanvasRenderingContext2D.prototype
 const fill=proto.fillText
 proto.fillText=function(s,x,y,...args){
    (this.canvas.paints??=[]).push([String(s),x,y,args[0]])
    return fill.call(this,s,x,y,...args)
 }
 const ck=(ok,msg)=>{if(!ok)throw Error(msg)}
 const run=(o,d)=>{
  const cv=Render55.draw(ctx,o,d,network,link),rows=cv.paints
  const label=rows.find(([s])=>s===o.qrLabel)
  ck(rows.every(([s,x,y])=>x>0&&y>0&&x<cv.width&&y<cv.height&&!s.includes(ctx.privateNote)),'bounds or private note')
  ck(cv.width===(o.wide?1920:1200)&&cv.height===(o.wide?1080:1500),'dimensions')
  const sig=rows.filter(r=>r[2]>=cv.height-80)
  ck(sig.length===3&&sig.every(([s,x,y,w],i)=>s===credits[i]&&x+w<=cv.width&&y<=cv.height-18),'attribution')
  ck(!!label===o.qr,'QR label and setting mismatch')
  if(label){
   const qr=qrcode(0,'M');qr.addData(link);qr.make()
   const n=qr.getModuleCount(),size=o.wide?300:310,step=Math.floor(size/(n+8))
   ck(step>=3,'QR modules too small')
   const baseX=Math.round(label[1]-n*step/2)
   const baseY=Math.round(label[2]-25-size/2-n*step/2)
   const pixels=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data
   for(let i=-4;i<n+4;i++)for(let j=-4;j<n+4;j++){
    const a=baseX+j*step+1,b=baseY+i*step+1
    const dark=pixels[(b*cv.width+a)*4]<100
    ck(dark===(i>=0&&j>=0&&i<n&&j<n&&qr.isDark(i,j)),'QR or quiet zone')
   }
  }
  return {cv,rows}
 }
 window.draw55=(wide,layout)=>{
  const opt={...opts,wide,layout,page:0}
  const {cv,rows}=run(opt,d)
  const lines=rows.map(r=>r[0])
  ck(lines.some(s=>s.includes('12/16–12/23')&&s.includes('5 筆')),'ending window')
  if(layout!=='map'){
   ck(lines.some(s=>s.includes('第 1 / 9 組')),'group count')
   for(let i=1;i<=4;i++){
    ck(lines.filter(s=>s===String(i)).length===2,'marker and item number '+i)
    ck(lines.some(s=>s.includes('DEMO-'+(99+i))),'ordered item '+i)
   }
   const end=Render55.paginate(ctx,{...opt,page:99},d)
   ck(end.first===33&&end.last===34&&end.pages===9&&end.page===8&&end.focus[0]===records[32],'last page')
  }else ck(!lines.some(s=>s.includes(' / 9 組')),'no pagination in map mode')
  return cv.toDataURL().split(',')[1]
 }
 const groups=['房委會','房協','樓宇','道路','行人設施','基建','其他','鐵路示意']
 const dev={...d,title:'未來發展圖',subtitle:'預測及供地紀錄 · 資料 2026-12-16',stats:['預計落成 5 項　供地 1 項','房屋約 12,300 伙','學校 6 項','鐵路示意 · 測試線'],legend:groups.map(n=>[n,1,'#00695c']),detail:[{name:'2029-30 預計落成 2 項',sub:'項目甲、項目乙',c:'#2455bc',members:[records[0],records[3]]}]}
 for(const wide of [true,false])for(const layout of ['map','analysis','all']){
   const opt={...opts,wide,layout,dev:true}
   const {rows}=run(opt,dev)
   ck(rows.some(r=>r[0].includes('12,300 伙')),'housing units missing')
   run({...opt,qr:false},dev)
   run({...opt,qr:false,dev:false},{...d,records:[],detail:[],legend:[]})
 }
}"""

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),
                           args=['--no-sandbox'])
    p = b.new_page()
    p.add_script_tag(path=here/'site/vendor.js')
    projection = (here/'site/plus.js').read_text()
    p.add_script_tag(content=projection[projection.index('function grid04('):projection.index('function distance(r,y,x)')]
                     + "function fmt(n){return n+' m'}")
    p.add_script_tag(path=here/'poster55.js')
    p.evaluate(fixture, long_link)
    for wide in (False, True):
        for layout in ('map', 'all', 'analysis'):
            png = p.evaluate('([w,l])=>draw55(w,l)', [wide,layout])
            if zxingcpp:
                code = zxingcpp.read_barcode(Image.open(BytesIO(b64decode(png))))
                assert code and code.text == long_link, (wide, layout)
    b.close()
print('PASS six poster layouts, page and marker order, crossing/overlap, dates, credits and QR modules',
      '+ decode' if zxingcpp else '(optional decoder unavailable)')
