"""
«Пульт» для Claude: тримає з'єднання з айфоном (Appium) і симулятором (Playwright),
виконує команди з remote/cmd.json і пише результат у remote/out.json + скриншоти.
Запуск:  python tools/remote.py      (Ctrl+C — зупинити)
"""
import json
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.conftest import ENV  # noqa: E402
from lib.app import MobileApp  # noqa: E402
from lib.simulator import BraceletSimulator  # noqa: E402

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "remote")
os.makedirs(D, exist_ok=True)
CMD, OUT = os.path.join(D, "cmd.json"), os.path.join(D, "out.json")

import subprocess

sim = app = d = size = None


def connect():
    global sim, app, d, size
    print("Підключаюсь до симулятора…")
    sim = BraceletSimulator(ENV["SIM_APP_PATH"], int(ENV.get("SIM_DEBUG_PORT", 9222)),
                            ENV.get("SIM_DEVICE", "DEV-SIM-1")).start()
    print("Підключаюсь до айфона (перший раз ~1 хв)…")
    app = MobileApp(ENV.get("PLATFORM", "ios"), ENV).start()
    d = app.driver
    size = d.get_window_size()
    print("Готово. Пульт працює — не закривай це вікно.")


def disconnect():
    for x in (app, sim):
        try:
            x.stop()
        except Exception:
            pass


PYTEST_TIMEOUT = 1500   # 25 хв — щоб завислий тест не блокував пульт


def run_pytest(args):
    """Відпускає айфон, проганяє pytest, пише звіт у remote/pytest.txt + junit, підключається знову."""
    disconnect()
    root = os.path.dirname(D)
    with open(os.path.join(D, "pytest.txt"), "w") as f:
        try:
            rc = subprocess.call([sys.executable, "-m", "pytest", *args, "-rA",
                                  f"--junitxml={os.path.join(D, 'junit.xml')}"],
                                 cwd=root, stdout=f, stderr=subprocess.STDOUT, timeout=PYTEST_TIMEOUT)
        except subprocess.TimeoutExpired:
            f.write(f"\n!!! pytest зупинено через таймаут {PYTEST_TIMEOUT} с\n")
            rc = "timeout"
    connect()
    return f"exit code {rc}; звіт у remote/pytest.txt"


connect()


def swipe(direction="up"):
    w, h = size["width"], size["height"]
    pts = {"up": (w / 2, h * 0.75, w / 2, h * 0.3), "down": (w / 2, h * 0.3, w / 2, h * 0.75),
           "left": (w * 0.85, h / 2, w * 0.15, h / 2), "right": (w * 0.15, h / 2, w * 0.85, h / 2)}[direction]
    d.execute_script("mobile: dragFromToForDuration",
                     {"fromX": pts[0], "fromY": pts[1], "toX": pts[2], "toY": pts[3], "duration": 0.3})


def run(c):
    op = c["op"]
    if op == "tap":            return app.tap(c["text"], timeout=c.get("timeout", 8)) or "ok"
    if op == "tap_xy":         return d.execute_script("mobile: tap", {"x": c["x"], "y": c["y"]}) or "ok"
    if op == "swipe":          return swipe(c.get("dir", "up")) or "ok"
    if op == "type":           return d.switch_to.active_element.send_keys(c["text"]) or "ok"
    if op == "texts":          return app.visible_texts()
    if op == "source":
        open(os.path.join(D, "source.xml"), "w").write(d.page_source); return "remote/source.xml"
    if op == "wait":           time.sleep(c.get("s", 2)); return "ok"
    if op == "home":           return app.go_home() or "ok"
    if op == "dismiss":        return app.dismiss_alerts() or "ok"
    if op == "relaunch":
        d.terminate_app(ENV["IOS_BUNDLE_ID"]); d.activate_app(ENV["IOS_BUNDLE_ID"]); return "ok"
    if op == "sim_press":      return sim.press(c["button"]) or "ok"
    if op == "sim_sos":        return sim.sos() or "ok"
    if op == "sim_reset":      return sim.reset_to_normal() or "ok"
    if op == "sim_battery":    return sim.set_battery(c["percent"], c.get("charging", False)) or "ok"
    if op == "sim_switch":     return sim.set_switch(c["label"], c["on"]) or "ok"
    if op == "sim_status":     return sim.send_status_now()
    if op == "sim_modal":      return sim.modal_text()
    if op == "sim_dismiss":    return sim.dismiss_modal()
    if op == "sim_mode":       return sim.mode()
    if op == "sim_text":       return sim.page.evaluate("() => document.body.innerText")[:6000]
    if op == "sim_power_off":  return sim.power_off() or "ok"
    if op == "sim_power_on":   return sim.power_on() or "ok"
    if op == "sim_eval":       return sim.page.evaluate(c["js"])
    if op == "pytest":         return run_pytest(c.get("args", []))
    raise ValueError(f"невідома команда {op}")


# команду, що лишилась від попереднього запуску, не повторюємо
try:
    last = json.load(open(CMD)).get("id")
except Exception:
    last = None
while True:
    try:
        if os.path.exists(CMD):
            req = json.load(open(CMD))
            if req.get("id") != last:
                last = req.get("id")
                results = []
                for c in req.get("cmds", []):
                    try:
                        try:
                            results.append({"op": c["op"], "ok": True, "result": run(c)})
                        except Exception as e:
                            if "session" not in str(e).lower() or "terminated" not in str(e).lower():
                                raise
                            print("Сесія з айфоном закрилась — перепідключаюсь…")
                            disconnect(); connect()
                            results.append({"op": c["op"], "ok": True, "result": run(c)})
                    except Exception as e:
                        results.append({"op": c["op"], "ok": False, "error": f"{type(e).__name__}: {e}"[:800]})
                        break
                try:
                    d.save_screenshot(os.path.join(D, "phone.png"))
                    sim.page.screenshot(path=os.path.join(D, "sim.png"))
                except Exception as e:
                    results.append({"op": "screenshot", "ok": False, "error": str(e)[:300]})
                json.dump({"id": last, "time": time.strftime("%H:%M:%S"), "results": results},
                          open(OUT + ".tmp", "w"), ensure_ascii=False, indent=1, default=str)
                os.replace(OUT + ".tmp", OUT)
                print(time.strftime("%H:%M:%S"), "виконано команду", last)
        time.sleep(0.5)
    except KeyboardInterrupt:
        break
    except Exception:
        traceback.print_exc()
        time.sleep(2)

app.stop()
sim.stop()
