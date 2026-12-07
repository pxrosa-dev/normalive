import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    dev=p.devices['iPhone 13']
    b=p.chromium.launch()
    ctx=b.new_context(**{k:v for k,v in dev.items() if k!='default_browser_type'}, offline=True)
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time="2026-12-07T23:10:00")
    pg.goto('file://'+__import__('os').path.abspath(sys.argv[1])); pg.wait_for_timeout(300)
    print('ios:', pg.evaluate("/iP(hone|ad|od)/.test(navigator.userAgent)"), '| vibrate hidden:', pg.is_hidden('#vibrateToggleBtn'), '| icon:', pg.evaluate("document.getElementById('appleIcon').href.slice(0,22)"))
    print('input font:', pg.evaluate("getComputedStyle(document.getElementById('shiftStartInput')).fontSize"), pg.evaluate("getComputedStyle(document.getElementById('pickCountInput')).fontSize"))
    pg.tap('#settingsToggleBtn'); pg.tap('#soundToggleBtn'); pg.tap('#bgToggleBtn')
    pg.tap('#settingsCloseBtn')
    for _ in range(8): pg.tap('#pickPlusBtn')
    pg.clock.run_for(6*60*1000)
    print('alarm:', pg.inner_text('#pickTimerBadge'))
    pg.screenshot(path='./c.png')
    print('errors:', errs)
    b.close()
