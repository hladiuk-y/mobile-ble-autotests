"""Пейрінг браслета — PAIR-03.

Передумова: другий браслет симулятора OTHER_DEVICE уже прив'язаний до ІНШОГО акаунта
(в акаунті QA його немає). По BLE він рекламується як OTHER_BLE_NAME (див. .env).
"""
import time

import pytest

from lib.config import NEW_BLE_NAME, NEW_DEVICE, OTHER_BLE_NAME, OTHER_DEVICE

pytestmark = [pytest.mark.settings, pytest.mark.usefixtures("home")]



@pytest.fixture
def other_bracelet(sim):
    sim.power_off()
    sim.power_on(device=OTHER_DEVICE)
    sim.enable_bluetooth()
    yield
    sim.power_off()
    sim.power_on()          # назад на основний пристрій


def test_PAIR03_duplicate_device_error(sim, app, other_bracelet):
    """Пейрінг браслета, прив'язаного до іншого акаунта -> 'Device already paired', OK -> назад до пошуку."""
    app.tap("Devices")
    app.tap("Add new device")
    app.tap("Start Pairing")
    # список знайдених пристроїв перестрибує під час пошуку — тап може влучити в сусідній
    for _ in range(4):
        app.tap_with_scroll(OTHER_BLE_NAME, timeout=60)
        for _ in range(30):
            if app._any_displayed("Device already paired") or app._any_displayed("BLE DEVICE ID READ ERROR"):
                break
            time.sleep(1)
        if app._any_displayed("Device already paired"):
            break
        app.tap("OK")                       # влучили не в той пристрій — пробуємо ще
    app.should_see("Device already paired", timeout=5)
    app.tap("OK")
    app.should_see("Searching", timeout=10)            # не глухий кут — пошук триває
    app.should_not_see("Device already paired", timeout=5)
    w = app.driver.get_window_size()["width"]
    app.driver.execute_script("mobile: tap", {"x": w - 37, "y": 103})   # ✕ закрити пошук
    app.should_see("Add new device", timeout=10)


PAIRING_TIMEOUT = 60              # за скільки пейрінг має або завершитись, або показати помилку


@pytest.fixture
def new_bracelet(sim):
    sim.power_off()
    sim.power_on(device=NEW_DEVICE)
    sim.enable_bluetooth()
    yield
    sim.power_off()
    sim.power_on()


def test_PAIR01_pairing_finishes_or_fails_in_time(sim, app, new_bracelet):
    """Пейрінг вільного браслета: 'Pairing device' не має крутитись довше PAIRING_TIMEOUT."""
    app.tap("Devices")
    app.tap("Add new device")
    app.tap("Start Pairing")
    app.tap_with_scroll(NEW_BLE_NAME, timeout=90)
    start = time.time()
    outcome = None
    while time.time() - start < 300:
        for text in ("Device paired successfully", "Device already paired",
                     "BLE DEVICE ID READ ERROR", "Couldn't connect"):
            if app._any_displayed(text):
                outcome = text
                break
        if outcome:
            break
        time.sleep(2)
    spent = round(time.time() - start)
    ble_log = sim.page.evaluate(
        "() => document.body.innerText.split('\\n').filter(l => /BLE|pair/i.test(l)).slice(0, 6).join(' | ')")
    print(f"\nPAIRING RESULT: {outcome!r} after {spent}s; bracelet log: {ble_log}")
    app.screenshot(f"pairing_{outcome or 'spinning'}_{spent}s")
    assert outcome, f"'Pairing device' крутиться {spent} с без результату"
    assert spent <= PAIRING_TIMEOUT, f"Пейрінг тривав {spent} с, результат: {outcome}"
    assert outcome == "Device paired successfully", f"Замість пейрінгу: {outcome}"
