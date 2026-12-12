"""
Buat gambar untuk README dari folder sprites/:
  docs/demo.gif   - kucing jalan di atas taskbar tiruan
  docs/poses.png  - galeri pose dengan label

Jalankan:  python tools/make_readme_media.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SPRITES = ROOT / "sprites"
DOCS = ROOT / "docs"
FONT_DIR = Path("C:/Windows/Fonts")


def font(size, bold=False):
    for name in (("seguisb.ttf", "segoeuib.ttf") if bold else ("segoeui.ttf",)):
        try:
            return ImageFont.truetype(str(FONT_DIR / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


def sprite(name, i=0):
    return Image.open(SPRITES / f"{name}_{i}.png").convert("RGBA")


def frames(name):
    out, i = [], 0
    while (SPRITES / f"{name}_{i}.png").exists():
        out.append(sprite(name, i)); i += 1
    return out


def gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return img


# ---------------- demo.gif ----------------
def make_demo():
    W, H, BAR = 720, 200, 36
    ground = H - BAR
    bg = gradient(W, H, (206, 222, 245), (240, 228, 240))
    d = ImageDraw.Draw(bg)
    d.rectangle([0, ground, W, H], fill=(30, 34, 46))
    for i, c in enumerate([(90, 140, 230), (240, 190, 80), (110, 200, 140), (230, 110, 120)]):
        x = W // 2 - 70 + i * 36
        d.rounded_rectangle([x, ground + 8, x + 22, ground + 28], radius=5, fill=c)
    d.text((W - 60, ground + 9), "09:41", fill=(220, 225, 235), font=font(14))
    d.rounded_rectangle([W - 96, ground + 10, W - 78, ground + 26], radius=4, fill=(244, 235, 221))  # ikon tray

    walk, run, lie = frames("walk"), frames("run"), frames("lie")
    hold = lambda name, n: [(f, None) for f in frames(name) for _ in range(n)]
    seq = []                                   # (gambar, x); x None = di tempat
    x = -walk[0].width
    i = 0
    while x < 150:                             # jalan masuk dari kiri
        seq.append((walk[i % len(walk)], x)); x += 7; i += 1
    seq += hold("petted", 5)                   # dielus
    seq += hold("tailchase", 2) * 2            # mengejar ekor
    i = 0
    while x < 400:                             # lari
        seq.append((run[i % len(run)], x)); x += 16; i += 1
    seq += hold("yawn", 4)
    seq += hold("lie", 2)
    seq += hold("sleep", 4) * 2                # tidur, napas naik-turun
    seq += [(f, None) for f in reversed(lie) for _ in range(2)]
    seq += hold("stretch", 3)
    i = 0
    while x < W + 10:                          # jalan keluar ke kanan
        seq.append((walk[i % len(walk)], x)); x += 7; i += 1

    out = []
    for img, px in seq:
        px = x_last if px is None else px
        x_last = px
        f = bg.copy()
        f.paste(img, (int(px), ground - img.height + 3), img)
        out.append(f.convert("P", palette=Image.ADAPTIVE, colors=96))
    out[0].save(DOCS / "demo.gif", save_all=True, append_images=out[1:], duration=70, loop=0, optimize=True)
    return len(out)


# ---------------- poses.png ----------------
POSES = [("idle", 0, "Chill"), ("walk", 1, "Walk"), ("run", 3, "Run"), ("sit", 0, "Sit"),
         ("look", 2, "Look around"), ("pounce", 1, "Pounce"),
         ("yawn", 2, "Yawn"), ("sleep", 1, "Nap"), ("stretch", 1, "Stretch"), ("groom", 1, "Groom"),
         ("tailchase", 3, "Tail chase"), ("meow", 1, "Meow"),
         ("petted", 2, "Petted"), ("belly", 1, "Belly up"), ("knead", 0, "Kneading"),
         ("held", 1, "Picked up"), ("fall", 1, "Falling"), ("angry", 0, "Grumpy")]


def make_poses():
    cols, cw, chh, gap = 6, 150, 172, 12
    rows = (len(POSES) + cols - 1) // cols
    W = cols * cw + (cols + 1) * gap
    H = rows * chh + (rows + 1) * gap
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(16, bold=True)
    for k, (name, i, label) in enumerate(POSES):
        cx = gap + (k % cols) * (cw + gap)
        cy = gap + (k // cols) * (chh + gap)
        d.rounded_rectangle([cx, cy, cx + cw, cy + chh], radius=16, fill=(247, 241, 236), outline=(230, 220, 212))
        s = sprite(name, i)
        img.alpha_composite(s, (cx + (cw - s.width) // 2, cy + 136 - s.height))
        tw = d.textlength(label, font=f)
        d.text((cx + (cw - tw) / 2, cy + 140), label, fill=(92, 64, 52), font=f)
    img.save(DOCS / "poses.png")


if __name__ == "__main__":
    DOCS.mkdir(exist_ok=True)
    n = make_demo()
    make_poses()
    print(f"demo.gif {n} frame, {(DOCS / 'demo.gif').stat().st_size / 1024:.0f} KB")
    print(f"poses.png {(DOCS / 'poses.png').stat().st_size / 1024:.0f} KB")
