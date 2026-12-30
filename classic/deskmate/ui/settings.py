"""Jendela Settings: semua pengaturan di satu tempat."""
import tkinter as tk
from tkinter import ttk

from ..config import LANGUAGES, MAX_CATS, SIZES, SPEEDS
from ..sprites import available_skins

CHECKS_BEHAVIOR = ["hide_fullscreen", "afk_sleep", "chase_cursor", "follow_cursor", "climb_windows", "sound"]
SPINS = [("break_every", 0, 600), ("water_every", 0, 600), ("pomodoro_focus", 1, 180),
         ("pomodoro_break", 1, 60)]


class SettingsWindow:
    def __init__(self, app):
        self.app = app
        cfg, T = app.cfg, app.t
        self.win = win = tk.Toplevel(app.root)
        win.title(T("settings_title"))
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.protocol("WM_DELETE_WINDOW", self.close)
        frm = ttk.Frame(win, padding=14)
        frm.grid(sticky="nsew")

        # --- umum ---
        gen = ttk.LabelFrame(frm, text=T("sec_general"), padding=10)
        gen.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self.lang = self._combo(gen, 0, T("language"), LANGUAGES, cfg["language"])
        skins = available_skins() or ["ragdoll"]
        self.skin = self._combo(gen, 1, T("skin"), {s: s.replace("_", " ").title() for s in skins},
                                cfg["skin"] if cfg["skin"] in skins else skins[0])
        ttk.Label(gen, text=T("cats")).grid(row=2, column=0, sticky="w", pady=3)
        self.cats = tk.IntVar(value=cfg["cats"])
        ttk.Spinbox(gen, from_=1, to=MAX_CATS, textvariable=self.cats, width=6,
                    state="readonly").grid(row=2, column=1, sticky="w", pady=3)
        self.size = self._combo(gen, 3, T("size"), {k: T("size_" + k) for k in SIZES}, cfg["size"])
        self.speed = self._combo(gen, 4, T("speed"), {k: T("speed_" + k) for k in SPEEDS}, cfg["speed"])
        self.autostart = tk.BooleanVar(value=app.autostart)
        ttk.Checkbutton(gen, text=T("autostart"), variable=self.autostart).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.updates = tk.BooleanVar(value=cfg["check_updates"])
        ttk.Checkbutton(gen, text=T("opt_check_updates"), variable=self.updates).grid(
            row=6, column=0, columnspan=2, sticky="w")

        # --- tingkah laku ---
        beh = ttk.LabelFrame(frm, text=T("sec_behavior"), padding=10)
        beh.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.checks = {}
        for i, key in enumerate(CHECKS_BEHAVIOR):
            var = self.checks[key] = tk.BooleanVar(value=cfg[key])
            text = T("opt_" + key)
            cb = ttk.Checkbutton(beh, text=text, variable=var)
            if key == "sound" and not app.sound.available:
                cb.config(text=f"{text} {T('no_sounds')}", state="disabled")
            cb.grid(row=i, column=0, sticky="w")

        # --- pengingat ---
        rem = ttk.LabelFrame(frm, text=T("sec_reminders"), padding=10)
        rem.grid(row=2, column=0, sticky="ew")
        self.spins = {}
        for i, (key, lo, hi) in enumerate(SPINS):
            ttk.Label(rem, text=T(key)).grid(row=i, column=0, sticky="w", pady=3)
            var = self.spins[key] = tk.StringVar(value=str(cfg[key]))
            ttk.Spinbox(rem, from_=lo, to=hi, textvariable=var, width=6).grid(
                row=i, column=1, sticky="e", padx=(12, 0), pady=3)
            var.limits = (lo, hi)

        btns = ttk.Frame(frm)
        btns.grid(row=3, column=0, sticky="e", pady=(12, 0))
        ttk.Button(btns, text=T("cancel"), command=self.close).grid(row=0, column=0, padx=(0, 6))
        ttk.Button(btns, text=T("save"), command=self.save).grid(row=0, column=1)

        win.update_idletasks()                         # tengah layar
        x = (win.winfo_screenwidth() - win.winfo_width()) // 2
        y = (win.winfo_screenheight() - win.winfo_height()) // 3
        win.geometry(f"+{x}+{y}")
        win.focus_force()

    def _combo(self, parent, row, label, options, current):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=3)
        keys = list(options)
        box = ttk.Combobox(parent, values=[options[k] for k in keys], state="readonly", width=20)
        box.current(keys.index(current) if current in keys else 0)
        box.grid(row=row, column=1, sticky="w", padx=(12, 0), pady=3)
        box.keys = keys
        return box

    @staticmethod
    def _value(box):
        return box.keys[box.current()]

    def values(self):
        new = {
            "language": self._value(self.lang),
            "skin": self._value(self.skin),
            "cats": int(self.cats.get()),
            "size": self._value(self.size),
            "speed": self._value(self.speed),
            "check_updates": bool(self.updates.get()),
        }
        for key, var in self.checks.items():
            new[key] = bool(var.get())
        for key, var in self.spins.items():
            lo, hi = var.limits
            try:
                num = int(float(var.get()))
            except ValueError:
                num = self.app.cfg[key]
            new[key] = min(max(num, lo), hi)
        return new

    def save(self):
        self.app.apply_settings(self.values(), bool(self.autostart.get()))
        self.close()

    def close(self):
        self.app.settings_win = None
        self.win.destroy()

    def lift(self):
        self.win.deiconify()
        self.win.lift()
        self.win.focus_force()
