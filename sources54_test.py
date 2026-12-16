"""Source-policy and metadata drift tests. Optionally check a built distribution."""
import argparse
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sources54 as s


def rejects(fn, *values):
    try:
        fn(*values)
    except (ValueError, PermissionError, KeyError):
        return
    raise AssertionError('TPB policy or schema change went undetected')


def release(root):
    health = json.loads((root / 'health5.json').read_bytes(), object_pairs_hook=s._pairs)
    s.guard(health['planningGIS'])
    # rc_gate.py checks the planning data schema. Also block stray raw archives,
    # GIS layer exports, research scripts and direct calls to the TPB feature service.
    for file in root.rglob('*'):
        s._check(not re.search(r'^(?:app|amend)_(?:past|crt)\b|^(?:boundary55|readiness55|viewport55|render55_test)|^inventory54|^trial54|^sources54\.py|'
                               r'\.(?:geojson|gdb|shp|gpkg|kml|zip)$', file.name, re.I),
                 'unexpected research or spatial asset')
        if file.suffix.lower() in ('.html', '.js'):
            s._check('app_amend_csdi' not in file.read_text().lower(), 'direct feature request')


def metadata():
    api = dict(state='active', id=s.NOTICE.split('/')[-1], format='API',
               url=s.PORTAL + '&lang=zh-hk')
    result = dict(name=s.SLUG, notes='下載資料內數碼規劃資料的使用條款', resources=[api])
    d = {s.CKAN: dict(success=True, result=result)}
    ref = {'wkid': 102140, 'latestWkid': 2326}
    layers = []
    for name, i in zip(reversed(s.LAYERS), (15, 2, 21, 53)):
        row = dict(name=name, id=i, type='Feature Layer', geometryType='esriGeometryPolygon')
        layers.append(row)
        d[s.metadata_url(i)] = dict(row, capabilities='Query', extent=dict(spatialReference=ref),
                                     fields=[dict(name=k, type=v) for k, v in s.fields(name).items()])
    d[s.metadata_url()] = dict(layers=layers, capabilities='Query', spatialReference=ref)
    return d


def test():
    inventory = json.loads(Path(__file__).with_name('inventory54.json').read_bytes(), object_pairs_hook=s._pairs)
    assert inventory['catalogue'] == s.CATALOGUE and inventory['service'] == s.SERVICE
    assert inventory['noticeSha256'] == s.EXPECTED_NOTICE
    assert inventory['operations'] == {use:'unverified' for use in s.OPERATIONS}
    assert set(inventory['layers']) == set(s.LAYERS)
    for name, layer in inventory['layers'].items():
        assert Path(layer['member']).name == name+'.json'
        assert re.fullmatch(r'[0-9a-f]{64}',layer['archiveSha256'])
    policy = s.public()
    s.guard(policy)
    for change in [dict(geometry=True), dict(geometry=0), dict(status='verified'),
                   dict(terms=s.PORTAL), dict(tiles=True), dict(layers=[]), dict(coordinates=[])]:
        rejects(s.guard, dict(policy, **change))
    for use in (*s.OPERATIONS, 'unknown'):
        rejects(s.permit, use)
    assert s.public() == policy
    for val in (-1, True, 1.0, '1/query', 100000):
        rejects(s.metadata_url, val)
    with patch.object(s.subprocess, 'check_output', return_value=b'{}302') as curl:
        for url in [s.PORTAL, s.SERVICE + '/query?f=pjson', s.SERVICE + '/3/query',
                    s.SERVICE.replace('https:', 'http:') + '?f=pjson', s.CKAN + '&foo=1']:
            rejects(s.fetch, url)
        curl.assert_not_called()
        rejects(s.fetch, s.CKAN)
        curl.return_value = b'{"success":false,"success":true}200'
        rejects(s.fetch, s.CKAN)
    payload = metadata()
    urls = []
    def get(url):
        urls.append(url)
        return payload[url]
    with contextlib.redirect_stdout(io.StringIO()):
        assert s.probe(get, s.catalogue(payload[s.CKAN])) and sorted(urls) == sorted(payload)
    # CKAN changes never alter the upstream allow-list or the public manifest.
    ckan = payload[s.CKAN]
    s.catalogue(ckan)
    for changes in (dict(name='different'), dict(private=True), dict(state='deleted'),
                    dict(notes='replaced'), dict(resources=[])):
        rejects(s.catalogue, dict(ckan, result=dict(ckan['result'], **changes)))
    for key, value in [('url', s.PORTAL + '&x=2'), ('id', 'old'), ('format', 'HTML')]:
        c = deepcopy(ckan)
        c['result']['resources'][0][key] = value
        rejects(s.catalogue, c)
    doc = payload[s.metadata_url()]
    assert s.discover(doc)['APP_CRT'] == 53
    rejects(s.discover, dict(doc, layers=doc['layers'][:-1]))
    rejects(s.discover, dict(doc, spatialReference={'wkid': 4326}))
    for change in (dict(name='other'), dict(id=21), dict(name='APP_CRT'),
                   dict(id='1/query'), dict(geometryType='esriGeometryPoint')):
        cloned = deepcopy(doc)
        cloned['layers'][0].update(change)
        rejects(s.discover, cloned)
    first = payload[s.metadata_url(53)]
    for change in (dict(name='APP_PAST'), dict(id=15), dict(features=[]),
                   dict(copyrightText='new notice'), dict(fields=first['fields'][:-1])):
        rejects(s.validate_layer, 'APP_CRT', 53, dict(first, **change))
    wrong = deepcopy(first)
    next(f for f in wrong['fields'] if f['name'] == 'CASE_NO')['type'] = 'esriFieldTypeDate'
    rejects(s.validate_layer, 'APP_CRT', 53, wrong)
    def offline(url):
        raise TimeoutError('PRIVATE_CANARY')
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert not s.probe(offline)
        assert not s.probe(lambda u: payload[u], "changed")
        assert not s.probe(lambda u: wrong if u == s.metadata_url(53) else payload[u], s.catalogue(payload[s.CKAN]))
    assert 'PRIVATE_CANARY' not in out.getvalue() and s.public() == policy
    with TemporaryDirectory() as folder:
        root = Path(folder)
        (root / 'health5.json').write_text(json.dumps(dict(planningGIS=policy)))
        release(root)
        for filename in ('APP_PAST.json', 'amend_crt.json', 'trial54.py', 'data.zip', 'test.js'):
            path = root / filename
            path.write_text(s.SERVICE)
            rejects(release, root)
            path.unlink()
    print('PASS catalogue, dynamic layer IDs, schema drift, offline, GIS publication disabled')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dist', type=Path)
    args = parser.parse_args()
    test()
    if args.dist:
        release(args.dist)
        print('PASS no TPB research assets or unapproved geometry in planning policy')
