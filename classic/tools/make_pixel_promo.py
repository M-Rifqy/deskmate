"""
Video promo Deskmate bergaya pixel art (intro game retro), lengkap dengan musik chiptune dan efek suara.

    pip install av numpy pillow
    python tools/make_pixel_promo.py             # promo/deskmate_pixel_16x9.mp4, _9x16.mp4, soundtrack.wav
    python tools/make_pixel_promo.py --stills    # hanya beberapa frame contoh (PNG)
    python tools/make_pixel_promo.py --audio     # hanya soundtrack.wav

Gambar memakai sprite asli; musik dan efek suara dibuat dari nol oleh skrip ini (bebas royalti);
suara kucing dari folder sounds/. Semua digambar di kanvas kecil lalu diperbesar 3x tanpa blur.
"""
import math
import sys
import wave
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from deskmate.sprites import load_frames  # noqa: E402

OUT = ROOT / "promo"
FPS, SR, PX = 30, 44100, 3
END = 46.0
REPO = "GITHUB.COM/M-RIFQY/DESKMATE"

# awal tiap adegan (detik)
S2, S3, S4, S5, S6, S7, S8, S9, S10 = 3.3, 7.8, 13.6, 21.6, 27.8, 33.0, 36.6, 40.4, 40.7

INK = (24, 18, 44)
BLACK = (8, 6, 20)
WHITE = (255, 255, 255)
YELLOW = (255, 226, 92)
PINK = (255, 120, 180)
RED = (255, 72, 88)
LAV = (200, 186, 255)
RAINBOW = [(255, 92, 110), (255, 166, 64), (255, 226, 80), (110, 224, 120), (90, 186, 255), (176, 128, 255)]
DAY_SKY = [(150, 140, 255), (170, 156, 255), (190, 172, 255), (210, 188, 255),
           (228, 202, 250), (242, 210, 240), (255, 214, 226), (255, 222, 210)]
NIGHT_SKY = [(20, 16, 48), (28, 22, 64), (38, 28, 82), (50, 34, 98),
             (64, 40, 112), (80, 46, 120), (96, 52, 124), (110, 60, 126)]
DAY_HILLS = ((178, 226, 214), (140, 206, 196))
NIGHT_HILLS = ((52, 56, 104), (38, 42, 84))

CAPTIONS = [
    (S2 + 0.2, S2 + 1.85, "INCOMING!!", "alarm"),
    (S2 + 1.95, S3, "MEET DESKMATE!", "rainbow"),
    (S3 + 0.1, S4, "SHE HUNTS YOUR CURSOR!", "pop"),
    (S4 + 0.1, S5, "WINDOW PARKOUR!!", "rainbow"),
    (S5 + 0.1, S6, "YOUR FOCUS BUDDY", "pop"),
    (S6, S6 + 1.7, "SNACKS!", "punch"),
    (S6 + 1.7, S6 + 3.4, "TOYS!", "punch"),
    (S6 + 3.4, S7, "BOXES!!", "punch"),
    (S7 + 0.05, S8, "DON'T HOLD HER TOO LONG...", "pop"),
    (S8 + 0.2, S9, "...AND SHE NAPS WHEN YOU'RE AWAY", "soft"),
]
BUBBLES = {"HI THERE!": S2 + 2.15, "GOTCHA!": S3 + 4.4, "WHOA!": S4 + 3.7, "UH OH...": S4 + 5.2,
           "WHEEE!": S4 + 6.5, "FOCUS TIME!": S5 + 0.3, "STAY HYDRATED!": S5 + 4.35,
           "HEY!! PUT ME DOWN!": S7 + 1.3, "BYE BYE!": S10 + 0.7}
SHAKES = [(S2 + 1.2, 4, 0.35), (S4 + 7.0, 4, 0.35), (S7 + 2.95, 3, 0.3),
          (S6, 2, 0.15), (S6 + 1.7, 2, 0.15), (S6 + 3.4, 2, 0.15)]
CUTS = (S6, S7)
TYPE = 0.035                                   # detik per huruf di balon teks

# ---------------------------------------------------------------- font pixel 5x7
FONT_SRC = """
A .###. #...# #...# ##### #...# #...# #...#
B ####. #...# #...# ####. #...# #...# ####.
C .###. #...# #.... #.... #.... #...# .###.
D ####. #...# #...# #...# #...# #...# ####.
E ##### #.... #.... ####. #.... #.... #####
F ##### #.... #.... ####. #.... #.... #....
G .###. #...# #.... #.### #...# #...# .####
H #...# #...# #...# ##### #...# #...# #...#
I .###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.
J ..### ...#. ...#. ...#. #..#. #..#. .##..
K #...# #..#. #.#.. ##... #.#.. #..#. #...#
L #.... #.... #.... #.... #.... #.... #####
M #...# ##.## #.#.# #.#.# #...# #...# #...#
N #...# #...# ##..# #.#.# #..## #...# #...#
O .###. #...# #...# #...# #...# #...# .###.
P ####. #...# #...# ####. #.... #.... #....
Q .###. #...# #...# #...# #.#.# #..#. .##.#
R ####. #...# #...# ####. #.#.. #..#. #...#
S .#### #.... #.... .###. ....# ....# ####.
T ##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..
U #...# #...# #...# #...# #...# #...# .###.
V #...# #...# #...# #...# #...# .#.#. ..#..
W #...# #...# #...# #.#.# #.#.# #.#.# .#.#.
X #...# #...# .#.#. ..#.. .#.#. #...# #...#
Y #...# #...# .#.#. ..#.. ..#.. ..#.. ..#..
Z ##### ....# ...#. ..#.. .#... #.... #####
0 .###. #...# #..## #.#.# ##..# #...# .###.
1 ..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.
2 .###. #...# ....# ...#. ..#.. .#... #####
3 ####. ....# ....# .###. ....# ....# ####.
4 ...#. ..##. .#.#. #..#. ##### ...#. ...#.
5 ##### #.... ####. ....# ....# #...# .###.
6 .###. #.... #.... ####. #...# #...# .###.
7 ##### ....# ...#. ..#.. .#... .#... .#...
8 .###. #...# #...# .###. #...# #...# .###.
9 .###. #...# #...# .#### ....# ....# .###.
! ..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..
? .###. #...# ....# ...#. ..#.. ..... ..#..
. ..... ..... ..... ..... ..... ..... ..#..
, ..... ..... ..... ..... ..... ..#.. .#...
' ..#.. ..#.. .#... ..... ..... ..... .....
: ..... ..#.. ..... ..... ..... ..#.. .....
- ..... ..... ..... .###. ..... ..... .....
+ ..... ..#.. ..#.. ##### ..#.. ..#.. .....
/ ....# ....# ...#. ..#.. .#... #.... #....
♥ ..... .#.#. ##### ##### .###. ..#.. .....
> .#... .##.. .###. .#### .###. .##.. .#...
~ ..... ..... .###. .###. .###. ..... .....
"""
FONT = {" ": ["....."] * 7}
for _line in FONT_SRC.strip().splitlines():
    _k, *_rows = _line.split()
    FONT[_k] = _rows
_GLYPHS = {}


def glyph(ch, s):
    """(isi, garis tepi) untuk satu huruf pada skala s; keduanya bergeser 1 px (bantalan tepi)."""
    key = (ch, s)
    if key not in _GLYPHS:
        rows = FONT.get(ch, FONT.get(ch.upper(), FONT["?"]))
        m = Image.new("L", (5, 7), 0)
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c == "#":
                    m.putpixel((x, y), 255)
        m = m.resize((5 * s, 7 * s), Image.NEAREST)
        pad = Image.new("L", (5 * s + 2, 7 * s + 2), 0)
        pad.paste(m, (1, 1))
        _GLYPHS[key] = (pad, pad.filter(ImageFilter.MaxFilter(3)))
    return _GLYPHS[key]


def text_width(text, s):
    return len(text) * 6 * s - s


def draw_text(img, text, x, y, s, color, center=True, n=None, wave=0.0, t=0.0, outline=INK, shadow=True):
    x0 = round(x - text_width(text, s) / 2) if center else round(x)
    for i, ch in enumerate(text if n is None else text[:n]):
        if ch == " ":
            continue
        fill, line = glyph(ch, s)
        cx = x0 + i * 6 * s - 1
        cy = round(y) - 1 + (round(wave * math.sin(t * 9 - i * 0.7)) if wave else 0)
        col = color(i) if callable(color) else color
        if shadow:
            img.paste(outline + (255,), (cx, cy + max(1, s // 2)), line)
        img.paste(outline + (255,), (cx, cy), line)
        img.paste(col + (255,), (cx, cy), fill)


def wrap(text, s, maxw):
    lines, cur = [], ""
    for w in text.split():
        cand = (cur + " " + w).strip()
        if text_width(cand, s) <= maxw or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


# ---------------------------------------------------------------- bantuan
def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32


def bayer(h, w):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def comp(dst, src, x, y):
    """alpha_composite yang aman untuk posisi di luar kanvas."""
    x, y = int(round(x)), int(round(y))
    l, t = max(0, -x), max(0, -y)
    r, b = min(src.width, dst.width - x), min(src.height, dst.height - y)
    if r > l and b > t:
        part = src if (l, t, r, b) == (0, 0, src.width, src.height) else src.crop((l, t, r, b))
        dst.alpha_composite(part, (x + l, y + t))


CURSOR = ["X..........", "XX.........", "XoX........", "XooX.......", "XoooX......", "XooooX.....",
          "XoooooX....", "XooooooX...", "XoooooooX..", "XooooooooX.", "XoooooXXXXX", "XooXooX....",
          "XoX.XooX...", "XX..XooX...", "X....XooX..", ".....XooX..", "......XX..."]


def make_cursor():
    im = Image.new("RGBA", (11, 17), (0, 0, 0, 0))
    for y, row in enumerate(CURSOR):
        for x, c in enumerate(row):
            if c != ".":
                im.putpixel((x, y), (BLACK if c == "X" else WHITE) + (255,))
    return im


def shake(t):
    amp = 0.0
    for t0, a, d in SHAKES:
        if 0 <= t - t0 < d:
            amp = max(amp, a * (1 - (t - t0) / d))
    if S7 + 1.2 <= t < S7 + 2.7:
        amp = max(amp, 1.6)
    if amp <= 0:
        return 0, 0
    return int(round(amp * math.sin(t * 97))), int(round(amp * math.cos(t * 71)))


def wipe(fr, p, cell=20):
    """Transisi kotak-kotak: p=0 kosong, p=1 layar tertutup penuh."""
    if p <= 0:
        return
    d = ImageDraw.Draw(fr)
    ni, nj = fr.width // cell + 1, fr.height // cell + 1
    for i in range(ni):
        for j in range(nj):
            s = min(1.0, max(0.0, (p - (i / ni * 0.7 + j / nj * 0.3) * 0.6) / 0.4))
            h = s * cell / 2
            if h >= 1:
                cx, cy = i * cell + cell / 2, j * cell + cell / 2
                d.rectangle([cx - h, cy - h, cx + h - 1, cy + h - 1], fill=BLACK)


class Sprites:
    def __init__(self):
        self.raw = load_frames("ragdoll", 1.0)
        self.flipped = {}

    def get(self, name, i, left=False):
        frames = self.raw[name]
        i %= len(frames)
        if not left:
            return frames[i]
        if (name, i) not in self.flipped:
            self.flipped[name, i] = frames[i].transpose(Image.FLIP_LEFT_RIGHT)
        return self.flipped[name, i]

    def count(self, name):
        return len(self.raw[name])


# ---------------------------------------------------------------- gambar
class Renderer:
    def __init__(self, vertical):
        self.vertical = vertical
        self.W, self.H = (360, 640) if vertical else (640, 360)
        self.sw, self.sh, self.sx, self.sy = (336, 372, 12, 150) if vertical else (640, 360, 0, 0)
        self.tb = 14
        self.floor = self.sh - self.tb
        self.cx = self.sw // 2
        self.sp = Sprites()
        rng = np.random.default_rng(7)
        self.day = self.make_wall(False)
        self.night = self.make_wall(True)
        self.day_a, self.night_a = np.array(self.day), np.array(self.night)
        self.dither = bayer(self.sh, self.sw)
        self.fdither = bayer(self.H, self.W)
        self.clouds = [self.make_cloud(w) for w in (46, 64, 38)]
        self.taskbar = self.make_taskbar()
        self.ww, self.wh = (170, 160) if vertical else (210, 140)
        self.win = self.make_window(self.ww, self.wh)
        self.cur = make_cursor()
        n = 36
        self.nstars = (rng.uniform(2, self.sw - 2, n), rng.uniform(4, self.floor * 0.5, n), rng.uniform(0, 6.3, n))
        n = 80
        self.field = (rng.uniform(0, self.W, n), rng.uniform(0, self.H, n), rng.choice([8, 16, 34], n))
        self.conf = (rng.uniform(-90, 90, 44), rng.uniform(-160, -60, 44), rng.integers(0, 6, 44))
        if vertical:
            self.make_outer()

    # ----- latar
    def make_wall(self, night):
        sw, sh, fl = self.sw, self.sh, self.floor
        bands = np.array(NIGHT_SKY if night else DAY_SKY, np.uint8)
        y = np.arange(sh)[:, None] / (fl * 0.95) * (len(bands) - 1)
        y = np.clip(y, 0, len(bands) - 1 - 1e-6)
        i = np.floor(y).astype(int)
        i = np.where(y - i > bayer(sh, sw), np.minimum(i + 1, len(bands) - 1), i)
        im = Image.fromarray(bands[i], "RGB").convert("RGBA")
        d = ImageDraw.Draw(im)
        mx, my = int(sw * 0.8), int(sh * 0.2)
        if night:
            d.ellipse([mx - 10, my - 10, mx + 10, my + 10], fill=(244, 238, 214))
            d.ellipse([mx - 5, my - 5, mx - 1, my - 1], fill=(220, 214, 190))
            d.ellipse([mx + 3, my + 2, mx + 6, my + 5], fill=(220, 214, 190))
        else:
            d.ellipse([mx - 16, my - 16, mx + 16, my + 16], fill=(255, 236, 170))
            d.ellipse([mx - 12, my - 12, mx + 12, my + 12], fill=(255, 246, 204))
        far, near = NIGHT_HILLS if night else DAY_HILLS
        for x in range(sw):
            u = x / sw * 6.283
            yf = int(fl - 46 - 14 * math.sin(u * 1.2 + 0.6) - 6 * math.sin(u * 3.1))
            yn = int(fl - 20 - 9 * math.sin(u * 1.7 + 2.0) - 4 * math.sin(u * 4.3 + 1))
            d.line([(x, yf), (x, fl)], fill=far)
            d.line([(x, yn), (x, fl)], fill=near)
        return im

    def make_cloud(self, w):
        h = w // 2
        im = Image.new("RGBA", (w + 2, h + 4), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        blobs = [(0.0, 0.45, 0.38, 1.0), (0.2, 0.12, 0.62, 0.95), (0.45, 0.28, 0.82, 0.98), (0.62, 0.5, 1.0, 1.0)]
        for col, off in (((226, 222, 250, 255), 2), ((255, 255, 255, 255), 0)):
            for a, b, c, e in blobs:
                d.ellipse([a * w, b * h + off, c * w, e * h + off], fill=col)
        return im

    def make_taskbar(self):
        sw, tb = self.sw, self.tb
        im = Image.new("RGBA", (sw, tb), (30, 24, 54, 255))
        d = ImageDraw.Draw(im)
        d.line([(0, 0), (sw, 0)], fill=(92, 80, 150))
        d.rectangle([3, 2, 13, 11], fill=(150, 110, 255))
        d.rectangle([4, 3, 12, 10], fill=(176, 138, 255))
        for p in ((6, 5), (8, 4), (10, 5)):
            d.point(p, fill=WHITE)
        d.rectangle([6, 7, 10, 9], fill=WHITE)
        colors = [(110, 170, 255), (255, 190, 90), (130, 220, 150), (255, 130, 160), (90, 200, 220)]
        x0 = sw // 2 - (5 * 9 + 4 * 4) // 2
        for i, c in enumerate(colors):
            xx = x0 + i * 13
            d.rectangle([xx, 2, xx + 8, 10], fill=c)
            d.line([(xx, 2), (xx + 8, 2)], fill=tuple(min(255, v + 50) for v in c))
        d.line([(x0 + 2, 12), (x0 + 6, 12)], fill=(220, 220, 255))
        draw_text(im, "09:41", sw - 18, 4, 1, (235, 232, 255), shadow=False, outline=(30, 24, 54))
        return im

    def make_window(self, ww, wh):
        im = Image.new("RGBA", (ww, wh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        dark, mid, body = (110, 104, 140), (190, 184, 214), (208, 204, 226)
        d.rectangle([0, 0, ww - 1, wh - 1], fill=INK)
        d.rectangle([0, 0, ww - 2, wh - 2], fill=WHITE)
        d.rectangle([1, 1, ww - 2, wh - 2], fill=dark)
        d.rectangle([1, 1, ww - 3, wh - 3], fill=body)
        a, b = np.array((98, 64, 208)), np.array((186, 120, 255))
        for x in range(3, ww - 3):
            u = round((x - 3) / (ww - 6) * 5) / 5
            d.line([(x, 3), (x, 13)], fill=tuple(int(v) for v in a + (b - a) * u))
        draw_text(im, "NOTES.TXT", 6, 5, 1, WHITE, center=False, shadow=False, outline=(80, 52, 180))
        for k in range(3):
            bx = ww - 4 - 10 * (k + 1)
            d.rectangle([bx, 4, bx + 8, 11], fill=INK)
            d.rectangle([bx, 4, bx + 7, 10], fill=WHITE)
            d.rectangle([bx + 1, 5, bx + 7, 10], fill=dark)
            d.rectangle([bx + 1, 5, bx + 6, 9], fill=body)
            if k == 0:
                d.line([(bx + 2, 6), (bx + 5, 9)], fill=INK)
                d.line([(bx + 2, 9), (bx + 5, 6)], fill=INK)
            elif k == 1:
                d.rectangle([bx + 2, 6, bx + 5, 9], outline=INK)
            else:
                d.line([(bx + 2, 9), (bx + 5, 9)], fill=INK)
        d.rectangle([4, 16, ww - 5, wh - 5], fill=dark)
        d.rectangle([5, 17, ww - 5, wh - 5], fill=WHITE)
        rng = np.random.default_rng(4)
        y, ln = 22, 0
        while y < wh - 14:
            ln = int(rng.uniform(0.3, 0.85) * (ww - 22))
            d.rectangle([10, y, 10 + ln, y + 2], fill=mid)
            y += 8
        self.caret = (10 + ln + 3, y - 9)
        return im

    def make_outer(self):
        W, H = self.W, self.H
        yy, xx = np.mgrid[0:H + 24, 0:W + 24]
        check = ((xx // 12 + yy // 12) % 2).astype(bool)
        self.checker = Image.fromarray(np.where(check[..., None], np.array([58, 40, 104], np.uint8),
                                                np.array([68, 48, 118], np.uint8)).astype(np.uint8), "RGB").convert("RGBA")
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        sx, sy, sw, sh = self.sx, self.sy, self.sw, self.sh
        x0, y0, x1, y1 = sx - 8, sy - 8, sx + sw + 7, sy + sh + 22
        bez, shade = (232, 226, 246), (196, 188, 220)
        d.rectangle([x0 + 1, y0, x1 - 1, y1], fill=INK)
        d.rectangle([x0, y0 + 1, x1, y1 - 1], fill=INK)
        d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], fill=bez)
        d.rectangle([x0 + 2, y1 - 3, x1 - 2, y1 - 1], fill=shade)
        d.rectangle([sx - 2, sy - 2, sx + sw + 1, sy + sh + 1], fill=INK)
        draw_text(lay, "DESKMATE", W // 2, sy + sh + 8, 1, (120, 104, 170), shadow=False, outline=bez)
        d.rectangle([x1 - 14, sy + sh + 10, x1 - 11, sy + sh + 11], fill=(110, 224, 120))
        d.rectangle([W // 2 - 16, y1 + 1, W // 2 + 15, y1 + 18], fill=INK)
        d.rectangle([W // 2 - 15, y1 + 1, W // 2 + 14, y1 + 17], fill=shade)
        d.rectangle([W // 2 - 50, y1 + 18, W // 2 + 49, y1 + 26], fill=INK)
        d.rectangle([W // 2 - 49, y1 + 19, W // 2 + 48, y1 + 25], fill=bez)
        self.bezel = lay

    # ----- elemen
    def cat(self, img, name, i, x, feet, left=False, rise=0):
        im = self.sp.get(name, i, left)
        y = int(feet - im.height + 3 - rise)
        comp(img, im, x - im.width / 2, y)
        return y

    def anim(self, name, u, rate, mode="loop"):
        n = self.sp.count(name)
        i = int(u * FPS) // rate
        return i % n if mode == "loop" else min(i, n - 1)

    def cursor(self, img, x, y):
        comp(img, self.cur, x, y)

    def bubble(self, img, text, x, top, width=None):
        age = self.t - BUBBLES[text]
        if age < 0:
            return
        n = min(len(text), int(age / TYPE) + 1)
        s, pad = 2, 4
        width = width or self.sw
        w, h = text_width(text, s) + pad * 2, 7 * s + pad * 2
        x0 = int(min(max(x - w / 2, 2), width - w - 3))
        y1 = int(top) - 6
        y0 = y1 - h
        d = ImageDraw.Draw(img)
        d.rectangle([x0 + 1, y0, x0 + w - 1, y1], fill=INK)
        d.rectangle([x0, y0 + 1, x0 + w, y1 - 1], fill=INK)
        d.rectangle([x0 + 1, y0 + 1, x0 + w - 1, y1 - 1], fill=WHITE)
        tx = int(min(max(x, x0 + 6), x0 + w - 6))
        for k in range(4):
            d.line([(tx - 3 + k, y1 + k), (tx + 3 - k, y1 + k)], fill=INK)
        for k in range(3):
            d.line([(tx - 2 + k, y1 + k), (tx + 2 - k, y1 + k)], fill=WHITE)
        draw_text(img, text, x0 + pad + 1, y0 + pad, s, INK, center=False, n=n, shadow=False, outline=WHITE)

    def sparkles(self, img, t0, x, y):
        age = self.t - t0
        if not 0 <= age < 0.5:
            return
        d = ImageDraw.Draw(img)
        r = 8 + age * 80
        for k in range(8):
            if age > 0.35 and (int(age * 30) + k) % 2:
                continue
            a = k * math.pi / 7
            px, py = x + math.cos(a) * r * 1.3, y - math.sin(a) * r * 0.8
            col = YELLOW if k % 2 else WHITE
            sz = 2 if age < 0.3 else 1
            d.rectangle([px - sz, py, px + sz, py], fill=col)
            d.rectangle([px, py - sz, px, py + sz], fill=col)

    def dust(self, img, t_a, t_b, xfun, feet, dirn):
        d = ImageDraw.Draw(img)
        for k in range(int((min(self.t, t_b) - t_a) / 0.08) + 1):
            ts = t_a + k * 0.08
            age = self.t - ts
            if 0 <= age < 0.35:
                x = xfun(ts) - dirn * 34 + (k % 3 - 1) * 3
                y = feet - 3 - age * 16
                sz = 3 if age < 0.12 else 2 if age < 0.24 else 1
                d.rectangle([x - sz, y - sz + 1, x + sz, y + sz + 1], fill=(196, 188, 220))
                d.rectangle([x - sz, y - sz, x + sz, y + sz], fill=(240, 236, 250))

    def hearts(self, img, times, x, y):
        for k, t0 in enumerate(times):
            age = self.t - t0
            if 0 <= age < 0.9 and not (age > 0.7 and int(age * 20) % 2):
                hx = x + (14 if k % 2 else -14)
                hy = y - 6 - age * 40
                draw_text(img, "♥", hx, hy, 2, PINK)
                draw_text(img, "+1", hx - 16, hy + 4, 1, YELLOW)

    def confetti(self, img, t0, x, y):
        age = self.t - t0
        if not 0 <= age < 1.5:
            return
        d = ImageDraw.Draw(img)
        vx, vy, ci = self.conf
        for k in range(len(vx)):
            px, py = x + vx[k] * age, y + vy[k] * age + 150 * age * age
            if (int(age * 12) + k) % 2:
                d.rectangle([px, py, px + 2, py + 1], fill=RAINBOW[ci[k]])
            else:
                d.rectangle([px, py, px + 1, py + 2], fill=RAINBOW[ci[k]])

    def zzz(self, img, t_a, x, y):
        k = 0
        while t_a + k * 0.7 <= self.t:
            age = self.t - (t_a + k * 0.7)
            if age < 1.6:
                draw_text(img, "Z", x + age * 16 + (k % 2) * 6, y - age * 26, 1 if age < 0.5 else 2, (130, 180, 255))
            k += 1

    def poof(self, img, t0, cx, cy, w):
        age = self.t - t0
        if not 0 <= age < 0.4 or (age > 0.28 and int(age * 30) % 2):
            return
        d = ImageDraw.Draw(img)
        for k in range(10):
            a = k / 10 * 6.283
            r = 3 + age * 22
            px, py = cx + math.cos(a) * (w * 0.35 + age * 40), cy + math.sin(a) * (w * 0.25 + age * 30)
            d.ellipse([px - r, py - r, px + r, py + r], fill=(240, 236, 250), outline=(196, 188, 220))

    def exclaim(self, img, t0, x, top):
        age = self.t - t0
        if 0 <= age < 0.6:
            draw_text(img, "!", x + 10, top - 30 - (4 if age < 0.1 else 0), 3, RED)

    def timer(self, img, x, text, label="FOCUS"):
        pw, ph = 70, 30
        px = int(min(max(x - 0.2 * self.sw - pw / 2, 4), self.sw - pw - 4))
        py = self.floor - 118
        d = ImageDraw.Draw(img)
        d.rectangle([px - 1, py - 1, px + pw + 1, py + ph + 1], fill=INK)
        d.rectangle([px, py, px + pw, py + ph], fill=(120, 96, 210))
        d.rectangle([px + 1, py + 1, px + pw - 1, py + ph - 1], fill=(54, 36, 110))
        draw_text(img, label, px + pw / 2, py + 4, 1, LAV, shadow=False, outline=(54, 36, 110))
        draw_text(img, text, px + pw / 2, py + 14, 2, YELLOW)

    def window(self, img, wl, wt, scale=1.0):
        if scale <= 0:
            return
        im = self.win
        if scale < 1:
            im = im.resize((self.ww, max(1, int(self.wh * scale))), Image.NEAREST)
        comp(img, im, wl, wt + (self.wh - im.height) / 2)
        if scale >= 1 and int(self.t * 2) % 2 == 0:
            ImageDraw.Draw(img).rectangle([wl + self.caret[0], wt + self.caret[1],
                                           wl + self.caret[0], wt + self.caret[1] + 4], fill=INK)

    def win_geom(self):
        wl0 = self.cx - self.ww / 2 + (22 if self.vertical else -20)
        wt0 = self.floor - self.wh - 10
        mdx, mdy = (14, -24) if self.vertical else (40, -24)
        return wl0, wt0, mdx, mdy

    # ----- adegan di dalam layar desktop
    def s2(self, scr):
        u = self.t - S2
        cx, fl = self.cx, self.floor
        if u < 0.6:
            return
        if u < 1.2:
            v = (u - 0.6) / 0.6
            feet = lerp(-20, fl, v * v)
            d = ImageDraw.Draw(scr)
            for k in (-22, 0, 22):                               # garis jatuh
                d.line([(cx + k, feet - 120 - abs(k)), (cx + k, feet - 90 - abs(k))], fill=WHITE)
            self.cat(scr, "fall", self.anim("fall", u, 4), cx, feet)
            return
        if u < 1.5:
            self.cat(scr, "land", self.anim("land", u - 1.2, 5, "once"), cx, fl)
        elif u < 1.95:
            self.cat(scr, "idle", self.anim("idle", u, 9), cx, fl)
        else:
            top = self.cat(scr, "wave_hello", self.anim("wave_hello", u - 1.95, 5), cx, fl)
            self.bubble(scr, "HI THERE!", cx, top)
        self.sparkles(scr, S2 + 1.2, cx, fl - 10)

    def s3(self, scr):
        u = self.t - S3
        cx, fl, sw = self.cx, self.floor, self.sw
        far, lx, cy = cx + 0.24 * sw, cx - 0.18 * sw, fl - 50
        if u < 0.4:
            self.cat(scr, "idle", 0, cx, fl)
            self.cursor(scr, lerp(far + 60, far, ease(u / 0.4)), cy)
        elif u < 1.8:
            def xf(ts):
                return lerp(cx, far - 14, (ts - S3 - 0.4) / 1.4)
            self.dust(scr, S3 + 0.4, S3 + 1.8, xf, fl, 1)
            self.cat(scr, "run", self.anim("run", u, 3), xf(self.t), fl)
            self.cursor(scr, far, cy)
        elif u < 2.4:
            top = self.cat(scr, "sit", 0, far - 14, fl)
            self.cursor(scr, far, cy)
            self.exclaim(scr, S3 + 1.8, far - 14, top)
        elif u < 3.2:
            self.cat(scr, "pounce_ready", self.anim("pounce_ready", u, 4), far - 14, fl, left=True)
            self.cursor(scr, lerp(far, lx - 10, ease((u - 2.4) / 0.5)), fl - 30)
        elif u < 3.8:
            v = (u - 3.2) / 0.6
            self.cat(scr, "pounce", self.anim("pounce", u - 3.2, 6, "once"), lerp(far - 14, lx, ease(v)), fl,
                     left=True, rise=math.sin(math.pi * v) * 34)
            self.cursor(scr, lx - 10, fl - 30)
        elif u < 4.3:
            self.cat(scr, "sit", 0, lx, fl, left=True)
            v = ease((u - 3.8) / 0.5)
            self.cursor(scr, lerp(lx - 10, lx - 46, v), lerp(fl - 30, fl - 70, v))
        else:
            top = self.cat(scr, "swat", self.anim("swat", u, 5), lx, fl, left=True)
            self.cursor(scr, lx - 46 + math.sin(u * 18) * 2, fl - 70)
            self.hearts(scr, [S3 + 4.4, S3 + 4.75, S3 + 5.1, S3 + 5.45], lx, top)
            self.bubble(scr, "GOTCHA!", lx, top)

    def s4(self, scr):
        u = self.t - S4
        ww, wh, fl, sw, cx = self.ww, self.wh, self.floor, self.sw, self.cx
        wl0, wt0, mdx, mdy = self.win_geom()
        md = ease((u - 3.6) / 1.0) if u > 3.6 else 0
        wl, wt = wl0 + mdx * md, wt0 + mdy * md
        self.window(scr, wl, wt, min(1.0, u / 0.2))
        start = cx - 0.18 * sw
        cl = self.sp.get("climb", 0)
        side = wl0 + 2 - (cl.getbbox()[2] - cl.width / 2)
        hx = wl + ww + 4
        if u < 0.8:
            self.cat(scr, "walk", self.anim("walk", u, 4), lerp(start, side, u / 0.8), fl, left=side < start)
        elif u < 2.3:
            self.cat(scr, "climb", self.anim("climb", u, 5), side, lerp(fl, wt + 10, (u - 0.8) / 1.5))
        elif u < 2.6:
            self.cat(scr, "land", self.anim("land", u - 2.3, 5, "once"), wl + 28, wt)
        elif u < 3.6:
            self.cat(scr, "walk", self.anim("walk", u, 4), lerp(wl + 28, wl + ww * 0.62, (u - 2.6) / 1.0), wt)
        elif u < 4.6:
            top = self.cat(scr, "sit", 0, wl + ww * 0.62, wt)
            self.cursor(scr, wl + ww * 0.3, wt + 7)
            self.bubble(scr, "WHOA!", wl + ww * 0.62, top)
        elif u < 5.1:
            self.cat(scr, "walk", self.anim("walk", u, 4), lerp(wl + ww * 0.62, wl + ww - 8, (u - 4.6) / 0.5), wt)
        elif u < 6.5:
            i = self.anim("hang", u, 6)
            self.cat(scr, "hang", i, hx, wt - 8 + self.sp.get("hang", i).height)
            self.bubble(scr, "UH OH...", hx, wt - 8)
        elif u < 7.0:
            v = (u - 6.5) / 0.5
            top = self.cat(scr, "fall", self.anim("fall", u, 3), hx, lerp(wt + 90, fl, v * v))
            self.bubble(scr, "WHEEE!", hx, top)
        else:
            if u < 7.3:
                self.cat(scr, "land", self.anim("land", u - 7.0, 5, "once"), hx, fl)
            else:
                self.cat(scr, "happy", 0, hx, fl)
            self.sparkles(scr, S4 + 7.0, hx, fl - 10)

    def s5(self, scr):
        u = self.t - S5
        fl, sw, ww, wh = self.floor, self.sw, self.ww, self.wh
        wl0, wt0, mdx, mdy = self.win_geom()
        wl, wt = wl0 + mdx, wt0 + mdy
        land_x = wl + ww + 4
        x = min(land_x, sw - self.sp.get("laptop_focus", 0).width / 2 - 4)
        if u < 0.12:
            self.window(scr, wl, wt, 1 - u / 0.12)
        if x < land_x - 1 and u < 0.5:
            self.cat(scr, "walk", self.anim("walk", u, 4), lerp(land_x, x, u / 0.5), fl, left=True)
        elif u < 3.0:
            top = self.cat(scr, "laptop_focus", self.anim("laptop_focus", u, 6), x, fl)
            if u < 1.3:
                self.bubble(scr, "FOCUS TIME!", x, top)
            else:
                secs = int(round(1500 * (1 - min(1.0, (u - 1.3) / 1.6))))
                self.timer(scr, x, f"{secs // 60:02d}:{secs % 60:02d}")
        elif u < 4.2:
            top = self.cat(scr, "celebrate", self.anim("celebrate", u, 5), x, fl)
            if int(u * 6) % 2 == 0:
                self.timer(scr, x, "DONE!", "25 MIN")
            self.confetti(scr, S5 + 3.0, x, top + 10)
        else:
            top = self.cat(scr, "drinking", self.anim("drinking", u, 8), x, fl)
            self.bubble(scr, "STAY HYDRATED!", x, top)
        self.poof(scr, S5, wl + ww / 2, wt + wh / 2, ww)

    def s6(self, scr):
        u = self.t - S6
        x, fl = self.cx + 0.05 * self.sw, self.floor
        if u < 1.7:
            self.cat(scr, "eating", self.anim("eating", u, 6), x, fl)
        elif u < 3.4:
            self.cat(scr, "yarn_play", self.anim("yarn_play", u, 5), x, fl)
        else:
            top = self.cat(scr, "in_box", self.anim("in_box", u, 10), x, fl)
            self.hearts(scr, [S6 + 4.0, S6 + 4.5], x, top)

    def s7(self, scr):
        u = self.t - S7
        x, fl = self.cx, self.floor
        lift = ease(min(1.0, u / 0.3)) * 70
        if u < 2.7:
            if u < 1.2:
                top = self.cat(scr, "held", self.anim("held", u, 7), x, fl - lift)
            else:
                top = self.cat(scr, "held_angry", self.anim("held_angry", u, 3), x, fl - lift)
            self.cursor(scr, x - 4, top + 8)
            if u >= 1.2:
                self.bubble(scr, "HEY!! PUT ME DOWN!", x, top)
        elif u < 2.95:
            v = (u - 2.7) / 0.25
            self.cat(scr, "fall", self.anim("fall", u, 3), x, lerp(fl - 70, fl, v * v))
        else:
            self.cat(scr, "land" if u < 3.2 else "angry", 0, x, fl)
            self.sparkles(scr, S7 + 2.95, x, fl - 10)

    def s8(self, scr):
        u = self.t - S8
        top = self.cat(scr, "pillow_sleep", self.anim("pillow_sleep", u, 10), self.cx, self.floor)
        self.zzz(scr, S8 + 0.5, self.cx + 24, top + 24)

    def screen(self, t):
        mix = min(1.0, max(0.0, (t - S8) / 0.8))
        if mix <= 0:
            scr = self.day.copy()
        elif mix >= 1:
            scr = self.night.copy()
        else:
            scr = Image.fromarray(np.where((self.dither < mix)[..., None], self.night_a, self.day_a), "RGBA")
        if mix < 0.5:
            for k, (cl, yf, spd, x0) in enumerate(zip(self.clouds, (0.1, 0.26, 0.38), (6, 4, 9), (40, 300, 520))):
                span = self.sw + cl.width
                comp(scr, cl, (x0 + t * spd) % span - cl.width, yf * self.sh)
        if mix > 0.4:
            d = ImageDraw.Draw(scr)
            for x, y, ph in zip(*self.nstars):
                if math.sin(t * 3 + ph) > -0.3:
                    d.point((x, y), fill=WHITE if ph > 3 else YELLOW)
        comp(scr, self.taskbar, 0, self.floor)
        scene = (self.s2 if t < S3 else self.s3 if t < S4 else self.s4 if t < S5 else
                 self.s5 if t < S6 else self.s6 if t < S7 else self.s7 if t < S8 else self.s8)
        scene(scr)
        for c in CUTS:                                    # kilatan putih saat ganti adegan
            if 0 <= t - c < 0.1:
                a = np.array(scr)
                a[self.dither >= (t - c) / 0.1] = WHITE + (255,)
                scr = Image.fromarray(a, "RGBA")
        return scr

    # ----- teks besar di atas layar
    def caption(self, fr, t):
        for a, b, text, style in CAPTIONS:
            if a <= t < b:
                break
        else:
            return
        age, maxw = t - a, self.W - 16
        for s, nl in ((4, 1), (3, 1), (4, 2), (3, 2), (2, 2)):
            lines = wrap(text, s, maxw)
            if len(lines) <= nl and all(text_width(ln, s) <= maxw for ln in lines):
                break
        if age < 0.08 and all(text_width(ln, s + 1) <= maxw for ln in lines):
            s += 1                                        # "pop" saat muncul
        wave = 0
        if style == "rainbow":
            def color(i):
                return RAINBOW[(i + int(t * 8)) % 6]
            wave = 2
        elif style == "alarm":
            color = RED if int(t * 10) % 2 else YELLOW
        elif style == "punch":
            color = PINK
        elif style == "soft":
            color, wave = LAV, 1
        else:
            color = YELLOW
        lh = 9 * s
        y0 = 88 - len(lines) * lh // 2 if self.vertical else 12
        for k, ln in enumerate(lines):
            draw_text(fr, ln, self.W / 2, y0 + k * lh, s, color, wave=wave, t=t * (0.5 if style == "soft" else 1))

    # ----- layar judul
    def starfield(self, fr, t):
        d = ImageDraw.Draw(fr)
        for x0, y, spd in zip(*self.field):
            x = (x0 - t * spd) % self.W
            col = (255, 255, 255) if spd > 30 else (170, 160, 230) if spd > 12 else (100, 90, 170)
            d.rectangle([x, y, x + (1 if spd > 30 else 0), y], fill=col)

    def intro(self, t):
        W, H = self.W, self.H
        fr = Image.new("RGBA", (W, H), (14, 10, 32, 255))
        self.starfield(fr, t)
        s = 6 if self.vertical else 8
        word = "DESKMATE"
        x0 = W / 2 - text_width(word, s) / 2
        ly = H * (0.34 if self.vertical else 0.3)
        for i, ch in enumerate(word):
            age = t - (0.3 + 0.12 * i)
            if age < 0:
                continue
            if age < 0.22:
                y = ly - (1 - age / 0.22) ** 2 * (ly + 60)
            elif age < 0.37:
                y = ly - math.sin((age - 0.22) / 0.15 * math.pi) * 6
            else:
                y = ly + (round(math.sin(t * 6 - i * 0.8) * 2) if t > 1.6 else 0)
            draw_text(fr, ch, x0 + i * 6 * s, y, s, RAINBOW[i % 6], center=False)
        feet = ly + 7 * s + 30 + 92
        if t >= 1.3:
            age = t - 1.3
            im = self.sp.get("meow", self.anim("meow", age, 8))
            v = min(1.0, age / 0.12)
            im2 = im.resize((im.width, max(1, int(im.height * (0.4 + 0.6 * v)))), Image.NEAREST)
            comp(fr, im2, W / 2 - im.width / 2, feet - im2.height + 3)
        if 1.8 <= t < 2.7 and int((t - 1.8) * 3) % 2 == 0:
            draw_text(fr, "PRESS START", W / 2, feet + 16, 2, WHITE)
        elif t >= 2.7:
            draw_text(fr, "PRESS START", W / 2, feet + 16, 2, YELLOW if int(t * 20) % 2 else WHITE)
        if t >= 1.0:
            draw_text(fr, "A TINY CAT FOR YOUR DESKTOP", W / 2, (feet + 44) if self.vertical else H - 28, 1, LAV)
        return fr

    def outro(self, t):
        W, H = self.W, self.H
        u = t - S10
        fr = Image.new("RGBA", (W, H), (30, 18, 62, 255))
        self.starfield(fr, t)
        top = 180 if self.vertical else 40
        ctop = self.cat(fr, "wave_hello", self.anim("wave_hello", u, 5), W / 2, top + 94 - 3)
        self.bubble(fr, "BYE BYE!", W / 2, ctop, width=W)
        s = 6 if self.vertical else 7
        y = top + 104
        draw_text(fr, "DESKMATE", W / 2, y, s, lambda i: RAINBOW[(i + int(t * 8)) % 6], wave=2, t=t)
        y += 7 * s + 14
        for text, ss, col, delay in (("YOUR TINY DESKTOP CAT", 2, LAV, 0.5),
                                     ("FREE ~ OPEN SOURCE ~ WINDOWS 10/11", 2, WHITE, 0.9),
                                     (REPO, 2, (255, 206, 170), 1.3)):
            for ln in wrap(text, ss, W - 16):
                if u > delay:
                    draw_text(fr, ln, W / 2, y, ss, col, n=int((u - delay) / 0.03) + 1)
                y += 7 * ss + 6
            y += 4
        if u > 1.9 and int(u * 3) % 2 == 0:
            draw_text(fr, "> DOWNLOAD NOW", W / 2, y + 8, 2, YELLOW)
        return fr

    # ----- satu frame
    def frame(self, t):
        self.t = t
        if t < S2:
            fr = self.intro(t)
        elif t >= S10:
            fr = self.outro(t)
        else:
            scr = self.screen(t)
            dx, dy = shake(t)
            if dx or dy:
                moved = Image.new("RGBA", scr.size, BLACK + (255,))
                moved.paste(scr, (dx, dy))
                scr = moved
            if self.vertical:
                o = int(t * 8) % 24
                fr = self.checker.crop((o, o, o + self.W, o + self.H))
                fr.alpha_composite(self.bezel)
                fr.paste(scr, (self.sx, self.sy))
            else:
                fr = scr
            self.caption(fr, t)
        if 3.0 <= t < S2:
            wipe(fr, (t - 3.0) / 0.3)
        elif S2 <= t < S2 + 0.3:
            wipe(fr, 1 - (t - S2) / 0.3)
        elif S9 <= t < S10:
            wipe(fr, (t - S9) / (S10 - S9))
        elif S10 <= t < S10 + 0.3:
            wipe(fr, 1 - (t - S10) / 0.3)
        if t > END - 0.6:                                  # pudar ke hitam dengan dither
            a = np.array(fr)
            a[self.fdither < (t - (END - 0.6)) / 0.5] = BLACK + (255,)
            fr = Image.fromarray(a, "RGBA")
        return fr

    def output(self, t):
        a = np.asarray(self.frame(t).convert("RGB"))
        big = a.repeat(PX, 0).repeat(PX, 1)
        big[PX - 1::PX] = (big[PX - 1::PX].astype(np.uint16) * 215 >> 8).astype(np.uint8)   # garis scanline CRT
        return big


# ---------------------------------------------------------------- suara
_NOISE = np.random.default_rng(3).uniform(-1, 1, SR * 2)


def mf(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def osc(freq, dur, kind="square", duty=0.5, slide=None, vib=0.0):
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    f = freq * (slide / freq) ** (t / dur) if slide else np.full(n, float(freq))
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * 7 * t))
    ph = np.cumsum(f) / SR
    if kind == "square":
        return np.where(ph % 1 < duty, 1.0, -1.0)
    if kind == "tri":
        return 4 * np.abs(ph % 1 - 0.5) - 1
    if kind == "sine":
        return np.sin(2 * np.pi * ph)
    return _NOISE[ph.astype(int) % len(_NOISE)]           # derau 8-bit (sample-and-hold)


def note(freq, dur, vol, kind="square", duty=0.5, slide=None, vib=0.0, attack=0.004, release=0.03, decay=None):
    w = osc(freq, dur, kind, duty, slide, vib)
    n = len(w)
    e = np.ones(n)
    a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    if a:
        e[:a] = np.linspace(0, 1, a)
    if decay:
        e *= np.exp(-np.arange(n) / SR / decay)
    if r:
        e[-r:] *= np.linspace(1, 0, r)
    return w * e * vol


def layer(*sigs):
    """Jumlahkan beberapa sinyal yang panjangnya berbeda."""
    out = np.zeros(max(len(s) for s in sigs))
    for s in sigs:
        out[:len(s)] += s
    return out


def load_wav(name, pitch=1.0, vol=0.8):
    with wave.open(str(ROOT / "sounds" / name)) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    if ch == 2:
        data = data.reshape(-1, 2).mean(1)
    n = int(len(data) * SR / sr / pitch)
    return np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data) * vol


BPM = 150
STEP = 60 / BPM / 2
BAR = STEP * 8
CHORDS = [(36, (60, 64, 67)), (43, (59, 62, 67)), (45, (60, 64, 69)), (41, (60, 65, 69))]   # C G Am F
MELODY = [
    [72, None, 76, 79, 84, None, 79, 76], [74, None, 79, 83, 86, None, 83, 79],
    [76, None, 72, 76, 81, 79, 76, 72], [77, 76, 74, 72, 74, None, 79, None],
    [84, 84, None, 83, 84, None, 79, None], [83, 83, None, 81, 79, None, 74, None],
    [76, 79, 81, 84, 83, 81, 79, 76], [77, None, 81, None, 79, 77, 76, 74],
]


class Mix:
    def __init__(self):
        self.music = np.zeros(int(END * SR))
        self.fx = np.zeros(int(END * SR))
        self.duck = np.zeros(int(END * SR))

    def add(self, buf, t0, sig):
        i = int(t0 * SR)
        if 0 <= i < len(buf):
            j = min(len(buf), i + len(sig))
            buf[i:j] += sig[:j - i]

    def m(self, t0, sig):
        self.add(self.music, t0, sig)

    def f(self, t0, sig):
        self.add(self.fx, t0, sig)

    def cat(self, t0, name, pitch=1.0, vol=0.8):
        sig = load_wav(name, pitch, vol)
        self.f(t0, sig)
        self.add(self.duck, t0, np.ones(len(sig)))


def kick():
    return note(150, 0.14, 0.55, "sine", slide=42, release=0.02, decay=0.07)


def snare():
    return layer(note(7000, 0.12, 0.22, "noise", decay=0.045), note(190, 0.06, 0.12, "tri", decay=0.03))


def hat(v):
    return note(12000, 0.03, v, "noise", decay=0.01)


def groove(mx, t0, t1, bar0=0):
    bar, t = bar0, t0
    while t < t1 - 0.01:
        root, tones = CHORDS[bar % 4]
        mel = MELODY[bar % 8]
        for s in range(8):
            ts = t + s * STEP
            if ts >= t1:
                break
            mx.m(ts, note(mf(root + 12 * (s % 2)), STEP * 0.85, 0.30, "tri", release=0.02))
            if s in (0, 4):
                mx.m(ts, kick())
            if s in (2, 6):
                mx.m(ts, snare())
            mx.m(ts, hat(0.05 if s % 2 else 0.035))
            if mel[s] is not None:
                k = 1
                while s + k < 8 and mel[s + k] is None and k < 2:
                    k += 1
                mx.m(ts, note(mf(mel[s]), STEP * k * 0.92, 0.12, "square", duty=0.25, vib=0.006, decay=0.5))
        for s in range(16):
            ts = t + s * STEP / 2
            if ts >= t1:
                break
            mx.m(ts, note(mf(tones[(0, 1, 2, 1)[s % 4]] + 12), STEP / 2 * 0.8, 0.045, "square", duty=0.125, release=0.01))
        t += BAR
        bar += 1


def blip(freq=1100, vol=0.05):
    return note(freq, 0.03, vol, "square")


def thud(vol=0.45):
    return layer(note(140, 0.16, vol, "sine", slide=45, decay=0.06), note(5000, 0.06, vol * 0.35, "noise", decay=0.03))


def whistle(dur, hi=1800, lo=500):
    return note(hi, dur, 0.14, "tri", slide=lo, vib=0.01, release=0.05)


def whoosh(dur):
    n = int(dur * SR)
    return note(9000, dur, 0.12, "noise") * np.sin(np.linspace(0, np.pi, n))


def chime(f, notes=(1568, 2093), vol=0.06):
    for k, fr in enumerate(notes):
        f(k * 0.05, note(fr, 0.08, vol, "square", duty=0.25, decay=0.05))


def build_audio():
    mx = Mix()
    f = mx.f
    # ---- intro: tiap huruf logo jatuh = satu nada naik
    for i, m in enumerate([72, 74, 76, 77, 79, 81, 83, 84]):
        t0 = 0.3 + 0.12 * i + 0.22
        mx.m(t0, note(mf(m), 0.1, 0.16, "square", decay=0.08))
        mx.m(t0, note(mf(m - 24), 0.1, 0.1, "tri"))
    mx.cat(1.4, "meow1.wav", 1.08)
    for k in range(8):                                    # denyut menunggu "PRESS START"
        ts = 1.6 + k * STEP
        mx.m(ts, note(mf(36 + 12 * (k % 2)), STEP * 0.8, 0.22, "tri"))
        mx.m(ts, hat(0.03))
    mx.m(1.6, kick())
    f(2.7, note(988, 0.07, 0.15, "square"))
    f(2.77, note(1319, 0.35, 0.15, "square", decay=0.15))
    f(3.0, whoosh(0.35))
    # ---- musik utama, lagu nina bobo, lalu penutup
    groove(mx, S2, S8)
    for k, m in enumerate([76, 79, 84, 79, 77, 81, 84, 81]):
        ts = S8 + 0.2 + k * 0.45
        mx.m(ts, note(mf(m), 0.6, 0.14, "tri", decay=0.35))
        mx.m(ts, note(mf(m + 12), 0.4, 0.04, "sine", decay=0.2))
    mx.m(S8 + 0.2, note(mf(48), 1.8, 0.12, "tri", decay=1.0))
    mx.m(S8 + 2.0, note(mf(41), 1.8, 0.12, "tri", decay=1.0))
    f(S9, whoosh(0.3))
    groove(mx, S10, S10 + 2 * BAR, bar0=4)
    end = S10 + 2 * BAR
    for k, m in enumerate([72, 76, 79, 84]):
        mx.m(end + k * 0.09, note(mf(m), 0.12, 0.14, "square"))
    for m in (60, 64, 67, 72):
        mx.m(end + 0.4, note(mf(m), 1.3, 0.07, "square", duty=0.25, decay=0.6))
    mx.m(end + 0.4, note(mf(36), 1.3, 0.3, "tri", decay=0.6))
    mx.m(end + 0.4, kick())
    mx.m(end + 0.4, note(6000, 1.0, 0.12, "noise", decay=0.35))
    # ---- efek suara per adegan
    for k in range(9):                                    # sirene "INCOMING!!"
        f(S2 + 0.2 + k * 0.1, note(880 if k % 2 == 0 else 660, 0.09, 0.07, "square", duty=0.25))
    f(S2 + 0.6, whistle(0.6))
    f(S2 + 1.2, thud())
    chime(lambda d, s: f(S2 + 1.22 + d, s))
    mx.cat(S2 + 1.95, "meow2.wav")
    for k in range(14):                                   # langkah lari
        f(S3 + 0.4 + k * 0.1, note(6000, 0.02, 0.04, "noise", decay=0.008))
    f(S3 + 1.8, note(660, 0.08, 0.1, "square", slide=1320))
    f(S3 + 3.2, note(260, 0.14, 0.16, "square", duty=0.25, slide=780))
    f(S3 + 3.8, thud(0.2))
    for t0 in (S3 + 4.4, S3 + 4.75, S3 + 5.1, S3 + 5.45):
        f(t0, layer(note(5000, 0.05, 0.2, "noise", decay=0.02), note(600, 0.05, 0.08, "square", slide=300)))
        chime(lambda d, s, t0=t0: f(t0 + 0.04 + d, s), (880, 1175), 0.07)
    f(S4, load_wav("pop.wav", 1.0, 0.8))
    for k in range(10):                                   # memanjat
        f(S4 + 0.8 + k * 0.15, note(400 + 40 * k, 0.04, 0.07, "square", duty=0.25))
    f(S4 + 2.3, thud(0.25))
    f(S4 + 3.6, note(500, 0.04, 0.1, "square"))
    f(S4 + 3.64, note(700, 0.04, 0.1, "square"))
    f(S4 + 5.15, note(660, 0.12, 0.08, "square", duty=0.25))
    f(S4 + 5.3, note(440, 0.2, 0.08, "square", duty=0.25, decay=0.15))
    f(S4 + 6.5, whistle(0.5, 1600, 400))
    f(S4 + 7.0, thud())
    chime(lambda d, s: f(S4 + 7.02 + d, s))
    f(S5, layer(note(6000, 0.18, 0.2, "noise", decay=0.06), load_wav("pop.wav", 0.8, 0.6)))
    rng = np.random.default_rng(11)
    ts = S5 + 0.4
    while ts < S5 + 3.0:                                  # ketikan keyboard
        f(ts, note(8000, 0.012, 0.07, "noise"))
        ts += rng.uniform(0.06, 0.12)
    f(S5 + 3.0, layer(note(1568, 0.9, 0.25, "tri", decay=0.3), note(3136, 0.9, 0.08, "sine", decay=0.15)))
    f(S5 + 3.12, note(2093, 0.8, 0.18, "tri", decay=0.3))
    for k in range(10):                                   # konfeti
        f(S5 + 3.1 + k * 0.05, blip(float(rng.uniform(900, 2200)), 0.04))
    for t0 in (S5 + 4.4, S5 + 5.0, S5 + 5.6):
        f(t0, note(300, 0.07, 0.15, "sine", slide=520))
    for t0 in (S6, S6 + 1.7, S6 + 3.4):                   # hentakan caption
        for m in (72, 76, 79):
            f(t0, note(mf(m), 0.12, 0.08, "square", decay=0.08))
    for k in range(4):
        f(S6 + 0.2 + k * 0.4, note(330, 0.08, 0.12, "square", slide=220))
    for k in range(3):
        f(S6 + 1.9 + k * 0.6, note(200, 0.18, 0.2, "tri", slide=600, vib=0.05))
    f(S6 + 3.4, load_wav("pop.wav", 1.0, 0.8))
    mx.cat(S6 + 3.9, "meow3.wav", 1.0)
    for t0 in (S6 + 4.0, S6 + 4.5):
        chime(lambda d, s, t0=t0: f(t0 + d, s), (880, 1175), 0.06)
    f(S7, note(500, 0.04, 0.1, "square"))
    f(S7 + 1.2, note(110, 0.35, 0.12, "square", vib=0.03))
    mx.cat(S7 + 1.25, "meow2.wav", 0.9)
    f(S7 + 2.7, whistle(0.25, 1400, 600))
    f(S7 + 2.95, thud())
    for k, fr in enumerate((2093, 1760, 1568, 1319, 1175, 1047)):    # malam tiba
        f(S8 + k * 0.06, note(fr, 0.2, 0.05, "tri", decay=0.1))
    for k in range(4):
        mx.cat(S8 + 0.6 + k * 0.7, "purr.wav", 1.0, 0.7)
    # ---- ketikan balon teks dan caption
    for text, t0 in BUBBLES.items():
        for i, ch in enumerate(text):
            if ch != " " and i % 2 == 0:
                f(t0 + i * TYPE, blip(1050 + (i % 3) * 90))
    for a, _, _, style in CAPTIONS:
        if style in ("pop", "rainbow"):
            f(a, note(880, 0.06, 0.07, "square", slide=1760))
    mx.cat(S10 + 0.7, "meow1.wav")
    for k in range(10):
        f(S10 + 0.5 + k * 0.06, blip(1200, 0.03))
    f(S10 + 1.9, note(988, 0.07, 0.1, "square"))
    f(S10 + 1.97, note(1319, 0.25, 0.1, "square", decay=0.12))
    # ---- campur: musik mengecil saat kucing bersuara
    k = int(0.05 * SR)
    c = np.cumsum(np.concatenate([[0], np.minimum(mx.duck, 1)]))
    smooth = np.clip((c[k:] - c[:-k]) / k, 0, 1)
    smooth = np.concatenate([smooth, np.zeros(len(mx.duck) - len(smooth))])
    out = mx.music * 0.55 * (1 - 0.45 * smooth) + mx.fx
    out /= np.abs(out).max()
    out = np.tanh(out * 1.6) / np.tanh(1.6) * 0.95         # limiter halus: lebih keras tanpa clipping
    return out.astype(np.float32)


def write_wav(path, audio):
    pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.repeat(pcm, 2).tobytes())


# ---------------------------------------------------------------- video
def encode(path, renderer, audio):
    import av
    out = av.open(str(path), "w")
    vs = out.add_stream("libx264", rate=FPS, options={"crf": "16", "preset": "medium", "tune": "animation"})
    vs.width, vs.height = renderer.W * PX, renderer.H * PX
    vs.pix_fmt = "yuv420p"
    aus = out.add_stream("aac", rate=SR)
    aus.layout = "stereo"
    aus.bit_rate = 192000
    st = np.stack([audio, audio])
    for i in range(0, st.shape[1], 1024):
        fr = av.AudioFrame.from_ndarray(np.ascontiguousarray(st[:, i:i + 1024]), format="fltp", layout="stereo")
        fr.sample_rate, fr.pts, fr.time_base = SR, i, Fraction(1, SR)
        for p in aus.encode(fr):
            out.mux(p)
    for p in aus.encode():
        out.mux(p)
    total = int(END * FPS)
    for n in range(total):
        fr = av.VideoFrame.from_ndarray(renderer.output(n / FPS), format="rgb24")
        fr.pts, fr.time_base = n, Fraction(1, FPS)
        for p in vs.encode(fr):
            out.mux(p)
        if n % 300 == 0:
            print(f"  {path.name}: {n / FPS:.0f}s / {END:.0f}s", flush=True)
    for p in vs.encode():
        out.mux(p)
    out.close()


def main():
    OUT.mkdir(exist_ok=True)
    if "--stills" in sys.argv:
        times = [1.2, 2.2, 4.2, 6.5, 9.6, 12.6, 15.0, 17.6, 19.0, 20.2, 23.5, 25.2, 27.0,
                 28.5, 30.5, 32.5, 34.0, 35.0, 38.8, 42.5]
        for vertical, tag in ((False, "16x9"), (True, "9x16")):
            r = Renderer(vertical)
            for t in times:
                Image.fromarray(r.output(t)).save(OUT / f"pixel_{tag}_{t:05.1f}.png")
        print("stills:", OUT)
        return
    audio = build_audio()
    write_wav(OUT / "soundtrack.wav", audio)
    if "--audio" in sys.argv:
        print("audio:", OUT / "soundtrack.wav")
        return
    encode(OUT / "deskmate_pixel_16x9.mp4", Renderer(False), audio)
    encode(OUT / "deskmate_pixel_9x16.mp4", Renderer(True), audio)
    print("done:", OUT)


if __name__ == "__main__":
    main()
