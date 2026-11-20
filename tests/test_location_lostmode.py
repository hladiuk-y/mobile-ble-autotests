"""Локація і Lost Mode — GPS-01, AUD-03."""
import pytest

from lib import texts

pytestmark = [pytest.mark.location, pytest.mark.usefixtures("clean_alarms", "home")]


def test_GPS01_location_updates_after_route(sim, app):
    """Браслет проходить маршрут -> адреса дитини на SOS ALERT змінюється."""
    sim.walk_route([(0.2, 0.8)])
    sim.sos()
    app.should_see(texts.ALERT_SOS_TITLE, timeout=60)
    before = app.sos_alert_address()
    app.tap(texts.BACK)
    sim.reset_to_normal()

    sim.walk_route([(0.85, 0.2)])
    sim.sos()
    app.should_see(texts.ALERT_SOS_TITLE, timeout=60)
    import time
    deadline = time.time() + 60
    after = app.sos_alert_address()
    while after == before and time.time() < deadline:
        time.sleep(3)
        after = app.sos_alert_address()
    assert after and after != before, f"Адреса не змінилась після переміщення: {before!r}"


def test_AUD03_lost_mode_activates_on_bracelet(sim, app):
    app.open_device_settings("Settings")
    app.lost_mode_toggle()
    app.confirm_lost_mode_sheet()
    sim.send_status_now()                  # браслет отримує команду, коли прокидається
    try:
        assert sim.wait_mode("LOST", timeout=20) == "LOST"
    finally:
        app.go_home()


def test_AUD03_lost_mode_can_be_turned_off(sim, app):
    app.open_device_settings("Settings")
    app.lost_mode_toggle()
    if app._visible("Bottom sheet backdrop"):        # ще не увімкнений — вмикаємо
        app.confirm_lost_mode_sheet()
        sim.send_status_now()
        assert sim.wait_mode("LOST", timeout=20) == "LOST"
        app.lost_mode_toggle()
    assert sim.mode() == "LOST", "Передумова: браслет у Lost mode"
    sim.send_status_now()
    try:
        assert sim.wait_mode("NORMAL", timeout=20) == "NORMAL"
    finally:
        sim.reset_to_normal()
        app.go_home()
