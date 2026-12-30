"""Memuat sprite per skin (sprites/<skin>/nama_N.png) dan mengubah ukurannya."""
from PIL import Image

from .paths import SPRITES_DIR

PROP_PREFIX = "prop_"
PROP_SCALE = 0.55        # properti di sheet digambar besar; dikecilkan supaya pas dengan kucing


def available_skins(root=SPRITES_DIR):
    if not root.exists():
        return []
    skins = sorted(d.name for d in root.iterdir() if (d / "idle_0.png").exists())
    if "ragdoll" in skins:                         # skin asli selalu pertama
        skins.remove("ragdoll")
        skins.insert(0, "ragdoll")
    return skins


def harden(img):
    """Alpha tegas (0/255) supaya tidak ada pinggiran pink di jendela transparan."""
    r, g, b, a = img.split()
    return Image.merge("RGBA", (r, g, b, a.point(lambda v: 255 if v >= 128 else 0)))


def scaled(img, scale):
    if abs(scale - 1.0) < 1e-6:
        return img
    size = (max(1, round(img.width * scale)), max(1, round(img.height * scale)))
    return harden(img.resize(size, Image.LANCZOS))


def _frame_key(path):
    name, _, num = path.stem.rpartition("_")
    return (name, int(num) if num.isdigit() else 0)


def load_frames(skin, scale=1.0, root=SPRITES_DIR):
    """{nama: [gambar PIL hadap kanan, ...]} untuk satu skin (properti diskalakan terpisah)."""
    folder = root / skin
    if not (folder / "idle_0.png").exists():
        folder = root / "ragdoll"
    frames = {}
    for f in sorted(folder.glob("*_*.png"), key=_frame_key):
        name, _ = _frame_key(f)
        img = Image.open(f).convert("RGBA")
        img = scaled(img, scale * (PROP_SCALE if name.startswith(PROP_PREFIX) else 1.0))
        frames.setdefault(name, []).append(img)
    if "held_angry" not in frames:
        add_held_angry(frames)
    return frames


def anger_mark(img):
    """Ambil tanda marah merah dari pose 'angry' (hanya piksel kemerahan)."""
    px = img.load()
    mask = Image.new("L", img.size, 0)
    mp = mask.load()
    for y in range(img.height):
        for x in range(img.width):
            pr, pg, pb, pa = px[x, y]
            if pa > 0 and pr > 150 and pg < 120 and pb < 120 and pr - pg > 60:
                mp[x, y] = 255
    box = mask.getbbox()
    if box is None:
        return None
    mark = Image.new("RGBA", img.size, (0, 0, 0, 0))
    mark.paste(img, (0, 0), mask)
    return mark.crop(box)


def add_held_angry(frames, shake=3):
    """Marah karena diangkat kelamaan: pose 'held' yang meronta (geser kiri-kanan) + tanda marah."""
    held = frames.get("held")
    if not held:
        return
    mark = anger_mark(frames["angry"][0]) if frames.get("angry") else None
    out = []
    for i in range(len(held) * 2):
        base = held[i // 2]
        canvas = Image.new("RGBA", (base.width + shake, base.height), (0, 0, 0, 0))
        canvas.alpha_composite(base, (shake if i % 2 else 0, 0))
        if mark is not None:                       # tanda marah di kiri atas, sedikit naik-turun
            canvas.alpha_composite(mark, (1, 1 + (i % 2)))
        out.append(canvas)
    frames["held_angry"] = out


def cat_box(frames):
    """Ukuran jendela kucing: muat untuk frame terbesar (properti tidak dihitung)."""
    imgs = [im for name, lst in frames.items() if not name.startswith(PROP_PREFIX) for im in lst]
    return max(im.width for im in imgs), max(im.height for im in imgs)


def icon_image(size=64, skin="ragdoll", root=SPRITES_DIR):
    path = root / skin / "icon.png"
    if not path.exists():
        path = root / "ragdoll" / "icon.png"
    return Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)
