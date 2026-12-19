import threading,time,tempfile
from pathlib import Path
import uvicorn
from playwright.sync_api import sync_playwright
from main import app
server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=18764,access_log=False))
thread=threading.Thread(target=server.run,daemon=True)
thread.start()
for _ in range(600):
    if server.started:break
    time.sleep(.1)
assert server.started
try:
    with sync_playwright() as pw,tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        ext=Path('extension').resolve()
        chrome=next((Path.home()/'AppData/Local/ms-playwright').glob('chromium-*/chrome-win64/chrome.exe'),None)
        browser=pw.chromium.launch_persistent_context(profile,executable_path=chrome,channel='chromium',headless=True,args=[f'--disable-extensions-except={ext}',f'--load-extension={ext}'])
        page=browser.pages[0]
        page.goto('http://127.0.0.1:18764/')
        page.locator('aside:not(main aside)').wait_for(state='attached',timeout=20000)
        assert page.locator('input:disabled').count()==2
        worker=browser.service_workers[0]
        def message(payload):
            return worker.evaluate("async m=>chrome.tabs.sendMessage((await chrome.tabs.query({active:true}))[0].id,m,{frameId:0})",payload)
        s=message({'status':True})
        print(s)
        assert s['level']=='Dangerous'
        message({'unlock':s['revision']})
        assert page.locator('input:disabled').count()==0
        page.evaluate("document.querySelector('form').action='https://other.example'")
        page.wait_for_function("document.querySelector('input').disabled")
        page.wait_for_timeout(1300)
        changed=message({'status':True})
        assert any('other.example' in reason for reason in changed['reasons'])
        page.route('https://lumenpay.example/**',lambda route: route.fulfill(content_type='text/html',body='<title>LumenPay</title><p>View your balance</p><input type=password>'))
        page.goto('https://lumenpay.example/')
        for _ in range(100):
            page.wait_for_timeout(100)
            result=message({'status':True})
            if result['level']!='Checking': break
        print(result)
        assert result['level']=='Safe' and page.locator('input').is_enabled()
        browser.close()
finally:
    server.should_exit=True
    thread.join(10)
