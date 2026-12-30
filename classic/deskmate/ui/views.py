"""Jendela-jendela transparan: kucing, balon chat, dan properti (mangkuk, benang, kardus)."""
import time
import tkinter as tk
import tkinter.font as tkfont

from PIL import Image, ImageTk

from ..brain import FOOT_PAD, Cat, resolve
from ..sprites import PROP_PREFIX, cat_box, load_frames

TRANSPARENT = "#ff00fe"          # warna "kunci" yang dibuat tembus pandang
BUBBLE_FILL = "#fffaf3"
BUBBLE_LINE = "#4a3428"


def overlay(root, w, h):
    """Jendela tanpa border, selalu di atas, dengan latar tembus pandang."""
    top = tk.Toplevel(root)
    top.overrideredirect(True)
    top.attributes("-topmost", True)
    top.attributes("-transparentcolor", TRANSPARENT)
    top.config(bg=TRANSPARENT)
    canvas = tk.Canvas(top, width=w, height=h, bg=TRANSPARENT, highlightthickness=0)
    canvas.pack()
    return top, canvas


class SpriteSet:
    """Frame satu skin pada satu ukuran; PhotoImage dibuat saat pertama kali dipakai."""

    def __init__(self, skin, scale):
        self.skin = skin
        self.frames = load_frames(skin, scale)
        self.w, self.h = cat_box(self.frames)
        self.counts = {name: len(lst) for name, lst in self.frames.items()}
        self._photos = {}

    def photo(self, name, i, direction):
        name = resolve(name, self.frames)
        lst = self.frames[name]
        i = min(max(i, 0), len(lst) - 1)
        key = (name, i, direction)
        img = self._photos.get(key)
        if img is None:
            pil = lst[i] if direction == 1 else lst[i].transpose(Image.FLIP_LEFT_RIGHT)
            img = self._photos[key] = ImageTk.PhotoImage(pil)
        return img

    def prop(self, name):
        pil = self.frames[PROP_PREFIX + name][0]
        return self.photo(PROP_PREFIX + name, 0, 1), pil.size


class CatView:
    def __init__(self, app, sprites, pos=None, primary=False):
        self.app = app
        self.sprites = sprites
        w, h = sprites.w, sprites.h
        self.top, self.canvas = overlay(app.root, w, h)
        self.item = self.canvas.create_image(w // 2, h, anchor="s")

        world, rng = app.world, app.rng
        if pos is None:
            floors = world.floors or [world.nearest_floor(0)]
            floor = floors[0]
            if primary:                                   # kucing pertama di monitor utama
                for f, (rect, _) in zip(world.floors, world.monitors):
                    if rect[0] == 0 and rect[1] == 0:
                        floor = f
            else:
                floor = rng.choice(floors)
            m = min(w * 0.6, (floor.right - floor.left) / 2)
            pos = (rng.uniform(floor.left + m, floor.right - m), floor.y, rng.choice([-1, 1]))
        cx, feet, direction = pos
        self.brain = Cat(sprites.counts, w, h, cx - w / 2, 0, rng=rng, scale=app.scale, opts=app.opts)
        self.brain.set_feet(feet)
        self.brain.dir = direction

        self.press = None
        self.drag = False
        self.last_img = self.last_pos = None
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Button-3>", app.show_menu)

    def on_press(self, e):
        self.press = (e.x, e.y, e.x_root, e.y_root)
        self.drag = False

    def on_drag(self, e):
        if not self.press:
            return
        if not self.drag:
            if abs(e.x_root - self.press[2]) + abs(e.y_root - self.press[3]) < 6:
                return                                    # belum cukup jauh, masih dianggap klik
            self.drag = True
            self.brain.begin_drag(time.monotonic())
        self.brain.drag_to(e.x_root - self.press[0], e.y_root - self.press[1])
        self.render()

    def on_release(self, e):
        if self.drag:
            self.brain.end_drag()
        elif self.press:
            self.brain.click()
        self.press = None
        self.drag = False

    def render(self):
        name, i = self.brain.frame()
        img = self.sprites.photo(name, i, self.brain.dir)
        if img is not self.last_img:
            self.canvas.itemconfig(self.item, image=img)
            self.last_img = img
        pos = (int(round(self.brain.x)), int(round(self.brain.y)))
        if pos != self.last_pos:
            self.top.geometry(f"{self.sprites.w}x{self.sprites.h}+{pos[0]}+{pos[1]}")
            self.last_pos = pos

    def destroy(self):
        self.top.destroy()


class Bubble:
    """Balon chat di atas kepala kucing. Klik untuk menutup (atau menjalankan on_click)."""
    MAX_W = 230
    PAD = 9
    TAIL = 9

    def __init__(self, root, text, seconds, on_click=None, scale=1.0):
        size = 10 if scale >= 0.9 else 9
        font = tkfont.Font(root=root, family="Segoe UI", size=size, weight="bold")
        probe = tk.Canvas(root)
        tid = probe.create_text(0, 0, text=text, font=font, width=self.MAX_W, anchor="nw")
        x0, y0, x1, y1 = probe.bbox(tid)
        probe.destroy()
        tw, th = x1 - x0, y1 - y0
        self.w = tw + self.PAD * 2 + 4
        self.h = th + self.PAD * 2 + self.TAIL + 4
        self.top, self.canvas = overlay(root, self.w, self.h)
        bw, bh = self.w - 2, self.h - self.TAIL - 2
        self._round_rect(2, 2, bw, bh, 10)
        cx = self.w // 2
        self.canvas.create_polygon(cx - 7, bh - 1, cx + 7, bh - 1, cx, self.h - 2,
                                   fill=BUBBLE_FILL, outline=BUBBLE_LINE, width=2)
        self.canvas.create_line(cx - 6, bh - 1, cx + 6, bh - 1, fill=BUBBLE_FILL, width=3)
        self.canvas.create_text(self.PAD + 2, self.PAD + 2, text=text, font=font, width=self.MAX_W,
                                anchor="nw", fill=BUBBLE_LINE, justify="center")
        self.until = time.monotonic() + seconds
        self.on_click = on_click
        self.closed = False
        self.last_pos = None
        self.canvas.bind("<ButtonRelease-1>", self._clicked)

    def _round_rect(self, x0, y0, x1, y1, r):
        pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
               x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
        self.canvas.create_polygon(pts, smooth=True, fill=BUBBLE_FILL, outline=BUBBLE_LINE, width=2)

    def _clicked(self, e):
        if self.on_click:
            self.on_click()
        self.close()

    def place(self, cx, bottom, bounds):
        x = int(min(max(cx - self.w / 2, bounds[0]), bounds[1] - self.w))
        y = int(bottom - self.h)
        if (x, y) != self.last_pos:
            self.top.geometry(f"{self.w}x{self.h}+{x}+{y}")
            self.last_pos = (x, y)

    def expired(self, now):
        return self.closed or now >= self.until

    def close(self):
        if not self.closed:
            self.closed = True
            self.top.destroy()


class PropView:
    """Properti di lantai: mangkuk makan, bola benang, kardus."""

    def __init__(self, root, photo, size, cx, floor_y, then):
        w, h = size
        self.top, canvas = overlay(root, w, h)
        canvas.create_image(0, 0, anchor="nw", image=photo)
        self.photo = photo
        self.then = then
        self.top.geometry(f"{w}x{h}+{int(cx - w / 2)}+{int(floor_y - h + FOOT_PAD)}")
        self.hidden = False

    def hide(self):
        if not self.hidden:
            self.top.withdraw()
            self.hidden = True

    def destroy(self):
        self.top.destroy()
