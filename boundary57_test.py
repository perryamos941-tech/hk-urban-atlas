"""Offline, no requests. Run python boundary57_test.py dist."""
from dataclasses import replace
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
import sys

from shapely.geometry import box

from boundary55 import Case, Feature, Review, digest
from boundary57 import Attestation, Evidence, experiment, investigate, profile
import sources54


def denied(fn, *args):
    try:
        fn(*args)
    except PermissionError:
        return
    raise AssertionError('operation not blocked')


def chronology():
    def hearings(*events):
        return [['2026-01-0'+str(i), section, value, '20261']
                for i, (section, value) in enumerate(events, 1)]
    histories = [hearings(('16', 'no'), ('17', 'wait'), ('17', 'no')),
                 hearings(('16', 'no'), ('17', 'wait'), ('17', 'wait'), ('17', 'yes')),
                 hearings(('17', 'no')), hearings(('12A', 'partial'))]
    assert profile(histories) == dict(total=4, review=3, same16and17=1, changed16and17=1,
                                      repeatedOutcome=1, missing16=1, amendment=1,
                                      partialAmendment=1)


def matrix():
    k = 'A/TEST/71'
    today = date(2026, 5, 1)
    tomorrow = today + timedelta(days=1)
    c = Case(k, '16', '2026-04-29', 'cond', 'TEST', 'R0')
    x, y = 800000, 810000
    point = x+30, y+30
    shape = box(x, y, x+100, y+100)
    clip = box(x, y, x+99, y+100)
    version = Evidence('APP_CRT', sha256(b'synthetic').hexdigest(),
                       sha256(b'only a simulation').hexdigest(), 2,
                       (('2026-01-07', '16', 'wait'), (c.decided, c.section, c.result)))
    row = Feature(c, shape)
    reference = Feature(c, clip)
    scan = dict.fromkeys(sources54.LAYERS, ())
    scan['APP_CRT'] = [row]
    review = Review(reference, digest(shape))
    proof = Attestation(version, review, digest(clip),
                        frozenset({'transform', 'display', 'distance'}), tomorrow)
    before = experiment(c, scan, version, proof, today)
    assert before.pick(*point) == [k] and before.nearby(*point, 0) == [(0, k)]
    cached = experiment(c, None, version, proof, tomorrow, previous=before)
    assert cached.asof == today and cached.fallback and cached.pick(*point) == [k]
    for feeds in (None, scan):
        def run(current=version, ticket=proof, stamp=tomorrow):
            return experiment(c, feeds, current, ticket, stamp, previous=before)

        def blocked(snapshot, cause):
            assert snapshot.held[k] == cause and not snapshot._ids and not snapshot.fallback
            denied(snapshot.pick, *point)
            denied(snapshot.nearby, *point, 500)

        blocked(run(current=None), 'unverified')
        blocked(run(ticket=None), 'unverified')
        blocked(run(stamp=tomorrow+timedelta(days=1)), 'permission')
        for grants in ((), ('original',), ('display',), ('display', 'distance'),
                       ('transform', 'distance'), ('display', 'transform', 'bogus')):
            blocked(run(ticket=replace(proof, uses=frozenset(grants))), 'permission')
        limited = run(ticket=replace(proof, uses=proof.uses-{'distance'}))
        assert limited.pick(*point) == [k]
        denied(limited.nearby, *point, 500)
        for patch in (dict(layer='APP_PAST'), dict(package_sha='1'*64), dict(terms_sha='2'*64),
                      dict(fi_no=3), dict(history=version.history[-1:])):
            new = replace(version, **patch)
            blocked(run(new), 'edition')
            if feeds is None and new.layer == version.layer:
                blocked(run(new, replace(proof, evidence=new)), 'stale')
        for patch, label in [
                (dict(terms_sha='b2c6d5a6'), 'edition'), (dict(fi_no=False), 'revision'),
                (dict(history=version.history[::-1]), 'history'),
                (dict(history=version.history*2), 'history'),
                (dict(history=(('2026-01-01','17B','yes'),)+version.history), 'history')]:
            changed = replace(version, **patch)
            blocked(run(changed, replace(proof, evidence=changed)), label)
        ref_change = replace(review, reference=replace(reference, geometry=shape))
        blocked(run(ticket=replace(proof, review=ref_change)), 'reference')

    changed_scan = dict(scan, APP_CRT=[replace(row, geometry=clip)])
    assert experiment(c, changed_scan, version, proof, today).held[k] == 'changed'
    moved = dict(scan, APP_CRT=[], APP_PAST=[row])
    assert experiment(c, moved, version, proof, today).held[k] == 'layer'
    assert experiment(c, dict(scan, APP_PAST=[row]), version, proof, today).held[k] == 'ambiguous'
    assert experiment(c, dict(scan, APP_CRT=[replace(row, review_or_appeal=True)]),
                      version, proof, today).held[k] == 'identity'
    past = replace(version, layer='APP_PAST', package_sha='3'*64)
    fresh = experiment(c, moved, past, replace(proof, evidence=past), tomorrow, previous=before)
    assert fresh.changes(before) == {k:'layer'}
    for num, sec, decision, expected in [('A/TEST/72','17','yes','history'),
                                         ('Y/TEST/73','12A','partial','partial'),
                                         ('Y/TEST/74','12A','yes', None)]:
        case = replace(c, number=num, section=sec, result=decision)
        layer = 'AMEND_CRT' if sec == '12A' else 'APP_CRT'
        src = replace(version, layer=layer, history=((case.decided, sec, decision),))
        rev = replace(review, reference=replace(reference, case=case))
        ticket = replace(proof, evidence=src, review=rev)
        sample = dict.fromkeys(sources54.LAYERS, ())
        sample[layer] = [replace(row, case=case)]
        test = experiment(case, sample, src, ticket, today)
        if expected:
            assert test.held[num] == expected and not test._ids
        else:
            assert test.pick(*point) == [num]
    sources54.guard(sources54.public())
    for op in (*sources54.OPERATIONS, 'original'):
        denied(sources54.permit, op)
    print('PASS synthetic provenance, layer moves, scope expiry and timeout tests')


if __name__ == '__main__':
    chronology()
    matrix()
    report = investigate(Path(sys.argv[1] if len(sys.argv)>1 else 'dist'))
    assert not report['publicGeometry']
    for pool in report['counts'].values():
        assert pool['review'] == pool['missing16'] + pool['same16and17'] + pool['changed16and17']
        assert pool['partialAmendment'] <= pool['amendment'] <= pool['total'] - pool['review']
    print('PASS aggregate-only review history', json.dumps(report, sort_keys=True))
