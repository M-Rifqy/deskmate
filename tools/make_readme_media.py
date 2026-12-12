"""
Buat gambar untuk README dari folder sprites/ragdoll/:
  docs/demo.gif   - kucing jalan di atas taskbar tiruan
  docs/poses.png  - galeri pose dengan label

Jalankan:  python tools/make_readme_media.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SPRITES = ROOT / "sprites" / "ragdoll"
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
    seq += [(f, None, "Time for a break!") for f in frames("hold_sign") for _ in range(6)] * 2
    i = 0
    while x < W + 10:                          # jalan keluar ke kanan
        seq.append((walk[i % len(walk)], x)); x += 7; i += 1

    out = []
    for item in seq:
        img, px, text = item if len(item) == 3 else (*item, None)
        px = x_last if px is None else px
        x_last = px
        f = bg.copy()
        f.paste(img, (int(px), ground - img.height + 3), img)
        if text:
            bubble(f, px + img.width / 2, ground - img.height - 4, text)
        out.append(f.convert("P", palette=Image.ADAPTIVE, colors=96))
    out[0].save(DOCS / "demo.gif", save_all=True, append_images=out[1:], duration=70, loop=0, optimize=True)
    return len(out)


def bubble(img, cx, bottom, text):
    """Balon chat seperti di aplikasi."""
    d = ImageDraw.Draw(img)
    f = font(14, bold=True)
    tw = d.textlength(text, font=f)
    w, h = tw + 22, 30
    x0, y0 = cx - w / 2, bottom - h - 8
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=9, fill=(255, 250, 243), outline=(74, 52, 40), width=2)
    d.polygon([(cx - 7, y0 + h - 1), (cx + 7, y0 + h - 1), (cx, y0 + h + 8)], fill=(255, 250, 243))
    d.line([(cx - 7, y0 + h), (cx, y0 + h + 8), (cx + 7, y0 + h)], fill=(74, 52, 40), width=2)
    d.text((x0 + 11, y0 + 5), text, fill=(74, 52, 40), font=f)


# ---------------- poses.png ----------------
POSES = [("idle", 0, "Chill"), ("walk", 1, "Walk"), ("run", 3, "Run"), ("sit", 0, "Sit"),
         ("pounce", 1, "Pounce"), ("tailchase", 3, "Tail chase"),
         ("yawn", 2, "Yawn"), ("sleep", 1, "Nap"), ("stretch", 1, "Stretch"), ("groom", 1, "Groom"),
         ("meow", 1, "Meow"), ("petted", 2, "Petted"),
         ("belly", 1, "Belly up"), ("knead", 0, "Kneading"), ("held", 1, "Picked up"),
         ("angry", 0, "Grumpy"), ("climb", 2, "Climb"), ("edge_sit", 0, "Edge sit"),
         ("eating", 1, "Eat"), ("drinking", 1, "Drink"), ("yarn_play", 2, "Yarn"),
         ("in_box", 0, "Box"), ("hold_sign", 0, "Break sign"), ("celebrate", 1, "Celebrate")]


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
