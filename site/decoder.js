const vectorStyles=[
 ['43_HydrographyPoly_5K','water'],['2_HydroPolyMask','water'],
 ['37_HydroPolygon_1K','water'],['41_RoadPoly(US)_5K','path'],
 ['34_PedNBikePoly_5K','path'],['27_Building(POD)_1K','podium'],
 ['31_RoadPoly(OG)_5K','road'],['30_RoadPoly_5K','road'],
 ['26_Building_1K','building'],['33_Building(OS,TS)_1K','podium'],
 ['22_BuiltStructurePolygon_1K','podium'],['19_RoadPoly(FLY)_5K','flyover']
]
const inks={
 light:{land:'#eef0eb',water:'#acdced',podium:'#e4e7ed',building:'#d9dfe8',edge:'#b8c2d0',road:'#ffffff',path:'#e3dfd6',major:'#b3cbe4',flyover:'#95b5d8',rim:'#aab9c8'},
 dark:{land:'#1b2834',water:'#113d51',podium:'#334252',building:'#415468',edge:'#54697e',road:'#536576',path:'#5e615d',major:'#6383a5',flyover:'#7397be',rim:'#75889b'}
}
function unpackVector(tile){
 const items=[]
 for(const [key,kind] of vectorStyles){
  const layer=tile.layers[key]
  if(!layer)continue
  for(let i=0;i<layer.length;i++){
   const f=layer.feature(i)
   if(f.type!==3)continue
   // LAF is land. BRE and DAM are solid structures, not water.
   if(key==='43_HydrographyPoly_5K'&&f.properties._symbol!==0)continue
   if(key==='37_HydroPolygon_1K'&&f.properties._symbol===0)continue
   const xy=[]
   let left=Infinity,top=Infinity,right=-Infinity,bottom=-Infinity
   for(const ring of f.loadGeometry()){
    for(let n=0;n<ring.length;n++){
     const x=ring[n].x/f.extent,y=ring[n].y/f.extent
     xy.push(n?0:1,x,y)
     left=Math.min(x,left);right=Math.max(x,right);top=Math.min(y,top);bottom=Math.max(y,bottom)
    }
    
   }
   items.push({xy:new Float32Array(xy),left,top,right,bottom,kind:kind==='road'&&f.properties._symbol<=1?'major':kind})
  }
 }
 if(!items.length)throw Error('No supported features')
 return items
}

self.onmessage=async({data:{id,buf,decoder}})=>{
 try{
  const mod=await import('./vector.js?v='+decoder)
  if(!buf)return
  const items=unpackVector(mod.read(new Uint8Array(buf)))
  const coords=new Float32Array(items.reduce((sum,f)=>sum+f.xy.length,0))
  let offset=0
  for(const f of items){coords.set(f.xy,offset);offset+=f.xy.length;f.stop=offset;delete f.xy}
  self.postMessage({id,items,coords},[coords.buffer])
 }catch{self.postMessage({id,error:true})}
}
