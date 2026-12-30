"""
Gambaran lingkungan kucing, dalam data biasa (tanpa Windows API) supaya bisa dites.

Koordinat layar: y makin besar = makin ke bawah. "Permukaan" adalah garis datar tempat
kucing bisa berdiri: lantai tiap monitor (atas taskbar / bawah layar) dan atap jendela.
"""
from dataclasses import dataclass, field

MIN_WINDOW_W = 160          # jendela lebih kecil dari ini tidak dinaiki
MIN_WINDOW_H = 120
MIN_SEGMENT = 90            # bagian atap yang terlihat minimal selebar ini
TOP_MARGIN = 40             # atap terlalu dekat atas layar (maximize) diabaikan
FLOOR_MARGIN = 110          # atap terlalu dekat lantai diabaikan


@dataclass(frozen=True)
class Surface:
    left: float
    right: float
    y: float
    kind: str = "floor"     # "floor" | "window"
    key: object = None      # nomor monitor / hwnd jendela
    rect: tuple = None      # rect penuh jendela (untuk atap jendela)

    def contains(self, x):
        return self.left <= x <= self.right


def _subtract(segments, a, b):
    out = []
    for l, r in segments:
        if b <= l or a >= r:
            out.append((l, r))
            continue
        if a > l:
            out.append((l, a))
        if b < r:
            out.append((b, r))
    return out


@dataclass
class World:
    monitors: list = field(default_factory=list)   # [(rect monitor, rect area kerja)]
    windows: list = field(default_factory=list)    # [(hwnd, rect)] urut z-order, paling depan dulu
    cursor: tuple = None
    cursor_moving: bool = False
    idle: float = 0.0                              # detik sejak input terakhir
    hour: int = 12
    now: float = 0.0                               # time.monotonic()

    def __post_init__(self):
        self.rebuild()

    def update(self, monitors=None, windows=None):
        if monitors is not None:
            self.monitors = monitors
        if windows is not None:
            self.windows = windows
        self.rebuild()

    def rebuild(self):
        self.floors = [Surface(w[0], w[2], w[3], "floor", i) for i, (_, w) in enumerate(self.monitors)]
        self.roofs = self._window_roofs()
        self.surfaces = self.floors + self.roofs

    def _monitor_at(self, x, y):
        for rect, work in self.monitors:
            if rect[0] <= x < rect[2] and rect[1] <= y < rect[3]:
                return work
        return None

    def _window_roofs(self):
        roofs = []
        for i, (hwnd, (l, t, r, b)) in enumerate(self.windows):
            if r - l < MIN_WINDOW_W or b - t < MIN_WINDOW_H:
                continue
            work = self._monitor_at((l + r) / 2, t)
            if work is None or t < work[1] + TOP_MARGIN or t > work[3] - FLOOR_MARGIN:
                continue
            segs = [(max(l, work[0]), min(r, work[2]))]
            for _, (l2, t2, r2, b2) in self.windows[:i]:      # bagian atap yang tertutup jendela lain
                if t2 <= t < b2:
                    segs = _subtract(segs, l2, r2)
            for sl, sr in segs:
                if sr - sl >= MIN_SEGMENT:
                    roofs.append(Surface(sl, sr, t, "window", hwnd, (l, t, r, b)))
        return roofs

    # ---------- pencarian permukaan ----------
    def support(self, x, feet, tol=3):
        """Permukaan terdekat di bawah kaki (atau tepat di kaki) pada posisi x."""
        best = None
        for s in self.surfaces:
            if s.contains(x) and s.y >= feet - tol and (best is None or s.y < best.y):
                best = s
        return best

    def landing(self, x, old_feet, new_feet):
        """Permukaan yang dilewati kaki saat jatuh dari old_feet ke new_feet."""
        best = None
        for s in self.surfaces:
            if s.contains(x) and old_feet - 1 <= s.y <= new_feet and (best is None or s.y < best.y):
                best = s
        return best

    def nearest_floor(self, x):
        """Lantai monitor yang memuat x, atau yang paling dekat."""
        if not self.floors:
            return Surface(0, 1920, 1040, "floor", 0)
        for f in self.floors:
            if f.contains(x):
                return f
        return min(self.floors, key=lambda f: min(abs(f.left - x), abs(f.right - x)))

    def roof(self, key, x=None):
        """Atap jendela `key` (yang memuat x kalau diberikan)."""
        found = [s for s in self.roofs if s.key == key]
        if x is not None:
            found = [s for s in found if s.contains(x)]
        return found[0] if found else None

    def bounds(self):
        if not self.floors:
            return (0, 1920)
        return (min(f.left for f in self.floors), max(f.right for f in self.floors))
