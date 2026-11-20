"""Device Health — HLT-*."""
import pytest

from lib import texts

pytestmark = [pytest.mark.health, pytest.mark.usefixtures("home")]


@pytest.mark.parametrize("percent", [35, 80])
def test_HLT01_battery_from_bracelet_shown_in_app(sim, app, percent):
    sim.set_battery(percent)
    sim.send_status_now()
    app.should_see(f"{percent}%", timeout=60)
