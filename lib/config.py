"""Ідентифікатори тестового середовища (серійники, BLE-імена, тексти) — беруться з .env."""
import os

from dotenv import load_dotenv

load_dotenv()

SERIAL_PREFIX = os.getenv("SERIAL_PREFIX", "DEV-")            # префікс серійників у симуляторі
SIM_DEVICE = os.getenv("SIM_DEVICE", "DEV-SIM-1")             # основний пристрій, прив'язаний до акаунта
MOCK_DEVICE_1 = os.getenv("MOCK_DEVICE_1", "DEV-MOCK-1")      # мок-пристрої зі списку пейрінгу
MOCK_DEVICE_2 = os.getenv("MOCK_DEVICE_2", "DEV-MOCK-2")
OTHER_DEVICE = os.getenv("OTHER_DEVICE", "DEV-10001")         # прив'язаний до іншого акаунта
OTHER_BLE_NAME = os.getenv("OTHER_BLE_NAME", "DEV-0001")
NEW_DEVICE = os.getenv("NEW_DEVICE", "DEV-20001")             # ні до кого не прив'язаний
NEW_BLE_NAME = os.getenv("NEW_BLE_NAME", "DEV-0002")
# статичний текст на екрані пейрінгу: тап по ньому ховає цифрову клавіатуру
KEYBOARD_DISMISS_TEXT = os.getenv("KEYBOARD_DISMISS_TEXT", "")
GUARDIAN_NAME = os.getenv("GUARDIAN_NAME", "Autotest")
