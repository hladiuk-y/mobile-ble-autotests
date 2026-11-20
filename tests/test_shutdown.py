"""Запит на вимкнення браслета (кнопка живлення на браслеті) — гардіан вирішує в апці."""
import pytest

pytestmark = [pytest.mark.health, pytest.mark.usefixtures("home")]

KEEP_ON = (0.5, 0.80)          # кнопки шторки "Shutdown request" (текст недоступний)
ALLOW_SHUTDOWN = (0.5, 0.867)


def _open_shutdown_request(sim, app):
    sim.reset_to_normal()      # прапорець shutdown лишається в статусі після попереднього запиту — скидаємо
    sim.send_status_now()
    sim.request_shutdown()
    sim.send_status_now()
    assert app.fresh_notification("Shutdown request", timeout=60)
    app.open_notifications()
    app.tap("Review request")
    app.should_see("Bottom sheet backdrop", timeout=10)


def test_SHD01_keep_on_rejects_shutdown(sim, app):
    _open_shutdown_request(sim, app)
    app.tap_ratio(*KEEP_ON)
    sim.send_status_now()
    assert sim.wait_packet("SHUTDOWN_REJECT")
    assert sim.is_on()


def test_SHD02_allow_shutdown_turns_bracelet_off(sim, app):
    import time
    _open_shutdown_request(sim, app)
    app.tap_ratio(*ALLOW_SHUTDOWN)
    try:
        try:
            sim.send_status_now()        # будимо браслет, щоб він забрав команду
        except TimeoutError:
            pass                         # браслет міг вимкнутись ще до статусу — це ок
        deadline = time.time() + 30
        while sim.is_on() and time.time() < deadline:
            time.sleep(1)
        assert not sim.is_on(), "Браслет не вимкнувся після Allow Shutdown"
    finally:
        sim.power_on()
