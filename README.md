# Mobile + BLE device autotests

End-to-end автотести мобільної апки, яка працює з BLE-браслетом. Замість реального браслета — десктопний симулятор.

Python + pytest. **Appium** керує апкою на iPhone, **Playwright** керує симулятором браслета (Electron) на маці.

```
pytest
 ├── lib/simulator.py  → Playwright (CDP) → симулятор браслета (SOS, падіння, зрив ремінця, батарея, маршрути, Power off…)
 ├── lib/app.py        → Appium (XCUITest) → апка на iPhone (алерти, нотифікації, статуси, налаштування)
 └── lib/config.py     → ідентифікатори середовища з .env (серійники, BLE-імена, тексти)
```

## Налаштування (один раз)

### 1. Інструменти
```bash
brew install python node
npm install -g appium
appium driver install xcuitest
```
Потрібен також **Xcode** (запусти його один раз і прийми ліцензію).

### 2. iPhone
1. Під'єднай айфон кабелем і натисни **Довіряти цьому комп'ютеру**.
2. **Параметри → Приватність і безпека → Режим розробника → Увімкнути**.
3. UDID: `xcrun xctrace list devices`
4. Bundle ID апки: `xcrun devicectl device info apps --device <UDID>`

### 3. WebDriverAgent
```bash
appium driver run xcuitest open-wda
```
У Xcode: таргет **WebDriverAgentRunner** → **Signing & Capabilities** → **Team**: свій Apple ID, **Bundle Identifier**: наприклад `com.example.WebDriverAgentRunner`.
Після першого запуску: **Параметри → Загальні → VPN і керування пристроями** → довіряти сертифікату розробника.

### 4. Проєкт
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # і заповни .env
```

## Запуск

```bash
./run.sh                 # піднімає Appium, якщо не запущений, і запускає всі тести
./run.sh -m smoke        # чи все підключається
./run.sh -m safety       # SOS, падіння, tamper, батарея
./run.sh -m regression   # UI-регресія всієї апки
./run.sh -k PAIR03       # один тест
```
Симулятор тести запускають самі (з портом налагодження). Скріни падінь — у `screenshots/`.

## Структура

| Папка / файл | Що там |
|---|---|
| `lib/app.py` | обгортка над Appium: тапи, свайпи, пошук тексту, пейрінг, запис екрана |
| `lib/simulator.py` | обгортка над симулятором: живлення, події, батарея, BLE, маршрути на карті |
| `lib/texts.py` | тексти апки, на які спираються перевірки |
| `tests/` | тести з браслетом (safety, health, settings, location, geofence, pairing, multi-device) |
| `tests/regression/` | UI-регресія без браслета (таби, профіль, налаштування, зони, підписка) |
| `tools/remote.py` | «пульт»: виконує команди з `remote/cmd.json` (скрін, тап, pytest) і пише результат у `remote/out.json` |

## Нотатки

- Елементи шукаються за текстом; з `accessibilityIdentifier` було б стабільніше.
- React Native шторки не видно в accessibility — там тапи за координатами/частками екрана.
