"""Offline coverage of the five CSDI tables, atomic staging and download guards."""
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
import registry53 as r


def fixture(layer):
    fields = {key: None for key in r.LAYERS[layer][2].split()}
    return json.dumps(dict(type='FeatureCollection', name=layer, features=[
        dict(type='Feature', geometry=None, properties=fields)])).encode()


def fake(layer, path, deadline):
    path.write_bytes(fixture(layer))


def run():
    limits = {k: (100, 4000, schema) for k, (_, _, schema) in r.LAYERS.items()}
    with tempfile.TemporaryDirectory() as tmp, patch.object(r, 'LAYERS', limits):
        work = Path(tmp)
        with patch.object(r, '_fetch', fake):
            info = r.download(work)
            assert info == r.metadata(work)
            assert len(info['digest']) == 64 and all(len(v['sha256']) == 64 for v in info['files'].values())
            assert set(f.name for f in work.iterdir()) == set(r.LAYERS)
            assert not {'Lot', 'LotRegister'} & info['files'].keys()
            try:
                r.download(work)
            except FileExistsError:
                pass
            else:
                raise AssertionError('unexpected overwrite')
        for bad in (b'error', b'!'*5000, fixture('LandInformation')[:-1],
                    fixture('Amalgamation'), fixture('LandInformation').replace(b'LotCSUID', b'Drifted'),
                    fixture('LandInformation').replace(b'"geometry": null', b'"geometry": {}')):
            def broken(layer, path, deadline):
                if layer == 'LandInformation':
                    path.write_bytes(bad)
                else:
                    fake(layer, path, deadline)
            with patch.object(r, '_fetch', broken):
                try:
                    r.download(work / 'check')
                except ValueError:
                    assert not list((work / 'check').iterdir())
                else:
                    raise AssertionError('invalid fixture accepted')
        with patch.object(r.subprocess, 'run', side_effect=TimeoutError):
            try:
                r.download(work / 'check')
            except TimeoutError:
                assert not list((work / 'check').iterdir())
            else:
                raise AssertionError('timeout not propagated')
    print('PASS registry53 staged download, schema, wrong layer, truncation, timeout, size limits')


if __name__ == '__main__':
    run()
