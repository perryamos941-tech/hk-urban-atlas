"""Enrich existing housing records at publication, never the raw feed or change log.

Each verified announcement is an alias crosswalk, not a new spatial feature.
The original housing feed remains authoritative for location, dates and counts.
"""
import re
import unicodedata

HKHS = 'https://data.gov.hk/tc-data/dataset/hkhs-hkhs-hkhs-hcp'
NEWS = 'https://www.hkhs.com/tc/media/press_release_detail/id/'

# Checked against both language versions of the cited HKHS announcement.
# Addresses are provisional and must never be used to create or move a pin.
NOTICES = (
    dict(name='翱然', english='Hemma Sky', area='啟德', site='啟德2B1號地盤',
         variants=('啟德第2B區1號用地', '啟德第2B區1號地盤', '啟德2B1', 'Kai Tak Area 2B Site 1'),
         address='沐禮街3號', street='3 Muk Lai Street', date='2026-12-17', ref=568),
    dict(name='灝然', english='Hemma Sapphire', area='安達臣道', site='安達臣道石礦場R2-2號地盤',
         variants=('安達臣道R2-2用地', 'Anderson Road Site R2-2'),
         address='安禧街21號', street='21 On Hei Street', date='2026-12-17', ref=568),
)


def key(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', value)).casefold()


def apply(records):
    candidates = [r for r in records if r.get('origin') == r.get('category') == 'ha'
                  and r.get('url') == HKHS and not r.get('missing')
                  and r.get('label', '').endswith(' · 資助出售房屋')]
    for note in NOTICES:
        name, site, en = note['name'], note['site'], note['english']
        accepted = {key(x) for x in (site, site+'('+name+')', name+'（'+site+'）', *note['variants'])}
        # A future feed may replace a site label with its permanent estate
        # name. Require the bilingual pair when the site code disappears.
        rows = [r for r in candidates if key(r['title']) in accepted or
                (key(r['title']) == key(name) and key(en) in map(key, r.get('aliases', [])))]
        if len(rows) != 1:
            print('HKHS name not linked, expected one exact site match', site, len(rows))
            continue
        row = rows[0]
        old = row.get('nameNotice', {}).get('sourceTitle', row['title'])
        row['nameNotice'] = dict(name=name, english=en, sourceTitle=old, address=note['address'],
                                 date=note['date'], url=NEWS+str(note['ref']))
        row['title'] = name+'（'+site+'）'
        row['aliases'] = list(dict.fromkeys([*row.get('aliases', []), old, name, en, site,
            *note['variants'], note['address'], note['street'], note['area']+name,
            name+note['area'], note['area']+note['address'], '房協'+name]))
