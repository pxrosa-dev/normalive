# NormaLive — kontekst dla Claude Code

Telefoniczne narzędzie (jedna strona HTML) do śledzenia normy na zmianie w magazynie:
**Kompletacja** (domyślnie 22 lok./h) i **Transporty** (domyślnie 19 transp./h); normy ustawia się w ustawieniach.
Na żywo: https://pxrosa-dev.github.io/normalive/ (push do `main` publikuje sam). Użytkownik pracuje
głównie na nockach 22:00–06:00, przerwa 30 min. Interfejs po polsku albo po ukraińsku
(przełącznik w ustawieniach), komentarze po polsku.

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
  - `roadmap2.py` — alarm przed końcem przerwy, cel, normy, wykres tempa, statystyki historii, karta zmiany
    (oczekiwane: „WSZYSTKO OK”; zapisuje zrzuty `rm2_*.png` w bieżącym katalogu)
  - `i18n.py` — tryb ukraiński: szuka pozostałych polskich słów (DOM, atrybuty, toasty, karta PNG), powrót na polski
    daje identyczną stronę (oczekiwane: „WSZYSTKO OK”)
  - `beep_place.py` — „pik” przy +1 (przełącznik w ustawieniach) i pole „Ostatnie miejsce” (zapis, czyszczenie, Cofnij, język)
    (oczekiwane: „WSZYSTKO OK”)
  - `verify_model.py` losuje też normy i cel (połowa scenariuszy).
  - Uruchamiaj z katalogu projektu, np. `python3 tests/verify_model.py dist/index.html 200`

## Zasady obliczeń (nie psuć!)

- Długość zmiany przez północ: `(koniec - start) mod 1440`.
- Przerwa **nie liczy się do normy** (domyślnie `deductBreak: true`, cel z 7,5 h).
  Jedno źródło prawdy: `getBreakWindow()`, `getBreakDeductMins()`, `getTotalWorkMins()`,
  `getEffectiveWorkMins(offset)`, `workMinsToClockOffset()`. Z godziną przerwy plan stoi w
  przerwie; bez godziny przerwa jest rozłożona proporcjonalnie. Godzina przerwy poza zmianą = brak godziny.
- Wynik łączny w **godzinach normatywnych**: `lok/PICK_NORM + transp/TRANS_NORM` (normy z `state.pickNorm`,
  `state.transNorm`, ustawiane przez `applyNorms()` — wołaj po każdej podmianie `state`).
  % normy = to / czas pracy całej zmiany. Plan = minuty czystej pracy, które minęły. Bilans = wypracowane − plan.
- **Własny cel** `state.goalPct` (50–200, domyślnie 100), `g = goalFactor()`: mnoży plan — cele funkcji,
  plan %, bilans, „zostało”, wymagane tempo, godzinę celu i rozkład godzinowy. „% normy” i tempo się NIE skalują.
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
- Alarm co 15 s, ostrzeżenie < 1 min. **Alarm 2 min przed końcem przerwy** (`checkBreakEndAlert()` w
  `autoPhaseCheck()`): tylko z godziną przerwy, raz na przerwę (`state.breakAlertKey` = minuta startu przerwy). Tryb „Alarm przy zgaszonym ekranie”: jeden element `<audio>`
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

## Pik przy +1 i „Ostatnie miejsce”

- `tapBeep()` — krótki ton 1760 Hz (Web Audio) po każdym +1 (nie po −1), niezależny od alarmu; `state.tapSoundEnabled`
  (domyślnie włączony, przełącznik „Dźwięk „pik” przy +1”). Na iOS ustawia `audioSession.type = 'playback'` (gra mimo wyciszenia).
- `state.lastPlace` — notatka (max 60 znaków) w karcie `#placeCard` nad Kompletacją; przycisk „✕ Wyczyść” z Cofnij w toaście.
  Oba pola są w `DEVICE_KEYS` (Cofnij, import i reset zmiany ich nie ruszają). `translateStatic()` tłumaczy też `placeholder`.

## Wykresy, statystyki, karta

- Wykres tempa (`renderPaceChart()`, SVG): `paceSeries()` = plan z `getEffectiveWorkMins` × cel vs narastająco
  z `state.events`; pas przerwy; dotknięcie → celownik + dymek (`showPaceTip`). Tabelą tych danych jest rozkład godzinowy.
- Historia: `historyStats()` — średnie 7/30 dni, najlepsza zmiana, przestoje, cel osiągnięty, trend (5 ostatnich vs 5 wcześniejszych);
  słupki ostatnich 14 zmian (zielony = cel osiągnięty, bursztynowy = poniżej). Wpis historii zapisuje też `goal`.
- Karta zmiany: `drawSummaryCard()` → PNG 1080×1350 na canvasie, `shareSummaryCard()` (udostępnianie albo pobranie).

## Język (polski / ukraiński)

- `state.lang` (`'pl' | 'uk'`, w `DEVICE_KEYS` — Cofnij i import go nie zmieniają; nowy stan: `uk`, gdy język telefonu to ukraiński).
- Słownik `UK = { 'tekst polski': 'український' }` — klucz to polski tekst (ze `{zmiennymi}`).
  **Każdy nowy tekst widoczny dla użytkownika:** w JS przez `T('…', { zmienne })` (odmiana: `TP(n, 'zmiana|zmiany|zmian')`),
  w statycznym HTML wystarczy dopisać tłumaczenie do `UK` (klucz = przycięty tekst węzła / `title` / `aria-label`).
  `translateStatic()` zapamiętuje polski oryginał w węźle, więc powrót na polski działa bez przeładowania.
- Nie nazywaj zmiennych lokalnych `T` (przesłania funkcję tłumaczeń). Po zmianach tekstów uruchom `tests/i18n.py`.
- Ukraińska terminologia: Комплектація / Транспортування, лок. / трансп. / тр., odbicie = скан, przestój = простій,
  год / хв, pp = в. п., zwracanie się na „ти” (jak polskie „ty”).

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

Zrobione: hosting + PWA, kopia zapasowa, Cofnij, korekta godziny przełączenia funkcji, alarm przed końcem
przerwy, wykres tempa, statystyki historii, własny cel, konfigurowalne normy, karta podsumowania.

1. Dodatkowe funkcje (trzecia i kolejne, z własną nazwą i normą) — wymaga uogólnienia kart, `segments`,
   liczników i obliczeń z `pick`/`trans` na listę funkcji.

Po każdej zmianie w obliczeniach: przebuduj i uruchom `tests/verify_model.py` (zaktualizuj model, jeśli zmieniasz zasady celowo).
