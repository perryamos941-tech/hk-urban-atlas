"""Offline C audit. Run python readiness55.py dist [--baseline PRIVATE_SUMMARY_DIR].

Only aggregate counts leave this process. The optional V0.5.4 comparison checks
the original summary fingerprints. It never assigns their totals to case IDs.
A matching event or address does not prove site identity or a right to display.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from trial54 import CORE, check, pairs, read_items

ENDED = {'no', 'expired', 'withdraw'}
RESULTS = ENDED | {'yes', 'cond', 'partial', 'temp', 'check', 'wait'}
FINGERPRINTS = {
    'evidence53': 'b1bafde944f84ae010d3df67c45cd59c53015968e5b183d9505a11a41df24a96',
    'metrics54': 'ff3dcf5c972e288084add524089a056606d5e6f9cb35fe738b6110dce2db0485',
    'cohorts': '88613b192980087bc96b92a36b60dfe488e8b4fc2d4debc8d2899fef45e3e240'
}


def summarize(db, evidence):
    rows = read_items(db)
    quarter = max(events[-1][-1] for _, events in rows.values())
    check(quarter == db['through'][0] and evidence.keys() <= rows.keys())
    pools = {k: Counter() for k in ('all', 'core', 'care', 'deferredCore')}
    roll = dict(carried=0, deferredAgain=0, otherDecision=0, unresolved=0, nowDeferred=0)
    for key, (tags, events) in rows.items():
        check(all(e[2] in RESULTS for e in events))
        check(len({e[0] for e in events}) == len(events))  # no arbitrary same-day winner
        result = events[-1][2]
        prev = [e for e in events if e[-1] < quarter]
        recent = events[-1][-1] == quarter
        refs = evidence.get(key, {})
        check(refs.keys() <= {'lot', 'door'})
        for kind, entry in refs.items():
            matched = entry['status'] in ({'single', 'multi'} if kind == 'lot' else {'exact'})
            check(matched == bool(entry.get('keys')))
        lot = refs.get('lot', {}).get('status')
        door = refs.get('door', {}).get('status')
        # Cohorts use the latest released tags. No historic tags are inferred.
        if CORE.intersection(tags):
            if prev and prev[-1][2] == 'wait':
                outcome = ('carried' if not recent else 'deferredAgain' if result == 'wait'
                           else 'unresolved' if result == 'check' else 'otherDecision')
                roll[outcome] += 1
            elif result == 'wait':
                roll['nowDeferred'] += 1
        groups = ['all']
        if CORE.intersection(tags) and result not in ENDED:
            groups.append('core')
            if '安老' in tags:
                groups.append('care')
            if result == 'wait':
                groups.append('deferredCore')
        for group in groups:
            pools[group].update(dict(
                total=1, events=len(events), multiple=len(events) > 1,
                review17=any(e[1] == '17' for e in events),
                deferred=result == 'wait', ended=result in ENDED,
                repeatedDeferral=result == 'wait' and any(e[2] == 'wait' for e in events[:-1]),
                new=recent and not prev, revisited=recent and bool(prev),
                changed=recent and bool(prev) and prev[-1][2] != result,
                deferralResolved=recent and bool(prev) and prev[-1][2] == 'wait'
                                 and result not in {'wait', 'check'},
                lot=lot in {'single', 'multi'}, door=door == 'exact',
                reference=lot in {'single', 'multi'} or door == 'exact',
                partialLot=lot == 'partial'))
    counts = {k: {metric: int(n) for metric, n in c.items()} for k, c in pools.items()}
    check(roll['carried'] + roll['deferredAgain'] + roll['nowDeferred']
          == counts['core'].get('deferred', 0))
    return dict(quarter=quarter, publicGeometry=False, counts=counts, coreDeferrals=roll)


def compare_totals(pools, metrics, cohorts):
    # Derive the disposition of the non-deferred remainder by set subtraction.
    check(metrics['publicUse'] is False)
    groups = metrics['combined']
    for cohort, name in [('all', ''), ('core', 'core'), ('care', 'care')]:
        c = pools[cohort]
        old, summary = cohorts['全港'][name], groups[cohort]
        check(c['total'] == old['n'] == summary['total'])
        check((c['lot'], c['door']) == (old['lot'], old['door']))
        check(old['pair'] == summary['matched'])
        for field in ('n', 'pair', 'wait', 'extra'):
            check(old[field] == sum(s[name][field] for k, s in cohorts.items() if k != '全港'))
    core, waits = groups['core'], groups['deferred']
    check(waits['total'] == pools['core']['deferred'])
    replay = metrics['quarterReplay']
    for k, field in [('new', 'added'), ('revisited', 'revisited'), ('changed', 'changedResult')]:
        check(pools['all'][k] == replay[field])
    reasons = ('matched', 'missing', 'later', 'decision')
    for sample in [core, waits]:
        check(sample['total'] == sum(sample.get(k, 0) for k in reasons))
    remaining = {k: core.get(k, 0) - waits.get(k, 0) for k in reasons}
    check(min(remaining.values()) >= 0)
    missing = core['total'] - core['matched']
    deferred = waits['total'] - waits['matched']
    check(deferred == cohorts['全港']['core']['wait'])
    gaps = {d: row['core']['n'] - row['core']['pair']
            for d, row in cohorts.items() if d != '全港'}
    extra = cohorts['全港']['core']['extra']
    check(0 <= extra <= min(missing, pools['core']['reference']))
    return dict(source='archived totals only', unmatched=missing,
                deferredUnmatched=deferred, nonDeferred=remaining,
                withReference=extra, withoutReference=missing-extra, byDistrict=gaps)


def audit(root, baseline=None):
    def load(path, digest=None):
        raw = path.read_bytes()
        check(not digest or sha256(raw).hexdigest() == digest)
        return json.loads(raw, object_pairs_hook=pairs)
    files = load(root/'release.json')['files']
    pins = {}
    def published(name):
        file = name + '.json'
        check(files[file] and (not baseline or files[file] == pins[name]))
        return load(root/file, files[file])
    if baseline:
        pinned = load(Path(__file__).with_name('inventory54.json'))
        pins = dict(FINGERPRINTS, planning=pinned['planningSha256'])
    result = summarize(published('planning'), published('evidence53')['rows'])
    if baseline:
        old = [load(baseline/(k+'.json'), pins[k]) for k in ('metrics54', 'cohorts')]
        result['baseline54'] = compare_totals(result['counts'], *old)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.root, args.baseline), ensure_ascii=False, sort_keys=True))
    except (OSError, KeyError, IndexError, TypeError, ValueError, AttributeError):
        parser.exit(1, 'Incomplete or inconsistent evidence. No report produced.\n')
