"""Кілька браслетів на акаунті — MUL-01.

Передумова: на акаунті QA два пристрої — "Test" (SIM_DEVICE, симулятор) і "Mock" (мок MOCK_DEVICE_1 зі
списку пейрінгу). Мок не керується — перевіряємо список і незалежні налаштування/зони.
"""
import pytest

from lib.config import SIM_DEVICE

pytestmark = [pytest.mark.settings, pytest.mark.usefixtures("home")]


def _device_cards(app):
    return [t for t in app.visible_texts() if t.startswith("Other | name=T Test") or t.startswith("Other | name=M Mock")]


def test_MUL01_both_devices_listed_with_own_zones(app):
    app.tap("Devices")
    app.should_see("Add new device", timeout=15)
    cards = " ".join(_device_cards(app))
    assert "Test 5y" in cards and "1 Safe zone 1 Panic zone" in cards, cards
    assert "Mock 7y" in cards and "0 Safe zones 0 Panic zones" in cards, cards


@pytest.mark.parametrize("card,device_id", [("T Test 5y", SIM_DEVICE), ("M Mock 7y", "mock-")])
def test_MUL01_each_device_has_own_settings(app, card, device_id):
    app.tap("Devices")
    app.tap(card)
    app.should_see("Device settings", timeout=15)
    app.should_see(device_id, timeout=10)
    other = "mock-" if device_id == SIM_DEVICE else SIM_DEVICE
    app.should_not_see(other, timeout=3)
