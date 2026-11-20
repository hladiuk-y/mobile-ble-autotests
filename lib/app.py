"""Керування мобільною апкою на телефоні через Appium (iOS або Android)."""
import time

from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions
from appium.webdriver.common.appiumby import AppiumBy


from lib.config import KEYBOARD_DISMISS_TEXT


class MobileApp:
    def __init__(self, platform: str, env: dict):
        self.platform = platform.lower()
        self.env = env
        self.driver = None

    def start(self):
        if self.platform == "ios":
            opts = XCUITestOptions()
            opts.udid = self.env["IOS_UDID"]
            opts.bundle_id = self.env["IOS_BUNDLE_ID"]
            opts.set_capability("appium:xcodeOrgId", self.env["IOS_TEAM_ID"])
            opts.set_capability("appium:xcodeSigningId", "Apple Development")
            opts.set_capability("appium:updatedWDABundleId",
                                self.env.get("IOS_WDA_BUNDLE_ID", "com.example.WebDriverAgentRunner"))
            opts.auto_accept_alerts = False
            opts.set_capability("appium:usePreinstalledWDA", False)
            opts.set_capability("appium:showXcodeLog", True)
            # свіжий WebDriverAgent на кожен запуск: інакше iOS дає "Code=41 Not authorized"
            opts.set_capability("appium:useNewWDA", True)
            opts.set_capability("appium:allowProvisioningDeviceRegistration", True)
        else:
            opts = UiAutomator2Options()
            opts.udid = self.env["ANDROID_UDID"]
            opts.app_package = self.env["ANDROID_PACKAGE"]
            opts.set_capability("appium:appActivity", self.env.get("ANDROID_ACTIVITY", ""))
        opts.no_reset = True              # не скидати логін між тестами
        opts.new_command_timeout = 3600   # година без команд — потім Appium закриє сесію
        self.driver = webdriver.Remote(self.env["APPIUM_URL"], options=opts)
        return self

    def stop(self):
        if self.driver:
            self.driver.quit()

    # ---------- пошук ----------
    def _find_by_text(self, text: str):
        """Спершу точний збіг, потім 'містить'. Для 'містить' — найглибші елементи
        (у React Native батьківські контейнери містять текст усіх дітей)."""
        t = text.replace("'", "\\'")
        if self.platform == "ios":
            exact = self.driver.find_elements(
                AppiumBy.IOS_PREDICATE, f"label == '{t}' OR name == '{t}'")
            if exact:
                return list(reversed(exact))
            found = self.driver.find_elements(
                AppiumBy.IOS_PREDICATE, f"label CONTAINS[c] '{t}' OR value CONTAINS[c] '{t}'")
            return list(reversed(found))
        return self.driver.find_elements(
            AppiumBy.ANDROID_UIAUTOMATOR, f'new UiSelector().textContains("{text}")'
        )

    def _any_displayed(self, text: str) -> bool:
        from selenium.common.exceptions import StaleElementReferenceException
        try:
            return any(e.is_displayed() for e in self._find_by_text(text))
        except StaleElementReferenceException:
            return False

    def by_id(self, accessibility_id: str):
        return self.driver.find_element(AppiumBy.ACCESSIBILITY_ID, accessibility_id)

    # ---------- перевірки ----------
    def should_see(self, text: str, timeout: int = 30):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self._any_displayed(text):
                return
            time.sleep(1)
        self.screenshot(f"not_found_{text}")
        raise AssertionError(f"В апці не з'явилось «{text}» за {timeout} с")

    def should_not_see(self, text: str, timeout: int = 30):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if not self._any_displayed(text):
                return
            time.sleep(1)
        self.screenshot(f"still_visible_{text}")
        raise AssertionError(f"«{text}» не зникло з апки за {timeout} с")

    def stays_absent(self, text: str, seconds: int = 10):
        """Перевіряє, що текст НЕ з'являється протягом усього часу (для відкладених помилок)."""
        deadline = time.time() + seconds
        while time.time() < deadline:
            if any(e.is_displayed() for e in self._find_by_text(text)):
                self.screenshot(f"appeared_{text}")
                raise AssertionError(f"З'явилось «{text}»")
            time.sleep(1)

    # ---------- дії ----------
    def tap(self, text: str, timeout: int = 15):
        from selenium.common.exceptions import StaleElementReferenceException
        for attempt in range(3):
            self.should_see(text, timeout)
            try:
                next(e for e in self._find_by_text(text) if e.is_displayed()).click()
                return
            except (StaleElementReferenceException, StopIteration):
                time.sleep(1)        # екран перемалювався — шукаємо елемент заново
        raise AssertionError(f"Не вдалося натиснути «{text}»")

    # ---------- алерти та навігація ----------
    def _visible(self, text: str) -> bool:
        return self._any_displayed(text)

    def dismiss_alerts(self):
        """Закриває повноекранні алерти апки: SOS ALERT (кнопка Back) і шторку
        'Threat Detected !' (хрестик праворуч від заголовка)."""
        for _ in range(4):
            if self._visible("SOS ALERT"):
                self.tap("Back", timeout=5)
            elif self._visible("Bottom sheet backdrop"):
                # шторки алертів (Threat Detected / No Movement Detected …) закриваються
                # тапом по затемненому фону
                self.tap("Bottom sheet backdrop", timeout=5)
            else:
                return
            time.sleep(1.5)

    def _accept_system_alert(self):
        """Нативне вікно iOS (напр. 'Error / Validation failed') — натиснути OK."""
        try:
            self.driver.switch_to.alert.accept()
            time.sleep(1)
            return True
        except Exception:
            return False

    def go_home(self):
        """Повертає на Home з будь-якого стану: системне вікно -> алерти апки -> Back -> перезапуск."""
        for attempt in range(6):
            self._accept_system_alert()
            self.dismiss_alerts()
            homes = [e for e in self.driver.find_elements(
                AppiumBy.IOS_PREDICATE, "name == 'Home'") if e.is_displayed()]
            if homes:
                homes[-1].click()
                time.sleep(1)
                return
            backs = self._find_by_text("Back")
            if backs and attempt < 4:
                next((e for e in backs if e.is_displayed()), backs[0]).click()
                time.sleep(1.5)
                continue
            bid = self.env["IOS_BUNDLE_ID"]
            self.driver.terminate_app(bid)
            self.driver.activate_app(bid)
            time.sleep(5)
        raise AssertionError("Не вдалося повернутися на Home")

    def fresh_event_on_home(self, label: str, timeout: int = 60) -> bool:
        """Чекає на Home подію (напр. 'Fall Detection') з часом 'now' / 'N sec ago'.
        Картка дитини в апці — один accessibility-елемент, тож шукаємо в його тексті.
        Старі події з історії ('5 min ago') не рахуються."""
        import re
        import xml.etree.ElementTree as ET
        fresh = re.compile(re.escape(label) + r" (now|\d+ sec ago)")
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.dismiss_alerts()
            root = ET.fromstring(self.driver.page_source)
            if any(fresh.search(el.get("label") or "") for el in root.iter()):
                return True
            time.sleep(3)
        self.screenshot(f"no_fresh_{label}")
        raise AssertionError(f"На Home не з'явилась свіжа подія «{label}» за {timeout} с")

    def open_notifications(self):
        """Дзвіночок у шапці Home -> екран Notification."""
        w = self.driver.get_window_size()["width"]
        for attempt in range(3):
            self.go_home()
            self.driver.execute_script("mobile: tap", {"x": w - 108, "y": 78})
            try:
                self.should_see("Make read all", timeout=6)
                return
            except AssertionError:
                time.sleep(2)     # екран оновлювався або вискочив алерт — пробуємо ще
        raise AssertionError("Не вдалося відкрити список нотифікацій")

    def fresh_notification(self, text: str, timeout: int = 60) -> bool:
        """Чекає в списку Notification свіжий запис із текстом (now / Ns ago / 0-1m ago)."""
        import re
        import xml.etree.ElementTree as ET
        fresh = re.compile(re.escape(text) + r".*?(now|\d+s ago|[01]m ago)", re.I)
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.open_notifications()
            root = ET.fromstring(self.driver.page_source)
            for el in root.iter():
                lab = el.get("label") or ""
                if len(el) == 0 or "Make read all" in lab:
                    pass
                if fresh.search(lab) and len(lab) < 200:
                    self.tap("Back", timeout=5)
                    return True
            self.tap("Back", timeout=5)
            time.sleep(5)
        self.screenshot(f"no_notification_{text}")
        raise AssertionError(f"У нотифікаціях немає свіжого запису «{text}» за {timeout} с")

    def open_device_settings(self, tab: str = "General Info"):
        for attempt in range(3):
            try:
                self.go_home()
                self.tap("Devices", timeout=8)
                self.tap(f"T {self.env.get('DEVICE_NAME', 'Test')} 5y", timeout=8)
                self.should_see("Device settings", timeout=10)
                break
            except AssertionError:
                if attempt == 2:
                    raise
                time.sleep(2)
        if tab != "General Info":
            self.tap(tab)

    def lost_mode_toggle(self):
        """Тап по перемикачу Lost Mode (Device settings -> Settings). Перемикач не має
        accessibility-назви, тож тапаємо праворуч від підпису 'Lost Mode'."""
        size = self.driver.get_window_size()
        for _ in range(2):        # Lost Mode — унизу вкладки Settings
            self.driver.execute_script("mobile: dragFromToForDuration", {
                "fromX": size["width"] / 2, "fromY": size["height"] * 0.75,
                "toX": size["width"] / 2, "toY": size["height"] * 0.3, "duration": 0.3})
        time.sleep(1)
        lab = next(e for e in self._find_by_text("Lost Mode") if e.is_displayed()).rect
        w = self.driver.get_window_size()["width"]
        self.driver.execute_script("mobile: tap", {"x": w - 63, "y": lab["y"] + 32})
        time.sleep(2)

    def tap_ratio(self, fx: float, fy: float):
        """Тап у точку екрана, заданій частками ширини/висоти (для шторок без accessibility)."""
        size = self.driver.get_window_size()
        self.driver.execute_script("mobile: tap", {"x": size["width"] * fx, "y": size["height"] * fy})
        time.sleep(2)

    def confirm_lost_mode_sheet(self):
        """Шторка 'Activate Lost Mode?' — текст недоступний, кнопка внизу по центру."""
        self.should_see("Bottom sheet backdrop", timeout=10)
        size = self.driver.get_window_size()
        self.driver.execute_script("mobile: tap", {"x": size["width"] / 2, "y": size["height"] * 0.923})
        time.sleep(2)

    def sos_alert_address(self) -> str:
        """Адреса на екрані SOS ALERT (рядок перед 'Updated …')."""
        import xml.etree.ElementTree as ET
        root = ET.fromstring(self.driver.page_source)
        import re
        for el in root.iter():
            lab = el.get("label") or ""
            if not len(el) and re.search(r", (Ukraine|\d{5})", lab):
                return lab
        return ""

    def visible_texts(self) -> list[str]:
        """Тексти на екрані одним запитом (page_source). Лише «листові» елементи,
        щоб не дублювати текст батьківських контейнерів."""
        import xml.etree.ElementTree as ET
        root = ET.fromstring(self.driver.page_source)
        out, seen = [], set()
        for el in root.iter():
            label = el.get("label") or el.get("text") or el.get("value")
            if not label or el.get("visible") == "false":
                continue
            child_labels = {c.get("label") or c.get("text") for c in el}
            if any(cl and cl in label for cl in child_labels) and len(el):
                continue
            key = (el.tag, label)
            if key in seen:
                continue
            seen.add(key)
            out.append(f"{el.tag.replace('XCUIElementType', '')} | name={el.get('name')} | {label}")
        return out

    def swipe_up(self):
        size = self.driver.get_window_size()
        w, h = size["width"], size["height"]
        self.driver.execute_script("mobile: dragFromToForDuration", {
            "fromX": w / 2, "fromY": h * 0.75, "toX": w / 2, "toY": h * 0.3, "duration": 0.3})

    def tap_with_scroll(self, text: str, timeout: int = 60):
        """Шукає текст у списку, що оновлюється (напр. знайдені BLE-пристрої), гортаючи вниз."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self._any_displayed(text):
                return self.tap(text, timeout=5)
            self.swipe_up()
            time.sleep(2)
        self.screenshot(f"not_found_{text}")
        raise AssertionError(f"«{text}» не з'явилось у списку за {timeout} с")

    def tap_ble_device(self, ble_name: str, timeout: int = 60):
        """Тап по знайденому BLE-пристрою за назвою: список перебудовується під час пошуку,
        тому беремо сам елемент, докручуємо до нього і тиснемо його ж."""
        from appium.webdriver.common.appiumby import AppiumBy
        pred = f"label BEGINSWITH '{ble_name} ID:'"
        deadline = time.time() + timeout
        while time.time() < deadline:
            els = self.driver.find_elements(AppiumBy.IOS_PREDICATE, pred)
            if els:
                el = els[-1]
                try:
                    self.driver.execute_script("mobile: scroll", {"elementId": el.id, "toVisible": True})
                    time.sleep(0.5)
                    el.click()
                    return
                except Exception:
                    pass
            time.sleep(2)
        self.screenshot(f"ble_not_found_{ble_name}")
        raise AssertionError(f"BLE-пристрій «{ble_name}» не знайдено за {timeout} с")

    def _wait_pairing_outcome(self, timeout: int = 90) -> str:
        """Один page_source на ітерацію (на екрані пошуку десятки BLE-рядків — поелементні пошуки дуже повільні)."""
        import re
        deadline = time.time() + timeout
        while time.time() < deadline:
            src = self.driver.page_source
            if "Device paired successfully" in src:
                return "paired"
            if "BLE DEVICE ID READ ERROR" in src:
                return "wrong_device"
            if "Device already paired" in src:
                return "already_paired"
            m = re.search(r'label="([^"]*(?:[Ll]imit|[Uu]pgrade|maximum)[^"]{0,120})"', src)
            if m and "Searching" not in m.group(1):
                return "limit: " + m.group(1)[:150]
            time.sleep(2)
        return "spinning"

    def pair_device(self, ble_name: str, child_name: str, child_age: str):
        """Devices -> Add new device -> Start Pairing -> пристрій -> профіль дитини -> Save device."""
        self.go_home()
        self.tap("Devices")
        self.tap("Add new device")
        self.tap("Start Pairing")
        for attempt in range(3):
            self.tap_ble_device(ble_name)
            state = self._wait_pairing_outcome(timeout=90)
            if state == "paired":
                break
            if state == "wrong_device":
                self.tap("OK")               # влучили не в той рядок — ще раз
                continue
            self.screenshot(f"pairing_{state}_{ble_name}")
            return state                     # 'already_paired' / 'limit' / 'spinning' / інший текст
        else:
            self.screenshot(f"pairing_failed_{ble_name}")
            raise AssertionError(f"Не вдалось спарити {ble_name}")
        fields = self.driver.find_elements("class name", "XCUIElementTypeTextField")
        fields[0].clear(); fields[0].send_keys(child_name)
        fields[1].clear(); fields[1].send_keys(child_age)
        if KEYBOARD_DISMISS_TEXT:
            self.tap(KEYBOARD_DISMISS_TEXT)       # ховає цифрову клавіатуру (на ній немає Return)
        self.tap("Save device")
        self.should_see("Add new device", timeout=40)   # після Saving... апка повертає в Devices
        return "paired"

    def screenshot(self, name: str):
        import os
        os.makedirs("screenshots", exist_ok=True)
        self.driver.save_screenshot(f"screenshots/{int(time.time())}_{name}.png")
