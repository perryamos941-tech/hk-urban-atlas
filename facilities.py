"""Conservative bilingual rules on project scope, never on addresses."""
import re,unicodedata
RULES={
'青少年服務':r'青少年服務中心|青少年綜合服務中心|youth service cent(?:re|er)',
'長者居所':r'長者住宅|長者住屋|senior citizen residence',
'社區醫療大樓':r'醫療大樓|臨床大樓|clinical (?:building|block)',

'零售店舖':r'零售店舖|\bretail(?= \(phase)|零售商舖|零售設施|零售單位|\bretail (?:shops?|facilities|units?|outlets?)\b|\bshops?\b(?! and services)',
'辦公樓宇':r'辦公大樓|辦公樓宇|寫字樓|\boffice (?:building|tower|development)s?\b',
'酒店設施':r'酒店發展|旅館建築|\bhotels?\b',
'復康服務':r'綜合復康服務|復康中心|rehabilitation cent(?:re|er)',
'長者中心':r'長者服務中心|elderly service cent(?:re|er)|長者鄰舍中心|長者地區中心|neighbou?rhood elderly cent(?:re|er)|district elderly cent(?:re|er)',
'幼兒教育':r'幼稚園暨幼兒中心|kindergarten.cum.child care cent(?:re|er)',
'康樂中心':r'康樂中心|recreation cent(?:re|er)',
'物流倉儲':r'物流中心|物流大樓|\blogistics cent(?:re|er)|\bwarehouses?\b',
'安老院舍':r'安老院舍|護理安老宿位|安老院|護老院|護理安老院|老人院|安老服務大樓|\bRCHEs?\b|(?:residential care homes?|homes?) for (?:the )?elderly|aged home',
'長者日間護理':r'長者日間護理|day care cent(?:re|er)s? for (?:the )?elderly',
'幼兒服務':r'幼兒中心|托兒所|child ?care cent(?:re|er)',
'社福':r'社會福利設施|福利設施|社福設施|復康中心|殘疾人士院舍|social welfare facilities|day activity centre',
'商場':r'商場|購物中心|購物商場|商業購物中心|shopping (?:mall|centre|center)',
'街市':r'街市|零售市場|public market|wet market',
'幼稚園':r'幼稚園(?!教育中心)|kindergarten',
'補習學校':r'補習學校|tutorial school',
'殘疾人士院舍':r'殘疾人士院舍|residential care home for (?:persons|people) with disabilities',
'學校':r'小學|中學|特殊學校|學校|\bschool\b',
'大專院校':r'大學|專上學院|university|college campus',
'學生宿舍':r'學生宿舍|student (?:hostel|accommodation|residence)',
'醫院':r'醫院|\bhospital\b',
'診所及健康中心':r'診所|健康院|康健綜合|母嬰健康|診療所|\bclinic\b|health cent(?:re|er)',
'公園及休憩用地':r'公園|公眾休憩用地|休憩用地|public open space|public park',
'體育設施':r'體育館|運動場|體育設施|球場|游泳池|sports (?:centre|ground|complex)',
'圖書館':r'圖書館|public library',
'社區設施':r'社區會堂|社區中心|社區綜合大樓|community (?:hall|centre|center)',
'文化設施':r'文化中心|文化體驗館|文化綜合|博物館|文物修復資源中心|cultural centre',
'公共交通交匯處':r'公共運輸交匯處|公共交通交匯處|(?:public )?transport interchange|巴士總站|bus terminus',
'公眾停車場':r'公眾停車場|公共停車場|public (?:car park|parking)',
'消防救護':r'消防局|救護站|fire station|ambulance depot',
'殯葬':r'火葬場|骨灰安置所|靈灰安置所|殮房|columbarium|crematorium'}
EXCLUDE=r'近.{0,8}(?:醫院|游泳池|公園|學校)|連接|以配合|現有|現時|原有|鄰近|毗鄰|附近|旁邊|鄰接|取消|拆卸|不設|不包括|不包含|不提供|未有|已落成|已啟用|已開幕|已開業|已投入服務|existing|adjacent|nearby|near |excluding|without|demolition|completed|conversion of|change of use from'
KEEP={'住宅','商業','酒店','工業','辦公室','數據中心'}
def identify(text):
 text=unicodedata.normalize('NFKC',text or '')
 if '改劃為' in text:text=text.rsplit('改劃為',1)[1]
 out={}
 for part in re.split(r'[。;\n]',text):
  if re.search(EXCLUDE,part,re.I):continue
  for name,pat in RULES.items():
   m=re.search(pat,part,re.I)
   if name in ('酒店設施','物流倉儲','辦公樓宇','零售店舖') and re.search(r'guard (?:room|house)|plant room|link bridge|footbridge|canopy|transformer|substation|access road|demolish|ancillary to|附近|附屬於',part,re.I):continue
   if name in ('零售店舖','辦公樓宇','酒店設施','物流倉儲') and re.search(r'work ?shop|repair|改裝|temporary|臨時|擬議略為放寬|private club|site office|office of|轉作|shop and services',part,re.I):continue
   if not m or re.match(r'路|道|街|徑|旁|附近|對面|站外|以[東南西北]| road| street| lift tower| vie tank',part[m.end():],re.I):continue
   if name=='學校' and re.search('補習學校|騎術學校|駕駛學校|tutorial school|riding school',part,re.I):continue
   if name=='大專院校' and re.search('大學.*宿舍|university.*hostel',part,re.I):continue
   if name=='公園及休憩用地' and '私人休憩' in part:continue
   out.setdefault(name,m[0])
 return out
def apply(r):
 kind=r['category'];facts={}
 if kind=='ac':src=[('工程名稱',r['title']),('建築類型',r.get('buildingType',''))]
 elif kind=='bd':src=[('樓宇用途',r['label'])]
 elif kind=='mall':src=[('房委會興建中名單',r['title'])]
 else:src=[]
 if r.get('caseUse') and kind=='tp':src.append(('申請用途',r['caseUse']))
 for field,text in src:
  for k,v in identify(text).items():facts.setdefault(k,[field,v])
 if kind=='mall':facts={'商場':['房委會興建中名單',r['title']]}
 if kind=='bd' and r['title'].split(' · ')[0] not in KEEP|set(facts):
  r['title']=(next(iter(facts),'新建樓宇'))+' · '+r['title'].split(' · ',1)[-1]
 if facts:r['facilities']=facts
 else:r.pop('facilities',None)
 r['tags']=[x for x in r.get('tags',[]) if x in KEEP]+list(facts)
