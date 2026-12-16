"""Local, aggregate-only audit of decision fields. Never imported by the site.

Use an already released planning.json and private, lawfully held archives:
python trial54.py --planning dist/planning.json --past OLD --current NEW
Each directory contains a permission and an amendment ZIP. Names are
perm2.zip (historical) or perm.zip (current), and amend.zip (either).
No network, geometry parsing, attachments, individual outputs or site files.
An attribute match does not verify location, current validity or reuse rights.
"""
import argparse
import collections
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile
import planning

LAYERS = ('APP_PAST', 'AMEND_PAST', 'APP_CRT', 'AMEND_CRT')
CORE = {'住宅', '安老', '學校', '醫療', '商場'}
SECTIONS = {'APP': ('16', '17'), 'AMEND': ('12A',)}
MAX_MEMBER = 512 * 1024 * 1024
START, STOP = b'{"attributes":', b',"geometry":'
TERMS = 'Terms and Conditions of Use (Applications) - Chi.pdf'


def check(condition):
    if not condition:
        raise ValueError('Invalid or incomplete evidence. No linkage report.')


def pairs(values):
    out = dict(values)
    check(len(values) == len(out))
    return out


def fields(stream):
    """Read the source's compact Esri JSON layout. Skip opaque shape bytes.

    The only text decoded is an attributes object, capped at 128 KiB.
    Consume through EOF to verify the member CRC. Format changes fail closed.
    """
    pending = b''
    opened = False
    total = 0
    endings = 0
    overlap = b''
    while chunk := stream.read(1024 * 1024):
        endings += (overlap + chunk).count(STOP)
        overlap = chunk[-len(STOP)+1:]
        pending += chunk
        while True:
            if not opened:
                i = pending.find(START)
                if i < 0:
                    pending = pending[-64:]
                    break
                check(pending[:i].endswith(b',"features":[' if not total else b'},'))
                pending = pending[i+len(START):]
                opened = True
            j = pending.find(STOP)
            if j < 0:
                check(len(pending) < 131072)
                break
            check(0 < j < 131072)
            row = json.loads(pending[:j], object_pairs_hook=pairs)
            check(isinstance(row, dict))
            yield row
            total += 1
            pending = pending[j+len(STOP):]
            opened = False
    check(not opened and total == endings and total > 0 and pending.rstrip().endswith(b'}]}'))


def archive(path, layer, wanted, known):
    check(layer in LAYERS)
    kind = layer.split('_')[0]
    required = {'S'+s+suffix for s in SECTIONS[kind] for suffix in ('_D_DATE', '_DECI')}
    if kind == 'APP':
        required.update(('APL_D_DATE', 'APL_DECI'))
    with zipfile.ZipFile(path) as z:
        members = [m for m in z.infolist() if PurePosixPath(m.filename).name == layer+'.json']
        # Check inventory metadata only. No attachments are opened. Presence
        # of the accompanying notice cannot authorise any publishing action.
        notes = [m for m in z.infolist() if PurePosixPath(m.filename).name == TERMS]
        check(len(notes) == 1 and notes[0].file_size > 0 and len(members) == 1)
        m = members[0]
        check(0 < m.file_size <= MAX_MEMBER and not m.flag_bits & 1)
        count = 0
        with z.open(m) as stream:
            for a in fields(stream):
                count += 1
                check(isinstance(a.get('CASE_NO'), str) and required <= a.keys())
                k = re.sub(r'\s+', '', a['CASE_NO'].upper())
                if k in wanted:
                    known[k].append((layer, {key: a[key] for key in required}))
        return count, notes[0].CRC


def read_items(data):
    rows = {}
    for row in data['items']:
        ident, _, tags, _, events, _, _ = row
        check(re.fullmatch(r'[AY]/[A-Z0-9/-]+', ident) and ident not in rows)
        check(events and events == sorted(events) and isinstance(tags, list))
        for date, sec, decision, quarter in events:
            day = datetime.date.fromisoformat(date)
            check(date == day.isoformat() and sec in ('16', '17', '12A') and
                  quarter == str(day.year)+str(1+(day.month-1)//3) and
                  isinstance(decision, str))
        rows[ident] = (tags, events)
    check(rows)
    return rows


def compare(event, evidence):
    """Hold duplicates, mismatched events, reviews and subsequent decisions."""
    if not evidence:
        return 'missing'
    if len(evidence) > 1:
        if len({layer for layer, _ in evidence}) == 1:
            return 'duplicate'
        return 'overlap' if all(a == evidence[0][1] for _, a in evidence) else 'conflict'
    layer, a = evidence[0]
    day, sec, dec, _ = event
    key = 'S' + sec
    if sec not in SECTIONS[layer.split('_')[0]]:
        return 'section'
    other = a.get(key+'_D_DATE')
    if not other:
        return 'undated'
    try:
        if datetime.date.fromisoformat(other).isoformat() != other:
            return 'undated'
    except (TypeError, ValueError):
        return 'undated'
    if other != day:
        return 'later' if other > day else 'earlier'
    try:
        status = planning.decision(a[key+'_DECI'].split(' - ', 1)[-1])
    except (KeyError, ValueError, AttributeError, TypeError):
        return 'unknown'
    if status != dec:
        return 'decision'
    if a.get('APL_D_DATE') or (sec == '16' and a.get('S17_D_DATE')):
        return 'review'
    return 'matched'


def transition(previous, now):
    """Single-case comparison between two complete scans. Never infer deletion."""
    if len(now) > 1 or len(previous) > 1:
        return 'ambiguous'
    if not now:
        return 'absent'
    if not previous:
        return 'new'
    old, x = previous[0]
    new, y = now[0]
    if x != y or old.split('_')[0] != new.split('_')[0]:
        return 'changed'
    return 'moved' if old != new else 'same'


def summary(rows, known, latest):
    pools = collections.defaultdict(collections.Counter)
    for ident, (tags, events) in rows.items():
        event = events[-1]
        outcome = compare(event, known.get(ident, ()))
        pools['all'][outcome] += 1
        if events[0][-1] == latest:
            pools['new'][outcome] += 1
        if CORE.intersection(tags) and event[2] not in ('no', 'withdraw', 'expired'):
            pools['core'][outcome] += 1
            if '安老' in tags:
                pools['care'][outcome] += 1
            if event[2] == 'wait':
                pools['deferred'][outcome] += 1
    return {group: dict(total=sum(c.values()), **c) for group, c in pools.items()}


def replay(rows, known, latest):
    # Hold the archive snapshot constant. Rebuild the previous decision set
    # from the public event history, then restore the last quarter twice.
    # No previous address or historic category is inferred from today's tags.
    before = {k: tuple(tuple(e) for e in events if e[-1] < latest)
              for k, (_, events) in rows.items() if events[0][-1] < latest}
    delta = {k: tuple(tuple(e) for e in events if e[-1] == latest)
             for k, (_, events) in rows.items() if events[-1][-1] == latest}

    def restore(old):
        result = dict(old)
        for k, events in delta.items():
            result[k] = tuple(sorted(set(old.get(k, ())) | set(events)))
        return result

    after = restore(before)
    check(after == restore(after) and set(after) == set(rows))
    check(all(after[k][-1] == tuple(r[1][-1]) for k, r in rows.items()))
    reused = before.keys() & delta.keys()
    return dict(before=len(before), restored=len(after),
                added=len(delta)-len(reused), revisited=len(reused),
                changedResult=sum(before[k][-1][2] != after[k][-1][2] for k in reused),
                oldMatchLost=sum(compare(before[k][-1], known.get(k)) == 'matched' and
                                 compare(after[k][-1], known.get(k)) != 'matched' for k in reused),
                repeatStable=True)


def sources(past, current):
    files = [past/'perm2.zip', past/'amend.zip', current/'perm.zip', current/'amend.zip']
    return zip(LAYERS, files, strict=True)


def inventory(past, current):
    # Reproducibility only. A file fingerprint conveys no display rights.
    out = {}
    for layer, path in sources(past, current):
        with path.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        with zipfile.ZipFile(path) as z:
            record, = [m for m in z.infolist() if PurePosixPath(m.filename).name == layer+'.json']
            terms, = [m for m in z.infolist() if PurePosixPath(m.filename).name == TERMS]
            check(terms.file_size > 0)
            out[layer] = dict(archiveSha256=digest, member=record.filename,
                              memberDate='%04d-%02d-%02d' % record.date_time[:3],
                              noticeCRC32='%08x' % terms.CRC)
    return out


def audit(data, past, current):
    rows = read_items(data)
    latest = max(events[-1][-1] for _, events in rows.values())
    known = collections.defaultdict(list)
    counts = {}
    terms = set()
    report = {'scope': 'local decision comparison only', 'publicUse': False, 'layers': counts}
    for layer, filename in sources(past, current):
        count, crc = archive(filename, layer, rows, known)
        counts[layer] = count
        terms.add(crc)
        if layer == 'AMEND_PAST':
            report['historical'] = summary(rows, known, latest)
    check(len(terms) == 1)
    report['combined'] = summary(rows, known, latest)
    report['quarterReplay'] = replay(rows, known, latest)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('planning', 'past', 'current'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--baseline', action='store_true', help='Require the archived V0.5.4 input fingerprints')
    args = parser.parse_args()
    try:
        if args.baseline:
            pinned = json.loads(Path(__file__).with_name('inventory54.json').read_bytes(), object_pairs_hook=pairs)
            check(inventory(args.past, args.current) == pinned['layers'])
            check(hashlib.sha256(args.planning.read_bytes()).hexdigest() == pinned['planningSha256'])
        report = audit(json.loads(args.planning.read_bytes()), args.past, args.current)
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
            zipfile.BadZipFile, RuntimeError):
        parser.exit(1, 'Evidence incomplete or incompatible. No report produced.\n')
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
