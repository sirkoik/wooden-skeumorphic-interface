"""Woodland UI textures.

Writes seamlessly tiling wood textures and the blurred forest backdrop:

    python3 tools/textures.py assets

Outputs (in the folder you pass):
    wood/walnut-h.jpg  wood/walnut-v.jpg  wood/maple.jpg  wood/oak-dark.jpg  forest.jpg
    wood/white-oak.jpg  wood/pine.jpg  wood/birch.jpg  wood/cherry.jpg  (light woods, for panels)
    wood/{flame-maple,fumed-oak,aged-pine,stained-birch,aged-cherry}-{h,v}.jpg  (dark woods, for trim)
    seasons/forest-spring.jpg  seasons/forest-fall.jpg  seasons/forest-winter.jpg
    weather/droplets.png  weather/droplets-sparse.png  (water beads on wood, 2x, tile both ways)
    weather/snow-drift.png  (snow lying along a top edge, 2x, tiles across)

Every noise field is periodic in x and y, so each wood texture repeats without a seam.
Needs numpy and Pillow (see tools/requirements.txt).
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def pnoise(w, h, cx, cy, seed):
    """Periodic smooth noise in 0..1: a cx*cy random grid, wrapped, bicubic-upsampled to w*h."""
    r = np.random.default_rng(seed)
    g = (r.random((cy, cx)) * 255).astype(np.uint8)
    big = np.tile(g, (3, 3))
    im = Image.fromarray(big, "L").resize((3 * w, 3 * h), Image.BICUBIC)
    a = np.asarray(im, dtype=np.float32)[h:2 * h, w:2 * w] / 255.0
    return a


def pfbm(w, h, cx, cy, seed, octaves=4):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        out += amp * pnoise(w, h, max(1, cx * 2 ** o), max(1, cy * 2 ** o), seed + o * 31)
        tot += amp
        amp *= 0.5
    return out / tot


def wrap_blur(a, radius):
    h, w = a.shape
    big = np.tile(a, (3, 3))
    im = Image.fromarray((np.clip(big, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.BoxBlur(radius))
    return np.asarray(im, np.float32)[h:2 * h, w:2 * w] / 255.0


def lerp(a, b, t):
    return a + (b - a) * t[..., None]


def wood(w, h, seed, light, dark, rings, warp, pores, fiber_str=0.22, figure=1.0, bend=None, shade=None, paint=None):
    """rings = number of growth rings across the height (integer, keeps y periodic).
    Optional figure, each called with the pixel grids x and y:
      bend(x, y)          how far the grain is pushed up or down, e.g. around a knot
      shade(t, x, y)      the 0..1 light-to-dark value, changed, e.g. darker wood round a knot
      paint(col, x, y)    the colour, changed, e.g. knots, ray fleck, curl"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    n1 = pfbm(w, h, max(2, w // 420), max(2, h // 60), seed, 4) - 0.5
    n2 = pfbm(w, h, max(2, w // 160), max(2, h // 22), seed + 100, 3) - 0.5
    # gentle cathedral arches: periodic bump along the grain
    arch = (np.sin(2 * np.pi * x / w) * 0.5 + np.sin(4 * np.pi * x / w + 1.3) * 0.25)
    yy = y + n1 * warp + n2 * warp * 0.35 + arch * warp * 0.6
    if bend is not None:
        yy = yy - bend(x, y)
    period = h / rings
    ring = (yy / period + n2 * 0.6 * figure) % 1.0
    late = np.clip((ring - 0.62) / 0.38, 0, 1) ** 1.6
    late = late * (1 - np.clip((ring - 0.97) / 0.03, 0, 1))
    fib = pfbm(w, h, max(2, w // 90), max(2, int(h / 1.4)), seed + 200, 3)
    fib2 = pnoise(w, h, max(2, w // 30), h, seed + 300)
    fibres = (fib - 0.5) * 0.9 + (fib2 - 0.5) * 0.6
    broad = pfbm(w, h, max(2, w // 700), max(2, h // 140), seed + 400, 3)
    t = 0.18 + 0.62 * late + fibres * fiber_str + (broad - 0.5) * 0.55
    # pores: sparse flecks stretched along the grain, wrapped
    pr = np.random.default_rng(seed + 500)
    pm = (pr.random((h, w // 6)) < pores).astype(np.uint8) * 255
    p = np.asarray(Image.fromarray(pm, "L").resize((w, h), Image.NEAREST), np.float32) / 255.0
    p = wrap_blur(p, 0.6)
    t = np.clip(t + p * 0.35, 0, 1)
    if shade is not None:
        t = np.clip(shade(t, x, y), 0, 1)
    col = lerp(np.array(light, np.float32), np.array(dark, np.float32), t)
    if paint is not None:
        col = paint(col, x, y)
    sheen = pfbm(w, h, max(2, w // 260), max(2, h // 260), seed + 600, 2)
    col *= (0.93 + 0.14 * sheen)[..., None]
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")


def _wrapped(x, y, cx, cy, w, h):
    """Offsets from (cx, cy) on a tile that wraps both ways."""
    return (x - cx + w / 2) % w - w / 2, (y - cy + h / 2) % h - h / 2


class Knots:
    """Knots, as in pine: the grain flows round each one, darkens near it, and the knot shows its
    own rings in reddish brown."""

    def __init__(self, w, h, seed, count, rmin, rmax, core, rim, edge=0.32):
        r = np.random.default_rng(seed)
        self.w, self.h, self.core, self.rim = w, h, np.array(core, np.float32), np.array(rim, np.float32)
        self.edge = edge
        self.knots = []
        while len(self.knots) < count:
            k = (r.random() * w, r.random() * h, rmin + (rmax - rmin) * r.random(), 1.15 + r.random() * 0.3)
            if all(np.hypot(*_wrapped(k[0], k[1], o[0], o[1], w, h)) > (k[2] + o[2]) * 6 for o in self.knots):
                self.knots.append(k)

    def _d(self, x, y, k):
        dx, dy = _wrapped(x, y, k[0], k[1], self.w, self.h)
        return dx, dy, np.sqrt((dx / (k[2] * k[3])) ** 2 + (dy / k[2]) ** 2)

    def bend(self, x, y):
        out = np.zeros_like(x)
        for k in self.knots:
            dx, dy, _ = self._d(x, y, k)
            out += np.tanh(dy / k[2]) * k[2] * 1.7 * np.exp(-(dx / (k[2] * 3.6)) ** 2 - (dy / (k[2] * 4.5)) ** 2)
        return out

    def shade(self, t, x, y):
        for k in self.knots:
            _, _, d = self._d(x, y, k)
            t = t + 0.3 * np.exp(-((d - 1.05) / 0.45) ** 2) * (d > 0.7)
        return t

    def paint(self, col, x, y):
        for k in self.knots:
            dx, dy, d = self._d(x, y, k)
            inside = np.clip((1.04 - d) / 0.1, 0, 1)
            ring = 0.5 + 0.5 * np.sin(d * k[2] * 2 * np.pi / 3.4 + np.arctan2(dy, dx) * 0.6)
            knot = lerp(self.core, self.rim, np.clip(d ** 1.6, 0, 1)) * (0.9 + 0.16 * ring)[..., None]
            edge = np.exp(-((d - 0.97) / 0.06) ** 2)
            knot = knot * (1 - self.edge * edge)[..., None]
            col = col * (1 - inside[..., None]) + knot * inside[..., None]
        return col


def streaks(w, h, seed, count, length, thick, tilt=0.18):
    """A 0..1 mask of short streaks lying along the grain, wrapped: oak's ray fleck, cherry's gum."""
    r = np.random.default_rng(seed)
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    a = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    for _ in range(count):
        cx, cy = r.random() * w, r.random() * h
        ln = length[0] + (length[1] - length[0]) * r.random() ** 1.8
        th = thick[0] + (thick[1] - thick[0]) * r.random()
        ang = (r.random() - 0.5) * tilt
        wob = r.random() * 6.28
        # a ribbon that tapers at both ends and swells a little off centre
        px = np.cos(a) * ln / 2
        py = np.sin(a) * th / 2 * (1 + 0.35 * np.sin(a * 2 + wob))
        xs = cx + px * np.cos(ang) - py * np.sin(ang)
        ys = cy + px * np.sin(ang) + py * np.cos(ang)
        val = int(140 + 115 * r.random())
        for ox in (-w, 0, w):
            for oy in (-h, 0, h):
                if xs.max() + ox < 0 or xs.min() + ox > w or ys.max() + oy < 0 or ys.min() + oy > h:
                    continue
                d.polygon(list(zip((xs + ox).tolist(), (ys + oy).tolist())), fill=val)
    return wrap_blur(np.asarray(im, np.float32) / 255.0, 0.7)


def curl(w, h, seed, stripes, amp):
    """Curly figure, as in flame maple: bands across the grain that catch the light, wavering and
    stronger in some places than others. Returns a brightness factor around 1."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    phase = (pfbm(w, h, 3, 5, seed, 3) - 0.5) * 1.6 + y / h * 2  # leans and wavers
    strength = 0.25 + 0.75 * pfbm(w, h, 5, 2, seed + 1, 2) ** 1.4
    s = np.sin(2 * np.pi * (x * stripes / w + phase))
    s = s + 0.35 * np.sin(4 * np.pi * (x * stripes / w + phase) + 1.1)  # bands with a soft shoulder
    return 1 + amp * strength * s / 1.2


def species(name):
    """The light woods (panels) and dark woods (trim) beside walnut and maple."""
    def blend(mask, colour, amount):
        c = np.array(colour, np.float32)
        return lambda col, x, y: col + (c - col) * (mask * amount)[..., None]

    def shimmer(factor):
        return lambda col, x, y: col * factor[..., None]

    if name == "white-oak":  # quartersawn: straight grain and silvery ray fleck
        rays = streaks(1400, 900, 52, 400, (8, 96), (2, 7))
        return wood(1400, 900, 51, light=(232, 205, 156), dark=(184, 141, 89), rings=44, warp=12, pores=0.01,
                    fiber_str=0.2, figure=0.25, paint=blend(rays, (242, 224, 186), 0.62))
    if name == "pine":  # wide, bold rings and a few knots
        # few, small and fairly light, so text that crosses one stays readable
        k = Knots(1400, 900, 62, 3, 13, 20, core=(196, 134, 76), rim=(166, 104, 52), edge=0.2)
        return wood(1400, 900, 61, light=(244, 220, 166), dark=(208, 152, 84), rings=15, warp=60, pores=0.001,
                    fiber_str=0.12, figure=1.2, bend=k.bend, shade=k.shade, paint=k.paint)
    if name == "birch":  # pale and fine
        return wood(1400, 900, 71, light=(246, 236, 212), dark=(212, 186, 142), rings=34, warp=34, pores=0.002,
                    fiber_str=0.14, figure=0.5)
    if name == "cherry":  # pinkish, fine, with the odd gum streak
        gum = streaks(1400, 900, 82, 34, (6, 30), (0.8, 2.0), tilt=0.06)
        return wood(1400, 900, 81, light=(236, 196, 155), dark=(202, 136, 93), rings=34, warp=36, pores=0.003,
                    fiber_str=0.16, figure=0.5, paint=blend(gum, (120, 52, 30), 0.6))
    if name == "flame-maple":  # curly maple under an amber varnish
        return wood(1400, 700, 91, light=(124, 69, 31), dark=(66, 34, 15), rings=24, warp=30, pores=0.002,
                    fiber_str=0.16, figure=0.3, paint=shimmer(curl(1400, 700, 92, 44, 0.15)))
    if name == "fumed-oak":  # oak darkened with ammonia fumes; the fleck still shows
        rays = streaks(1400, 700, 102, 330, (6, 70), (1.6, 5.5))
        return wood(1400, 700, 101, light=(108, 76, 50), dark=(42, 28, 18), rings=36, warp=12, pores=0.01,
                    fiber_str=0.24, figure=0.25, paint=blend(rays, (128, 96, 66), 0.5))
    if name == "aged-pine":  # pine gone amber-brown under old varnish
        k = Knots(1400, 700, 112, 4, 8, 16, core=(70, 36, 16), rim=(40, 20, 9))
        return wood(1400, 700, 111, light=(130, 80, 40), dark=(62, 34, 16), rings=12, warp=55, pores=0.001,
                    fiber_str=0.16, figure=1.2, bend=k.bend, shade=k.shade, paint=k.paint)
    if name == "stained-birch":  # birch under an espresso stain
        return wood(1400, 700, 121, light=(98, 68, 50), dark=(40, 28, 22), rings=30, warp=30, pores=0.002,
                    fiber_str=0.16, figure=0.5)
    if name == "aged-cherry":  # cherry darkened by years of light
        gum = streaks(1400, 700, 132, 26, (6, 30), (0.8, 2.0), tilt=0.06)
        return wood(1400, 700, 131, light=(132, 62, 40), dark=(58, 24, 16), rings=28, warp=36, pores=0.003,
                    fiber_str=0.2, figure=0.5, paint=blend(gum, (44, 16, 10), 0.6))
    raise ValueError(name)


LIGHT_WOODS = ("white-oak", "pine", "birch", "cherry")
DARK_WOODS = ("flame-maple", "fumed-oak", "aged-pine", "stained-birch", "aged-cherry")


def summer_light(r, alpha):
    hue = r.random()
    if hue < 0.55:
        return (70 + int(r.random() * 40), 110 + int(r.random() * 50), 50, alpha)
    if hue < 0.85:
        return (150, 170 + int(r.random() * 40), 80, alpha)
    return (235, 214, 140, alpha + 30)


def spring_light(r, alpha):
    hue = r.random()
    if hue < 0.42:
        return (96 + int(r.random() * 40), 150 + int(r.random() * 50), 64, alpha)
    if hue < 0.6:
        return (180, 214 + int(r.random() * 30), 118, alpha)
    if hue < 0.86:
        return (240, 160 + int(r.random() * 40), 192, alpha + 25)
    return (252, 244, 236, alpha + 35)


def fall_light(r, alpha):
    hue = r.random()
    if hue < 0.4:
        return (205 + int(r.random() * 40), 104 + int(r.random() * 50), 36, alpha)
    if hue < 0.62:
        return (172 + int(r.random() * 40), 52 + int(r.random() * 30), 28, alpha)
    if hue < 0.85:
        return (128, 112 + int(r.random() * 30), 52, alpha)
    return (250, 206, 120, alpha + 30)


def winter_light(r, alpha):
    hue = r.random()
    if hue < 0.45:
        return (120 + int(r.random() * 30), 140 + int(r.random() * 30), 168 + int(r.random() * 30), alpha)
    if hue < 0.75:
        return (40, 64 + int(r.random() * 20), 62, alpha + 20)  # dark spruce
    return (236, 242, 250, alpha + 40)


SEASON_SKY = {  # (top colour, bottom colour, canopy light)
    "summer": ((22, 38, 24), (10, 18, 12), summer_light),
    "spring": ((30, 48, 28), (12, 22, 13), spring_light),
    "fall": ((46, 30, 16), (18, 11, 7), fall_light),
    "winter": ((40, 50, 64), (14, 18, 26), winter_light),
}


def forest(w, h, seed, season="summer"):
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.zeros((h, w, 3), np.float32)
    top, bot, light = SEASON_SKY[season]
    top, bot = np.array(top), np.array(bot)
    base[:] = lerp(top, bot, y / h)
    img = Image.fromarray(base.astype(np.uint8), "RGB")
    # layered blurred canopy light
    for layer, (count, rmin, rmax, blur, alpha) in enumerate(
        [(60, 60, 180, 60, 70), (90, 20, 70, 22, 90), (40, 8, 26, 6, 120)]
    ):
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for _ in range(count):
            cx, cy = r.random() * w, (r.random() ** 1.6) * h * 0.85
            rad = rmin + r.random() * (rmax - rmin)
            c = light(r, alpha)
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=c)
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    a = np.asarray(img, np.float32)
    # dark foliage silhouettes (blurred)
    sil = pfbm(w, h, max(2, w // 240), max(2, h // 240), seed + 9, 4)
    a *= (0.55 + 0.6 * np.clip((sil - 0.35) * 2.2, 0, 1))[..., None]
    # vignette
    d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    a *= np.clip(1.15 - 0.55 * d ** 1.6, 0.25, 1)[..., None]
    a += (r.random((h, w, 1)) - 0.5) * 7  # film grain
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _over(dst, rgb, a):
    """Paints colour rgb with alpha a (h*w) over an RGBA float image, in place."""
    a = np.clip(a, 0, 1)[..., None]
    da = dst[..., 3:4]
    oa = a + da * (1 - a)
    dst[..., :3] = np.where(oa > 0, (np.array(rgb, np.float32) * a + dst[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6), 0)
    dst[..., 3:4] = oa


DENSE = ((15, 6), (11, 14), (7.5, 34), (4.5, 70), (2.4, 160))
SPARSE = ((15, 3), (11, 6), (7.5, 11), (4.5, 18), (2.4, 34))  # for panels that carry text


def droplets(size=512, seed=17, beads_by_size=DENSE):
    """Water beads on wood, seen from the front: each darkens the wood under it, casts a soft shadow
    below, gathers light in its lower half and carries a bright highlight up and to the left."""
    r = np.random.default_rng(seed)
    img = np.zeros((size, size, 4), np.float32)
    beads = []
    for radius, count in beads_by_size:
        for _ in range(count * 6):
            if sum(1 for b in beads if b[2] == radius) >= count:
                break
            rr = radius * (0.75 + r.random() * 0.5)
            cx, cy = r.random() * size, r.random() * size
            ok = True
            for bx, by, _, br in beads:
                dx = min(abs(cx - bx), size - abs(cx - bx))
                dy = min(abs(cy - by), size - abs(cy - by))
                if dx * dx + dy * dy < (rr + br + 3) ** 2:
                    ok = False
                    break
            if ok:
                beads.append((cx, cy, radius, rr))
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    for cx, cy, _, rr in beads:
        stretch = 1.0 + r.random() * 0.25  # beads slump a little on an upright surface
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                x0, y0 = cx + ox, cy + oy
                if x0 + rr * 2 < 0 or x0 - rr * 2 > size or y0 + rr * 2 < 0 or y0 - rr * 2 > size:
                    continue
                dx, dy = (xx - x0) / rr, (yy - y0) / (rr * stretch)
                d = np.sqrt(dx * dx + dy * dy)
                sd = np.sqrt((dx - 0.12) ** 2 + (dy - 0.32) ** 2)
                _over(img, (30, 14, 4), np.clip(1.15 - sd, 0, 1) ** 1.5 * 0.42 * (d > 0.9))
                inside = np.clip((1.0 - d) * rr * 0.9, 0, 1)
                _over(img, (52, 24, 6), inside * 0.26)
                rim = np.clip(1 - np.abs(d - 0.93) / 0.09, 0, 1) * np.clip(0.4 + dy, 0, 1)
                _over(img, (36, 16, 4), rim * 0.5 * inside.clip(0.4, 1))
                glow = np.clip(1 - np.abs(d - 0.68) / 0.24, 0, 1) * np.clip(dy * 1.4, 0, 1) * inside
                _over(img, (255, 236, 196), glow * 0.42)
                hd = np.sqrt(((dx + 0.34) / 0.3) ** 2 + ((dy + 0.4) / 0.22) ** 2)
                _over(img, (255, 255, 250), np.clip(1.2 - hd, 0, 1) ** 1.2 * 0.95)
                sp = np.sqrt(((dx - 0.32) / 0.12) ** 2 + ((dy - 0.5) / 0.08) ** 2)
                _over(img, (255, 248, 230), np.clip(1 - sp, 0, 1) * 0.5)
    out = np.dstack([img[..., :3], img[..., 3:4] * 255])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def snow_drift(w=480, h=64, seed=29):
    """Snow along a top edge, 2x. Its lower 14px hangs over the front of the edge; it tiles across."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    lump = (pnoise(w, 1, 6, 1, seed)[0] * 0.55 + pnoise(w, 1, 15, 1, seed + 1)[0] * 0.3
            + pnoise(w, 1, 40, 1, seed + 2)[0] * 0.15)
    top = 4 + (1 - lump) * 30  # where the snow's upper edge sits in each column
    lip = h - 14 + (pnoise(w, 1, 24, 1, seed + 3)[0] - 0.5) * 8  # how far it hangs over the front
    body = np.clip((y - top[None, :]) * 0.9, 0, 1) * np.clip((lip[None, :] - y) * 0.8 + 1, 0, 1)
    depth = np.clip((y - top[None, :]) / 30, 0, 1)
    slope = np.gradient(top)[None, :]
    col = np.zeros((h, w, 3), np.float32)
    white, shade, front = np.array([255, 255, 255.]), np.array([206, 220, 236.]), np.array([174, 192, 214.])
    col[:] = white * (1 - depth[..., None] * 0.5) + shade * depth[..., None] * 0.5
    lit = np.clip(-slope * 0.35, -0.25, 0.25)  # faces that turn up and to the left catch the light
    col += lit[..., None] * 60 * (1 - depth[..., None])
    rim = np.clip(1 - (y - top[None, :]) / 3, 0, 1) * body  # a bright crust along the top
    col = col * (1 - rim[..., None] * 0.5) + 255 * rim[..., None] * 0.5
    face = np.clip((y - (h - 20)) / 7, 0, 1)
    col = col * (1 - face[..., None] * 0.6) + front * face[..., None] * 0.6
    rnd = np.random.default_rng(seed + 9)
    glint = (rnd.random((h, w)) > 0.996) * (depth < 0.5)
    col = np.where(glint[..., None], 255, col)
    alpha = body * 255
    return Image.fromarray(np.dstack([np.clip(col, 0, 255), alpha]).astype(np.uint8), "RGBA")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "assets"
    os.makedirs(os.path.join(out, "wood"), exist_ok=True)
    wal = wood(1400, 700, 11, light=(122, 78, 48), dark=(46, 26, 15), rings=27, warp=55,
               pores=0.006, fiber_str=0.28)
    wal.save(os.path.join(out, "wood", "walnut-h.jpg"), quality=86)
    wal.rotate(90, expand=True).save(os.path.join(out, "wood", "walnut-v.jpg"), quality=86)
    mp = wood(1400, 900, 23, light=(236, 208, 164), dark=(188, 140, 88), rings=30, warp=38,
              pores=0.0025, fiber_str=0.18, figure=0.3)
    mp.save(os.path.join(out, "wood", "maple.jpg"), quality=86)
    oak = wood(1400, 1000, 41, light=(96, 64, 40), dark=(38, 22, 13), rings=45, warp=80,
               pores=0.008, fiber_str=0.3)
    oak.save(os.path.join(out, "wood", "oak-dark.jpg"), quality=84)
    for name in LIGHT_WOODS:
        species(name).save(os.path.join(out, "wood", name + ".jpg"), quality=84)
    for name in DARK_WOODS:
        im = species(name)
        im.save(os.path.join(out, "wood", name + "-h.jpg"), quality=84)
        im.rotate(90, expand=True).save(os.path.join(out, "wood", name + "-v.jpg"), quality=84)
    forest(1400, 900, 5).save(os.path.join(out, "forest.jpg"), quality=84)
    os.makedirs(os.path.join(out, "seasons"), exist_ok=True)
    for season in ("spring", "fall", "winter"):
        forest(1400, 900, 5, season).save(os.path.join(out, "seasons", "forest-%s.jpg" % season), quality=84)
    os.makedirs(os.path.join(out, "weather"), exist_ok=True)
    droplets().save(os.path.join(out, "weather", "droplets.png"), optimize=True)
    droplets(seed=23, beads_by_size=SPARSE).save(os.path.join(out, "weather", "droplets-sparse.png"), optimize=True)
    snow_drift().save(os.path.join(out, "weather", "snow-drift.png"), optimize=True)
    print("wrote textures to", out)
