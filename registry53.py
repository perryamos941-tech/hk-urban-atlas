"""Fetch the five non-spatial LandsD public Lot lookup tables into a temporary workspace.

The CSDI file API serves these layers as individual GeoJSON files. Never fetch
Lot geometry, ownership records, or the LotRegister. lot53 validates each row.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

DATASET = 'landsd_rcd_1637217253134_22729'
SOURCE = 'https://portal.csdi.gov.hk/csdi-webpage/dataset/' + DATASET
CATALOG = 'https://data.gov.hk/tc-data/dataset/hk-landsd-openmap-landsd-lot'
TERMS = 'https://portal.csdi.gov.hk/csdi-webpage/doc/TNC'
CREDIT = '資料來源及知識產權歸香港特別行政區政府、地政總署及相關機構 · 空間數據共享平台 CSDI'
BASE = 'https://portal.csdi.gov.hk/csdi-webpage/file-api?dataset_id=' + DATASET + '&format=geojson&layer_name='
# Network and disk safeguards in bytes. Check the two largest layers first.
LAYERS = {
    'LandInformation': (80_000_000, 230_000_000, 'LotCSUID LotCode LotNumber LotNumberAlpha SectionCode'),
    'PRNLotCSUID': (40_000_000, 130_000_000, 'PRN LotCSUID'),
    'Subdivision': (10_000_000, 45_000_000, 'SubdividedLotPRN SubdivisionDate ParentLotPRN'),
    'Amalgamation': (220_000, 2_000_000, 'ChildLotPRN AmalgamatingDate ParentLotPRN'),
    'CT_LotCode': (80_000, 400_000, 'Code Description'),
}


def _get(layer, path, deadline, start=None, stop=None, validator=None):
    seconds = math.floor(deadline - time.monotonic())
    if seconds < 1:
        raise TimeoutError('CSDI Lot download deadline')
    headers = path.with_suffix('.headers')
    curl = ['curl', '--disable', '--proto', '=https', '--proto-redir', '=https',
            '--max-redirs', '3', '--connect-timeout', '15', '--max-time', str(seconds),
            '--speed-limit', '2048', '--speed-time', '50', '--max-filesize', str(LAYERS[layer][1]),
            '--retry', '1', '--retry-delay', '3', '--fail', '--silent', '--show-error',
            '--location', '--dump-header', str(headers), '--output', str(path)]
    if start is not None:
        curl.extend(['--range',str(start)+'-'+str(stop)])
    if validator:
        curl.extend(['--header','If-Range: '+validator])
    subprocess.run(curl+[BASE+layer],check=True,timeout=max(1,deadline-time.monotonic()))
    text=headers.read_text(encoding='latin1').strip().split('\n\n')[-1].splitlines()
    fields={k.strip().lower():v.strip() for k,sep,v in (r.partition(':') for r in text[1:]) if sep}
    return int(text[0].split()[1]), fields


def _fetch(layer, path, deadline):
    # Prefer one uninterrupted transfer. For large range-capable official files,
    # join bounded parts only with an unchanged server validator and exact lengths.
    size=8*1024**2
    large=LAYERS[layer][0]>size
    status,headers=_get(layer,path,deadline,0 if large else None,size-1)
    if status==200:
        print('CSDI single file',layer,path.stat().st_size,flush=True)
        return
    hdr=headers.get('content-range','')
    match=re.fullmatch('bytes 0-'+str(size-1)+'/([0-9]+)',hdr)
    if status!=206 or not large or not match or path.stat().st_size!=size:
        raise ValueError('bad CSDI response '+layer)
    total=int(match[1])
    if not LAYERS[layer][0]<=total<=LAYERS[layer][1]:raise ValueError('length changed')
    field='etag' if headers.get('etag','').startswith('"') else 'last-modified'
    validator=headers.get(field)
    if not validator or not validator.isascii() or len(validator)>150:
        if _get(layer,path,deadline)[0]!=200:raise ValueError('no full download')
        return
    def part(start):
        end=min(start+size,total)-1
        dest=path.with_name(layer+'-'+str(start))
        code,meta=_get(layer,dest,deadline,start,end,validator)
        if (code!=206 or meta.get(field)!=validator or dest.stat().st_size!=end-start+1
            or meta.get('content-range')!=f'bytes {start}-{end}/{total}'):
            raise ValueError('inconsistent CSDI file '+layer)
        return dest
    import shutil
    with ThreadPoolExecutor(2) as pool, path.open('ab') as out:
        for dest in pool.map(part,range(size,total,size)):
            with dest.open('rb') as fp:shutil.copyfileobj(fp,out)
            dest.unlink()
    print('CSDI validated ranges',layer,total,flush=True)


def _inspect(layer, path):
    minimum, maximum, fields = LAYERS[layer]
    size = path.stat().st_size
    if not minimum <= size <= maximum:
        raise ValueError(layer + ' size drift')
    with path.open('rb') as f:
        head = f.read(4096).decode('utf-8-sig', errors='replace')
        prefix = re.match(r'\s*\{\s*"type"\s*:\s*"FeatureCollection"\s*,\s*"name"\s*:\s*"' +
                          re.escape(layer) + r'"\s*,\s*"features"\s*:\s*\[\s*', head)
        if not prefix:
            raise ValueError(layer + ' schema drift')
        first, _ = json.JSONDecoder().raw_decode(head, prefix.end())
        if (first.get('type') != 'Feature' or first['geometry'] is not None
                or not set(fields.split()) <= first['properties'].keys()):
            raise ValueError(layer + ' fields changed')
        f.seek(-100, os.SEEK_END)
        if not re.search(rb'\}\s*\}\s*\]\s*\}\s*\Z', f.read()):
            raise ValueError(layer + ' truncated')
        f.seek(0)
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    return dict(url=BASE + layer, bytes=size, sha256=digest)


def metadata(folder):
    """Check the staged layer identities and return source/version metadata only."""
    files = {k: _inspect(k, Path(folder) / k) for k in LAYERS}
    digest = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return dict(source=SOURCE, catalog=CATALOG, terms=TERMS, credit=CREDIT,
                digest=digest, files=files)


def download(folder):
    """Supply an unused scratch directory. No output is made until every fetch passes."""
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    if any(os.path.lexists(out / k) for k in LAYERS):
        raise FileExistsError('Use a fresh Lot staging directory')
    deadline = time.monotonic() + 1300
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        staging = Path(tmp)
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda k: _fetch(k, staging / k, deadline), LAYERS))
        info = metadata(staging)
        for k in LAYERS:
            os.replace(staging / k, out / k)
    return info


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        info = download(tmp)
        print('CSDI Lot', len(info['files']), 'tables',
              sum(item['bytes'] for item in info['files'].values()), 'bytes', info['digest'][:16])
