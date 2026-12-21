import os, datetime, asyncio
from pathlib import Path
from playwright.async_api import async_playwright
from zoneinfo import ZoneInfo
async def main():
    dry=os.environ.get('IST_DRY_RUN')=='true'
    tz=ZoneInfo('Asia/Ho_Chi_Minh')
    date=datetime.datetime.now(tz).date()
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
        if os.environ.get('IST_MENTION')=='true':
            now=datetime.datetime.now(tz)
            shift='day' if 8<=now.hour<20 else 'night'
            date=now.date()-datetime.timedelta(days=now.hour<8)
            for kind in ('attendance','ot'):
                result=await page.evaluate('async a => window.istSend(...a)',[kind,date.isoformat(),shift,None])
                if not result.get('ok'): raise RuntimeError(kind+' mention report not confirmed')
                print(kind+' mention report sent')
            await browser.close()
            return
        config=await page.evaluate('window.istGetConfig()')
        if not config.get('automatic'): print('Automatic disabled');return
        now=datetime.datetime.now(tz)
        pending=[]
        for slot,kind,shift,key in [('0930','attendance','day','day_attendance'),('1700','ot','day','day_ot'),('2130','attendance','night','night_attendance'),('0500','ot','night','night_ot')]:
            h,m=map(int,config[key].split(':'))
            target=now.replace(hour=h,minute=m,second=0,microsecond=0)
            for candidate in (target-datetime.timedelta(days=1),target,target+datetime.timedelta(days=1)):
                if -1800 <= (candidate-now).total_seconds() <= 900:
                    pending.append((candidate,slot,kind,shift,key))
        for target,slot,kind,shift,key in sorted(pending):
            delay=(target-datetime.datetime.now(tz)).total_seconds()
            if delay>0:
                print(slot, 'Prepared; waiting for configured time', flush=True)
                await asyncio.sleep(delay)
            latest=await page.evaluate('window.istGetConfig()')
            if not latest.get('automatic') or latest.get(key)!=target.strftime('%H:%M'): continue
            if (datetime.datetime.now(tz)-target).total_seconds()>1800: continue
            date=target.date()-datetime.timedelta(days=shift=='night' and target.hour<8)
            result=await page.evaluate('async a => window.istSend(...a)',[kind,date.isoformat(),shift,slot])
            if not (result.get('ok') or result.get('skipped')): raise RuntimeError('Report not confirmed')
            print(slot, 'Skipped' if result.get('skipped') else 'Sent')
        await browser.close()
asyncio.run(main())
