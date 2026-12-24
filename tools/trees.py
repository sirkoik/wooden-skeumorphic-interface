"""Woodland UI trees: the leaves, flowers and fruit of each wood's own tree.

Used by tools/foliage.py. Every tree grows on the same vines as the kit's own leaves, in the same
places, so the breeze, the rain and the snow work the same for all of them. A tree changes:
  - the leaf shapes: the shared leaves point at #<prefix>l0..l3, and each tree defines those four
    (one per palette) in its own <defs>
  - the extras along each vine: spring flowers (.wl-bloom), and fruit, cones and catkins
    (.wl-extra) shown in the seasons their data-wl-when names

Leaf shapes are drawn in the same frame as the vine's leaf: the stalk at 0,0 and the tip at 0,-50.
Extras that hang are drawn pointing down (+y) from where they join the stem.
"""
import math
import random

UNIT = 50.0
TREES = ("maple", "oak", "pine", "birch", "cherry", "walnut")

# Summer colours, used until a season sets --wl-leaf-N-base and so on: base (shadow end), tip, edge.
PALETTES = {
    "maple": [("#1a3a10", "#447a22", "#0e2408"), ("#22481a", "#568a2c", "#132c0c"),
              ("#305a1a", "#729e3a", "#1c360e"), ("#16320e", "#38661e", "#0c2006")],
    "oak": [("#173010", "#3c6626", "#0b1b07"), ("#1e3a14", "#4c7a2e", "#10240a"),
            ("#2c5018", "#6c9238", "#18300c"), ("#132a0c", "#2f5a1c", "#081406")],
    "pine": [("#10301f", "#3a6c48", "#08200f"), ("#153a29", "#467a57", "#0a2717"),
             ("#24523a", "#6c9a68", "#133324"), ("#0e2a1a", "#305c3c", "#071a0e")],
    "birch": [("#2a5016", "#6aa434", "#18320c"), ("#34601c", "#82b846", "#1e3c10"),
              ("#4a7a26", "#a6cc5c", "#2a4a14"), ("#264814", "#5a9430", "#142c0a")],
    "cherry": [("#1a3412", "#46702a", "#0e2009"), ("#22401a", "#567f34", "#12270c"),
               ("#335a1e", "#7a9c40", "#1c3510"), ("#18300f", "#3c6424", "#0c1d07")],
    "walnut": [("#1c3a12", "#4c7c2a", "#0e2208"), ("#24461a", "#5c8c34", "#12290c"),
               ("#365e1e", "#7ea244", "#1c3610"), ("#183210", "#406c24", "#0c1e07")],
}
VEINS = {"maple": "#d8e6a4", "oak": "#c4d68e", "pine": "#cfe6c2", "birch": "#e2efb0", "cherry": "#cfdf98", "walnut": "#d6e4a2"}
STALKS = {"maple": "#8a3a26", "oak": "#55602c", "pine": "#6b4a2a", "birch": "#5f6a2c", "cherry": "#7a3a28", "walnut": "#5e6a2a"}
# Twigs instead of a green vine: woody, and the same all year.
TWIGS = {"maple": ("#4f3d30", "#6b5646"), "oak": ("#4a3e32", "#66584a"), "pine": ("#6a4226", "#8c5a32"),
         "birch": ("#40221c", "#6a3428"), "cherry": ("#4e241a", "#7c3a2a"), "walnut": ("#4a3c2e", "#706050")}
GLOSS = {"maple": 0.14, "oak": 0.2, "pine": 0.24, "birch": 0.12, "cherry": 0.28, "walnut": 0.18}


def f(v):
    s = f"{v:.1f}"
    return "0.0" if s == "-0.0" else s


def path(pts, closed=True):
    """A smooth path through (x, y, sharp) points: Catmull-Rom curves, with corners at sharp points."""
    n = len(pts)

    def at(i):
        return pts[i % n] if closed else pts[max(0, min(n - 1, i))]
    out = [f"M{f(pts[0][0])} {f(pts[0][1])}"]
    for i in range(n if closed else n - 1):
        p0, p1, p2, p3 = at(i - 1), at(i), at(i + 1), at(i + 2)
        t1 = (0, 0) if p1[2] else ((p2[0] - p0[0]) / 6, (p2[1] - p0[1]) / 6)
        t2 = (0, 0) if p2[2] else ((p3[0] - p1[0]) / 6, (p3[1] - p1[1]) / 6)
        out.append(f"C{f(p1[0] + t1[0])} {f(p1[1] + t1[1])} {f(p2[0] - t2[0])} {f(p2[1] - t2[1])} {f(p2[0])} {f(p2[1])}")
    return "".join(out) + ("Z" if closed else "")


def mirror(right, tip, base):
    """A whole outline from its right half: tip, right side down to the base, left side back up."""
    left = [(-x, y, s) for (x, y, s) in reversed(right)]
    return [tip] + right + [base] + left


def serrate(width, y_of, t_top, t_bottom, n, big, small=None):
    """Teeth along a right-hand margin, from the top down. width(t) is the half width at t."""
    pts = []
    dt = (t_top - t_bottom) / n
    for k in range(n):
        t = t_top - (k + 0.5) * dt
        a = big if (small is None or k % 2 == 0) else small
        pts.append((width(t) + a * 0.35, y_of(t + dt * 0.18), True))       # tooth, leaning to the tip
        tn = t - dt * 0.5
        pts.append((width(tn) - a * 0.6, y_of(tn), True))                   # the notch below it
    return pts


# ---------------------------------------------------------------------------------- leaf shapes

def maple_leaf():
    """Sugar maple: five pointed, toothed lobes, rounded gaps between them, a long red stalk."""
    pet = 11.0
    k = 39.0 / 75.0  # the blade is drawn 75 high, then scaled to fit above the stalk

    def P(x, y, sharp):
        return (x * k, -pet + y * k, sharp)
    right = [P(5, -64, True), P(11, -63, True), P(10, -55, True), P(19, -52, True),
             P(14, -43, False), P(13, -33, False), P(16, -26, False), P(23, -30, False),
             P(30, -40, True), P(31, -34, True), P(43, -35, True), P(37, -27, True), P(42, -20, True),
             P(33, -17, False), P(25, -11, False), P(28, -3, False), P(33, 10, True), P(24, 8, False),
             P(14, 2, False), P(6, -1.5, False)]
    tip, base = P(0, -74, True), P(0, 1, True)
    outline = mirror(right, tip, base)
    half = [base, tip] + right
    mid, fine = [], []
    for x, y in ((0, -71), (41, -34), (31, 8)):
        for sg in ((1,) if x == 0 else (1, -1)):
            ex, ey = x * k * sg, -pet + y * k
            mid.append(f"M0 {f(-pet + 0.5)}Q{f(ex * 0.45 + 0.6)} {f(-pet + y * k * 0.45)} {f(ex)} {f(ey)}")
    for (x0, y0), (x1, y1) in (((0, -30), (17, -50)), ((0, -48), (10, -61)), ((16, -18), (29, -38)), ((20, -14), (40, -21)), ((10, -2), (22, 5))):
        for sg in (1, -1):
            fine.append(f"M{f(x0 * k * sg)} {f(-pet + y0 * k)}L{f(x1 * k * sg)} {f(-pet + y1 * k)}")
    return {"stalk": f"M0 0L0 {f(-pet + 1)}", "stalk_w": 1.5, "outline": path(outline), "half": path(half),
            "veins": "".join(fine), "mid": "".join(mid), "mid_w": 0.9}


def oak_leaf():
    """Oak: a big rounded end lobe and three rounded lobes a side, two small ears at the base, a short stalk."""
    pet, top = 5.0, 50.0

    def P(t, x):
        return (x, -pet - t * (top - pet), False)

    def lobe(t, r):
        return [P(t + 0.08, r * 0.6), P(t + 0.055, r * 0.88), P(t + 0.02, r), P(t - 0.02, r * 0.98), P(t - 0.05, r * 0.82), P(t - 0.07, r * 0.55)]
    # A big rounded end lobe, then three lobes a side, smaller toward the stalk.
    right = [P(0.965, 6.8), P(0.885, 9.8), P(0.8, 7.0)]
    right += [P(0.735, 8.0)] + lobe(0.62, 17.0) + [P(0.5, 7.2)] + lobe(0.385, 14.0)
    right += [P(0.27, 5.6)] + lobe(0.165, 9.5) + [P(0.065, 3.6), P(0.03, 4.4), P(0.005, 1.8)]
    tip, base = P(1.0, 0), (0.0, -pet, True)
    outline = mirror(right, tip, base)
    half = [base, (0.0, -top, True)] + right
    mid = f"M0 {f(-pet)}Q0.6 {f(-pet - 22)} 0 {f(-top + 1.5)}"
    veins = []
    for t, reach in ((0.64, 18.0), (0.4, 14.5), (0.18, 9.0), (0.89, 9.4)):
        y0 = -pet - (t - 0.08) * (top - pet)
        y1 = -pet - t * (top - pet)
        for s_ in (1, -1):
            veins.append(f"M0 {f(y0)}Q{f(s_ * reach * 0.4)} {f(y1 + 1)} {f(s_ * reach * 0.84)} {f(y1)}")
    return {"stalk": f"M0 0L0 {f(-pet)}", "stalk_w": 1.7, "outline": path(outline), "half": path(half),
            "veins": "".join(veins), "mid": mid, "mid_w": 1.1}


def birch_leaf():
    """Silver birch: a pointed triangle-ish blade, broad at the base, with double teeth."""
    pet, top, W = 10.0, 50.0, 15.0

    def width(t):
        if t < 0.18:
            return W * (0.6 + 0.4 * math.sin(t / 0.18 * math.pi / 2))
        u = (t - 0.18) / 0.82
        return max(0.0, W * (1 - u) ** 1.2 * (1 - 0.3 * u ** 4))

    def y_of(t):
        return -pet - t * (top - pet)
    right = serrate(width, y_of, 0.93, 0.03, 13, 1.5, 0.75)
    right.append((width(0.0) * 0.98, y_of(0.0) - 0.4, False))
    tip, base = (0.0, -top, True), (0.0, -pet, True)
    outline = mirror(right, tip, base)
    half = [base, tip] + right
    veins = []
    for j in range(7):
        t = 0.1 + j * 0.115
        t1 = t + 0.12
        for s in (1, -1):
            veins.append(f"M0 {f(y_of(t))}L{f(s * (width(t1) - 0.3))} {f(y_of(t1))}")
    return {"stalk": f"M0 0L0 {f(-pet)}", "stalk_w": 1.1, "outline": path(outline), "half": path(half),
            "veins": "".join(veins), "mid": f"M0 {f(-pet)}L0 {f(-top + 2)}", "mid_w": 0.8}


def cherry_leaf():
    """Cherry: a long oval with a drawn-out tip, fine teeth, and two red glands on the stalk."""
    pet, top, W = 8.0, 50.0, 9.2

    def width(t):
        return W * (t ** 0.5) * ((1 - t) ** 0.95) / (0.345 ** 0.5 * 0.655 ** 0.95)

    def y_of(t):
        return -pet - t * (top - pet)
    right = serrate(width, y_of, 0.95, 0.06, 19, 0.75)
    right.append((width(0.02) + 0.2, y_of(0.02), False))
    tip, base = (0.0, -top, True), (0.0, -pet, True)
    outline = mirror(right, tip, base)
    half = [base, tip] + right
    veins = []
    for j in range(8):
        t = 0.1 + j * 0.1
        t1 = t + 0.13
        for s in (1, -1):
            x1 = s * (width(t1) - 0.8)
            veins.append(f"M0 {f(y_of(t))}Q{f(x1 * 0.55)} {f(y_of(t + 0.03))} {f(x1)} {f(y_of(t1))}")
    return {"stalk": f"M0 0L0 {f(-pet)}", "stalk_w": 1.2, "outline": path(outline), "half": path(half),
            "veins": "".join(veins), "mid": f"M0 {f(-pet)}Q0.4 {f(-pet - 20)} 0 {f(-top + 1.5)}", "mid_w": 1.0,
            "glands": [(-1.25, -pet + 1.6), (1.25, -pet + 0.6)]}


def leaflet(bx, by, ang, length, width, bend=0.0):
    """One pointed leaflet from bx, by, heading ang radians clockwise from straight up: its outline
    points, its shaded half and its midrib. bend curves it toward the top of the leaf."""
    dx, dy = math.sin(ang), -math.cos(ang)
    nx, ny = -dy, dx

    def w(t):  # broadest a little below the middle, with a drawn-out tip
        return width * (t ** 0.55) * ((1 - t) ** 0.9) / (0.38 ** 0.55 * 0.62 ** 0.9)

    def c(t):  # the midrib, bending toward the top of the leaf
        return bx + dx * length * t, by + dy * length * t - bend * length * t * t

    ts = (0.08, 0.2, 0.34, 0.5, 0.65, 0.79, 0.9)
    right = [(c(t)[0] + nx * w(t), c(t)[1] + ny * w(t), False) for t in reversed(ts)]
    left = [(c(t)[0] - nx * w(t) * 0.9, c(t)[1] - ny * w(t) * 0.9, False) for t in ts]
    tip = (*c(1.0), True)
    base = (*c(0.02), False)
    mid = "M" + " L".join(f"{f(c(t)[0])} {f(c(t)[1])}" for t in (0.02, 0.35, 0.7, 0.93))
    return [tip] + right + [base] + left, [base] + left + [tip], mid


def walnut_leaf():
    """Walnut: a compound leaf, four pairs of pointed leaflets along a green stalk and one at its end.
    It is bigger than the other trees' leaves, as a walnut's are."""
    k = 1.2
    end, top = -38.0 * k, -53.0 * k
    outline, half, mids = [], [], []
    # Where each pair joins the stalk, how long its leaflets are, and their angle from the stalk.
    for y, ln, a in ((-12.0, 10.5, 74), (-20.0, 13.5, 66), (-28.5, 15.0, 58), (-36.0, 13.0, 50)):
        for sg in (1, -1):
            o, h, m = leaflet(sg * 0.6, y * k, math.radians(a) * sg, ln * k, ln * k * 0.2, 0.12)
            outline.append(path(o))
            half.append(path(h))
            mids.append(m)
    o, h, m = leaflet(0.0, end, 0.0, end - top, (end - top) * 0.21)
    outline.append(path(o))
    half.append(path(h))
    mids.append(m)
    return {"stalk": f"M0 0L0 {f(end + 0.5)}", "stalk_w": 1.5, "outline": "".join(outline), "half": "".join(half),
            "veins": "", "mid": "".join(mids), "mid_w": 0.5}


def walnut_leaflet():
    """One walnut leaflet on its own, as they fall in autumn."""
    o, _, m = leaflet(0.0, -4.0, 0.0, 46.0, 9.5)
    veins = []
    for j in range(6):
        t = 0.16 + j * 0.12
        for sg in (1, -1):
            veins.append(f"M0 {f(-4 - 46 * t)}L{f(sg * 6.5 * (1 - t) ** 0.4)} {f(-4 - 46 * (t + 0.1))}")
    return {"stalk": "M0 0L0 -4", "outline": path(o), "veins": m + "".join(veins)}


def pine_tuft():
    """A tuft of long pine needles fanning out from a papery sheath."""
    rnd = random.Random(1)
    needles, lights = [], []
    n = 13
    for j in range(n):
        th = math.radians(-38 + 76 * j / (n - 1) + rnd.uniform(-4, 4))
        ln = 47 * (0.74 + 0.26 * math.cos(th * 1.4)) * rnd.uniform(0.9, 1.04)
        bend = rnd.uniform(0.06, 0.16) * (1 if th >= 0 else -1)
        sx, sy = math.sin(th) * 2, -math.cos(th) * 2
        tx, ty = math.sin(th + bend) * ln, -math.cos(th + bend) * ln
        cx, cy = math.sin(th + bend * 0.3) * ln * 0.55, -math.cos(th + bend * 0.3) * ln * 0.55
        nx, ny = math.cos(th), math.sin(th)
        w0, w1 = 0.8, 0.5
        needles.append(f"M{f(sx - nx * w0)} {f(sy - ny * w0)}Q{f(cx - nx * w1)} {f(cy - ny * w1)} {f(tx)} {f(ty)}"
                       f"Q{f(cx + nx * w1)} {f(cy + ny * w1)} {f(sx + nx * w0)} {f(sy + ny * w0)}Z")
        if j % 3 == 1:
            lights.append(f"M{f(sx)} {f(sy)}Q{f(cx)} {f(cy)} {f(tx * 0.9)} {f(ty * 0.9)}")
    return {"needles": "".join(needles), "lights": "".join(lights),
            "sheath": "M-1.3 1.2L1.3 1.2L0.9 -3.4L-0.9 -3.4Z"}


LEAVES = {"maple": maple_leaf, "oak": oak_leaf, "birch": birch_leaf, "cherry": cherry_leaf, "walnut": walnut_leaf}


def shapes():
    """Outlines for the falling leaves js/woodland-seasons.js draws in the fall. Walnut drops its
    leaflets one by one."""
    out = {}
    for tree, fn in LEAVES.items():
        if tree == "walnut":
            out[tree] = walnut_leaflet()
            continue
        s = fn()
        out[tree] = {"outline": s["outline"], "veins": s["mid"] + s["veins"], "stalk": s["stalk"]}
    return out


# ---------------------------------------------------------------------------------- defs

def leaf_defs(p, tree):
    """The four leaves of a tree (one per palette), sharing one outline, shading and veins."""
    o = []
    pal = PALETTES[tree]
    for i, (a, b, _) in enumerate(pal):
        n = i + 1
        o.append(f'<linearGradient id="{p}g{i}" x1="0" y1="1" x2="0.15" y2="0">'
                 f'<stop offset="0" style="stop-color:var(--wl-leaf-{n}-base,{a})"></stop>'
                 f'<stop offset="0.55" style="stop-color:var(--wl-leaf-{n}-tip,{b})"></stop>'
                 f'<stop offset="1" style="stop-color:var(--wl-leaf-{n}-tip,{b})" stop-opacity="0.92"></stop></linearGradient>')
    o.append(f'<linearGradient id="{p}sh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0b1a07" stop-opacity="0.38"></stop>'
             f'<stop offset="1" stop-color="#0b1a07" stop-opacity="0.05"></stop></linearGradient>'
             f'<radialGradient id="{p}gl" cx="0.35" cy="0.45" r="0.5"><stop offset="0" stop-color="#f4ffd8" style="stop-opacity:var(--wl-leaf-gloss,{GLOSS[tree]})"></stop>'
             f'<stop offset="1" stop-color="#f4ffd8" stop-opacity="0"></stop></radialGradient>')
    a, b = TWIGS[tree]
    o.append(f'<linearGradient id="{p}st" x1="0" y1="0" x2="1" y2="1"><stop offset="0" style="stop-color:var(--wl-twig-from,{a})"></stop>'
             f'<stop offset="1" style="stop-color:var(--wl-twig-to,{b})"></stop></linearGradient>')
    o.append(f'<linearGradient id="{p}sn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"></stop>'
             f'<stop offset="0.55" stop-color="#f1f6fb"></stop><stop offset="1" stop-color="#c9d9e8"></stop></linearGradient>')
    vein = f'style="stroke:var(--wl-leaf-vein,{VEINS[tree]})"'
    stalk = f'style="stroke:var(--wl-leaf-stalk,{STALKS[tree]})"'
    if tree == "pine":
        t = pine_tuft()
        o.append(f'<path id="{p}lo" d="{t["needles"]}"></path>'
                 f'<g id="{p}lr"><path d="{t["lights"]}" fill="none" {vein} stroke-opacity="0.3" stroke-width="0.35"></path>'
                 f'<path d="{t["sheath"]}" fill="#7a5532" stroke="#4a3018" stroke-width="0.4"></path></g>')
        for i, (_, _, edge) in enumerate(pal):
            o.append(f'<g id="{p}l{i}"><use href="#{p}lo" fill="url(#{p}g{i})" style="stroke:var(--wl-leaf-{i+1}-edge,{edge})" stroke-width="0.3" stroke-opacity="0.5"></use>'
                     f'<use href="#{p}lr"></use></g>')
        return "".join(o)
    s = LEAVES[tree]()
    glands = "".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="0.75" fill="#b8402c"></circle>' for x, y in s.get("glands", []))
    o.append(f'<path id="{p}lo" d="{s["outline"]}"></path>'
             f'<g id="{p}lr"><path d="{s["half"]}" fill="url(#{p}sh)"></path><use href="#{p}lo" fill="url(#{p}gl)"></use>'
             f'<path d="{s["veins"]}" fill="none" {vein} stroke-opacity="0.22" stroke-width="0.55"></path>'
             f'<path d="{s["mid"]}" fill="none" {vein} stroke-opacity="0.42" stroke-width="{s["mid_w"]}" stroke-linecap="round"></path></g>')
    for i, (_, _, edge) in enumerate(pal):
        o.append(f'<g id="{p}l{i}"><path d="{s["stalk"]}" {stalk} stroke-width="{s["stalk_w"]}" stroke-linecap="round"></path>{glands}'
                 f'<use href="#{p}lo" fill="url(#{p}g{i})" style="stroke:var(--wl-leaf-{i+1}-edge,{edge})" stroke-width="0.7" stroke-opacity="0.6" stroke-linejoin="round"></use>'
                 f'<use href="#{p}lr"></use></g>')
    return "".join(o)


def bunch(p, name, rnd, count, spread, length, end, stalk="#6f8a35", width=0.7, curl=2.0, ends=None):
    """A cluster drawn once: stalks fanning out around +y from 0,0, each ending in a drawing."""
    paths, tips = [], []
    for j in range(count):
        a = -spread + 2 * spread * (j + 0.5) / count + rnd.uniform(-spread / count / 2, spread / count / 2)
        ln = rnd.uniform(*length)
        dx, dy = math.sin(math.radians(-a)), math.cos(math.radians(a))
        ex, ey = dx * ln, dy * ln
        c = rnd.uniform(-curl, curl)
        paths.append(f"M0 0Q{f(ex * 0.5 + dy * c)} {f(ey * 0.5 - dx * c)} {f(ex)} {f(ey)}")
        ref = ends[j % len(ends)] if ends else end
        tips.append(f'<use href="#{p}{ref[0]}" transform="translate({f(ex)} {f(ey)}) rotate({ref[1] if ref[1] is not None else round(turn(dx, dy))}) scale({ref[2]})"></use>')
    return f'<g id="{p}{name}"><path d="{"".join(paths)}" fill="none" stroke="{stalk}" stroke-width="{width}"></path>{"".join(tips)}</g>'


def extra_defs(p, tree):
    """The flowers, fruit, cones and catkins a tree hangs on its vines, each drawn once."""
    o = []
    rnd = random.Random(TREES.index(tree) + 5)
    if tree == "cherry":
        R = 9.0
        petal = (f"M0 0C{f(-0.58*R)} {f(-0.14*R)} {f(-0.66*R)} {f(-0.82*R)} {f(-0.24*R)} {f(-R)}"
                 f"Q{f(-0.08*R)} {f(-1.0*R)} 0 {f(-0.86*R)}Q{f(0.08*R)} {f(-1.0*R)} {f(0.24*R)} {f(-R)}"
                 f"C{f(0.66*R)} {f(-0.82*R)} {f(0.58*R)} {f(-0.14*R)} 0 0Z")
        o.append(f'<path id="{p}cpt" d="{petal}"></path>')
        stamens = "".join(f'M0 0L{f(math.cos(math.radians(a))*4.6)} {f(math.sin(math.radians(a))*4.6)}' for a in range(0, 360, 30))
        dots = "".join(f'<circle cx="{f(math.cos(math.radians(a))*4.7)}" cy="{f(math.sin(math.radians(a))*4.7)}" r="0.65"></circle>' for a in range(0, 360, 30))
        o.append(f'<g id="{p}cst"><path d="{stamens}" stroke="#e8b8c4" stroke-width="0.4"></path><circle r="1.6" fill="#b8c25a" stroke="#7d8a2e" stroke-width="0.4"></circle>'
                 f'<g fill="#f2c94a">{dots}</g></g>')
        for i, (deep, mid, pale, edge) in enumerate([("#e7a2b6", "#fbe2ea", "#fffdfb", "#e2b8c4"),
                                                     ("#de7f9e", "#f6c2d3", "#fff0f4", "#cf8ca4")]):
            o.append(f'<radialGradient id="{p}cg{i}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="{f(R*1.05)}">'
                     f'<stop offset="0" stop-color="{deep}"></stop><stop offset="0.4" stop-color="{mid}"></stop>'
                     f'<stop offset="1" stop-color="{pale}"></stop></radialGradient>')
            petals = "".join(f'<use href="#{p}cpt" transform="rotate({k*72 + (4 if k % 2 else -3)})"></use>' for k in range(5))
            o.append(f'<g id="{p}cb{i}"><g fill="url(#{p}cg{i})" stroke="{edge}" stroke-width="0.45" stroke-opacity="0.8">{petals}</g><use href="#{p}cst"></use></g>')
        o.append(f'<g id="{p}cbud"><path d="M0 0C-2.8 -2 -3 -6.2 0 -8.6C3 -6.2 2.8 -2 0 0Z" fill="#f6c8d6" stroke="#d48aa2" stroke-width="0.4"></path>'
                 f'<path d="M0 0.4C-2.2 -0.4 -2.6 -2.2 -1.9 -3.6M0 0.4C2.2 -0.4 2.6 -2.2 1.9 -3.6" fill="none" stroke="#7a8a3a" stroke-width="0.9" stroke-linecap="round"></path></g>')
        o.append(f'<radialGradient id="{p}chg" cx="0.36" cy="0.32" r="0.72"><stop offset="0" stop-color="#ff7a74"></stop>'
                 f'<stop offset="0.42" stop-color="#c8162c"></stop><stop offset="1" stop-color="#5a0614"></stop></radialGradient>')
        o.append(f'<g id="{p}ch"><path d="M0 0.6C-1.6 0.8 -4.6 1.6 -4.6 5.2C-4.6 8.4 -2.2 9.6 0 9.6C2.2 9.6 4.6 8.4 4.6 5.2C4.6 1.6 1.6 0.8 0 0.6Z" '
                 f'fill="url(#{p}chg)" stroke="#4a0410" stroke-width="0.5"></path>'
                 f'<ellipse cx="-1.7" cy="3.6" rx="1.1" ry="1.6" fill="#fff" opacity="0.6" transform="rotate(-24 -1.7 3.6)"></ellipse>'
                 f'<path d="M-0.9 1.4Q0 2.2 0.9 1.4" fill="none" stroke="#3a0208" stroke-width="0.5" stroke-opacity="0.6"></path></g>')
        # Blossom in clusters of three or four on long stalks, and cherries in ones, twos and threes.
        o.append(bunch(p, "cu0", rnd, 3, 52, (12, 17), None, ends=[("cb0", 20, 1.0), ("cb1", 50, 0.95), ("cb0", 8, 1.08)]))
        o.append(bunch(p, "cu1", rnd, 4, 60, (11, 18), None, ends=[("cb0", 30, 1.05), ("cbud", 180, 0.9), ("cb0", 62, 0.95), ("cb1", 14, 1.0)]))
        for n in (1, 2, 3):
            o.append(bunch(p, f"cp{n}", rnd, n, 9 * n, (13, 18), None, stalk="#6a7a30", width=0.8, curl=1.5, ends=[("ch", 0, 1.0), ("ch", 0, 0.94), ("ch", 0, 1.06)]))
    elif tree == "maple":
        petals = "".join(f'<ellipse cx="0" cy="-1.2" rx="0.8" ry="1.3" transform="rotate({k*72})"></ellipse>' for k in range(5))
        stamens = "".join(f'M0 0L{f(math.cos(math.radians(a))*2.8)} {f(math.sin(math.radians(a))*2.8 + 1.2)}' for a in range(20, 170, 30))
        tips = "".join(f'<circle cx="{f(math.cos(math.radians(a))*2.8)}" cy="{f(math.sin(math.radians(a))*2.8 + 1.2)}" r="0.5"></circle>' for a in range(20, 170, 30))
        o.append(f'<g id="{p}mf"><g fill="#c42a2e" stroke="#7a1018" stroke-width="0.3">{petals}</g>'
                 f'<path d="{stamens}" stroke="#d8603a" stroke-width="0.35"></path><g fill="#f2b23a">{tips}</g></g>')
        # Red maple flowers: tassels of tiny red flowers on thread-like stalks.
        o.append(bunch(p, "mt0", rnd, 8, 58, (5, 12), ("mf", None, 1.0), stalk="#7a2422", width=0.5, curl=1.2))
        o.append(bunch(p, "mt1", rnd, 6, 50, (5, 11), ("mf", None, 1.1), stalk="#7a2422", width=0.5, curl=1.2))
        # A key: two winged seeds joined at the top, the wings swept out and down like a helicopter's.
        o.append(f'<linearGradient id="{p}kg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" style="stop-color:var(--wl-key-1,#9cb44e)"></stop>'
                 f'<stop offset="1" style="stop-color:var(--wl-key-2,#cfdc86)"></stop></linearGradient>')
        o.append(f'<g id="{p}key"><path d="M-1.2 6.4C-1.4 12 0 18.6 3.4 23.4C5.6 26.2 9.8 25.6 10.2 21.6C10.4 16.4 7 10.6 2.6 5.4Z" '
                 f'fill="url(#{p}kg)" style="stroke:var(--wl-key-edge,#5f7128)" stroke-width="0.5" stroke-opacity="0.8"></path>'
                 f'<path d="M1 8.6L6.4 23.4M2 8L8.8 21.6M2.8 7.2L9.8 17.6" fill="none" style="stroke:var(--wl-key-edge,#5f7128)" stroke-width="0.35" stroke-opacity="0.45"></path>'
                 f'<path d="M-1.2 6.4C-1.4 12 0 18.6 3.4 23.4" fill="none" style="stroke:var(--wl-key-edge,#5f7128)" stroke-width="0.9" stroke-opacity="0.7"></path>'
                 f'<ellipse cx="0.5" cy="4.2" rx="3" ry="3.9" style="fill:var(--wl-key-1,#9cb44e);stroke:var(--wl-key-edge,#5f7128)" stroke-width="0.55"></ellipse>'
                 f'<path d="M-0.6 2.6Q0.6 4.4 0.4 6.6" fill="none" style="stroke:var(--wl-key-edge,#5f7128)" stroke-width="0.4" stroke-opacity="0.6"></path></g>')
        o.append(f'<g id="{p}kp"><path d="M0 0L0 7" style="stroke:var(--wl-key-edge,#5f7128)" stroke-width="0.8"></path>'
                 f'<use href="#{p}key" transform="translate(0.4 6.4) rotate(44)"></use><use href="#{p}key" transform="translate(-0.4 6.4) rotate(-44) scale(-1 1)"></use></g>')
    elif tree == "oak":
        beads = "".join(f'<circle cx="{f(math.sin(k * 1.7) * 0.5)}" cy="{f(3 + k * 2.15)}" r="{f(1.45 - k * 0.03)}"></circle>' for k in range(12))
        anthers = "".join(f'<circle cx="{f(math.sin(k * 2.3) * 1.3)}" cy="{f(3.4 + k * 2.15)}" r="0.45"></circle>' for k in range(0, 12, 2))
        o.append(f'<g id="{p}cat"><path d="M0 0Q0.8 13 0 28" fill="none" stroke="#7a7a2a" stroke-width="0.5"></path>'
                 f'<g fill="#c4bc52" stroke="#857f2a" stroke-width="0.35">{beads}</g><g fill="#efd45a">{anthers}</g></g>')
        o.append(f'<g id="{p}cats0"><use href="#{p}cat" transform="rotate(18) scale(0.8)"></use><use href="#{p}cat"></use><use href="#{p}cat" transform="rotate(-22) scale(0.9)"></use></g>'
                 f'<g id="{p}cats1"><use href="#{p}cat" transform="rotate(12) scale(1.05)"></use><use href="#{p}cat" transform="rotate(-14) scale(0.75)"></use></g>')
        o.append(f'<linearGradient id="{p}ag" x1="0" y1="0" x2="1" y2="0.3"><stop offset="0" style="stop-color:var(--wl-acorn-1,#a8b85a)"></stop>'
                 f'<stop offset="1" style="stop-color:var(--wl-acorn-2,#5e7228)"></stop></linearGradient>')
        scales = "".join(f'M{f(x - 1)} {f(y)}Q{f(x)} {f(y + 1.1)} {f(x + 1)} {f(y)}' for y in (1.6, 3.0) for x in (-3, -1, 1, 3))
        o.append(f'<g id="{p}acorn"><path d="M0 0L0 1.6" stroke="#5a4a2a" stroke-width="1"></path>'
                 f'<path d="M-3.6 4.2C-3.8 9 -2 13 0 14.6C2 13 3.8 9 3.6 4.2Z" fill="url(#{p}ag)" style="stroke:var(--wl-acorn-edge,#3e4a1a)" stroke-width="0.5"></path>'
                 f'<ellipse cx="-1.3" cy="8" rx="0.8" ry="2.6" fill="#fff" opacity="0.25"></ellipse>'
                 f'<path d="M-4.6 4.6C-4.6 1.6 -2.6 0.8 0 0.8C2.6 0.8 4.6 1.6 4.6 4.6C2 5.4 -2 5.4 -4.6 4.6Z" style="fill:var(--wl-acorn-cap,#8c7a4c)" stroke="#4e4024" stroke-width="0.5"></path>'
                 f'<path d="{scales}" fill="none" stroke="#4e4024" stroke-width="0.4" stroke-opacity="0.7"></path></g>')
        o.append(f'<g id="{p}ap"><path d="M0 0L0 3" stroke="#5a4a2a" stroke-width="1"></path><use href="#{p}acorn" transform="translate(0 2.6) rotate(26)"></use>'
                 f'<use href="#{p}acorn" transform="translate(0 2.6) rotate(-22) scale(0.94)"></use></g>')
    elif tree == "pine":
        # Pollen cones: a tight cluster of little upright cones round a short shoot.
        cones = []
        for row, (y, xs) in enumerate(((5.4, (-1.7, 0.0, 1.7)), (2.2, (-2.5, -0.85, 0.85, 2.5)))):
            for x in xs:
                cones.append(f'<rect x="{f(x - 0.95)}" y="{f(y)}" width="1.9" height="4.8" rx="0.95" transform="rotate({f(x * 4)} {f(x)} {f(y)})"></rect>')
        o.append(f'<g id="{p}pc"><path d="M0 0L0 9" stroke="#8a6a32" stroke-width="1.3"></path>'
                 f'<g fill="#e7b63e" stroke="#a6731c" stroke-width="0.4">{"".join(cones)}</g></g>')
        o.append(f'<linearGradient id="{p}cdg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#d8d8a0"></stop>'
                 f'<stop offset="1" stop-color="#9eaa64"></stop></linearGradient>')
        ticks = "".join(f'M-1.2 {f(y)}L0 {f(y + 1)}L1.2 {f(y)}' for y in (3, 5.4, 7.8, 10.2))
        o.append(f'<g id="{p}cand"><path d="M-1.7 0C-1.9 5 -1.7 10 -1 12.6C-0.6 13.6 0.6 13.6 1 12.6C1.7 10 1.9 5 1.7 0Z" fill="url(#{p}cdg)" stroke="#7a7e44" stroke-width="0.45"></path>'
                 f'<path d="{ticks}" fill="none" stroke="#8a8a4a" stroke-width="0.4"></path></g>')
        o.append(f'<linearGradient id="{p}cng" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#b07a42"></stop>'
                 f'<stop offset="0.5" stop-color="#8a5a2c"></stop><stop offset="1" stop-color="#4e3018"></stop></linearGradient>')
        scales = []
        for row in range(8):
            y = 3.5 + row * 2.4
            half = 5.6 * math.sin(math.pi * min(1, (y + 1) / 23)) ** 0.75
            cols = 3 if half > 3.4 else 2
            for c in range(cols):
                x = -half + (2 * half) * (c + (0.5 if row % 2 else 0.25)) / cols
                scales.append(f'M{f(x - 1.6)} {f(y - 0.6)}Q{f(x)} {f(y + 2.2)} {f(x + 1.6)} {f(y - 0.6)}')
        o.append(f'<g id="{p}cone"><path d="M0 0L0 3" stroke="#5a3a1e" stroke-width="1.4"></path>'
                 f'<path d="M0 2C-4.6 3 -6 9 -5.4 14C-4.8 18.6 -2.2 22.6 0 23C2.2 22.6 4.8 18.6 5.4 14C6 9 4.6 3 0 2Z" fill="url(#{p}cng)" stroke="#3a2210" stroke-width="0.5"></path>'
                 f'<path d="{"".join(scales)}" fill="none" stroke="#3a2210" stroke-width="0.55" stroke-opacity="0.75"></path>'
                 f'<path d="M-3.4 8C-3.8 12 -3 16 -1.6 19" fill="none" stroke="#e2b07a" stroke-width="0.6" stroke-opacity="0.35"></path></g>')
    elif tree == "birch":
        o.append(f'<linearGradient id="{p}bg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#d8c06a"></stop>'
                 f'<stop offset="0.6" stop-color="#b09440"></stop><stop offset="1" stop-color="#7a6428"></stop></linearGradient>')
        rings = "".join(f'M-1.6 {f(y)}Q0 {f(y + 1)} 1.6 {f(y)}' for y in [2.5 + k * 1.9 for k in range(12)])
        dots = "".join(f'<circle cx="{f(math.sin(k * 2.1) * 1.1)}" cy="{f(3 + k * 1.9)}" r="0.4"></circle>' for k in range(12))
        o.append(f'<g id="{p}bcat"><path d="M-1.4 0C-1.9 8 -1.2 18 0.4 25.6C1.2 26.6 2.2 26 2.2 25C2.4 17 2.4 8 1.4 0Z" fill="url(#{p}bg)" stroke="#6a5420" stroke-width="0.45"></path>'
                 f'<path d="{rings}" fill="none" stroke="#6a5420" stroke-width="0.4" stroke-opacity="0.55"></path><g fill="#f4dc6a">{dots}</g></g>')
        o.append(f'<g id="{p}bfem"><path d="M-1 0C-1.4 3 -1.2 6 0 8.4C1.2 6 1.4 3 1 0Z" fill="#7d9a3c" stroke="#4e6420" stroke-width="0.4"></path>'
                 f'<path d="M-0.8 2.6L0 3.4L0.8 2.6M-0.8 4.8L0 5.6L0.8 4.8" fill="none" stroke="#c84a5a" stroke-width="0.45"></path></g>')
        o.append(f'<g id="{p}bc2"><use href="#{p}bcat" transform="rotate(10)"></use><use href="#{p}bcat" transform="rotate(-12) scale(-0.85 0.85)"></use></g>'
                 f'<g id="{p}bc3"><use href="#{p}bcat" transform="rotate(16) scale(0.8)"></use><use href="#{p}bcat" transform="rotate(-2) scale(-1 1)"></use>'
                 f'<use href="#{p}bcat" transform="rotate(-20) scale(0.9)"></use><use href="#{p}bfem" transform="rotate(150)"></use></g>')
        # Summer's seed catkins: green, scaly cylinders on a short stalk, one or two together.
        o.append(f'<linearGradient id="{p}bsg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#c4bc62"></stop>'
                 f'<stop offset="0.55" stop-color="#94903a"></stop><stop offset="1" stop-color="#626024"></stop></linearGradient>')
        scales = "".join(f'M-1.7 {f(y)}L0 {f(y + 1.1)}L1.7 {f(y)}' for y in [4.6 + k * 1.45 for k in range(9)])
        o.append(f'<g id="{p}bseed"><path d="M0 0L0.2 3.4" fill="none" stroke="#4e5a22" stroke-width="0.8" stroke-linecap="round"></path>'
                 f'<path d="M-1.7 3.6C-2.2 8 -2.1 13 -1.2 17.4C-0.4 18.8 1 18.8 1.6 17.4C2.4 13 2.3 8 1.8 3.6C1.2 2.6 -1.1 2.6 -1.7 3.6Z" fill="url(#{p}bsg)" stroke="#4a4418" stroke-width="0.5"></path>'
                 f'<path d="{scales}" fill="none" stroke="#4a4418" stroke-width="0.45" stroke-opacity="0.6"></path></g>')
        o.append(f'<g id="{p}bs2"><use href="#{p}bseed" transform="rotate(14)"></use><use href="#{p}bseed" transform="rotate(-10) scale(-0.85 0.85)"></use></g>')
        rings = "".join(f'M-1.3 {f(y)}Q0 {f(y + 0.9)} 1.3 {f(y)}' for y in (2.2, 3.8, 5.4, 7, 8.6))
        o.append(f'<g id="{p}bwin"><path d="M-1.3 0C-1.6 4 -1.4 8 -0.4 11C0.4 11.6 1 11.2 1.2 10.6C1.7 8 1.6 4 1.3 0Z" fill="#6a3c2a" stroke="#3a1e12" stroke-width="0.45"></path>'
                 f'<path d="{rings}" fill="none" stroke="#2e160c" stroke-width="0.4" stroke-opacity="0.6"></path></g>')
        o.append(f'<g id="{p}bw3"><use href="#{p}bwin" transform="rotate(28)"></use><use href="#{p}bwin" transform="rotate(-4) scale(0.9)"></use>'
                 f'<use href="#{p}bwin" transform="rotate(-32) scale(0.8)"></use></g>')
    elif tree == "walnut":
        # Male catkins: thick, green and knobbly, hanging from last year's wood.
        o.append(f'<linearGradient id="{p}wg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#b4bc5a"></stop>'
                 f'<stop offset="0.55" stop-color="#7c8a34"></stop><stop offset="1" stop-color="#4e5a20"></stop></linearGradient>')
        knobs = []
        for row in range(14):
            y = 3.4 + row * 1.75
            r = 2.5 - row * 0.05
            for x in ((-1.3, 0.3, 1.6) if row % 2 else (-0.6, 1.0)):
                knobs.append(f'<circle cx="{f(x * r / 2.5 + math.sin(row * 0.5) * 0.5)}" cy="{f(y)}" r="0.95"></circle>')
        o.append(f'<g id="{p}wcat"><path d="M0 0L0.3 2.6" stroke="#4a5420" stroke-width="0.9" stroke-linecap="round"></path>'
                 f'<path d="M-2.4 2.4C-2.9 10 -2.2 20 -0.2 28.6C0.8 30.4 2.6 30 3 28.4C3.6 20 3.4 10 2.6 2.4C1.8 1.4 -1.6 1.4 -2.4 2.4Z" fill="url(#{p}wg)" stroke="#3e4818" stroke-width="0.5"></path>'
                 f'<g fill="#c8cc6a" stroke="#56621e" stroke-width="0.3" fill-opacity="0.85">{"".join(knobs)}</g></g>')
        o.append(f'<g id="{p}wc2"><use href="#{p}wcat" transform="rotate(12)"></use><use href="#{p}wcat" transform="rotate(-14) scale(-0.82 0.82)"></use></g>')
        # Female flowers at the shoot tips: little green flasks with two feathery red stigmas each.
        fem = []
        for x, a, sc in ((-1.6, -14, 0.9), (1.7, 16, 1.0)):
            fem.append(f'<g transform="translate({f(x)} 0) rotate({a}) scale({sc})"><path d="M0 0L0 2" stroke="#5e6a2a" stroke-width="0.7"></path>'
                       f'<ellipse cx="0" cy="4.2" rx="1.6" ry="2.4" fill="#8aa040" stroke="#4e6020" stroke-width="0.4"></ellipse>'
                       f'<path d="M-0.4 6.2C-1.4 7.4 -2.8 7.6 -3.4 9.4M0.4 6.2C1.4 7.4 2.8 7.6 3.4 9.4" fill="none" stroke="#c43c56" stroke-width="1.1" stroke-linecap="round"></path>'
                       f'<path d="M-1.6 7.2L-2 6.4M-2.6 8L-3.3 7.6M1.6 7.2L2 6.4M2.6 8L3.3 7.6" stroke="#e07890" stroke-width="0.45"></path></g>')
        o.append(f'<g id="{p}wff">{"".join(fem)}</g>')
        # Green walnuts: round husks speckled with pale dots, one, two or three together.
        o.append(f'<radialGradient id="{p}wng" cx="0.36" cy="0.34" r="0.7"><stop offset="0" style="stop-color:var(--wl-nut-1,#a8bc56)"></stop>'
                 f'<stop offset="1" style="stop-color:var(--wl-nut-2,#4a6a22)"></stop></radialGradient>')
        dots = "".join(f'<circle cx="{f(math.cos(k * 2.4) * (1 + k % 3) * 1.15)}" cy="{f(6.6 + math.sin(k * 2.4) * (1 + k % 3) * 1.2)}" r="0.42"></circle>' for k in range(11))
        o.append(f'<g id="{p}wnut"><path d="M0 0L0 1.8" stroke="#56622a" stroke-width="1.3" stroke-linecap="round"></path>'
                 f'<ellipse cx="0" cy="6.6" rx="4.9" ry="5.2" fill="url(#{p}wng)" style="stroke:var(--wl-nut-edge,#34481a)" stroke-width="0.5"></ellipse>'
                 f'<g fill="#e2ecb0" fill-opacity="0.55">{dots}</g>'
                 f'<ellipse cx="-1.8" cy="4.6" rx="1.3" ry="1.8" fill="#fff" opacity="0.22" transform="rotate(-30 -1.8 4.6)"></ellipse>'
                 f'<circle cx="0" cy="11.7" r="0.5" style="fill:var(--wl-nut-edge,#34481a)"></circle></g>')
        o.append(f'<g id="{p}wn2"><path d="M0 0L-3.6 2.8M0 0L3.8 2.2" stroke="#56622a" stroke-width="1.1" stroke-linecap="round"></path>'
                 f'<use href="#{p}wnut" transform="translate(-3.6 2.2) rotate(8)"></use><use href="#{p}wnut" transform="translate(3.8 1.6) rotate(-10) scale(0.92)"></use></g>')
        o.append(f'<g id="{p}wn3"><path d="M0 0L-4.4 2.8M0 0L4.4 2.4M0 0L0.2 6.4" stroke="#56622a" stroke-width="1.1" stroke-linecap="round"></path>'
                 f'<use href="#{p}wnut" transform="translate(-4.4 2.2) rotate(10) scale(0.94)"></use><use href="#{p}wnut" transform="translate(4.4 1.8) rotate(-8) scale(0.9)"></use>'
                 f'<use href="#{p}wnut" transform="translate(0.2 5.8)"></use></g>')
    return "".join(o)


def defs(p, tree):
    return "<defs>" + leaf_defs(p, tree) + extra_defs(p, tree) + "</defs>"


# ---------------------------------------------------------------------------------- extras

def unit(x, y):
    n = math.hypot(x, y) or 1.0
    return x / n, y / n


def turn(x, y):
    """The rotation (degrees) that points a drawing made along +y in the direction x, y."""
    return math.degrees(math.atan2(-x, y))


def rotate(x, y, deg):
    a = math.radians(deg)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def group(cls, x, y, dx, dy, length, inner, when=None):
    """A swinging group that pivots where it joins the stem. Blooms and out-of-season extras start hidden."""
    hidden = "wl-bloom" in cls or (when and "summer" not in when.split())
    mx, my = x + dx * length / 2, y + dy * length / 2
    w = f' data-wl-when="{when}"' if when else ""
    d = ' display="none"' if hidden else ""
    return (f'<g class="{cls}"{w}{d} data-m="{mx:.0f} {my:.0f} {dx:.2f} {dy:.2f} {length:.0f}" '
            f'style="transform-origin: {x:.1f}px {y:.1f}px">{inner}</g>')


def use(p, ref, x, y, rot, sx=1.0, sy=None):
    sy = sx if sy is None else sy
    scale = f" scale({sx:.2f})" if sx == sy else f" scale({sx:.2f} {sy:.2f})"
    if sx == 1 and sy == 1:
        scale = ""
    return f'<use href="#{p}{ref}" transform="translate({x:.1f} {y:.1f}) rotate({rot:.0f}){scale}"></use>'


def extras(p, tree, v):
    """The flowers, fruit, cones and catkins along one vine: one drawing per place, turned and sized."""
    rnd = random.Random(v["seed"] * 104729 + TREES.index(tree) * 7907 + 11)
    out = []
    nodes = v["nodes"]

    def hang(cls, when, ox, oy, dx, dy, length, ref, scale=1.0, flip=False, jitter=0.0):
        dx, dy = unit(*rotate(dx, dy, rnd.uniform(-jitter, jitter)))
        u = use(p, ref, ox, oy, turn(dx, dy), -scale if flip else scale, scale)
        out.append(group(cls, ox, oy, dx, dy, length * scale, u, when))
    for k, n in enumerate(nodes):
        if k == 0:
            continue
        x, y, px, py = n["x"], n["y"], n["px"], n["py"]
        # Across the stem from the leaf, pulled down.
        ax, ay = unit(-px, -py + 0.9)
        ox, oy = x + ax * 2.2, y + ay * 2.2
        down = unit(ax * 0.35, 1.0)
        flip = rnd.random() < 0.5
        if tree == "cherry":
            if rnd.random() < 0.5:
                hang("wl-leaf wl-bloom", None, ox, oy, *unit(ax * 0.8, ay + 0.6), 20, rnd.choice(["cu0", "cu1"]), rnd.uniform(0.9, 1.1), flip, 20)
            if rnd.random() < 0.3:
                hang("wl-leaf wl-extra", "summer", ox, oy, *down, 24, rnd.choice(["cp1", "cp2", "cp2", "cp3"]), rnd.uniform(0.92, 1.1), flip, 10)
        elif tree == "maple":
            if rnd.random() < 0.45:
                hang("wl-leaf wl-bloom", None, ox, oy, *unit(ax * 0.6, ay + 0.8), 12, rnd.choice(["mt0", "mt1"]), rnd.uniform(0.9, 1.15), flip, 25)
            if rnd.random() < 0.24:
                hang("wl-leaf wl-extra", "summer fall", ox, oy, *down, 26, "kp", rnd.uniform(1.15, 1.35), flip, 15)
        elif tree == "oak":
            if rnd.random() < 0.45:
                hang("wl-leaf wl-bloom", None, ox, oy, *down, 26, rnd.choice(["cats0", "cats1"]), rnd.uniform(1.0, 1.25), flip, 12)
            if rnd.random() < 0.22:
                hang("wl-leaf wl-extra", "summer fall", ox, oy, *down, 16, rnd.choice(["acorn", "ap", "ap"]), rnd.uniform(0.9, 1.1), flip, 20)
        elif tree == "pine":
            if rnd.random() < 0.4:
                hang("wl-leaf wl-bloom", None, ox, oy, *unit(ax, ay - 0.5), 10, "pc", rnd.uniform(0.9, 1.2), flip, 15)
            elif rnd.random() < 0.2:
                hang("wl-leaf wl-bloom", None, ox, oy, *unit(ax, ay - 1.6), 13, "cand", rnd.uniform(0.85, 1.1), flip, 10)
            if rnd.random() < 0.15 or (k == len(nodes) // 2 and len(nodes) >= 5):
                hang("wl-leaf wl-extra", "summer fall winter", ox, oy, *down, 23, "cone", rnd.uniform(0.85, 1.1), False, 14)
        elif tree == "birch":
            if rnd.random() < 0.45:
                hang("wl-leaf wl-bloom", None, ox, oy, *down, 24, rnd.choice(["bcat", "bc2", "bc3"]), rnd.uniform(1.05, 1.3), flip, 14)
            if rnd.random() < 0.4:
                hang("wl-leaf wl-extra", "fall winter", ox, oy, *unit(ax, ay * 0.5 + 0.4), 10, "bw3", rnd.uniform(0.85, 1.1), flip, 18)
            if rnd.random() < 0.38:
                hang("wl-leaf wl-extra", "summer", ox, oy, *down, 18, rnd.choice(["bseed", "bs2"]), rnd.uniform(1.3, 1.5), flip, 12)
        elif tree == "walnut":
            if rnd.random() < 0.42:
                hang("wl-leaf wl-bloom", None, ox, oy, *down, 29, rnd.choice(["wcat", "wc2"]), rnd.uniform(1.0, 1.2), flip, 14)
            elif rnd.random() < 0.3:
                hang("wl-leaf wl-bloom", None, ox, oy, *unit(ax, ay - 1.6), 10, "wff", rnd.uniform(1.0, 1.2), flip, 12)
            if rnd.random() < 0.26:
                hang("wl-leaf wl-extra", "summer fall", ox, oy, *down, 14, rnd.choice(["wnut", "wn2", "wn2", "wn3"]), rnd.uniform(0.95, 1.1), False, 10)
    return "".join(out)
