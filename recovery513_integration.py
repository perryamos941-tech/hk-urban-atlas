"""Exercise the production scheduler against a copy of the verified main data."""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from unittest.mock import patch
import recovery513 as r
import refresh513 as flow
import build, environment, works, extra511, lands, replay

def check():
    origin=Path.cwd()
    with TemporaryDirectory() as tmp,contextlib.chdir(tmp),patch.object(build,'site',Path('site')):
        for f in ('site/projects.json','site/changes.json','site/manifest.json','replay.json',
                  'environment/cnp.json','environment/eia.json','observations.json','extra511.json',
                  'excavations.json','closures.json'):
            Path(f).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(origin/f,f)
        def versions():
            return {p:hashlib.sha256(p.read_bytes()).digest() for p in Path('.').rglob('*.json') if p!=r.DB}
        initial=versions()
        with patch.object(r,'request',side_effect=AssertionError('release network')):
            flow.run('release')
        assert not r.results and not r.events and initial==versions()
        queue=r.read_state()
        # Simulate a new independent incident; previously failed groups are not due.
        for name,v in queue.items():
            v['next']=''
        queue['cnp'].update(status='fallback', reason='timeout',next=r.stamp(r.now()),day='',retries=0,failures=1)
        r.save(queue)
        before=r.loaded('environment/cnp.json')
        with patch.object(r,'request',return_value=(0,504,b'untrusted',0)), patch.object(r.time,'sleep'):
            flow.run('retry')
            after=r.read_state()
            assert set(r.results)=={'cnp'} and set(r.events)=={'cnp'}
            assert after['cnp']['reason']=='gateway' and after['cnp']['retries']==1
            assert after['cnp']['ok']==queue['cnp']['ok']
            assert r.loaded('environment/cnp.json')['rows']==before['rows']
            flow.run('retry')
            assert not r.events and not r.results and after==r.read_state()
        target=r.read_state()
        target['cnp']['next']=''
        for key in ['ho','los','exchange','land_sale','permits']:
            target[key].update(status='fallback',reason='gateway',next=r.stamp(r.now()),day='',retries=0,failures=1)
        r.save(target)
        with patch.object(r,'request',return_value=(28,0,b'',0)),patch.object(r.time,'sleep'):
            flow.run('retry')
        assert set(r.results)=={'ho','los','exchange','land_sale','permits'}
        assert all(k in r.events for k in r.results)
        assert (r.loaded('site/projects.json')['records']==r.loaded(origin/'site/projects.json')['records'])
        assert r.loaded('extra511.json')['rows']==r.loaded(origin/'extra511.json')['rows']
        old=r.loaded(origin/'observations.json')
        new=r.loaded('observations.json')
        assert old['housing']==new['housing'] and old['notices']==new['notices']
        assert old['lots']['rows']==new['lots']['rows']
        assert all(versions()[p]==initial[p] for p in (Path('closures.json'),Path('excavations.json'),Path('environment/eia.json')))
        assert r.loaded('replay.json')['checked']==r.loaded('site/projects.json')['meta']['checked']
        assert all(v['ok']==queue[k]['ok'] for k,v in r.read_state().items())
        print('PASS release without network, selective recovery, cooldown, real records and history intact')
if __name__=='__main__':
    check()
