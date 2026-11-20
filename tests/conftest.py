import os

import pytest
from dotenv import dotenv_values

from lib.app import MobileApp
from lib.simulator import BraceletSimulator

ENV = {**dotenv_values(os.path.join(os.path.dirname(__file__), "..", ".env")), **os.environ}


@pytest.fixture(scope="session")
def sim():
    s = BraceletSimulator(ENV["SIM_APP_PATH"], int(ENV.get("SIM_DEBUG_PORT", 9222)),
                          ENV.get("SIM_DEVICE", "DEV-SIM-1")).start()
    s.set_speed("x30")          # прискорюємо час, щоб не чекати по 5 хв
    yield s
    s.set_speed("x1")
    s.stop()


@pytest.fixture(scope="session")
def app():
    a = MobileApp(ENV.get("PLATFORM", "ios"), ENV).start()
    yield a
    a.stop()


@pytest.fixture
def clean_alarms(sim):
    """Перед і після тесту браслет у нормальному стані."""
    sim.reset_to_normal()
    yield
    sim.reset_to_normal()


@pytest.fixture
def home(app):
    """Кожен тест апки починається з Home без відкритих алертів і закриває їх після себе."""
    app.go_home()
    yield app
    app.dismiss_alerts()
