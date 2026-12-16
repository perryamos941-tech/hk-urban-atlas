"""Read-only live and offline test of the shipped planning ribbon."""
def check_clues(page):
    old=page.evaluate('()=>{const c=map.getCenter();return [[c.lat,c.lng],map.getZoom()]}')
    try:
        page.evaluate('PlanEntry.health()')
        page.wait_for_selector('#rights54')
        assert '專用條款待核實' in page.inner_text('#rights54')
        page.evaluate('pop.close()')
        page.click('#findAtlas')
        page.fill('#q','恆香餅廠')
        page.locator('button.placeItem').filter(has_text='工廠地標').first.click()
        page.wait_for_selector('#clues54 [data-use54="安老"]',timeout=18000)
        for name,kind,case in [('大旗嶺','安老','A/YL/263'),('十八鄉路','住宅','Y/YL/19')]:
            target=page.locator('#clues54 [data-use54="'+kind+'"]').filter(has_text=name)
            if target.count():
                target.first.click()
            else:
                # Rankings can change after new quarterly decisions.
                page.click('#all54')
                page.select_option('#zone54',value=name)
                page.select_option('#use54',value=kind)
            page.wait_for_selector('#list54 [data-case]')
            item=page.locator('#list54 [data-case="'+case+'"]')
            while not item.count() and page.locator('#more54').count():
                page.click('#more54')
            item.click(timeout=6000)
            assert case in page.inner_text('#workspace h3')
            assert not page.locator('#pin44').count()
            assert '不計入附近發展總數' in page.inner_text('#workspace')
            page.evaluate('pop.close()')
        print('PASS map locality links, no inferred site pins or project counts')
    finally:
        page.evaluate('p=>{pop.close();clearArea();map.setView(p[0],p[1],{animate:false});render()}',old)
