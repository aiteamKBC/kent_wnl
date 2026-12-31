import sys, os, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'runtime'))
from playwright.sync_api import sync_playwright
out=Path(__file__).parent
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    errors=[]
    page=browser.new_page(viewport={'width':1280,'height':960})
    page.on('pageerror',lambda e:errors.append(str(e)))
    for lang,width in [('ar',1280),('ar',390),('en',1280)]:
        page.set_viewport_size({'width':width,'height':960})
        page.goto(f'http://localhost:5173/{lang}/legal/consumer-protection',wait_until='domcontentloaded')
        page.locator('.protection-page h2').wait_for(timeout=60000)
        cookie=page.get_by_role('button',name='الضرورية فقط',exact=True)
        if cookie.count():cookie.click()
        assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
        assert page.locator('footer a[href$="/legal/consumer-protection"]').count()
        page.screenshot(path=str(out/f'protection-{lang}-{width}.png'),full_page=True)
    page.goto('http://localhost:5173/ar/products/handmade-gold-nameplate',wait_until='domcontentloaded')
    page.locator('.consumer-protection').wait_for(timeout=60000)
    page.locator('.consumer-protection').scroll_into_view_if_needed()
    page.screenshot(path=str(out/'protection-product.png'))
    page.evaluate("""() => localStorage.setItem('kent-cart', JSON.stringify({state:{lines:[{key:'handmade-gold-nameplate::',slug:'handmade-gold-nameplate',name:'قطعة اختبار',collection:'Kent',finish:null,image:null,unitPrice:100,purchasable:true,qty:1}]},version:0}))""")
    for route in ['cart','checkout']:
        page.goto(f'http://localhost:5173/ar/{route}',wait_until='domcontentloaded')
        page.locator('.consumer-protection').wait_for(timeout=60000)
    page.set_viewport_size({'width':390,'height':960})
    page.locator('.consumer-protection').scroll_into_view_if_needed()
    page.screenshot(path=str(out/'protection-checkout-mobile.png'))
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    page.set_viewport_size({'width':1280,'height':960})
    # Browser-only synthetic order: no purchase, message or return is submitted to the real database.
    policy=page.request.get('http://localhost:5173/api/consumer-protection/').json()
    order={'reference':'TEST-PROTECTION','payment_method':'COD','payment_status':'PAID','fulfillment_status':'DELIVERED','subtotal':'100','shipping_fee':'0','total':'100','currency':'EGP','created_at':'2026-12-30T12:00:00Z','has_review':True,'items':[{'id':1,'product_slug':'example','name':'قطعة اختبار','collection_name':'Kent','finish_name':None,'qty':2,'unit_price':'50','line_total':'100','image':None}],'delivery':{'name':'اختبار','governorate':'القاهرة','city':'القاهرة','address':'اختبار'}}
    returned={'delivered_at':'2026-12-30T12:00:00Z','return_until':'2027-01-14T12:00:00Z','ordinary_expired':False,'policy':policy,'policy_saved':True,'requests':[]}
    def intercept(route):
        if '/returns/' in route.request.url:
            if route.request.method=='POST':
                returned['requests']=[{'id':1,'item_id':1,'quantity':1,'status':'NEW','customer_message':''}]
                route.fulfill(status=201,json={'id':1,'status':'NEW'})
            else:route.fulfill(json=returned)
        else:route.fulfill(json=order)
    page.route('**/api/orders/TEST-PROTECTION/**',intercept)
    page.goto('http://localhost:5173/ar/checkout/result?ref=TEST-PROTECTION&token=browser-test',wait_until='domcontentloaded')
    page.locator('.return-request > details > summary').click(timeout=60000)
    page.locator('.return-request textarea').fill('القطعة بها مشكلة وأريد استرجاعها')
    page.locator('.return-request select[name="reason"]').select_option('DEFECT')
    page.locator('.return-request button[type="submit"], .return-request form > button').click()
    page.get_by_text('تم تسجيل طلبك. تابع حالته بالأسفل.').wait_for()
    page.locator('.return-request').screenshot(path=str(out/'protection-return-form.png'))
    print(json.dumps({'policy_desktop_mobile_english':'passed','product_summary':'passed','synthetic_return_submission':'passed','page_errors':errors}))
    browser.close()
