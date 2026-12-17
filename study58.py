"""V0.5.8-F. Isolated aggregate study, never part of the site or an export.

Default: replay only published textual lot evidence. Optional --probe: two
LandsD Building tables without geometry. Never send a case or lot to a server.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

BASE = ('https://portal.csdi.gov.hk/csdi-webpage/file-api?'
        'dataset_id=landsd_rcd_1637211194312_35158&format=geojson&layer_name=')
LOTS, LINKS = 'BuildingLotNoInfo', 'BuildingRelateOPStructure'
FIELDS = ('Section1', 'SubSection1', 'Section2', 'SubSection2', 'Section3',
          'SubSection3', 'Section4', 'ExtPortion', 'MiscNo')
# A deliberately narrow subset of the reviewed series in the snapshot.
# Do not fold regional DD suffixes, government allocations or tenancies into LOT.
WHOLE = re.compile(r'(?:(?:DD|SD) [1-9][0-9]* LOT|FSSTL|RBL|AIL|IL|MWL|TCTL|KIL|NKIL|'
                   r'STTL|CPTL|TMTL|PSIL|TSWTL|TYTL|YLTL|SKWIL|KTIL) [1-9][0-9]*[A-Z]?')
EXCLUDE = re.compile(r'政府土地|官地|部[份分]|多個地段|樓層|地庫|地下|平台|[0-9一二三四五六七八九十]樓')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique_pairs(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, 'duplicate field')
        result[k] = v
    return result


def quarter(q):
    require(re.fullmatch(r'\d{4}[1-4]', q), 'quarter')
    return int(q[:4])*4+int(q[-1])


def parent(key):
    return re.split(r' S\.| RP\b', key, 1)[0]


def cohort(db, evidence, zones):
    """Rebuild the 0.5.7 screen; keep exact-key and common-parent checks separate."""
    items = db['items']
    ids = {row[0] for row in items}
    require(len(ids) == len(items) and evidence.keys() <= ids, 'inconsistent cases')
    end = quarter(db['through'][0])
    require(end == max(quarter(r[4][-1][3]) for r in items), 'period mismatch')
    full, mentions, parents = Counter(), Counter(), defaultdict(set)
    for ident, e in evidence.items():
        lot = e.get('lot', {})
        aliases = lot.get('aliases', [])
        require(len(aliases) % 2 == 0, 'missing bilingual alias')
        mentions.update(set(aliases[::2]))
        for key in aliases[::2]:
            parents[parent(key)].add(ident)
        if lot.get('status') in ('single', 'multi'):
            keys = lot['keys']
            require(keys == aliases[::2] and len(set(keys)) == len(keys) == lot['count']
                    and len(keys) > 0 and (lot['status'] == 'single') == (len(keys) == 1),
                    'inconsistent full lot')
            full.update(keys)
    tally, whole_districts = Counter(), Counter()
    groups = {'singleWhole': [], 'pilotWhole': []}
    for ident, address, tags, district, events, *_ in items:
        ref = evidence.get(ident, {})
        lot = ref.get('lot', {})
        if lot.get('status') != 'single' or district not in zones:
            continue
        key, = lot['keys']
        whole = bool(WHOLE.fullmatch(key))
        if whole and not EXCLUDE.search(address):
            groups['singleWhole'].append(key)
        if full[key] != 1 or re.search(r'政府土地|部[份分]|多個地段', address):
            continue
        _, section, decision, q = events[-1]
        if not (ident.startswith('A/') and section == '16' and end-8 < quarter(q) <= end
                and decision in ('yes', 'cond', 'partial', 'temp')):
            continue
        tally['initial'] += 1
        if mentions[key] != 1:
            tally['aliasConflict'] += 1
            continue
        tally['cohort'] += 1
        tally['temporary'] += decision == 'temp'
        tally['repeatHearing'] += len(events) > 1
        tally['ambiguousDoor'] += ref.get('door', {}).get('status') == 'ambiguous'
        tally['relatedParent'] += len(parents[parent(key)]) > 1
        tally['hasSection'] += ' S.' in key
        tally['hasRemainder'] += key.endswith(' RP')
        if not whole or EXCLUDE.search(address):
            tally['held'] += 1
            continue
        groups['pilotWhole'].append(key)
        tally['pilotWhole'] += 1
        tally['wholeTemporary'] += decision == 'temp'
        tally['wholeHousing'] += '住宅' in tags
        tally['wholeCare'] += '安老' in tags
        whole_districts[district] += 1
    return dict(counts=dict(tally), byDistrict=dict(whole_districts),
                controlApplications=len(groups['singleWhole']),
                controlKeys=len(set(groups['singleWhole']))), groups


def audit(root):
    hashes = json.loads((root/'release.json').read_bytes(), object_pairs_hook=unique_pairs)['files']

    def read(file):
        b = (root/file).read_bytes()
        require(sha256(b).hexdigest() == hashes[file], 'release hash mismatch')
        return json.loads(b, object_pairs_hook=unique_pairs)

    db, evidence = read('planning.json'), read('evidence53.json')
    zones = read('start.json')['zones']
    require(len(zones) == 18 and '待核實' not in zones, 'district list')
    result, groups = cohort(db, evidence['rows'], zones)
    result.update(through=db['through'][0], lotChecked=evidence['meta']['lot']['checked'],
                  lotState=evidence['meta']['lot']['state'], publicGeometry=False,
                  export=False, planningSha=hashes['planning.json'], lotSha=hashes['evidence53.json'])
    return result, groups


def key_of(row):
    """Normalise only complete designations. Missing fields must not mean null."""
    fields = ('DDSDType', 'DDSDNo', 'LotType', 'LotNo') + FIELDS
    require(all(f in row for f in fields), 'building lot table schema')
    require(all(row[f] is None or type(row[f]) in (int, str) for f in fields), 'lot field type')
    if any(row[f] not in (None, '') for f in FIELDS):
        return None
    prefix, number, series, no = (str(row[f]).strip().upper() if row[f] is not None else ''
                                  for f in fields[:4])
    if series == 'LOT':
        if prefix not in ('DD', 'SD') or not number:
            return None
        result = f'{prefix} {number} LOT {no}'
    else:
        if prefix or number:
            return None
        result = f'{series} {no}'
    return result if WHOLE.fullmatch(result) else None


def structure(row):
    i = row.get('BuildingStructureID')
    require(type(i) in (int, str) and re.fullmatch('[1-9][0-9]*', str(i)), 'building structure ID')
    return str(i)


def compare(groups, lots, relations):
    """Test one-to-one links in BOTH directions before reporting counts only."""
    wanted = {k for g in groups.values() for k in g}
    matches = defaultdict(set)
    per_structure, reverse = Counter(), Counter()
    buildings = defaultdict(set)
    count, complete = 0, 0
    for row in lots:
        count += 1
        ident, key = structure(row), key_of(row)
        per_structure[ident] += 1  # include other, partial and extended lots too
        if key:
            complete += 1
        if key in wanted:
            matches[key].add(ident)
    joined = set().union(*matches.values())
    rel_count = 0
    for row in relations:
        rel_count += 1
        ident, uid = structure(row), row.get('BuildingCSUID')
        require(isinstance(uid, str) and uid and uid == uid.strip(), 'building relation schema')
        reverse[uid] += 1
        if ident in joined:
            buildings[ident].add(uid)

    def category(key):
        ids = matches[key]
        if not ids:
            return 'notFound'
        if len(ids) != 1:
            return 'multipleStructures'
        ident, = ids
        if per_structure[ident] != 1:
            return 'otherLotRows'
        links = buildings[ident]
        if not links:
            return 'noBuildingLink'
        if len(links) != 1 or reverse[next(iter(links))] != 1:
            return 'otherBuildingLinks'
        return 'oneToOneTextOnly'

    return dict(lotRows=count, completeRows=complete, relationRows=rel_count,
                applications={name:dict(Counter(map(category, keys))) for name, keys in groups.items()})


def rows(path, layer):
    # Bounded research files only. A clipped result, extra page, renamed table
    # or non-null geometry invalidates the entire comparison.
    require(layer in (LOTS, LINKS), 'unapproved table')
    obj = json.loads(path.read_bytes(), object_pairs_hook=unique_pairs)
    require(obj.get('name') == layer and obj.get('type') == 'FeatureCollection'
            and isinstance(obj.get('features'), list) and 'bbox' not in obj, 'wrong table')
    require(10000 <= len(obj['features']) <= 500000, 'unexpected table size')
    for feature in obj['features']:
        require(feature['type'] == 'Feature' and feature['geometry'] is None and
                isinstance(feature['properties'], dict), 'not a non-spatial table')
        yield feature['properties']


def probe(groups):
    with TemporaryDirectory() as folder:
        hashes = {}
        for name in (LOTS, LINKS):
            path = Path(folder)/name
            subprocess.run(['curl','--disable','--proto','=https','--proto-redir','=https',
                            '--max-redirs','3','--connect-timeout','8','--max-time','45',
                            '--max-filesize','160000000','--fail','--silent','--location',
                            '--output', str(path), BASE+name], check=True, timeout=50)
            require(1_000_000 < path.stat().st_size <= 160_000_000, 'size')
            hashes[name] = sha256(path.read_bytes()).hexdigest()
        result = compare(groups, rows(Path(folder)/LOTS, LOTS), rows(Path(folder)/LINKS, LINKS))
        require(result['completeRows'] > 0, 'no unambiguous whole-lot representation')
        return dict(result, hashes=hashes, publicGeometry=False, export=False)


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('root', type=Path)
    args.add_argument('--probe', action='store_true')
    options = args.parse_args()
    result, groups = audit(options.root)
    print('F text audit', json.dumps(result, ensure_ascii=False, sort_keys=True))
    if options.probe:
        print('Source: CSDI Portal, HKSAR Government / Lands Department. All rights of owners acknowledged.')
        try:
            if result['lotState'] != 'ok':
                raise ValueError('stale lot source')
            print('F OP comparison', json.dumps(probe(groups), sort_keys=True))
        except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError) as err:
            # Do not log provider payloads or identifiers.
            print('F OP comparison unavailable; no match inferred', type(err).__name__,
                  str(err)[:65] if type(err) is ValueError else '')
