"""Woodland UI foliage.

Draws the vine, sprig and garland as vector leaves. Every leaf is its own
<g class="wl-leaf"> that pivots on its stem, so js/woodland.js can sway it,
and the leaf shapes are shared through <use> to keep the markup small.

    python3 tools/foliage.py

Writes:
    js/woodland-foliage.js   leaf markup that js/woodland.js puts into the page
    assets/foliage/*.svg     the same drawings as plain, still SVG files

Kinds: vine (420x380, for a top-left corner), sprig (300x250, grows up and to
the left from a stem at 200,230), garland (580x130, hangs along a top edge).
Mirror any of them with CSS transform: scaleX(-1).
"""
import math
import random

PALETTES = [  # base (shadow end) -> tip (lit end), edge
    ("#16300f", "#3f6d24", "#0c1d08"),
    ("#1d3c13", "#54842d", "#10260b"),
    ("#2f5a1b", "#7ea33f", "#1b3610"),
    ("#13290c", "#33601e", "#091606"),
]
UNIT = 50.0  # leaf length of the shared shape


def bez(p, t):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p
    u = 1 - t
    x = u**3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t**3 * x3
    y = u**3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t**3 * y3
    dx = 3 * u * u * (x1 - x0) + 6 * u * t * (x2 - x1) + 3 * t * t * (x3 - x2)
    dy = 3 * u * u * (y1 - y0) + 6 * u * t * (y2 - y1) + 3 * t * t * (y3 - y2)
    return x, y, math.atan2(dy, dx)


def defs(p):
    o = ["<defs>"]
    for i, (a, b, _) in enumerate(PALETTES):
        o.append(f'<linearGradient id="{p}g{i}" x1="0" y1="1" x2="0.15" y2="0"><stop offset="0" stop-color="{a}"></stop>'
                 f'<stop offset="0.55" stop-color="{b}"></stop><stop offset="1" stop-color="{b}" stop-opacity="0.92"></stop></linearGradient>')
    o.append(f'<linearGradient id="{p}sh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0b1a07" stop-opacity="0.38"></stop>'
             f'<stop offset="1" stop-color="#0b1a07" stop-opacity="0.05"></stop></linearGradient>'
             f'<radialGradient id="{p}gl" cx="0.35" cy="0.45" r="0.5"><stop offset="0" stop-color="#f4ffd8" stop-opacity="0.16"></stop>'
             f'<stop offset="1" stop-color="#f4ffd8" stop-opacity="0"></stop></radialGradient>'
             f'<linearGradient id="{p}st" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5a4426"></stop>'
             f'<stop offset="1" stop-color="#3f5a22"></stop></linearGradient>')
    L, W = UNIT, UNIT * 0.5
    body = (f"M0 0C{0.62*W:.1f} {-0.10*L:.1f} {0.70*W:.1f} {-0.62*L:.1f} 0 {-L:.1f}"
            f"C{-0.70*W:.1f} {-0.62*L:.1f} {-0.62*W:.1f} {-0.10*L:.1f} 0 0Z")
    half = f"M0 0C{0.62*W:.1f} {-0.10*L:.1f} {0.70*W:.1f} {-0.62*L:.1f} 0 {-L:.1f}Q{0.05*W:.1f} {-0.5*L:.1f} 0 0Z"
    veins = []
    for t in (0.2, 0.34, 0.48, 0.62, 0.76):
        span = W * 0.62 * (1 - abs(t - 0.42) * 1.15)
        for side in (-1, 1):
            veins.append(f"M0 {-t*L:.1f}Q{side*span*0.5:.1f} {-(t+0.03)*L:.1f} {side*span:.1f} {-(t+0.13)*L:.1f}")
    mid = f"M0 {-0.02*L:.1f}Q{0.08*W:.1f} {-0.5*L:.1f} 0 {-0.94*L:.1f}"
    for i, (_, _, edge) in enumerate(PALETTES):
        o.append(f'<g id="{p}l{i}"><path d="M0 8L0 0" stroke="#4d5a26" stroke-width="1.8" stroke-linecap="round"></path>'
                 f'<path d="{body}" fill="url(#{p}g{i})" stroke="{edge}" stroke-width="0.8" stroke-opacity="0.6"></path>'
                 f'<path d="{half}" fill="url(#{p}sh)"></path><path d="{body}" fill="url(#{p}gl)"></path>'
                 f'<path d="{"".join(veins)}" fill="none" stroke="#c9dc93" stroke-opacity="0.2" stroke-width="0.6"></path>'
                 f'<path d="{mid}" fill="none" stroke="#c9dc93" stroke-opacity="0.42" stroke-width="1.1" stroke-linecap="round"></path></g>')
    o.append("</defs>")
    return "".join(o)


def vine(p, curve, n, L0, L1, seed, gravity=0.7, width=4.0, t0=0.06, t1=0.97):
    rnd = random.Random(seed)
    stem = "M{:.1f} {:.1f}C{:.1f} {:.1f} {:.1f} {:.1f} {:.1f} {:.1f}".format(*sum(curve, ()))
    stems = [f'<path d="{stem}" fill="none" stroke="#2c2414" stroke-opacity="0.55" stroke-width="{width+1.6:.1f}" stroke-linecap="round"></path>',
             f'<path d="{stem}" fill="none" stroke="url(#{p}st)" stroke-width="{width:.1f}" stroke-linecap="round"></path>']
    leaves = []
    for i in range(n):
        t = t0 + (t1 - t0) * i / max(1, n - 1) + rnd.uniform(-0.015, 0.015)
        x, y, a = bez(curve, t)
        side = 1 if i % 2 == 0 else -1
        px, py = math.cos(a + side * math.pi / 2), math.sin(a + side * math.pi / 2)
        tx, ty = math.cos(a), math.sin(a)
        dx, dy = px + 0.45 * tx, py + 0.45 * ty + gravity
        ang = math.degrees(math.atan2(dy, dx)) + 90 + rnd.uniform(-14, 14)
        L = L0 + (L1 - L0) * (i / max(1, n - 1)) + rnd.uniform(-4, 4)
        pal = rnd.choice([0, 1, 1, 2, 3]) if i < n - 2 else 2
        s = L / UNIT
        sx = -s if side < 0 else s
        r = math.radians(ang)
        ux, uy = math.sin(r), -math.cos(r)  # unit vector base -> tip
        mx, my = x + ux * L * 0.5, y + uy * L * 0.5
        leaves.append(
            f'<g class="wl-leaf" data-m="{mx:.0f} {my:.0f} {ux:.2f} {uy:.2f} {L:.0f}" style="transform-origin: {x:.1f}px {y:.1f}px">'
            f'<use href="#{p}l{pal}" transform="translate({x:.1f} {y:.1f}) rotate({ang:.1f}) scale({sx:.3f} {s:.3f})"></use></g>')
    x, y, a = bez(curve, 1.0)
    c, s_ = math.cos(a), math.sin(a)
    pts = []
    for k in range(28):
        th = k * 0.32
        rr = 14 * math.exp(-0.11 * k)
        lx, ly = k * 0.9, rr * math.sin(th) - (14 - rr) * 0.2
        pts.append((x + lx * c - ly * s_, y + lx * s_ + ly * c))
    d = "M" + "L".join(f"{px:.1f} {py:.1f}" for px, py in pts)
    stems.append(f'<path d="{d}" fill="none" stroke="#5b7a2e" stroke-width="1.4" stroke-linecap="round"></path>')
    return stems, leaves


def off(curve, dx, dy):
    return [(x + dx, y + dy) for x, y in curve]


def body(kind, p):
    if kind == "vine":
        o = (24, 30)
        a = vine(p, off([(8, 70), (120, 46), (250, 104), (372, 72)], *o), 15, 66, 28, 3, gravity=0.9)
        b = vine(p, off([(34, 66), (96, 150), (20, 230), (70, 330)], *o), 11, 60, 28, 8, gravity=0.6, width=3.2)
        c = vine(p, off([(20, 60), (-10, 40), (20, 10), (60, 8)], *o), 5, 54, 36, 12, gravity=0.2, width=3.0)
        parts = c[0] + c[1] + b[0] + b[1] + a[0] + a[1]
        return 420, 380, parts
    if kind == "sprig":
        a = vine(p, [(200, 230), (190, 170), (150, 120), (92, 70)], 9, 58, 30, 21, gravity=-0.2, width=3.4)
        b = vine(p, [(206, 232), (230, 180), (250, 140), (262, 92)], 5, 46, 28, 33, gravity=-0.3, width=3.0)
        return 300, 250, b[0] + b[1] + a[0] + a[1]
    if kind == "garland":
        a = vine(p, [(470, 34), (360, 22), (210, 52), (40, 30)], 18, 50, 28, 51, gravity=1.25, width=3.4)
        b = vine(p, [(470, 34), (500, 30), (520, 40), (540, 60)], 3, 40, 30, 57, gravity=1.4, width=3.0, t1=0.9)
        return 580, 130, b[0] + b[1] + a[0] + a[1]
    raise ValueError(kind)


TOKEN = "__wl__"


def write_js(path):
    import json
    data = {}
    for k in ("vine", "sprig", "garland"):
        w, h, parts = body(k, TOKEN)
        data[k] = {"w": w, "h": h, "svg": defs(TOKEN) + "".join(parts)}
    with open(path, "w") as f:
        f.write("/* Generated by tools/foliage.py. Do not edit by hand. */\n")
        f.write("window.WoodlandFoliage = " + json.dumps(data, separators=(",", ":")) + ";\n")
        f.write("window.WoodlandFoliage.token = " + json.dumps(TOKEN) + ";\n")


def write_svgs(folder):
    import os
    os.makedirs(folder, exist_ok=True)
    for k in ("vine", "sprig", "garland"):
        w, h, parts = body(k, k[0] + "-")
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
               + defs(k[0] + "-") + "".join(parts) + "</svg>\n")
        svg = svg.replace('<use href=', '<use xlink:href=')
        with open(os.path.join(folder, k + ".svg"), "w") as f:
            f.write(svg)


if __name__ == "__main__":
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    write_js(os.path.join(root, "js", "woodland-foliage.js"))
    write_svgs(os.path.join(root, "assets", "foliage"))
    print("wrote js/woodland-foliage.js and assets/foliage/*.svg")
