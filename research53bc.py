"""Aggregate-only V0.5.3 B/C diagnostics for an existing, authorised Atlas build.

Usage: python research53bc.py dist > /tmp/research53bc.json
Read-only. No network, runtime dependencies, raw address output or coordinate export.
A candidate token is not a verified lot, a project identifier, or a site location.
"""
from collections import Counter, defaultdict
from pathlib import Path
import argparse, hashlib, json, re, unicodedata


CORE = {'住宅', '安老', '學校', '醫療', '商場'}
ENDED = {'withdraw', 'expired', 'no'}
# Parse one number, one D.D. and a complete optional subdivision/remainder suffix.
DD = re.compile(r'丈量約份第?([0-9]{1,4})約(?:內的|的|內)?地段第?([0-9]{1,5})號')
SUFFIX = re.compile(r'(?:[A-Z]{1,3}分段(?:第?[0-9]{1,4}小分段)?)?(?:餘段)?')
RISK = re.compile(r'部分|部份|毗連|鄰近|毗鄰|相連|政府|多個|交界|附近|對面|以[東西南北]|旁|、|及|暨|或|至|[-–／/]|[與和]第')
DOOR = re.compile(r'([一-鿿][一-鿿A-Z-]{1,17})([0-9]{1,5}[A-Z]?)號')


def norm(x):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', x)).upper().replace('臺', '台')


def lot(address):
    """Return a broad DD-number key, and a stricter, single-lot text key if possible."""
    m = DD.search(address)
    if not m:
        return None, None
    key = tuple(map(int, m.groups()))
    tail = address[m.end():]
    if (not all(key) or address.count('地段') != 1 or address.count('丈量') != 1
            or RISK.search(address) or not SUFFIX.fullmatch(tail)
            or re.search(r'[0-9]|政府', address[:m.start()])):
        return key, None
    return key, (*key, tail)


def other_lot(s):
    # Wider lexical probe only. An official prefix-table match would still be needed.
    if '丈量' in s or s.count('地段') != 1 or RISK.search(s):
        return False
    m = re.search(r'(?:內|内|市|郊建屋)地段第?[0-9]{1,5}號', s)
    return bool(m and SUFFIX.fullmatch(s[m.end():]))


def inside(x, y, ring):
    yes = False
    a, b = ring[-1][:2]
    for pos in ring:
        c, d = pos[:2]
        if (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a:
            yes = not yes
        a, b = c, d
    return yes


def zone_index(zones):
    idx = []
    for name, geom in zones.items():
        assert geom['type'] in ('Polygon', 'MultiPolygon')
        polygons = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']
        for rings in polygons:
            xs, ys = zip(*(p[:2] for p in rings[0]))
            idx.append((name, (min(xs), min(ys), max(xs), max(ys)), rings))

    def lookup(x, y):
        return {name for name, (w, s, e, n), rings in idx
                if w <= x <= e and s <= y <= n and inside(x, y, rings[0])
                and not any(inside(x, y, hole) for hole in rings[1:])}
    return lookup


def make_index(rows):
    # Require an exact HK street and complete building number including any suffix.
    idx = defaultdict(set)
    for i, row in enumerate(rows):
        for chunk in row[4].split(' · '):
            alias = norm(chunk)
            if DOOR.fullmatch(alias):
                idx[alias].add(i)
    return idx


def hits(s, idx):
    # At each number consider every possible street suffix, then require uniqueness.
    matched = set()
    for m in re.finditer(r'[0-9]{1,5}[A-Z]?號', s):
        for i in range(max(0, m.start() - 18), m.start() - 1):
            key = s[i:m.end()]
            if key in idx:
                matched.add(key)
    return matched


def summarise(rows):
    return {
        'cases': len(rows),
        'lot_mentions': sum(r['mentioned'] for r in rows),
        'dd_number': sum(bool(r['dd']) for r in rows),
        'single_dd_text': sum(bool(r['strict']) for r in rows),
        'urban_pattern': sum(r['urban'] for r in rows),
        'name_only_candidate': sum(r['ename'] for r in rows),
        'door_in_aliases': sum(bool(r['door']) for r in rows),
        'one_door_result': sum(r['door'] == 1 for r in rows),
        'single_door_same_district': sum(r['c'] for r in rows),
        'b_or_c_text': sum(bool(r['strict'] or r['c']) for r in rows),
        'expanded_text': sum(bool(r['strict'] or r['c'] or r['urban'] or r['ename']) for r in rows),
        'bd_link_hint': sum(r['bd'] for r in rows)
    }


def assess(data, places, zones):
    by_district = zone_index(zones)
    aliases = make_index(places)
    names = defaultdict(set)
    for i, row in enumerate(places):
        name = norm(row[0])
        if re.fullmatch('[一-鿿]{4,18}', name):
            names[name].add(i)
    samples = []
    for rec in data['items']:
        _, address, labels, district, events, _, bdevents = rec
        assert events and district in set(zones) | {'待核實'}
        s = norm(address)
        dd, strict = lot(s)
        tagged = {s[i:j] for i in range(len(s)) for j in range(i + 4, min(i + 18, len(s)) + 1)
                  if s[i:j] in names}
        ename = False
        if len(tagged) == 1 and not RISK.search(s):
            candidates = names[next(iter(tagged))]
            if len(candidates) == 1:
                row = places[next(iter(candidates))]
                ename = by_district(row[2], row[1]) == {district}
        matched = hits(s, aliases)
        idx = set().union(*(aliases[m] for m in matched))
        c = False
        if (len(matched) == len(idx) == 1 and not RISK.search(s)
                and not re.search('地段|丈量|地庫|樓層', s)
                and len(re.findall(r'[0-9]+[A-Z]?號', s)) == 1):
            row = places[next(iter(idx))]
            c = by_district(row[2], row[1]) == {district}
        samples.append(dict(dd=dd, strict=strict, urban=other_lot(s), ename=ename, mentioned=bool(re.search('地段|丈量', s)),
                            door=len(idx), c=c, bd=bool(bdevents), labels=set(labels),
                            district=district, retain=events[-1][2] not in ENDED,
                            new=all(e[3] == data['through'][0] for e in events),
                            recent=events[-1][3] == data['through'][0]))
    eligible = [r for r in samples if r['retain']]
    core = [r for r in eligible if CORE & r['labels']]
    groups = {
        'all': samples, 'without_ended': eligible, 'core': core,
        'core_excluding_small': [r for r in core if '小型屋宇' not in r['labels']],
        'core_plus_welfare': [r for r in eligible if (CORE | {'福利'}) & r['labels']],
        'latest_new_core': [r for r in core if r['new']],
        'latest_quarter_only': [r for r in samples if r['new']],
        'latest_quarter_decisions': [r for r in samples if r['recent']]
    }
    for label in ['住宅', '小型屋宇', '分層／私人住宅', '安老', '學校', '醫療', '福利']:
        groups[label] = [r for r in eligible if label in r['labels']]

    # Count collisions for distinct sections under one base number, and repeated
    # applications on the same full text key. Neither necessarily means a real error.
    strict_keys = Counter(r['strict'] for r in samples if r['strict'])
    children = defaultdict(set)
    for dd, no, suffix in strict_keys:
        children[(dd, no)].add(suffix)
    forks = {k for k, sfx in children.items() if len(sfx) > 1}
    ambiguous = sum(r['dd'] in forks for r in samples if r['strict'])
    # Negative controls: change only the house number by one, holding the street fixed.
    # An exact but incorrect door giving one estate is a false unique return for the
    # original key. This deliberately does not measure spatial accuracy.
    unique = [k for k, inds in aliases.items() if len(inds) == 1]
    numeric = [k for k in unique if DOOR.fullmatch(k)[2].isdigit()]
    spurious = 0
    changed_name = 0
    for k in numeric:
        street, num = DOOR.fullmatch(k).groups()
        bad = street + str(int(num) + 1) + '號'
        if bad != k and len(aliases.get(bad, ())) == 1 and aliases[bad] != aliases[k]:
            spurious += 1
            a, b = (places[next(iter(aliases[token]))] for token in (k, bad))
            if norm(a[0]) != norm(b[0]):
                changed_name += 1
    report = dict(
        through=data['through'], groups={k: summarise(rows) for k, rows in groups.items()},
        districts={k: summarise([r for r in samples if r['district'] == k])
                   for k in sorted(set(zones) | {'待核實'})},
        district_core={k: summarise([r for r in core if r['district'] == k])
                       for k in sorted(set(zones) | {'待核實'})},
        collisions=dict(
            strict_dd_text_keys=len(strict_keys),
            same_key_multiple_applications=sum(n > 1 for n in strict_keys.values()),
            cases_sharing_key=sum(n for n in strict_keys.values() if n > 1),
            base_keys_with_different_suffixes=len(forks), cases_in_forks=ambiguous,
            exact_doors=len(aliases), ambiguous_doors=len(aliases) - len(unique),
            control_plus_one=len(numeric), other_unique_row=spurious, named_differently=changed_name
        )
    )
    assert len({r[0] for r in data['items']}) == len(samples)
    assert len(zones) == 18 and sum(v['cases'] for v in report['districts'].values()) == len(samples)
    assert all(g['b_or_c_text'] <= g['cases'] for g in report['groups'].values())
    return report


def rebuild(source, scenario, hashes):
    """Remove events before grouping. Never infer past addresses from the latest case."""
    from planning import group, district
    def original(name):
        b = (source / (name + '.json')).read_bytes()
        hashes['original/' + name] = hashlib.sha256(b).hexdigest()
        return json.loads(b)
    original_data = original('planning')
    subtype = original('housing51')
    bdh = original('planning-bd')
    until = '20263' if scenario.startswith('all') else '20262'
    series = {q: [row for row in entries if not (
                       scenario.endswith('-xml') and q in ('20212', '20213') and row[1] == '16')]
              for q, entries in original_data['apps'].items() if q <= until}
    assert max(series) == until
    groups = group({'apps': series})
    items = []
    for k, rows in groups.items():
        date, sec, status, q, address, tags, bd = rows[-1]
        extra = subtype.get('|'.join((k, date, sec)), [])
        if extra and not set(tags) & {'小型屋宇', '分層／私人住宅'}:
            tags = [item for item in tags if item != '其他'] + extra
        items.append([k, address, tags, district(k.split('/')[1], address),
                      [ev[:4] for ev in rows], '', bdh.get(bd, [])])
    return dict(items=items, through=[until, until])


def run(path, source=None, scenario='all'):
    loaded, hashes = {}, {}
    files = ['landmarks', 'zones']
    if source:
        loaded['planning'] = rebuild(source, scenario, hashes)
    else:
        if scenario != 'all':
            raise ValueError('Need pre-aggregation events via --source')
        files.append('planning')
    for f in files:
        b = (path / (f + '.json')).read_bytes()
        loaded[f] = json.loads(b)
        hashes[f] = hashlib.sha256(b).hexdigest()
    zones = loaded['zones']
    if isinstance(zones, dict):
        zones = zones.get('zones', zones.get('data', zones))
    if isinstance(zones, dict):
        zones = {k: v for k, v in zones.items() if k.endswith('區')}
    if not isinstance(zones, dict) or len(zones) != 18:
        raise ValueError('Expected 18 district polygons')
    report = assess(loaded['planning'], loaded['landmarks']['places'], zones)
    report['input_sha256'] = hashes
    report['events'] = sum(len(r[4]) for r in loaded['planning']['items'])
    return report


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('path', type=Path, nargs='?', default=Path('dist'))
    ap.add_argument('--source', type=Path, help='Atlas repo with original planning events')
    ap.add_argument('--scenario', choices=('all', 'all-xml', 'q2', 'q2-xml'), default='all')
    args = ap.parse_args()
    print(json.dumps(run(args.path, args.source, args.scenario), ensure_ascii=False, indent=2))
