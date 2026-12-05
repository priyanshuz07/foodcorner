"""Draws simple, original plate illustrations with Pillow so the sample menu
has local images with no downloads and no copyright concerns."""
import io
import math
import random

from PIL import Image, ImageDraw, ImageFilter

S = 1200  # draw large, then downscale for smooth edges
C = S // 2


def _canvas(bg):
    img = Image.new("RGB", (S, S), bg)
    return img, ImageDraw.Draw(img)


def _shadow(img, box):
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse(box, fill=(0, 0, 0, 90))
    layer = layer.filter(ImageFilter.GaussianBlur(26))
    img.paste(layer, (0, 24), layer)


def _plate(img, d, r=430, rim="#fbf6ec", inner="#efe4cf"):
    _shadow(img, (C - r, C - r, C + r, C + r))
    d.ellipse((C - r, C - r, C + r, C + r), fill=rim)
    r2 = int(r * 0.78)
    d.ellipse((C - r2, C - r2, C + r2, C + r2), fill=inner)


def _dots(d, rnd, n, cx, cy, radius, size, colors):
    for _ in range(n):
        a, rr = rnd.uniform(0, 6.28), radius * math.sqrt(rnd.random())
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        s = rnd.randint(size // 2, size)
        d.ellipse((x - s, y - s, x + s, y + s), fill=rnd.choice(colors))


def _bowl(d, fill, rim="#2b1a15", garnish=("#f4e9c8", "#3f7d3a"), rnd=None, swirl="#f6e7c9"):
    r = 330
    d.ellipse((C - r - 26, C - r - 26, C + r + 26, C + r + 26), fill=rim)
    d.ellipse((C - r, C - r, C + r, C + r), fill=fill)
    d.arc((C - 190, C - 190, C + 190, C + 190), 200, 470, fill=swirl, width=26)
    _dots(d, rnd, 26, C, C, 250, 14, list(garnish))


def paneer_tikka(img, d, rnd):
    _plate(img, d)
    for i, y in enumerate((C - 170, C, C + 170)):
        d.line((C - 330, y, C + 330, y), fill="#8a5a2b", width=10)
        for x in range(-270, 300, 135):
            col = rnd.choice(["#e9a23b", "#d9822b", "#e8b04f"])
            d.rounded_rectangle((C + x - 56, y - 56, C + x + 56, y + 56), 22, fill=col)
            d.rounded_rectangle((C + x - 56, y - 56, C + x + 56, y + 8), 22, fill="#f0b94f")
            d.ellipse((C + x - 14, y - 22, C + x + 14, y + 6), fill="#7a2a14")
    d.ellipse((C - 80, C + 270, C + 80, C + 340), fill="#5d9b3c")


def spring_rolls(img, d, rnd):
    _plate(img, d)
    for ang, off in ((-14, -120), (6, 20), (-4, 150)):
        cy = C + off
        d.rounded_rectangle((C - 270, cy - 62, C + 270, cy + 62), 60, fill="#c9801f")
        d.rounded_rectangle((C - 270, cy - 62, C + 270, cy - 4), 60, fill="#e3a23e")
        d.ellipse((C + 214, cy - 56, C + 274, cy + 56), fill="#f2dca4")
        _dots(d, rnd, 7, C + 244, cy, 36, 9, ["#5aa23a", "#c8452a"])
    d.rounded_rectangle((C - 130, C + 250, C + 130, C + 330), 36, fill="#b3262c")


def chicken_65(img, d, rnd):
    _plate(img, d)
    for _ in range(11):
        a, rr = rnd.uniform(0, 6.28), rnd.uniform(0, 270)
        x, y = C + rr * math.cos(a), C + rr * math.sin(a)
        s = rnd.randint(70, 95)
        d.rounded_rectangle((x - s, y - s * 0.8, x + s, y + s * 0.8), 40, fill=rnd.choice(["#a3281a", "#b8341f", "#c04a22"]))
    _dots(d, rnd, 14, C, C, 280, 22, ["#3f7d3a", "#5aa23a"])
    d.ellipse((C + 190, C + 190, C + 330, C + 330), fill="#f4e9c8")


def butter_chicken(img, d, rnd):
    _plate(img, d, inner="#e6d8bd")
    _bowl(d, "#d2561b", rnd=rnd)
    for _ in range(6):
        x, y = C + rnd.randint(-170, 170), C + rnd.randint(-170, 170)
        d.rounded_rectangle((x - 54, y - 44, x + 54, y + 44), 24, fill="#9c3412")


def dal_makhani(img, d, rnd):
    _plate(img, d, inner="#e6d8bd")
    _bowl(d, "#4a2418", garnish=("#f4e9c8", "#3f7d3a", "#8d4b2a"), rnd=rnd)


def biryani(img, d, rnd):
    _plate(img, d)
    d.ellipse((C - 340, C - 250, C + 340, C + 300), fill="#efd9a3")
    d.pieslice((C - 330, C - 330, C + 330, C + 200), 180, 360, fill="#f3dfae")
    _dots(d, rnd, 90, C, C - 40, 290, 17, ["#e8a317", "#f9eccb", "#cf8a1f", "#fff6df"])
    for _ in range(4):
        x, y = C + rnd.randint(-170, 170), C + rnd.randint(-190, 60)
        d.rounded_rectangle((x - 62, y - 48, x + 62, y + 48), 28, fill="#9a3b17")
    _dots(d, rnd, 12, C, C - 60, 250, 14, ["#3f7d3a"])


def pizza(img, d, rnd):
    _shadow(img, (C - 460, C - 460, C + 460, C + 460))
    d.ellipse((C - 460, C - 460, C + 460, C + 460), fill="#cf8d3d")
    d.ellipse((C - 400, C - 400, C + 400, C + 400), fill="#c2352b")
    d.ellipse((C - 380, C - 380, C + 380, C + 380), fill="#f1d27a")
    for a in range(0, 360, 60):
        x, y = C + 250 * math.cos(math.radians(a)), C + 250 * math.sin(math.radians(a))
        d.ellipse((x - 62, y - 62, x + 62, y + 62), fill="#c2352b")
    for _ in range(8):
        a, rr = rnd.uniform(0, 6.28), rnd.uniform(60, 300)
        x, y = C + rr * math.cos(a), C + rr * math.sin(a)
        d.ellipse((x - 26, y - 20, x + 26, y + 20), fill="#2f7a34")
    for a in (30, 150, 270):
        d.line((C, C, C + 400 * math.cos(math.radians(a)), C + 400 * math.sin(math.radians(a))), fill="#cf8d3d", width=8)


def burger(img, d, rnd):
    _plate(img, d)
    d.ellipse((C - 300, C + 150, C + 300, C + 260), fill="#d0903f")
    d.rounded_rectangle((C - 300, C + 60, C + 300, C + 190), 50, fill="#6b3418")
    d.rounded_rectangle((C - 320, C - 10, C + 320, C + 90), 40, fill="#4f9f3a")
    d.rounded_rectangle((C - 290, C - 60, C + 290, C + 10), 20, fill="#f0b830")
    d.rounded_rectangle((C - 270, C - 110, C + 270, C - 30), 36, fill="#c43a2a")
    d.pieslice((C - 310, C - 330, C + 310, C - 10), 180, 360, fill="#e0a24a")
    _dots(d, rnd, 16, C, C - 200, 170, 9, ["#fff2cf"])


def gulab_jamun(img, d, rnd):
    _plate(img, d, inner="#e6d8bd")
    d.ellipse((C - 330, C - 330, C + 330, C + 330), fill="#2b1a15")
    d.ellipse((C - 300, C - 300, C + 300, C + 300), fill="#e49a2c")
    for x, y in ((-120, -100), (120, -100), (0, 90), (-170, 110), (170, 110)):
        d.ellipse((C + x - 95, C + y - 95, C + x + 95, C + y + 95), fill="#5d2512")
        d.ellipse((C + x - 60, C + y - 70, C + x - 10, C + y - 30), fill="#8a4524")
    _dots(d, rnd, 14, C, C, 250, 10, ["#f0e3b0", "#6aa84f"])


def mango_lassi(img, d, rnd):
    _plate(img, d, rim="#f7e2a6", inner="#f2d58b")
    d.polygon([(C - 200, C - 330), (C + 200, C - 330), (C + 150, C + 300), (C - 150, C + 300)], fill="#f6b21b")
    d.polygon([(C - 200, C - 330), (C + 200, C - 330), (C + 190, C - 230), (C - 190, C - 230)], fill="#fdf3d4")
    d.polygon([(C - 150, C + 300), (C + 150, C + 300), (C + 140, C + 220), (C - 140, C + 220)], fill="#e8970f")
    d.line((C + 80, C - 420, C + 40, C - 60), fill="#b3262c", width=26)
    d.polygon([(C - 150, C - 300), (C - 110, C - 300), (C - 70, C + 240), (C - 100, C + 240)], fill="#fff3c0")


ART = {
    "paneer-tikka": (paneer_tikka, "#b3262c"),
    "veg-spring-rolls": (spring_rolls, "#2b1a15"),
    "chicken-65": (chicken_65, "#7e1a1f"),
    "butter-chicken": (butter_chicken, "#1f1512"),
    "dal-makhani": (dal_makhani, "#b3262c"),
    "chicken-biryani": (biryani, "#2b1a15"),
    "margherita-pizza": (pizza, "#7e1a1f"),
    "classic-veg-burger": (burger, "#b3262c"),
    "gulab-jamun": (gulab_jamun, "#1f1512"),
    "mango-lassi": (mango_lassi, "#b3262c"),
}


def render(slug: str) -> bytes:
    fn, bg = ART[slug]
    rnd = random.Random(slug)
    img, d = _canvas(bg)
    fn(img, d, rnd)
    img = img.resize((640, 640), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()
