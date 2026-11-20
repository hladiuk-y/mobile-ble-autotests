"""DEV-02: Movement Sensitivity з апки доходить до браслета (останній байт settings-пакета = %)."""
import re
import time

import pytest

pytestmark = [pytest.mark.settings, pytest.mark.usefixtures("home")]


def _set_sensitivity(app, value: int):
    """RN-слайдер 'Value slider' (не XCUIElementTypeSlider): тягнемо повзунок з поточного значення в потрібне."""
    from appium.webdriver.common.appiumby import AppiumBy
    app.open_device_settings("Settings")
    el = app.driver.find_element(AppiumBy.IOS_PREDICATE, "label == 'Value slider'")
    r = el.rect
    cur = int(re.sub(r"\D", "", el.get_attribute("value") or "50") or 50)
    x = lambda v: r["x"] + r["width"] * v / 100
    y = r["y"] + r["height"] / 2
    from selenium.webdriver.common.actions.action_builder import ActionBuilder
    from selenium.webdriver.common.actions.pointer_input import PointerInput
    from selenium.webdriver.common.actions import interaction
    finger = PointerInput(interaction.POINTER_TOUCH, "finger")
    ab = ActionBuilder(app.driver, mouse=finger)
    ab.pointer_action.move_to_location(int(x(cur)), int(y)).pointer_down().pause(0.3)
    for i in range(1, 11):                      # плавно, кроками — RN-слайдер не реагує на «телепорт»
        ab.pointer_action.move_to_location(int(x(cur + (value - cur) * i / 10)), int(y)).pause(0.05)
    ab.pointer_action.pointer_up()
    ab.perform()
    time.sleep(1)
    shown = app.driver.find_element(AppiumBy.IOS_PREDICATE, "label == 'Value slider'").get_attribute("value")
    for _ in range(3):
        app.swipe_up()
    app.tap("Save changes")
    time.sleep(3)
    return shown


def _last_settings_byte(sim, timeout=60):
    deadline = time.time() + timeout
    while time.time() < deadline:
        sim.send_status_now()
        m = re.search(r"settings\s*\n?\s*([0-9a-f]{12})", sim.packets_text())
        if m:
            return int(m.group(1)[-2:], 16)
        time.sleep(3)
    return None


@pytest.mark.parametrize("value", [80, 50])
def test_DEV02_movement_sensitivity_reaches_bracelet(sim, app, value):
    shown = _set_sensitivity(app, value)
    print(f"\nslider shows {shown}")
    got = None
    deadline = time.time() + 90
    while time.time() < deadline:
        got = _last_settings_byte(sim, timeout=10)
        if got is not None and abs(got - value) <= 2:
            break
        time.sleep(5)
    assert got is not None and abs(got - value) <= 2, f"Браслет отримав чутливість {got}%, очікували {value}%"
