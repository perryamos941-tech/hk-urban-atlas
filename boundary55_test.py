"""Synthetic, offline C/D/E tests. No official locations or accuracy claim."""
from dataclasses import replace
from datetime import date, timedelta
from math import hypot
from random import Random
from time import perf_counter

from boundary55 import (Case, Feature, Review, Polygon, MultiPolygon, box, stage,
                        digest, iou, concordant, sources54)


def expect(error, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except error:
        return
    raise AssertionError('Unexpectedly accepted fixture')


X, Y = 800000, 810000
day = date(2025, 6, 30)
tomorrow = day + timedelta(days=1)
scopes = {'outline', 'measure'}
a = Case('A/TEST/1', '16', '2025-06-27', 'cond', 'TEST01', 'rev1')
b = Case('Y/TEST/2', '12A', '2025-06-30', 'partial', 'TEST01', 'rev1')
k, j = a.number, b.number
blank = {name: () for name in sources54.LAYERS}
unit = box(X, Y, X+100, Y+100)
hole = box(X+40, Y+40, X+60, Y+60)
ring = Polygon(unit.exterior, [hole.exterior])
satellite = box(X+110, Y, X+120, Y+10)
site = MultiPolygon([ring, satellite])
candidate = Feature(a, site)
overlap = Feature(b, box(X-20, Y-20, X+10, Y+10))
source = dict(blank, APP_CRT=[candidate], AMEND_PAST=[overlap])


def attested(item, geometry):
    return Review(Feature(item.case, geometry), digest(item.geometry))


def run():
    # Separate, slightly offset synthetic geometries stand in for reviewed outlines.
    review = {k: attested(candidate, MultiPolygon([
        Polygon(box(X, Y, X+99, Y+100).exterior, [hole.exterior]), satellite])),
        j: attested(overlap, box(X-20, Y-19, X+10, Y+10))}
    cases = [a, b]
    first = stage(cases, source, review, day, scopes=scopes)
    assert not first.held and not first.fallback and first.asof == day
    assert first.pick(X, Y) == [k, j]
    assert first.viewport(X+45, Y+45, X+55, Y+55) == []  # hole
    assert first.viewport(X+101, Y, X+109, Y+5) == []    # multipart gap
    assert first.pick(X+112, Y+1) == [k]
    assert first.nearby(X+25, Y+25, 0) == [(0, k)]
    assert first.nearby(X+50, Y+50, 9) == []
    assert first.nearby(X+50, Y+50, 10) == [(10, k)]
    assert first.nearby(X+123, Y-4, 5) == [(5, k)]
    assert first.nearby(X, Y, 200) == [(0, k), (0, j)]
    expect(ValueError, first.nearby, X, Y, -1)
    expect(ValueError, first.viewport, X, Y, X, Y)
    expect(ValueError, first.pick, X, float('nan'))

    assert iou(site, ring) > .9 and not concordant(site, ring)
    assert iou(unit, ring) > .9 and not concordant(unit, ring)
    assert concordant(unit, box(X, Y, X+90, Y+100))
    assert not concordant(unit, box(X, Y, X+89, Y+100))
    assert not concordant(site, MultiPolygon([ring, box(X+130, Y, X+140, Y+10)]))
    assert digest(site) == digest(MultiPolygon([satellite, ring]))

    def update(scans=source, events=cases, proofs=review, operations=scopes, prior=first):
        return stage(events, scans, proofs, tomorrow, scopes=operations, previous=prior)

    def held(reason, **kwargs):
        result = update(**kwargs)
        assert result.held[k] == reason and k not in result.pick(X, Y)
        assert result.changes(first)[k] == 'withheld'
        assert first.pick(X, Y) == [k, j]  # no mutation of last good snapshot

    assert update().changes(first) == {}
    assert update(events=cases[::-1]).changes(first) == {}
    moved = update(dict(source, APP_CRT=[], APP_PAST=[candidate]))
    assert moved.changes(first) == {k: 'layer'}
    held('ambiguous', scans=dict(source, APP_PAST=[candidate]))
    held('ambiguous', scans=dict(source, APP_CRT=[candidate, candidate]))
    held('absent', scans=dict(source, APP_CRT=[]))
    held('section', scans=dict(source, APP_CRT=[], AMEND_CRT=[candidate]))
    held('incomplete', scans={'APP_CRT': [candidate]})
    held('schema', scans=dict(source, APP_CRT=[{'missing': 'decision'}]))
    held('no_review', proofs={})
    held('reference', proofs={k: review[j]})
    held('overlap', proofs={k: attested(candidate, ring)})
    held('identity', scans=dict(source, APP_CRT=[replace(candidate, review_or_appeal=True)]))
    held('geometry', scans=dict(source, APP_CRT=[replace(candidate, wkid=4326)]))
    for invalid in (None, Polygon(), box(0, 0, 30, 30), MultiPolygon([unit, ring]),
                    Polygon([(X, Y), (X+8, Y+8), (X, Y+8), (X+8, Y)])):
        held('geometry', scans=dict(source, APP_CRT=[Feature(a, invalid)]))
    for change in (dict(revision='rev2'), dict(district='TEST02'), dict(section='17'),
                   dict(decided='2025-06-28'), dict(result='yes')):
        held('identity', events=[replace(a, **change), b])
    for result in ('wait', 'temp', 'check'):
        held('decision_pending', events=[replace(a, result=result), b])
    for result in ('withdraw', 'no', 'expired'):
        held('closed', events=[replace(a, result=result), b])
    held('date', events=[replace(a, decided='2025-02-30'), b])

    shifted = Feature(a, MultiPolygon([ring, box(X+110, Y, X+120, Y+9.9)]))
    changed = dict(source, APP_CRT=[shifted])
    held('changed', scans=changed)
    accepted = update(changed, proofs={k: attested(shifted, site), j: review[j]})
    assert accepted.changes(first) == {k: 'geometry'}
    later = replace(a, section='17', decided='2025-07-01', result='yes', revision='rev2')
    next_item = Feature(later, site)
    newest = dict(source, APP_CRT=[next_item])
    proof2 = {k: attested(next_item, site), j: review[j]}
    held('reference', scans=newest, events=[later, b])
    checked = update(newest, [later, b], proof2)
    assert checked.changes(first) == {k: 'record'}
    assert update(newest, [later, b], proof2, prior=checked).changes(checked) == {}
    added = stage([b], source, review, day, scopes=scopes)
    assert first.changes(added) == {k: 'added'}
    assert not stage(cases, source, review, day, scopes=scopes, previous=checked).pick(X, Y)

    reused = update(None)
    assert reused.asof == day and reused.fallback and reused.changes(first) == {}
    held('identity', scans=None, events=[later, b], proofs=proof2)
    held('no_review', scans=None, proofs={})
    held('changed', scans=None, proofs={k: attested(shifted, site)})
    held('outage', scans=None, prior=None)
    expect(PermissionError, update(None, operations={'outline'}).nearby, X, Y, 30)
    for op in sources54.OPERATIONS:
        expect(PermissionError, sources54.permit, op)
    disabled = update(None, operations=())
    assert disabled.changes(first) == {k: 'withheld', j: 'withheld'}
    expect(PermissionError, disabled.pick, X, Y)
    expect(PermissionError, update, operations={'export'})
    expect(ValueError, update, events=[replace(a, number='A/NONTEST/1')])
    expect(ValueError, update, events=[a, a])
    print('PASS synthetic C/D/E identity, IoU, holes, overlap, revisions, outages and revocation')


def benchmark():
    # 18 synthetic group labels, 128 rectangles each. Analytical ground truth
    # is independent of the GEOS predicates and the viewport index.
    index, records, proofs, rectangles = [], [], {}, []
    for i in range(18*128):
        case = replace(a, number='A/TEST/'+str(i), district='TEST%02d' % (1+i//128))
        x, y = X+30*(i % 48), Y+30*(i//48)
        rect = box(x, y, x+20, y+20)
        row = Feature(case, rect)
        index.append(case)
        records.append(row)
        proofs[case.number] = attested(row, box(x, y, x+20, y+19))
        rectangles.append((x, y, case.number))
    loaded = stage(index, dict(blank, APP_PAST=records), proofs, day, scopes=scopes)
    assert not loaded.held
    rng = Random(55)
    times = []
    for _ in range(200):
        x, y, r = X+rng.randrange(1500), Y+rng.randrange(1500), rng.randrange(1, 250)
        window, radial = [], []
        for x0, y0, ident in rectangles:
            dx, dy = max(0, x0-x, x-x0-20), max(0, y0-y, y-y0-20)
            if max(dx, dy) <= r:
                window.append(ident)
                if hypot(dx, dy) <= r:
                    radial.append((round(hypot(dx, dy), 8), ident))
        start = perf_counter()
        visible = loaded.viewport(x-r, y-r, x+r, y+r)
        nearby = loaded.nearby(x, y, r)
        times.append((perf_counter()-start)*1000)
        assert visible == sorted(window)
        assert sorted((round(d, 8), k) for d, k in nearby) == sorted(radial)
    print('PASS synthetic only', len(index), 'fixtures,', len(times),
          'viewport + radius pairs, p95 ms', round(sorted(times)[189], 3))


if __name__ == '__main__':
    run()
    benchmark()
