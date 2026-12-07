import sys, json
from playwright.sync_api import sync_playwright
cases=[  # (opis, now, pick, trans, oczekiwana godzina 100%)
 ('tempo 100%, przerwa z godziną', '01:00', 66, 0, '06:00'),
 ('tempo 110%, przerwa z godziną', '01:00', 66+6.6*0, 0, None),
 ('tempo 110% (3.3h norm.)', '01:00', 0, 62.7, None),
]
with sync_playwright() as p:
    b=p.chromium.launch()
    for desc,now,pk,tr,_ in [('tempo 100%','01:00',66,0,'06:00'),('3,3 h norm. o 01:00 (110%)','01:00',22,int(2.3*19)+0,None)]:
        pass
    tests=[('100% tempa → 06:00','01:00',66,0,'06:00'),
           ('110% tempa (44 lok + 22,8→ 23 tr? )','01:00',44,25,None),
           ('po przerwie 03:00, 100%','03:00',88,19,'06:00')]
    for d,now,pk,tr,exp in tests:
        sc={'shiftStart':'22:00','shiftEnd':'06:00','breakMinutes':30,'breakStart':'02:00','deductBreak':True,'pickCount':pk,'transCount':tr,'cfgVersion':3,'segments':[{'fn':'pick','o':0}],'activeFn':'pick'}
        ctx=b.new_context(offline=True); pg=ctx.new_page()
        pg.clock.install(time=f"2026-12-08T{now}:00")
        pg.add_init_script(f"localStorage.setItem('normalive_dual_v1', {json.dumps(json.dumps(sc))})")
        pg.goto('file://'+__import__('os').path.abspath(sys.argv[1]))
        print(d, '|', pg.inner_text('#estFinishClockText'), pg.inner_text('#projectedPctText'), pg.inner_text('#estFinishSubtext'), '| oczek.', exp)
        ctx.close()
    b.close()
