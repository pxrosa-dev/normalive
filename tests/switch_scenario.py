import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}, offline=True); pg=ctx.new_page(); errs=[]
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time="2026-12-07T21:58:00")
    pg.goto('file://'+__import__('os').path.abspath(sys.argv[1])); pg.wait_for_timeout(300)
    pg.click('#settingsToggleBtn'); pg.fill('#breakStartInput','02:00'); pg.click('#settingsCloseBtn')
    T=lambda i: pg.inner_text(i)
    print('start: cele', T('#pickTargetText'), T('#transTargetText'), '| timers', T('#pickTimerBadge'), T('#transTimerBadge'))
    pg.clock.run_for((3*60+2)*60*1000)   # -> 01:00
    pg.fill('#pickCountInput','66'); pg.dispatch_event('#pickCountInput','input')
    pg.clock.run_for(6000)
    print('01:00 przed zmianą: bilans', T('#stripBalance'), '| cel lok', T('#pickTargetText'))
    pg.click('.fn-btn[data-fn="trans"]')
    pg.clock.run_for(6000)
    print('po zmianie: cele', T('#pickTargetText'), '(', T('#pickTimeText'), ')', T('#transTargetText'), '(', T('#transTimeText'), ') | timers', T('#pickTimerBadge'), T('#transTimerBadge'))
    print('info:', T('#fnInfoText'))
    pg.clock.run_for(60*60*1000)  # 02:00 -> przerwa
    pg.fill('#transCountInput','19'); pg.dispatch_event('#transCountInput','input')
    pg.clock.run_for(6000)
    print('02:00: bilans', T('#stripBalance'), '| tempo lok', T('#pickPaceText'), 'tr', T('#transPaceText'), '| wymagane', T('#reqTransLabel'), T('#reqTransPaceText'), '| zostalo', T('#remainingEquivalentText'))
    grid=pg.inner_text('#hourlyGrid').split('\n')
    print('grid:', ' '.join(grid))
    # test: +1 na drugiej funkcji przełącza
    pg.click('#pickPlusBtn'); pg.clock.run_for(2000)
    print('auto-switch ->', T('#fnInfoText'), '| timers', T('#pickTimerBadge'), T('#transTimerBadge'))
    print('activeFn', pg.evaluate("JSON.parse(localStorage.getItem('normalive_dual_v1')).activeFn"), [pg.get_attribute(f'.fn-btn[data-fn="{f}"]','class')[-40:] for f in ('pick','trans')], pg.evaluate("document.getElementById('pickCard').style.opacity"))
    pg.clock.resume(); pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(800)
    pg.screenshot(path='./d.png')
    print('errors:', errs); b.close()
