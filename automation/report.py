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
            requested_at=os.environ.get('IST_MENTION_AT') or None
            plan=await page.evaluate("async at => window.istCall({action:'resend_plan',requested_at:at})",requested_at)
            if not plan.get('reports'):
                print('No successfully sent report eligible for resend')
            for report in plan.get('reports',[]):
                payload={'action':'resend','kind':report['kind'],'date':plan['date'],'shift':plan['shift'],'source_id':report['source_id'],'requested_at':requested_at}
                result=await page.evaluate('async body => window.istCall(body)',payload)
                if result.get('needs_image'):
                    image=await page.evaluate('async a => window.istRender(...a)',[report['kind'],plan['date'],plan['shift']])
                    if not image: raise RuntimeError('Legacy report image unavailable')
                    payload['image']=image
                    result=await page.evaluate('async body => window.istCall(body)',payload)
                if not (result.get('ok') or result.get('skipped')): raise RuntimeError(report['kind']+' resend not confirmed')
                print(report['kind']+' resend '+('sent' if result.get('ok') else 'skipped'))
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
