"""Exercise the packaged report writer independently of the live map feed."""
from pathlib import Path
import base64
import io
import shutil
import sys

from playwright.sync_api import sync_playwright
from pypdf import PdfReader


def fixture(dev):
    """Distinctive dates catch the wrong date field, or the wrong report part."""
    if dev:
        codes = [
            ('契約修訂', '簽辦 2026-10-28 · 註冊 2026-11-03'),
            ('換地', '簽辦 2026-10-16 · 註冊 2026-10-27'),
            ('收地公告', '刊憲 2025-09-26 · 最近刊憲 2025-10-03'),
            ('預售已批', '批出 2025-09-12 · 預計落成 2027-05-31'),
        ]
    else:
        codes = [('加固工程', '開始 2026年第二季 · 完成 2029年第四季')]
    records = []
    for i in range(67 if dev else 1):
        label, dates = codes[i % len(codes)]
        records.append(dict(
            code=('L' if dev else 'S')+str(i+1).zfill(2), label=label, dates=dates,
            title=f'TEST-{i:03}' if dev else '10NW-D/C 82',
            location='天水圍' if dev else '北大嶼山公路',
            contract='' if dev else 'GE/2025/12', where='東南約 580 米',
            url='https://data.gov.hk/tc-data/dataset/' if i == 0 else 'https://invalid.example/NEVER_EXPORT',
            asOf='2026-12-16'))
    extra = dict(rows=records, summary='土地另列 67 筆' if dev else '斜坡另列 1 筆',
                 label='全部土地' if dev else '政府斜坡加固', note='按資料快照')
    return dict(ctx=dict(center=['NEVER_EXPORT'], m=1000, privateArea=True, restricted=True, rows=[]),
                o=dict(dev=dev, pdfCover=True, qr=False),
                d=dict(t='2026-12-17', generatedHK='2026-12-17 12:00',
                       generatedAt='2026-12-17T04:00:00Z', summary={}, records=[],
                       extra511=extra, subtitle='學校及安老院舍' if dev else '斜坡加固',
                       credits=['地政總署 · 土木工程拓展署', 'DATA.GOV.HK',
                                'https://portal.csdi.gov.hk/csdi-webpage/doc/TNC',
                                '© OpenStreetMap contributors'],
                       sources=['資料 2026-12-16']*9))


def verify(folder):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=shutil.which('google-chrome') or shutil.which('chromium'),
            args=['--no-sandbox'])
        p = browser.new_page()
        for name in ('pdf-lib58', 'fontkit58', 'report58'):
            p.add_script_tag(path=str(folder/(name+'.js')))
        p.evaluate('data=>window.bytes=Uint8Array.from(atob(data),x=>x.charCodeAt(0))',
                   base64.b64encode((folder/'pdf58.ttf').read_bytes()).decode())

        def render(parts, brief=False):
            encoded = p.evaluate("""async ([parts,brief])=>{
                const c=document.createElement('canvas');c.width=120;c.height=150
                const ctx=c.getContext('2d')
                ctx.fillStyle='#fff';ctx.fillRect(0,0,120,150)
                ctx.fillStyle='#0b3940';ctx.fillRect(0,0,120,20)
                for(const part of parts){
                    part.brief=brief
                    part.cover=()=>c.toDataURL()
                }
                const array=await Report58.generate({parts,fontBytes:window.bytes})
                let result=''
                for(let i=0;i<array.length;i+=8192)result+=String.fromCharCode(...array.slice(i,i+8192))
                return btoa(result)
            }""", [parts, brief])
            doc = PdfReader(io.BytesIO(base64.b64decode(encoded)))
            pages = [''.join(pg.extract_text().split()) for pg in doc.pages]
            jumps = []
            links = []
            for pg,text in zip(doc.pages,pages):
                assert text.count('DATA.GOV.HK') == 1 and 'HKT' in text, text[:250]
                for ref in pg.get('/Annots', []):
                    link = ref.get_object()
                    action = link.get('/A', {})
                    if action.get('/URI'):
                        links.append(str(action['/URI']))
                    if link.get('/Dest'):
                        jumps.append(link['/Dest'][0].idnum)
            assert 'NEVER_EXPORT' not in repr(links)+str(doc.metadata)+str(pages)
            assert '[U+' not in ''.join(pages)
            if brief:
                assert len(pages)==1 and not jumps
                return pages[0]
            assert len(jumps)==2 and links.count('https://data.gov.hk/tc-data/dataset/')==2
            by_id={pg.indirect_reference.idnum:text for pg,text in zip(doc.pages,pages)}
            assert 'S01' in by_id[jumps[0]] and 'L01' in by_id[jumps[1]]
            return ''.join(pages)

        full=render([fixture(False),fixture(True)])
        for i in range(67):
            assert full.count(f'TEST-{i:03}')==1
        for text in ('GE/2025/12','2025-09-26','2025-10-03','2027-05-31','2026-10-27',
                     '2026年第二季','2029年第四季','學校及安老院舍'):
            assert text in full, text
        brief=render([fixture(True)],True)
        for text in ('土地另列67筆','2026-10-28','2026-11-03','學校及安老院舍'):
            assert text in brief, text
        assert 'TEST-066' not in brief
        browser.close()
        print('PASS land and slope dates, source links, row references, multi-page and single-page reports')


if __name__=='__main__':
    verify(Path(sys.argv[1] if len(sys.argv)>1 else 'dist'))
