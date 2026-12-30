"""
Potong sprite sheet tambahan (assets/v2/sheet_*.webp) dan simpan animasi terpilih ke sprites/.

Skin lain: tambahkan --skin NAMA (sheet_b/c/d.webp di assets/skins/NAMA/).
Jalankan SETELAH tools/slice_sprites.py:
    python tools/slice_sprites.py
    python tools/slice_v2.py [--debug]

Ukuran kucing antar-sheet berbeda, jadi tiap sheet diskalakan supaya tinggi kucing
saat berjalan sama dengan sprite jalan lama (WALK_HEIGHT).
"""
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sheetlib import assign, components, detect, isolate  # noqa: E402
from v2_labels import LABELS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SKIN = sys.argv[sys.argv.index("--skin") + 1] if "--skin" in sys.argv else "ragdoll"
SHEETS = ROOT / "assets" / "v2" if SKIN == "ragdoll" else ROOT / "assets" / "skins" / SKIN
OUT = ROOT / "sprites" / SKIN
WALK_HEIGHT = 78      # tinggi kucing berjalan di sprite lama (px)
PAD = 4

# nama sprite -> (sheet, label). Dipilih dengan membandingkan semua sheet berdampingan.
SELECT = {
    # Tier 1
    "walk":         ("c", "walk"),
    "turn":         ("c", "turn"),
    "held":         ("c", "held"),
    "fall":         ("d", "falling"),
    "land":         ("c", "landing"),
    "sleep":        ("d", "sleeping"),
    "petted":       ("c", "petted"),
    # Tier 2
    "yawn":         ("d", "yawn"),
    "stretch":      ("c", "stretch"),
    "groom":        ("b", "grooming"),
    "belly":        ("d", "belly"),
    "knead":        ("c", "kneading"),
    "meow":         ("c", "meow"),
    "pounce_ready": ("c", "pounce_ready"),
    "pounce":       ("c", "pounce"),
    "swat":         ("c", "paw_swat"),
    "tailchase":    ("c", "tail_chase"),
    # Tier 3
    "climb":        ("c", "climb"),
    "edge_sit":     ("d", "edge_sit"),
    "hold_sign":    ("b", "hold_sign"),
    "celebrate":    ("c", "celebrate"),
    "drinking":     ("b", "drinking"),
    "eating":       ("b", "eating"),
    "yarn_play":    ("b", "yarn_play"),
    "in_box":       ("b", "in_box"),
    # Sheet 5 (6 frame per animasi)
    "wave_hello":   ("e", "wave_hello"),
    "wave_bye":     ("e", "wave_bye"),
    "hang":         ("e", "hang"),
    "laptop_focus": ("f", "laptop_focus"),
    "pillow_sleep": ("f", "pillow_sleep"),
    # properti (gambar tunggal)
    "prop_food":    ("b", "prop_food_bowl"),
    "prop_water":   ("b", "prop_water_bowl"),
    "prop_yarn":    ("b", "prop_yarn"),
    "prop_box":     ("b", "prop_box"),
    "prop_pillow":  ("b", "prop_pillow"),
    "prop_bubble":  ("b", "prop_bubble"),
    "prop_sign":    ("b", "prop_sign"),
}


# koreksi skala per animasi (pose tegak di sheet b terlihat lebih besar dari kucing lain)
SCALE_FIX = {"groom": 0.8}

# sheet tanpa animasi jalan: skala disamakan dengan sprite yang sudah ada (label, sprite acuan)
# (nama sheet saja = pakai skala sheet itu; dibuat oleh generator yang sama)
REF = {"e": ("wave_hello", "meow"), "f": "e"}

# sheet yang labelnya di atas baris (tidak terdeteksi sebagai label): dikelompokkan per baris
BY_ROW = {"f"}

# animasi 6 frame: buang garis gerak kecil, lalu ratakan posisi antar-frame supaya kucing tidak goyang.
# tail = ekor & kaki tetap di tempat (rata kanan-bawah di sheet); head = digantung dari atas kepala
# left = rata kiri-bawah (laptop / bantal diam); "pillow_sleep" menyimpan huruf z, jadi tidak dibersihkan
ALIGN = {"wave_hello": "tail", "wave_bye": "tail", "hang": "head", "laptop_focus": "left",
         "pillow_sleep": "left"}
KEEP_MARKS = {"pillow_sleep"}


def clean(img):
    """Hanya simpan bagian besar (kucing), buang tanda gerak di sekitarnya."""
    a = np.array(img)
    comps = components(a[..., 3] > 40)
    if not comps:
        return img
    big = max(len(ys) for ys, xs in comps)
    keep = np.zeros(a.shape[:2], dtype=bool)
    for ys, xs in comps:
        if len(ys) >= big * 0.05:
            keep[ys, xs] = True
    a[~keep] = 0
    return Image.fromarray(a, "RGBA").crop(Image.fromarray(a, "RGBA").getbbox())


def unflip_marks(img):
    """Cerminkan dulu bagian kecil (huruf z) di tempatnya, supaya tetap terbaca setelah sprite dibalik."""
    a = np.array(img)
    comps = components(a[..., 3] > 40)
    if not comps:
        return img
    big = max(len(ys) for ys, xs in comps)
    for ys, xs in comps:
        if len(ys) < big * 0.05:
            ys, xs = np.array(ys), np.array(xs)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            a[y0:y1, x0:x1] = a[y0:y1, x0:x1][:, ::-1].copy()
    return Image.fromarray(a, "RGBA")


def align(frames, mode):
    """Taruh semua frame di kanvas sama besar dengan titik acuan yang sama."""
    if mode == "left":
        w = max(f.width for f in frames); h = max(f.height for f in frames)
        spots = [(0, h - f.height) for f in frames]
    elif mode == "tail":
        w = max(f.width for f in frames); h = max(f.height for f in frames)
        spots = [(w - f.width, h - f.height) for f in frames]
    else:
        cx = []
        for f in frames:
            top = np.array(f)[: max(1, f.height * 3 // 10), :, 3] > 40
            cx.append(int(np.nonzero(top)[1].mean()))
        ref = max(cx)
        w = max(ref - c + f.width for c, f in zip(cx, frames)); h = max(f.height for f in frames)
        spots = [(ref - c, 0) for c in cx]
    out = []
    for f, xy in zip(frames, spots):
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.alpha_composite(f, xy)
        out.append(canvas)
    return out


def rows_of(objs, min_h=80):
    """Kelompokkan objek per baris (atas ke bawah); objek pendek = label, dilewati."""
    rows = []
    for o in sorted((o for o in objs if o["box"][3] - o["box"][1] >= min_h), key=lambda o: o["box"][3]):
        if rows and abs(o["box"][3] - rows[-1][-1]["box"][3]) < 40:
            rows[-1].append(o)
        else:
            rows.append([o])
    return [sorted(r, key=lambda o: o["box"][0]) for r in rows]


def load_sheet(name):
    a, pills, objs = detect(SHEETS / f"sheet_{name}.webp")
    groups = {}
    if name in BY_ROW:
        work = a.copy()
        for o in objs:                                  # hapus label (objek pendek)
            x0, y0, x1, y1 = o["box"]
            if y1 - y0 < 80:
                work[y0:y1 + 1, x0:x1 + 1, 3] = 0
        for row, label in zip(rows_of(objs), LABELS[name]):
            frames = []
            for o in row:                               # ambil seluruh kolom frame + 90 px ke atas (huruf z)
                x0, y0, x1, y1 = o["box"]
                img = Image.fromarray(work[max(0, y0 - 90):y1 + 1, x0:x1 + 1], "RGBA")
                frames.append(img.crop(img.getbbox()))
            groups[label] = frames
    else:
        pills = sorted(pills, key=lambda p: (p["box"][1] // 20, p["box"][0]))
        assign(pills, objs)
        for p, label in zip(pills, LABELS[name]):
            if label:
                groups[label] = [isolate(a, o) for o in p["frames"]]
    if isinstance(REF.get(name), str):
        return groups, load_sheet(REF[name])[1]
    if name in REF:
        label, sprite = REF[name]
        target = Image.open(OUT / f"{sprite}_0.png").height - PAD
        return groups, target / statistics.median(f.height for f in groups[label])
    walk_h = statistics.median(f.height for f in groups["walk"])
    return groups, WALK_HEIGHT / walk_h


def finish(img, scale):
    img = img.transpose(Image.FLIP_LEFT_RIGHT)          # sheet menghadap kiri -> kanan
    img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGBA", (img.width + PAD * 2, img.height + PAD), (0, 0, 0, 0))
    canvas.alpha_composite(img, (PAD, 0))
    r, g, b, al = canvas.split()                        # alpha tegas, tanpa pinggiran pink
    return Image.merge("RGBA", (r, g, b, al.point(lambda v: 255 if v >= 128 else 0)))


def main():
    sheets = {}
    for out_name, (sheet, label) in SELECT.items():
        if sheet not in sheets:
            if not (SHEETS / f"sheet_{sheet}.webp").exists():
                sheets[sheet] = None
                print(f"(sheet_{sheet}.webp tidak ada, {out_name} dilewati)")
            else:
                sheets[sheet] = load_sheet(sheet)
        if sheets[sheet] is None:
            continue
        groups, scale = sheets[sheet]
        scale *= SCALE_FIX.get(out_name, 1.0)
        frames = groups.get(label, [])
        if out_name in ALIGN and frames:
            frames = align([unflip_marks(f) if out_name in KEEP_MARKS else clean(f) for f in frames],
                           ALIGN[out_name])
        for f in OUT.glob(f"{out_name}_*.png"):          # ganti versi lama
            if f.stem.rpartition("_")[0] == out_name:    # jangan ikut hapus pounce_ready_* saat "pounce"
                f.unlink()
        for i, fr in enumerate(frames):
            finish(fr, scale).save(OUT / f"{out_name}_{i}.png")
        print(f"{out_name:13s} {len(frames)} frame  (sheet {sheet}, skala {scale:.2f})")


if __name__ == "__main__":
    main()
