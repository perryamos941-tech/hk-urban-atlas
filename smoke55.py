"""Open a generated work link as a recipient. No system share or clipboard use."""
def check_recipient(page):
    caption=page.input_value('#caption41')
    href=caption.splitlines()[-1]
    assert href.startswith(page.url.split('#')[0].split('?')[0]+'#atlas=')
    p=page.context.new_page()
    try:
        p.goto(href,wait_until='domcontentloaded')
        p.wait_for_selector('#save41',timeout=45000)
        assert p.get_attribute('#work41','aria-pressed')=='true'
        assert p.evaluate('[anchor.slice(0,3),radiusM]')==page.evaluate('[anchor.slice(0,3),radiusM]')
        assert p.input_value('#caption41')==caption
        print('PASS public work share in a new tab',p.inner_text('#msg41'))
    finally:
        p.close()


def check_offline_card(page):
    page.evaluate("""()=>{
        const place=searchPlaces(norm('HAVA'))[0]
        anchor=place.slice();around(1000);District.summary()
    }""")
    page.click('#share41')
    page.wait_for_selector('#save41',timeout=30000)
    assert '未來發展圖' in page.input_value('#caption41')
    page.wait_for_function("$('img41').complete && $('img41').naturalWidth === 1200")
    page.click('#work41')
    page.wait_for_selector('#retry41',timeout=20000)
    assert '連線' in page.inner_text('#msg41'),page.inner_text('#msg41')
    assert page.locator('#save41').is_hidden()
    page.click('#dev41')
    page.wait_for_selector('#save41')
    page.evaluate("pop.close();clearArea();render()")
    print('PASS offline development image and fail-closed online works')
