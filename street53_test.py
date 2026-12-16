"""Offline checks for V0.5.3 street reference safeguards. No public-site exceptions."""
from datetime import date
from pathlib import Path
import json
import tempfile
import zipfile

import street53 as st


def feature(name='明月街', street='MOON STREET', number='2', start=114.15, end=''):
    p = {
        'ChiPremisesAddress': {
            'ChiStreet':dict(StreetName=name,BuildingNoFrom=number,BuildingNoTo=end),
            'Chi3dAddress':[{'ChiUnit':'PRIVATE_CANARY','ChiFloor':'九樓'}],
            'BuildingName':'PRIVATE_CANARY'},
        'EngPremisesAddress': {
            'EngStreet':dict(StreetName=street,BuildingNoFrom=number,BuildingNoTo=end),
            'Eng3dAddress':[{'Room':'PRIVATE_CANARY'}]},
        'GeoAddress':'PRIVATE_CANARY'}
    return dict(type='Feature',properties={'Address':{'PremisesAddress':p}},
                geometry=dict(type='Point',coordinates=[start,22.34]))


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('guard bypass')


def run():
    data = st._Streets()
    for row in [feature(), feature(), feature(number='12'), feature(number='2A'),
                feature('北明月街','NORTH MOON STREET','2'), feature('新江道',"NEW KING'S ROAD",'12B')]:
        data.add(row)
    def read(z, e='', d='東區'):
        return data.classify(z,e,d,lambda x,y:{'東區'})
    def exact(z,e,keys):
        r=read(z,e)
        assert r['status']=='exact' and r['keys']==[keys] and r['aliases'][0]==keys
        assert set(r)=={'status','keys','aliases'}
        public=json.dumps(r,ensure_ascii=False)
        assert not any(t in public for t in ('114.15','22.34','九樓','PRIVATE_CANARY','GeoAddress','coordinates','building'))
        return r['aliases']
    def held(status,z,e='',d='東區'):
        assert read(z,e,d)=={'status':status,'aliases':[]}, (z,e)
    assert exact('香港明月街 ２ 号','No. 2 Moon St., Hong Kong','明月街2號')==['明月街2號','2 MOON STREET','2 MOON ST']
    exact('北明月街2號','2 North Moon Street','北明月街2號')
    exact('東區明月街12號','','明月街12號')
    exact('','No. 2A Moon Street','明月街2A號')
    exact('明月街2a號','2A Moon ST','明月街2A號')
    exact('新江道第12B號','12B New King’s Rd.','新江道12B號')
    held('conflict','明月街2號','12 Moon Street')
    held('conflict','明月街2號','2 North Moon Street')
    held('conflict','明月街2號','2 Moon Street','南區')
    held('unknown','明月街999號','999 Moon St.')
    held('unknown','明月街2號','2 Moon Road')
    held('unknown','明月街2號','2 Moon Street East')
    held('unknown','明月街2號','','待核實')
    held('range','明月街2至12號','2-12 Moon Street')
    held('range','明月街2、12號')
    held('ambiguous','明月街2號及北明月街2號')
    held('ambiguous','明月街2號(部分)')
    held('ambiguous','明月街2號及政府土地')
    held('ambiguous','明月街2號九龍內地段第123號')
    held('ambiguous','明月街2號九龍內地段第123號','Kowloon Inland Lot 123, 2 Moon Street')
    held('range','明月街2至12號九龍內地段第123號','Kowloon Inland Lot 123, 2-12 Moon Street')
    assert not read('明月街丈量約份第2約地段第15號','Lot 15 in D.D. 2, Moon Street')
    assert not read('丈量約份第2約地段第15號')
    assert not read('明月街2號九樓A室')
    assert not read('明月街2號','Unit 5, 2 Moon Street')
    assert not read('明月街2號','PRIVATE_CANARY')
    assert not read('明月街2號','2 Moon Street, test@example.hk')
    data.add(feature(start=114.21))
    held('ambiguous','明月街2號')
    data.add(feature(number='10',end='18'))
    held('range','明月街12號')
    data.add(feature('新江道',"NEW KING'S ROAD",'12B',start=0))
    held('unknown','新江道12B號')
    data.add(feature('銀灣街','PRIVATE_CANARY STREET','7'))
    assert exact('銀灣街7號','','銀灣街7號')==['銀灣街7號']
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'fixture.zip'
        stamp=(2026,9,1,0,0,0)
        with zipfile.ZipFile(f,'w') as z:
            for d in st._DISTRICTS:
                z.writestr(zipfile.ZipInfo('als_addresses_('+d+'_district).geojson',stamp),
                           json.dumps(dict(type='FeatureCollection',features=[feature()])))
            z.writestr('als_addresses_3d_(public_rental_housing).geojson','do not read')
        st._stamp(f,date(2026,10,1))
        rejects(lambda:st._stamp(f,date(2026,8,1)))
        rejects(lambda:st._stamp(f,date(2027,5,1)))
        # Never silently switch a full verified archive to a partial set.
        t = {str(i)+'區':dict(type='Polygon',coordinates=[[[114.1,22.3],[114.2,22.3],[114.2,22.4],[114.1,22.3]]])for i in range(18)}
        rejects(lambda:st.match({},f,t,today=date(2026,10,1)))
        rejects(lambda:st.match({},f,{},today=date(2026,10,1)))
    print('PASS street aliases, sibling numbers, ranges, lots, conflicts, privacy, stale and truncated ALS')


if __name__=='__main__':
    run()
