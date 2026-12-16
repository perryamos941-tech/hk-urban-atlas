"""Read-only planning layer and case-card check in a clean recipient tab."""
def check_future(page):
    p=page.context.new_page()
    try:
        url=page.url.split('#')[0]
        p.set_default_timeout(25000)
        p.goto(url,wait_until='domcontentloaded')
        p.wait_for_function("searchReady&&!document.querySelector('#boot')")
        p.evaluate("chooseBase('simple');clearArea();home();tab(0);true")
        p.click('#toggle56')
        p.click('#showAtlas')
        p.wait_for_function("Future56.mask()===3 && document.querySelector('.area56')")
        p.click('#areasBtn56')
        p.wait_for_selector('#areas56 [data-names56]:enabled')
        assert p.locator('[data-zone56]').count()==18
        p.evaluate('pop.close()')
        p.click('#findAtlas');p.fill('#q','恆香餅廠')
        p.locator('button.placeItem').filter(has_text='工廠地標').first.click()
        p.wait_for_selector('#quick56 button')
        assert p.locator('#map .project56').count()
        for place,use,num in [('大旗嶺','安老','A/YL/263'),('十八鄉路','住宅','Y/YL/19')]:
            target=p.locator('#quick56 button[data-quick56="'+use+'"]').filter(has_text=place)
            if target.count():
                target.first.click()
            else:
                p.click('#viewNames56')
                p.select_option('#zone54',value=place)
                p.select_option('#use54',value=use)
            item=p.locator('#list54 [data-case="'+num+'"]')
            while not item.count() and p.locator('#more54').count():
                p.click('#more54')
            item.click()
            assert '地盤位置待核' in p.inner_text('#workspace')
            p.click('#shareCase56')
            p.wait_for_function("document.getElementById('image56')?.naturalWidth===1200")
            link=p.text_content('#captionCase56').splitlines()[-1]
            assert link.startswith(url.split('?')[0]+'#case56=')
            p.evaluate('pop.close()')
        p.goto(link,wait_until='domcontentloaded')
        p.wait_for_selector('#shareCase56')
        assert num in p.inner_text('#workspace h3')
        from smoke57 import check_explore
        check_explore(p)
        print('PASS future layer, 18 districts, both named cases and recipient',num)
    finally:
        p.close()
