# Alarm przed końcem przerwy, własny cel, normy, wykres tempa, statystyki historii, karta zmiany.
# Użycie: python3 tests/roadmap2.py dist/index.html  (zrzuty: rm2_*.png w bieżącym katalogu)
import sys, os, json, time
from playwright.sync_api import sync_playwright

PATH = os.path.abspath(sys.argv[1])
ok = True
def check(name, cond, extra=''):
    global ok
    ok &= bool(cond)
    print(('OK   ' if cond else 'BŁĄD ') + name, extra)

base = {'shiftStart': '22:00', 'shiftEnd': '06:00', 'breakMinutes': 30, 'breakStart': '02:00', 'deductBreak': True,
        'cfgVersion': 3, 'pickCount': 0, 'transCount': 0, 'segments': [{'fn': 'pick', 'o': 0}], 'activeFn': 'pick'}

with sync_playwright() as p:
    b = p.chromium.launch()
    def page(now, extra=None, **kw):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, offline=True, accept_downloads=True, **kw)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.clock.install(time=f"2026-12-08T{now}:00")
        sc = dict(base, **(extra or {}))
        pg.add_init_script(f"if (!localStorage.getItem('normalive_dual_v1')) localStorage.setItem('normalive_dual_v1', {json.dumps(json.dumps(sc))})")
        pg.goto('file://' + PATH); pg.wait_for_timeout(200)
        return ctx, pg, errs

    # --- Alarm 2 min przed końcem przerwy ---
    ctx, pg, errs = page('02:20')
    T = lambda s: pg.inner_text(s).strip()
    check('licznik w przerwie pokazuje koniec', 'do 02:30' in T('#pickTimerSubtext'), T('#pickTimerSubtext'))
    pg.clock.run_for(7 * 60 * 1000 + 30000)  # 02:27:30
    check('przed progiem brak alarmu', 'koniec przerwy' not in T('#toastText'), T('#toastText'))
    pg.clock.run_for(60 * 1000)  # 02:28:30
    check('alarm 2 min przed końcem', T('#toastText') == 'Za 2 min koniec przerwy (02:30)', T('#toastText'))
    key = pg.evaluate("JSON.parse(localStorage.getItem('normalive_dual_v1')).breakAlertKey")
    pg.clock.run_for(12000)
    check('alarm tylko raz', not pg.is_visible('#toastEl') and pg.evaluate("JSON.parse(localStorage.getItem('normalive_dual_v1')).breakAlertKey") == key)
    pg.reload(); pg.wait_for_timeout(300)
    check('po przeładowaniu nie dzwoni drugi raz', not pg.is_visible('#toastEl') or 'koniec przerwy' not in T('#toastText'))
    check('brak błędów JS (przerwa)', not errs, errs); ctx.close()

    ctx, pg, errs = page('02:29', {'breakAlertEnabled': False})
    T = lambda s: pg.inner_text(s).strip()
    pg.clock.run_for(3000)
    check('wyłączony alarm nie dzwoni', not pg.is_visible('#toastEl') or 'koniec przerwy' not in T('#toastText')); ctx.close()

    # --- Cel 110% i normy ---
    ctx, pg, errs = page('23:00', {'pickCount': 22})
    T = lambda s: pg.inner_text(s).strip()
    t100 = T('#pickTargetText'); bal100 = T('#stripBalance')
    pg.click('#settingsToggleBtn'); pg.click('.goal-btn[data-goal="110"]')
    check('cel 110%: cel funkcji ×1.1', T('#pickTargetText') == str(-(-165 * 11 // 10)), f"{t100} -> {T('#pickTargetText')}")
    check('cel 110%: bilans liczony do planu 110%', T('#stripBalance') == '-6 min', f"{bal100} -> {T('#stripBalance')}")
    check('cel w nagłówku i etykiecie', 'Cel 110%' in T('#headerShiftInfo') and T('#goalClockLabel').startswith('110%'))
    pg.click('#toastActionBtn')
    check('Cofnij zmianę celu', T('#pickTargetText') == t100)
    pg.fill('#goalInput', '250'); pg.dispatch_event('#goalInput', 'change')
    check('cel poza zakresem odrzucony', pg.input_value('#goalInput') == '100', T('#toastText'))
    pg.fill('#pickNormInput', '24'); pg.dispatch_event('#pickNormInput', 'change')
    check('norma 24/h', T('#pickNormText') == '24/h' and T('#pickTargetText') == '180', T('#pickTargetText'))
    check('% normy wg nowej normy', T('#stripPct') == '12%', T('#stripPct'))  # 22/24 h z 7,5 h
    pg.fill('#transNormInput', '0'); pg.dispatch_event('#transNormInput', 'change')
    check('zła norma odrzucona', pg.input_value('#transNormInput') == '19')
    check('brak błędów JS (cel/normy)', not errs, errs); ctx.close()

    # --- Wykres tempa ---
    ev = [{'t': 0, 'k': 'pick', 'd': 1, 'o': o} for o in range(2, 178, 3)] + [{'t': 0, 'k': 'trans', 'd': 1, 'o': o} for o in range(185, 230, 4)]
    hist = [{'date': int(time.mktime(time.strptime(f'2026-12-{d:02d} 06:00', '%Y-%m-%d %H:%M')) * 1000), 'start': '22:00', 'end': '06:00',
             'pick': 120 + d, 'trans': 30, 'pct': pct, 'idleCount': d % 3, 'idleMin': d % 7, 'goal': 100}
            for d, pct in zip(range(7, 0, -1), [104, 97, 111, 89, 100, 93, 108])]
    hist += [{'date': int(time.mktime(time.strptime('2026-11-10 06:00', '%Y-%m-%d %H:%M')) * 1000), 'start': '22:00', 'end': '06:00',
              'pick': 100, 'trans': 10, 'pct': 80, 'idleCount': 4, 'idleMin': 20, 'goal': 100}]
    ctx, pg, errs = page('02:00', {'pickCount': len(range(2, 178, 3)), 'transCount': len(range(185, 230, 4)), 'events': ev,
                                   'segments': [{'fn': 'pick', 'o': 0}, {'fn': 'trans', 'o': 180}], 'activeFn': 'trans', 'history': hist})
    T = lambda s: pg.inner_text(s).strip()
    paths = pg.eval_on_selector_all('#paceChart path', 'els => els.map(e => e.getAttribute("stroke"))')
    check('wykres: linia planu i Twoja', '#94a3b8' in paths and '#34d399' in paths, paths)
    check('wykres: pas przerwy', pg.locator('#paceChart rect').count() == 1)
    pg.locator('#paceChartWrap').scroll_into_view_if_needed()
    box = pg.locator('#paceChart').bounding_box()
    pg.mouse.click(box['x'] + box['width'] * 0.35, box['y'] + box['height'] / 2)
    check('wykres: dymek po dotknięciu', pg.is_visible('#paceTip') and 'plan' in T('#paceTip') and 'Ty' in T('#paceTip'), T('#paceTip').replace('\n', ' | '))
    pg.locator('#paceChartWrap').scroll_into_view_if_needed()
    pg.locator('#paceChartWrap').screenshot(path='rm2_chart.png')

    # --- Statystyki historii ---
    pg.click('#historyToggleBtn')
    st = T('#historyStats')
    check('średnia 7 dni', 'ŚREDNIA 7 DNI\n100%' in st.upper(), st.replace('\n', ' | '))  # (104+97+111+89+100+93+108)/7 = 100.3
    check('średnia 30 dni z 8 zmian', '97%' in st and '8 zmian' in st)  # 782/8 = 97.75
    check('najlepsza 111%', '111%' in st)
    check('podtytuł historii', 'Średnia z 7 dni: 100%' in T('#historySubtitle'), T('#historySubtitle'))
    check('wykres słupkowy historii', pg.locator('#historyStats svg path').count() == 8)
    pg.locator('#historyStats').screenshot(path='rm2_history.png')

    # --- Karta zmiany ---
    with pg.expect_download() as dl:
        pg.click('#shareCardBtn')
    dl.value.save_as('rm2_card.png')
    sig = open('rm2_card.png', 'rb').read(24)
    w = int.from_bytes(sig[16:20], 'big'); h = int.from_bytes(sig[20:24], 'big')
    check('karta zmiany PNG 1080×1350', sig[:4] == b'\x89PNG' and (w, h) == (1080, 1350), dl.value.suggested_filename)
    check('brak błędów JS (wykres/historia/karta)', not errs, errs)
    ctx.close()
    b.close()

print('WSZYSTKO OK' if ok else 'SĄ BŁĘDY')
sys.exit(0 if ok else 1)
