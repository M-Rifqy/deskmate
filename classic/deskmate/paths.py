"""Lokasi file aplikasi (jalan dari source maupun dari .exe PyInstaller)."""
import os
import sys
from pathlib import Path

from . import APP_NAME

FROZEN = getattr(sys, "frozen", False)                 # True kalau dijalankan dari .exe
RES_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
SPRITES_DIR = RES_DIR / "sprites"
SOUNDS_DIR = RES_DIR / "sounds"
DATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
CONFIG_FILE = DATA_DIR / "config.json"
LAUNCHER = RES_DIR / "deskmate.py"                     # dipakai untuk jalan otomatis versi source
