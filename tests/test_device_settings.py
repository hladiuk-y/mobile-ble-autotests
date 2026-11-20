"""Device Settings — DEV-*."""
import time

import pytest

pytestmark = [pytest.mark.settings, pytest.mark.usefixtures("home")]


def test_DEV01_device_info_matches_bracelet(sim, app):
    app.open_device_settings()
    app.should_see(sim.device_id())         # Device ID = серійник браслета в симуляторі
    app.should_see("Firmware:")


@pytest.mark.parametrize("period", ["10 min", "30 min"])
def test_DEV04_inactivity_period_saves(app, period):
    app.open_device_settings("Settings")
    app.tap("1h" if period != "1h" else "4h")   # спершу інше значення, щоб вибір точно був зміною
    time.sleep(6)                     # можлива відкладена помилка від першого вибору
    app._accept_system_alert()
    app.tap(period)
    try:
        app.stays_absent("Validation failed", seconds=10)
    finally:
        app.go_home()
