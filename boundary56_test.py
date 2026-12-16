"""V0.5.6 F: run python boundary56_test.py dist. No live GIS calls."""
from dataclasses import replace
from datetime import date
import json
from pathlib import Path
import sys

from shapely.geometry import MultiPolygon, box
from boundary55 import Case, Feature, Review, stage, digest, concordant, iou
from boundary56 import address_flags, append, close_edges, investigate, replay, screen
from sources54 import LAYERS


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('Rejected input accepted')


def hearings():
    first = ['2025-12-30', '16', 'wait', '20254']
    again = ['2026-01-02', '16', 'wait', '20261']
    rejected = ['2026-01-02', '16', 'no', '20261']
    later = ['2026-02-16', '16', 'cond', '20261']

    def data(a, b, c, d):
        return dict(through=['20261'], issues=[], items=[
            ['A/TEST/'+str(i), 'PRIVATE', [], '', events, '', []]
            for i, events in enumerate([a, b, c, d])])

    db = data([first, again], [first, again, later], [again, later], [rejected])
    report = replay(db)
    assert not report['publicGeometry'] and report['allPeriods']['events'] == 8
    assert report['latest']['new'] == report['latest']['revisited'] == 2
    assert report['latest']['multiple'] == report['latest']['earlierWait'] == 2
    assert report['latest']['sameResult'] == report['latest']['resultChanged'] == 1
    assert report['latest']['events'] == 6
    assert 'PRIVATE' not in json.dumps(report) and 'TEST/' not in json.dumps(report)
    reject(replay, data([first, again, rejected], [first], [again], [later]))
    reject(replay, data([first, again, again], [first], [again], [later]))
    reject(replay, data([first, again], [first], [again], [['2026-01-02','12A','wait','20261']]))
    reject(replay, data([['2025-07-01','16','wait','20253']], [again], [again], [later]))
    reject(replay, dict(db, through=['20262']))
    reject(replay, dict(db, issues=['legacy16:20261']))
    # A→B→A within one quarter hides a decision even when the last result agrees.
    review = ['2026-02-19', '17', 'wait', '20261']
    twice = replay(data([first, rejected, review], [first], [again], [later]))
    assert twice['latest']['sameResultNewSection'] == 1
    assert twice['latest']['resultChanged'] == 0 and twice['latest']['extra'] == 1
    for item, addr in zip(db['items'], ['部分', '政府土地及多個地段', 'X', '部份']):
        item[1], item[2] = addr, ['安老']
    flags = address_flags(db)
    assert flags['all'] == dict(total=4, flagged=3)
    assert flags['core'] == flags['care'] == dict(total=3, flagged=2)
    history = append((), [tuple(first), tuple(again)])
    assert history == append(history, [tuple(first), tuple(again)])
    reject(append, history, [tuple(rejected)])
    reject(append, history, [('2025-12-31', '16', 'yes', '20254')])


def narrow_changes():
    x, y = 800000, 810000
    main = box(x, y, x+100, y+100)
    # Hypothetical 2 m tolerance only. Known deviations by construction.
    metres = 2
    counts = [0, 0]
    for depth in (.25, .5, 1, 1.75, 3, 5, 10, 20, 50):
        for width in (1, 2, 4, 8):
            strip = box(x+20, y+100-depth, x+20+width, y+100+depth)
            for variant in (main.union(strip), main.difference(strip)):
                assert concordant(main, variant)
                ok = close_edges(main, variant, metres)
                assert ok == (depth < metres)
                assert close_edges(variant, main, metres) == ok
                counts[int(ok)] += 1
    assert counts == [40, 32]
    for bad in (0, -1, float('nan'), float('inf')):
        reject(close_edges, main, main, bad)
    # A narrow change to an interior ring can pass both aggregate and hole IoUs.
    hole = box(x+20, y+20, x+60, y+60)
    altered = hole.union(box(x+45, y+59, x+46, y+75))
    a, b = main.difference(hole), main.difference(altered)
    assert concordant(a, b) and not close_edges(a, b, metres)
    island = box(x+120, y+20, x+150, y+50)
    original = MultiPolygon([a, island])
    assert close_edges(original, MultiPolygon([island, a]), metres)
    assert not close_edges(original, MultiPolygon([island, b]), metres)
    print('PASS synthetic 72 high-IoU pairs, 40 over test tolerance, 32 inside')


def snapshots():
    day = date(2026, 5, 1)
    k = 'A/TEST/1'
    case = Case(k, '16', '2026-04-30', 'cond', 'TEST01', 'rev1')
    x, y = 800000, 810000
    ref = box(x, y, x+100, y+100)
    shape = ref.union(box(x+20, y+99, x+21, y+120))
    assert iou(ref, shape) > .998
    scans = dict.fromkeys(LAYERS, ())
    scopes = {'outline', 'measure'}

    def batch(c, geometry):
        return (dict(scans, APP_CRT=[Feature(c, geometry)]),
                {k: Review(Feature(c, ref), digest(geometry))})

    suspect, review = batch(case, shape)
    inside = x+20.5, y+115
    old = stage([case], suspect, review, day, scopes=scopes)
    assert old.pick(*inside) == [k]
    for scan in (suspect, None):
        run = screen([case], scan, review, day, scopes=scopes, previous=old, metres=2)
        assert run.held[k] == 'edge_difference' and not run.pick(*inside)
        assert not run.nearby(*inside, 500) and not run.fallback
    # Even an attested full match must not be shown before its decision date.
    late = replace(case, decided='2026-05-02', revision='rev2')
    corrected = box(x+1, y, x+100, y+100)
    good, proof = batch(case, corrected)
    new, signed = batch(late, corrected)
    future = screen([late], new, signed, day, scopes=scopes, metres=2)
    assert future.held[k] == 'future_decision' and not future.pick(x+2, y+2)
    prior = screen([case], good, proof, day, scopes=scopes, metres=2)
    assert prior.pick(x+2, y+2) == [k]
    today = date(2026, 5, 2)
    def refresh(inputs, reviews, **other):
        return screen([late], inputs, reviews, today, metres=2, scopes=scopes,
                      previous=other.get('previous', prior))
    assert refresh(None, proof).held[k] == 'identity'
    assert refresh(new, proof).held[k] == 'reference'
    current = refresh(new, signed)
    assert current.changes(prior) == {k: 'record'}
    assert refresh(None, signed, previous=current).fallback
    assert not screen([late], None, signed, today, previous=current, metres=2)._ids
    print('PASS synthetic protrusion, future hearing, same result, timeout and withdrawal of scope')


if __name__ == '__main__':
    hearings()
    narrow_changes()
    snapshots()
    result = investigate(Path(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
    print('PASS aggregate hearing replay against V0.5.5 audit', json.dumps(result, sort_keys=True))
