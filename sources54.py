"""TPB metadata and publication boundary. No feature requests or GIS downloads.

The catalogue explicitly defers to digital planning terms enclosed in each
download. Matching metadata cannot verify those terms or grant any rights.
The probe runs separately from the release, never populating a public cache.
"""
import argparse
import hashlib
import json
import re
import subprocess

# Fingerprint of the catalogue notice only. The bundled licence is separate.
EXPECTED_NOTICE = '606b0cbaffa7763bcf5e5dc75464b95dd8ebe093e2a4a2fd40ea6d900a67749f'
SLUG = 'tpd-tpb1-planning-applications-under-12a-16-17-17b'
CATALOGUE = 'https://data.gov.hk/tc-data/dataset/' + SLUG
NOTICE = CATALOGUE + '/resource/ef42083d-903e-4018-8937-140238d2a4c1'
SEARCH = 'https://www.tpb.gov.hk/tc/application-search.html'
CKAN = 'https://data.gov.hk/tc-data/api/3/action/package_show?id=' + SLUG
PORTAL = 'https://portal.csdi.gov.hk/geoportal/?datasetId=7fc6e859-48a7-5a94-bb71-b1c08145d7fd'
SERVICE = 'https://www.ozp.tpb.gov.hk/arcgis2/rest/services/DATA/APP_AMEND_CSDI/FeatureServer'
LAYERS = ('APP_CRT', 'APP_PAST', 'AMEND_CRT', 'AMEND_PAST')
OPERATIONS = ('display', 'transform', 'tiles', 'point', 'distance', 'export', 'offline', 'share')


def public():
    """Static policy only. The terms link leads to the notice, not the licence."""
    return dict(status='unverified', geometry=False, catalogue=CATALOGUE,
                terms=NOTICE, search=SEARCH, layers=list(LAYERS))


def _check(condition, reason):
    if not condition:
        raise ValueError(reason)


def guard(manifest):
    # Strict allow-list. No additional capabilities, probe output, or coordinates.
    _check(type(manifest) is dict and manifest == public() and
           manifest['geometry'] is False and manifest['status'] == 'unverified',
           'application GIS not cleared')


def permit(operation):
    # Future grants must be verified per use, never inferred from service availability.
    raise PermissionError('No TPB GIS operation cleared for publication')


def metadata_url(layer_id=None):
    if layer_id is None:
        return SERVICE + '?f=pjson'
    _check(type(layer_id) is int and 0 <= layer_id <= 65535, 'unexpected layer id')
    return SERVICE + '/' + str(layer_id) + '?f=pjson'


def _pairs(pairs):
    obj = dict(pairs)
    _check(len(obj) == len(pairs), 'duplicate metadata key')
    return obj


def fetch(url):
    # Fixed paths only. No server-supplied links, redirects or queries on feature rows.
    _check(url in (CKAN, metadata_url()) or re.fullmatch(
        re.escape(SERVICE) + r'/[0-9]{1,5}\?f=pjson', url), 'untrusted metadata URL')
    raw = subprocess.check_output([
        'curl', '--disable', '--proto', '=https', '--fail', '--silent',
        '--max-filesize', '1000000', '--connect-timeout', '6', '--max-time', '12',
        '--write-out', '%{http_code}', url], timeout=16)
    _check(raw[-3:] == b'200' and len(raw) <= 1000003, 'metadata unavailable')
    return json.loads(raw[:-3], object_pairs_hook=_pairs)


def catalogue(doc):
    data = doc['result']
    _check(doc['success'] is True and data['name'] == SLUG and
           data.get('state', 'active') == 'active' and not data.get('private'),
           'catalogue changed')
    resources = data['resources']
    _check(len(resources) == 1, 'resource count changed')
    item = resources[0]
    _check(item.get('state', 'active') == 'active' and item['format'].upper() == 'API'
           and item['id'] == NOTICE.rsplit('/', 1)[1]
           and item['url'] in (PORTAL + '&lang=zh-hk', PORTAL),
           'catalogue resource changed')
    notice = ' '.join(filter(None, (data.get('notes'), item.get('description'))))
    _check('使用條款' in notice and '下載' in notice, 'special terms notice missing')
    return hashlib.sha256(notice.encode()).hexdigest()


def _projection(ref):
    _check(ref['wkid'] in (102140, 2326) and ref.get('latestWkid', ref['wkid']) == 2326,
           'unexpected source projection')


def _layer(row):
    _check(row['type'] == 'Feature Layer' and row['geometryType'] == 'esriGeometryPolygon'
           and row['name'] in LAYERS, 'layer identity or geometry type changed')
    metadata_url(row['id'])


def _service(doc):
    _check('error' not in doc and 'features' not in doc and
           'Query' in doc['capabilities'].split(',') and not doc.get('copyrightText'),
           'service response or notice changed')


def discover(doc):
    _service(doc)
    _projection(doc['spatialReference'])
    layers = doc['layers']
    _check(len(layers) == len(LAYERS), 'layer count changed')
    for row in layers:
        _layer(row)
    result = {row['name']: row['id'] for row in layers}
    _check(set(result) == set(LAYERS) and len(set(result.values())) == len(LAYERS),
           'missing or duplicate layer')
    return result


def fields(name):
    schema = dict(OBJECTID='OID', FI_NO='SmallInteger', LST_UPLOAD='Date',
                  Shape__Area='Double', Shape__Length='Double')
    names = 'CASE_NO DPO SCHM_CODE OZP_PLN_NO STATUS LOCAT_ADDR '
    if name.startswith('AMEND_'):
        names += 'PROP_AMEND S12A_DECI S12A_D_DATE'
    else:
        names += 'TYPE_CODE APLY_USE APPEAL_NO S16_DECI S16_D_DATE S17_DECI S17_D_DATE APL_DECI APL_D_DATE'
    schema.update(dict.fromkeys(names.split(), 'String'))
    return {key: 'esriFieldType' + value for key, value in schema.items()}


def validate_layer(name, layer_id, doc):
    _service(doc)
    _layer(doc)
    _check(doc['name'] == name and doc['id'] == layer_id, 'metadata identity changed')
    _projection(doc['extent']['spatialReference'])
    seen = {f['name']: f['type'] for f in doc['fields']}
    _check(len(seen) == len(doc['fields']) and seen == fields(name), 'field schema changed')


def probe(get=fetch, expected_notice=EXPECTED_NOTICE):
    # Independent checks. A catalogue outage should not be mistaken for schema drift.
    failures = []
    def failure(label, err):
        failures.append(label)
        print('::warning::TPB metadata unverified', label, type(err).__name__, str(err) if isinstance(err, ValueError) else '')
    try:
        digest = catalogue(get(CKAN))
        _check(digest == expected_notice, "special-use notice changed")
        print('TPB catalogue and special-use notice present, notice SHA-256', digest)
    except Exception as err:
        failure('catalogue', err)
    try:
        ids = discover(get(metadata_url()))
    except Exception as err:
        failure('service', err)
    else:
        for name in LAYERS:
            try:
                validate_layer(name, ids[name], get(metadata_url(ids[name])))
                print('TPB metadata schema verified', name, ids[name])
            except Exception as err:
                failure(name, err)
    print('TPB publication remains disabled. GIS terms require separate review.')
    return not failures


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe', action='store_true', help='Check live metadata, without storing responses')
    parser.add_argument('--strict', action='store_true', help='Also fail if live metadata is unavailable or changed')
    args = parser.parse_args()
    guard(public())
    if args.probe or args.strict:
        if not probe() and args.strict:
            raise SystemExit(1)
    else:
        print(json.dumps(public(), ensure_ascii=False))
