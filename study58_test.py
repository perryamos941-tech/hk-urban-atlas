"""Local-only. All OP rows and property identifiers used in fixtures are invented."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import study58 as f


def reject(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError('expected validation failure')


def lot(n='17', ident=1, **overrides):
    fields = dict.fromkeys(f.FIELDS)
    fields.update(BuildingStructureID=ident, DDSDType='DD', DDSDNo='9', LotType='LOT', LotNo=n)
    return dict(fields, **overrides)


def link(ident=1, uid='SYNTHETIC'):
    return dict(BuildingStructureID=ident, BuildingCSUID=uid)


def op_tests():
    k = 'DD 9 LOT 17'
    assert f.key_of(lot()) == k
    for extra in [dict(Section1='(RP)'), dict(Section1='A'), dict(SubSection1='1'),
                  dict(ExtPortion=1), dict(MiscNo=2), dict(DDSDNo=None), dict(DDSDNo='9LI'),
                  dict(LotType='GLA'), dict(LotType='STT'), dict(LotType='IL')]:
        assert f.key_of(lot(**extra)) is None
    assert f.key_of(lot(DDSDType=None, DDSDNo=None, LotType='KIL')) == 'KIL 17'
    assert f.key_of(lot('17A')) != k and f.key_of(lot(DDSDType='SD')) != k
    reject(lambda: f.key_of({'LotNo':'17'}))
    reject(lambda: f.key_of(lot(Section1={})))
    reject(lambda: f.structure(lot(ident=True)))
    reject(lambda: f.compare({'sample':[k]}, [lot()], [link(uid='')]))

    def match(expected, rows, links):
        result = f.compare({'sample':[k]}, rows, links)
        assert result['applications'] == {'sample':{expected:1}}
        assert not any(s in str(result) for s in (k, 'SYNTHETIC', 'coordinates'))

    match('oneToOneTextOnly', [lot()], [link()])
    match('notFound', [lot(DDSDNo='19'), lot(Section1='B')], [link()])
    match('otherLotRows', [lot(), lot('18', Section1='A')], [link()])
    match('multipleStructures', [lot(), lot(ident=2)], [link(), link(2)])
    match('noBuildingLink', [lot()], [])
    match('otherBuildingLinks', [lot()], [link(),link(2)])
    match('otherBuildingLinks', [lot()], [link(),link(uid='OTHER')])
    match('otherBuildingLinks', [lot()], [link(),link()])


def screen_tests():
    ref = 'DD 9 LOT 17'
    def example(address='測試村', second=None, k=ref):
        row = ['A/TEST/1', address, ['住宅'], '測試區', [['2026-06-02','16','yes','20262']]]
        items = [row]
        ev = {row[0]:{'lot':dict(status='single',count=1,aliases=[k,'測試地段'],keys=[k])}}
        if second:
            items.append(['A/TEST/2','測試',[],row[3],row[4]])
            ev['A/TEST/2'] = {'lot':dict(status='partial',aliases=[second,'測試地段'])}
        result, groups = f.cohort(dict(items=items,through=['20262']), ev, {'測試區'})
        return result['counts'], groups['pilotWhole']
    assert example()[1] == [ref]
    assert example('同名屋苑',second='DD 19 LOT 17')[1] == [ref]
    assert not example(second=ref)[1]
    assert example(second=ref+' S.B', k=ref+' S.A')[0]['relatedParent'] == 1
    assert not example(k=ref+' S.B SS.1 RP')[1]
    for text in ['部分地段','同名屋苑地庫','政府土地','地段及毗連官地','多個地段','屋苑平台','五樓']:
        assert not example(text)[1]
    reject(lambda: f.unique_pairs([('x',1),('x',2)]))
    with TemporaryDirectory() as t:
        p = Path(t)/'fake'
        p.write_text(json.dumps(dict(type='FeatureCollection',name=f.LOTS,features=[])))
        reject(lambda: list(f.rows(p,f.LOTS)))
        reject(lambda: list(f.rows(p,'Building')))
        bad = dict(type='Feature', geometry={'type':'Polygon'}, properties={})
        p.write_text(json.dumps(dict(type='FeatureCollection',name=f.LOTS,features=[bad]*10000)))
        reject(lambda: list(f.rows(p,f.LOTS)))
        p.write_text('{"type":"FeatureCollection","features":[')
        reject(lambda: list(f.rows(p,f.LOTS)))


def replay(root):
    result, groups = f.audit(root)
    c = f.Counter(result['counts'])
    assert c['cohort'] == c['initial'] - c['aliasConflict'] == c['held'] + c['pilotWhole']
    assert c['pilotWhole'] == sum(result['byDistrict'].values()) == len(set(groups['pilotWhole']))
    assert set(groups['pilotWhole']) <= set(groups['singleWhole'])
    assert result['publicGeometry'] is result['export'] is False
    if (result['planningSha'] == '4a2ca2bce819d3b092466d44eb0a3a90c235ca155594a5e2ec19e6f4c874b424'
        and result['lotSha'] == 'b1bafde944f84ae010d3df67c45cd59c53015968e5b183d9505a11a41df24a96'):
        assert (c['initial'], c['cohort'], c['relatedParent'], c['pilotWhole']) == (70,66,4,39)
        assert (c['held'], c['hasSection'], c['hasRemainder']) == (27,11,20)
        assert (result['controlApplications'],result['controlKeys']) == (296,222)
        assert (c['temporary'],c['repeatHearing'],c['ambiguousDoor']) == (53,23,5)
        assert (c['wholeTemporary'],c['wholeHousing'],c['wholeCare']) == (28,10,0)
    print('PASS F offline cohorts and synthetic OP cardinality',json.dumps(result,ensure_ascii=False))


if __name__ == '__main__':
    with patch('subprocess.run', side_effect=AssertionError('no network')):
        op_tests()
        screen_tests()
        replay(Path(sys.argv[1]))
