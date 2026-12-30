"""Aplikasi utama: jendela kucing, ikon tray, menu, pengingat, dan loop 30 fps."""
import os
import queue
import random
import threading
import time
import tkinter as tk
import webbrowser

import pystray
from PIL import ImageTk

from .. import APP_NAME, VERSION, updates, winapi
from ..brain import FPS, Opts
from ..config import MAX_CATS, SIZES, SPEEDS, Config
from ..i18n import tr
from ..paths import DATA_DIR, FROZEN
from ..reminders import Reminders
from ..sound import Sound
from ..sprites import available_skins, icon_image
from ..world import World
from .settings import SettingsWindow
from .views import Bubble, CatView, PropView, SpriteSet


CALM = {"sleep", "pillow", "sit", "focus", "edge_sit", "box", "sign"}


class Item:
    """Satu baris menu; dipakai untuk menu tray (pystray) dan menu klik kanan (tk)."""

    def __init__(self, label, action=None, checked=None, radio=False, default=False, sub=None):
        self.label, self.action, self.checked = label, action, checked
        self.radio, self.default, self.sub = radio, default, sub


SEP = None


class App:
    def __init__(self):
        winapi.set_dpi_aware()
        self.cfg = Config.load()
        self.pid = os.getpid()
        self.rng = random.Random()
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title(APP_NAME)
        self.icon_photo = ImageTk.PhotoImage(icon_image(64))
        self.root.iconphoto(True, self.icon_photo)

        self.world = World()
        self.refresh_monitors()
        self.refresh_windows()
        self.opts = Opts()
        self.sync_opts()
        self.sound = Sound()
        self.reminders = Reminders()
        self.pending = []                                   # pengingat yang menunggu ditampilkan
        self.actions = queue.Queue()                        # perintah dari thread tray
        self.cache = {}
        self.cats, self.props, self.bubbles = [], {}, {}
        self.user_visible = self.shown = True
        self.fullscreen = False
        self.cursor_hist = []
        self.settings_win = None
        self.closing = self.leaving = False
        self.update_info = None                     # (tag, halaman rilis, url installer) kalau ada versi baru
        self.updating = False
        self.autostart = winapi.is_autostart()
        self.tray_title = APP_NAME
        self.n = 0
        self.timers = {}
        self.last = time.monotonic()

        self.rebuild_cats()
        if self.cats:                                       # sapa saat dibuka
            self.cats[0].brain.command("do", state="hello")
            self.say(self.cats[0], self.t("hello"), 3)

        self.tray = pystray.Icon(APP_NAME, icon_image(64), APP_NAME,
                                 pystray.Menu(*self.tray_items(self.menu_spec())))
        threading.Thread(target=self.tray.run, args=(self.on_tray_ready,), daemon=True).start()
        if self.cfg["check_updates"] and time.time() - self.cfg["last_update_check"] > 86400:
            self.check_updates(manual=False)
        self.tick()
        self.root.mainloop()

    # ---------- bantuan ----------
    def t(self, key, **kw):
        return tr(self.cfg["language"], key, **kw)

    @property
    def scale(self):
        return SIZES[self.cfg["size"]]

    def sync_opts(self):
        self.opts.speed = SPEEDS[self.cfg["speed"]]
        self.opts.chase = self.cfg["chase_cursor"]
        self.opts.follow = self.cfg["follow_cursor"]
        self.opts.climb = self.cfg["climb_windows"]
        self.opts.afk = self.cfg["afk_sleep"]

    def sprite_set(self, skin):
        key = (skin, self.scale)
        if key not in self.cache:
            self.cache[key] = SpriteSet(skin, self.scale)
        return self.cache[key]

    def rebuild_cats(self):
        """Buat ulang semua kucing (setelah ganti ukuran / skin / jumlah), posisinya dipertahankan."""
        old = [(cv.brain.center, cv.brain.feet, cv.brain.dir) for cv in self.cats]
        for cv in list(self.cats):
            self.remove_prop(cv)
            self.close_bubble(cv)
            cv.destroy()
        self.cats = []
        self.cache = {}
        skins = available_skins() or ["ragdoll"]
        main = self.cfg["skin"] if self.cfg["skin"] in skins else skins[0]
        order = [main] + [s for s in skins if s != main]
        for i in range(self.cfg["cats"]):
            pos = old[i] if i < len(old) else None
            cv = CatView(self, self.sprite_set(order[i % len(order)]), pos, primary=(i == 0))
            cv.brain.follow_offset = (0, -95, 95)[i % 3]          # ikuti kursor berdampingan
            if not self.shown:
                cv.top.withdraw()
            self.cats.append(cv)

    # ---------- loop utama ----------
    def tick(self):
        if self.closing:
            return
        started = now = time.monotonic()
        dt, self.last = min(now - self.last, 5.0), now
        while True:                                         # perintah dari menu tray
            try:
                action = self.actions.get_nowait()
            except queue.Empty:
                break
            self.run_action(action)
            if self.closing:
                return
        self.n += 1
        if self.due("monitors", 2.0, now):
            self.refresh_monitors()                         # resolusi / DPI / taskbar berubah
        if self.due("system", 0.5, now):
            self.world.idle = winapi.idle_seconds()
            self.world.hour = time.localtime().tm_hour
            self.fullscreen = self.cfg["hide_fullscreen"] and winapi.foreground_fullscreen(self.pid)
        self.world.now = now

        visible = self.user_visible and not self.fullscreen
        if visible != self.shown:
            self.set_shown(visible)
        self.pending += self.reminders.tick(dt, self.world.idle, self.cfg)
        if self.due("tray", 1.0, now):
            self.update_tray_title()

        if visible:
            if self.due("windows", self.window_scan_interval(), now):
                self.refresh_windows()
            self.track_cursor(now)
            if self.pending and not self.leaving:
                self.fire(self.pending.pop(0))
            # semua kucing diam (tidur/duduk): cukup 10x per detik, logika tetap 3 langkah
            calm = all(cv.brain.state in CALM and not cv.drag for cv in self.cats) \
                and not self.bubbles and not self.pending
            steps = 3 if calm else 1
            for cv in list(self.cats):
                for _ in range(steps):
                    cv.brain.update(self.world)
                self.handle_events(cv)
                cv.render()
                self.follow(cv, now)
            if self.due("social", 1.5, now):
                self.social()
            if self.due("topmost", 0.33, now):
                for cv in self.cats:                        # tetap di atas taskbar
                    cv.top.attributes("-topmost", True)
            delay = max(5, int(1000 * steps / FPS - (time.monotonic() - started) * 1000))
        else:
            delay = 250                                     # tersembunyi: hemat CPU
        self.root.after(delay, self.tick)

    def due(self, name, interval, now):
        """True kalau tugas berkala `name` sudah waktunya dijalankan lagi."""
        if now - self.timers.get(name, -1e9) >= interval:
            self.timers[name] = now
            return True
        return False

    def refresh_monitors(self):
        mons = winapi.monitors()
        if mons != self.world.monitors:
            self.world.update(monitors=mons)

    def window_scan_interval(self):
        """Pindai jendela lain secepat yang perlu saja (pemindaian ~1% CPU kalau 10x/detik)."""
        brains = [cv.brain for cv in self.cats]
        if any(b.on_roof or b.state in ("climb", "air") or b.dragging for b in brains):
            return 0.1                                      # ikut bergeser bersama jendela
        if any(b.state in ("walk", "run") for b in brains):
            return 0.5                                      # cari jendela untuk dipanjat
        return 2.0

    def refresh_windows(self):
        wins = winapi.top_windows(self.pid) if self.cfg["climb_windows"] else []
        if wins != self.world.windows:
            self.world.update(windows=wins)

    def track_cursor(self, now):
        if not (self.cfg["chase_cursor"] or self.cfg["follow_cursor"]):
            self.world.cursor, self.world.cursor_moving = None, False
            return
        pos = winapi.cursor_pos()
        self.world.cursor = pos
        if pos is None:
            return
        self.cursor_hist = [(t, p) for t, p in self.cursor_hist if now - t < 0.5] + [(now, pos)]
        (_, a), (_, b) = self.cursor_hist[0], self.cursor_hist[-1]
        self.world.cursor_moving = abs(a[0] - b[0]) + abs(a[1] - b[1]) > 25

    def set_shown(self, visible):
        self.shown = visible
        wins = [cv.top for cv in self.cats] + [p.top for p in self.props.values() if not p.hidden]
        wins += [b.top for b in self.bubbles.values() if not b.closed]
        for w in wins:
            if visible:
                w.deiconify()
            else:
                w.withdraw()
        for cv in self.cats:
            cv.last_pos = None

    def handle_events(self, cv):
        b = cv.brain
        for kind, arg in b.events:
            if kind == "sound" and self.cfg["sound"]:
                self.sound.play(arg)
            elif kind in ("done", "cancel"):
                self.remove_prop(cv)
            elif kind == "dismissed":
                self.close_bubble(cv)
            elif kind == "focus_click" and self.reminders.pomodoro:
                key = "focus_left" if self.reminders.pomodoro == "focus" else "break_start"
                mins = max(1, round(self.reminders.remaining / 60))
                self.say(cv, self.t(key, min=mins), 3)
        b.events.clear()
        prop = self.props.get(cv)
        if prop is not None and b.state == prop.then:        # frame-nya sudah memuat properti
            prop.hide()

    def follow(self, cv, now):
        bub = self.bubbles.get(cv)
        if bub is None:
            return
        if bub.expired(now):
            self.close_bubble(cv)
        else:
            bub.place(cv.brain.center, cv.brain.y + cv.sprites.h * 0.2, self.world.bounds())

    def say(self, cv, text, seconds, on_click=None):
        self.close_bubble(cv)
        self.bubbles[cv] = Bubble(self.root, text, seconds, on_click, self.scale)
        if not self.shown:
            self.bubbles[cv].top.withdraw()
        self.follow(cv, time.monotonic())
        if self.cfg["sound"]:
            self.sound.play("pop")

    def close_bubble(self, cv):
        bub = self.bubbles.pop(cv, None)
        if bub is not None:
            bub.close()

    def remove_prop(self, cv):
        prop = self.props.pop(cv, None)
        if prop is not None:
            prop.destroy()

    def social(self):
        """Dua kucing yang berdekatan kadang saling menyapa / kejar-kejaran."""
        free = [cv for cv in self.cats if cv.brain.free and cv.brain.support is not None]
        for i, a in enumerate(free):
            for b in free[i + 1:]:
                A, B = a.brain, b.brain
                if A.support.key != B.support.key or abs(A.center - B.center) > 150 * self.scale:
                    continue
                if self.rng.random() > 0.35:
                    continue
                d = 1 if B.center > A.center else -1
                kind = self.rng.choice(["greet", "chase", "sniff"])
                if kind == "greet":
                    A.command("do", state="meow", direction=d, duration=60)
                    B.command("do", state="petted", direction=-d)
                elif kind == "chase":
                    A.command("do", state="run", direction=-d, duration=60)
                    B.command("do", state="run", direction=-d, duration=75)
                else:
                    A.command("do", state="sit", direction=d, duration=90)
                    B.command("do", state="sit", direction=-d, duration=90)
                return

    # ---------- pengingat & Pomodoro ----------
    def fire(self, ev):
        if not self.cats:
            return
        cv = self.cats[0]
        b = cv.brain
        if ev[0] == "break":
            b.command("do", state="sign", duration=20 * FPS)
            self.say(cv, self.t("break"), 20)
        elif ev[0] == "water":
            b.command("do", state="drink")
            self.say(cv, self.t("water"), 6)
        elif ev == ("pomodoro", "break"):
            b.command("do", state="celebrate")
            self.say(cv, self.t("break_start", min=self.cfg["pomodoro_break"]), 8)
            self.notify(self.t("break_start", min=self.cfg["pomodoro_break"]))
        elif ev == ("pomodoro", "focus"):
            b.command("do", state="focus", duration=-1)
            self.say(cv, self.t("back_to_work"), 6)
            self.notify(self.t("back_to_work"))

    def toggle_pomodoro(self):
        if not self.cats:
            return
        cv = self.cats[0]
        if self.reminders.pomodoro:
            self.reminders.stop_pomodoro()
            cv.brain.command("free")
            self.say(cv, self.t("pomodoro_stopped"), 3)
        else:
            self.reminders.start_pomodoro(self.cfg)
            cv.brain.command("do", state="focus", duration=-1)
            self.say(cv, self.t("focus_start", min=self.cfg["pomodoro_focus"]), 5)
        self.update_tray_title()

    def update_tray_title(self):
        r = self.reminders
        if r.pomodoro:
            key = "tray_focus" if r.pomodoro == "focus" else "tray_break"
            title = f"{APP_NAME} - {self.t(key, time=r.time_left())}"
        else:
            title = APP_NAME
        if title != self.tray_title:
            self.tray_title = title
            self.tray.title = title

    # ---------- makan & main ----------
    def give(self, prop, then):
        """Taruh properti di lantai, kucing datang lalu makan / main / masuk kardus."""
        if not self.cats:
            return
        cv = next((c for c in self.cats if c.brain.free), self.cats[0])
        b = cv.brain
        self.remove_prop(cv)
        b.cancel_task()
        b.events.clear()
        floor = self.world.nearest_floor(b.center)
        k = self.scale
        side = self.rng.choice([-1, 1])
        dist = self.rng.uniform(160, 320) * k
        m = 90 * k
        px = b.center + side * dist
        if not floor.left + m <= px <= floor.right - m:
            px = b.center - side * dist
        px = min(max(px, floor.left + m), floor.right - m)
        photo, size = cv.sprites.prop(prop)
        self.props[cv] = PropView(self.root, photo, size, px, floor.y, then)
        if not self.shown:
            self.props[cv].hide()
        face = 1 if px >= b.center else -1
        b.command("goto", target=px - face * cv.sprites.w * 0.22, then=then, face=face,
                  run=abs(px - b.center) > 250 * k)

    def feed(self):
        self.give("food", "eat")

    def play(self):
        self.give("yarn", "yarn")

    def box(self):
        self.give("box", "box")

    # ---------- menu ----------
    def menu_spec(self):
        T, c = self.t, self.cfg

        def radio(key, values, label):
            return [Item(lambda v=v: label(v), lambda v=v: self.set_option(key, v),
                         checked=lambda v=v: c[key] == v, radio=True) for v in values]

        return [
            Item(lambda: T("hide") if self.user_visible else T("show"), self.toggle_visible, default=True),
            SEP,
            Item(lambda: T("feed"), self.feed),
            Item(lambda: T("play"), self.play),
            Item(lambda: T("box"), self.box),
            Item(lambda: T("pomodoro_stop") if self.reminders.pomodoro else T("pomodoro_start"),
                 self.toggle_pomodoro),
            Item(lambda: T("follow"), lambda: self.set_option("follow_cursor", not c["follow_cursor"]),
                 checked=lambda: c["follow_cursor"]),
            SEP,
            Item(lambda: T("speed"), sub=radio("speed", SPEEDS, lambda v: T("speed_" + v))),
            Item(lambda: T("size"), sub=radio("size", SIZES, lambda v: T("size_" + v))),
            Item(lambda: T("cats"), sub=radio("cats", range(1, MAX_CATS + 1), str)),
            Item(lambda: T("settings"), self.open_settings),
            Item(lambda: T("autostart"), self.toggle_autostart, checked=lambda: self.autostart),
            SEP,
            Item(lambda: T("install_update", version=self.update_info[0]) if self.update_info
                 else T("check_updates"),
                 lambda: self.install_update() if self.update_info else self.check_updates(manual=True)),
            Item(lambda: T("quit"), self.quit),
        ]

    def tray_items(self, spec):
        out = []
        for it in spec:
            if it is SEP:
                out.append(pystray.Menu.SEPARATOR)
                continue
            text = (lambda f: lambda item: f())(it.label)
            if it.sub:
                out.append(pystray.MenuItem(text, pystray.Menu(*self.tray_items(it.sub))))
                continue
            act = (lambda a: lambda icon, item: self.actions.put(a))(it.action)
            chk = (lambda f: lambda item: f())(it.checked) if it.checked else None
            out.append(pystray.MenuItem(text, act, checked=chk, radio=it.radio, default=it.default))
        return out

    def tk_menu(self, spec, parent):
        menu = tk.Menu(parent, tearoff=0)
        radio_var = None
        for it in spec:
            if it is SEP:
                menu.add_separator()
                continue
            label = it.label()
            if it.sub:
                menu.add_cascade(label=label, menu=self.tk_menu(it.sub, menu))
                continue
            cmd = (lambda a: lambda: self.run_action(a))(it.action)
            if it.radio:
                if radio_var is None:
                    radio_var = tk.StringVar(master=menu)
                    self._menu_vars.append(radio_var)
                if it.checked():
                    radio_var.set(label)
                menu.add_radiobutton(label=label, value=label, variable=radio_var, command=cmd)
            elif it.checked:
                var = tk.BooleanVar(master=menu, value=it.checked())
                self._menu_vars.append(var)
                menu.add_checkbutton(label=label, variable=var, command=cmd)
            else:
                menu.add_command(label=label, command=cmd)
        return menu

    def show_menu(self, e):
        self._menu_vars = []
        menu = self.tk_menu(self.menu_spec(), self.root)
        try:
            menu.tk_popup(e.x_root, e.y_root)
        finally:
            menu.grab_release()

    def run_action(self, action):
        action()
        if not self.closing:
            self.tray.update_menu()

    def on_tray_ready(self, icon):
        icon.visible = True
        if not self.cfg["welcomed"]:                        # kasih tahu letak menu saat pertama kali
            icon.notify(self.t("welcome"), APP_NAME)
            self.cfg.set("welcomed", True)

    def notify(self, text):
        try:
            self.tray.notify(text, APP_NAME)
        except Exception:
            pass

    # ---------- aksi menu ----------
    def toggle_visible(self):
        self.user_visible = not self.user_visible

    def set_option(self, key, value):
        if self.cfg[key] == value:
            return
        self.cfg.set(key, value)
        self.sync_opts()
        if key in ("size", "skin", "cats"):
            self.rebuild_cats()

    def toggle_autostart(self):
        try:
            winapi.set_autostart(not self.autostart)
        except OSError:
            pass
        self.autostart = winapi.is_autostart()

    def open_settings(self):
        if self.settings_win is not None:
            self.settings_win.lift()
        else:
            self.settings_win = SettingsWindow(self)

    def apply_settings(self, new, autostart):
        rebuild = any(new[k] != self.cfg[k] for k in ("size", "skin", "cats"))
        for key, value in new.items():
            self.cfg[key] = value
        self.cfg.save()
        self.sync_opts()
        if not self.cfg["climb_windows"]:
            self.world.update(windows=[])
        if rebuild:
            self.rebuild_cats()
        if autostart != self.autostart:
            self.toggle_autostart()
        self.tray.update_menu()

    def check_updates(self, manual):
        def work():
            try:
                res = ("ok",) + updates.fetch_latest()
            except Exception:
                res = ("error",)
            self.actions.put(lambda: self.on_update_result(res, manual))
        threading.Thread(target=work, daemon=True).start()

    def on_update_result(self, res, manual):
        self.cfg.set("last_update_check", int(time.time()))
        cv = self.cats[0] if self.cats else None
        if res[0] == "ok" and updates.is_newer(res[1]):
            self.update_info = res[1:]
            self.tray.update_menu()                 # menu: "Check for updates" -> "Install update"
            text = self.t("update_available", version=res[1])
            if cv:
                self.say(cv, text, 20, on_click=self.install_update)
            self.notify(text)
        elif manual:
            text = self.t("up_to_date", version=VERSION) if res[0] == "ok" else self.t("update_failed")
            if cv:
                self.say(cv, text, 5)
            if not self.shown:
                self.notify(text)

    def install_update(self):
        """Unduh installer versi terbaru, lalu pasang diam-diam dan buka lagi Deskmate."""
        if self.updating or not self.update_info:
            return
        tag, page, asset = self.update_info
        if not (FROZEN and asset):                  # versi source / tanpa installer: buka halaman rilis
            webbrowser.open(page)
            return
        self.updating = True
        cv = self.cats[0] if self.cats else None
        if cv:
            self.say(cv, self.t("update_downloading", version=tag), 120)
        dest = DATA_DIR / "updates" / f"Deskmate-Setup-{tag}.exe"

        def work():
            try:
                updates.download(asset, dest)
                res = ("ok", dest)
            except Exception:
                res = ("error",)
            self.actions.put(lambda: self.on_update_downloaded(res, page))
        threading.Thread(target=work, daemon=True).start()

    def on_update_downloaded(self, res, page):
        cv = self.cats[0] if self.cats else None
        if res[0] != "ok":
            self.updating = False
            text = self.t("update_download_failed")
            if cv:
                self.say(cv, text, 15, on_click=lambda: webbrowser.open(page))
            self.notify(text)
            return
        try:
            updates.launch_installer(res[1], os.getpid())
        except OSError:
            self.updating = False
            if cv:
                self.say(cv, self.t("update_download_failed"), 15, on_click=lambda: webbrowser.open(page))
            return
        if cv:
            self.say(cv, self.t("update_installing"), 3)
        self.root.after(1500, self.shutdown)        # installer menunggu aplikasi ini tertutup

    def quit(self):
        if self.leaving:
            return
        self.leaving = True
        if self.shown and self.cats:                        # lambaikan tangan dulu
            for cv in self.cats:
                self.remove_prop(cv)
                cv.brain.cancel_task()
                cv.brain.command("do", state="bye", duration=-1)
            self.say(self.cats[0], self.t("bye"), 2)
            self.root.after(1400, self.shutdown)
        else:
            self.shutdown()

    def shutdown(self):
        self.closing = True
        try:
            self.tray.stop()
        except Exception:
            pass
        self.root.destroy()
