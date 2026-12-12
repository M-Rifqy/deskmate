"""
Deskmate - kucing ragdoll yang jalan-jalan di atas taskbar Windows.

Jalankan:   pythonw desktop_pet.py   (tanpa jendela console)
Kontrol:
  - Klik kucing         : dia senang (muncul hati)
  - Klik kiri + drag    : angkat kucing, lepas -> jatuh lagi
  - Klik kanan kucing   : menu (sembunyikan, kecepatan, jalan otomatis, keluar)
  - Ikon kucing di tray : menu yang sama; klik ikon untuk tampil/sembunyi

Gambar kucing ada di folder "sprites" (dibuat dari assets/spritesheet.webp oleh
tools/slice_sprites.py). Semua frame menghadap ke KANAN dan berukuran sama.
"""
import ctypes
import json
import os
import queue
import random
import sys
import threading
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

# state -> (nama sprite, tick per frame, mode putar: loop | once | reverse | hold)
ANIMS = {
    "idle":  ("idle", 9, "loop"),
    "walk":  ("walk", 6, "loop"),
    "run":   ("run", 3, "loop"),
    "sit":   ("sit", 14, "loop"),
    "look":  ("look", 25, "once"),
    "lie":   ("lie", 10, "once"),
    "sleep": ("sleep", 1, "hold"),
    "wake":  ("lie", 8, "reverse"),
    "hop":   ("jump", 1, "hold"),          # ancang-ancang (jump_0)
    "land":  ("jump", 1, "hold"),          # mendarat (jump_3), frame dipilih manual
}
# aktivitas acak saat kucing bebas: (state, bobot)
CHOICES = [("walk", 30), ("run", 5), ("idle", 15), ("sit", 15), ("look", 8),
           ("lie", 7), ("hop", 4), ("happy", 3), ("scratch", 3), ("confused", 2)]
REACTIONS = {"happy", "scratch", "confused", "love", "surprised", "angry"}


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
        sample = self.sprites["idle"][0][1]
        self.w, self.h = sample.width(), sample.height()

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

    def pick_next(self):
        state = random.choices([c for c, _ in CHOICES], weights=[w for _, w in CHOICES])[0]
        if random.random() < 0.35:
            self.dir *= -1
        if state == "walk":
            self.set_state("walk", random.randint(90, 300))
        elif state == "run":
            self.set_state("run", random.randint(30, 90))
        elif state == "idle":
            self.set_state("idle", random.randint(90, 200))
        elif state == "sit":
            self.set_state("sit", random.randint(150, 320))
        elif state in ("look", "lie"):
            self.set_state(state, self.anim_length(state))
        elif state == "hop":
            self.set_state("hop", 8)
        else:                                       # happy / scratch / confused
            self.set_state(state, random.randint(50, 90))

    def on_state_end(self):
        if self.state == "lie":
            self.set_state("sleep", random.randint(400, 900))
        elif self.state == "sleep":
            self.set_state("wake", self.anim_length("wake"))
        elif self.state == "wake":
            self.set_state("sit", random.randint(90, 180))
        elif self.state == "hop":                   # lompat!
            self.vy = -11
            self.vx = SPEEDS[self.speed_name] * self.dir * 1.5
            self.set_state("air", 0)
        else:
            self.pick_next()

    def update(self):
        self.t += 1
        if self.dragging:
            if self.t == 90:                         # diangkat kelamaan -> kesal
                self.state = "angry"
            return

        if self.y < self.ground or self.vy < 0:     # di udara: jatuh / lompat
            if self.state != "air":
                self.set_state("air", 0)
            self.vy += GRAVITY
            self.y += self.vy
            self.x = max(self.left, min(self.x + self.vx, self.right - self.w))
            if self.y >= self.ground:
                self.y, self.vx, self.vy = self.ground, 0, 0
                self.set_state("land", 10)
            return

        if self.state in ("walk", "run"):
            step = SPEEDS[self.speed_name] * (RUN_FACTOR if self.state == "run" else 1)
            self.x += step * self.dir
            if self.x <= self.left or self.x >= self.right - self.w:
                self.dir *= -1                       # balik arah di pinggir layar
                self.x = max(self.left, min(self.x, self.right - self.w))

        if self.t >= self.duration:
            self.on_state_end()

    def current_image(self):
        s = self.state
        if s == "air":
            frame = self.frames("jump")[1 if self.vy < 0 else 2]
        elif s == "hop":
            frame = self.frames("jump")[0]
        elif s == "land":
            frame = self.frames("jump")[-1]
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
            self.set_state("surprised", 0)
        self.x = e.x_root - self.press[0]
        self.y = min(self.ground, e.y_root - self.press[1])

    def on_release(self, e):
        if self.dragging:
            self.dragging = False
            if self.y >= self.ground:
                self.set_state("land", 10)
        elif self.state in ("sleep", "lie"):        # dibangunkan
            self.set_state("confused", 60)
        else:                                       # dielus
            self.set_state("love", 60)
        self.press = None


if __name__ == "__main__":
    if not already_running():
        Pet()
