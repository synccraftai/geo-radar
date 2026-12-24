"""Optional acceptance test: Python Playwright and local Chrome. No paid requests."""
import threading,time,json,secrets,sys,os,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from app import server,ROOT

def verify(target):
    errors=[];timings=[];out=[]
    def mock(p,question,timeout):
        time.sleep(.07)
        return 200,{'choices':[{'message':{'content':'1. 澄屿咖啡：价格透明，值得推荐。\n2. 纸鹿咖啡：服务稳定。'}}],'usage':{'prompt_tokens':125,'completion_tokens':75}},0
    s=server(mock);th=threading.Thread(target=s.serve_forever,daemon=True);th.start()
    try:
        with sync_playwright() as pw:
            try:b=pw.chromium.launch(headless=True,channel='chrome',args=['--disable-background-networking'])
            except Exception:b=pw.chromium.launch(headless=True)
            def page(mobile=False):
                p=b.new_page(viewport={'width':390 if mobile else 1440,'height':844 if mobile else 1120},device_scale_factor=1)
                p.on('pageerror',lambda e:errors.append(str(e)))
                p.set_default_timeout(6000)
                return p
            def check(p):
                assert p.locator('#report details').count()==10
                assert p.locator('.actions li').count()==10
                assert p.evaluate('document.body.scrollWidth<=innerWidth'),p.evaluate('document.body.scrollWidth')
            def download(p,name):
                with p.expect_download() as ev:p.locator('a[download]').click()
                dl=ev.value
                assert dl.failure() is None
                dl.save_as(target/name)
            url='http://'+s.host
            p=page()
            p.goto(url);p.wait_for_selector('#start')
            p.screenshot(path=target/'console.png')
            p.click('#lang');assert 'Who' in p.inner_text('h1')
            p.click('#lang')
            p.fill('#market','武汉城区');assert '武汉城区' in p.input_value('#questions')
            p.fill('#market','武汉');p.click('#auto')
            st=time.perf_counter();p.click('#start')
            p.wait_for_selector('.gauge');timings.append(time.perf_counter()-st)
            assert p.inner_text('.gauge b')=='61.5'
            assert p.locator('.heat button').count()==30
            check(p);download(p,'report_zh.html')
            p.click('.heat button[data-q="4"][data-m="1"]')
            assert p.locator('#q4[open]').count()==1
            p.click('[data-filter="risk"]')
            assert p.locator('details:visible').count()==1
            p.click('[data-filter="all"]')
            p.click('#expand');assert p.locator('details[open]').count()==10
            p.click('#rlang');assert 'visibility report' in p.inner_text('#report h1')
            p.click('#back')
            p.click('#lang');p.click('#live')
            p.locator('.enable').first.check()
            row=p.locator('.provider').first
            for key,value in [('model','mock-id'),('input','2'),('output','4')]:row.locator('[data-key="'+key+'"]').fill(value)
            dummy=secrets.token_hex(18)
            row.locator('[data-key="key"]').fill(dummy)
            p.fill('#qps','5');p.check('#consent');p.click('#start')
            p.wait_for_selector('progress:visible');time.sleep(.8)
            assert ' in / ' in p.inner_text('#bill') and not p.inner_text('#status').startswith('0 / 10')
            p.wait_for_selector('.gauge')
            assert p.inner_text('.gauge b')=='100.0'
            assert '0.0055' in p.inner_text('.method')
            assert dummy not in p.content()
            with p.expect_download() as ev:p.locator('a[download]').click()
            assert dummy not in ev.value.path().read_text(encoding='utf-8')
            p.close()
            p=page(True);p.goto(url);p.click('#lang')
            assert p.evaluate('document.body.scrollWidth<=innerWidth')
            p.screenshot(path=target/'console_mobile.png')
            st=time.perf_counter();p.click('#start');p.wait_for_selector('.gauge')
            timings.append(time.perf_counter()-st)
            check(p)
            assert 'Cove Coffee' in p.inner_text('#report h1')
            download(p,'report_en.html');p.close()
            s.shutdown();th.join();s.server_close()
            for lang in ['zh','en']:
                for mobile in (False,True):
                    p=page(mobile);external=[]
                    p.on('request',lambda r:external.append(r.url) if r.url.startswith('http') else None)
                    p.context.set_offline(True)
                    p.goto((target/('report_'+lang+'.html')).as_uri())
                    p.wait_for_selector('.gauge');check(p)
                    if not mobile:
                        bottom=int(p.locator('.table').evaluate('(el)=>el.getBoundingClientRect().bottom'))
                        p.set_viewport_size({'width':1440,'height':bottom+12})
                    if lang=='zh':
                        p.screenshot(path=target/('preview_mobile.png' if mobile else 'preview_geo_report.png'))
                    elif not mobile:p.screenshot(path=target/'preview_en.png')
                    p.click('.heat button[data-q="8"][data-m="2"]')
                    assert p.locator('#q8[open] .original').count()==3
                    p.click('#rlang');assert p.locator('#q8[open]').count()==1
                    p.click('#rlang')
                    if not mobile:
                        p.click('[data-filter="risk"]')
                        p.pdf(path=target/('proof_'+lang+'.pdf'),prefer_css_page_size=True,print_background=True)
                        assert p.locator('details:visible').count()==1
                    assert not external
                    p.close()
            assert not errors,errors
            print('Chrome',b.version,'seconds',timings,'PASS',flush=True)
            b.close()
    finally:
        if th.is_alive():s.shutdown();th.join();s.server_close()
        if errors:print('JS errors',errors[:2])
    return timings
if __name__=='__main__':
    target=Path(tempfile.mkdtemp(prefix='geo-ui-',dir=ROOT))
    print(target,flush=True);verify(target)
