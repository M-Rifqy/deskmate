"""
Desktop Pet - kucing ragdoll yang jalan-jalan di atas taskbar Windows.

Jalankan:   pythonw desktop_pet.py   (tanpa jendela console)
Kontrol:
  - Klik kiri + drag    : angkat kucing, lepas -> jatuh lagi
  - Klik kanan kucing   : menu (sembunyikan, kecepatan, jalan otomatis, keluar)
  - Ikon kucing di tray : menu yang sama; klik ikon untuk tampil/sembunyi

Mau pakai gambar sendiri? Taruh file PNG di folder "sprites" (di sebelah script/exe ini):
  sprites/walk_0.png, walk_1.png, ...  (menghadap ke KANAN, background transparan)
  sprites/idle_0.png, idle_1.png, ...  (opsional)
Kalau folder tidak ada, kucing digambar otomatis.
"""
import ctypes
import json
import math
import os
import queue
import random
import sys
import threading
import tkinter as tk
import winreg
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

APP_NAME = "Deskmate"
TRANSPARENT = "#ff00fe"  # warna "kunci" yang dibuat tembus pandang
W, H = 128, 96           # ukuran jendela karakter (px)
SPEEDS = {"Pelan": 1, "Normal": 2, "Cepat": 4}   # px per frame
FPS = 30
GRAVITY = 2

FROZEN = getattr(sys, "frozen", False)           # True kalau dijalankan dari .exe
APP_DIR = Path(sys.executable).parent if FROZEN else Path(__file__).resolve().parent
CONFIG_FILE = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME / "config.json"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

# Warna kucing ragdoll (seal point)
CREAM = "#f4ebdd"
CREAM_SHADE = "#e3d5c1"
WHITE = "#ffffff"
POINT = "#7a5a48"        # telinga, ekor, topeng wajah
POINT_DARK = "#5a4034"
MASK = "#a8876f"
EYE = "#3d8fe0"
PINK = "#f2a7b5"
OUTLINE = "#c9b49a"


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
    """Ikon wajah kucing ragdoll (dipakai untuk tray dan file .ico)."""
    s = size / 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    p = lambda *xy: [v * s for v in xy]
    d.polygon(p(6, 30, 10, 2, 28, 16), fill=POINT)                 # telinga kiri
    d.polygon(p(58, 30, 54, 2, 36, 16), fill=POINT)                # telinga kanan
    d.polygon(p(11, 22, 12, 9, 22, 16), fill=PINK)
    d.polygon(p(53, 22, 52, 9, 42, 16), fill=PINK)
    d.ellipse(p(4, 10, 60, 62), fill=CREAM)                        # kepala
    d.ellipse(p(12, 20, 52, 54), fill=MASK)                        # topeng wajah
    d.polygon(p(32, 30, 18, 58, 46, 58), fill=WHITE)               # moncong putih
    d.ellipse(p(22, 46, 42, 60), fill=WHITE)
    for ex in (21, 43):                                            # mata biru
        d.ellipse(p(ex - 6, 28, ex + 6, 40), fill=EYE)
        d.ellipse(p(ex - 2, 29, ex + 2, 39), fill="#10213a")
    d.polygon(p(28, 44, 36, 44, 32, 49), fill=PINK)                # hidung
    return img


class Pet:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)          # tanpa border/title bar
        self.root.attributes("-topmost", True)     # selalu di atas
        self.root.attributes("-transparentcolor", TRANSPARENT)
        self.root.config(bg=TRANSPARENT)

        self.canvas = tk.Canvas(self.root, width=W, height=H,
                                bg=TRANSPARENT, highlightthickness=0)
        self.canvas.pack()

        self.left, self.top, self.right, self.bottom = get_work_area()
        self.ground = self.bottom - H
        self.x = random.randint(self.left, self.right - W)
        self.y = self.ground
        self.vy = 0
        self.dir = random.choice([-1, 1])
        self.state = "walk"                        # walk | idle | sleep
        self.state_timer = random.randint(90, 240)
        self.frame = 0
        self.dragging = False
        self.visible = True
        self.closing = False

        self.config = load_config()
        self.speed_name = self.config.get("speed", "Normal")
        if self.speed_name not in SPEEDS:
            self.speed_name = "Normal"
        self.speed_var = tk.StringVar(value=self.speed_name)
        self.auto_var = tk.BooleanVar(value=is_autostart())

        self.sprites = self.load_sprites()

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
            pystray.MenuItem(lambda item: "Sembunyikan" if self.visible else "Tampilkan",
                             do(self.toggle_visible), default=True),
            pystray.MenuItem("Kecepatan", pystray.Menu(*speed_items)),
            pystray.MenuItem("Jalan otomatis saat Windows menyala",
                             do(lambda: self.set_autostart(not self.auto_var.get())),
                             checked=lambda item: self.auto_var.get()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Keluar", do(self.quit)),
        )
        return pystray.Icon(APP_NAME, make_icon_image(64), APP_NAME, menu)

    def on_tray_ready(self, icon):
        icon.visible = True
        if not self.config.get("welcomed"):        # kasih tahu letak menu saat pertama kali
            icon.notify("Kucingmu sudah jalan! Klik kanan kucing atau ikon ini untuk pengaturan.", APP_NAME)
            self.config["welcomed"] = True
            save_config(self.config)

    def show_menu(self, e):
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Sembunyikan", command=self.toggle_visible)
        speed_menu = tk.Menu(menu, tearoff=0)
        for name in SPEEDS:
            speed_menu.add_radiobutton(label=name, value=name, variable=self.speed_var,
                                       command=lambda n=name: self.set_speed(n))
        menu.add_cascade(label="Kecepatan", menu=speed_menu)
        menu.add_checkbutton(label="Jalan otomatis saat Windows menyala", variable=self.auto_var,
                             command=lambda: self.set_autostart(self.auto_var.get()))
        menu.add_separator()
        menu.add_command(label="Keluar", command=self.quit)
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

    # ---------- sprite dari file (opsional) ----------
    def load_sprites(self):
        folder = APP_DIR / "sprites"
        if not folder.is_dir():
            return None
        sprites = {}
        for name in ("walk", "idle"):
            files = sorted(folder.glob(f"{name}_*.png"))
            if not files:
                continue
            right = [tk.PhotoImage(file=str(f)) for f in files]
            left = []                              # versi cermin untuk jalan ke kiri
            for img in right:
                w, h = img.width(), img.height()
                flipped = tk.PhotoImage(width=w, height=h)
                for yy in range(h):
                    for xx in range(w):
                        if not img.transparency_get(xx, yy):
                            r, g, b = img.get(xx, yy)
                            flipped.put(f"#{r:02x}{g:02x}{b:02x}", (w - 1 - xx, yy))
                left.append(flipped)
            sprites[name] = {1: right, -1: left}
        return sprites or None

    # ---------- helper gambar (otomatis dicerminkan sesuai arah) ----------
    def mx(self, x):
        return x if self.dir == 1 else W - x

    def oval(self, x1, y1, x2, y2, **kw):
        a, b = sorted((self.mx(x1), self.mx(x2)))
        self.canvas.create_oval(a, y1, b, y2, **kw)

    def poly(self, pts, **kw):
        flat = []
        for x, y in pts:
            flat += [self.mx(x), y]
        self.canvas.create_polygon(flat, **kw)

    def line(self, pts, **kw):
        flat = []
        for x, y in pts:
            flat += [self.mx(x), y]
        self.canvas.create_line(flat, **kw)

    # ---------- gambar kucing ragdoll (menghadap kanan, lalu dicerminkan) ----------
    def draw_cat(self):
        self.canvas.delete("all")
        sleeping = self.state == "sleep" and not self.dragging
        walking = self.state == "walk" and not self.dragging
        t = self.frame

        if sleeping:
            self.draw_sleeping(t)
            return

        step = math.sin(t * 0.35) * 6 if walking else 0
        bob = abs(math.sin(t * 0.35)) * 1.5 if walking else 0
        dangle = 8 if self.dragging else 0           # kaki menggantung saat diangkat
        sway = math.sin(t * 0.12) * 6                # ekor bergoyang

        # ekor (lebat, gelap) di belakang
        self.line([(32, 60 - bob), (18, 54 + sway * 0.3), (10, 40 + sway), (14, 26 + sway)],
                  width=13, fill=POINT, capstyle="round", smooth=True)
        self.line([(30, 60 - bob), (17, 52 + sway * 0.3), (11, 40 + sway)],
                  width=7, fill=POINT_DARK, capstyle="round", smooth=True)

        # kaki belakang (sisi jauh, sedikit gelap)
        for lx, ph in ((44, -1), (84, 1)):
            s = step * ph
            self.line([(lx, 70 - bob), (lx - s, 90 + dangle)], width=10, fill=CREAM_SHADE, capstyle="round")

        # badan
        self.oval(26, 46 - bob, 96, 80 - bob, fill=CREAM, outline=OUTLINE, width=1)
        # punggung sedikit lebih gelap (khas ragdoll)
        self.oval(34, 46 - bob, 86, 60 - bob, fill=CREAM_SHADE, outline="")
        # bulu dada putih
        self.oval(80, 50 - bob, 102, 80 - bob, fill=WHITE, outline="")

        # kaki depan (sisi dekat, kaus kaki putih)
        for lx, ph in ((38, 1), (78, -1)):
            s = step * ph
            self.line([(lx, 70 - bob), (lx - s, 90 + dangle)], width=11, fill=WHITE, capstyle="round")
            self.oval(lx - s - 5, 86 + dangle, lx - s + 5, 93 + dangle, fill=WHITE, outline=OUTLINE)

        self.draw_head(hx=0, hy=-bob, eyes_closed=(t % 100) < 4)

    def draw_head(self, hx=0, hy=0, eyes_closed=False):
        # telinga
        self.poly([(84 + hx, 30 + hy), (86 + hx, 8 + hy), (99 + hx, 22 + hy)], fill=POINT, outline=POINT_DARK)
        self.poly([(100 + hx, 21 + hy), (108 + hx, 6 + hy), (113 + hx, 27 + hy)], fill=POINT, outline=POINT_DARK)
        self.poly([(88 + hx, 26 + hy), (88 + hx, 14 + hy), (95 + hx, 22 + hy)], fill=PINK, outline="")
        # kepala
        self.oval(80 + hx, 16 + hy, 118 + hx, 54 + hy, fill=CREAM, outline=OUTLINE)
        # topeng wajah (seal point)
        self.oval(92 + hx, 22 + hy, 120 + hx, 50 + hy, fill=MASK, outline="")
        # moncong putih (huruf V terbalik khas ragdoll)
        self.poly([(104 + hx, 34 + hy), (98 + hx, 52 + hy), (119 + hx, 52 + hy), (119 + hx, 40 + hy)],
                  fill=WHITE, outline="", smooth=True)
        # pipi berbulu
        self.oval(80 + hx, 38 + hy, 96 + hx, 56 + hy, fill=CREAM, outline="")
        # mata biru
        if eyes_closed:
            self.line([(103 + hx, 33 + hy), (108 + hx, 35 + hy), (113 + hx, 33 + hy)], width=2, fill=POINT_DARK, smooth=True)
        else:
            self.oval(103 + hx, 28 + hy, 113 + hx, 38 + hy, fill=EYE, outline=POINT_DARK)
            self.oval(107 + hx, 29 + hy, 111 + hx, 37 + hy, fill="#10213a", outline="")
            self.oval(105 + hx, 29 + hy, 107 + hx, 31 + hy, fill=WHITE, outline="")
        # hidung & mulut
        self.poly([(115 + hx, 41 + hy), (119 + hx, 41 + hy), (117 + hx, 44 + hy)], fill=PINK, outline="")
        self.line([(117 + hx, 44 + hy), (117 + hx, 47 + hy), (114 + hx, 49 + hy)], width=1, fill=POINT_DARK)
        # kumis
        for dy in (-2, 2):
            self.line([(110 + hx, 45 + hy), (126 + hx, 43 + hy + dy * 2)], width=1, fill="#bfb3a5")

    def draw_sleeping(self, t):
        breathe = math.sin(t * 0.08) * 1.5
        # badan rebahan
        self.oval(22, 56 - breathe, 100, 92, fill=CREAM, outline=OUTLINE)
        self.oval(30, 56 - breathe, 90, 72 - breathe, fill=CREAM_SHADE, outline="")
        # ekor melingkar di depan badan
        self.line([(24, 76), (34, 88), (60, 90), (84, 86)], width=10, fill=POINT, capstyle="round", smooth=True)
        # kepala diletakkan rendah, mata tertutup
        self.draw_head(hx=-6, hy=34, eyes_closed=True)
        # zzz
        z = (t // 15) % 3
        for i in range(z + 1):
            self.canvas.create_text(self.mx(70 + i * 9), 44 - i * 12, text="z",
                                    fill="#7a8fb5", font=("Segoe UI", 8 + i * 2, "bold"))

    def draw_sprite(self):
        name = "walk" if (self.state == "walk" and "walk" in self.sprites) else (
            "idle" if "idle" in self.sprites else "walk")
        frames = self.sprites[name][self.dir]
        img = frames[(self.frame // 5) % len(frames)]
        self.canvas.delete("all")
        self.canvas.create_image(W // 2, H, image=img, anchor="s")

    # ---------- logika ----------
    def tick(self):
        while not self.actions.empty():           # jalankan perintah dari menu tray
            self.actions.get()()
            if self.closing:
                return
        self.frame += 1
        if not self.visible:
            self.root.after(1000 // FPS, self.tick)
            return
        if not self.dragging:
            if self.y < self.ground:              # sedang jatuh
                self.vy += GRAVITY
                self.y = min(self.ground, self.y + self.vy)
            else:
                self.vy = 0
                self.state_timer -= 1
                if self.state_timer <= 0:         # ganti aktivitas secara acak
                    self.state = random.choices(["walk", "idle", "sleep"], weights=[5, 3, 2])[0]
                    if random.random() < 0.3:
                        self.dir *= -1
                    self.state_timer = random.randint(300, 600) if self.state == "sleep" else random.randint(90, 300)
                if self.state == "walk":
                    self.x += SPEEDS[self.speed_name] * self.dir
                    if self.x <= self.left or self.x >= self.right - W:
                        self.dir *= -1            # balik arah di pinggir layar
                        self.x = max(self.left, min(self.x, self.right - W))

        if self.sprites:
            self.draw_sprite()
        else:
            self.draw_cat()
        self.root.geometry(f"{W}x{H}+{int(self.x)}+{int(self.y)}")
        self.root.attributes("-topmost", True)
        self.root.after(1000 // FPS, self.tick)

    def on_press(self, e):
        self.dragging = True
        self.state = "idle"                       # bangun kalau diangkat
        self.state_timer = 60
        self.off = (e.x, e.y)

    def on_drag(self, e):
        self.x = self.root.winfo_pointerx() - self.off[0]
        self.y = min(self.ground, self.root.winfo_pointery() - self.off[1])

    def on_release(self, e):
        self.dragging = False


if __name__ == "__main__":
    if not already_running():
        Pet()
