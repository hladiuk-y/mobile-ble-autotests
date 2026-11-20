"""Керування десктопним симулятором браслета (Electron) через Playwright."""
import os
import re
import socket
import subprocess
import time

from playwright.sync_api import sync_playwright

from lib.config import SERIAL_PREFIX, SIM_DEVICE

_PFX = re.escape(SERIAL_PREFIX)

MAIN_SCREEN_MARK = "Send status now"   # є лише на головному екрані (після Power on)
SWITCH_SELECTOR = ("[role=switch], input[type=checkbox], button[aria-pressed], button[aria-checked], "
                   "[class*=switch i], [class*=toggle i]")


def _port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


class BraceletSimulator:
    def __init__(self, app_path: str, port: int = 9222, device: str = SIM_DEVICE):
        self.app_path = app_path
        self.port = port
        self.device = device
        self._proc = None
        self._pw = None
        self.page = None

    # ---------- запуск / підключення ----------
    def start(self, timeout: int = 30):
        """Підключається до симулятора (запускає, якщо треба) і вмикає потрібний браслет."""
        if not _port_open(self.port):
            subprocess.run(["pkill", "-f", os.path.basename(self.app_path)], check=False)
            time.sleep(2)
            self._proc = subprocess.Popen(
                [self.app_path, f"--remote-debugging-port={self.port}"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            deadline = time.time() + timeout
            while not _port_open(self.port):
                if time.time() > deadline:
                    raise RuntimeError(
                        f"Симулятор не відкрив порт {self.port}. Схоже, в цій збірці "
                        "вимкнено режим налагодження — потрібна QA-збірка від розробників."
                    )
                time.sleep(0.5)

        self._pw = sync_playwright().start()
        browser = self._pw.chromium.connect_over_cdp(f"http://127.0.0.1:{self.port}")
        # Чекаємо вікно, де вже намальований або стартовий екран (Power on), або головний
        deadline = time.time() + timeout
        self.page = None
        while self.page is None:
            for p in [p for c in browser.contexts for p in c.pages]:
                try:
                    text = p.evaluate("() => document.body ? document.body.innerText : ''")
                except Exception:
                    continue
                if "Power on" in text or MAIN_SCREEN_MARK in text:
                    self.page = p
                    break
            if self.page is None:
                if time.time() > deadline:
                    titles = [p.url for c in browser.contexts for p in c.pages]
                    raise RuntimeError(f"Не знайшла вікно симулятора. Сторінки: {titles}")
                time.sleep(1)
        self.power_on()
        return self

    def stop(self):
        if self._pw:
            self._pw.stop()

    # ---------- живлення / вибір браслета ----------
    def _on_main_screen(self) -> bool:
        return self.page.get_by_text(MAIN_SCREEN_MARK).count() > 0

    def is_on(self) -> bool:
        # після "Allow Shutdown" головний екран лишається, але в шапці кнопка "Power on"
        return self._on_main_screen() and \
            self.page.get_by_role("button", name="Power on").count() == 0

    def device_id(self) -> str:
        """ID увімкненого браслета з шапки, напр. 'DEV-SIM-1'."""
        loc = self.page.get_by_text(re.compile(rf"^{_PFX}[\w-]+$"))
        return loc.first.inner_text().strip() if loc.count() else ""

    def choose_device(self, device: str):
        """Стартовий екран: вибрати браслет у списку Device."""
        current = self.page.get_by_text(re.compile(rf"^{_PFX}.*\(saved\)$")).first
        if current.inner_text().strip().startswith(device + " "):
            return
        current.click()
        self.page.get_by_text(f"{device} (saved)", exact=True).last.click()

    def power_on(self, timeout: int = 30, device: str = None):
        device = device or self.device
        if self.is_on():
            if self.device_id() == device:
                return
            self.power_off()
        if not self._on_main_screen():
            self.choose_device(device)
        self.press("Power on")
        deadline = time.time() + timeout
        while not self.is_on():
            if time.time() > deadline:
                raise TimeoutError("Браслет не увімкнувся після Power on")
            time.sleep(0.5)

    def power_off(self, timeout: int = 30):
        self.press("Power off")
        self.page.get_by_text("Power on").first.wait_for(timeout=timeout * 1000)

    def enable_bluetooth(self):
        self.press("Enable Bluetooth (5 min)")

    def request_shutdown(self):
        self.press("Request shutdown")

    # ---------- модальні вікна ----------
    def modal_text(self) -> str:
        """Текст відкритого модального вікна (або '' якщо його немає)."""
        return self.page.evaluate("""() => {
            const m = document.querySelector('.modal, [role=dialog], .modal-backdrop');
            if (!m) return '';
            const box = m.matches('.modal-backdrop') ? (m.querySelector('*') || m) : m;
            return (box.innerText || '').trim();
        }""")

    def dismiss_modal(self):
        """Закрити модалку: кнопка Close/OK/Cancel/× всередині, інакше Escape."""
        if not self.page.locator(".modal-backdrop, [role=dialog]").count():
            return ""
        text = self.modal_text()
        # "SOS pressed": браслет шле 5-секундний аудіокліп — відправляємо тишу,
        # щоб не чекати 5 хв автовідправки (Escape тут не тиснемо: може скасувати)
        for name in ("Send silence", "Close", "OK", "Ok", "Done", "×", "✕"):
            btn = self.page.locator(".modal-backdrop, [role=dialog]").get_by_role("button", name=name, exact=True)
            if btn.count():
                btn.first.click()
                break
        else:
            self.page.keyboard.press("Escape")
        self.page.locator(".modal-backdrop, [role=dialog]").first.wait_for(state="detached", timeout=10_000)
        return text

    # ---------- кнопки ----------
    def press(self, button: str):
        """Натиснути кнопку за її текстом: 'SOS', 'Strap break', 'Fall / impact', ..."""
        self.last_modal = self.dismiss_modal() or getattr(self, "last_modal", "")
        for loc in (
            self.page.get_by_role("button", name=button, exact=True),
            self.page.get_by_role("button", name=button),
            self.page.get_by_text(button, exact=True),
        ):
            if loc.count():
                loc.first.click()
                return
        names = self.page.get_by_role("button").all_inner_texts()
        raise AssertionError(f"Кнопку «{button}» не знайдено. Є кнопки: {names}")

    def set_speed(self, speed: str = "x1"):
        """'x1', 'x5', 'x10', 'x30'"""
        self.press(speed)

    # ---------- аларми ----------
    def detect_keyword(self, keyword: str | None = None):
        if keyword:
            self.page.get_by_text(re.compile(r"^\d+\. ")).first.click()
            self.page.get_by_text(keyword).last.click()
        self.press("Detect keyword")
        self.page.locator(".modal-backdrop, [role=dialog]").first.wait_for(timeout=10_000)
        self.dismiss_modal()          # аудіокліп: Send silence

    def sos(self, audio: str = "silence"):
        """Натиснути SOS і відповісти на вікно 'SOS pressed' (аудіокліп): тиша."""
        self.press("SOS")
        self.page.get_by_text("SOS pressed").first.wait_for(timeout=10_000)
        self.dismiss_modal()

    def reset_to_normal(self):
        self.press("Reset to normal")
        self.page.get_by_text("No active alarms").wait_for(timeout=10_000)

    def has_active_alarms(self) -> bool:
        return not self.page.get_by_text("No active alarms").is_visible()

    def wait_mode(self, expected: str, timeout: int = 10) -> str:
        """Режим у шапці оновлюється із затримкою — чекаємо потрібний."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            m = self.mode()
            if m == expected:
                return m
            time.sleep(0.5)
        return self.mode()

    def mode(self) -> str:
        """'Mode: NORMAL' -> 'NORMAL'."""
        text = self.page.get_by_text(re.compile(r"^Mode:")).first.inner_text()
        return text.split(":", 1)[1].strip()

    # ---------- перемикачі (Charging, GPS signal, Wearing) ----------
    def _switch_near(self, label: str):
        anchor = self.page.get_by_text(re.compile(r"^\s*" + re.escape(label))).first
        for depth in range(1, 6):
            sw = anchor.locator(f"xpath=ancestor::*[{depth}]").locator(SWITCH_SELECTOR)
            if sw.count():
                return sw.first
        raise AssertionError(f"Не знайшла перемикач біля «{label}»")

    def _switch_state(self, sw) -> bool:
        return sw.evaluate(
            """el => {
                const inp = el.matches('input') ? el : el.querySelector('input[type=checkbox]');
                if (inp) return inp.checked;
                return el.getAttribute('aria-checked') === 'true' || el.getAttribute('aria-pressed') === 'true'
                    || /(^|\\s|-)(on|checked|active)(\\s|$)/i.test(el.className);
            }"""
        )

    def set_switch(self, label: str, on: bool):
        sw = self._switch_near(label)
        if self._switch_state(sw) != on:
            sw.evaluate("el => el.click()")   # прихований checkbox: клік через JS

    def set_gps_fix(self, on: bool):
        """False = в приміщенні: немає фіксу, аларм No GPS fix."""
        self.set_switch("GPS signal", on)

    def set_lying_still(self, still: bool):
        """True = браслет лежить нерухомо (No movement через 30 хв прошивки)."""
        self.set_switch("Wearing", still)

    # ---------- батарея ----------
    def set_battery(self, percent: int, charging: bool = False):
        anchor = self.page.get_by_text("Battery to simulate").first
        slider = None
        for depth in range(1, 6):
            s = anchor.locator(f"xpath=ancestor::*[{depth}]").locator("input[type=range], [role=slider]")
            if s.count():
                slider = s.first
                break
        if slider is None:
            raise AssertionError("Не знайшла повзунок батареї")
        if slider.evaluate("el => el.tagName") == "INPUT":
            slider.evaluate(
                """(el, v) => {
                    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                    setter.call(el, v);
                    el.dispatchEvent(new Event('input', {bubbles: true}));
                    el.dispatchEvent(new Event('change', {bubbles: true}));
                }""",
                str(percent),
            )
        else:
            slider.focus()
            slider.press("Home")
            for _ in range(percent):
                slider.press("ArrowRight")
        self.set_switch("Charging", charging)
        self.press("Apply battery")

    def bracelet_battery(self) -> int:
        row = self.page.get_by_text("Bracelet battery now").first.locator("xpath=..").inner_text()
        return int(re.search(r"(\d+)%", row).group(1))

    # ---------- маршрут ----------
    def add_route_point(self, fx: float, fy: float):
        """Додати точку маршруту кліком по карті (fx, fy — частка ширини/висоти карти)."""
        self.page.evaluate("""([fx, fy]) => {
            const m = document.querySelector('.leaflet-container');
            const r = m.getBoundingClientRect();
            const x = r.left + r.width * fx, y = r.top + r.height * fy;
            for (const t of ['mousedown', 'mouseup', 'click'])
                m.dispatchEvent(new MouseEvent(t, {bubbles: true, clientX: x, clientY: y, button: 0}));
        }""", [fx, fy])

    def latlng_to_fraction(self, lat: float, lng: float):
        """Перерахунок координат у частки карти (по першому тайлу OSM, Web Mercator)."""
        return self.page.evaluate("""([lat, lng]) => {
            const m = document.querySelector('.leaflet-container');
            const r = m.getBoundingClientRect();
            const img = [...m.querySelectorAll('img.leaflet-tile')]
                .find(i => /\\/\\d+\\/\\d+\\/\\d+\\.png/.test(i.src) && i.getBoundingClientRect().width > 0);
            const [z, tx, ty] = img.src.match(/\\/(\\d+)\\/(\\d+)\\/(\\d+)\\.png/).slice(1).map(Number);
            const t = img.getBoundingClientRect();
            const k = t.width / 256, n = 256 * Math.pow(2, z);
            const gx = (lng + 180) / 360 * n;
            const s = Math.sin(lat * Math.PI / 180);
            const gy = (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n;
            const x = t.left - r.left + (gx - tx * 256) * k;
            const y = t.top - r.top + (gy - ty * 256) * k;
            return [x / r.width, y / r.height];
        }""", [lat, lng])

    def route_points(self):
        """Координати точок маршруту зі списку під картою."""
        txt = self.page.evaluate("() => document.body.innerText")
        return [(float(a), float(b)) for a, b in
                re.findall(r"^\d+\.\s*(-?\d+\.\d+),\s*(-?\d+\.\d+)", txt, re.M)]

    def walk_route_latlng(self, points, timeout: int = 180):
        """Як walk_route, але точки — (lat, lng). Точки мають бути в межах видимої карти."""
        fr = [tuple(self.latlng_to_fraction(lat, lng)) for lat, lng in points]
        self.walk_route(fr, timeout)

    def walk_route(self, points, timeout: int = 120):
        """Clear -> точки -> Start на x30; чекає 'Finished'."""
        clear = self.page.get_by_role("button", name="Clear", exact=True).first
        if clear.is_enabled():           # без точок кнопка неактивна
            self.press("Clear")
        for fx, fy in points:
            self.add_route_point(fx, fy)
        self.set_speed("x30")
        self.press("Start")
        fin = self.page.get_by_text("Finished", exact=True)
        try:  # "Finished" від попереднього маршруту має зникнути після Start
            fin.wait_for(state="detached", timeout=5000)
        except Exception:
            pass
        fin.wait_for(timeout=timeout * 1000)
        self.set_speed("x1")

    # ---------- статус / бекенд ----------
    def last_status_time(self) -> str:
        loc = self.page.get_by_text(re.compile(r"Last status at"))
        return loc.first.inner_text() if loc.count() else ""

    def send_status_now(self) -> dict:
        before = self.last_status_time()
        self.press("Send status now")
        deadline = time.time() + 20
        while self.last_status_time() == before:
            if time.time() > deadline:
                raise TimeoutError("Бекенд не отримав новий статус за 20 с")
            time.sleep(0.5)
        return self.backend_status()

    def backend_status(self) -> dict:
        """Розбирає блок 'What the backend received' у словник."""
        block = self.page.get_by_text("What the backend received").first.locator(
            "xpath=ancestor::*[.//*[contains(text(),'Last status at')]][1]"
        ).inner_text()
        result = {}
        for key, pattern in {
            "lat": r"lat\s+([\d.\-]+)",
            "lon": r"lon\s+([\d.\-]+)",
            "speed": r"spd\s+([\d.]+)",
            "battery": r"bat\s+(\d+)%",
            "rssi": r"rssi\s+(-?\d+)",
        }.items():
            m = re.search(pattern, block)
            if m:
                result[key] = float(m.group(1))
        return result

    def wait_packet(self, text: str, timeout: int = 30) -> bool:
        """Чекає, поки в лозі Packets з'явиться рядок з текстом (напр. 'SHUTDOWN_REJECT')."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            body = self.page.evaluate("() => document.body.innerText")
            j = body.find("Packets")
            if text in body[j:j + 5000]:
                return True
            time.sleep(1)
        raise AssertionError(f"У Packets не з'явилось «{text}» за {timeout} с")

    def packets_text(self, tab: str = "All") -> str:
        """Текст логу Packets ('All', 'Sent', 'Received', 'Errors')."""
        self.press(tab)
        return self.page.get_by_text("Packets", exact=True).first.locator(
            "xpath=ancestor::*[.//*[contains(text(),'Errors')]][1]"
        ).inner_text()

    # ---------- діагностика ----------
    def dump_controls(self) -> str:
        """Список кнопок, перемикачів, повзунків — для налагодження локаторів."""
        return self.page.evaluate("""() => {
            const out = [];
            const q = 'button, [role=button], [role=switch], input, select, [role=slider], [role=combobox], [class*=switch i], [class*=toggle i]';
            for (const el of document.querySelectorAll(q)) {
                const r = el.getBoundingClientRect();
                if ((!r.width || !r.height) && el.tagName !== 'INPUT') continue;
                const label = (el.innerText || el.value || el.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ');
                const near = (el.parentElement?.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 60);
                out.push(`${el.tagName.toLowerCase()} class=${(el.className||'').toString().slice(0,40)} role=${el.getAttribute('role')} type=${el.type || ''} checked=${el.getAttribute('aria-checked') ?? el.checked ?? ''} | ${label} | near: ${near}`);
            }
            return out.join('\\n');
        }""")
