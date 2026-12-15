"""Original fact index. Departmental pages are references, not a scraping feed."""
HY='https://www.hyd.gov.hk/tc/our_projects/railway_projects/'
G='https://www.info.gov.hk/gia/general/'
blue=G+'202401/10/P2024011000610.htm'
policy=G+'202609/16/P2026091600273.htm'
north=G+'202611/10/P2026111000471p.htm'
def baseline():
 result={}
 def add(k,name,kind,phase,year,milestone,stations,aliases='',eid='',source=None,parent=''):
  result[k]=dict(id=k,name=name,kind=kind,phase=phase,year=year,milestone=milestone,stations=stations.split(),aliases=aliases.split('|') if aliases else [],eia=eid,source=source or HY+k+'/index.html',parent=parent,history=[],events=[])
 add('kt','古洞站','station','build',2027,'預計投入服務','古洞','Kwu Tung Station|KTU',source=HY+'nol/index.html',parent='北環線項目')
 add('nol','北環線主線','line','build',2034,'目標於該年或之前開通','凹頭 牛潭尾 新田','Northern Link Main Line|NOL|北環綫主綫','EIA-301/2023',north,'北環線項目')
 add('spur','北環線支線','cross','build',2034,'目標於該年或之前開通','洲頭 河套','Northern Link Spur Line|NOL Spur Line',source=north,parent='北環線項目')
 add('hsk','洪水橋站','station','build',2030,'預計竣工','洪水橋','Hung Shui Kiu Station|HSK')
 add('sho','小蠔灣站','station','build',2030,'預計主體結構大致完成','小蠔灣','Siu Ho Wan Station','EIA-253/2017')
 add('tcle','東涌線延線','line','build',2029,'預計竣工','東涌東 東涌西','Tung Chung Line Extension|TCLE','EIA-277/2021')
 add('tmse','屯門南延線','line','build',2030,'預計竣工','第16區 屯門南','Tuen Mun South Extension|TMSE|屯門南延伸線','EIA-279/2022')
 add('psk','白石角站','station','plan',2033,'目標於該年或之前開通','白石角','Pak Shek Kok Station|PSK')
 add('hswrl','港深西部鐵路（洪水橋至前海）','cross','plan',2035,'目標開通','洪水橋 廈村 流浮山','港深西部鐵路|Hong Kong Shenzhen Western Rail Link|HSWRL',source=G+'202612/11/P2026121100255.htm')
 add('silw','南港島線（西段）','green','plan',2034,'目標於該年或之前開通','黃竹坑 香港仔 田灣 華貴 華富 數碼港 瑪麗醫院 香港大學','南港島線西段|South Island Line West|SILW')
 add('sgmts_ek','東九龍智慧綠色集體運輸系統','green','plan',2033,'目標於該年或之前通車','彩虹東 彩雲 順利 順安 秀茂坪 寶達 馬游塘 藍田北 油塘東','東九龍線|East Kowloon')
 add('tkolse','將軍澳線南延線','line','plan',2034,'至 2038 年間目標開通','將軍澳第137區','Tseung Kwan O Line Southern Extension|TKOLSE|將軍澳綫南延')
 add('kai','啟德智慧綠色集體運輸系統','green','plan',2031,'目標落成','啟德車站廣場 啟德體育園 承豐道公園 啟德空中花園 承景街 啟德郵輪碼頭','啟德智慧綠色集體運輸|Kai Tak',source=policy)
 add('hgreen','洪水橋／廈村智慧綠色集體運輸系統（第一階段）','green','plan',2031,'目標第一階段落成','','洪水橋／廈村新發展區智慧綠色集體運輸系統|洪水橋智慧綠色集體運輸系統',source=policy)
 for k,n in [('east','北環線東延線'),('nent','新界東北線'),('central','中鐵線'),('west','港島西至洪水橋鐵路')]:
  add(k,n,'line','study',None,'','',source=blue)
 result['hswrl']['events']=[['2026-12-11','鐵路方案刊憲',result['hswrl']['source']]]
 result['spur']['events']=[['2026-09-18','方案獲授權',G+'202609/18/P2026091800205.htm'],['2026-11-10','全線項目協議',north]]
 result['nol']['events']=[['2026-11-10','全線項目協議',north]]
 return result
