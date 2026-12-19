"""
Otak kucing: state machine tanpa tkinter / Windows API, supaya bisa dites.

Posisi kucing = pojok kiri atas jendelanya (x, y), ukuran jendela w x h. Kaki ada di
y + h - FOOT_PAD. Setiap tick (30x per detik) app memanggil update(world), lalu frame()
untuk tahu gambar mana yang ditampilkan. Kejadian untuk app (suara, tugas selesai, dll.)
dikumpulkan di self.events.
"""
import math
import random

FPS = 30
GRAVITY = 1.5
FOOT_PAD = 3
RUN_FACTOR = 3
AFK_SECONDS = 300            # tidur kalau ditinggal 5 menit
HOLD_ANGRY = 3.0             # detik diangkat sebelum kesal
CLIMB_MAX_GAP = 420          # jarak maks lantai -> bawah jendela yang masih bisa dilompati (px, Medium)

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
    "pillow":       ("pillow_sleep", 22, "loop"),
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
    "climb":        ("climb", 6, "loop"),
    "edge_sit":     ("edge_sit", 20, "loop"),
    "sign":         ("hold_sign", 20, "loop"),
    "celebrate":    ("celebrate", 8, "loop"),
    "drink":        ("drinking", 10, "loop"),
    "eat":          ("eating", 10, "loop"),
    "yarn":         ("yarn_play", 7, "loop"),
    "box":          ("in_box", 18, "loop"),
    "hello":        ("wave_hello", 9, "loop"),
    "bye":          ("wave_bye", 7, "once"),
    "hang":         ("hang", 8, "loop"),
    "focus":        ("laptop_focus", 12, "loop"),
}
# sprite yang belum ada -> pengganti sementara
FALLBACK = {"held_angry": "held", "wave_hello": "meow", "wave_bye": "meow", "hang": "held",
            "laptop_focus": "sleep", "pillow_sleep": "sleep"}

# aktivitas acak: (state, bobot)
CHOICES = [("walk", 28), ("run", 5), ("idle", 12), ("sit", 12), ("look", 6), ("nap", 7),
           ("hop", 3), ("groom", 6), ("tailchase", 3), ("meow", 4), ("swat", 3), ("stalk", 4),
           ("happy", 2), ("scratch", 2), ("confused", 1), ("visit", 8)]
ROOF_CHOICES = [("walk", 25), ("idle", 12), ("sit", 14), ("look", 8), ("nap", 8), ("groom", 8),
                ("meow", 3), ("hop_down", 6), ("happy", 2)]
# lama aktivitas (tick) untuk animasi berulang
DURATIONS = {"walk": (90, 300), "run": (30, 90), "idle": (90, 200), "sit": (150, 320),
             "groom": (90, 150), "tailchase": (60, 100), "meow": (36, 60), "swat": (48, 80),
             "pounce_ready": (40, 70), "knead": (100, 160), "sleep": (400, 900),
             "pillow": (400, 900), "edge_sit": (150, 300), "eat": (180, 240), "drink": (120, 150),
             "yarn": (210, 300), "box": (300, 480), "celebrate": (90, 110), "hello": (55, 55)}
REACTIONS = {"happy", "scratch", "confused", "surprised", "angry"}   # pose tunggal
GROUND_MOVES = {"walk", "run"}
SLEEPY = {"yawn", "lie", "sleep", "pillow", "wake"}
TASKS = {"eat", "drink", "yarn", "box", "sign", "focus", "celebrate", "hello", "bye"}
FREE = {"idle", "walk", "run", "sit", "look", "groom", "meow", "swat", "tailchase", "turn",
        "petted", "land", "stretch", "edge_sit"} | REACTIONS - {"angry"}
CURSOR_OK = {"idle", "walk", "run", "sit", "look", "groom"}
# mode ikuti kursor: mulai mengejar hanya dari aktivitas santai (tidak memotong reaksi / tugas / tidur)
FOLLOW_START = {"idle", "walk", "run", "sit", "look", "groom", "meow", "tailchase", "edge_sit"}


def resolve(name, available):
    """Nama sprite yang benar-benar ada (pakai pengganti kalau belum ada)."""
    seen = set()
    while name not in available and name in FALLBACK and name not in seen:
        seen.add(name)
        name = FALLBACK[name]
    return name if name in available else "idle"


class Opts:
    """Pengaturan yang memengaruhi tingkah laku (diisi app dari config)."""

    def __init__(self, speed=2, chase=True, climb=True, afk=True, follow=False):
        self.speed, self.chase, self.climb, self.afk = speed, chase, climb, afk
        self.follow = follow


class Cat:
    def __init__(self, counts, w, h, x, y, rng=None, scale=1.0, opts=None):
        self.counts = counts                     # {nama sprite: jumlah frame}
        self.w, self.h = w, h
        self.x, self.y = float(x), float(y)
        self.rng = rng or random.Random()
        self.scale = scale
        self.opts = opts or Opts()
        self.world = None
        self.vx = self.vy = 0.0
        self.dir = self.rng.choice([-1, 1])
        self.ticks = 0
        self.clicks = []                         # tick klik terakhir (elusan beruntun)
        self.after_turn = None                   # aktivitas setelah balik badan
        self.air_kind = "fall"                   # "hop" (lompat sendiri) atau "fall"
        self.support = None                      # permukaan tempat berdiri
        self.skip_key = None                     # atap yang ditinggalkan saat lompat turun
        self.dragging = False
        self.drag_started = 0.0
        self.afk = False
        self.target = None                       # (x tujuan, aktivitas sesampainya, arah hadap)
        self.pending = None                      # perintah yang menunggu kucing siap
        self.edge_plan = None
        self.climb_key = None
        self.hang_key = None                     # atap jendela tempat bergelantung
        self.hang_dx = 0.0
        self.climb_goal = None                   # jendela yang sengaja didatangi untuk dipanjat
        self.following = False                   # sedang berjalan ke kursor (mode ikuti kursor)
        self.follow_offset = 0.0                 # jarak dari kursor (beberapa kucing tidak bertumpuk)
        self.pounce_to = None
        self.cd_cursor = self.cd_climb = 0
        self.events = []
        self.set_state("idle", 60)

    # ---------- posisi ----------
    @property
    def feet(self):
        return self.y + self.h - FOOT_PAD

    def set_feet(self, fy):
        self.y = fy - self.h + FOOT_PAD

    @property
    def center(self):
        return self.x + self.w / 2

    def set_center(self, cx):
        self.x = cx - self.w / 2

    @property
    def speed(self):
        return max(1, round(self.opts.speed * self.scale))

    @property
    def on_roof(self):
        return self.support is not None and self.support.kind == "window"

    @property
    def free(self):
        return (not self.dragging and self.state in FREE and self.target is None
                and self.pending is None)

    # ---------- state ----------
    def set_state(self, state, duration):
        self.state = state
        self.t = 0
        self.duration = duration                 # -1 = sampai dihentikan

    def n(self, name):
        return self.counts.get(resolve(name, self.counts), 1)

    def anim_length(self, state):
        name, rate, _ = ANIMS[state]
        return self.n(name) * rate

    def start(self, state):
        """Mulai aktivitas dengan durasi yang cocok."""
        state = {"nap": "yawn", "stalk": "pounce_ready"}.get(state, state)
        if state == "hop":
            self.set_state("hop", 8)
        elif state in GROUND_MOVES and (self.target is not None or self.climb_goal is not None):
            self.set_state(state, -1)            # jalan sampai tujuan
        elif state in DURATIONS:
            self.set_state(state, self.rng.randint(*DURATIONS[state]))
        elif state in ANIMS:
            self.set_state(state, self.anim_length(state))
        else:                                    # pose tunggal: happy / scratch / confused ...
            self.set_state(state, self.rng.randint(50, 90))
        if state in ("meow", "hello", "bye"):
            self.events.append(("sound", "meow"))
        elif state == "knead":
            self.events.append(("sound", "purr"))

    def turn_then(self, state):
        """Balik badan dengan animasi, lalu lanjut ke aktivitas berikutnya."""
        self.after_turn = state
        self.start("turn")

    def weights(self, choices):
        hour = self.world.hour if self.world else 12
        night, morning = hour >= 22 or hour < 6, 6 <= hour < 10
        out = []
        for state, w in choices:
            if night:
                w *= {"nap": 4, "run": 0.3, "walk": 0.6, "tailchase": 0.5, "stalk": 0.5}.get(state, 1)
            elif morning:
                w *= {"run": 1.5, "walk": 1.2, "nap": 0.5}.get(state, 1)
            out.append(w)
        return out

    def pick_next(self):
        self.pounce_to = None
        self.climb_goal = None
        if self.target is not None:              # masih ada tujuan (mis. setelah mendarat)
            self._go(*self.target)
            return
        choices = ROOF_CHOICES if self.on_roof else CHOICES
        state = self.rng.choices([c for c, _ in choices], weights=self.weights(choices))[0]
        if state == "visit":                     # sengaja mendatangi jendela untuk dipanjat
            goal = self._climb_target(self.world)
            if goal is None:
                state = "walk"
            else:
                self.climb_goal, want = goal
                if want != self.dir:
                    self.turn_then("walk")
                else:
                    self.start("walk")
                return
        if state == "hop_down":                  # jalan ke tepi atap, lalu lompat turun
            self.edge_plan = "hop"
            s = self.support
            want = 1 if s.right - self.center < self.center - s.left else -1
            if want != self.dir:
                self.turn_then("walk")
            else:
                self.start("walk")
            return
        if self.rng.random() < 0.35:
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
            self.start("pillow" if self.afk else "sleep")
        elif s in ("sleep", "pillow"):
            if self.afk:
                self.set_state(s, 300)           # terus tidur selama kamu pergi
            else:
                self.start("wake")
        elif s == "wake":
            self.start("stretch")
        elif s == "pounce_ready":
            self.start("pounce")
        elif s == "belly":
            self.start("knead")
        elif s == "hop":
            self._leap(-11, 1.5)
        elif s == "edge_sit":
            if self.rng.random() < 0.6:
                self.turn_then("walk")
            else:
                self._leap_down()
        elif s in TASKS:
            self.events.append(("done", s))
            if s == "box":                       # loncat keluar dari kardus
                self._leap(-9, 0.6)
            elif s in ("eat", "yarn"):
                self.start("happy")
            elif s == "drink":
                self.start("stretch")
            elif s == "bye":
                self.set_state("bye", -1)
            else:
                self.pick_next()
        else:
            self.pick_next()

    # ---------- perintah dari app ----------
    def command(self, kind, **kw):
        if self.dragging or self.state in ("air", "climb"):
            self.pending = (kind, kw)            # dijalankan setelah kucing mendarat
        else:
            self._do(kind, **kw)

    def _do(self, kind, target=None, then=None, face=None, run=False, state=None,
            duration=None, direction=None):
        self.after_turn = None
        if kind == "goto":
            self.target = (target, then, face, run)
            self._go(*self.target)
        elif kind == "do":
            if direction:
                self.dir = direction
            if duration is None:
                self.start(state)
            else:
                self.set_state(state, duration)
                if state in ("meow", "hello", "bye"):
                    self.events.append(("sound", "meow"))
        elif kind == "free":
            if self.state in TASKS or self.state in SLEEPY:
                self.start("stretch")

    def _go(self, target, then, face, run):
        st = "run" if run else "walk"
        want = 1 if target >= self.center else -1
        if want != self.dir:
            self.turn_then(st)
        else:
            self.start(st)

    def _arrive(self):
        _, then, face, _ = self.target
        self.target = None
        if face:
            self.dir = face
        self.start(then or "idle")

    def cancel_task(self):
        if self.target is not None or self.state in TASKS or self.pending is not None:
            self.events.append(("cancel", None))
        self.target = None
        self.pending = None

    # ---------- mouse ----------
    def click(self):
        st = self.state
        if st == "sign":
            self.events.append(("dismissed", None))
            self.start("happy")
        elif st == "focus":
            self.events.append(("focus_click", None))
        elif st in ("eat", "drink", "yarn", "box", "bye", "climb", "air", "hello"):
            pass
        elif st in SLEEPY and st != "wake":      # dibangunkan
            self.set_state("confused", 60)
        else:
            self.clicks = [c for c in self.clicks if self.ticks - c < 4 * FPS] + [self.ticks]
            if len(self.clicks) >= 3:            # dielus terus -> berguling, lalu menguleni
                self.clicks = []
                self.start("belly")
            elif st not in ("belly", "knead"):
                self.start("petted")
                if self.rng.random() < 0.4:
                    self.events.append(("sound", "meow"))

    def begin_drag(self, now):
        self.cancel_task()
        self.dragging = True
        self.vx = self.vy = 0
        self.after_turn = self.climb_key = self.edge_plan = self.hang_key = self.climb_goal = None
        self.support = None
        self.drag_started = now
        self.set_state("held", 0)

    def drag_to(self, x, y):
        self.x, self.y = float(x), float(y)
        if self.world is not None:               # jangan sampai masuk ke bawah lantai
            floor = self.world.nearest_floor(self.center)
            if self.feet > floor.y:
                self.set_feet(floor.y)

    def end_drag(self):
        self.dragging = False
        s = self.world.support(self.center, self.feet) if self.world else None
        if s is not None and abs(s.y - self.feet) <= 3:
            self.support = s
            self.set_feet(s.y)
            self.start("land")
        else:
            self._fall()

    # ---------- tiap tick ----------
    def update(self, world):
        self.world = world
        self.ticks += 1
        self.t += 1
        self.cd_cursor = max(0, self.cd_cursor - 1)
        self.cd_climb = max(0, self.cd_climb - 1)
        if self.dragging:
            if self.state == "held" and world.now - self.drag_started > HOLD_ANGRY:
                self.state = "angry"             # diangkat kelamaan -> kesal
            return
        if self.state == "climb":
            self._climb(world)
            return
        if self.state == "hang":
            self._hang(world)
            return
        if self.state == "air":
            self._air(world)
            return
        if not self._footing(world):
            return
        if self.pending is not None:
            kind, kw = self.pending
            self.pending = None
            self._do(kind, **kw)
        self._afk(world)
        self._cursor(world)
        self._follow(world)
        if self._move(world):
            return
        if 0 <= self.duration <= self.t:
            self.on_state_end()

    def _fall(self):
        self.support = None
        self.air_kind = "fall"
        self.vx = self.vy = 0.0
        self.set_state("air", 0)
        return False

    def _leap(self, vy, fx):
        self.support = None
        self.vy = vy * math.sqrt(self.scale)
        self.vx = self.speed * self.dir * fx
        self.air_kind = "hop"
        self.set_state("air", 0)

    def _leap_down(self):
        """Lompat turun dari tepi atap jendela."""
        if self.support is not None:
            self.skip_key = self.support.key
        self.edge_plan = None
        self._leap(-5, 0)
        self.vx = max(4.0, self.speed * 2.5) * self.dir

    def _footing(self, world):
        """Pastikan kucing masih berpijak; ikut bergeser kalau jendela tempatnya berdiri digeser."""
        s = self.support
        if s is not None and s.kind == "window":
            new = world.roof(s.key)
            if new is not None:
                self.x += new.rect[0] - s.rect[0]
                self.y += new.y - s.y
                new = world.roof(s.key, self.center)
            if new is None:                      # jendela ditutup / diminimize / tertutup
                return self._fall()
            self.support = new
            return True
        sup = world.support(self.center, self.feet)
        if sup is None:                          # di luar layar (mis. resolusi berubah)
            f = world.nearest_floor(self.center)
            m = self.w * 0.3
            self.set_center(min(max(self.center, f.left + m), f.right - m))
            self.set_feet(f.y)
            self.support = f
            return True
        if sup.y > self.feet + 2:
            return self._fall()
        self.support = sup
        if sup.y != self.feet:
            self.set_feet(sup.y)
        return True

    def _air(self, world):
        if self.climb_key is not None and self.vy >= 0:   # puncak lompatan: mulai memanjat
            self.set_state("climb", -1)
            return
        self.vy += GRAVITY
        old = self.feet
        self.y += self.vy
        lo, hi = world.bounds()
        self.x = min(max(self.x + self.vx, lo - self.w * 0.2), hi - self.w * 0.8)
        if self.vy <= 0:
            return
        best = None
        for s in world.surfaces:
            if s.contains(self.center) and old - 1 <= s.y <= self.feet \
                    and not (s.kind == "window" and s.key == self.skip_key):
                if best is None or s.y < best.y:
                    best = s
        if best is None:
            floor = world.nearest_floor(self.center)
            if self.feet > floor.y + 300:        # tersesat di luar layar
                best = floor
        if best is not None:
            self.set_feet(best.y)
            self.support = best
            self.vx = self.vy = 0.0
            self.skip_key = None
            self.start("land")

    def _afk(self, world):
        if not self.opts.afk:
            self.afk = False
            return
        if not self.afk and world.idle >= AFK_SECONDS and self.state in FREE and self.target is None:
            self.afk = True
            self.start("nap")
        elif self.afk and world.idle < 2:        # kamu kembali: bangun & peregangan
            self.afk = False
            if self.state in ("sleep", "pillow", "lie"):
                self.start("wake")

    def _cursor(self, world):
        if (not self.opts.chase or world.cursor is None or self.cd_cursor
                or self.state not in CURSOR_OK or self.target is not None):
            return
        cx, cy = world.cursor
        k, c, f = self.scale, self.center, self.feet
        dx = cx - c
        if abs(dx) < 30 * k and f - 115 * k < cy < f - 40 * k:          # kursor di atas kepala
            self.dir = 1 if dx >= 0 else -1
            self.set_state("swat", 45)
            self.cd_cursor = 5 * FPS
        elif (world.cursor_moving and 70 * k < abs(dx) < 260 * k and f - 90 * k < cy < f + 20 * k
              and self.rng.random() < 0.05):                             # kursor di dekat lantai
            self.dir = 1 if dx >= 0 else -1
            self.pounce_to = cx
            self.set_state("pounce_ready", self.rng.randint(25, 45))
            self.cd_cursor = 7 * FPS

    def _follow(self, world):
        """Mode ikuti kursor: jalan / lari ke bawah kursor, lalu duduk menunggu di dekatnya."""
        st = self.state
        if (not self.opts.follow or world.cursor is None or self.target is not None
                or st not in FREE):
            self.following = False
            return
        k = self.scale
        d = world.cursor[0] + self.follow_offset * k - self.center
        ad = abs(d)
        if self.following:
            if ad < 25 * k:                              # sudah di bawah kursor
                self.following = False
                self.set_state("sit", self.rng.randint(150, 400))
                return
            want = "run" if ad > 200 * k else "walk" if ad < 70 * k else st
            if want not in GROUND_MOVES:
                want = "walk"
            self.dir = 1 if d > 0 else -1
            if st != want:
                self.set_state(want, -1)
        elif ad > 80 * k and st in FOLLOW_START:         # kursor menjauh: kejar
            self.following = True
            self.dir = 1 if d > 0 else -1
            self.set_state("run" if ad > 150 * k else "walk", -1)
        elif st in GROUND_MOVES:                         # sudah dekat: jangan jalan-jalan sendiri
            self.set_state("sit", self.rng.randint(150, 400))
        elif st in ("idle", "sit", "look") and ad > 20 * k:
            self.dir = 1 if d > 0 else -1                # tetap menghadap kursor

    def _move(self, world):
        """Gerak di permukaan. Return True kalau state sudah berganti."""
        st = self.state
        if self.target is not None and st in GROUND_MOVES:
            step = self.speed * (RUN_FACTOR if st == "run" else 1)
            d = self.target[0] - self.center
            self.dir = 1 if d > 0 else -1
            if abs(d) <= step:
                self.set_center(self.target[0])
                self._arrive()
                return True
        elif st in GROUND_MOVES:
            step = self.speed * (RUN_FACTOR if st == "run" else 1)
        elif st == "pounce":
            step = self.speed * 4
            if self.pounce_to is not None and (self.pounce_to - self.center) * self.dir <= 0:
                self.pounce_to = None
                self.set_state("sit", 40)        # sudah sampai kursor
                return True
        else:
            return False
        nx = self.x + step * self.dir
        if self._edge(world, nx):
            return True
        self.x = nx
        if st == "walk" and self.target is None:
            return self._try_climb(world, step)
        return False

    def _edge(self, world, nx):
        """Tangani tepi permukaan. Return True kalau kucing berhenti / berganti state."""
        s = self.support
        if s is None:
            return False
        c = nx + self.w / 2
        m = self.w * 0.3 if s.kind == "floor" else self.w * 0.15
        lo, hi = s.left + m, s.right - m
        if lo <= c <= hi:
            return False
        ahead = s.right + 1 if self.dir > 0 else s.left - 1
        for o in world.surfaces:                 # sambung ke monitor / atap sebelah
            if o is s or not o.contains(ahead):
                continue
            if (s.kind == o.kind == "floor" and o.y >= self.feet - 40) or abs(o.y - self.feet) <= 4:
                return False
        self.set_center(min(max(c, lo), hi))
        st = self.state
        if st == "pounce":
            self.pounce_to = None
            self.set_state("sit", 40)
        elif self.following:                     # kursor di luar jangkauan: tunggu di pinggir
            self.following = False
            if s.kind == "window" and world.cursor is not None and world.cursor[1] > s.y:
                self._leap_down()                # kursor di bawah atap: lompat turun
            else:
                self.set_state("sit", 90)
        elif self.target is not None:
            if s.kind == "window":
                self._leap_down()                # tujuan di bawah: lompat turun
            else:
                self._arrive()                   # tidak bisa lebih dekat, lakukan di sini
        elif s.kind == "window":
            plan = self.edge_plan or self.rng.choices(["turn", "sit", "hop", "hang"], [40, 27, 20, 13])[0]
            self.edge_plan = None
            if plan == "hop":
                self._leap_down()
            elif plan == "hang":
                self._start_hang(s)
            elif plan == "sit":
                self.start("edge_sit")
            else:
                self.turn_then(st)
        else:
            self.turn_then(st)                   # sampai pinggir layar: balik badan
        return True

    def _climbable(self, r, side):
        """Sisi jendela (x) yang bisa dipanjat dari lantai ini, dari kiri (side=1) / kanan (-1)."""
        s, k = self.support, self.scale
        if s is None or s.kind != "floor":
            return None
        l, t, rr, b = r.rect
        edge = l if side > 0 else rr
        corner = abs(r.left - l) < 2 if side > 0 else abs(r.right - rr) < 2
        if not corner or not s.left + self.w * 0.5 < edge < s.right - self.w * 0.5:
            return None
        if self.feet - b > CLIMB_MAX_GAP * k or t > self.feet - 90 * k:
            return None
        return edge

    def _climb_target(self, world):
        """(kunci jendela, arah) jendela terdekat yang sisinya bisa didatangi, atau None."""
        if world is None or not self.opts.climb or self.support is None or self.support.kind != "floor":
            return None
        best = None
        for r in world.roofs:
            for side in (1, -1):
                edge = self._climbable(r, side)
                if edge is None:
                    continue
                d = edge - self.center
                if d * side <= self.w * 0.4:          # harus mendekat dari luar jendela
                    continue
                if best is None or abs(d) < best[0]:
                    best = (abs(d), r.key, side)
        return None if best is None else (best[1], best[2])

    def _try_climb(self, world, step):
        """Sampai di sisi jendela: kadang-kadang (atau memang sengaja) memanjat ke atapnya."""
        goal = self.climb_goal
        if goal is not None and world.roof(goal) is None:     # jendela tujuan hilang
            self.climb_goal = None
            self.duration = self.t + self.rng.randint(*DURATIONS["walk"])
            goal = None
        if (not self.opts.climb or (self.cd_climb and goal is None) or self.following
                or self.support is None or self.support.kind != "floor"):
            return False
        front = self.center + self.dir * self.w * 0.3
        for r in world.roofs:
            if goal is not None and r.key != goal:
                continue
            edge = self._climbable(r, self.dir)
            if edge is None or not 0 <= (edge - front) * self.dir <= step + 1:
                continue
            l, t, rr, b = r.rect
            gap = self.feet - b
            self.cd_climb = 12 * FPS
            if goal is None and self.rng.random() >= 0.6:
                return False
            self.climb_goal = None
            self.climb_key = r.key
            self.set_center(edge - self.dir * self.w * 0.22)
            if gap > 30:                         # lompat dulu ke sisi jendela
                self.support = None
                self.vx = 0.0
                self.vy = -math.sqrt(2 * GRAVITY * (gap + 30))
                self.air_kind = "hop"
                self.set_state("air", 0)
            else:
                self.set_state("climb", -1)
            return True
        return False

    def _climb(self, world):
        r = world.roof(self.climb_key)
        if r is not None:
            l, t, rr, b = r.rect
            edge = l if self.dir > 0 else rr
            r = world.roof(self.climb_key, edge + self.dir * 5)
        if r is None:                            # jendelanya hilang: jatuh
            self.climb_key = None
            self._fall()
            return
        self.set_center(edge - self.dir * self.w * 0.22)
        self.y -= max(1.5, 2.5 * self.scale)
        if self.feet <= t + self.h * 0.35:       # sudah sampai atas: naik ke atap
            self.set_feet(t)
            self.set_center(edge + self.dir * self.w * 0.3)
            self.support = r
            self.climb_key = None
            self.start("land")

    def _start_hang(self, roof):
        """Turun dari tepi atap dan bergelantung dengan kaki depan."""
        edge = roof.right if self.dir > 0 else roof.left
        self.hang_key = roof.key
        self.hang_dx = edge + self.dir * self.w * 0.08 - roof.rect[0]
        self.support = None
        self.set_state("hang", self.rng.randint(90, 180))
        self._hang(self.world)

    def _hang(self, world):
        r = world.roof(self.hang_key) if world is not None else None
        if r is None or self.t >= self.duration:      # jendela hilang / sudah capek: lepas
            self.hang_key = None
            self._fall()
            return
        self.set_center(r.rect[0] + self.hang_dx)
        self.set_feet(r.y + self.h * 0.85)

    # ---------- gambar ----------
    def frame(self):
        """(nama sprite, nomor frame) untuk ditampilkan sekarang."""
        s = self.state
        if s == "air":
            if self.air_kind == "hop":
                return ("jump", 1 if self.vy < 0 else min(2, self.n("jump") - 1))
            return ("fall", (self.t // ANIMS["fall"][1]) % self.n("fall"))
        if s == "hop":
            return ("jump", 0)
        if s == "angry" and self.dragging:           # diangkat kelamaan: meronta sambil marah
            name = resolve("held_angry", self.counts)
            return (name, (self.t // 4) % self.n(name))
        if s in REACTIONS:
            return (s, 0)
        name, rate, mode = ANIMS[s]
        n = self.n(name)
        i = self.t // rate
        if mode == "loop":
            i %= n
        elif mode == "reverse":
            i = n - 1 - min(i, n - 1)
        else:
            i = min(i, n - 1)
        return (name, i)
