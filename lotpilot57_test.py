"""python lotpilot57_test.py dist • offline tests, with pyproj from requirements.txt."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from lotpilot57 import audit, fits, pilot, synthetic_ok, viewport


def selection():
    db = dict(through=['20262'], items=[])
    evidence = {}

    def add(key, address='SAMPLE', district='TEST', when='2026-06-30', section='16',
            decision='cond', status='single'):
        ident = 'A/SAMPLE/' + str(len(db['items']) + 1)
        year, month, _ = when.split('-')
        q = year + str((int(month)-1)//3 + 1)
        db['items'].append([ident, address, ['住宅'], district, [[when, section, decision, q]], '', []])
        lot = dict(status=status, count=1, aliases=[key, 'TEST ' + key])
        if status == 'single':
            lot['keys'] = [key]
        evidence[ident] = {'lot': lot}

    add('OK', when='2024-07-01')
    add('TOO-OLD', when='2024-06-30')
    add('UNASSIGNED', district='待核實')
    add('PART', address='部分')
    add('LAND', address='政府土地')
    add('LOTS', address='多個地段')
    add('PENDING', decision='wait')
    add('REFUSED', decision='no')
    add('REVIEW', section='17')
    add('SAME')
    add('SAME')
    add('OVERLAP', decision='temp')
    add('OVERLAP', status='partial')
    add('OLD-ID', status='history')
    result = pilot(db, evidence, {'TEST'})
    assert result['counts'] == dict(single=12, districtKnown=11, unique=6, selected=2, core=2,
                                    care=0, temporary=1, otherMentions=1, remaining=1)
    assert 'SAMPLE' not in json.dumps(result)
    assert not result['publicGeometry']


def windows():
    assert fits(750, 600)
    for wh in [(750.01, 300), (500, 601), (0, 21), (1000, 1000), (800, 400), (400, 800)]:
        assert not fits(*wh)
    # Two independent limits. The same zoom can pass or fail after a resize.
    for w, h, z, dimensions, permitted in [
        (390, 844, 17, (432, 928), False),
        (390, 844, 18, (216, 465), True),
        (1360, 844, 18, (752, 465), False),
        (1360, 844, 19, (376, 233), True),
        (780, 390, 17, (862, 430), False),
        (780, 390, 18, (432, 215), True),
    ]:
        observed = viewport(w, h, z)
        assert all(abs(a-b) <= 1 for a, b in zip(observed, dimensions))
        assert fits(*observed) == permitted


def gml():
    ring = b'820010 830010 820090 830010 820090 830080 820010 830080 820010 830010'
    shape = (b'<g:Polygon srsName="EPSG:2326"><g:exterior><g:LinearRing>'
             b'<g:posList srsDimension="2">' + ring +
             b'</g:posList></g:LinearRing></g:exterior></g:Polygon>')
    feature = b'<lot key="TEST">' + shape + b'</lot>'
    xml = (b'<sample xmlns="urn:atlas:synthetic:lot57" xmlns:g="http://www.opengis.net/gml/3.2" '
           b'revision="v1">' + feature + b'</sample>')
    ticket = (7, 'v1', 'TEST', 'AREA')
    hits = [ticket[1:]]
    box = (820000, 830000, 820100, 830100)

    def ok(blob=xml, current=ticket, results=hits, bounds=box):
        return synthetic_ok(blob, ticket, current, results, bounds)

    assert ok() and ok(xml.replace(feature, feature.replace(b'TEST', b'OTHER')+feature))
    assert not ok(current=(8, *ticket[1:]))  # view changed before the response
    assert not ok(bounds=(820000, 830000, 820751, 830100))
    assert not ok(bounds=(820010, 830000, 820100, 830100))  # geometry touches edge
    for bad in [[], hits*2, [('v0', 'TEST', 'AREA')], [('v1', 'TEST', 'OTHER')]]:
        assert not ok(results=bad)
    for bad in [None, b'', b'<!DOCTYPE test>'+xml, xml[:-1], xml*1024,
                xml.replace(feature, b''), xml.replace(feature, feature*2),
                xml.replace(b'TEST', b'OTHER'), xml.replace(b'v1', b'v0'),
                xml.replace(b'2326', b'4326'), xml.replace(b'"2"', b'"3"'),
                xml.replace(b'820010', b'nan'), xml.replace(ring, ring[:-7]),
                xml.replace(b'820010', b'820090'), xml.replace(b'830010', b'830060', 1),
                xml.replace(b'</g:Polygon>', b'<g:interior/></g:Polygon>')]:
        assert not ok(bad)


def snapshot(root):
    result = audit(root)
    counts = result['counts']
    assert counts['selected'] == sum(result['selectedByDistrict'].values())
    assert counts['remaining'] == sum(result['remainingByDistrict'].values())
    assert counts['single'] >= counts['districtKnown'] >= counts['unique'] >= counts['selected']
    data = [json.loads((root/file).read_bytes())[field]
            for file, field in [('planning.json', 'items'), ('evidence53.json', 'rows')]]
    digest = sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    # Baseline assertions never force a changing data feed back to a historical total.
    if digest == '741214a6db4babf577527070d533aa00ba6265b43c65ecc1ecc2e780cf656123':
        assert counts == dict(single=568, districtKnown=564, unique=295, selected=70, core=12,
                              care=0, temporary=57, otherMentions=4, remaining=66)
        assert len(result['remainingByDistrict']) == len(result['selectedByDistrict']) == 9
    print('PASS D offline text, viewport and synthetic GML only', result)


if __name__ == '__main__':
    selection()
    windows()
    gml()
    snapshot(Path(sys.argv[1]))
