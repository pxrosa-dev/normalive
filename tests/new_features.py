# Cofnij (toast), korekta godzin odcinków, eksport/import kopii, PWA (service worker offline).
# Użycie: python3 tests/new_features.py dist/index.html
import sys, os, json, threading, http.server, functools
from playwright.sync_api import sync_playwright

PATH = os.path.abspath(sys.argv[1])
ok = True
def check(name, cond, extra=''):
    global ok
    ok &= bool(cond)
    print(('OK   ' if cond else 'BŁĄD ') + name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, offline=True, accept_downloads=True)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time="2026-12-07T23:00:00")
    pg.goto('file://' + PATH); pg.wait_for_timeout(300)
    T = lambda s: pg.inner_text(s).strip()
    st = lambda: pg.evaluate("JSON.parse(localStorage.getItem('normalive_dual_v1'))")

    # --- Cofnij po +1 / −1 ---
    pg.click('#pickPlusBtn'); pg.click('#pickPlusBtn')
    check('+1 pokazuje Cofnij', pg.is_visible('#toastActionBtn') and T('#toastActionBtn').lower() == 'cofnij', T('#toastText'))
    pg.click('#toastActionBtn')
    check('Cofnij +1', st()['pickCount'] == 1 and pg.input_value('#pickCountInput') == '1')
    check('po cofnięciu brak przycisku', not pg.is_visible('#toastActionBtn'))
    pg.click('#pickMinusBtn'); pg.click('#toastActionBtn')
    check('Cofnij −1', st()['pickCount'] == 1)
    pg.click('#pickPlusBtn'); pg.clock.run_for(7000)
    check('toast znika po ~6 s', not pg.is_visible('#toastEl'))

    # --- Cofnij przełączenie funkcji ---
    pg.clock.run_for(20 * 60 * 1000)  # 23:20
    pg.click('.fn-btn[data-fn="trans"]')
    check('przełączenie: odcinek dodany', len(st()['segments']) == 2 and st()['activeFn'] == 'trans')
    pg.click('#toastActionBtn')
    s = st()
    check('Cofnij przełączenie', len(s['segments']) == 1 and s['activeFn'] == 'pick' and s['pickTimer']['hold'] is None and s['transTimer']['hold'] == 'inactive', T('#fnInfoText'))

    # --- Korekta godziny przełączenia ---
    pg.click('.fn-btn[data-fn="trans"]')          # przełączenie o 23:20
    pg.clock.run_for(10 * 60 * 1000)              # 23:30
    pg.click('#fnInfoBtn')
    check('edytor odcinków widoczny', pg.is_visible('#segEditor'))
    tgt_before = T('#transTargetText')
    pg.fill('[data-seg-time="1"]', '23:00'); pg.click('[data-seg-save="1"]')
    s = st()
    check('godzina poprawiona na 23:00', s['segments'][1]['o'] == 60, json.dumps(s['segments']))
    check('cel przeliczony', T('#transTargetText') != tgt_before, f"{tgt_before} -> {T('#transTargetText')}, info: {T('#fnInfoText')}")
    pg.click('#toastActionBtn')
    check('Cofnij korektę', st()['segments'][1]['o'] == 80)
    pg.fill('[data-seg-time="1"]', '21:30'); pg.click('[data-seg-save="1"]')
    check('poza zmianą odrzucone', st()['segments'][1]['o'] == 80, T('#toastText'))
    pg.fill('[data-seg-time="1"]', '23:45'); pg.click('[data-seg-save="1"]')
    check('w przyszłości odrzucone', st()['segments'][1]['o'] == 80, T('#toastText'))
    pg.click('[data-seg-del="1"]')
    s = st()
    check('usunięcie ostatniego odcinka wraca do kompletacji', len(s['segments']) == 1 and s['activeFn'] == 'pick' and s['pickTimer']['hold'] is None, T('#fnInfoText'))
    pg.click('#toastActionBtn')
    check('Cofnij usunięcie', len(st()['segments']) == 2 and st()['activeFn'] == 'trans')
    pg.screenshot(path='seg_editor.png')

    # --- Reset licznika 5:00 i reset zmiany z Cofnij ---
    pg.click('#settingsToggleBtn')
    pg.click('#resetShiftBtn'); pg.click('#resetConfirmBtn')
    s = st()
    check('reset zmiany', s['pickCount'] == 0 and len(s['history']) == 1)
    pg.click('#toastActionBtn')
    s = st()
    check('Cofnij reset zmiany', s['pickCount'] == 2 and len(s['history']) == 0 and len(s['segments']) == 2)

    # --- Eksport ---
    with pg.expect_download() as dl:
        pg.click('#exportBtn')
    data = json.load(open(dl.value.path()))
    check('eksport JSON', data['app'] == 'normalive' and data['state']['pickCount'] == 2 and dl.value.suggested_filename.startswith('normalive-'), dl.value.suggested_filename)
    check('data ostatniej kopii', 'ostatnia' in T('#backupInfoText'), T('#backupInfoText'))

    # --- Import (inne dane) + Cofnij ---
    imp = json.loads(json.dumps(data))
    imp['state'].update(pickCount=50, transCount=7, soundEnabled=True)
    imp['state']['history'] = [{'date': 1, 'start': '<b>x</b>', 'end': '06:00', 'pick': 1, 'trans': 2, 'pct': 50, 'idleCount': 0, 'idleMin': 0}]
    fpath = os.path.join(os.path.dirname(dl.value.path()), 'imp.json'); json.dump(imp, open(fpath, 'w'))
    pg.set_input_files('#importFileInput', fpath)
    pg.wait_for_timeout(200)
    s = st()
    check('import', s['pickCount'] == 50 and s['transCount'] == 7 and pg.input_value('#pickCountInput') == '50', T('#toastText'))
    check('import nie zmienia ustawień urządzenia', s['soundEnabled'] is False)
    check('import czyści złe pola historii', s['history'][0]['start'] == '--:--')
    check('import: licznik bez fałszywego przestoju', s['transTimer']['hold'] == 'idle', s['transTimer']['hold'])
    pg.click('#toastActionBtn')
    check('Cofnij import', st()['pickCount'] == 2)
    open(fpath, 'w').write('{"foo": 1}')
    pg.evaluate("document.getElementById('importFileInput').value = ''")  # jak po kliknięciu „Importuj”
    pg.set_input_files('#importFileInput', fpath); pg.wait_for_timeout(200)
    check('zły plik odrzucony', st()['pickCount'] == 2 and 'NormaLive' in T('#toastText'), T('#toastText'))
    check('brak błędów JS', not errs, errs)
    ctx.close()

    # --- PWA przez http (localhost) ---
    root = os.path.dirname(PATH)
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{srv.server_port}/'
    ctx = b.new_context()
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url)
    pg.evaluate("navigator.serviceWorker.ready")
    man = pg.evaluate("fetch('manifest.webmanifest').then(r => r.json())")
    check('manifest', man['short_name'] == 'NormaLive' and len(man['icons']) == 3)
    swv = pg.evaluate("fetch('sw.js').then(r => r.text())")
    check('sw.js ma wersję z builda', "const VERSION = '__VERSION__'" not in swv)
    for ic in man['icons'] + [{'src': 'icons/apple-touch-icon.png'}]:
        r = pg.evaluate(f"fetch('{ic['src']}').then(r => r.status + ' ' + r.headers.get('content-type'))")
        check('ikona ' + ic['src'], r.startswith('200') and 'png' in r, r)
    pg.reload(); pg.wait_for_timeout(300)
    check('service worker kontroluje stronę', pg.evaluate("Boolean(navigator.serviceWorker.controller)"))
    srv.shutdown()
    ctx.set_offline(True)
    pg.reload(); pg.wait_for_timeout(300)
    check('działa offline (z cache)', T('#stripPct').endswith('%') and pg.is_visible('#pickPlusBtn'))
    check('brak błędów JS (PWA)', not errs, errs)
    b.close()

print('WSZYSTKO OK' if ok else 'SĄ BŁĘDY')
sys.exit(0 if ok else 1)
