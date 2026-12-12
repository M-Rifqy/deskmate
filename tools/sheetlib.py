"""Deteksi objek (kucing, simbol, label) di sprite sheet transparan."""
from collections import deque

import numpy as np
from PIL import Image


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


def make_item(ys, xs):
    return dict(box=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
                area=len(ys), pix=[(ys, xs)])


def find_pills(a):
    """Label nama animasi: kotak ungu muda membulat."""
    ai = a.astype(int)
    r, g, b, al = ai[..., 0], ai[..., 1], ai[..., 2], ai[..., 3]
    lav = (al > 40) & (b > 200) & (b - g > 12) & (r > 170)
    pills = []
    for ys, xs in components(lav):
        it = make_item(ys, xs)
        x0, y0, x1, y1 = it["box"]
        w, h = x1 - x0, y1 - y0
        if it["area"] > 250 and 12 <= h <= 50 and w >= 30 and it["area"] / (w * h) > 0.45:
            pills.append(it)
    return pills


def split_wide(item, a, typical_w):
    """Pisahkan beberapa kucing yang saling menempel, di kolom paling renggang."""
    x0, y0, x1, y1 = item["box"]
    w = x1 - x0
    if w <= typical_w * 1.45:
        return [item]
    ys = np.concatenate([p[0] for p in item["pix"]])
    xs = np.concatenate([p[1] for p in item["pix"]])
    counts = np.bincount(xs - x0, minlength=w)
    lo, hi = int(typical_w * 0.55), w - int(typical_w * 0.55)
    if hi <= lo:
        return [item]
    cut = lo + int(np.argmin(counts[lo:hi]))
    if w <= typical_w * 1.8 and counts[cut] > counts.max() * 0.2:   # tanpa "leher" tipis: satu objek utuh
        return [item]
    left, right = xs < x0 + cut, xs >= x0 + cut
    out = []
    for sel in (left, right):
        if sel.any():
            out += split_wide(make_item(ys[sel], xs[sel]), a, typical_w)
    return out


def detect(path, big_area=1200, merge_dist=40):
    """Return (rgba array, pills, objects). Tiap item: dict(box, area, pix)."""
    a = np.array(Image.open(path).convert("RGBA"))
    pills = find_pills(a)
    work = a.copy()
    for p in pills:                                   # hapus label + teksnya
        x0, y0, x1, y1 = p["box"]
        work[max(0, y0 - 3):y1 + 3, max(0, x0 - 3):x1 + 3, 3] = 0

    items = [make_item(ys, xs) for ys, xs in components(work[..., 3] > 40)]
    big = [it for it in items if it["area"] > big_area]
    small = [it for it in items if it["area"] <= big_area]

    widths = sorted(it["box"][2] - it["box"][0] for it in big)
    typical_w = widths[len(widths) // 3] if widths else 100   # sepertiga terbawah: frame tunggal
    big = [part for it in big for part in split_wide(it, a, typical_w)]

    for s in sorted(small, key=lambda it: -it["area"]):
        sb = s["box"]
        cx, cy = (sb[0] + sb[2]) / 2, (sb[1] + sb[3]) / 2

        def dist(it):
            b = it["box"]
            dx = max(b[0] - cx, 0, cx - b[2]); dy = max(b[1] - cy, 0, cy - b[3])
            return (dx * dx + dy * dy) ** 0.5
        if not big:
            break
        near = min(big, key=dist)
        if dist(near) < merge_dist:
            nb = near["box"]
            near["box"] = [min(nb[0], sb[0]), min(nb[1], sb[1]), max(nb[2], sb[2]), max(nb[3], sb[3])]
            near["pix"] += s["pix"]
            near["area"] += s["area"]
    return a, pills, big


def assign(pills, objs):
    """Pasangkan tiap kucing dengan label terdekat di kiri-atas / kirinya pada baris yang sama."""
    groups = {id(p): [] for p in pills}
    for o in objs:
        x0, y0, x1, y1 = o["box"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cands = []
        for p in pills:
            px0, py0, px1, py1 = p["box"]
            pcy = (py0 + py1) / 2
            if px0 <= cx + 10 and -15 <= cy - pcy <= 120:
                cands.append(p)
        if cands:
            # utamakan label di kolom yang sama (paling kanan), lalu yang paling dekat di atas
            best = max(cands, key=lambda p: (p["box"][0] // 40, p["box"][1]))
            groups[id(best)].append(o)
    for p in pills:
        frames = groups[id(p)]
        # frame yang jauh lebih lebar dari teman sebarisnya = dua kucing menempel
        if len(frames) >= 3:
            ws = sorted(o["box"][2] - o["box"][0] for o in frames)
            med = ws[len(ws) // 2]
            frames = [part for o in frames
                      for part in (split_force(o, med) if o["box"][2] - o["box"][0] > med * 1.6 else [o])]
        p["frames"] = sorted(frames, key=lambda o: o["box"][0])
    return pills


def split_force(item, typical_w):
    """Belah objek jadi beberapa frame selebar typical_w, di kolom paling renggang."""
    x0, y0, x1, y1 = item["box"]
    w = x1 - x0
    n = max(2, round(w / typical_w))
    ys = np.concatenate([p[0] for p in item["pix"]])
    xs = np.concatenate([p[1] for p in item["pix"]])
    counts = np.bincount(xs - x0, minlength=w)
    cuts = []
    for k in range(1, n):
        center = int(w * k / n)
        lo, hi = max(1, center - int(typical_w * 0.3)), min(w - 1, center + int(typical_w * 0.3))
        cuts.append(lo + int(np.argmin(counts[lo:hi])))
    edges = [0] + cuts + [w]
    out = []
    for a_, b_ in zip(edges, edges[1:]):
        sel = (xs - x0 >= a_) & (xs - x0 < b_)
        if sel.any():
            out.append(make_item(ys[sel], xs[sel]))
    return out


def isolate(a, item):
    """Gambar RGBA berisi hanya piksel milik objek ini."""
    x0, y0, x1, y1 = item["box"]
    out = np.zeros((y1 - y0, x1 - x0, 4), dtype=np.uint8)
    for ys, xs in item["pix"]:
        out[ys - y0, xs - x0] = a[ys, xs]
    return Image.fromarray(out, "RGBA")
