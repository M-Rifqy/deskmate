"""
Deskmate - kucing ragdoll yang jalan-jalan di atas taskbar Windows.

Jalankan:   pythonw desktop_pet.py   (tanpa jendela console)
Kontrol:
  - Klik kucing         : dia senang (muncul hati); klik 3x cepat -> berguling & menguleni
  - Klik kiri + drag    : angkat kucing (lama-lama kesal), lepas -> jatuh lagi
  - Klik kanan kucing   : menu (sembunyikan, kecepatan, jalan otomatis, keluar)
  - Ikon kucing di tray : menu yang sama; klik ikon untuk tampil/sembunyi

Gambar kucing ada di folder "sprites" (dibuat dari assets/ oleh tools/slice_sprites.py
lalu tools/slice_v2.py). Semua frame menghadap ke KANAN dan rata bawah.
"""
import ctypes
import json
import os
import queue
import random
import sys
import threading
import time
import tkinter as tk
import winreg
from pathlib import Path

import pystray
from PIL import Image, ImageTk

APP_NAME = "Deskmate"
TRANSPARENT = "#ff00fe"  # warna "kunci" yang dibuat tembus pandang
SPEEDS = {"Slow": 1, "Normal": 2, "Fast": 3}     # px per frame saat jalan
OLD_SPEED_NAMES = {"Pelan": "Slow", "Cepat": "Fast"}  # nama lama di config versi 1.x

# Teks yang tampil ke pengguna
TXT_HIDE = "Hide"
TXT_SHOW = "Show"
TXT_SPEED = "Speed"
TXT_AUTOSTART = "Start with Windows"
TXT_QUIT = "Quit"
TXT_WELCOME = "Your cat is out and about! Right-click her or this icon for settings."
RUN_FACTOR = 3                                   # lari = jalan x 3
FPS = 30
GRAVITY = 1.5
FOOT_PAD = 3             # ruang kosong di bawah sprite, supaya kaki pas di atas taskbar

FROZEN = getattr(sys, "frozen", False)           # True kalau dijalankan dari .exe
RES_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
SPRITE_DIR = RES_DIR / "sprites"
CONFIG_FILE = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME / "config.json"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

# state -> (nama sprite, tick per frame, mode putar: loop | once | reverse)
ANIMS = {
    "idle":         ("idle", 9, "loop"),
    "walk":         ("walk", 5, "loop"),
    "run":          ("run", 3, "loop"),
    "sit":          ("sit", 14, "loop"),
    "look":         ("look", 25, "once"),
    "turn":         ("turn", 4, "once"),
    "yawn":         ("yawn", 12, "once"),
    "lie":          ("lie", 10, "once"),
    "sleep":        ("sleep", 22, "loop"),
    "wake":         ("lie", 8, "reverse"),
    "stretch":      ("stretch", 10, "once"),
    "groom":        ("groom", 10, "loop"),
    "tailchase":    ("tailchase", 4, "loop"),
    "meow":         ("meow", 12, "loop"),
    "swat":         ("swat", 8, "loop"),
    "pounce_ready": ("pounce_ready", 7, "loop"),
    "pounce":       ("pounce", 6, "once"),
    "petted":       ("petted", 14, "once"),
    "belly":        ("belly", 12, "once"),
    "knead":        ("knead", 9, "loop"),
    "held":         ("held", 8, "loop"),
    "fall":         ("fall", 6, "loop"),
    "land":         ("land", 5, "once"),
}
# aktivitas acak saat kucing bebas: (state, bobot)
CHOICES = [("walk", 28), ("run", 5), ("idle", 12), ("sit", 12), ("look", 6), ("nap", 7),
           ("hop", 3), ("groom", 6), ("tailchase", 3), ("meow", 4), ("swat", 3), ("pounce", 4),
           ("happy", 2), ("scratch", 2), ("confused", 1)]
# lama aktivitas (tick) untuk animasi berulang
DURATIONS = {"walk": (90, 300), "run": (30, 90), "idle": (90, 200), "sit": (150, 320),
             "groom": (90, 150), "tailchase": (60, 100), "meow": (36, 60), "swat": (48, 80),
             "pounce_ready": (40, 70), "knead": (100, 160), "sleep": (400, 900)}
REACTIONS = {"happy", "scratch", "confused", "surprised", "angry"}   # pose tunggal
GROUND_MOVES = {"walk", "run"}


def get_work_area():
    """Area layar tanpa taskbar (kiri, atas, kanan, bawah)."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

    class RECT(ctypes.Structure):
        _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long),
                    ("r", ctypes.c_long), ("b", ctypes.c_long)]
    rect = RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)  # SPI_GETWORKAREA
    return rect.l, rect.t, rect.r, rect.b


# ---------- pengaturan & jalan otomatis ----------
def load_config():
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_config(cfg):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def startup_command():
    if FROZEN:
        return f'"{sys.executable}"'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pythonw}" "{Path(__file__).resolve()}"'


def is_autostart():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, APP_NAME)
            return True
    except OSError:
        return False


def set_autostart(enabled):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, startup_command())
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except OSError:
                pass


def already_running():
    """Cegah aplikasi terbuka dua kali."""
    ctypes.windll.kernel32.CreateMutexW(None, False, f"{APP_NAME}_SingleInstance")
    return ctypes.windll.kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS


def make_icon_image(size=64):
    """Ikon kucing untuk tray dan file .ico."""
    return Image.open(SPRITE_DIR / "icon.png").convert("RGBA").resize((size, size), Image.LANCZOS)


def load_sprites():
    """{nama: [ {1: gambar hadap kanan, -1: gambar hadap kiri}, ... ]}"""
    sprites = {}
    for f in sorted(SPRITE_DIR.glob("*_*.png"), key=lambda p: (p.stem.rsplit("_", 1)[0],
                                                                 int(p.stem.rsplit("_", 1)[1]))):
        name = f.stem.rsplit("_", 1)[0]
        img = Image.open(f).convert("RGBA")
        sprites.setdefault(name, []).append({
            1: ImageTk.PhotoImage(img),
            -1: ImageTk.PhotoImage(img.transpose(Image.FLIP_LEFT_RIGHT)),
        })
    return sprites


class Pet:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.overrideredirect(True)          # tanpa border/title bar
        self.root.attributes("-topmost", True)     # selalu di atas
        self.root.attributes("-transparentcolor", TRANSPARENT)
        self.root.config(bg=TRANSPARENT)

        self.sprites = load_sprites()
        all_frames = [f[1] for frames in self.sprites.values() for f in frames]
        self.w = max(f.width() for f in all_frames)          # jendela muat untuk frame terbesar
        self.h = max(f.height() for f in all_frames)

        self.canvas = tk.Canvas(self.root, width=self.w, height=self.h,
                                bg=TRANSPARENT, highlightthickness=0)
        self.canvas.pack()
        self.image_item = self.canvas.create_image(self.w // 2, self.h, anchor="s")

        self.left, self.top, self.right, self.bottom = get_work_area()
        self.ground = self.bottom - self.h + FOOT_PAD
        self.x = random.randint(self.left, self.right - self.w)
        self.y = self.ground
        self.vx = self.vy = 0
        self.dir = random.choice([-1, 1])
        self.ticks = 0                             # jumlah tick sejak mulai
        self.clicks = []                           # waktu klik terakhir (untuk elusan beruntun)
        self.after_turn = None                     # aktivitas setelah balik badan
        self.air_kind = "fall"                     # "hop" (lompat sendiri) atau "fall" (dijatuhkan)
        self.set_state("idle", 60)

        self.press = None                          # posisi mouse saat ditekan
        self.dragging = False
        self.visible = True
        self.closing = False

        self.config = load_config()
        self.speed_name = self.config.get("speed", "Normal")
        self.speed_name = OLD_SPEED_NAMES.get(self.speed_name, self.speed_name)
        if self.speed_name not in SPEEDS:
            self.speed_name = "Normal"
        self.speed_var = tk.StringVar(value=self.speed_name)
        self.auto_var = tk.BooleanVar(value=is_autostart())

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Button-3>", self.show_menu)

        # ikon tray berjalan di thread sendiri; perintahnya dikirim lewat antrean
        self.actions = queue.Queue()
        self.tray = self.create_tray()
        threading.Thread(target=self.tray.run, args=(self.on_tray_ready,), daemon=True).start()

        self.tick()
        self.root.mainloop()

    # ---------- ikon tray & menu ----------
    def create_tray(self):
        do = lambda fn: (lambda icon, item: self.actions.put(fn))
        speed_items = [
            pystray.MenuItem(name, do(lambda n=name: self.set_speed(n)),
                             checked=lambda item, n=name: self.speed_name == n, radio=True)
            for name in SPEEDS
        ]
        menu = pystray.Menu(
            pystray.MenuItem(lambda item: TXT_HIDE if self.visible else TXT_SHOW,
                             do(self.toggle_visible), default=True),
            pystray.MenuItem(TXT_SPEED, pystray.Menu(*speed_items)),
            pystray.MenuItem(TXT_AUTOSTART,
                             do(lambda: self.set_autostart(not self.auto_var.get())),
                             checked=lambda item: self.auto_var.get()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(TXT_QUIT, do(self.quit)),
        )
        return pystray.Icon(APP_NAME, make_icon_image(64), APP_NAME, menu)

    def on_tray_ready(self, icon):
        icon.visible = True
        if not self.config.get("welcomed"):        # kasih tahu letak menu saat pertama kali
            icon.notify(TXT_WELCOME, APP_NAME)
            self.config["welcomed"] = True
            save_config(self.config)

    def show_menu(self, e):
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label=TXT_HIDE, command=self.toggle_visible)
        speed_menu = tk.Menu(menu, tearoff=0)
        for name in SPEEDS:
            speed_menu.add_radiobutton(label=name, value=name, variable=self.speed_var,
                                       command=lambda n=name: self.set_speed(n))
        menu.add_cascade(label=TXT_SPEED, menu=speed_menu)
        menu.add_checkbutton(label=TXT_AUTOSTART, variable=self.auto_var,
                             command=lambda: self.set_autostart(self.auto_var.get()))
        menu.add_separator()
        menu.add_command(label=TXT_QUIT, command=self.quit)
        try:
            menu.tk_popup(e.x_root, e.y_root)
        finally:
            menu.grab_release()

    def toggle_visible(self):
        self.visible = not self.visible
        if self.visible:
            self.root.deiconify()
        else:
            self.root.withdraw()
        self.tray.update_menu()

    def set_speed(self, name):
        self.speed_name = name
        self.speed_var.set(name)
        self.config["speed"] = name
        save_config(self.config)
        self.tray.update_menu()

    def set_autostart(self, enabled):
        try:
            set_autostart(enabled)
        except OSError:
            pass
        self.auto_var.set(is_autostart())
        self.tray.update_menu()

    def quit(self):
        self.closing = True
        self.tray.stop()
        self.root.destroy()

    # ---------- tingkah laku ----------
    def set_state(self, state, duration):
        self.state = state
        self.t = 0
        self.duration = duration

    def frames(self, name):
        return self.sprites.get(name) or self.sprites["idle"]

    def anim_length(self, state):
        name, rate, _ = ANIMS[state]
        return len(self.frames(name)) * rate

    def start(self, state):
        """Mulai aktivitas dengan durasi yang cocok."""
        if state in DURATIONS:
            self.set_state(state, random.randint(*DURATIONS[state]))
        elif state in ANIMS:
            self.set_state(state, self.anim_length(state))
        elif state == "nap":                        # menguap -> rebahan -> tidur
            self.start("yawn")
        elif state == "pounce":                     # kuda-kuda dulu, lalu menerkam
            self.start("pounce_ready")
        elif state == "hop":
            self.set_state("hop", 8)
        else:                                       # pose tunggal: happy / scratch / confused
            self.set_state(state, random.randint(50, 90))

    def turn_then(self, state):
        """Balik badan dengan animasi, lalu lanjut ke aktivitas berikutnya."""
        self.after_turn = state
        self.start("turn")

    def pick_next(self):
        state = random.choices([c for c, _ in CHOICES], weights=[w for _, w in CHOICES])[0]
        if random.random() < 0.35:
            self.turn_then(state)
        else:
            self.start(state)

    def on_state_end(self):
        s = self.state
        if s == "turn":
            self.dir *= -1
            nxt, self.after_turn = self.after_turn or "idle", None
            self.start(nxt)
        elif s == "yawn":
            self.start("lie")
        elif s == "lie":
            self.start("sleep")
        elif s == "sleep":
            self.start("wake")
        elif s == "wake":
            self.start("stretch")
        elif s == "pounce_ready":
            self.start("pounce")
        elif s == "belly":
            self.start("knead")
        elif s == "hop":                            # lompat!
            self.vy = -11
            self.vx = SPEEDS[self.speed_name] * self.dir * 1.5
            self.air_kind = "hop"
            self.set_state("air", 0)
        else:
            self.pick_next()

    def update(self):
        self.ticks += 1
        self.t += 1
        if self.dragging:
            if self.state == "held" and time.monotonic() - self.drag_started > 3:  # diangkat kelamaan -> kesal
                self.state = "angry"
            return

        if self.y < self.ground or self.vy < 0:     # di udara: jatuh / lompat
            if self.state != "air":
                self.air_kind = "fall"
                self.set_state("air", 0)
            self.vy += GRAVITY
            self.y += self.vy
            self.x = max(self.left, min(self.x + self.vx, self.right - self.w))
            if self.y >= self.ground:
                self.y, self.vx, self.vy = self.ground, 0, 0
                self.start("land")
            return

        step = 0
        if self.state in GROUND_MOVES:
            step = SPEEDS[self.speed_name] * (RUN_FACTOR if self.state == "run" else 1)
        elif self.state == "pounce":
            step = SPEEDS[self.speed_name] * 4
        if step:
            self.x += step * self.dir
            if self.x <= self.left or self.x >= self.right - self.w:
                self.x = max(self.left, min(self.x, self.right - self.w))
                if self.state in GROUND_MOVES:      # sampai pinggir layar: balik badan
                    self.turn_then(self.state)
                    return

        if self.t >= self.duration:
            self.on_state_end()

    def current_image(self):
        s = self.state
        if s == "air":
            if self.air_kind == "hop":
                frame = self.frames("jump")[1 if self.vy < 0 else 2]
            else:
                fr = self.frames("fall")
                frame = fr[(self.t // ANIMS["fall"][1]) % len(fr)]
        elif s == "hop":
            frame = self.frames("jump")[0]
        elif s in REACTIONS:
            frame = self.frames(s)[0]
        else:
            name, rate, mode = ANIMS[s]
            frames = self.frames(name)
            i = self.t // rate
            n = len(frames)
            if mode == "loop":
                i %= n
            elif mode == "reverse":
                i = n - 1 - min(i, n - 1)
            else:
                i = min(i, n - 1)
            frame = frames[i]
        return frame[self.dir]

    def tick(self):
        while not self.actions.empty():           # jalankan perintah dari menu tray
            self.actions.get()()
            if self.closing:
                return
        if self.visible:
            self.update()
            self.canvas.itemconfig(self.image_item, image=self.current_image())
            self.root.geometry(f"{self.w}x{self.h}+{int(self.x)}+{int(self.y)}")
            self.root.attributes("-topmost", True)
        self.root.after(1000 // FPS, self.tick)

    # ---------- mouse ----------
    def on_press(self, e):
        self.press = (e.x, e.y, e.x_root, e.y_root)

    def on_drag(self, e):
        if not self.press:
            return
        if not self.dragging:
            if abs(e.x_root - self.press[2]) + abs(e.y_root - self.press[3]) < 6:
                return                              # belum cukup jauh, masih dianggap klik
            self.dragging = True
            self.vx = self.vy = 0
            self.after_turn = None
            self.drag_started = time.monotonic()
            self.set_state("held", 0)
        self.x = e.x_root - self.press[0]
        self.y = min(self.ground, e.y_root - self.press[1])

    def on_release(self, e):
        if self.dragging:
            self.dragging = False
            if self.y >= self.ground:
                self.start("land")
        elif self.state in ("sleep", "lie", "yawn"):  # dibangunkan
            self.set_state("confused", 60)
        else:
            self.clicks = [c for c in self.clicks if self.ticks - c < 4 * FPS] + [self.ticks]
            if len(self.clicks) >= 3:               # dielus terus -> berguling, lalu menguleni
                self.clicks = []
                self.start("belly")
            elif self.state not in ("belly", "knead"):
                self.start("petted")
        self.press = None


if __name__ == "__main__":
    if not already_running():
        Pet()
