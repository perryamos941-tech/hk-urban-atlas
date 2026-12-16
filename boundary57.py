"""Offline E research. Real inputs stop at aggregate hearing counts.

The separate experiment below accepts one synthetic A/TEST or Y/TEST case at
a time. It has no publisher, feature service, licence parser or export path.
"""
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import re
import sys

import sources54
from boundary55 import Feature, Review, digest, valid
from boundary56 import screen
from readiness55 import ENDED, RESULTS
from trial54 import CORE, check, pairs, read_items


def profile(histories):
    """Count each application once even if section 17 has multiple hearings."""
    last = [h[-1] for h in histories]
    reviews = [h for h in histories if h[-1][1] == '17']
    compared = []
    for history in reviews:
        original = [e for e in history if e[1] == '16']
        if original:
            compared.append((original[-1][2], history[-1][2]))
    return dict(total=len(last), review=len(reviews),
                missing16=len(reviews)-len(compared),
                same16and17=sum(a == b for a, b in compared),
                changed16and17=sum(a != b for a, b in compared),
                repeatedOutcome=sum(any(a[2] == b[2] for a, b in pairwise(h))
                                    for h in histories),
                amendment=sum(e[1] == '12A' for e in last),
                partialAmendment=sum(e[1:3] == ['12A', 'partial'] for e in last))


def investigate(root):
    manifest = json.loads((root/'release.json').read_bytes(), object_pairs_hook=pairs)
    raw = (root/'planning.json').read_bytes()
    check(sha256(raw).hexdigest() == manifest['files']['planning.json'])
    db = json.loads(raw, object_pairs_hook=pairs)
    rows = read_items(db)
    pools = {k: [] for k in ('all', 'core', 'care')}
    for number, (tags, history) in rows.items():
        check(len(history) == len({e[0] for e in history}))
        check(all(e[2] in RESULTS and (e[1] == '12A') == number.startswith('Y/')
                  for e in history))
        pools['all'].append(history)
        if CORE.intersection(tags) and history[-1][2] not in ENDED:
            pools['core'].append(history)
            if '安老' in tags:
                pools['care'].append(history)
    quarter = max(h[-1][3] for h in pools['all'])
    check(quarter == db['through'][0])
    return dict(through=quarter, publicGeometry=False,
                counts={k: profile(v) for k, v in pools.items()})


@dataclass(frozen=True)
class Evidence:
    layer: str
    package_sha: str
    terms_sha: str
    fi_no: int
    history: tuple  # chronological (date, section, result) triples


@dataclass(frozen=True)
class Attestation:
    evidence: Evidence
    review: Review
    reference_sha: str
    uses: frozenset
    until: date


def reason(case, current, proof, day):
    """Hypothetical transformed display only. No implied rights from original format."""
    if not isinstance(proof, Attestation) or not isinstance(current, Evidence):
        return 'unverified'
    if (not isinstance(proof.uses, frozenset) or
            not proof.uses <= set(sources54.OPERATIONS) | {'original'} or
            not {'display', 'transform'} <= proof.uses or
            type(proof.until) is not date or day > proof.until):
        return 'permission'
    if (current != proof.evidence or current.layer not in sources54.LAYERS or
            any(type(s) is not str or not re.fullmatch('[0-9a-f]{64}', s)
                for s in (current.package_sha, current.terms_sha))):
        return 'edition'
    if type(current.fi_no) is not int or current.fi_no < 0:
        return 'revision'
    if case.result == 'partial':
        return 'partial'
    h = current.history
    if not isinstance(h, tuple) or not h or h[-1] != (case.decided, case.section, case.result):
        return 'history'
    sections = {'12A'} if case.number.startswith('Y/') else {'16'}
    for event in h:
        if (not isinstance(event, tuple) or len(event) != 3 or
                not all(type(v) is str for v in event) or
                event[1] not in sections or event[2] not in RESULTS):
            return 'history'
        try:
            if date.fromisoformat(event[0]).isoformat() != event[0]:
                return 'history'
        except ValueError:
            return 'history'
    if any(a[0] >= b[0] for a, b in pairwise(h)):
        return 'history'
    ref = proof.review
    if (not isinstance(ref, Review) or not isinstance(ref.reference, Feature)
            or not valid(ref.reference) or
            proof.reference_sha != digest(ref.reference.geometry)):
        return 'reference'
    return None


def experiment(case, scans, current, proof, day, *, previous=None, metres=2):
    """Re-check provenance even on simulated timeout. Scope is per case.

    'current' is an independently verified inventory. If its status is unknown
    during a timeout pass None. A stale local inventory cannot stand in for it.
    """
    why = reason(case, current, proof, day)
    scopes = set()
    if not why:
        scopes.add('outline')
        if 'distance' in proof.uses:
            scopes.add('measure')
        layer = current.layer
        if scans is None:
            if previous is None or previous._items.get(case.number, (None,))[0] != layer:
                why = 'layer'
            elif getattr(previous, '_evidence57', None) != current:
                why = 'stale'
        elif (not isinstance(scans, dict) or not isinstance(scans.get(layer), (tuple, list))
              or len(scans[layer]) != 1 or not isinstance(scans[layer][0], Feature)
              or scans[layer][0].case != case):
            why = 'layer'
    # Rebuild the index even when a grant or custody check has failed.
    keep = {} if why else {case.number: proof.review}
    snapshot = screen([case], scans, keep, day, metres=metres, previous=previous,
                      scopes=scopes if not why else ())
    if why:
        snapshot.held[case.number] = why
    if snapshot._items:
        snapshot._evidence57 = current
    return snapshot


if __name__ == '__main__':
    print(json.dumps(investigate(Path(sys.argv[1])), sort_keys=True))
