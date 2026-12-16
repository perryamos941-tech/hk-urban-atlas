"""Synthetic CI tests for the offline decision audit. No production archives required."""
import io
import json
from pathlib import Path
import tempfile
import zipfile
import trial54 as t


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('trial failed to withhold bad data')


event = ['2025-04-10', '16', 'cond', '20252']
deferred = ['2025-03-11', '16', 'wait', '20251']
settings = dict(S16_D_DATE=event[0], S16_DECI='A - Approved with conditions',
                S17_DECI=None, S17_D_DATE=None, APL_D_DATE=None, APL_DECI=None)
past = [('APP_PAST', settings)]
current = [('APP_CRT', settings)]
newer = [('APP_CRT', dict(settings, S16_D_DATE='2025-05-10'))]


def compare(**change):
    return t.compare(event, [('APP_PAST', dict(settings, **change))])


def run():
    assert t.compare(deferred, past) == 'later'
    assert t.compare(event, []) == 'missing'
    assert t.compare(event, past) == 'matched'
    assert t.compare(event, [('AMEND_CRT', settings)]) == 'section'
    assert compare(S16_D_DATE=None) == 'undated'
    assert compare(S16_D_DATE='2025-02-30') == 'undated'
    assert compare(S16_D_DATE='2025-02-28') == 'earlier'
    assert compare(S16_DECI='Not agreed') == 'decision'
    assert compare(S16_DECI='Unrecognised status') == 'unknown'
    assert compare(S17_D_DATE='2025-05-01') == 'review'
    assert compare(APL_D_DATE='2025-05-02') == 'review'
    assert t.compare(event, past+past) == 'duplicate'
    assert t.compare(event, past+current) == 'overlap'
    assert t.compare(event, past+newer) == 'conflict'
    assert t.transition(current, past) == 'moved'
    assert t.transition(newer, past) == 'changed'
    assert t.transition(past, newer+past) == 'ambiguous'
    assert t.transition(past, []) == 'absent'
    assert t.transition([], current) == 'new'
    assert t.transition(past, past) == 'same'

    def feature(attributes):
        return dict(attributes=attributes, geometry='NEVER_DECODE')
    def pack(row):
        return json.dumps(dict(dummy=True, features=[feature(row)]),
                          separators=(',', ':')).encode()
    app = dict(settings, CASE_NO='A/TEST/1', private='PRIVATE_CANARY')
    amend = dict(CASE_NO='Y/TEST/1', S12A_DECI='Approved', S12A_D_DATE=event[0])
    payload = pack(app)
    # Shape bytes and attachments must be skipped, even with invalid UTF-8.
    assert list(t.fields(io.BytesIO(payload.replace(b'NEVER_DECODE', b'\xfe')))) == [app]
    for bad in [payload[:-1], payload.replace(t.START, b'{"unknown":'),
                payload.replace(b'"CASE_NO":', b'"CASE_NO":"OTHER","CASE_NO":')]:
        rejects(lambda: list(t.fields(io.BytesIO(bad))))
    a = [app['CASE_NO'], '', ['安老'], '', [deferred, event], '', []]
    y = [amend['CASE_NO'], '', ['住宅'], '', [[event[0], '12A', 'yes', '20252']], '', []]
    data = dict(items=[a, y])
    rejects(lambda: t.read_items(dict(items=[a, a])))
    rejects(lambda: t.read_items(dict(items=[a[:4]+[[event, deferred]]+a[5:]])))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)/'historical'
        c = Path(tmp)/'current'
        p.mkdir()
        c.mkdir()

        def write(dest, layer, record, terms=b'\xfe'):
            with zipfile.ZipFile(dest, 'w') as z:
                z.writestr('archive/'+layer+'.json', pack(record))
                if terms:
                    z.writestr(t.TERMS, terms)
        write(p/'perm2.zip', 'APP_PAST', app)
        write(p/'amend.zip', 'AMEND_PAST', dict(amend, CASE_NO='Y/TEST/2'))
        write(c/'amend.zip', 'AMEND_CRT', amend)
        file = c/'perm.zip'
        write(file, 'APP_CRT', dict(app, CASE_NO='A/TEST/2'))
        pinned = t.inventory(p, c)
        assert set(pinned) == set(t.LAYERS)
        report = t.audit(data, p, c)
        assert report['combined']['all']['matched'] == 2
        assert report['historical']['new']['missing'] == 1
        assert report['combined']['care']['matched'] == 1
        assert not report['publicUse']
        assert report['quarterReplay']['added'] == report['quarterReplay']['revisited'] == 1
        assert report['quarterReplay']['repeatStable']
        assert not any(token in json.dumps(report) for token in
                       ('TEST/', '2025-', 'PRIVATE_CANARY', 'NEVER_DECODE', 'CASE_NO'))
        for layer, record, terms in [('APP_CRT', app, b''), ('APP_CRT', app, b'changed'),
                                     ('APP_PAST', app, b'\xfe'), ('APP_CRT', {}, b'\xfe')]:
            write(file, layer, record, terms)
            if terms and layer == 'APP_CRT':
                assert t.inventory(p, c) != pinned
            rejects(lambda: t.audit(data, p, c))
    print('PASS trial54 offline identity, deferred/later decisions, overlapping layers, moves, rights, privacy and quarter replay')


if __name__ == '__main__':
    run()
