"""Isolated retries using in-memory CSDI responses. Never poll production or touch its files."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import os

import environment
import extra511
from extra511_test import fixture
import lands
import recovery513 as rec


DAY = '2026-12-17'
NEXT = '2026-12-18'
POINT = dict(type='Point', coordinates=[114.1, 22.3])


def feature(k, number):
    if k in extra511.SOURCES:
        return fixture(k)
    g = POINT
    if k == 'cnp':
        d = dict(PERMIT_TYPE_CHIN='一般建築工程', PERMIT_NO=f'GW-T00{number}-26',
                 ISSUE_ON=DAY, VALIDITY=DAY + ' - 2027-01-31', SITE_ADDRESS_CHIN='天水圍',
                 SITE_ADDRESS_ENG='Tin Shui Wai', DISTRICT_CHIN='元朗區', PERMITTEE_NAME_ENG='PRIVATE_CANARY')
    elif k == 'eia':
        g = dict(type='MultiPoint', coordinates=[POINT['coordinates']])
        d = dict(Applicatio='EIA-1/2025', EIA_Applic='Approved without conditions',
                 Title_of_t='Station', Chinese_Ti='車站', Register_N='R1')
    else:
        if k == 'land_notice':
            g = fixture('slope')['geometry']
        d = {v: '2026年10月1日' if f in ('published', 'sold', 'grant', 'exit', 'cancel', 'eta', 'effective')
             else '200' if f == 'units' else '地段第1號'
             for f, v in lands.REG[k]['fields'].items()}
    return dict(properties=dict(d, OBJECTID=number), geometry=g)


class Wire:
    def __init__(self):
        self.calls = []
        self.notes = []
        self.fault = ()
        self.cnp = 1

    def note(self, k, exc=None):
        self.notes.append((k, type(exc).__name__ if exc else ''))

    def fetch(self, url, k, stage, *, timeout, limit, fmt):
        assert url.startswith('https://portal.csdi.gov.hk/server/') and fmt == 'json'
        assert timeout > 0 and limit > 0
        self.calls.append((k, stage))
        n = self.cnp if k == 'cnp' else 1
        if self.fault == (k, stage):
            if stage == 'metadata':
                raise TimeoutError('test')
            if stage == 'data':
                return b'{"features": []}'
            return b'{}'
        if stage == 'metadata':
            props = extra511.FIELDS[k] if k in extra511.SOURCES else lands.REG[k]['aliases']
            fields = [dict(name=name, alias=alias, type='esriFieldTypeString') for name, alias in props.items()]
            fields.append(dict(name='OBJECTID', alias='OBJECTID', type='esriFieldTypeOID'))
            data = dict(fields=fields, geometryType='esriGeometry'+feature(k, 1)['geometry']['type'],
                        maxRecordCount=400)
        elif stage == 'ids':
            data = dict(objectIds=[1])
        elif stage == 'count':
            data = dict(count=n)
        else:
            assert stage in ('data', 'page')
            data = dict(features=[feature(k, i + 1) for i in range(n)])
        return json.dumps(data).encode()

    def checked(self, keys, error=''):
        assert Counter(self.notes) == Counter((k, error) for k in keys), self.notes
        # ThreadPoolExecutor may cancel a pending sibling after the first error.
        if error:
            assert self.fault in self.calls and {k for k, _ in self.calls} <= set(keys)
        else:
            assert {k for k, _ in self.calls} == set(keys), self.calls
        self.notes.clear()
        self.calls.clear()
        self.fault = ()


def run(path, wire):
    land = path / 'observations.json'
    extra = path / 'extra511.json'
    env = path / 'environment'
    cnp = env / 'cnp.json'
    eia = env / 'eia.json'
    read = lambda p: json.loads(p.read_bytes())
    lands.sync(path=land, today=DAY)
    wire.checked(lands.REG)
    original = read(land)
    wire.fault = ('res_grant', 'count')
    lands.sync(path=land, today=DAY, only={'res_pending'})
    wire.checked(lands.GROUPS['housing'], 'KeyError')
    failed = read(land)
    assert failed == dict(original, housing=dict(original['housing'], fallback=DAY))
    lands.sync(path=land, today=NEXT, only={'consent_cancel'})
    wire.checked(lands.GROUPS['housing'])
    assert read(land) == dict(original, housing=dict(original['housing'], checked=NEXT))
    # A different ledger must not trigger the linked housing or notices refresh.
    lands.sync(path=land, today=NEXT, only={'land_sale'})
    wire.checked(['land_sale'])
    assert read(land)['notices'] == original['notices']

    prior = extra511.sync(path=extra, today=DAY)
    wire.checked(extra511.SOURCES)
    wire.fault = ('lease', 'metadata')
    partial = extra511.sync(path=extra, today=DAY, only={'lease'})
    wire.checked(['lease'], 'TimeoutError')
    assert partial['rows'] == prior['rows']
    assert partial['sources'] == dict(prior['sources'], lease=dict(prior['sources']['lease'], status='fallback'))
    still = extra511.sync(path=extra, today=NEXT, only={'exchange'})
    wire.checked(['exchange'])
    assert still['sources']['lease'] == partial['sources']['lease']
    wire.fault = ('lease', 'page')
    try:
        extra511.sync(path=extra, today=NEXT, only={'lease'}, strict=True)
    except KeyError:
        pass
    else:
        raise AssertionError('missing features in strict mode')
    wire.checked(['lease'], 'KeyError')
    assert read(extra) == still
    recovered = extra511.sync(path=extra, today=NEXT, only={'lease'})
    wire.checked(['lease'])
    assert recovered['sources']['lease']['ok'] == NEXT and recovered['sources']['lease']['status'] == 'ok'
    assert recovered['sources']['slope'] == prior['sources']['slope']

    environment.sync(root=env, today=DAY)
    wire.checked(environment.IDS)
    original = read(cnp)
    assert 'PRIVATE_CANARY' not in str(original)
    wire.fault = ('cnp', 'data')
    environment.sync(root=env, today=DAY)
    wire.checked(['cnp'], 'ValueError')
    assert read(cnp) == dict(original, status='fallback')
    # Explicit retry bypasses the normal seven-day EIA cadence without clearing CNP.
    environment.sync(root=env, today=NEXT, only={'eia'})
    wire.checked(['eia'])
    assert read(eia)['ok'] == NEXT and read(cnp) == dict(original, status='fallback')
    wire.cnp = 2
    for _ in range(2):
        environment.sync(root=env, today=NEXT, only={'cnp'})
        wire.checked(['cnp'])
        after = read(cnp)
        assert after['status'] == 'ok' and after['ok'] == NEXT
        assert [(r['first'], r['new']) for r in after['rows']] == [(DAY, False), (NEXT, True)]

    def stamps():
        return [(p.stat().st_ino, p.stat().st_mtime_ns) for p in (land, extra, cnp, eia)]

    before = stamps()
    for only in (set(), {'unrelated'}):
        lands.sync(path=land, today=NEXT, only=only)
        extra511.sync(path=extra, today=NEXT, only=only)
        environment.sync(root=env, today=NEXT, only=only)
    wire.checked([])
    assert before == stamps()


def outage(env):
    """Exercise the actual reader with two 504s, then the targeted recovery."""
    cnp = env / 'cnp.json'
    before = json.loads(cnp.read_bytes())
    failed = (0, 504, b'PRIVATE_CANARY', 0)
    data = {'features': [feature('cnp', i) for i in (1, 2)]}
    replies = [failed, failed, (0, 200, b'{"count":2}', 0), (0, 200, json.dumps(data).encode(), 0)]
    with patch.object(rec, 'request', side_effect=replies), patch.object(rec.time, 'sleep'), \
            patch.dict(rec.results, clear=True), patch.dict(rec.events, clear=True):
        environment.sync(root=env, today=NEXT, only={'cnp'})
        assert json.loads(cnp.read_bytes()) == dict(before, status='fallback')
        assert list(rec.results) == ['cnp'] and rec.results['cnp'][1] == 'gateway'
        environment.sync(root=env, today=NEXT, only={'cnp'})
        assert json.loads(cnp.read_bytes()) == before
        assert rec.results['cnp'][1] == ''
        assert [v['stage'] for v in rec.events['cnp']] == ['count', 'count', 'count', 'data']
        assert 'PRIVATE_CANARY' not in str(rec.events)


if __name__ == '__main__':
    wire = Wire()
    with TemporaryDirectory() as tmp, redirect_stdout(StringIO()) as logs, patch.dict(os.environ, DOUBLE_READ=''):
        with patch.object(rec, 'fetch', wire.fetch), patch.object(rec, 'note', wire.note):
            run(Path(tmp), wire)
        outage(Path(tmp) / 'environment')
        assert 'PRIVATE_CANARY' not in logs.getvalue()
    print('PASS 11 land and environment sources, atomic housing recovery, strict failure, stale dates, 504, CNP identity and no-op')
