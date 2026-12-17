"""Offline release tests for targeted project recovery with atomic references."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
import json
import sys

import build as b
import journal


def sample(key, units=451, offset=0):
    layer = key[:-4]
    if key.endswith('count'):
        return b'{"count":1}'
    assert layer in ('ho', 'ha', 'los')
    name = '德田街' if layer != 'ha' else '測試地盤'
    geom = dict(type='MultiPoint', coordinates=[[114.23744+offset, 22.30946]])
    props = dict(COMPLETION_YEAR='2026-27', PROJECT_TITLE_TC=name, PROJECT_TITLE_EN='Site',
                 ESTIMATED_FLAT_NUMBER=units, DISTRICT_COUNCIL_DISTRICTS_TC='觀塘區',
                 HOUSING_TYPE_TC='公共租住房屋', BLDG_CHTNM=name, OS_STATUS='Planned',
                 OS_TYPE='ANCILLARY', LAST_UPDATE=1788307200000)
    return journal.dump(dict(features=[dict(properties=props, geometry=geom)]))


def reject(fn, reason):
    try:
        fn()
    except ValueError as e:
        assert str(e) == reason, str(e)
    else:
        raise AssertionError(reason)


def test(site):
    stamp = '2025-01-01T01:00:00+08:00'
    stats = {k:dict(status='ok', check=stamp, ok=stamp) for k in b.approved}
    meta = dict(policies=b.approved, checked=stamp, latest='2025-01', north=[{'title':'保留'}],
                decisions={}, sales=[], sources=stats)
    keep = b.project('water', dict(pid='water-example', phase='plan', title='水務工程',
                                   g=[dict(type='Point', coordinates=[114.2, 22.3])],
                                   category='water', label='水務', districts=['觀塘區']))
    journal.save(site, dict(records=[keep], meta=meta))
    read = lambda:json.loads((site/'projects.json').read_bytes())
    notes = []
    error = TimeoutError('synthetic')
    pulls = []
    overrides = {}

    def response(key):
        pulls.append(key)
        if key in overrides:
            v = overrides[key]
            if isinstance(v, Exception):
                raise v
            return v
        return sample(key)

    def run(keys, requested):
        notes.clear()
        pulls.clear()
        b.run(only=keys, allow_verified=True)
        assert Counter(pulls) == Counter(i for k in requested for i in b.inputs(k)), pulls
        assert Counter(k for k, _ in notes) == Counter(requested), notes
        data = read()
        b.verify_baseline(data)
        assert keep in data['records'] and data['meta']['north'] == meta['north']
        assert data['meta']['sources']['water'] == stats['water']
        return data

    homes = lambda d:next(r for r in d['records'] if r['origin']=='ho')
    planning = Mock()
    with patch.object(b, 'obtain', response), patch.object(b.rec, 'note', lambda k,e=None:notes.append((k,e))), \
         patch.dict(sys.modules, {'planning':planning}):
        run(set(), [])
        reject(lambda:b.run(only={'bad'}), 'unknown project source')
        # Simulate a slow request. The timestamp belongs to validation, not startup.
        start = b.rec.now() - b.datetime.timedelta(minutes=20)
        clocks = [start + b.datetime.timedelta(minutes=i) for i in (0, 6, 7)]
        with patch.object(b.rec, 'now', side_effect=clocks):
            first = run({'ho'}, ['ho', 'los'])
        assert first['meta']['checked'] == b.rec.stamp(clocks[-1])
        assert all(first['meta']['sources'][k]['ok']==b.rec.stamp(clocks[1]) for k in ('ho','los'))
        assert homes(first)['openSpace']['usage']=='ANCILLARY'
        assert all(exc is None for _, exc in notes)
        assert first['meta']['sources']['los']['count']==1
        overrides.update(hodata=sample('hodata', 600), loscount=error)
        second = run({'los','ha'}, ['ho','los','ha'])
        assert homes(first)==homes(second)
        assert any(r['origin']=='ha' for r in second['records'])
        assert dict(notes)=={'ho':error, 'los':error, 'ha':None}
        for k in ['ho','los']:
            assert second['meta']['sources'][k]['status']=='fallback'
            assert second['meta']['sources'][k]['ok']==first['meta']['sources'][k]['ok']
        delay=b.rec.FetchError('rate_limit', 1800)
        overrides.update(hocount=error, loscount=delay)
        delayed=run({'ho'}, ['ho','los'])
        assert dict(notes)=={'ho':delay, 'los':delay}
        assert homes(delayed)==homes(first)
        overrides.pop('hocount')
        overrides.pop('loscount')
        overrides['losdata']=sample('losdata',offset=.01)
        bad = run({'ho'}, ['ho','los'])
        assert homes(first)==homes(bad) and bad['meta']['sources']['ho']['status']=='fallback'
        overrides.pop('losdata')
        prior_changes = json.loads((site/'changes.json').read_bytes())['months']
        for fault in ('both-moved', 'older', 'truncated', 'duplicate', 'year', 'missing', 'blank'):
            overrides.clear()
            offset = .01 if fault=='both-moved' else 0
            overrides['hodata'] = sample('hodata', 600, offset)
            los=json.loads(sample('losdata',offset=offset))
            props=los['features'][0]['properties']
            if fault=='older': props['LAST_UPDATE'] -= 86400000
            if fault=='year': props['COMPLETION_YEAR']='2029-30'
            if fault=='missing': del props['OS_TYPE']
            if fault=='truncated': los['properties']={'exceededTransferLimit':True}
            if fault=='duplicate':
                props['OBJECTID']=1
                los['features']*=2
                overrides['loscount']=b'{"count":2}'
            overrides['losdata']=b'' if fault=='blank' else journal.dump(los)
            rejected=run({'los'}, ['ho','los'])
            assert homes(rejected)==homes(first), fault
            assert all(rejected['meta']['sources'][k]['status']=='fallback' and
                       rejected['meta']['sources'][k]['ok']==first['meta']['sources'][k]['ok']
                       for k in ('ho','los')), fault
            assert json.loads((site/'changes.json').read_bytes())['months']==prior_changes
        overrides.clear()
        overrides['hodata']=sample('hodata',600)
        fixed = run({'los'}, ['ho','los'])
        assert homes(fixed)['flats']==600 and homes(fixed)['pid']==homes(first)['pid']
        assert fixed['meta']['sources']['ha']==second['meta']['sources']['ha']
        assert all(fixed['meta']['sources'][k]['status']=='ok' for k in ('ho','los'))
        # The same pair count alone must not let an existing project lose
        # its attribution to a different site within a single quarter.
        home=homes(fixed)
        space=next(iter(b.refs('los',{'losdata':sample('losdata'),'loscount':sample('loscount')}).values()))
        old=[dict(home,pid=str(i),title='測試'+str(i)) for i in range(6)]
        matched={r['pid']:r for r in old}
        five={i:dict(space,title=r['title']) for i,r in enumerate(old[:-1])}
        reject(lambda:b.associate(matched,five,old),'housing link mismatch')
        moved={**matched,'X':dict(old[-1],pid='X')}
        moved.pop(old[-1]['pid'])
        reject(lambda:b.associate(moved,dict(five,extra=dict(space,title=old[-1]['title'])),old),
               'reassigned housing link')
        assert not planning.mock_calls
        with patch.object(b, 'obtain', side_effect=error):
            reject(lambda:b.run(), 'no valid project source')
            assert read()==fixed
            b.run(allow_verified=True)
            degraded=read()
            assert degraded['records']==fixed['records']
            assert all(v['status']=='fallback' for v in degraded['meta']['sources'].values())
            assert planning.refresh.call_count==1
        path=site/'changes.json'
        path.write_bytes(path.read_bytes()+b' ')
        reject(lambda:b.run(only={'ho'},allow_verified=True), 'baseline checksum')


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, patch.object(b, 'site', Path(tmp)):
        test(Path(tmp))
    with patch.object(b.rec,'fetch',return_value=b'{}') as fn:
        for key in b.feeds:
            b.obtain(key)
            args, opts = fn.call_args
            assert args[0] == b.feeds[key] and key in b.inputs(args[1])
            assert opts['fmt']==('csv' if key.startswith('bd') else 'json')
    print('PASS project-only recovery, reference and housing coherence, manifest, clock, outage and request attribution')
