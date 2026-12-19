"""Pengaturan pengguna, disimpan di %APPDATA%\\Deskmate\\config.json."""
import json

from .paths import CONFIG_FILE

SPEEDS = {"Slow": 1, "Normal": 2, "Fast": 3}            # px per frame saat jalan (ukuran Medium)
SIZES = {"Small": 0.75, "Medium": 1.0, "Large": 1.35}
LANGUAGES = {"en": "English", "id": "Bahasa Indonesia"}
MAX_CATS = 3

DEFAULTS = {
    "language": "en",
    "speed": "Normal",
    "size": "Medium",
    "skin": "ragdoll",
    "cats": 1,
    "sound": False,
    "chase_cursor": True,
    "follow_cursor": False,
    "climb_windows": True,
    "hide_fullscreen": True,
    "afk_sleep": True,
    "check_updates": False,       # mati secara default: tanpa izin, aplikasi tidak online
    "last_update_check": 0,
    "break_every": 0,             # menit; 0 = mati
    "water_every": 0,
    "pomodoro_focus": 25,
    "pomodoro_break": 5,
    "welcomed": False,
}

OLD_SPEED_NAMES = {"Pelan": "Slow", "Cepat": "Fast"}    # nama lama dari versi 1.x


def _valid(key, value):
    default = DEFAULTS[key]
    if type(default) is bool:
        return isinstance(value, bool)
    if type(default) is int:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return False
        if key == "cats":
            return 1 <= value <= MAX_CATS
        if key in ("break_every", "water_every"):
            return 0 <= value <= 600
        if key.startswith("pomodoro_"):
            return 1 <= value <= 180
        return True
    if key == "speed":
        return value in SPEEDS
    if key == "size":
        return value in SIZES
    if key == "language":
        return value in LANGUAGES
    return isinstance(value, str) and bool(value)


class Config(dict):
    """dict berisi semua pengaturan; nilai yang rusak/hilang diganti default."""

    def __init__(self, data=None, path=CONFIG_FILE):
        super().__init__(DEFAULTS)
        self.path = path
        data = dict(data or {})
        if "speed" in data:
            data["speed"] = OLD_SPEED_NAMES.get(data["speed"], data["speed"])
        for key, value in data.items():
            if key in DEFAULTS and _valid(key, value):
                self[key] = int(value) if type(DEFAULTS[key]) is int else value

    @classmethod
    def load(cls, path=CONFIG_FILE):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        return cls(data, path)

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(dict(self), indent=2), encoding="utf-8")
        except OSError:
            pass

    def set(self, key, value):
        if key in DEFAULTS and _valid(key, value):
            self[key] = value
            self.save()
            return True
        return False
