"""Історія локації — GPS-02 (Activity -> Map / Report)."""
import pytest

pytestmark = [pytest.mark.location, pytest.mark.usefixtures("clean_alarms", "home")]

ROUTE = [(50.4410, 30.6260), (50.4400, 30.6230), (50.4390, 30.6200)]
NO_DATA = "No activity data"


@pytest.fixture(scope="module")
def walked(sim):
    sim.walk_route_latlng(ROUTE)
    sim.send_status_now()


@pytest.mark.parametrize("tab", ["Map", "Report"])
def test_GPS02_history_after_route(sim, app, walked, tab):
    """Браслет пройшов маршрут сьогодні -> Activity/<tab> показує дані, а не 'No activity data'."""
    app.tap("Activity")
    app.tap(tab)
    app.should_see("Activity for:", timeout=15)
    app.stays_absent(NO_DATA, 10)
