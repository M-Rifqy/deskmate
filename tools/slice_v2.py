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

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sheetlib import assign, detect, isolate  # noqa: E402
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


def load_sheet(name):
    a, pills, objs = detect(SHEETS / f"sheet_{name}.webp")
    pills = sorted(pills, key=lambda p: (p["box"][1] // 20, p["box"][0]))
    assign(pills, objs)
    groups = {}
    for p, label in zip(pills, LABELS[name]):
        if label:
            groups[label] = [isolate(a, o) for o in p["frames"]]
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
            sheets[sheet] = load_sheet(sheet)
        groups, scale = sheets[sheet]
        scale *= SCALE_FIX.get(out_name, 1.0)
        frames = groups.get(label, [])
        for f in OUT.glob(f"{out_name}_*.png"):          # ganti versi lama
            if f.stem.rpartition("_")[0] == out_name:    # jangan ikut hapus pounce_ready_* saat "pounce"
                f.unlink()
        for i, fr in enumerate(frames):
            finish(fr, scale).save(OUT / f"{out_name}_{i}.png")
        print(f"{out_name:13s} {len(frames)} frame  (sheet {sheet}, skala {scale:.2f})")


if __name__ == "__main__":
    main()
