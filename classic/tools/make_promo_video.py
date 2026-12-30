"""
Render video promo Deskmate (sekitar 43 detik) dari sprite asli, di atas desktop tiruan yang bersih.

    pip install opencv-python-headless   # (tanpa audio; versi pixel dengan suara: make_pixel_promo.py)
    python tools/make_promo_video.py            # promo/deskmate_promo_16x9.mp4 dan _9x16.mp4
    python tools/make_promo_video.py --stills   # hanya simpan beberapa frame contoh

Tanpa audio: tambahkan musik / suara kucing di editor video (CapCut, DaVinci Resolve, ...).
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from deskmate.i18n import tr  # noqa: E402
from deskmate.sprites import load_frames  # noqa: E402

OUT = ROOT / "promo"
FPS = 30
LANG = "id"
FONT_B = "C:/Windows/Fonts/segoeuib.ttf"
FONT_R = "C:/Windows/Fonts/segoeui.ttf"
BUBBLE_FILL = (255, 250, 243, 255)
BUBBLE_LINE = (74, 52, 40, 255)
LAVENDER = (196, 176, 255)
REPO_URL = "github.com/M-Rifqy/deskmate"

# (mulai, selesai, teks) dalam detik
CAPTIONS = [
    (0.3, 3.4, "Desktop-mu kesepian?"),
    (3.6, 7.4, "Kenalin, Deskmate!"),
    (7.6, 13.4, "Dia ngejar kursormu"),
    (13.6, 20.9, "Manjat ke atas jendela"),
    (21.1, 26.9, "Nemenin kamu kerja"),
    (27.1, 32.9, "...dan minta diperhatiin"),
    (33.1, 35.9, "Jangan dipegang kelamaan ya"),
    (36.1, 38.9, "Tidur nyenyak pas kamu pergi"),
]
END = 43.0


def font(path, size):
    return ImageFont.truetype(path, size)


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


class Sprites:
    """Sprite asli, diperbesar dengan nearest-neighbour supaya tetap tajam."""

    def __init__(self, scale):
        self.raw = load_frames("ragdoll", 1.0)
        self.scale = scale
        self.cache = {}

    def get(self, name, i, left=False):
        frames = self.raw[name]
        i %= len(frames)
        key = (name, i, left)
        if key not in self.cache:
            im = frames[i]
            im = im.resize((round(im.width * self.scale), round(im.height * self.scale)), Image.NEAREST)
            if left:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            self.cache[key] = im
        return self.cache[key]

    def count(self, name):
        return len(self.raw[name])


class Renderer:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.vertical = h > w
        self.cat_scale = 3.2 if self.vertical else 2.4
        self.sp = Sprites(self.cat_scale)
        self.taskbar = 72 if self.vertical else 60
        self.floor = h - self.taskbar
        self.cx = w // 2
        self.cap_font = font(FONT_B, 76 if self.vertical else 62)
        self.bub_font = font(FONT_B, 40 if self.vertical else 34)
        self.base = self.make_desktop()
        self.bubbles = {}
        # jendela tiruan
        self.win_w = int(w * 0.5) if self.vertical else 620
        self.win_h = 540 if self.vertical else 430
        self.win_img = self.make_window(self.win_w, self.win_h)

    # ---------- latar ----------
    def make_desktop(self):
        w, h = self.w, self.h
        y = np.linspace(0, 1, h)[:, None]
        x = np.linspace(0, 1, w)[None, :]
        top = np.array([236, 228, 255]); bottom = np.array([255, 226, 214])
        mix = (y * 0.75 + x * 0.25)[..., None]
        img = (top * (1 - mix) + bottom * mix).astype(np.uint8)
        im = Image.fromarray(img, "RGB").convert("RGBA")
        d = ImageDraw.Draw(im, "RGBA")
        for (fx, fy, r, a) in [(0.15, 0.25, 0.22, 60), (0.85, 0.4, 0.28, 50), (0.55, 0.75, 0.2, 40)]:
            R = int(r * min(w, h))
            d.ellipse([fx * w - R, fy * h - R, fx * w + R, fy * h + R], fill=(255, 255, 255, a))
        im = im.filter(ImageFilter.GaussianBlur(40))
        d = ImageDraw.Draw(im, "RGBA")
        tb = self.taskbar
        d.rectangle([0, h - tb, w, h], fill=(32, 30, 44, 235))
        n, size, gap = 6, int(tb * 0.55), int(tb * 0.3)
        x0 = w // 2 - (n * size + (n - 1) * gap) // 2
        colors = [(120, 170, 255), (255, 190, 90), (140, 220, 160), (255, 140, 160), (180, 150, 255), (90, 200, 220)]
        for i, c in enumerate(colors):
            xx = x0 + i * (size + gap); yy = h - tb + (tb - size) // 2
            d.rounded_rectangle([xx, yy, xx + size, yy + size], radius=size // 4, fill=c + (255,))
        f = font(FONT_R, int(tb * 0.32))
        d.text((w - 24, h - tb / 2), "09:41", font=f, fill=(235, 235, 245, 255), anchor="rm")
        return im

    def make_window(self, ww, wh):
        pad = 40
        im = Image.new("RGBA", (ww + pad * 2, wh + pad * 2), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 10, pad + ww, pad + wh + 10], 14, fill=(40, 20, 60, 90))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([pad, pad, pad + ww, pad + wh], 12, fill=(255, 255, 255, 255))
        d.rounded_rectangle([pad, pad, pad + ww, pad + 44], 12, fill=(244, 242, 250, 255))
        d.rectangle([pad, pad + 30, pad + ww, pad + 44], fill=(244, 242, 250, 255))
        f = font(FONT_B, 18)
        d.text((pad + 18, pad + 22), "Notes", font=f, fill=(90, 80, 110, 255), anchor="lm")
        ic = (120, 110, 140, 255)
        x, y = pad + ww - 26, pad + 22                       # tutup, maksimalkan, kecilkan
        d.line([(x - 6, y - 6), (x + 6, y + 6)], fill=ic, width=2); d.line([(x - 6, y + 6), (x + 6, y - 6)], fill=ic, width=2)
        x -= 38; d.rectangle([x - 6, y - 6, x + 6, y + 6], outline=ic, width=2)
        x -= 38; d.line([(x - 6, y), (x + 6, y)], fill=ic, width=2)
        rng = np.random.default_rng(4)
        y = pad + 74
        while y < pad + wh - 30:
            ln = int(rng.uniform(0.35, 0.85) * (ww - 60))
            d.rounded_rectangle([pad + 30, y, pad + 30 + ln, y + 12], 6, fill=(226, 222, 238, 255))
            y += 30
        self.win_pad = pad
        return im

    # ---------- elemen ----------
    def cat(self, frame, name, i, x, feet, left=False, rise=0):
        """Tempel sprite kucing: bawah-tengah di (x, feet)."""
        im = self.sp.get(name, i, left)
        pos = (int(x - im.width / 2), int(feet - im.height + 3 * self.cat_scale - rise))
        frame.alpha_composite(im, pos)
        return pos[1]                                    # y atas (untuk balon)

    def anim(self, name, u, rate, mode="loop"):
        n = self.sp.count(name)
        i = int(u * FPS) // rate
        return i % n if mode == "loop" else min(i, n - 1)

    def bubble(self, frame, text, x, top, alpha=1.0):
        if alpha <= 0:
            return
        if text not in self.bubbles:
            f = self.bub_font
            tw, th = f.getbbox(text)[2:]
            p = 22
            bw, bh, tail = tw + p * 2, th + p * 2 - 4, 18
            im = Image.new("RGBA", (bw + 8, bh + tail + 8), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle([4, 4, 4 + bw, 4 + bh], 16, fill=BUBBLE_FILL, outline=BUBBLE_LINE, width=4)
            cx = 4 + bw // 2
            d.polygon([(cx - 14, 4 + bh - 3), (cx + 14, 4 + bh - 3), (cx, 4 + bh + tail)], fill=BUBBLE_FILL)
            d.line([(cx - 14, 4 + bh - 1), (cx, 4 + bh + tail), (cx + 14, 4 + bh - 1)], fill=BUBBLE_LINE, width=4)
            d.text((4 + bw / 2, 4 + bh / 2), text, font=f, fill=BUBBLE_LINE, anchor="mm")
            self.bubbles[text] = im
        im = self.bubbles[text]
        if alpha < 1:
            im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        bx = int(min(max(x - im.width / 2, 10), self.w - im.width - 10))
        frame.alpha_composite(im, (bx, int(top - im.height + 6)))

    def cursor(self, frame, x, y, grab=False):
        s = 1.7 if not self.vertical else 2.0
        pts = [(0, 0), (0, 34), (9, 26), (15, 40), (21, 37), (15, 24), (26, 24)]
        pts = [(x + px * s, y + py * s) for px, py in pts]
        d = ImageDraw.Draw(frame)
        d.polygon(pts, fill=(255, 255, 255, 255), outline=(15, 15, 15, 255))
        d.line(pts + [pts[0]], fill=(15, 15, 15, 255), width=3)

    def caption(self, frame, t):
        for a, b, text in CAPTIONS:
            if a <= t <= b:
                alpha = min(1.0, (t - a) / 0.25, (b - t) / 0.25)
                f = self.cap_font
                tw, th = f.getbbox(text)[2:]
                while tw > self.w - 140:                     # muat di layar sempit
                    f = font(FONT_B, f.size - 4)
                    tw, th = f.getbbox(text)[2:]
                px, py = 40, 22
                im = Image.new("RGBA", (tw + px * 2, th + py * 2), (0, 0, 0, 0))
                d = ImageDraw.Draw(im)
                d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], im.height // 2, fill=(40, 30, 70, 205))
                d.text((im.width / 2, im.height / 2), text, font=f, fill=(255, 255, 255, 255), anchor="mm")
                im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
                y = int(self.h * (0.3 if self.vertical else 0.1)) - int((1 - alpha) * 20)
                frame.alpha_composite(im, (self.w // 2 - im.width // 2, y))

    def window(self, frame, left, top, alpha=1.0):
        im = self.win_img
        if alpha < 1:
            im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        frame.alpha_composite(im, (int(left - self.win_pad), int(top - self.win_pad)))

    # ---------- adegan ----------
    def frame(self, t):
        fr = self.base.copy()
        W, cx, floor = self.w, self.cx, self.floor
        k = W / 1920 if not self.vertical else W / 1080 * 0.6
        ww, wh = self.win_w, self.win_h
        win_left0 = cx - ww / 2 + (60 if self.vertical else -60 * k)
        win_top0 = floor - wh - (40 if self.vertical else 20)
        move_dx, move_dy = (30 if self.vertical else 140 * k), -60
        land_x = win_left0 + move_dx + ww + 10 * self.cat_scale       # tempat kucing jatuh dari jendela

        if t < 3.5:                                   # 1. jatuh dari atas
            if t < 1.2:
                pass
            elif t < 2.0:
                u = (t - 1.2) / 0.8
                feet = lerp(-60, floor, u * u)
                self.cat(fr, "fall", self.anim("fall", t, 4), cx, feet)
            elif t < 2.45:
                self.cat(fr, "land", self.anim("land", t - 2.0, 7, "once"), cx, floor)
            else:
                self.cat(fr, "idle", self.anim("idle", t, 9), cx, floor)
        elif t < 7.5:                                 # 2. melambai
            top = self.cat(fr, "wave_hello", self.anim("wave_hello", t - 3.5, 6), cx, floor)
            self.bubble(fr, tr(LANG, "hello"), cx, top - 6, min(1, (t - 3.7) / 0.2))
        elif t < 13.5:                                # 3. kejar kursor, terkam, cakar
            u = t - 7.5
            far = cx + 470 * k
            if u < 0.4:
                self.cat(fr, "idle", 0, cx, floor)
                self.cursor(fr, lerp(far + 200 * k, far, ease(u / 0.4)), floor - 140)
            elif u < 2.0:
                x = lerp(cx, far - 40 * k, (u - 0.4) / 1.6)
                self.cat(fr, "run", self.anim("run", u, 3), x, floor)
                self.cursor(fr, far, floor - 140)
            elif u < 2.8:
                self.cat(fr, "sit", 0, far - 40 * k, floor)
                self.cursor(fr, far, floor - 140)
            elif u < 3.6:                             # kursor pindah ke kiri, kucing mengintai
                cxr = lerp(far, cx - 320 * k, ease((u - 2.8) / 0.5))
                self.cat(fr, "pounce_ready", self.anim("pounce_ready", u, 5), far - 40 * k, floor, left=True)
                self.cursor(fr, cxr, floor - 90)
            elif u < 4.3:
                x = lerp(far - 40 * k, cx - 280 * k, ease((u - 3.6) / 0.7))
                self.cat(fr, "pounce", self.anim("pounce", u - 3.6, 6, "once"), x, floor, left=True)
                self.cursor(fr, cx - 320 * k, floor - 90)
            elif u < 4.9:
                self.cat(fr, "sit", 0, cx - 280 * k, floor, left=True)
                self.cursor(fr, lerp(cx - 320 * k, cx - 290 * k, (u - 4.3) / 0.6), lerp(floor - 90, floor - 230, ease((u - 4.3) / 0.6)))
            else:
                self.cat(fr, "swat", self.anim("swat", u, 6), cx - 280 * k, floor, left=True)
                wob = math.sin(u * 18) * 6
                self.cursor(fr, cx - 300 * k + wob, floor - 230)
        elif t < 21.0:                                # 4. panjat jendela, ikut terbawa, bergelantung, jatuh
            u = t - 13.5
            a = min(1, u / 0.4)
            md = ease((u - 3.8) / 1.0) if u > 3.8 else 0
            wl, wt = win_left0 + move_dx * md, win_top0 + move_dy * md
            self.window(fr, wl, wt, a)
            start_x = cx - 280 * k
            cl = self.sp.get("climb", 0)                                 # cakar menempel di sisi kiri jendela
            side = win_left0 + 4 - (cl.getbbox()[2] - cl.width / 2)
            if u < 0.8:
                self.cat(fr, "walk", self.anim("walk", u, 5), lerp(start_x, side, u / 0.8), floor, left=side < start_x)
            elif u < 2.3:
                v = (u - 0.8) / 1.5
                feet = lerp(floor, wt + 30, v)
                self.cat(fr, "climb", self.anim("climb", u, 6), side, feet)
            elif u < 2.6:
                self.cat(fr, "land", self.anim("land", u - 2.3, 5, "once"), wl + 40 * self.cat_scale, wt)
            elif u < 3.8:
                x = lerp(wl + 40 * self.cat_scale, wl + ww * 0.62, (u - 2.6) / 1.2)
                self.cat(fr, "walk", self.anim("walk", u, 5), x, wt)
            elif u < 4.8:                             # jendela digeser: ikut terbawa
                self.cat(fr, "sit", 0, wl + ww * 0.62, wt)
                self.cursor(fr, wl + ww * 0.35, wt + 22, grab=True)
            elif u < 5.3:
                x = lerp(wl + ww * 0.62, wl + ww - 14 * self.cat_scale, (u - 4.8) / 0.5)
                self.cat(fr, "walk", self.anim("walk", u, 5), x, wt)
            elif u < 6.7:
                hx = wl + ww + 10 * self.cat_scale
                im = self.sp.get("hang", self.anim("hang", u, 7))
                self.cat(fr, "hang", self.anim("hang", u, 7), hx, wt - 8 * self.cat_scale + im.height)
            elif u < 7.2:
                hx = wl + ww + 10 * self.cat_scale
                v = (u - 6.7) / 0.5
                self.cat(fr, "fall", self.anim("fall", u, 4), hx, lerp(wt + 200, floor, v * v))
            else:
                self.cat(fr, "land", self.anim("land", u - 7.2, 5, "once"), wl + ww + 10 * self.cat_scale, floor)
        elif t < 27.0:                                # 5. Pomodoro + minum
            u = t - 21.0
            lap = self.sp.get("laptop_focus", 0).width
            x = min(land_x, W - lap / 2 - 16)                  # jangan terpotong di layar sempit
            if u < 0.35:
                self.window(fr, win_left0 + move_dx, win_top0 + move_dy, 1 - u / 0.35)
            if x < land_x and u < 0.6:                          # jalan sedikit ke kiri dulu
                self.cat(fr, "walk", self.anim("walk", u, 5), lerp(land_x, x, u / 0.6), floor, left=True)
            elif u < 3.2:
                top = self.cat(fr, "laptop_focus", self.anim("laptop_focus", u, 8), x, floor)
                if u > 0.3:
                    self.bubble(fr, tr(LANG, "focus_start", min=25), x, top - 6, min(1, (u - 0.3) / 0.2))
            else:
                top = self.cat(fr, "drinking", self.anim("drinking", u, 9), x, floor)
                self.bubble(fr, tr(LANG, "water"), x, top - 6, min(1, (u - 3.3) / 0.2))
        elif t < 33.0:                                # 6. makan, bola benang, kardus
            u = t - 27.0
            x = cx + 120 * k
            if u < 2.0:
                self.cat(fr, "eating", self.anim("eating", u, 8), x, floor)
            elif u < 4.0:
                self.cat(fr, "yarn_play", self.anim("yarn_play", u, 6), x, floor)
            else:
                self.cat(fr, "in_box", self.anim("in_box", u, 12), x, floor)
        elif t < 36.0:                                # 7. diangkat kelamaan -> marah
            u = t - 33.0
            x = cx
            lift = ease(min(1, u / 0.3)) * 230
            if u < 1.1:
                name, i = "held", self.anim("held", u, 7)
            elif u < 2.6:
                name, i = "held_angry", self.anim("held_angry", u, 4)
            else:
                name = None
            if name:
                top = self.cat(fr, name, i, x, floor - lift)
                self.cursor(fr, x - 4 * self.cat_scale, top + 8 * self.cat_scale, grab=True)
            elif u < 2.85:
                v = (u - 2.6) / 0.25
                self.cat(fr, "fall", self.anim("fall", u, 4), x, lerp(floor - 230, floor, v * v))
            else:
                self.cat(fr, "land", 0, x, floor)
        elif t < 39.0:                                # 8. tidur di bantal
            u = t - 36.0
            self.cat(fr, "pillow_sleep", self.anim("pillow_sleep", u, 12), cx, floor)
        else:                                         # 9. penutup
            u = t - 39.0
            self.end_card(fr, u)
        if t < 39.0:
            self.caption(fr, t)
        if t < 0.4:                                   # fade in dari hitam
            fr = Image.blend(Image.new("RGBA", fr.size, (0, 0, 0, 255)), fr, t / 0.4)
        return fr

    def end_card(self, fr, u):
        a = ease(u / 0.5)
        veil = Image.new("RGBA", fr.size, (36, 26, 64, int(225 * a)))
        fr.alpha_composite(veil)
        W, H = self.w, self.h
        cy = H * (0.42 if self.vertical else 0.4)
        big = font(FONT_B, 150 if self.vertical else 130)
        mid = font(FONT_B, 48 if self.vertical else 42)
        small = font(FONT_R, 40 if self.vertical else 34)
        d = ImageDraw.Draw(fr)
        if a > 0.05:
            col = lambda c, al=1.0: c + (int(255 * a * al),)  # noqa: E731
            d.text((W / 2, cy), "Deskmate", font=big, fill=col((255, 255, 255)), anchor="mm")
            lines = (["Kucing pixel kecil", "untuk desktop Windows-mu"] if self.vertical
                     else ["Kucing pixel kecil untuk desktop Windows-mu"])
            y = cy + 120
            for ln in lines:
                d.text((W / 2, y), ln, font=mid, fill=col(LAVENDER), anchor="mm"); y += 62
            y += 14
            d.text((W / 2, y), "Gratis  •  Open source  •  Windows 10 / 11",
                   font=small, fill=col((235, 230, 255)), anchor="mm")
            d.text((W / 2, y + 66), REPO_URL, font=small, fill=col((255, 220, 200)), anchor="mm")
        top = self.cat(fr, "wave_hello", self.anim("wave_hello", u, 6), W / 2, cy - 110 + 3 * self.cat_scale)
        if u > 0.6:
            self.bubble(fr, tr(LANG, "bye"), W / 2, top - 6, min(1, (u - 0.6) / 0.2))


def render(w, h, path, stills=None):
    r = Renderer(w, h)
    total = int(END * FPS)
    if stills:
        for t in stills:
            r.frame(t).convert("RGB").save(path.with_name(f"{path.stem}_{t:05.1f}.png"))
        return
    import cv2
    vw = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (w, h))
    if not vw.isOpened():
        raise SystemExit("cannot open video writer")
    for n in range(total):
        rgb = np.array(r.frame(n / FPS).convert("RGB"))
        vw.write(rgb[..., ::-1].copy())
        if n % 150 == 0:
            print(f"  {path.name}: {n / FPS:.0f}s / {END:.0f}s", flush=True)
    vw.release()


def main():
    OUT.mkdir(exist_ok=True)
    stills = [2.2, 5.0, 9.8, 12.8, 15.5, 18.0, 19.6, 22.5, 25.0, 30.0, 34.8, 37.5, 41.0] if "--stills" in sys.argv else None
    render(1920, 1080, OUT / "deskmate_promo_16x9.mp4", stills)
    render(1080, 1920, OUT / "deskmate_promo_9x16.mp4", stills)
    print("done:", OUT)


if __name__ == "__main__":
    main()
