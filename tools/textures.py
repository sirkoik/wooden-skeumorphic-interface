"""Woodland UI textures.

Writes seamlessly tiling wood textures and the blurred forest backdrop:

    python3 tools/textures.py assets

Outputs (in the folder you pass):
    wood/walnut-h.jpg  wood/walnut-v.jpg  wood/maple.jpg  wood/oak-dark.jpg  forest.jpg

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


def wood(w, h, seed, light, dark, rings, warp, pores, fiber_str=0.22, figure=1.0):
    """rings = number of growth rings across the height (integer, keeps y periodic)."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    n1 = pfbm(w, h, max(2, w // 420), max(2, h // 60), seed, 4) - 0.5
    n2 = pfbm(w, h, max(2, w // 160), max(2, h // 22), seed + 100, 3) - 0.5
    # gentle cathedral arches: periodic bump along the grain
    arch = (np.sin(2 * np.pi * x / w) * 0.5 + np.sin(4 * np.pi * x / w + 1.3) * 0.25)
    yy = y + n1 * warp + n2 * warp * 0.35 + arch * warp * 0.6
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
    col = lerp(np.array(light, np.float32), np.array(dark, np.float32), t)
    sheen = pfbm(w, h, max(2, w // 260), max(2, h // 260), seed + 600, 2)
    col *= (0.93 + 0.14 * sheen)[..., None]
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")


def forest(w, h, seed):
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.zeros((h, w, 3), np.float32)
    top, bot = np.array([22, 38, 24]), np.array([10, 18, 12])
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
            hue = r.random()
            if hue < 0.55:
                c = (70 + int(r.random() * 40), 110 + int(r.random() * 50), 50, alpha)
            elif hue < 0.85:
                c = (150, 170 + int(r.random() * 40), 80, alpha)
            else:
                c = (235, 214, 140, alpha + 30)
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
    forest(1400, 900, 5).save(os.path.join(out, "forest.jpg"), quality=84)
    print("wrote textures to", out)
