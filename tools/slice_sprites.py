"""
Potong assets/spritesheet.webp jadi frame PNG di folder sprites/.

Jalankan:  python tools/slice_sprites.py [--debug] [--skin NAMA]
Tanpa --skin: sheet asli (assets/spritesheet.webp) -> sprites/ragdoll/.
Dengan --skin oranye: assets/skins/oranye/spritesheet.webp -> sprites/oranye/
(sheet skin harus ber-layout sama dengan sheet asli).
Frame disimpan menghadap ke KANAN (sheet aslinya menghadap kiri), rata bawah,
dalam kanvas berukuran sama supaya tidak "goyang" saat animasi.
"""
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SKIN = sys.argv[sys.argv.index("--skin") + 1] if "--skin" in sys.argv else "ragdoll"
SRC = ROOT / "assets" if SKIN == "ragdoll" else ROOT / "assets" / "skins" / SKIN
SHEET = SRC / "spritesheet.webp"
OUT = ROOT / "sprites" / SKIN
SCALE = 0.75          # ukuran akhir relatif terhadap sheet
PAD = 4

# Wilayah tiap animasi di sheet: nama -> (x0, y0, x1, y1), dicek dari titik tengah objek
REGIONS = {
    "icon":  (0, 55, 330, 380),
    "idle":  (380, 55, 1536, 200),
    "walk":  (380, 200, 1536, 360),
    "run":   (380, 380, 1536, 500),
    "sit":   (380, 500, 1536, 650),
    "lie":   (380, 680, 1010, 810),
    "jump":  (1010, 680, 1536, 810),
    "look":  (0, 840, 570, 1024),
    "react": (570, 840, 1095, 1024),
    "other": (1095, 840, 1536, 1024),
}
# Nama hasil untuk "other" (urutan kiri -> kanan)
OTHER_NAMES = ["sleep", "confused", "angry"]
REACT_NAMES = ["surprised", "love", "scratch", "happy"]
# Frame jalan ke-5 s/d 8 di sheet punya coretan di atas kepala, jadi dipakai 4 pertama
WALK_FRAMES = 4


def components(mask):
    """Label objek yang saling terhubung (8 arah). Return list of (ys, xs)."""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    comps = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        q = deque([(y0, x0)])
        seen[y0, x0] = True
        ys, xs = [], []
        while q:
            y, x = q.popleft()
            ys.append(y); xs.append(x)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        q.append((ny, nx))
        comps.append((np.array(ys), np.array(xs)))
    return comps


def main(debug=False):
    img = Image.open(SHEET).convert("RGBA")
    a = np.array(img).astype(int)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    mask = al > 40

    boxes = []
    for ys, xs in components(mask):
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        cols = a[ys, xs]
        lavender = np.mean((cols[:, 2] > 200) & (cols[:, 2] - cols[:, 1] > 12)) > 0.5
        boxes.append(dict(box=[x0, y0, x1, y1], area=len(ys), pill=lavender, pix=[(ys, xs)]))

    # buang label: kotak ungu + teks di dalamnya
    pills = [bx["box"] for bx in boxes if bx["pill"] and bx["area"] > 500]
    inside = lambda bb, p: bb[0] >= p[0] - 2 and bb[1] >= p[1] - 2 and bb[2] <= p[2] + 2 and bb[3] <= p[3] + 2
    boxes = [bx for bx in boxes if not any(inside(bx["box"], p) for p in pills)]
    # buang palet warna (kotak-kotak kecil di kiri)
    boxes = [bx for bx in boxes if not (bx["box"][0] < 260 and 410 < bx["box"][1] < 500)]

    big = [bx for bx in boxes if bx["area"] > 1500]
    small = [bx for bx in boxes if bx["area"] <= 1500]
    # gabungkan simbol kecil (zzz, hati, ?, garis gerak) ke kucing terdekat
    for s in small:
        sb = s["box"]
        cx, cy = (sb[0] + sb[2]) / 2, (sb[1] + sb[3]) / 2
        def dist(bx):
            b_ = bx["box"]
            dx = max(b_[0] - cx, 0, cx - b_[2]); dy = max(b_[1] - cy, 0, cy - b_[3])
            return (dx * dx + dy * dy) ** 0.5
        near = min(big, key=dist)
        if dist(near) < 60:
            nb = near["box"]
            near["box"] = [min(nb[0], sb[0]), min(nb[1], sb[1]), max(nb[2], sb[2]), max(nb[3], sb[3])]
            near["pix"] += s["pix"]

    groups = {k: [] for k in REGIONS}
    for bx in big:
        x0, y0, x1, y1 = bx["box"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for name, (rx0, ry0, rx1, ry1) in REGIONS.items():
            if rx0 <= cx < rx1 and ry0 <= cy < ry1:
                groups[name].append(bx)
                break
    for k in groups:
        groups[k].sort(key=lambda bx: bx["box"][0])

    if debug:
        dbg = Image.new("RGBA", img.size, "white"); dbg.alpha_composite(img)
        d = ImageDraw.Draw(dbg)
        for name, lst in groups.items():
            for i, bx in enumerate(lst):
                bb = bx["box"]
                d.rectangle(bb, outline="red")
                d.text((bb[0] + 2, bb[1] + 2), f"{name}{i}", fill="red")
        dbg.convert("RGB").save(ROOT / "build" / "slice_debug.png")

    # ukuran kanvas seragam untuk semua frame animasi
    anim = {k: v for k, v in groups.items() if k != "icon"}
    maxw = max(bx["box"][2] - bx["box"][0] for lst in anim.values() for bx in lst)
    maxh = max(bx["box"][3] - bx["box"][1] for lst in anim.values() for bx in lst)
    cw, ch = int(maxw * SCALE) + PAD * 2, int(maxh * SCALE) + PAD * 2

    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()

    def isolate(bx):
        """Ambil hanya piksel milik objek ini (tanpa sisa frame tetangga)."""
        x0, y0, x1, y1 = bx["box"]
        out = np.zeros((y1 - y0, x1 - x0, 4), dtype=np.uint8)
        for ys, xs in bx["pix"]:
            out[ys - y0, xs - x0] = a[ys, xs]
        return Image.fromarray(out, "RGBA")

    def save(bx, name):
        crop = isolate(bx).transpose(Image.FLIP_LEFT_RIGHT)
        crop = crop.resize((max(1, int(crop.width * SCALE)), max(1, int(crop.height * SCALE))), Image.LANCZOS)
        canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        canvas.alpha_composite(crop, ((cw - crop.width) // 2, ch - PAD - crop.height))
        # alpha dibuat tegas (0/255): jendela Windows hanya bisa transparan penuh,
        # piksel setengah transparan akan memunculkan pinggiran berwarna
        r_, g_, b_, al_ = canvas.split()
        canvas = Image.merge("RGBA", (r_, g_, b_, al_.point(lambda v: 255 if v >= 128 else 0)))
        canvas.save(OUT / f"{name}.png")

    for name, lst in anim.items():
        if name == "walk":
            lst = lst[:WALK_FRAMES]
        if name == "other":
            for bb, n in zip(lst, OTHER_NAMES):
                save(bb, f"{n}_0")
        elif name == "react":
            for bb, n in zip(lst, REACT_NAMES):
                save(bb, f"{n}_0")
        else:
            for i, bb in enumerate(lst):
                save(bb, f"{name}_{i}")

    if groups["icon"]:
        icon = isolate(groups["icon"][0])
        side = max(icon.size)
        sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        sq.alpha_composite(icon, ((side - icon.width) // 2, (side - icon.height) // 2))
        sq.resize((256, 256), Image.LANCZOS).save(OUT / "icon.png")

    print(f"kanvas {cw}x{ch}")
    for k, v in groups.items():
        print(f"{k}: {len(v)} frame")


if __name__ == "__main__":
    (ROOT / "build").mkdir(exist_ok=True)
    main(debug="--debug" in sys.argv)
