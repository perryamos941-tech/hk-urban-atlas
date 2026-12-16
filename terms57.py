"""Monitor the two previously reviewed general reuse clauses.

A matching fingerprint is a change detector only. It must never unlock GIS,
approve another dataset or silently accept new terms.
"""
from hashlib import sha256
from html.parser import HTMLParser
import re
import subprocess
import sys

# Public reuse clauses checked 2026-12-16. Ignore page chrome, markup and
# numbered-list styles. Keep any digits WITHIN the grant (e.g. new limits).
SOURCES = {
    'DATA.GOV.HK': ('https://data.gov.hk/tc/terms-and-conditions',
                    '使用本網站所載的資料', '第3段所指的',
                    'e30a69c94c57afd5c039113a9e980371a2f2305ed504be815ea7fda8abe47c53'),
    'CSDI': ('https://portal.csdi.gov.hk/csdi-webpage/doc/TNC',
             'useofdataoncsdiportal', 'disclaimerandlimitationofliability',
             '86b96c73c018551f6b12772b07abe8ebef3de6720d38a3054f6c8eb8627f6c90')
}


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ignored = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'noscript', 'template'):
            self.ignored += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript', 'template'):
            self.ignored -= 1

    def handle_data(self, data):
        if self.ignored == 0:
            self.parts.append(data)


def fingerprint(name, html):
    parser = Text()
    parser.feed(html)
    parser.close()
    _, start, stop, _ = SOURCES[name]
    text = re.sub(r'[^a-z0-9\u3400-\u9fff]', '', ''.join(parser.parts).lower())
    if start not in text:
        raise ValueError('cannot locate terms heading')
    section, delim, _ = text.rsplit(start, 1)[1].partition(stop)
    if not delim:
        raise ValueError('cannot locate next heading')
    section = section.removeprefix('3')
    return sha256(section.encode()).hexdigest()


def fetch(url):
    return subprocess.check_output([
        'curl', '--disable', '--proto', '=https', '-fsS', '--compressed',
        '--max-time', '15', '--connect-timeout', '6', '--max-filesize', '2000000',
        '--retry', '1', url], timeout=35).decode('utf-8-sig')


def check(load=fetch, strict=False):
    changed, unavailable = [], []
    for name, (url, _, _, expected) in SOURCES.items():
        try:
            html = load(url)
        except (OSError, subprocess.SubprocessError, UnicodeError):
            unavailable.append(name)
            print('::warning::Unable to retrieve reuse terms, no new rights inferred', name)
            continue
        try:
            actual = fingerprint(name, html)
        except ValueError as err:
            changed.append(name)
            print('::error::Unrecognised terms page', name, str(err))
            continue
        if actual != expected:
            print('::error::Review changed reuse clause before publishing', name, actual)
            changed.append(name)
        else:
            print('Verified general reuse clause', name, actual)
    if changed or strict and unavailable:
        raise ValueError('Publication held for terms review: '+', '.join(changed+unavailable))
    return not unavailable


if __name__ == '__main__':
    check(strict='--strict' in sys.argv)
