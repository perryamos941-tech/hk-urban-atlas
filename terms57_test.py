"""Synthetic drift checks. The live digests must be reviewed separately."""
import terms57 as t
import contextlib, io, subprocess
from unittest.mock import patch


def test():
    def sample(name):
        _, a, b, _ = t.SOURCES[name]
        return '<p>'+a+'</p><script>legitimate page scripts</script><b>Use for 10 days</b>'+b
    raw={v[0]:sample(n) for n,v in t.SOURCES.items()}
    expected={k:(*v[:3],t.fingerprint(k,raw[v[0]])) for k,v in t.SOURCES.items()}
    def reject(get, strict=False):
        try:
            t.check(get, strict)
        except ValueError:
            return
        raise AssertionError('term drift not caught')
    def unavailable(url):
        raise subprocess.TimeoutExpired('curl',15)
    with patch.object(t,'SOURCES',expected), contextlib.redirect_stdout(io.StringIO()):
        assert t.check(raw.get)
        assert t.check(lambda u:raw[u].replace('<b>', '<span>').replace('</b>','</span>'))
        reject(lambda u:raw[u].replace('10','5'))
        reject(lambda u:raw[u].replace('Use','Do not use'))
        reject(lambda u:'<p>replaced</p>')
        reject(unavailable,True)
        assert not t.check(unavailable)
    print('PASS reuse clause drift, markup, network and replacement checks')


if __name__=='__main__':
    test()
