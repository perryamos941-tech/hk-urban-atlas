// Development display, original QR compatibility and forecast chronology.
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')
global.window=global
require('./dev510.js')
require('./share55.js')

function display(rows){
 const records=rows.map(r=>({name:r.title,sub:r.stage||r.period||'',g:r.g||[]}))
 const d={detail:records,records},before=Share55.stamp(d)
 Dev510.decorate(records,{rows})
 const view=Dev510.grouped(records)
 assert.equal(Share55.stamp(d),before)
 assert.equal(view.length,rows.length)
 assert.equal(new Set(view.map(r=>r.dev510.code)).size,rows.length)
 for(const [i,rec] of records.entries()){
  const r=rows[i],m=rec.dev510
  assert.equal(m.sourceIndex,i)
  assert.equal(rec.name,r.title)
  assert.equal(m.code,'D'+String(i+1).padStart(2,'0'))
  for(const date of [r.start,r.period,...(r.schedule||[]),...(r.events||[]).map(e=>e[0])]){
   if(date)assert.ok(m.date.includes(date),m.date+' missing '+date)
  }
 }
 return view.map(r=>r.dev510)
}
const walk={origin:'walk',category:'walk',districts:['元朗區','屯門區'],stage:'建造中',
 title:'無障礙通道 · HY/2022/15 Provision of Universal Accessibility Facilities at Footbridges, Elevated Walkways and Subways Package 5 - Contract 3 [in Tuen Mun, Yuen Long]'}
const project={origin:'bd',category:'bd',title:'同名樓宇',stage:'圖則獲批 · 進度待更新',events:[['2024-07',53]]}
const input=[
 {...project,pid:'first'},walk,
 {...project,pid:'other',stage:'已申報動工',events:[['2025-11',54],['2025-11',55],['2024-09',53]]},
 {...project,pid:'third',stage:'已申報動工',events:[['2024-11',55],['2025-11',53]]},
 {...project,pid:'different',publisher:'另一來源'},
 {title:'街市',origin:'work',start:'2022-23',period:'2027-28'},
 {title:'供地計劃',origin:'de',period:'2028-29 至 2031-32'},
 {title:'公共房屋',origin:'ho',period:'2029-30'},
 {title:'設施',schedule:['2030-08','2032-08']},
 {...walk,title:walk.title.replace('Contract 3','another project')},
 {...walk,origin:'rd'}, {...walk,districts:['元朗區']}
]
const snapshot=JSON.stringify(input)
const list=display(input)
assert.equal(JSON.stringify(input),snapshot)
assert.deepEqual(list.slice(0,4).map(m=>m.code),['D01','D03','D04','D02'])
assert.deepEqual(list.slice(0,5).map(m=>m.groupKey),['D01','D01','D01','',''])
assert.equal(list[0].date,'2024-07 圖則獲批 · 進度待更新')
assert.equal(list[1].dates.length,3)
assert.ok(list[1].date.includes('另有 1 筆較早紀錄'))
assert.ok(list[1].date.includes('2025-11 獲准施工'))
assert.ok(list[1].date.includes('2025-11 已申報動工'))
assert.ok(list[2].date.includes('2024-11 已申報動工'))
assert.ok(!list[2].date.includes('2025-11 已申報動工'))
assert.equal(list[3].name,'無障礙通道改善（跨區） · HY/2022/15')
assert.equal(list[3].date,'建造中 · 年期待定')
assert.equal(list[5].range,'預計動工 2022-23 · 預計落成 2027-28')
assert.equal(list[6].range,'預計供地 2028-29 至 2031-32')
assert.equal(list[7].range,'預計落成 2029-30')
assert.equal(list[8].date,'預計啟用 2030-08、2032-08')
assert.equal(list[9].name,input[9].title)
assert.equal(list[10].name,walk.title)
assert.equal(list[11].name,'無障礙通道改善 · HY/2022/15')
console.log('PASS identity, QR, stage dates, amendments, related rows, works and land timing')

if(process.argv[2]){
 const rows=JSON.parse(fs.readFileSync(path.join(process.argv[2],'projects.json'),'utf8')).records
 const view=display(rows)
 const shortened=view.filter(m=>m.name!==rows[m.sourceIndex].title)
 for(const m of shortened){
  const row=rows[m.sourceIndex]
  assert.equal(row.origin,'walk')
  assert.ok(row.title.includes(m.name.split(' · ').at(-1)))
  assert.ok(row.title.includes('Provision of Universal Accessibility Facilities'))
 }
 const groups=new Map()
 for(const m of view)if(m.groupKey){
  const row=rows[m.sourceIndex]
  assert.equal(row.origin,'bd')
  const name=row.title.replace(/\s+/gu,' ').trim()
  if(!groups.has(m.groupKey))groups.set(m.groupKey,name)
  assert.equal(groups.get(m.groupKey),name)
 }
 console.log('PASS all development events and dates',rows.length,'records,',shortened.length,'short contracts,',groups.size,'same-name groups')
}
