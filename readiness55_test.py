"""Synthetic tests for the offline release audit, independent of archived GIS files."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from readiness55 import audit, summarize, compare_totals


def reject(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError('Inconsistent or stale data accepted')


def run():
    a = ['2025-10-03', '16', 'wait', '20254']
    b = ['2026-01-05', '16', 'wait', '20261']
    c = ['2026-01-16', '17', 'cond', '20261']
    d = ['2026-01-19', '16', 'withdraw', '20261']
    db = {'through': ['20261'], 'items': [
        ['A/TEST/1', 'PRIVATE', ['安老', '住宅'], 'X', [a,b], '', []],
        ['A/TEST/2', '', ['住宅'], 'X', [a,c], '', []],
        ['A/TEST/3', '', ['住宅'], 'X', [d], '', []]
    ]}
    refs = {'A/TEST/1': {'lot': {'status': 'partial'}},
            'A/TEST/2': {'lot': {'status': 'single', 'keys': ['PRIVATE']},
                         'door': {'status': 'exact', 'keys': ['PRIVATE']}}}
    report = summarize(db, refs)
    assert not report['publicGeometry'] and 'PRIVATE' not in json.dumps(report)
    assert 'TEST/' not in json.dumps(report)
    assert report['coreDeferrals'] == dict(carried=0, deferredAgain=1, otherDecision=1,
                                           unresolved=0, nowDeferred=0)
    pools = report['counts']
    assert pools['all']['ended'] == pools['all']['new'] == 1
    assert pools['core']['total'] == pools['core']['revisited'] == 2
    assert pools['core']['reference'] == pools['core']['deferralResolved'] == 1
    assert pools['core']['review17'] == pools['deferredCore']['repeatedDeferral'] == 1
    assert pools['care']['reference'] == 0 and pools['care']['partialLot'] == 1
    reject(lambda: summarize(dict(db, through=['20262']), refs))
    reject(lambda: summarize(db, {'A/TEST/9': {}}))
    reject(lambda: summarize(db, {'A/TEST/1': {'lot': {'status': 'partial', 'keys': ['bad']}}}))
    reject(lambda: summarize(dict(db, items=db['items'] * 2), refs))
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        files = {}
        for key, value in [('planning.json', db), ('evidence53.json', {'rows': refs})]:
            raw = json.dumps(value).encode()
            (root/key).write_bytes(raw)
            files[key] = sha256(raw).hexdigest()
        (root/'release.json').write_text(json.dumps(dict(files=files)))
        assert audit(root) == report
        reject(lambda: audit(root, root))  # synthetic release cannot inherit baseline
        (root/'planning.json').write_text('{}')
        reject(lambda: audit(root))
    # Equal totals can mask disjoint sets of unmatched and deferred cases.
    totals = dict(publicUse=False, quarterReplay=dict(added=1, revisited=2, changedResult=1),
                  combined=dict(all=dict(total=3, matched=1), core=dict(total=2, matched=1, later=1),
                                deferred=dict(total=1, matched=1), care=dict(total=1, matched=1)))
    old = {name: dict(n=pools[k]['total'], lot=pools[k]['lot'], door=pools[k]['door'],
                      pair=1, wait=0, extra=0) for name,k in [('', 'all'), ('core','core'), ('care','care')]}
    cohorts = {'全港': old, 'X': old}
    delta = compare_totals(pools, totals, cohorts)
    assert delta['unmatched'] == 1 and delta['deferredUnmatched'] == 0
    assert delta['nonDeferred']['later'] == 1
    totals['combined']['deferred']['missing'] = 1
    reject(lambda: compare_totals(pools, totals, cohorts))
    print('PASS quarterly cohorts, deferrals, text-only evidence, digest checks and aggregate privacy')


if __name__ == '__main__':
    run()
