"""Read the delivered controls, never visit or fetch the external map in CI."""
from urllib.parse import parse_qs, urlsplit


def check_link(page, ident, section):
    link=page.locator('#portal57')
    assert page.locator('.verify51 a').get_attribute('href')=='https://www.tpb.gov.hk/tc/application-search.html'
    assert page.locator('#copy51').count()==1
    if section not in ('12A','16'):
        assert not link.count() and page.locator('#review57').count()==1
        return
    kind='perm' if section=='16' else 'amend'
    target=urlsplit(link.get_attribute('href'))
    assert (target.scheme,target.netloc,target.path,target.fragment)==('https','www.ozp.tpb.gov.hk','/','')
    assert parse_qs(target.query,keep_blank_values=True)==dict(page=['search'],searchType=['AdvSearch'],type=[kind],caseNo=[ident],layers=[kind+'-1'],lang=['tc'])
    assert link.get_attribute('target')=='_blank' and 'noreferrer' in link.get_attribute('rel')
    assert link.get_attribute('referrerpolicy')=='no-referrer'
    assert '地盤位置待核' in page.inner_text('#workspace')


def check_explore(page):
    page.evaluate("pop.close();hide();Future56.set(3);true")
    page.click('#areasBtn56')
    page.click('#allClues57')
    page.wait_for_selector('#source57')
    assert page.locator('#scope57 option').count()==19
    assert page.evaluate("!!Clues57.current()&&!Clues57.current().partial")
    assert page.evaluate("parseInt($('list54').querySelector('h3').textContent)===Clues57.current().rows.length")
    page.select_option('#source57','found')
    assert page.evaluate("parseInt($('list54').querySelector('h3').textContent)===Array.from(Clues57.current().byID.values()).filter(Local54.hasClue57).length")
    assert page.evaluate('pop.scrollWidth<=pop.clientWidth+2')
    page.select_option('#source57','')
    for ident in ('A/YL/263','Y/YL/19'):
        section=page.evaluate("id=>Clues57.current().rows.find(r=>r[0]===id)[4].at(-1)[1]",ident)
        page.fill('#search57',ident)
        page.locator('#list54 [data-case="'+ident+'"]').click()
        check_link(page,ident,section)
        page.click('#back44')
        assert page.input_value('#search57')==ident
    page.evaluate('pop.close();Future56.set(0);moreMenu()')
    page.wait_for_function("document.querySelector('#period57')?.textContent.includes('收錄至')")
    period=page.inner_text('#period57').split('（')[0]
    page.evaluate('PlanEntry.health()')
    page.wait_for_selector('#quarters57')
    assert period in page.inner_text('#quarters57')
    page.evaluate('pop.close()')
    print('PASS public discovery lists, both outbound case links and version dates')
