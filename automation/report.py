import os, datetime, asyncio
from pathlib import Path
from playwright.async_api import async_playwright
from zoneinfo import ZoneInfo
async def main():
    dry=os.environ.get('IST_DRY_RUN')=='true'
    slot=os.environ.get('IST_SLOT') or '0930'; kind,shift={'0930':('attendance','day'),'2130':('attendance','night'),'1700':('ot','day'),'0500':('ot','night')}[slot]
    now=datetime.datetime.now(ZoneInfo('Asia/Ho_Chi_Minh'))
    date=now.date()-datetime.timedelta(days=slot=='0500')
    # Avoid sending stale reports if GitHub queues a job for more than 90 minutes.
    target=now.replace(hour=int(slot[:2]),minute=int(slot[2:]),second=0,microsecond=0)
    if not dry and not 0 <= (now-target).total_seconds() <= 5400: print('Outside delivery window');return
    async with async_playwright() as p:
        browser=await p.chromium.launch()
        page=await browser.new_page(timezone_id='Asia/Ho_Chi_Minh')
        page.on('dialog',lambda d: d.dismiss())
        await page.goto(os.environ['IST_WEB_URL'],wait_until='domcontentloaded')
        await page.locator('#email').fill(os.environ['IST_ADM_LOGIN'])
        await page.locator('#password').fill(os.environ['IST_ADM_PASSWORD'])
        await page.locator('#loginBtn').click()
        await page.wait_for_function('window.istReady && window.istReady()',timeout=120000)
        if dry:
            print('ADM login confirmed')
            for report_kind in ('attendance','ot'):
                valid=await page.evaluate("async ([kind,date]) => { const img=await istRender(kind,date); return typeof img==='string' && img.startsWith('data:image/png;base64,'); }",[report_kind,date.isoformat()])
                if not valid: raise RuntimeError('Report image not generated')
                print(report_kind + ' image generated; not sent')
            await browser.close()
            return
        result=await page.evaluate('async a => window.istSend(...a)',[kind,date.isoformat(),shift,slot])
        if not (result.get('ok') or result.get('skipped')): raise RuntimeError('Report not confirmed')
        print('Skipped' if result.get('skipped') else 'Sent')
        await browser.close()
asyncio.run(main())
