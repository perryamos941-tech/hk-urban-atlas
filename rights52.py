"""Scope credits to each public data copy without changing the observation store."""
from pathlib import Path
import json
from functools import lru_cache
from catalogue52 import DATASETS, read
BASE='https://data.gov.hk/tc-data/dataset/'
TERMS='https://data.gov.hk/tc/terms-and-conditions'
CSDI='https://portal.csdi.gov.hk/csdi-webpage/doc/TNC'
ODBL='https://www.openstreetmap.org/copyright'
CREDIT='資料來源及知識產權歸屬：香港特別行政區政府、香港房屋協會及相關機構 · DATA.GOV.HK 資料一線通、空間數據共享平台 CSDI。本站整理。'
OPEN='© OpenStreetMap contributors · ODbL 1.0 · '+ODBL
REG=json.loads(Path('registry.json').read_bytes())
EXTRA={
 'permits':('路政署','hk-hyd-xpmsteam-xpms-data'),
 'closures':('運輸署','hk-td-tis_22-traffic-notices'),
 'roadworks':('運輸署','hk-td-tis_18-roadworks-location'),
 'lot_reference':('地政總署','hk-landsd-openmap-landsd-lot'),
 'als':('數字政策辦公室','hk-dpo-als_01-als'),
 'zones':('民政事務總署','hk-had-json1-hong-kong-administrative-boundaries'),
 'cnp':('環境保護署','hk-epd-rngteam-issued-construction-noise-permit'),
 'eia':('環境保護署','hk-epd-tnteameiao-eia'),
 **{k:('城市規劃委員會',v)for k,v in DATASETS.items()}}
@lru_cache(None)
def index():
 sources={k:{t:r[t]for t in ('provider','url','terms','scope')} for k,r in REG.items() if r['status']=='APPROVED'}
 assert len(sources)==len(REG)
 for k,(provider,slug)in EXTRA.items():
  sources[k]=dict(provider=provider,url=BASE+slug,terms=[TERMS,CSDI]if k in ('permits','roadworks','cnp','eia','lot_reference')else [TERMS])
 for k,r in json.loads(Path('lands.json').read_bytes()).items():
  sources[k]=dict(provider='地政總署',url=r['dataset'],terms=[TERMS,CSDI])
 sources['rail-news']=dict(provider='政府新聞處',url='https://www.info.gov.hk/gia/rss/general_zh.xml',terms=[TERMS])
 sources['osm']=dict(provider=OPEN,url='https://download.geofabrik.de/asia/china/hong-kong.html',terms=[ODBL,'https://opendatacommons.org/licenses/odbl/1-0/'])
 import extra511
 sources.update(extra511.catalogue())
 for k,v in read().items():sources[k]['resources']=v
 return dict(credit=CREDIT+' '+OPEN,sources=sources,scope='城規會僅用已核對的季度 XML；不含申請 GIS 地界。地圖底圖服務另見站內條款。')
def public(name,d):
 tag='permits' if name.startswith('xp') else 'north' if name=='regions' else name
 if tag in ('permits','closures','north','zones','landmarks'):
  if tag=='landmarks':tag='als'
  src=index()['sources'][tag]
  value=dict(zones=d) if name=='zones' else dict(items=d) if isinstance(d,list) else dict(d)
  value.setdefault('credit','資料來源及知識產權歸屬：香港特別行政區政府、'+src['provider']+'及相關機構 · DATA.GOV.HK'+('、空間數據共享平台 CSDI' if CSDI in src['terms'] else ''))
  value.setdefault('source',src['url'])
  value.setdefault('terms',src['terms'])
  return value
 if name in ('start','replay','health5','projects','changes','environment-meta'):
  return dict(d,credit=CREDIT+(' '+OPEN if name in ('start','health5') else ''),source='sources52.json',terms=[TERMS,CSDI])
 return d
