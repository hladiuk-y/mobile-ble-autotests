"""Геозони — GEO-01, GEO-02.

Передумова (акаунт QA): браслет "Test" призначено на зони
  "Test 1" (Safe, 300 м, Reheneratorna St 4) і "Panic" (Panic, 100 м, Berezniakivska St 2).
Координати центрів зон — оцінені по карті апки, з запасом всередині радіуса.
"""
import pytest

from lib import texts

pytestmark = [pytest.mark.location, pytest.mark.usefixtures("clean_alarms", "home")]

OUTSIDE = (50.44226, 30.62928)    # ~0.8 км від обох зон
SAFE = (50.43552, 30.61863)       # центр "Test 1"
PANIC = (50.43940, 30.61632)      # центр "Panic"


def _go(sim, point):
    sim.walk_route_latlng([point])
    sim.send_status_now()


@pytest.fixture
def outside(sim):
    _go(sim, OUTSIDE)


def test_GEO01_safe_zone_entry(sim, app, outside):
    _go(sim, SAFE)
    app.go_home()
    assert app.fresh_event_on_home(texts.EVENT_ZONE_ENTERED, timeout=90)
    assert app.fresh_notification(texts.NOTIF_SAFE_ENTERED, timeout=60)


def test_GEO01_safe_zone_exit(sim, app):
    _go(sim, SAFE)
    _go(sim, OUTSIDE)
    app.go_home()
    assert app.fresh_event_on_home(texts.EVENT_ZONE_LEFT, timeout=90)
    assert app.fresh_notification(texts.NOTIF_SAFE_LEFT, timeout=60)


def test_GEO02_panic_zone_entry_registered(sim, app, outside):
    _go(sim, PANIC)
    app.go_home()
    assert app.fresh_event_on_home(texts.EVENT_ZONE_ENTERED, timeout=90)


def test_GEO02_panic_zone_entry_alerts(sim, app, outside):
    _go(sim, PANIC)
    assert app.fresh_notification(texts.NOTIF_PANIC_ENTERED, timeout=90)
