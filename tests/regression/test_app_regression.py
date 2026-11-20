"""Регресія всієї апки (UI, без реєстрації/логіну/оплат/надсилання інвайтів).
Запуск: ./run.sh tests/regression -m regression
Шторки (bottom sheet) у RN-апці не віддають текстів в accessibility — там тапаємо за координатами
(частки екрана 430x932) і перевіряємо, куди привела дія.
"""
import time

import pytest

from lib.config import GUARDIAN_NAME

pytestmark = [pytest.mark.regression, pytest.mark.usefixtures("home")]


def _type_focused(app, text):
    app.driver.execute_script("mobile: keys", {"keys": list(text)})


def _tap_ratio(app, fx, fy):
    app.tap_ratio(fx, fy)
    time.sleep(1)


def _open_profile_menu(app):
    app.go_home()
    app.tap("AU")
    app.should_see("Profile & Account", timeout=10)


# ---------- запуск, сесія, таби ----------
def test_REG_session_survives_relaunch(app):
    app.driver.terminate_app(app.env["IOS_BUNDLE_ID"])
    time.sleep(2)
    app.driver.activate_app(app.env["IOS_BUNDLE_ID"])
    app.should_see("Home", timeout=40)
    app.should_not_see("Log in", timeout=3)


@pytest.mark.parametrize("tab,expect", [
    ("Chat", "Chats"), ("Devices", "Add new device"), ("Activity", "Activity for:"), ("More", "Zones")])
def test_REG_bottom_tabs_open(app, tab, expect):
    app.tap(tab)
    app.should_see(expect, timeout=15)


def test_REG_home_map_controls(app):
    app.tap("Hide zones")
    app.should_see("Show zones", timeout=8)
    app.tap("Show zones")
    app.should_see("Hide zones", timeout=8)


# ---------- профіль і налаштування ----------
def test_REG_profile_account_screen(app):
    _open_profile_menu(app)
    app.tap("Profile & Account")
    for t in ("Profile Information", "Email", "Language & Region", "Change Password", "Log out"):
        app.should_see(t, timeout=10)
    app.swipe_up(); app.swipe_up()
    for t in ("Two-Factor Authentication", "Delete Account"):
        app.should_see(t, timeout=10)


def test_REG_notification_preferences(app):
    _open_profile_menu(app)
    app.tap("Notifications & Preferences")
    for t in ("Disable Microphone", "All notifications", "No movement", "Fall Detection", "Tamper Alerts",
              "Battery Warnings", "Geofence Alerts", "Emergency Audio Detection", "Enable Silent Hours"):
        app.should_see(t, timeout=10)


def test_REG_help_center(app):
    _open_profile_menu(app)
    app.tap("Help Center")
    for t in ("FAQ", "Troubleshooting"):
        app.should_see(t, timeout=10)
    app.swipe_up(); app.swipe_up()
    for t in ("Contact Us", "Email Support"):
        app.should_see(t, timeout=10)


def test_REG_help_center_search(app):
    _open_profile_menu(app)
    app.tap("Help Center")
    app.tap("Search here")
    _type_focused(app, "subscription")
    time.sleep(2)
    app.should_see("Canceling my subscription", timeout=10)
    app.should_not_see("Device no pairing", timeout=3)


@pytest.mark.parametrize("item,expect", [
    ("Data Sharing Permissions", "Location Tracking"),
    ("Kids Policy Compliance", "COPPA Compliance"),
    ("Data Access Reports", "Choose format"),
    ("Download my data", "Request Data Report"),
])
def test_REG_privacy_pages_open_and_back(app, item, expect):
    _open_profile_menu(app)
    app.tap("Privacy & Data Security")
    app.tap(item)
    app.should_see(expect, timeout=10)
    app.tap("Back")
    app.should_see("Privacy & Data Security", timeout=10)    # Back не закриває апку


def test_REG_data_retention_has_own_content(app):
    """Data Retention Controls не має дублювати сторінку Kids Policy Compliance."""
    _open_profile_menu(app)
    app.tap("Privacy & Data Security")
    app.tap("Data Retention Controls")
    app.should_see("Data Retention Controls", timeout=10)
    app.should_not_see("COPPA Compliance", timeout=3)


# ---------- підписка ----------
def test_REG_subscription_screen(app):
    _open_profile_menu(app)
    app.should_see("Basic", timeout=10)
    app.tap("Subscription & Payments")
    for t in ("Your Subscription", "Basic", "Active", "Up to 2 Devices", "3 Safe / Panic zones",
              "Next billing:", "Manage Subscription", "Cancel Subscription", "Change plan"):
        app.should_see(t, timeout=10)


def test_REG_change_plan_screen(app):
    _open_profile_menu(app)
    app.tap("Subscription & Payments")
    app.tap("Change plan")
    for t in ("Choose Your Plan", "Monthly", "Save 15%", "Upgrade to Premium", "Compare Plans"):
        app.should_see(t, timeout=10)
    app.tap("Back")
    app.should_see("Your Subscription", timeout=10)


def test_REG_subscription_currency_consistent(app):
    """Ціна Basic на екрані підписки і в Choose Your Plan — в одній валюті."""
    import re
    _open_profile_menu(app)
    app.tap("Subscription & Payments")
    sub = " ".join(app.visible_texts())
    app.tap("Change plan")
    time.sleep(2)
    plan = app.driver.page_source
    cur = lambda s: set(re.findall(r"[$€₴₪£]", s))
    assert cur(sub) and cur(plan), f"Не знайшла ціни: {cur(sub)} / {cur(plan)}"
    assert cur(sub) == cur(plan), f"Валюти різняться: підписка {cur(sub)}, Choose Your Plan {cur(plan)}"


# ---------- зони ----------
ZONE_NAME = "AT zone"


def _zones(app):
    app.go_home()
    app.tap("More")
    app.tap("Zones")
    app.tap("All zones")
    time.sleep(1)


def _delete_zone_if_exists(app, name):
    _zones(app)
    if app._any_displayed(name):
        app.tap(name)
        app.tap("Delete zone")
        app.should_see("Bottom sheet backdrop", timeout=10)   # «Remove this zone?»
        _tap_ratio(app, 0.5, 0.94)                           # Remove
        time.sleep(3)
        _zones(app)


def test_REG_zone_create_and_delete(app):
    _delete_zone_if_exists(app, ZONE_NAME)
    app.tap("Create new zone")
    if app._any_displayed("Start by searching"):
        _tap_ratio(app, 0.5, 0.715)                     # кнопка Add Zone на інтро-екрані
    app.tap("Search here")
    _type_focused(app, "Khreshchatyk 22 Kyiv")
    app.tap("Khreschatyk Street, 22", timeout=15)
    time.sleep(3)
    _tap_ratio(app, 0.5, 0.52)                          # шпилька в центрі -> шторка New zone
    _tap_ratio(app, 0.5, 0.554)                         # поле Zone's name
    _type_focused(app, ZONE_NAME)
    _tap_ratio(app, 0.5, 0.43)                          # сховати клавіатуру (тап по заголовку)
    _tap_ratio(app, 0.328, 0.75)                        # радіус 100
    _tap_ratio(app, 0.5, 0.882)                         # Create zone
    time.sleep(4)
    _zones(app)
    app.should_see(ZONE_NAME, timeout=15)
    _delete_zone_if_exists(app, ZONE_NAME)
    app.should_not_see(ZONE_NAME, timeout=10)


def test_REG_zone_filters(app):
    _zones(app)
    app.tap("Safe"); time.sleep(1)
    app.should_see("Test 1", timeout=8)
    app.should_not_see("Panic Radius", timeout=3)
    app.tap("Panic"); time.sleep(1)
    app.should_see("Panic Radius", timeout=8)
    app.should_not_see("Test 1 Radius", timeout=3)


def test_REG_zone_details_open(app):
    _zones(app)
    app.tap("Test 1 Radius 300m")
    for t in ("Radius 300m", "Assigned Devices", "Delete zone", "Edit"):
        app.should_see(t, timeout=10)


def test_REG_add_zone_intro_text_not_first(app):
    """На акаунті вже є зони — інтро не має казати «your first zone»."""
    _zones(app)
    app.tap("Create new zone")
    time.sleep(3)
    src = app.driver.page_source
    assert "your first zone" not in src, "Інтро Add Zone пише «your first zone», хоча зони вже є"


# ---------- гардіани ----------
def test_REG_guardians_list(app):
    app.tap("More")
    app.tap("Guardians")
    app.should_see(GUARDIAN_NAME, timeout=10)
    app.should_see("Invite guardian", timeout=10)


def test_REG_invite_invalid_email_not_sent(app):
    app.tap("More")
    app.tap("Guardians")
    app.tap("Invite guardian")
    app.should_see("Bottom sheet backdrop", timeout=10)
    _tap_ratio(app, 0.5, 0.689)                         # Email or phone
    _type_focused(app, "abc")
    _tap_ratio(app, 0.5, 0.56)                          # сховати клавіатуру
    _tap_ratio(app, 0.5, 0.892)                         # Send invite
    time.sleep(2)
    app.should_see("Bottom sheet backdrop", timeout=5)  # шторка лишилась — інвайт не пішов
    _tap_ratio(app, 0.905, 0.602)                       # ✕


# ---------- чат ----------
def test_REG_chat_empty_states(app):
    app.tap("Chat")
    app.tap("Chats")
    app.should_see("New chat", timeout=10)
    app.tap("Groups")
    app.should_see("Create a group", timeout=10)


def test_REG_create_group_screen(app):
    app.tap("Chat")
    app.tap("Groups")
    app.tap("Create a group")
    for t in ("Choose who this group is based on", "T Test", "No Guardians"):
        app.should_see(t, timeout=10)


# ---------- activity ----------
@pytest.mark.parametrize("tab", ["Feed", "Map", "Report"])
def test_REG_activity_tabs(app, tab):
    app.tap("Activity")
    app.tap(tab)
    app.should_see("Activity for:", timeout=15)
    app.should_see("Home", timeout=5)                  # таб-бар не зникає


def test_REG_activity_filter_sheet(app):
    app.tap("Activity")
    app.tap("Map")
    if app._any_displayed("Adjust filter"):
        app.tap("Adjust filter")
        app.should_see("Bottom sheet backdrop", timeout=10)
        app.tap("Bottom sheet backdrop")
