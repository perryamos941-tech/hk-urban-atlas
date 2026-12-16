"""Street-number search clues only. Never output ALS points, dwelling data or site guesses."""
from collections import defaultdict
from pathlib import Path
import datetime as dt
import re
import unicodedata
import zipfile

from landmarks import HK, UNSAFE, features, require, validpoint
from research53bc import zone_index

# An ALS archive also contains an independent 3D housing file. features() reads
# only these district-level 2D sources, without extracting any files.
_DISTRICTS = ('central_&_western eastern islands kowloon_city kwai_tsing kwun_tong '
              'north sai_kung sham_shui_po sha_tin southern tai_po tsuen_wan '
              'tuen_mun wan_chai wong_tai_sin yau_tsim_mong yuen_long').split()
_NUM = r'[0-9]{1,5}[A-Z]?'
_DOOR = re.compile(r'(?<![0-9A-Z])(' + _NUM + r')號')
_ENG = re.compile(r'(?<![A-Z0-9])(' + _NUM + r'),?\s+(?=[A-Z])')
_RANGE = re.compile(_NUM + r'(?:\s*號)?\s*(?:[-–—~至及、與和/&]|\b(?:AND|TO)\b|,)\s*' + _NUM)
_LOT = re.compile(r'地段|丈量|政府土地|\b(?:LOTS?|GOVERNMENT LAND)\b|\bD\.\s*D\.')
_PART = re.compile(r'部分|部份|毗連|鄰近|毗鄰|相連|多個|交界|附近|對面|以[東西南北]|旁|地庫|地下|座[0-9]|[0-9]座|'
                   r'\b(?:PORTIONS?|PARTS?|NEAR|BESIDE|ADJACENT|OPPOSITE|JUNCTION|BASEMENT|BLOCKS?|TOWERS?|G/F)\b')
_ROAD = re.compile(r'(?:街|路|道|徑|里|巷|台|坊|圍|廣場|大道[東南西北]|[街路道][東南西北])第?' + _NUM +
                   r'(?:號|[-–—~至及、與和/&，,])')
_ABBR = {'ST': 'STREET', 'RD': 'ROAD', 'AVE': 'AVENUE', 'AV': 'AVENUE', 'LN': 'LANE',
         'DR': 'DRIVE', 'BLVD': 'BOULEVARD', 'PL': 'PLACE', 'CRES': 'CRESCENT',
         'HWY': 'HIGHWAY', 'TER': 'TERRACE', 'SQ': 'SQUARE', 'CT': 'COURT'}
_SHORT = {v: k for k, v in reversed(list(_ABBR.items()))}
_ENG_ROAD = re.compile(r'\b' + _NUM + r',?\s+(?:[A-Z0-9\x27-]+\s+){1,7}(?:' +
                       '|'.join((*_ABBR.keys(), *_SHORT.keys())) + r'|WAY|PATH|WALK)\b')
_TRANSLATE = str.maketrans({'臺':'台', '号':'號', '’':"'", '‘':"'", '＇':"'", '－':'-', '裏':'裏'})

def _clean(s):
    return ' '.join(unicodedata.normalize('NFKC', s or '').translate(_TRANSLATE).upper().split())

def _zh(s):
    return _clean(s).replace(' ', '')

def _en(s):
    return _clean(s).replace("'", '').replace('.', '')

def _stamp(archive, today):
    with zipfile.ZipFile(archive) as z:
        dates = [dt.date(*z.getinfo('als_addresses_('+d+'_district).geojson').date_time[:3])
                 for d in _DISTRICTS]
    # ZIP member dates are packaging evidence only, not a publication date.
    require(today - dt.timedelta(days=155) <= min(dates) and
            max(dates) <= today + dt.timedelta(days=1), 'ALS package age')

class _Streets:
    def __init__(self):
        self.chinese = set()
        self.english = defaultdict(set)
        self.points = defaultdict(set)
        self.translations = defaultdict(set)
        self.ranges = defaultdict(list)
        self.missing = set()
        self.total = 0

    def add(self, f):
        self.total += 1
        a = f['properties']['Address']['PremisesAddress']
        zh = a.get('ChiPremisesAddress', {}).get('ChiStreet', {})
        en = a.get('EngPremisesAddress', {}).get('EngStreet', {})
        name = _zh(zh.get('StreetName'))
        n, end = (_zh(zh.get(k)) for k in ('BuildingNoFrom', 'BuildingNoTo'))
        if not re.fullmatch(r'[一-鿿][一-鿿A-Z-]{1,17}',name) or not re.fullmatch(_NUM,n):
            return
        if UNSAFE.search(name):
            return
        self.chinese.add(name)
        street = _clean(en.get('StreetName'))
        if not re.fullmatch(r"[A-Z][A-Z0-9 .'-]{1,54}",street) or UNSAFE.search(street):
            street = ''
        if street:
            self.english[_en(street)].add(name)
        key = name, n
        if end and n != end:
            if re.fullmatch(_NUM,end):
                self.ranges[name].append(tuple(sorted(_number(v) for v in (n,end))))
            return
        if (en.get('BuildingNoFrom') and n != _zh(en['BuildingNoFrom'])) or (
                en.get('BuildingNoTo') and n != _zh(en['BuildingNoTo'])):
            self.missing.add(key)
            return
        g = f.get('geometry') or {}
        xy = g.get('coordinates')
        if g.get('type') != 'Point' or not isinstance(xy,list) or len(xy)<2 or not validpoint(*xy[:2]):
            self.missing.add(key)
            return
        self.points[key].add(tuple(xy[:2]))
        if street:
            self.translations[key].add(street)

    def cn(self, s):
        hits=[]
        for m in _DOOR.finditer(s):
            prefix = s[:m.start()].removesuffix('第')
            # Prefer the complete street name. Do not chop off the first digit.
            for i in range(max(0,len(prefix)-18),len(prefix)-1):
                name = prefix[i:]
                if name in self.chinese:
                    hits.append((name, m[1]))
                    break
        return hits

    def en(self, s):
        hits=[]
        for m in _ENG.finditer(s):
            words = s[m.end():m.end()+64].split(',')[0].split(' ')[:10]
            for i in range(len(words), 0, -1):
                key = ' '.join(words[:i]).strip()
                roads = self.english.get(key)
                if not roads and i>1:
                    normalized = ' '.join([words[0]]+[_ABBR.get(v,v) for v in words[1:i]])
                    roads = self.english.get(normalized)
                if roads:
                    if i < len(words) and words[i] in ('EAST','WEST','SOUTH','NORTH','CENTRAL','UPPER','LOWER','EXTENSION'):
                        break
                    hits.extend((r,m[1]) for r in sorted(roads))
                    break
        return hits

    def classify(self, address, english, district, lookup):
        z,e = _zh(address), _clean(english)
        if UNSAFE.search(_clean(address)) or UNSAFE.search(e) or re.search('室|樓層|單位|房間',z):
            return None
        zh, en = self.cn(z), self.en(_en(e))
        likely_zh, likely_en = bool(_ROAD.search(z)), bool(_ENG_ROAD.search(e))
        # 'Lots 1, 2 in D.D. 108, Fan Kam Road' contains no house number.
        # Do not interpret a lot, district or permit number as a street address.
        if _LOT.search(z+' '+e) and not (zh or likely_zh):
            return None
        if not (zh or en or likely_zh or likely_en):
            return None
        def result(status):
            return dict(status=status,aliases=[])
        # "Lot 123, 2 Moon Street" contains only one street number.
        # With mixed references, only mark an explicit street range.
        if _LOT.search(z+' '+e):
            for m in _ROAD.finditer(z):
                if any(_RANGE.match(z,i) for i in range(m.start(),m.end()) if z[i].isdigit()):
                    return result('range')
            return result('ambiguous')
        if _RANGE.search(z) or _RANGE.search(e):
            return result('range')
        if len(zh)>1 or len(en)>1 or len(_DOOR.findall(z))>1 or _PART.search(z+' '+e):
            return result('ambiguous')
        if zh and en and zh != en:
            return result('conflict')
        if not (zh or en) or (likely_zh and not zh) or (likely_en and not en):
            return result('unknown')
        name,n = key = (zh or en)[0]
        if key in self.missing:
            return result('unknown')
        if any(lo <= _number(n) <= hi for lo,hi in self.ranges.get(name,())):
            return result('range')
        points = self.points.get(key)
        if not points or district in ('', None, '待核實'):
            return result('unknown')
        if len(points)!=1 or len(self.translations[key])>1:
            return result('ambiguous')
        if lookup(*next(iter(points))) != {district}:
            return result('conflict')
        # Only a validated 2D street + number can become a search synonym.
        value = name+n+'號'
        aliases = [value]
        for road in self.translations[key]:
            if self.english[_en(road)] == {name}:
                aliases.append(n+' '+road)
                short = ' '.join(_SHORT.get(w,w) for w in road.split())
                if short!=road:
                    aliases.append(n+' '+short)
        if any(UNSAFE.search(a) for a in aliases):
            return result('unknown')
        return dict(status='exact',keys=[value],aliases=aliases)

def _number(n):
    return int(n.rstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ')), n[-1] if n[-1].isalpha() else ''

def match(apps, archive, zones, *, today=None):
    """Return zero or one reference classification per application, never a coordinate.

    apps maps an application ID to (Chinese address, English address, district).
    On source drift, raise so the caller can retain the previous verified snapshot.
    """
    _stamp(Path(archive),today or dt.datetime.now(HK).date())
    require(len(zones)==18 and all(k.endswith('區') for k in zones),'ALS district coverage')
    lookup = zone_index(zones)
    streets = _Streets()
    for f in features(archive):
        streets.add(f)
    require(streets.total>=150000 and len(streets.points)>=48000 and len(streets.english)>=2500
            and len(streets.missing)<=len(streets.points)//50, 'ALS coverage drift')
    return {k:r for k,values in apps.items() if (r:=streets.classify(*values,lookup))}
