# Dźwięk „pik” przy +1 i pole „Ostatnie miejsce” (zapis, Cofnij, czyszczenie, język).
# Użycie: python3 tests/beep_place.py dist/index.html  (zrzuty: bp_*.png w bieżącym katalogu)
import sys, os, json
from playwright.sync_api import sync_playwright

PATH = os.path.abspath(sys.argv[1])
ok = True
def check(name, cond, extra=''):
    global ok
    ok &= bool(cond)
    print(('OK   ' if cond else 'BŁĄD ') + name, extra)

base = {'shiftStart': '22:00', 'shiftEnd': '06:00', 'breakMinutes': 30, 'breakStart': '02:00', 'deductBreak': True,
        'cfgVersion': 3, 'pickCount': 0, 'transCount': 0, 'segments': [{'fn': 'pick', 'o': 0}], 'activeFn': 'pick'}
# Licznik tonów: każdy createOscillator z częstotliwością 1760 Hz = „pik”
SPY = """
(() => {
  window.__osc = [];
  const AC = window.AudioContext || window.webkitAudioContext;
  const orig = AC.prototype.createOscillator;
  AC.prototype.createOscillator = function () {
    const o = orig.call(this);
    const f = o.frequency.setValueAtTime.bind(o.frequency);
    o.frequency.setValueAtTime = (v, t) => { window.__osc.push(v); return f(v, t); };
    return o;
  };
})();
"""
STORE = "JSON.parse(localStorage.getItem('normalive_dual_v1'))"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, device_scale_factor=2)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time="2026-12-08T23:10:00")
    pg.add_init_script(SPY)
    pg.add_init_script(f"if (!localStorage.getItem('normalive_dual_v1')) localStorage.setItem('normalive_dual_v1', {json.dumps(json.dumps(base))})")
    pg.goto('file://' + PATH); pg.wait_for_timeout(200)
    beeps = lambda: pg.evaluate("window.__osc.filter(v => v === 1760).length")

    # --- pik ---
    pg.click('#pickPlusBtn'); pg.click('#transPlusBtn')
    check('pik po +1 (obie funkcje)', beeps() == 2, beeps())
    pg.click('#transMinusBtn')
    check('−1 bez piku', beeps() == 2, beeps())
    pg.click('#settingsToggleBtn')
    check('domyślnie włączony', pg.inner_text('#tapSoundStateBadge').strip() == 'WŁ.')
    pg.click('#tapSoundToggleBtn')
    check('wyłączenie', pg.inner_text('#tapSoundStateBadge').strip() == 'WYŁ.' and pg.evaluate(STORE + '.tapSoundEnabled') is False)
    n = beeps(); pg.click('#pickPlusBtn')
    check('wyłączony = brak piku', beeps() == n, beeps())
    pg.click('#tapSoundToggleBtn')
    check('włączenie gra próbny pik', beeps() == n + 1, beeps())
    pg.click('#settingsToggleBtn')

    # --- ostatnie miejsce ---
    check('pole puste, przycisk nieaktywny', pg.input_value('#placeInput') == '' and pg.is_disabled('#placeClearBtn'))
    pg.fill('#placeInput', '12-04-B')
    pg.press('#placeInput', 'Enter')
    check('zapis w stanie', pg.evaluate(STORE + '.lastPlace') == '12-04-B' and pg.is_enabled('#placeClearBtn'))
    pg.click('#pickPlusBtn'); pg.click('#toastActionBtn')  # Cofnij +1
    check('Cofnij +1 nie rusza miejsca', pg.input_value('#placeInput') == '12-04-B' and pg.evaluate(STORE + '.lastPlace') == '12-04-B')
    pg.screenshot(path='bp_pl.png')
    pg.reload(); pg.wait_for_timeout(200)
    check('po przeładowaniu zostaje', pg.input_value('#placeInput') == '12-04-B')
    pg.fill('#placeInput', '  A-7  '); pg.locator('#placeInput').blur()
    check('przycina spacje', pg.evaluate(STORE + '.lastPlace') == 'A-7', pg.evaluate(STORE + '.lastPlace'))
    pg.click('#placeClearBtn')
    check('jeden przycisk czyści', pg.input_value('#placeInput') == '' and pg.evaluate(STORE + '.lastPlace') == '' and pg.is_disabled('#placeClearBtn'))
    check('toast z Cofnij', 'Wyczyszczono miejsce' in pg.inner_text('#toastText') and pg.is_visible('#toastActionBtn'))
    pg.click('#toastActionBtn')
    check('Cofnij przywraca miejsce', pg.input_value('#placeInput') == 'A-7' and pg.evaluate(STORE + '.lastPlace') == 'A-7')
    pg.fill('#placeInput', 'x' * 80)
    check('limit 60 znaków', len(pg.input_value('#placeInput')) == 60)
    pg.fill('#placeInput', '12-04-B'); pg.locator('#placeInput').blur()
    pg.click('#settingsToggleBtn')
    # reset zmiany nie kasuje miejsca
    pg.click('#resetShiftBtn'); pg.click('#resetConfirmBtn')
    check('reset zmiany nie kasuje miejsca', pg.input_value('#placeInput') == '12-04-B')
    check('pole ma ≥16px (iOS bez zoomu)', pg.evaluate("parseFloat(getComputedStyle(document.getElementById('placeInput')).fontSize)") >= 16)

    # --- ukraiński ---
    pg.click('#langToggleBtn')
    lab = pg.text_content('label[for=placeInput]')
    check('etykieta po ukraińsku', 'Останнє місце' in lab and 'далі норма не діє' in lab, lab)
    check('placeholder po ukraińsku', pg.get_attribute('#placeInput', 'placeholder') == 'напр. 12-04-B')
    check('przycisk po ukraińsku', 'Очистити' in pg.inner_text('#placeClearBtn'))
    check('ustawienie po ukraińsku', 'Звук «пік» при +1' in pg.inner_text('#tapSoundToggleBtn'))
    pg.click('#settingsToggleBtn')
    pg.screenshot(path='bp_uk.png')
    pg.click('#settingsToggleBtn'); pg.click('#langToggleBtn')
    check('powrót: placeholder po polsku', pg.get_attribute('#placeInput', 'placeholder') == 'np. 12-04-B')
    check('brak błędów JS', not errs, errs)
    b.close()

print('\nWSZYSTKO OK' if ok else '\nSĄ BŁĘDY')
sys.exit(0 if ok else 1)
