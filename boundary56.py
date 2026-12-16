"""V0.5.6 F, offline research only. No service, GIS input or publication path.

Replay the chronology of released hearings, separately test synthetic shapes.
A replay is not a record of which data was actually available on those dates.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import json
from math import isfinite
import re

from shapely.geometry import Polygon
from boundary55 import concordant, iou, parts, stage
from readiness55 import ENDED, RESULTS, audit
from trial54 import CORE, check, pairs, read_items


def append(history, batch):
    """Replay an ordered case batch. Reject conflicting or backdated updates."""
    dated = {e[0]: e for e in history}
    for e in batch:
        if e[0] in dated:
            check(dated[e[0]] == e)
        else:
            check(not history or e[0] > history[-1][0])
            dated[e[0]] = e
            history += (e,)
    return history


def replay(data):
    rows = read_items(data)
    by_quarter = defaultdict(lambda: defaultdict(list))
    for k, (_, history) in rows.items():
        check(len(history) == len({e[0] for e in history}))
        for e in history:
            check(e[2] in RESULTS and (e[1] == '12A') == k.startswith('Y/'))
            by_quarter[e[3]][k].append(tuple(e))
    previous = {}
    total = Counter()
    periods = sorted(by_quarter)
    check(periods[-1] == data['through'][0])
    # Do not silently certify an interval with a missing quarter.
    def index(q):
        return 4 * int(q[:4]) + int(q[-1])

    check(index(periods[-1]) - index(periods[0]) + 1 == len(periods))
    partial = sorted({s.split(':')[1] for s in data['issues']
                      if re.fullmatch(r'legacy16:[0-9]{4}[1-4]', s)})
    check(all(q in by_quarter and all(e[1] != '16' for group in by_quarter[q].values()
                                     for e in group) for q in partial))
    for q in periods:
        c = Counter(resultChanged=0, sameResult=0, repeatWait=0,
                    sameResultNewSection=0, fromWaitToDecision=0)
        for k, batch in by_quarter[q].items():
            before = previous.get(k, ())
            after = append(before, batch)
            check(after == append(after, batch))
            previous[k] = after
            c.update(dict(events=len(batch), new=not before, revisited=bool(before),
                          multiple=len(batch) > 1, extra=len(batch)-1))
            if before:
                changed = before[-1][2] != after[-1][2]
                c['resultChanged' if changed else 'sameResult'] += 1
                if not changed:
                    c['repeatWait'] += int(after[-1][2] == 'wait')
                    c['sameResultNewSection'] += int(before[-1][1] != after[-1][1])
                if before[-1][2] == 'wait' and after[-1][2] not in ('wait', 'check'):
                    c['fromWaitToDecision'] += 1
            # Only the last event of the quarter would survive a last-row import.
            c['earlierWait'] += sum(e[2] == 'wait' for e in batch[:-1])
        check(c['events'] == c['new'] + c['revisited'] + c['extra'])
        check(c['revisited'] == c['resultChanged'] + c['sameResult'])
        total.update(c)
    check(all(previous[k] == tuple(map(tuple, events)) for k, (_, events) in rows.items()))
    # Quarterly sums count case-quarter pairs, not distinct applications.
    return dict(publicGeometry=False, first=periods[0], through=periods[-1],
                quarters=len(periods), partial16=partial,
                latest=dict(c), allPeriods=dict(total))


def address_flags(data):
    # Wording only. Neither presence nor absence proves parcel coverage.
    pools = {g: dict(total=0, flagged=0) for g in ('all', 'core', 'care')}
    for _, address, tags, _, events, _, _ in data['items']:
        groups = ['all']
        if CORE.intersection(tags) and events[-1][2] not in ENDED:
            groups.append('core')
            if '安老' in tags:
                groups.append('care')
        hit = re.search(r'政府土地|部[份分]|多個地段', address)
        for group in groups:
            pools[group]['total'] += 1
            pools[group]['flagged'] += int(bool(hit))
    return pools


def investigate(root):
    # No raw source files. Pin the exact same published inputs as V0.5.5.
    baseline = audit(root)
    files = json.loads((root/'release.json').read_bytes(), object_pairs_hook=pairs)['files']
    data = (root/'planning.json').read_bytes()
    check(sha256(data).hexdigest() == files['planning.json'])
    db = json.loads(data, object_pairs_hook=pairs)
    result = replay(db)
    result['addressPhrases'] = address_flags(db)
    for g, pool in result['addressPhrases'].items():
        check(pool['total'] == baseline['counts'][g].get('total', 0))
    counts = baseline['counts']['all']
    check(result['through'] == baseline['quarter'] and baseline['publicGeometry'] is False)
    check(result['allPeriods']['new'] == counts['total'])
    check(result['allPeriods']['events'] == counts['events'])
    for key, old in [('new', 'new'), ('revisited', 'revisited'),
                     ('resultChanged', 'changed'), ('fromWaitToDecision', 'deferralResolved')]:
        check(result['latest'].get(key, 0) == counts[old])
    return result


def close_edges(left, right, metres):
    """Areal agreement can hide a long, narrow protrusion.

    Compare both directions along complete boundaries, not just vertices. Match
    holes within their own component. The round buffer approximates curves, so
    a borderline match can be withheld. No production tolerance is implied.
    """
    if not isfinite(metres) or metres <= 0:
        raise ValueError('Explicit positive test tolerance required')
    if not concordant(left, right):
        return False

    def inside_band(x, y):
        return (x.buffer(metres, quad_segs=16).covers(y) and
                y.buffer(metres, quad_segs=16).covers(x))

    def align(first, second, compare):
        free = list(second)
        for x in first:
            matches = [i for i, y in enumerate(free) if iou(x, y) >= .90]
            if len(matches) != 1 or not compare(x, free.pop(matches[0])):
                return False
        return not free

    def component(a, b):
        return (inside_band(a.exterior, b.exterior) and
                align([Polygon(h) for h in a.interiors], [Polygon(h) for h in b.interiors],
                      lambda x, y: inside_band(x.exterior, y.exterior)))

    return align(parts(left), parts(right), component)


def screen(cases, scans, reviews, day, *, metres, scopes=(), previous=None):
    """Apply V0.5.5 first. Recheck its survivors even on simulated outages."""
    cases, scopes = list(cases), frozenset(scopes)
    snapshot = stage(cases, scans, reviews, day, scopes=scopes, previous=previous)
    rejected = {}
    for k, (_, item) in snapshot._items.items():
        if item.case.decided > day.isoformat():
            rejected[k] = 'future_decision'
        elif not close_edges(item.geometry, reviews[k].reference.geometry, metres):
            rejected[k] = 'edge_difference'
    if not rejected:
        return snapshot
    # Rebuild the spatial index so refused shapes cannot leak via distance queries.
    filtered = stage(cases, scans, {k: v for k, v in reviews.items() if k not in rejected},
                     day, scopes=scopes, previous=previous)
    filtered.held.update(rejected)
    return filtered


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    print(json.dumps(investigate(cli.parse_args().root), sort_keys=True))
