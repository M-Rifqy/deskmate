"""Penjadwal pengingat istirahat, minum, dan Pomodoro (tanpa UI, supaya bisa dites)."""

ACTIVE_IDLE = 60        # dianggap sedang memakai komputer kalau input terakhir < 60 detik
BREAK_RESET = 300       # sudah istirahat sendiri kalau komputer ditinggal >= 5 menit


class Reminders:
    def __init__(self):
        self.active = {"break": 0.0, "water": 0.0}   # detik pemakaian sejak pengingat terakhir
        self.pomodoro = None                         # None | "focus" | "break"
        self.remaining = 0.0

    def tick(self, dt, idle, cfg):
        """Majukan waktu `dt` detik. Return daftar kejadian, mis. [("break",), ("pomodoro", "break")]."""
        events = []
        for kind in ("break", "water"):
            every = cfg.get(f"{kind}_every", 0)
            if not every:
                self.active[kind] = 0.0
                continue
            if idle >= BREAK_RESET:
                self.active[kind] = 0.0
            elif idle < ACTIVE_IDLE:
                self.active[kind] += dt
            if self.active[kind] >= every * 60:
                self.active[kind] = 0.0
                events.append((kind,))
        if self.pomodoro:
            self.remaining -= dt
            if self.remaining <= 0:
                if self.pomodoro == "focus":
                    self.pomodoro = "break"
                    self.remaining = cfg["pomodoro_break"] * 60
                else:
                    self.pomodoro = "focus"
                    self.remaining = cfg["pomodoro_focus"] * 60
                events.append(("pomodoro", self.pomodoro))
        return events

    def start_pomodoro(self, cfg):
        self.pomodoro = "focus"
        self.remaining = cfg["pomodoro_focus"] * 60
        self.active["break"] = 0.0                   # Pomodoro sudah mengatur istirahat

    def stop_pomodoro(self):
        self.pomodoro = None
        self.remaining = 0.0

    def time_left(self):
        s = max(0, int(self.remaining + 0.999))
        return f"{s // 60}:{s % 60:02d}"
