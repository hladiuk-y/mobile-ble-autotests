"""Почни з цього файлу: pytest -m smoke"""
import pytest

from lib import texts


@pytest.mark.smoke
def test_simulator_connects(sim):
    status = sim.send_status_now()
    assert "battery" in status, f"Не вдалося прочитати статус бекенду: {status}"


@pytest.mark.smoke
def test_app_launches(app):
    app.tap(texts.TAB_DEVICES)
    app.should_see(texts.DEVICE_NAME)
