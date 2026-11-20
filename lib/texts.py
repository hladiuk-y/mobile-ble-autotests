"""
Тексти апки (iOS). ✅ — підтверджено на реальному айфоні з симулятором браслета.
"""
DEVICE_NAME = "Test"            # ✅ дитина/девайс, прив'язаний до основного пристрою (SIM_DEVICE)
TAB_HOME = "Home"               # ✅
TAB_DEVICES = "Devices"         # ✅
TAB_ACTIVITY = "Activity"       # ✅
BACK = "Back"                   # ✅

# SOS: повноекранний екран + після аудіо шторка "Threat Detected !"
ALERT_SOS_TITLE = "SOS ALERT"           # ✅
ALERT_SOS_REASON = "SOS Button Pressed" # ✅
ALERT_UPDATED = "Updated just now"      # ✅
ALERT_SOS_AUDIO = "SOS audio"           # ✅ плеєр на екрані SOS ALERT
THREAT_SHEET = "Threat Detected"        # ✅ шторка з ✕ і "Audio detected:"

# Рядки подій на картці дитини (Home)
EVENT_SOS = "SOS Pressed"               # ✅
EVENT_FALL = "Fall Detection"           # ✅ Fall / impact
EVENT_TAMPER = "Tamper Alert"           # ✅ Strap break
EVENT_KEYWORD = "Audio Keyword Detected"  # ✅
EVENT_NO_MOVEMENT = "No Movement"       # ✅ + шторка "No Movement Detected"

STATUS_OFFLINE = "Connection Lost"      # ✅ (бачили на іншому девайсі)

# Нотифікації (дзвіночок -> Notification) ✅
NOTIF_SOS = "pressed SOS button"
NOTIF_SOS_AUDIO = "SOS audio recording is now available"
NOTIF_THREAT = "Threat detected"
NOTIF_NO_MOVEMENT = "No movement detected"
NOTIF_OFFLINE = "bracelet is offline"
NOTIF_FALL = "Fall"
NOTIF_TAMPER = "Tamper"
NOTIF_LOW_BATTERY = "Low battery"          # ✅ (приходить із затримкою до ~1 хв)
NOTIF_BATTERY_CRITICAL = "Battery critical" # ✅
NOTIF_SHUTDOWN = "Shutdown request"         # ✅ після Power off

# Геозони
EVENT_ZONE_ENTERED = "Entered Zone"
EVENT_ZONE_LEFT = "Left Zone"
NOTIF_SAFE_ENTERED = "Entered safe zone"
NOTIF_SAFE_LEFT = "Left safe zone"
NOTIF_PANIC_ENTERED = "Entered panic zone"
