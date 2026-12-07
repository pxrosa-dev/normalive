# NormaLive — kontekst dla Claude Code

Telefoniczne narzędzie (jedna strona HTML) do śledzenia normy na zmianie w magazynie:
**Kompletacja** (norma 22 lok./h) i **Transporty** (norma 19 transp./h). Użytkownik pracuje
głównie na nockach 22:00–06:00, przerwa 30 min. Interfejs i komentarze po polsku.

## Struktura

- `src/index.html` — **edytuj tylko ten plik.** Cały HTML + CSS + JS w jednym pliku.
  Zawiera znacznik `/*TAILWIND_INLINE*/`, w który build wkleja CSS.
- `src/manifest.webmanifest`, `src/sw.js` — PWA. Build kopiuje je do `dist/`, w `sw.js` podmienia
  `__VERSION__` na skrót zawartości (nowy build = nowy cache = aktualizacja u użytkownika).
- `scripts/icons.js` — generuje `dist/icons/*.png` (gradient + błyskawica, czysty Node, bez bibliotek).
- `dist/` — wynik builda (cały folder to strona do hostowania). Nie edytuj ręcznie.
- `npm install && npm run build` — Tailwind v3 CLI skanuje `src/index.html` i wkleja CSS.
  `npm run serve` — `dist/` na http://localhost:8080 (service worker działa tylko na https/localhost).
  Klasy Tailwinda muszą występować w źródle jako pełne napisy (także te ustawiane z JS),
  inaczej nie trafią do CSS. Po dodaniu nowych klas zawsze przebuduj.
- `tests/` — testy Playwright (Python, Chromium): `pip install playwright && playwright install chromium`
  - `verify_model.py dist/index.html [N]` — niezależny model obliczeń vs strona na N losowych scenariuszach (oczekiwane: wszystkie zgodne; pojedyncza różnica w 1. miejscu po przecinku tempa to zaokrąglenie toFixed vs Python — OK)
  - `switch_scenario.py`, `forecast.py`, `iphone_layout.py` — scenariusz zmiany funkcji, prognoza godziny 100%, układ na iPhonie 13
  - `new_features.py` — Cofnij, korekta odcinków, eksport/import, PWA offline (oczekiwane: „WSZYSTKO OK”)
  - Uruchamiaj z katalogu projektu, np. `python3 tests/verify_model.py dist/index.html 200`

## Zasady obliczeń (nie psuć!)

- Długość zmiany przez północ: `(koniec - start) mod 1440`.
- Przerwa **nie liczy się do normy** (domyślnie `deductBreak: true`, cel z 7,5 h).
  Jedno źródło prawdy: `getBreakWindow()`, `getBreakDeductMins()`, `getTotalWorkMins()`,
  `getEffectiveWorkMins(offset)`, `workMinsToClockOffset()`. Z godziną przerwy plan stoi w
  przerwie; bez godziny przerwa jest rozłożona proporcjonalnie. Godzina przerwy poza zmianą = brak godziny.
- Wynik łączny w **godzinach normatywnych**: `lok/22 + transp/19`. % normy = to / czas pracy całej zmiany.
  Plan = minuty czystej pracy, które minęły. Bilans = wypracowane − plan.
- **Funkcje i odcinki:** `state.activeFn` + `state.segments [{fn, o}]` (o = minuta od startu zmiany, pełna minuta).
  Cel funkcji = minuty pracy w jej odcinkach × norma; plan zakłada, że aktywna funkcja trwa do końca zmiany.
  Tempo funkcji = sztuki / czas w tej funkcji. Nadwyżka/strata przechodzi między funkcjami.
  +1 na nieaktywnej funkcji automatycznie ją przełącza.
- Zaokrąglenia: **cele i „zostało” — w górę** (`Math.ceil(x - 1e-9)`), **procenty wykonania — w dół**
  (`Math.floor(x + 1e-9)`), żeby osiągnięcie celu zawsze oznaczało prawdziwe 100%.

## Liczniki odbić (5:00 → przestój)

- Oparte na znacznikach czasu (`lastResetAt`), więc liczą się przy zgaszonym ekranie.
- `hold`: `null` (chodzi) | `idle` | `manual` | `break` | `off` | `inactive` (druga funkcja).
  `autoPhaseCheck()` pauzuje w przerwie / poza zmianą i nadrabia przerwę, jeśli ekran był zgaszony.
- Przestoje: `idleCount`, `idleSec` na licznik; `settleIdle(t, untilMs)`.
- Alarm co 15 s, ostrzeżenie < 1 min. Tryb „Alarm przy zgaszonym ekranie”: jeden element `<audio>`
  gra niesłyszalną pętlę (30 Hz) i podmienia źródło na alarm — tak działa na iOS przy blokadzie.
  Na iOS dźwięk zawsze idzie przez `<audio>` (gra mimo przełącznika wyciszenia). Wake Lock opcjonalny.

## iPhone / mobile

- Pola formularzy ≥ 16px (inaczej iOS zoomuje), `touch-action: manipulation`, safe-area (notch, pasek home),
  brak `background-attachment: fixed`, wibracje ukryte na iOS.
- **iPhone nie uruchomi pliku z aplikacji Pliki** — strona musi być hostowana (GitHub Pages, niżej).
- Stan: `localStorage` klucz `normalive_dual_v1`. `loadState()` → `normalizeState()` (też dla importu):
  migracje przez `cfgVersion` (obecnie 3) i sanityzacja pól. Service worker rejestrowany tylko na http(s).

## Hosting (GitHub Pages) i PWA

- `.github/workflows/pages.yml` buduje i publikuje `dist/` przy pushu do `main`
  (jednorazowo: repo → Settings → Pages → Source: „GitHub Actions”). Ścieżki są względne (działa pod `/<repo>/`).
- Service worker: cache-first (działa bez zasięgu), czcionki Google cache'owane osobno; po nowym buildzie
  toast „Dostępna nowa wersja → Odśwież”. Strona prosi o `navigator.storage.persist()`.

## Cofnij, kopia, odcinki

- **Cofnij**: `offerUndo(text, snapshot())` po akcji → toast z przyciskiem na 6 s; `doUndo()` przywraca
  migawkę stanu poza `DEVICE_KEYS` (dźwięk, tło, ekran, symulacja, data kopii). Obejmuje +1, −1, przełączenie
  funkcji, reset licznika 5:00, reset zmiany, import, korektę/usunięcie odcinka. Każdy inny toast kasuje migawkę.
- **Kopia**: `exportBackup()` → `{app:'normalive', format:1, exportedAt, state}`; na iOS arkusz udostępniania.
  `importBackupText()` normalizuje stan, zachowuje ustawienia urządzenia, liczniki odbić startują od nowa.
- **Odcinki**: stuknięcie w opis odcinków pod przełącznikiem otwiera `#segEditor`. `setSegmentClock()` waliduje
  (po poprzednim, przed następnym, w zmianie, nie później niż teraz); `deleteSegment()` łączy sąsiednie
  odcinki, a usunięcie ostatniego przełącza funkcję (`applyActiveFn()`).

## Roadmapa (do zrobienia, w kolejności)

Zrobione: hosting + PWA, kopia zapasowa, Cofnij, korekta godziny przełączenia funkcji.

1. Alarm 2 min przed końcem przerwy.
2. Wykres tempa w trakcie zmiany (rzeczywiste vs plan) z `state.events`.
3. Statystyki z historii zmian: średnia tydzień/miesiąc, najlepsza zmiana, przestoje, trend.
4. Własny cel (np. 110%).
5. Konfigurowalne normy i dodatkowe funkcje (teraz `PICK_NORM=22`, `TRANS_NORM=19` na sztywno).
6. Karta podsumowania zmiany jako obrazek do udostępnienia.

Po każdej zmianie w obliczeniach: przebuduj i uruchom `tests/verify_model.py` (zaktualizuj model, jeśli zmieniasz zasady celowo).
