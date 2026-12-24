"""Woodland UI foliage.

Draws the vine, sprig and garland as vector leaves: the kit's own vine, and the leaves, flowers and
fruit of the tree each wood comes from (tools/trees.py). Every leaf is its own
<g class="wl-leaf"> that pivots on its stem, so js/woodland.js can sway it,
and the leaf shapes are shared through <use> to keep the markup small.

    python3 tools/foliage.py

Writes:
    js/woodland-foliage.js   leaf markup that js/woodland.js puts into the page
    assets/foliage/*.svg     the same drawings as plain, still SVG files (summer)

Kinds: vine (420x380, for a top-left corner), sprig (300x250, grows up and to
the left from a stem at 200,230), garland (580x130, hangs along a top edge).
Mirror any of them with CSS transform: scaleX(-1).

The markup in js/woodland-foliage.js can change with the seasons
(css/woodland-seasons.css):
  - colours come from CSS custom properties (--wl-leaf-1-base and so on),
    falling back to the summer greens
  - .wl-bloom   blossoms, hidden unless a season shows them (spring)
  - .wl-buds    buds where the leaves join the stem (winter)
  - .wl-snow    snow lying along the branches (winter)
  - .wl-leaf-hardy  leaves that hang on through winter
  - .wl-leaf-early  leaves that fall first (autumn)
The extras carry display="none", so without the seasons stylesheet the
leaves look exactly as the still SVG files do.

The trees (maple, oak, pine, birch, cherry, walnut) grow on the same vines, with their own leaf shapes and,
instead of blossom, their own extras: .wl-bloom for spring flowers and catkins, and .wl-extra for
fruit, cones and catkins, shown in the seasons their data-wl-when lists. The still SVGs are the
vine only.
"""
import math
import random

PALETTES = [  # base (shadow end) -> tip (lit end), edge
    ("#16300f", "#3f6d24", "#0c1d08"),
    ("#1d3c13", "#54842d", "#10260b"),
    ("#2f5a1b", "#7ea33f", "#1b3610"),
    ("#13290c", "#33601e", "#091606"),
]
VEIN, STALK, TENDRIL = "#c9dc93", "#4d5a26", "#5b7a2e"
STEM_FROM, STEM_TO = "#5a4426", "#3f5a22"
UNIT = 50.0  # leaf length of the shared shape
FLOWER = 10.0  # petal length of the shared blossom


def bez(p, t):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p
    u = 1 - t
    x = u**3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t**3 * x3
    y = u**3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t**3 * y3
    dx = 3 * u * u * (x1 - x0) + 6 * u * t * (x2 - x1) + 3 * t * t * (x3 - x2)
    dy = 3 * u * u * (y1 - y0) + 6 * u * t * (y2 - y1) + 3 * t * t * (y3 - y2)
    return x, y, math.atan2(dy, dx)


def paint(attr, var, value, themed):
    """A colour or opacity: plain in the still SVGs, a CSS variable with a fallback in the page."""
    if themed:
        return f' style="{attr}:var({var},{value})"'
    return f' {attr}="{value}"'


def blossom_defs(p):
    """Two blossoms (apple white and cherry pink) and a bud, centred on 0,0, petals FLOWER long."""
    o = []
    R = FLOWER
    for i, (deep, mid, pale, edge) in enumerate([("#e6869f", "#f7cad6", "#fffaf6", "#d9a3b3"),
                                                  ("#d4557b", "#f0a1ba", "#fde4ec", "#c06a88")]):
        o.append(f'<radialGradient id="{p}fg{i}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="{R*1.05:.1f}">'
                 f'<stop offset="0" stop-color="{deep}"></stop><stop offset="0.38" stop-color="{mid}"></stop>'
                 f'<stop offset="1" stop-color="{pale}"></stop></radialGradient>')
        petal = (f"M0 0C{-0.52*R:.1f} {-0.22*R:.1f} {-0.62*R:.1f} {-0.86*R:.1f} {-0.16*R:.1f} {-1.0*R:.1f}"
                 f"Q0 {-0.9*R:.1f} {0.16*R:.1f} {-1.0*R:.1f}C{0.62*R:.1f} {-0.86*R:.1f} {0.52*R:.1f} {-0.22*R:.1f} 0 0Z")
        petals = "".join(f'<path d="{petal}" transform="rotate({k*72 + (7 if k % 2 else -5)})"></path>' for k in range(5))
        stamens = "".join(
            f'<path d="M0 0L{math.cos(math.radians(a))*3.6:.1f} {math.sin(math.radians(a))*3.6:.1f}"></path>' for a in range(18, 360, 45))
        dots = "".join(
            f'<circle cx="{math.cos(math.radians(a))*3.8:.1f}" cy="{math.sin(math.radians(a))*3.8:.1f}" r="0.75"></circle>' for a in range(18, 360, 45))
        o.append(f'<g id="{p}fl{i}"><g fill="url(#{p}fg{i})" stroke="{edge}" stroke-width="0.5" stroke-opacity="0.7">{petals}</g>'
                 f'<g stroke="#c98ea2" stroke-width="0.45">{stamens}</g><circle r="2.1" fill="#c9c25a" stroke="#8c8230" stroke-width="0.5"></circle>'
                 f'<g fill="#f4cf4a">{dots}</g></g>')
    o.append(f'<linearGradient id="{p}bg" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#cf5f84"></stop>'
             f'<stop offset="1" stop-color="#f6c1d1"></stop></linearGradient>')
    o.append(f'<g id="{p}bud"><path d="M0 0C-3 -2 -3.4 -6.5 0 -9.5C3.4 -6.5 3 -2 0 0Z" fill="url(#{p}bg)" stroke="#b55577" stroke-width="0.4"></path>'
             f'<path d="M0 0.6C-2.6 -0.6 -3 -2.6 -2.2 -4.2M0 0.6C2.6 -0.6 3 -2.6 2.2 -4.2" fill="none" stroke="#5f8a34" stroke-width="1.1" stroke-linecap="round"></path></g>')
    o.append(f'<linearGradient id="{p}sn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"></stop>'
             f'<stop offset="0.55" stop-color="#f1f6fb"></stop><stop offset="1" stop-color="#c9d9e8"></stop></linearGradient>')
    return "".join(o)


def defs(p, themed=False):
    o = ["<defs>"]
    for i, (a, b, _) in enumerate(PALETTES):
        n = i + 1
        o.append(f'<linearGradient id="{p}g{i}" x1="0" y1="1" x2="0.15" y2="0">'
                 f'<stop offset="0"{paint("stop-color", f"--wl-leaf-{n}-base", a, themed)}></stop>'
                 f'<stop offset="0.55"{paint("stop-color", f"--wl-leaf-{n}-tip", b, themed)}></stop>'
                 f'<stop offset="1"{paint("stop-color", f"--wl-leaf-{n}-tip", b, themed)} stop-opacity="0.92"></stop></linearGradient>')
    gloss = ' style="stop-opacity:var(--wl-leaf-gloss,0.16)"' if themed else ' stop-opacity="0.16"'
    o.append(f'<linearGradient id="{p}sh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0b1a07" stop-opacity="0.38"></stop>'
             f'<stop offset="1" stop-color="#0b1a07" stop-opacity="0.05"></stop></linearGradient>'
             f'<radialGradient id="{p}gl" cx="0.35" cy="0.45" r="0.5"><stop offset="0" stop-color="#f4ffd8"{gloss}></stop>'
             f'<stop offset="1" stop-color="#f4ffd8" stop-opacity="0"></stop></radialGradient>'
             f'<linearGradient id="{p}st" x1="0" y1="0" x2="1" y2="1"><stop offset="0"{paint("stop-color", "--wl-stem-from", STEM_FROM, themed)}></stop>'
             f'<stop offset="1"{paint("stop-color", "--wl-stem-to", STEM_TO, themed)}></stop></linearGradient>')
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
    vein = paint("stroke", "--wl-leaf-vein", VEIN, themed)
    for i, (_, _, edge) in enumerate(PALETTES):
        o.append(f'<g id="{p}l{i}"><path d="M0 8L0 0"{paint("stroke", "--wl-leaf-stalk", STALK, themed)} stroke-width="1.8" stroke-linecap="round"></path>'
                 f'<path d="{body}" fill="url(#{p}g{i})"{paint("stroke", f"--wl-leaf-{i+1}-edge", edge, themed)} stroke-width="0.8" stroke-opacity="0.6"></path>'
                 f'<path d="{half}" fill="url(#{p}sh)"></path><path d="{body}" fill="url(#{p}gl)"></path>'
                 f'<path d="{"".join(veins)}" fill="none"{vein} stroke-opacity="0.2" stroke-width="0.6"></path>'
                 f'<path d="{mid}" fill="none"{vein} stroke-opacity="0.42" stroke-width="1.1" stroke-linecap="round"></path></g>')
    if themed:
        o.append(blossom_defs(p))
    o.append("</defs>")
    return "".join(o)


def snow_on(p, curve, width, seed):
    """Snow lying along the top of a branch: thickest where the branch runs level, none where it hangs."""
    rnd = random.Random(seed * 131 + 7)
    phases = [rnd.uniform(0, 6.28) for _ in range(3)]
    deep = 2.4 + width * 0.45
    runs, run = [], []
    n = 44
    for k in range(n + 1):
        t = k / n
        x, y, a = bez(curve, t)
        nx, ny = -math.sin(a), math.cos(a)
        if ny > 0:
            nx, ny = -nx, -ny  # the side that faces the sky
        level = abs(math.cos(a))
        lump = 0.78 + 0.16 * math.sin(t * 23 + phases[0]) + 0.1 * math.sin(t * 57 + phases[1]) + 0.06 * math.sin(t * 131 + phases[2])
        end = min(1.0, t / 0.06, (1 - t) / 0.08)  # thins out at both ends
        thick = deep * max(0.0, (level ** 2 - 0.3) / 0.7) * lump * end
        if thick > 0.45:
            base = width / 2 - 0.7
            run.append(((x + nx * base, y + ny * base), (x + nx * (base + thick), y + ny * (base + thick))))
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    paths = []
    for run in runs:
        if len(run) < 3:
            continue
        top = [b for _, b in run]
        bottom = [a for a, _ in reversed(run)]
        pts = top + bottom
        paths.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z")
    if not paths:
        return ""
    return (f'<g class="wl-snow" display="none"><path d="{"".join(paths)}" fill="url(#{p}sn)" stroke="#b8cadb" stroke-width="0.5" '
            f'stroke-opacity="0.8" stroke-linejoin="round"></path></g>')


def vine(p, curve, n, L0, L1, seed, gravity=0.7, width=4.0, t0=0.06, t1=0.97, themed=False):
    rnd = random.Random(seed)
    # A second stream of chance for the seasonal extras, so the leaves themselves never move.
    extra = random.Random(seed * 7919 + 1)
    stem = "M{:.1f} {:.1f}C{:.1f} {:.1f} {:.1f} {:.1f} {:.1f} {:.1f}".format(*sum(curve, ()))
    stems = [f'<path d="{stem}" fill="none" stroke="#2c2414" stroke-opacity="0.55" stroke-width="{width+1.6:.1f}" stroke-linecap="round"></path>',
             f'<path d="{stem}" fill="none" stroke="url(#{p}st)" stroke-width="{width:.1f}" stroke-linecap="round"></path>']
    leaves, blooms, buds, nodes = [], [], [], []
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
        nodes.append({"i": i, "x": x, "y": y, "a": a, "side": side, "px": px, "py": py, "ang": ang, "L": L})
        cls = "wl-leaf"
        if themed:
            fate = extra.random()
            if fate < 0.17:
                cls += " wl-leaf-hardy"
            elif fate < 0.38:
                cls += " wl-leaf-early"
            if "hardy" not in cls:
                buds.append(f'<ellipse cx="{x + ux*2.4:.1f}" cy="{y + uy*2.4:.1f}" rx="1.4" ry="2.7" transform="rotate({ang:.0f} {x + ux*2.4:.1f} {y + uy*2.4:.1f})"></ellipse>')
            # Now and then a blossom on the other side of the stem.
            if i > 0 and extra.random() < 0.34:
                bang = math.degrees(math.atan2(-py + gravity * 0.4, -px)) + 90 + extra.uniform(-20, 20)
                br = math.radians(bang)
                bux, buy = math.sin(br), -math.cos(br)
                is_bud = extra.random() < 0.28
                size = extra.uniform(0.75, 0.95) if is_bud else extra.uniform(0.85, 1.2)
                reach = (6 if is_bud else 5 + FLOWER * size * 0.75)
                fx, fy = x + bux * reach, y + buy * reach
                shape = "bud" if is_bud else f"fl{extra.choice([0, 0, 1])}"
                spin = bang if is_bud else extra.uniform(0, 72)
                bl = 9 * size if is_bud else FLOWER * size * 2
                blooms.append(
                    f'<g class="wl-leaf wl-bloom" display="none" data-m="{fx:.0f} {fy:.0f} {bux:.2f} {buy:.2f} {bl:.0f}" style="transform-origin: {x:.1f}px {y:.1f}px">'
                    f'<path d="M{x:.1f} {y:.1f}L{fx:.1f} {fy:.1f}" stroke="#5f8a34" stroke-width="1.2" stroke-linecap="round"></path>'
                    f'<use href="#{p}{shape}" transform="translate({fx:.1f} {fy:.1f}) rotate({spin:.0f}) scale({size:.2f})"></use></g>')
        leaves.append(
            f'<g class="{cls}" data-m="{mx:.0f} {my:.0f} {ux:.2f} {uy:.2f} {L:.0f}" style="transform-origin: {x:.1f}px {y:.1f}px">'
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
    tendril = ' class="wl-tendril"' if themed else ""
    stems.append(f'<path{tendril} d="{d}" fill="none"{paint("stroke", "--wl-tendril", TENDRIL, themed)} stroke-width="1.4" stroke-linecap="round"></path>')
    if themed:
        if buds:
            stems.append(f'<g class="wl-buds" display="none" fill="#6a3720" stroke="#3b1d0e" stroke-width="0.5">{"".join(buds)}</g>')
        stems.append(snow_on(p, curve, width, seed))
    return {"stems": stems, "leaves": leaves, "blooms": blooms, "nodes": nodes, "seed": seed, "gravity": gravity, "curve": curve}


def off(curve, dx, dy):
    return [(x + dx, y + dy) for x, y in curve]


def vines(kind, p, themed=False):
    """The vines of one drawing, in the order they are drawn (later ones on top)."""
    k = {"themed": themed}
    if kind == "vine":
        o = (24, 30)
        a = vine(p, off([(8, 70), (120, 46), (250, 104), (372, 72)], *o), 15, 66, 28, 3, gravity=0.9, **k)
        b = vine(p, off([(34, 66), (96, 150), (20, 230), (70, 330)], *o), 11, 60, 28, 8, gravity=0.6, width=3.2, **k)
        c = vine(p, off([(20, 60), (-10, 40), (20, 10), (60, 8)], *o), 5, 54, 36, 12, gravity=0.2, width=3.0, **k)
        return 420, 380, [c, b, a]
    if kind == "sprig":
        a = vine(p, [(200, 230), (190, 170), (150, 120), (92, 70)], 9, 58, 30, 21, gravity=-0.2, width=3.4, **k)
        b = vine(p, [(206, 232), (230, 180), (250, 140), (262, 92)], 5, 46, 28, 33, gravity=-0.3, width=3.0, **k)
        return 300, 250, [b, a]
    if kind == "garland":
        a = vine(p, [(470, 34), (360, 22), (210, 52), (40, 30)], 18, 50, 28, 51, gravity=1.25, width=3.4, **k)
        b = vine(p, [(470, 34), (500, 30), (520, 40), (540, 60)], 3, 40, 30, 57, gravity=1.4, width=3.0, t1=0.9, **k)
        return 580, 130, [b, a]
    raise ValueError(kind)


def body(kind, p, themed=False):
    w, h, vs = vines(kind, p, themed)
    return w, h, [x for v in vs for x in v["stems"] + v["leaves"] + v["blooms"]]


TOKEN = "__wl__"


def write_js(path):
    """Writes the drawings for every tree. Each drawing keeps its stems and leaves once, with a slot
    after each vine for that tree's extras (number n in parts is slot n); each tree has its own defs,
    so the same leaves take its leaf shapes."""
    import json
    import trees
    data = {"token": TOKEN, "trees": ["vine"] + list(trees.TREES),
            "defs": {"vine": defs(TOKEN, themed=True)}, "shapes": trees.shapes()}
    for t in trees.TREES:
        data["defs"][t] = trees.defs(TOKEN, t)
    for k in ("vine", "sprig", "garland"):
        w, h, vs = vines(k, TOKEN, themed=True)
        parts, xs = [], {"vine": []}
        for i, v in enumerate(vs):
            parts += ["".join(v["stems"] + v["leaves"]), i]
            xs["vine"].append("".join(v["blooms"]))
            for t in trees.TREES:
                xs.setdefault(t, []).append(trees.extras(TOKEN, t, v))
        data[k] = {"w": w, "h": h, "parts": parts, "extras": xs}
    with open(path, "w") as f:
        f.write("/* Generated by tools/foliage.py. Do not edit by hand. */\n")
        f.write("window.WoodlandFoliage = " + json.dumps(data, separators=(",", ":")) + ";\n")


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
