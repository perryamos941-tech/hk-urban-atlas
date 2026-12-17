"""Read-only CNP GML comparison. Never saves input, updates state or publishes.

python pilot513.py                         deterministic fixture tests
python pilot513.py --probe dist            optional, one bounded WFS check
python pilot513.py --archive file.zip dist local zip/GML from the official site
"""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode
from zipfile import ZipFile, BadZipFile, ZIP_DEFLATED, ZIP_STORED
import argparse
import io
import json
import re
import subprocess
import xml.etree.ElementTree as ET

from pyproj import Geod, Transformer

SOURCE = '1664940858993_72368'
BASE = ('https://portal.csdi.gov.hk/server/services/common/epd_rcd_' +
        SOURCE + '/MapServer/WFSServer?')
LIMIT = 16_000_000
MAX_ROWS = 5000
FIELDS = ('PERMIT_NO', 'PERMIT_TYPE_CHIN', 'ISSUE_ON', 'VALIDITY')
CRS = 'urn:ogc:def:crs:EPSG::4326'
GEOD = Geod(ellps='WGS84')
WFS = '{http://www.opengis.net/wfs/2.0}'
GML = '{http://www.opengis.net/gml/3.2}'


class Hold(Exception):
    """Only fixed, local failure labels may be printed."""


def require(ok, reason):
    if not ok:
        raise Hold(reason)


def xml(data):
    require(0 < len(data) <= LIMIT and b'\x00' not in data, 'size_or_encoding')
    text = data.decode('utf-8-sig')
    require(not re.search(r'<!\s*(DOCTYPE|ENTITY)', text, re.I), 'unsafe_xml')
    root = ET.fromstring(text)
    require('Exception' not in root.tag, 'WFS_exception')
    return root


def unpack(data):
    require(0 < len(data) <= LIMIT, 'archive_size')
    if not data.startswith(b'PK'):
        return data
    with ZipFile(io.BytesIO(data)) as z:
        files = z.infolist()
        require(0 < len(files) <= 24, 'archive_members')
        for f in files:
            require(not f.flag_bits & 1 and f.compress_type in (ZIP_STORED, ZIP_DEFLATED)
                    and not re.search(r'(^/|\\|:|(?:^|/)\.\.(?:/|$))', f.filename),
                    'archive_path_or_method')
        choices = [f for f in files if f.filename.lower().endswith('.gml')]
        require(len(choices) == 1, 'ambiguous_gml')
        f = choices[0]
        require(0 < f.file_size <= LIMIT and f.file_size <= 200 * f.compress_size,
                'archive_expansion')
        # Do not extract other members or resolve XSD / href pointers.
        with z.open(f) as stream:
            raw = stream.read(LIMIT+1)
        require(len(raw) == f.file_size, 'incomplete_zip')
        return raw


@lru_cache(maxsize=3)
def convert(crs):
    return Transformer.from_crs(crs, 'OGC:CRS84', always_xy=False)


def point(feature):
    points = feature.findall('.//' + GML + 'Point')
    require(len(points) == 1 and len(points[0].findall(GML+'pos')) == 1, 'point')
    p = points[0]
    raw = p.findtext(GML+'pos').split()
    require(len(raw) == 2, 'dimensions')
    name = p.get('srsName', '')
    m = re.fullmatch(r'(?:urn:ogc:def:crs:EPSG::|EPSG:|https?://www.opengis.net/def/crs/EPSG/0/)(4326|2326)', name)
    if m:
        crs = 'EPSG:' + m[1]
    else:
        require(name in ('OGC:CRS84', 'urn:ogc:def:crs:OGC:1.3:CRS84'), 'unknown_crs')
        crs = 'OGC:CRS84'
    x, y = convert(crs).transform(*map(float, raw))
    require(113.7 < x < 114.6 and 22.1 < y < 22.61, 'axis_or_bounds')
    return x, y


def parse(data, today, expected=None):
    root = xml(unpack(data))
    require(root.tag in (WFS+'FeatureCollection', GML+'FeatureCollection'), 'collection')
    rows, bad, seen = {}, Counter(), set()
    members = [m for m in root if m.tag in (WFS+'member', GML+'featureMember')]
    require(0 < len(members) <= MAX_ROWS and not root.get('next'), 'empty_or_paged')
    require(all(m.tag in (WFS+'member', GML+'featureMember', GML+'boundedBy',
                          WFS+'boundedBy') for m in root), 'unexpected_member')
    if expected is not None:
        require(len(members) == expected, 'partial_transfer')
    for key in ('numberMatched', 'numberReturned'):
        if key in root.attrib and root.get(key) != 'unknown':
            require(root.get(key) == str(len(members)), 'count_mismatch')
    for member in members:
        require(len(member) == 1, 'member_shape')
        record = member[0]
        fields = {}
        for col in record:
            name = col.tag.split('}')[-1].upper()
            if name in FIELDS:
                require(name not in fields and not len(col), 'duplicate_field')
                fields[name] = (col.text or '').strip()
        require(len(fields) == len(FIELDS), 'missing_field')
        uid, kind, issue, validity = [fields[k] for k in FIELDS]
        require(re.fullmatch('[A-Z]{2}-[A-Z0-9-]+', uid) and uid not in seen, 'permit_id')
        seen.add(uid)
        require(kind in ('一般建築工程', '撞擊式打樁工程'), 'unknown_type')
        require(re.fullmatch(r'\d{4}-\d\d-\d\d - \d{4}-\d\d-\d\d', validity), 'validity')
        start, end = validity.split(' - ')
        for t in (issue, start, end):
            require(date.fromisoformat(t).isoformat() == t, 'iso_date')
        require(start <= end, 'date_order')
        x, y = point(record)
        if issue > today:
            bad['futureIssue'] += 1
        elif issue > start:
            bad['lateIssue'] += 1
        elif end >= today:
            rows[uid] = (kind, issue, start, end, x, y)
    return rows, bad, len(members)


def compare(data, reference, expected=None):
    require(reference['source'] == SOURCE, 'source')
    day = date.fromisoformat(reference['ok']).isoformat()
    rows, defects, n = parse(data, day, expected)
    prior = {r['id']: tuple(r[k] for k in ('kind', 'issue', 'start', 'end', 'x', 'y'))
             for r in reference['rows']}
    require(len(prior) == len(reference['rows']) > 0, 'reference')
    overlap = rows.keys() & prior.keys()
    diff = far = 0
    for key in overlap:
        a, b = rows[key], prior[key]
        diff += a[:4] != b[:4]
        far += abs(GEOD.inv(*a[4:], *b[4:])[2]) > 2
    stats = dict(gml=n, reference=len(prior), common=len(overlap),
                 missing=len(prior)-len(overlap), extra=len(rows)-len(overlap),
                 attributes=diff, over_2m=far, quarantined=sum(defects.values()))
    equal = (n == reference['received'] and defects == reference['bad'] and
             len(overlap) == len(rows) == len(prior) and not diff and not far)
    return stats, equal


def request(action, **args):
    url = BASE + urlencode(dict(service='WFS', version='2.0.0', request=action, **args))
    try:
        raw = subprocess.check_output(['curl','--disable','--proto','=https','-fs',
                     '--connect-timeout','5','--max-time','12','--max-filesize',str(LIMIT),
                     url], timeout=14)
    except subprocess.CalledProcessError as exc:
        raise Hold(action + '_curl_' + str(exc.returncode)) from None
    except subprocess.TimeoutExpired:
        raise Hold(action + '_timeout') from None
    return raw


def fetch(get=request):
    # Discover only within the fixed EPD service, never follow response-supplied URLs.
    cap = xml(get('GetCapabilities'))
    names = cap.findall('.//'+WFS+'FeatureType/'+WFS+'Name')
    require(len(names) == 1, 'ambiguous_type')
    name = names[0].text.split(':')[-1]
    require(re.fullmatch(r'[\w.-]{1,140}', name), 'type')
    schema = xml(get('DescribeFeatureType', typeNames=name))
    fields = {}
    geoms = []
    for tag in schema.iter('{http://www.w3.org/2001/XMLSchema}element'):
        field = tag.get('name','')
        if field.upper() in FIELDS:
            fields[field.upper()] = field
        if tag.get('type','').split(':')[-1] in ('PointPropertyType','GeometryPropertyType'):
            geoms.append(field)
    require(len(fields) == len(FIELDS) and len(geoms) == 1 and
            re.fullmatch(r'[\w.-]{1,120}', geoms[0]), 'schema')
    cfg = dict(typeNames=name, propertyName=','.join([*fields.values(), geoms[0]]),
               srsName=CRS, outputFormat='GML32')
    hit = xml(get('GetFeature', resultType='hits', **cfg))
    total = hit.get('numberMatched', '')
    require(hit.tag == WFS+'FeatureCollection' and total.isdigit()
            and 0 < int(total) <= MAX_ROWS, 'hits')
    return get('GetFeature', count=total, **cfg), int(total)


def test():
    def expect_hold(fn):
        try:
            fn()
        except (Hold, ValueError, ET.ParseError, BadZipFile):
            return
        raise AssertionError('invalid fixture accepted')

    def pack(plain, path='public/CNP.gml'):
        stream = io.BytesIO()
        with ZipFile(stream, 'w', ZIP_DEFLATED) as out:
            out.writestr(path, plain)
            out.writestr('other.xsd', b'not a dependency')
        return stream.getvalue()

    day = '2026-12-17'
    item = (f'<w:member><p:cnp><p:PERMIT_NO>GW-TEST-26</p:PERMIT_NO>'
            '<p:PERMIT_TYPE_CHIN>一般建築工程</p:PERMIT_TYPE_CHIN>'
            '<p:ISSUE_ON>2026-11-01</p:ISSUE_ON>'
            '<p:VALIDITY>2026-12-01 - 2026-12-31</p:VALIDITY>'
            '<p:PERMITTEE_NAME_ENG>CANARY</p:PERMITTEE_NAME_ENG>'
            f'<p:Shape><g:Point srsName="{CRS}"><g:pos>22.3 114.2</g:pos></g:Point>'
            '</p:Shape></p:cnp></w:member>')
    ref = dict(source=SOURCE, ok=day, status='ok', received=1, bad={},
               rows=[dict(id='GW-TEST-26', kind='一般建築工程', issue='2026-11-01',
                          start='2026-12-01', end='2026-12-31', x=114.2, y=22.3)])
    def wrap(contents):
        return (f'<w:FeatureCollection xmlns:w="{WFS[1:-1]}" xmlns:g="{GML[1:-1]}" '
                'xmlns:p="urn:test">'+contents+'</w:FeatureCollection>').encode()

    def mock(action, **args):
        if action == 'GetCapabilities':
            return (f'<w:WFS_Capabilities xmlns:w="{WFS[1:-1]}"><w:FeatureType>'
                    '<w:Name>x:CNP</w:Name></w:FeatureType></w:WFS_Capabilities>').encode()
        if action == 'DescribeFeatureType':
            return ('<schema xmlns="http://www.w3.org/2001/XMLSchema">'+
                    ''.join('<element name="'+k+'"/>' for k in (*FIELDS, 'PERMITTEE_NAME_ENG'))+
                    '<element name="Shape" type="gml:PointPropertyType"/></schema>').encode()
        assert action == 'GetFeature' and args['propertyName'] == ','.join((*FIELDS,'Shape'))
        if args.get('resultType') == 'hits':
            return f'<w:FeatureCollection xmlns:w="{WFS[1:-1]}" numberMatched="1"/>'.encode()
        return wrap(item)

    plain, count = fetch(mock)
    stats, ok = compare(pack(plain), ref, count)
    assert ok and stats['common'] == 1 and 'CANARY' not in repr(parse(plain, day))
    assert compare(wrap(item.replace(CRS, 'OGC:CRS84').replace('22.3 114.2','114.2 22.3')), ref)[1]
    ne = Transformer.from_crs('OGC:CRS84', 'EPSG:2326').transform(114.2,22.3)
    assert compare(wrap(item.replace('4326', '2326').replace('22.3 114.2', '%f %f' % ne)), ref)[1]
    amended = item.replace('GW-TEST-26','GW-ALT-26').replace('11-01','12-16')
    future = amended.replace('ALT','FUTURE').replace('12-16','12-18')
    assert compare(wrap(item+amended+future), dict(ref, received=3, bad=dict(lateIssue=1,futureIssue=1)))[1]
    for data in (wrap(item+item), wrap(''), plain[:-2], b'<!DOCTYPE x>'+plain,
                 pack(plain,'../x.gml'), pack(plain,'x.txt'), b'PKbad',
                 plain.replace(b'22.3 114.2',b'114.2 22.3'), plain.replace(b'4326',b'3857'),
                 plain.replace(b'ISSUE_ON',b'DRIFT'), plain.replace(b'2026-12-31',b'2026-11-30'),
                 plain.replace(b'<w:FeatureCollection ',b'<w:FeatureCollection next="page" '),
                 plain.replace(b'<w:FeatureCollection ',b'<w:FeatureCollection numberMatched="8" ')):
        expect_hold(lambda: compare(data, ref))
    expect_hold(lambda: compare(plain, ref, 2))
    for a,b in ((b'114.2', b'114.3'), (b'12-01', b'12-02'), (b'GW-TEST', b'GW-OTHER')):
        assert not compare(plain.replace(a,b), ref)[1]
    print('PASS CNP GML32 read-only schema, CRS 4326/2326/CRS84, ZIP, counts, '
          'quarantine, coverage, privacy, invalid and incomplete input')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--probe', action='store_true')
    options.add_argument('--archive', type=Path)
    parser.add_argument('dist', nargs='?', type=Path, default=Path('dist'))
    args = parser.parse_args()
    test()
    if not args.probe and not args.archive:
        return
    # Live WFS is evidence only. Broken local files must still fail CI.
    ref = json.loads((args.dist/'cnp.json').read_bytes())
    require(ref['source'] == SOURCE and ref['rows'], 'reference_data')
    today = datetime.now(timezone(timedelta(hours=8))).date().isoformat()
    print('PILOT reference date', ref['ok'], 'status', ref['status'],
          'permits', len(ref['rows']), 'quarantine', sum(ref['bad'].values()))
    try:
        if args.archive:
            with args.archive.open('rb') as stream:
                blob, hits = stream.read(LIMIT+1), None
        else:
            blob, hits = fetch()
        stats, equivalent = compare(blob, ref, hits)
        print('PILOT aggregate', json.dumps(stats,sort_keys=True))
        status = 'HOLD mismatch'
        if equivalent:
            status = ('HOLD stale_reference' if ref['ok'] != today or ref['status'] != 'ok'
                      else 'MATCH selected_fields_only')
    except Hold as exc:
        status = 'HOLD ' + str(exc)
    except (ET.ParseError, ValueError, KeyError, AttributeError, BadZipFile, OSError) as exc:
        status = 'HOLD ' + type(exc).__name__
    print('PILOT CNP',status,'publication=disabled')


if __name__ == '__main__':
    main()
