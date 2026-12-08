# Język interfejsu: polski <-> ukraiński. Szuka tekstów, które zostały po polsku w trybie ukraińskim
# (widoczny tekst, ukryte elementy, atrybuty, toasty, napisy na karcie PNG), i sprawdza powrót na polski.
# Użycie: python3 tests/i18n.py dist/index.html  (zrzuty: i18n_*.png w bieżącym katalogu)
import sys, os, json, re, time
from playwright.sync_api import sync_playwright

PATH = os.path.abspath(sys.argv[1])
ok = True
def check(name, cond, extra=''):
    global ok
    ok &= bool(cond)
    print(('OK   ' if cond else 'BŁĄD ') + name, extra)

day = 86400000
now_ms = int(time.mktime(time.strptime('2026-12-08 01:30', '%Y-%m-%d %H:%M')) * 1000)
hist = [{'date': now_ms - i * day, 'start': '22:00', 'end': '06:00', 'pick': 150 + i, 'trans': 10 * i,
         'pct': 90 + i * 3, 'goal': 100 if i % 3 else 110, 'idleCount': i % 4, 'idleMin': i * 2} for i in range(1, 13)]
state = {'shiftStart': '22:00', 'shiftEnd': '06:00', 'breakMinutes': 30, 'breakStart': '02:00', 'deductBreak': True,
         'cfgVersion': 3, 'pickCount': 60, 'transCount': 12, 'goalPct': 105, 'activeFn': 'trans',
         'segments': [{'fn': 'pick', 'o': 0}, {'fn': 'trans', 'o': 150}],
         'events': [{'t': 0, 'k': 'pick', 'd': 1, 'o': o} for o in range(5, 150, 2)] + [{'t': 0, 'k': 'trans', 'd': 1, 'o': o} for o in range(155, 210, 4)],
         'history': hist, 'lastBackupAt': now_ms - 3 * day}

# Dozwolone słowa łacińskie w trybie ukraińskim (nazwy własne, formaty)
ALLOW = {'NormaLive', 'OK', 'JSON', 'Android', 'Chrome', 'iPhone', 'Polski', 'Język', 'JĘZYK', 'PNG', 'II', 'III'}
WORD = re.compile(r'[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{2,}')

def latin(text):
    return sorted({w for w in WORD.findall(text) if w not in ALLOW})

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time='2026-12-08T01:30:00')
    pg.add_init_script(f"if (!localStorage.getItem('normalive_dual_v1')) localStorage.setItem('normalive_dual_v1', {json.dumps(json.dumps(state))})")
    # nagrywanie tekstów rysowanych na canvasie (karta zmiany)
    pg.add_init_script("window.__canvasTexts = []; const f = CanvasRenderingContext2D.prototype.fillText; CanvasRenderingContext2D.prototype.fillText = function (t, ...a) { window.__canvasTexts.push(String(t)); return f.call(this, t, ...a); };")
    pg.goto('file://' + PATH); pg.wait_for_timeout(300)

    def open_all():
        pg.evaluate("""['settingsPanel','segEditor','historyPanel','simBar'].forEach(id => document.getElementById(id).classList.remove('hidden'))""")
        pg.click('#fnInfoBtn'); pg.click('#fnInfoBtn')  # przerysowanie edytora odcinków
        pg.wait_for_timeout(100)
    def snapshot_text():
        return pg.evaluate("""() => {
          const attrs = [...document.querySelectorAll('[title],[aria-label]')].map(e => (e.getAttribute('title') || '') + ' ' + (e.getAttribute('aria-label') || '')).join('\\n');
          const clock = document.getElementById('clockText').textContent;
          const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n, all = [];
          while ((n = w.nextNode())) if (!['SCRIPT', 'STYLE'].includes(n.parentNode.nodeName)) all.push(n.nodeValue);
          return { inner: document.body.innerText.split(clock).join(''), all: all.join(' '), attrs, title: document.title, lang: document.documentElement.lang };
        }""")

    T = lambda s: pg.inner_text(s).strip()
    check('domyślnie polski', pg.evaluate('document.documentElement.lang') == 'pl' and 'Українська' in T('#langToggleBtn'), T('#langToggleBtn'))
    open_all()
    pl_before = snapshot_text()

    # --- przełączenie na ukraiński ---
    pg.click('#langToggleBtn'); pg.wait_for_timeout(150)
    check('toast po przełączeniu', T('#toastText') == 'Мова: українська', T('#toastText'))
    check('przycisk pokazuje powrót na polski', 'Polski' in T('#langToggleBtn'))
    open_all()
    uk = snapshot_text()
    check('<html lang="uk">', uk['lang'] == 'uk')
    check('tytuł strony po ukraińsku', 'Комплектація' in uk['title'], uk['title'])
    check('widoczny tekst bez polskich słów', not latin(uk['inner']), latin(uk['inner']))
    check('cały DOM (także ukryty) bez polskich słów', not latin(uk['all']), latin(uk['all']))
    check('atrybuty title/aria-label bez polskich słów', not latin(uk['attrs']), latin(uk['attrs']))
    check('jednostki i odmiana', 'лок.' in uk['inner'] and 'хв' in uk['inner'] and '/год' in uk['inner'])
    check('stan zapisany', pg.evaluate("JSON.parse(localStorage.getItem('normalive_dual_v1')).lang") == 'uk')
    pg.screenshot(path='i18n_uk_top.png')
    pg.screenshot(path='i18n_uk_full.png', full_page=True)

    # --- toasty z akcji ---
    toasts = []
    def act(sel):
        pg.click(sel); pg.wait_for_timeout(60); toasts.append(T('#toastText'))
    pg.evaluate("document.getElementById('settingsPanel').classList.add('hidden')")
    for sel in ['#transPlusBtn', '#transMinusBtn', '#pickPlusBtn', '#transTimerResetBtn', '#pickTimerPauseBtn', '#pickTimerPauseBtn',
                '[data-fn="trans"]', '#toastActionBtn']:
        act(sel)
    pg.evaluate("document.getElementById('settingsPanel').classList.remove('hidden')")
    for sel in ['#soundToggleBtn', '#soundToggleBtn', '#breakAlertToggleBtn', '#breakAlertToggleBtn', '[data-break-min="15"]',
                '[data-shift-preset="III"]', '[data-goal="110"]', '#clockToggleBtn', '#liveResetBtn']:
        act(sel)
    pg.fill('#pickNormInput', '600'); pg.press('#pickNormInput', 'Enter'); pg.wait_for_timeout(60); toasts.append(T('#toastText'))
    pg.fill('#pickNormInput', '24'); pg.press('#pickNormInput', 'Enter'); pg.wait_for_timeout(60); toasts.append(T('#toastText'))
    pg.click('#resetShiftBtn'); act('#resetConfirmBtn')
    check('toasty po ukraińsku', not latin(' '.join(toasts)), [t for t in toasts if latin(t)])
    print('     przykłady:', toasts[:4])
    check('Cofnij po ukraińsku', T('#toastActionBtn').lower() == 'скасувати', T('#toastActionBtn'))
    pg.click('#toastActionBtn'); pg.wait_for_timeout(60)
    check('Cofnij nie zmienia języka', pg.evaluate("document.documentElement.lang") == 'uk' and T('#toastText') == 'Скасовано')

    # --- karta zmiany (canvas) ---
    pg.evaluate("window.__canvasTexts = []")
    with pg.expect_download() as dl:
        pg.click('#shareCardBtn')
    dl.value.save_as('i18n_uk_card.png')
    ct = ' '.join(pg.evaluate('window.__canvasTexts'))
    check('karta PNG po ukraińsku', 'ВИКОНАННЯ НОРМИ' in ct and not latin(ct), latin(ct))

    # --- odmiana przez liczbę ---
    tile = pg.evaluate("[...document.querySelectorAll('#historyStats .truncate')].map(e => e.textContent)")
    check('odmiana „зміна/зміни/змін”', any(re.search(r'\d+ (зміна|зміни|змін)$', t) for t in tile), tile[:2])

    # --- powrót na polski: strona jak przed przełączeniem ---
    ctx.close()
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); errs2 = []
    pg.on('pageerror', lambda e: errs2.append(str(e)))
    pg.clock.install(time='2026-12-08T01:30:00')
    pg.add_init_script(f"if (!localStorage.getItem('normalive_dual_v1')) localStorage.setItem('normalive_dual_v1', {json.dumps(json.dumps(state))})")
    pg.goto('file://' + PATH); pg.wait_for_timeout(300)
    T = lambda s: pg.inner_text(s).strip()
    open_all(); a = snapshot_text()
    pg.click('#langToggleBtn'); pg.wait_for_timeout(100)
    pg.reload(); pg.wait_for_timeout(300)
    open_all()
    check('ukraiński zostaje po przeładowaniu', pg.evaluate("document.documentElement.lang") == 'uk' and not latin(snapshot_text()['inner']))
    pg.click('#langToggleBtn'); pg.wait_for_timeout(100)
    check('toast po powrocie', T('#toastText') == 'Język: polski', T('#toastText'))
    open_all(); back = snapshot_text()
    def norm(s): return re.sub(r'\s+', ' ', s.replace('Język: polski', '')).strip()
    same = norm(back['inner']) == norm(a['inner'])
    if not same:
        import difflib
        print('\n'.join(list(difflib.unified_diff(norm(a['inner']).split(' • '), norm(back['inner']).split(' • '), lineterm=''))[:20]))
    check('po powrocie tekst identyczny jak na starcie', same)
    check('po powrocie atrybuty identyczne', back['attrs'] == a['attrs'])
    check('po powrocie tytuł i lang', back['title'] == a['title'] and back['lang'] == 'pl')

    # --- import nie zmienia języka ---
    pg.click('#langToggleBtn'); pg.wait_for_timeout(50)
    pg.set_input_files('#importFileInput', files=[{'name': 'k.json', 'mimeType': 'application/json',
        'buffer': json.dumps({'app': 'normalive', 'format': 1, 'state': dict(state, lang='pl')}).encode()}])
    pg.wait_for_timeout(150)
    check('import zachowuje język urządzenia', pg.evaluate("document.documentElement.lang") == 'uk' and T('#toastText').startswith('Імпортовано'), T('#toastText'))
    check('brak błędów JS', not errs and not errs2, errs + errs2)
    ctx.close()

    # --- urządzenie z językiem ukraińskim: domyślnie ukraiński ---
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='uk-UA')
    pg = ctx.new_page(); pg.goto('file://' + PATH); pg.wait_for_timeout(200)
    check('telefon po ukraińsku → start po ukraińsku', pg.evaluate("document.documentElement.lang") == 'uk')
    ctx.close()
    b.close()

print('\nWSZYSTKO OK' if ok else '\nSĄ BŁĘDY')
sys.exit(0 if ok else 1)
