"""Research only. Compare local CSDI CNP ZIPs against a saved Atlas snapshot.

Download 'GML' and 'GEOJSON' (ZIP) from the official Downloads section into
a private temporary directory outside this repository. Pass a Hong Kong date
matching the Atlas snapshot. Nothing is fetched, published or overwritten.
"""
import argparse
from contextlib import redirect_stdout
from datetime import date, timedelta
from hashlib import sha256
from io import BytesIO, StringIO
import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import environment

DOWNLOAD = 'https://static.csdi.gov.hk/csdi-webpage/download/2e6af00d313358b0b855101247a709ad/'
G = '{http://www.opengis.net/gml}'
GT = '{https://geodata.gov.hk/gt/}'
SRS = 'urn:x-ogc:def:crs:EPSG:4326'
FIELDS = ('PERMIT_NO', 'ISSUE_ON', 'VALIDITY', 'PERMIT_TYPE_CHIN',
          'SITE_ADDRESS_ENG', 'SITE_ADDRESS_CHIN', 'DISTRICT_CHIN', 'LAT', 'LONG')
LIMIT = 16_000_000


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_member(path, name):
    require(path.stat().st_size <= LIMIT, 'archive size')
    source = path.read_bytes()
    with ZipFile(BytesIO(source)) as archive:
        names = archive.namelist()
        require(names.count(name) == 1, 'missing or duplicate member')
        require(0 < archive.getinfo(name).file_size <= LIMIT, 'member size')
        # Never extract paths or load any external schema.
        return archive.read(name).decode('utf-8-sig'), sha256(source).hexdigest()


def point(text):
    lat, lon = map(float, text.split())
    return lon, lat


def parse_gml(data):
    require('<!DOCTYPE' not in data and '<!ENTITY' not in data, 'unsupported declaration')
    root = ET.fromstring(data)
    require(root.tag == G+'FeatureCollection', 'unexpected root')
    envelope = root.find(G+'boundedBy/'+G+'Envelope')
    require(envelope is not None and envelope.get('srsName') == SRS, 'envelope CRS')
    left, bottom = point(envelope.findtext(G+'lowerCorner'))
    right, top = point(envelope.findtext(G+'upperCorner'))
    outside = 0
    rows = []
    for member in root:
        if member.tag == G+'boundedBy':
            continue
        require(member.tag == G+'featureMember' and len(member) == 1
                and member[0].tag == GT+'geotagging', 'unexpected layer')
        feature = member[0]
        points = feature.findall(G+'pointProperty/'+G+'Point')
        require(len(points) == 1 and points[0].get('srsName') == SRS
                and points[0].get('srsDimension') == '2', 'point CRS')
        positions = points[0].findall(G+'pos')
        require(len(positions) == 1, 'position count')
        x, y = point(positions[0].text)
        require(all(len(feature.findall(GT+k)) == 1 for k in FIELDS), 'missing or repeated field')
        props = {k: feature.findtext(GT+k) for k in FIELDS}
        require((x, y) == (float(props['LONG']), float(props['LAT'])), 'GML axis mismatch')
        # The published envelope can exclude valid points. Never clip to it.
        outside += not (left <= x <= right and bottom <= y <= top)
        rows.append(dict(properties=props, geometry=dict(type='Point', coordinates=[x, y])))
    return rows, outside


def parse_json(data):
    doc = json.loads(data)
    require(doc['type'] == 'FeatureCollection' and doc['name'] == 'geotagging'
            and not doc.get('exceededTransferLimit'), 'unexpected GeoJSON')
    return [dict(properties={k: f['properties'][k] for k in FIELDS}, geometry=f['geometry'])
            for f in doc['features']]


def index(rows):
    by_id = {}
    for f in rows:
        key = f['properties']['PERMIT_NO']
        require(isinstance(key, str) and key.strip() and key not in by_id, 'missing or duplicate permit')
        x, y = f['geometry']['coordinates']
        require(f['geometry']['type'] == 'Point' and 113.7 < x < 114.6 and 22.1 < y < 22.61,
                'point outside study area')
        by_id[key] = f
    require(by_id, 'empty dataset')
    return by_id


def distance(a, b):
    x, y = a
    u, v = b
    chord = sin(radians(u-x)/2)**2 * cos(radians(y)) * cos(radians(v)) + sin(radians(v-y)/2)**2
    return 2 * 6371008.8 * asin(sqrt(chord))


def compare(a, b, fields, xy):
    shared = a.keys() & b.keys()
    metres = [distance(xy(a[i]), xy(b[i])) for i in shared]
    return dict(left_only=len(a)-len(shared), right_only=len(b)-len(shared),
                changed={k: sum((a[i].get(k) or '') != (b[i].get(k) or '') for i in shared)
                         for k in fields},
                moved=sum(d > 0 for d in metres), max_m=round(max(metres, default=0), 6),
                over_1m=sum(d > 1 for d in metres))


def audit(gml, geojson, atlas, day):
    xml, xml_hash = read_member(gml, 'noise.gml')
    js, js_hash = read_member(geojson, 'geotagging.geojson')
    features, outside = parse_gml(xml)
    sources = {'gml': index(features), 'geojson': index(parse_json(js))}
    a, b = sources.values()
    # Compare every supplier record, including records the app will quarantine.
    def raw(rows):
        return {i: dict(f['properties'], xy=f['geometry']['coordinates']) for i, f in rows.items()}

    pair = compare(raw(a), raw(b), FIELDS, lambda row: row['xy'])
    today = day.isoformat()
    first_day = (day - timedelta(days=6)).isoformat()
    published = [r for r in atlas['rows'] if not r.get('missing') and r['end'] >= today]
    baseline = {r['id']: r for r in published}
    require(baseline and len(baseline) == len(published) and atlas['ok'] == today,
            'supply the matching Atlas snapshot and last successful day')
    report = dict(day=today, gml_sha256=xml_hash, geojson_sha256=js_hash,
                  outside_gml_envelope=outside, raw_comparison=pair,
                  atlas_rows=len(baseline), atlas_received=atlas['received'],
                  atlas_recent=sum(bool(r.get('new')) and first_day <= r['first'] <= today
                                   for r in published))
    diffs = [pair]
    for name, rows in sources.items():
        # An empty prior prevents the merge step from masking omissions.
        with redirect_stdout(StringIO()):
            result = environment.update('cnp', list(rows.values()), {}, today)
        current = {r['id']: r for r in result['rows'] if r['end'] >= today}
        diff = compare(current, baseline, ('issue', 'start', 'end', 'kind', 'title', 'contract', 'wide'),
                       lambda r: (r['x'], r['y']))
        report[name] = dict(received=len(rows), kept=len(current), quarantine=result['bad'], vs_atlas=diff)
        diffs.append(diff)
    report['same_within_1m'] = (
        len(a) == len(b) == atlas['received']
        and report['gml']['quarantine'] == report['geojson']['quarantine'] == atlas['bad']
        and not any(d['left_only'] or d['right_only'] or d['over_1m'] or any(d['changed'].values())
                    for d in diffs))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog='Latest ZIPs: '+DOWNLOAD+'{gml,geojson}')
    parser.add_argument('gml', type=Path)
    parser.add_argument('geojson', type=Path)
    parser.add_argument('--atlas', type=Path, default=Path('environment/cnp.json'))
    parser.add_argument('--day', type=date.fromisoformat, required=True)
    args = parser.parse_args()
    try:
        summary = audit(args.gml, args.geojson, json.loads(args.atlas.read_bytes()), args.day)
    except Exception as exc:
        # Error messages can contain source values. Only report the class.
        print(json.dumps({'comparison_error': type(exc).__name__}))
        return 2
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary['same_within_1m'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
