"""Index existing releases without turning multiple sources into one project count."""
from collections import Counter


def notices(read,put):
    lands=read('lands')
    expected={r['id']:r['file'] for r in lands['rows'] if r['source']=='land_notice'}
    result={}
    for filename in sorted(set(expected.values())):
        for key,geom in read(filename)['items']:
            assert expected.get(key)==filename and key not in result
            assert geom['type'] in ('Polygon','MultiPolygon')
            result[key]=geom
    assert result.keys()==expected.keys()
    src=read('sources52')['sources']['land_notice']
    put('notices511',dict(credit=lands['credit'],source=src['url'],terms=src['terms'],
                          items=sorted(result.items())))


def report(read):
    projects=read('projects')['records']
    land=read('lands')
    land_counts=Counter(r['source'] for r in land['rows'])
    extra=read('extra511')
    sources=read('sources52')['sources']
    lines=[]
    for group in ('lots','housing','notices'):
        info=land['info'].get(group,{})
        for key in info.get('counts',{}):
            lines.append(dict(id=key, count=land_counts[key], period=info.get('periods',{}).get(key),
                              ok=info.get('checked'), checked=info.get('fallback') or info.get('checked'),
                              stale=bool(info.get('fallback')), url=sources[key]['url']))
    for key,info in extra['sources'].items():
        lines.append(dict(id=key,count=info['count'],checked=info['checked'],ok=info['ok'],
                          period=info.get('latest'),stale=info['status']!='ok',url=sources[key]['url'],
                          contracts=info.get('contracts'),
                          warnings=sum(bool(r.get('registrationNote')) for r in extra['rows'] if r['source']==key)))
    return dict(lines=lines,sources=len(sources),facilities=sum(bool(r.get('facilities')) for r in projects),
                completion=sum(bool(r.get('period')) and r['origin']!='de' for r in projects),
                supply=sum(bool(r.get('period')) and r['origin']=='de' for r in projects))
