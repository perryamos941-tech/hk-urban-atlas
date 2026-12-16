"""V0.5.7 D • aggregate, offline experiments only. No network or release entry point.

The text audit, viewport simulations and invented GML fixtures are independent.
Their results do not establish case coordinates, legal boundaries or permissions.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from pyproj import Transformer
from trial54 import CORE, check, pairs, read_items


def quarter(q):
    check(re.fullmatch(r'[0-9]{4}[1-4]', q))
    return int(q[:4]) * 4 + int(q[-1])


def pilot(db, evidence, zones):
    """Recruit subjects for a future experiment. Never return a list of subjects."""
    items = read_items(db)
    check(evidence.keys() <= items.keys())
    end = quarter(db['through'][0])
    check(end == max(quarter(events[-1][3]) for _, events in items.values()))
    keys, mentions = Counter(), Counter()
    for row in evidence.values():
        lot = row.get('lot')
        if not lot:
            continue
        aliases = lot['aliases']
        check(len(aliases) % 2 == 0 and all(isinstance(a, str) and a.strip() for a in aliases))
        mentions.update(set(aliases[::2]))
        if lot['status'] in ('single', 'multi'):
            ids = lot['keys']
            check(ids == aliases[::2] and len(set(ids)) == len(ids) == lot['count'] > 0)
            check((len(ids) == 1) == (lot['status'] == 'single'))
            keys.update(ids)
        else:
            check(not lot.get('keys'))

    n = dict(single=0, districtKnown=0, unique=0, selected=0, core=0, care=0,
             temporary=0, otherMentions=0, remaining=0)
    before, after = Counter(), Counter()
    for ident, address, tags, district, events, _, _ in db['items']:
        lot = evidence.get(ident, {}).get('lot', {})
        if lot.get('status') != 'single':
            continue
        n['single'] += 1
        if district not in zones:
            continue
        n['districtKnown'] += 1
        key, = lot['keys']
        if keys[key] != 1 or re.search(r'政府土地|部[份分]|多個地段', address):
            continue
        n['unique'] += 1
        _, section, decision, q = events[-1]
        if not (ident.startswith('A/') and section == '16' and end-8 < quarter(q) <= end
                and decision in {'temp', 'cond', 'yes', 'partial'}):
            continue
        n['selected'] += 1
        before[district] += 1
        n['core'] += bool(CORE.intersection(tags))
        n['care'] += '安老' in tags
        n['temporary'] += decision == 'temp'
        # Partial/ambiguous references can mention a key but have no complete keys.
        if mentions[key] != 1:
            n['otherMentions'] += 1
            continue
        n['remaining'] += 1
        after[district] += 1
    check(n['selected'] == n['remaining'] + n['otherMentions'])
    return dict(publicGeometry=False, through=db['through'][0], counts=n,
                selectedByDistrict=dict(before), remainingByDistrict=dict(after))


def audit(root):
    hashes = json.loads((root/'release.json').read_bytes(), object_pairs_hook=pairs)['files']

    def pinned(file):
        raw = (root/file).read_bytes()
        check(sha256(raw).hexdigest() == hashes[file])
        return json.loads(raw, object_pairs_hook=pairs)

    zones = pinned('start.json')['zones']
    check(len(zones) == 18 and '待核實' not in zones)
    return pilot(pinned('planning.json'), pinned('evidence53.json')['rows'], zones)


def viewport(width, height, zoom, lon=114.02, lat=22.438):
    """Sample the displayed Web Mercator viewport edges and round outwards in HK80."""
    check(all(math.isfinite(v) for v in (width, height, zoom, lon, lat)))
    check(0 < width <= 16384 and 0 < height <= 16384 and 8 <= zoom <= 20)
    check(113.7 <= lon <= 114.6 and 22.1 <= lat <= 22.6)
    scale = 2 * math.pi / (256 * 2**zoom)
    y0 = math.asinh(math.tan(math.radians(lat)))
    edge = [(lon + math.degrees(dx * width * scale / 200),
             math.degrees(math.atan(math.sinh(y0 + dy * height * scale / 200))))
            for t in range(-100, 101)
            for dx, dy in ((t, -100), (t, 100), (-100, t), (100, t))]
    project = Transformer.from_crs(4326, 2326, always_xy=True)
    return tuple(math.ceil(max(v)) - math.floor(min(v))
                 for v in project.transform(*zip(*edge), errcheck=True))


def fits(width, height):
    return 0 < width <= 750 and 0 < height <= 600


# A deliberately narrow invented schema. Not a decoder for the LandsD service.
MOCK = '{urn:atlas:synthetic:lot57}'
GML = '{http://www.opengis.net/gml/3.2}'


def _only(node, name):
    check(len(node) == 1 and node[0].tag == GML + name)
    return node[0]


def _rectangle(geometry, bounds):
    """Accept only closed, unclipped axis-aligned rectangles in these fixtures."""
    check(geometry.tag == GML+'Polygon' and geometry.attrib == {'srsName': 'EPSG:2326'})
    ring = _only(_only(geometry, 'exterior'), 'LinearRing')
    pos = _only(ring, 'posList')
    check(not len(pos) and pos.attrib == {'srsDimension': '2'})
    numbers = (pos.text or '').split()
    check(len(numbers) == 10 and all(re.fullmatch(r'[0-9]{6}(?:\.[0-9]{1,6})?', v) for v in numbers))
    coords = list(map(float, numbers))
    vertices = list(zip(coords[::2], coords[1::2]))
    check(vertices[0] == vertices[-1] and len(set(vertices)) == 4)
    check(all((x == a) != (y == b) for (x, y), (a, b) in zip(vertices, vertices[1:])))
    west, south, east, north = bounds
    check(all(west < x < east and south < y < north for x, y in vertices))


def synthetic_ok(xml, requested, current, responses, bounds):
    """Synthetic only. Bind an exact lookup, viewport and revision to one request.

    A positive result only means the exercise passed. No position is returned.
    """
    if not isinstance(xml, bytes) or not 0 < len(xml) <= 65536 or not xml.isascii():
        return False
    if b'<!' in xml or b'<?' in xml or b'\x00' in xml:
        return False
    if current != requested or len(responses) != 1:
        return False
    generation, version, uid, district = current
    if not (generation > 0 and version and uid and district and district != '待核實'):
        return False
    if responses[0] != (version, uid, district):
        return False
    west, south, east, north = bounds
    if not (fits(east-west, north-south) and 790000 <= west < east <= 875000 and
            790000 <= south < north <= 860000):
        return False
    try:
        root = ET.fromstring(xml)
        check(root.tag == MOCK+'sample' and root.attrib == {'revision': version})
        ids = set()
        for lot in root:
            check(lot.tag == MOCK+'lot' and set(lot.attrib) == {'key'} and len(lot) == 1)
            key = lot.get('key')
            check(key and key not in ids)
            ids.add(key)
            if key == uid:
                _rectangle(lot[0], bounds)
        return uid in ids
    except (ET.ParseError, ValueError):
        return False


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('root', type=Path)
    print(json.dumps(audit(args.parse_args().root), ensure_ascii=False, sort_keys=True))
