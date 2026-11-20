"""Safety & Sensor Alerts — вкладка «З браслетом» (SAF-*)."""
import pytest

from lib import texts

pytestmark = [pytest.mark.safety, pytest.mark.usefixtures("clean_alarms", "home")]


def test_SAF01_sos_opens_alert_screen(sim, app):
    """SOS -> повноекранний SOS ALERT: причина, дитина, заряд як у браслета, SOS audio."""
    status = sim.send_status_now()
    sim.sos()
    assert sim.wait_mode("ALERT") == "ALERT", f"Браслет не в режимі ALERT: {sim.mode()}"
    app.should_see(texts.ALERT_SOS_TITLE, timeout=60)
    app.should_see(texts.ALERT_SOS_REASON)
    app.should_see(texts.DEVICE_NAME)
    app.should_see(f"{int(status['battery'])}%")


def test_AUD01_sos_audio_clip_available(sim, app):
    """Після SOS браслет шле 5-секундний аудіокліп -> на SOS ALERT з'являється SOS audio
    і приходить нотифікація 'SOS audio recording is now available'."""
    sim.sos()
    app.should_see(texts.ALERT_SOS_TITLE, timeout=60)
    app.should_see(texts.ALERT_SOS_AUDIO, timeout=300)   # кліп доходить до ~3-5 хв
    app.tap(texts.BACK)
    assert app.fresh_notification(texts.NOTIF_SOS_AUDIO, timeout=60)


def test_SAF01_sos_event_and_notification(sim, app):
    sim.sos()
    app.should_see(texts.ALERT_SOS_TITLE, timeout=60)
    app.tap(texts.BACK)
    assert app.fresh_event_on_home(texts.EVENT_SOS)
    assert app.fresh_notification(texts.NOTIF_SOS)


def test_SAF02_fall_detection_event(sim, app):
    sim.press("Fall / impact")
    assert sim.wait_mode("ALERT") == "ALERT"
    assert app.fresh_event_on_home(texts.EVENT_FALL)


def test_SAF02_fall_notification(sim, app):
    sim.press("Fall / impact")
    assert app.fresh_notification(texts.NOTIF_FALL, timeout=45)


def test_SAF03_strap_break_tamper_alert(sim, app):
    sim.press("Strap break")
    assert sim.wait_mode("ALERT") == "ALERT"
    assert app.fresh_event_on_home(texts.EVENT_TAMPER)


def test_SAF03_tamper_notification(sim, app):
    sim.press("Strap break")
    assert app.fresh_notification(texts.NOTIF_TAMPER, timeout=45)


@pytest.mark.parametrize("percent, notif", [(9, "Low battery"), (4, "Battery critical")])
def test_SAF04_battery_low_notification(sim, app, percent, notif):
    sim.set_battery(percent)
    sim.send_status_now()
    app.should_see(f"{percent}%", timeout=60)
    try:
        assert app.fresh_notification(notif, timeout=90)
    finally:
        sim.set_battery(80)
        sim.send_status_now()


def test_SAF05_no_movement_event_and_notification(sim, app):
    sim.press("No movement")
    assert sim.wait_mode("ALERT") == "ALERT"
    assert app.fresh_event_on_home(texts.EVENT_NO_MOVEMENT)
    assert app.fresh_notification(texts.NOTIF_NO_MOVEMENT)


def test_DEV03_keyword_detected(sim, app):
    """Keyword 'help' -> шторка Threat Detected + подія Audio Keyword Detected + нотифікація."""
    sim.detect_keyword()
    assert app.fresh_event_on_home(texts.EVENT_KEYWORD)
    assert app.fresh_notification(texts.NOTIF_THREAT)
