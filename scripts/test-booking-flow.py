"""Regression suite: never writes to the live service or starts real payments."""
import asyncio
import json
import re
from pathlib import Path
from playwright.async_api import async_playwright, expect

OUT = Path('/tmp/browser/booking-flow')
OUT.mkdir(parents=True, exist_ok=True)
expect.set_options(timeout=15000)
BASE = 'http://localhost:8080'
CAR = '/automobiliai/citroen-spacetourer-nuoma'
DATES = '?pickup=2027-03-10&return=2027-03-13&pickupTime=10%3A00&returnTime=10%3A00'
DRAFT = dict(carId='7', carName='Citroën SpaceTourer', startDate='2027-03-10', endDate='2027-03-13', pickupTime='10:00', returnTime='10:00', rentalDays=3, basePrice=270, depositAmount=400, services=[])

async def scenario(browser, name, mobile=False, blocked=False, dates_error=False, pricing_error=False, delivery=False, conflict=False):
    context = await browser.new_context(viewport={'width': 412 if mobile else 1280, 'height': 915 if mobile else 1800}, is_mobile=mobile, has_touch=mobile, locale='lt-LT', user_agent='Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36' if mobile else None)
    page = await context.new_page()
    errors, writes, payments, emails = [], [], [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: m.type == 'error' and print(name, 'CONSOLE:', m.text))
    async def api(route):
        req = route.request
        url = req.url
        body = req.post_data_json if req.post_data else {}
        async def respond(value, status=200):
            await route.fulfill(status=status, content_type='application/json', body=json.dumps(value))
        if '/rpc/get_booked_ranges' in url:
            return await respond([])
        if '/rpc/get_blocked_dates' in url:
            if dates_error: return await respond({'message':'simulated date service failure'}, 503)
            return await respond([{'car_id':'7', 'blocked_date':'2027-03-11'}] if blocked else [])
        if '/rpc/check_car_availability' in url:
            return await respond({'available':not conflict and not blocked, 'reason':'DATE_BLOCKED' if conflict or blocked else None})
        if '/rpc/create_or_get_customer' in url:
            writes.append(('customer', body)); return await respond('00000000-0000-4000-8000-000000000001')
        if '/rpc/create_reservation' in url:
            writes.append(('reservation',body))
            services = 12.03 if 'additional-driver' in body.get('p_service_codes',[]) else 0
            return await respond(dict(id='00000000-0000-4000-8000-000000000002', total_amount=270+services+body.get('p_delivery_fee',0), daily_rate=90, deposit_amount=400))
        if '/rest/v1/cars' in url:
            if pricing_error: return await respond({'message':'simulated price service failure'}, 503)
            car = dict(id='7', price_tier1=100,price_tier2=90,price_tier3=80,deposit_amount=400,is_premium=True)
            # PostgREST singular response for .single()/.maybeSingle().
            return await respond(car if 'application/vnd.pgrst.object+json' in req.headers.get('accept','') else [car])
        if '/functions/v1/driving-distance' in url:
            return await respond(dict(distanceKm=130, distance_km=130, source='test'))
        if '/functions/v1/send-booking-email' in url:
            emails.append(body); return await respond({'success':True})
        if '/functions/v1/create-stripe-payment' in url:
            payments.append(body); return await respond({'url':BASE+'/payment-canceled?provider=stripe'})
        if req.method not in ['GET','HEAD','OPTIONS']:
            raise AssertionError('Unmocked write prevented: '+url)
        return await respond([])
    await page.route('**/rest/v1/**',api)
    await page.route('**/functions/v1/**',api)
    try:
        async def open_page(path):
            await page.goto(BASE+path, wait_until='domcontentloaded')
            # Consent is unrelated to this suite; retain necessary-only choice through UI.
            cookie=page.get_by_role('button',name='Tik būtini',exact=True)
            if await cookie.is_visible(): await cookie.click()
        if name in ['empty-draft','wrong-car','corrupt-draft']:
            await open_page('/automobiliai')
            await expect(page.get_by_role('link',name='Peržiūrėti automobilį',exact=True).first).to_be_visible()
            if name != 'empty-draft':
                saved = '{broken' if name=='corrupt-draft' else json.dumps(DRAFT)
                await page.evaluate('(value) => localStorage.setItem("bookingData",value)',saved)
            await open_page('/rezervacija/6/paslaugos')
            await expect(page).to_have_url(BASE+'/automobiliai')
            await expect(page.get_by_role('link',name='Peržiūrėti automobilį',exact=True).first).to_be_visible()
        elif name in ['one-day','seven-days','extra-hour','invalid-return-time']:
            query = {'one-day':'?pickup=2027-03-10&return=2027-03-11&pickupTime=10%3A00&returnTime=10%3A00', 'seven-days':'?pickup=2027-03-10&return=2027-03-17&pickupTime=10%3A00&returnTime=10%3A00', 'extra-hour':'?pickup=2027-03-10&return=2027-03-13&pickupTime=10%3A00&returnTime=11%3A00', 'invalid-return-time':'?pickup=2027-03-10&return=2027-03-10&pickupTime=11%3A00&returnTime=10%3A00'}[name]
            if name=='extra-hour':
                await open_page('/laisvi-automobiliai'+query+'&mode=office')
                card=page.get_by_role('article').filter(has_text='Citroën SpaceTourer')
                await expect(card).to_have_count(1)
                await card.get_by_role('button',name='Peržiūrėti automobilį',exact=True).click()
            else: await open_page(CAR+query)
            book=page.get_by_role('button',name=re.compile('Užsakyti už'))
            await expect(book).to_be_enabled()
            if name=='invalid-return-time':
                await book.click()
                await expect(page.get_by_text('Pasirinkite laisvas datas ir grąžinimo laiką po paėmimo.',exact=True)).to_be_visible()
            else:
                amount,days = {'one-day':(100,1),'seven-days':(560,7),'extra-hour':(360,4)}[name]
                await expect(book).to_contain_text(str(amount))
                await book.click()
                await expect(page.get_by_role('heading',name='Papildomos paslaugos',exact=True)).to_be_visible()
                saved=await page.evaluate('JSON.parse(localStorage.getItem("bookingData"))')
                assert saved['basePrice']==amount and saved['rentalDays']==days
            assert not writes
        elif name in ['blocked','dates-failed','prices-failed','late-conflict']:
            await open_page(CAR+DATES)
            await expect(page.get_by_role('heading',name='Citroën SpaceTourer',exact=True)).to_be_visible()
            book=page.get_by_role('button',name=re.compile('Užsakyti už'))
            await expect(book).to_be_visible()
            if dates_error:
                await expect(page.get_by_role('alert')).to_be_visible()
                await expect(book).to_be_disabled()
                dates_error=False
                await page.get_by_role('button',name='Bandyti dar kartą',exact=True).click()
                await expect(book).to_be_enabled()
            elif pricing_error:
                await expect(book).to_be_disabled()
                await expect(book).not_to_contain_text('€40')
                await expect(page.get_by_role('alert')).to_be_visible()
                pricing_error=False
                await page.get_by_role('button',name='Bandyti dar kartą',exact=True).click()
                await expect(book).to_be_enabled()
            else:
                await expect(book).to_be_enabled()
                await book.click()
                await expect(page.get_by_text('Pasirinkite kitą laikotarpį.',exact=True) if conflict else page.get_by_text('Pasirinkite laisvas datas ir grąžinimo laiką po paėmimo.',exact=True)).to_be_visible()
                await expect(page).to_have_url(re.compile('/automobiliai/citroen-spacetourer-nuoma'))
            assert not writes
        else:
            query=DATES+'&mode=office'
            if delivery: query=DATES+'&mode=other&pickupPlace=Vilnius&pickupAddress=Vilnius%2C%20Lietuva&pickupCity=Vilnius&pickupCountry=Lietuva&pickupLat=54.6872&pickupLng=25.2797&returnMode=same'
            await open_page('/laisvi-automobiliai'+query)
            car_card=page.get_by_role('article').filter(has_text='Citroën SpaceTourer')
            await expect(car_card).to_have_count(1)
            await car_card.get_by_role('button',name='Peržiūrėti automobilį',exact=True).click()
            await expect(page).to_have_url(re.compile('/automobiliai/citroen-spacetourer-nuoma'))
            await expect(page.get_by_role('heading',name='Papildomos paslaugos',exact=True)).to_have_count(0)
            book=page.get_by_role('button',name=re.compile('Užsakyti už'))
            await expect(book).to_be_enabled()
            await expect(book).to_contain_text('270')
            await expect(page.get_by_text('€400',exact=True)).to_be_visible()
            await expect(page.get_by_text(re.compile('€40/dieną'))).to_have_count(0)
            await book.screenshot(path=str(OUT/(name+'-dates.png')))
            await book.click()
            await expect(page.get_by_role('heading',name='Papildomos paslaugos',exact=True)).to_be_visible()
            saved=await page.evaluate('JSON.parse(localStorage.getItem("bookingData"))')
            assert saved['rentalDays']==3 and saved['basePrice']==270 and saved['depositAmount']==400
            assert saved['delivery']['fee']==(416 if delivery else 0),saved['delivery']
            # Back must reopen the calendar, even after reloading the options page.
            await page.reload(wait_until='domcontentloaded')
            await expect(page.get_by_role('heading',name='Papildomos paslaugos',exact=True)).to_be_visible()
            await page.get_by_role('button',name='Grįžti',exact=True).click()
            await expect(page).to_have_url(re.compile('/automobiliai/citroen-spacetourer-nuoma'))
            await expect(book).to_be_enabled()
            await book.click()
            await expect(page.get_by_role('heading',name='Papildomos paslaugos',exact=True)).to_be_visible()
            driver=page.get_by_role('switch',name='Papildomas vairuotojas',exact=True)
            await driver.click()
            await expect(driver).to_be_checked()
            await page.reload(wait_until='domcontentloaded')
            await expect(page.get_by_role('switch',name='Papildomas vairuotojas',exact=True)).to_be_checked()
            await page.get_by_role('button',name='Tęsti užsakymą',exact=True).click()
            accept=page.get_by_role('checkbox',name='Patvirtinu, kad susipažinau su nuomos sąlygomis ir sutartimi',exact=True)
            await expect(accept).to_be_disabled()
            region=page.get_by_role('region',name='Nuomos sąlygos',exact=True)
            await expect(region).to_be_visible()
            await region.locator('[data-radix-scroll-area-viewport]').evaluate('(el) => {el.scrollTop = el.scrollHeight;}')
            await expect(accept).to_be_enabled()
            await accept.check()
            await page.get_by_role('button',name='Sutinku ir tęsiu',exact=True).click()
            await expect(page.get_by_role('heading',name='Peržiūrėkite užsakymą',exact=True)).to_be_visible()
            await expect(page.get_by_text('400.00 €',exact=True)).to_be_visible()
            total=698.03 if delivery else 282.03
            pay=page.get_by_role('button',name=f'Mokėti {total:.2f} €',exact=True)
            await expect(pay).to_be_visible()
            # Invalid incomplete form must never reach the API.
            await pay.click()
            assert not writes
            for label,value in [('Vardas *','Test'),('Pavardė *','Client'),('El. paštas *','test@example.invalid'),('Telefonas *','+37060000000'),('Gyvenamasis adresas *','Test 1, Druskininkai')]:
                await page.get_by_label(label,exact=True).fill(value)
            await pay.click()
            await expect(page).to_have_url(BASE+'/payment-canceled?provider=stripe')
            created=[body for kind,body in writes if kind=='reservation']
            assert len(created)==1, writes
            assert created[0]['p_car_id']=='7' and created[0]['p_delivery_fee']==(416 if delivery else 0)
            assert created[0]['p_start_date']=='2027-03-10' and created[0]['p_end_date']=='2027-03-13'
            assert len(payments)==1 and abs(payments[0]['amount']-total)<0.001,payments
            assert len(emails)==1 and emails[0]['depositAmount']==400
            assert emails[0]['startDate']=='2027-03-10' and emails[0]['endDate']=='2027-03-13'
            await page.screenshot(path=str(OUT/(name+'-result.png')))
        assert not errors, errors
        print('PASS:',name,flush=True)
    except Exception:
        print('FAILED:',name,page.url)
        print(await page.locator('body').aria_snapshot())
        await page.screenshot(path=str(OUT/(name+'-failure.png')))
        raise
    finally: await context.close()

async def main():
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        for name,args in [
            ('desktop-office',{}),('android-office',{'mobile':True}),('android-delivery',{'mobile':True,'delivery':True}),
            ('blocked',{'mobile':True,'blocked':True}),('late-conflict',{'mobile':True,'conflict':True}),
            ('dates-failed',{'mobile':True,'dates_error':True}),('prices-failed',{'mobile':True,'pricing_error':True}),
            ('one-day',{'mobile':True}),('seven-days',{'mobile':True}),('extra-hour',{'mobile':True}),('invalid-return-time',{'mobile':True}),
            ('empty-draft',{'mobile':True}),('wrong-car',{'mobile':True}),('corrupt-draft',{'mobile':True}),
        ]: await scenario(browser,name,**args)
        await browser.close()
        print('All 14 booking scenarios passed. No real bookings, emails or payments.',flush=True)

asyncio.run(main())
