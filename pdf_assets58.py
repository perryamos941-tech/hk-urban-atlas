"""Package first-party report code, pinned UMD builds and a HK font subset.

Only the build host contacts upstream repositories. Checksums also apply to
cache hits and preinstalled copies. Never run third-party package scripts.
"""
import hashlib
import json
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

from subset58 import makefont

ROOT = Path(__file__).resolve().parent
CACHE = Path.home() / '.cache' / 'hk-atlas-pdf58'
TTC = 'NotoSansCJK-Regular.ttc'
TTC_SHA = 'b76b0433203017ca80401b2ee0dd69350349871c4b19d504c34dbdd80541690a'
TTC_URL = 'https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/Sans/OTC/' + TTC

# npm registry tarball and specific UMD member are independently pinned.
PACKAGES = (
    ('pdf-lib58.js', 'pdf-lib', '1.17.1', 'dist/pdf-lib.min.js',
     'a7cc1eaf12e41e612a7be581162a63b18118aefc01e90f6a1f35347b1f324a1c',
     '0f9a5cad07941f0826586c94e089d89b918c46e5c17cf2d5a3c6f666e3bc694f'),
    ('fontkit58.js', '@pdf-lib/fontkit', '1.1.1', 'dist/fontkit.umd.min.js',
     '6dd0ae9209fce419b2ed76c97166863167b4df56d75fbe3c7f1d1e6e49c85867',
     'd8df561b9fba98e24f2e5130e40948809281bbbc55a20c412359f1a0a5eb35a6'),
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def valid(path, sha):
    return path.is_file() and digest(path.read_bytes()) == sha


def obtain(url, sha):
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / sha
    if not valid(path, sha):
        with tempfile.TemporaryDirectory(dir=CACHE) as scratch:
            tmp = Path(scratch) / 'asset'
            subprocess.run([
                'curl', '--disable', '--proto', '=https', '-fsS', '--retry', '2',
                '--retry-all-errors', '--connect-timeout', '8', '--max-time', '55',
                '--max-filesize', '24000000', '-o', str(tmp), url
            ], check=True, timeout=185)
            if not valid(tmp, sha):
                raise ValueError('PDF asset changed: ' + url)
            tmp.replace(path)
    return path


def library(package, version, member, archive_sha, js_sha):
    for root in (ROOT, ROOT.parent):
        local = root / 'node_modules' / package / member
        if valid(local, js_sha):
            return local.read_bytes()
    short = package.split('/')[-1]
    url = f'https://registry.npmjs.org/{package}/-/{short}-{version}.tgz'
    archive = obtain(url, archive_sha)
    with tarfile.open(archive, mode='r:gz') as tf:
        info = tf.getmember('package/' + member)
        if not info.isfile() or info.size > 2000000:
            raise ValueError('Unexpected PDF library file: ' + member)
        js = tf.extractfile(info).read()
        if digest(js) != js_sha:
            raise ValueError('Unexpected PDF library hash: ' + member)
        return js


def prepare(site):
    """Create lazy assets before the site's release manifest is sealed."""
    site = Path(site)
    for name, *spec in PACKAGES:
        (site / name).write_bytes(library(*spec))
    for name in ('report58.js', 'pdf58-licences.txt'):
        shutil.copyfile(ROOT / name, site / name)

    # This set contains code points, not retained addresses or route geometry.
    # Include all public names selectable as the centre, and the same UI texts
    # used in stages, labels, contractor categories and source notices.
    chars = set('樓宇挖掘准許證噪音環評鐵路站□')
    for name in ('start', 'landmarks', 'names', 'projects', 'permits', 'cnp', 'eia',
                 'rail-news', 'rail-osm', 'localities5', 'lands', 'extra511'):
        chars.update((site / (name + '.json')).read_text(encoding='utf-8'))
    for name in ('report58.js', 'poster.js', 'plus.js', 'atlas.js'):
        chars.update((site / name).read_text(encoding='utf-8'))

    # Street hints in reports come from the same named OSM segments as the map.
    for tile in site.glob('g40_*.json'):
        for row in json.loads(tile.read_bytes())['lines']:
            if row[1] in (3, 4) and row[4]:
                chars.update(row[4])
    ttc = Path('/usr/share/fonts/opentype/noto') / TTC
    if not valid(ttc, TTC_SHA):
        ttc = obtain(TTC_URL, TTC_SHA)
    makefont(''.join(sorted(chars)), site / 'pdf58.ttf', ttc)
    files = ['report58.js', 'pdf58-licences.txt', 'pdf58.ttf'] + [p[0] for p in PACKAGES]
    return {name: digest((site / name).read_bytes()) for name in files}
