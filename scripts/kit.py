"""Shared drawing kit for the profile SVGs.

Everything here is lifted from adarshthoduvakkal.com's own code:
  - palette: src/app/globals.css (paper/ink, hairline, status-live green)
  - the dot picture: src/components/background/engines/dots/skyline.ts
    (Toronto from the Islands, every tower in CN-Tower units)
  - glass panels: GLASS = [0.72, 0.66] in engines/dots/kit.ts
  - the swarm and branch glyphs: src/components/home/working-on-queue.tsx
"""

import base64
import io
import math
import os
import random

import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- palette (globals.css, light theme) ----
INK = "#121212"
DECK_SURFACE = "#f2f2f2"
DECK_INK = "#0a0a0b"
MUTED = "#666666"
FAINT = "#8c8c8c"
HAIRLINE = "#d1d1d1"
LIVE = "#1f8a4c"  # --status-live: 145 63% 33%
SERIF = "Georgia, 'Times New Roman', serif"

# ---- fonts: Poppins, subset and inlined so an <img> SVG can use it ----
_FONT_CACHE = {}
CHARS = (
    "".join(chr(c) for c in range(32, 127))
    + "·—–→↗’‘“”…×♠é"
)


def font_css(weights=("Regular", "SemiBold")):
    out = []
    for w in weights:
        if w not in _FONT_CACHE:
            path = os.path.join(HERE, "fonts", f"Poppins-{w}.ttf")
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.layout_features = ["kern", "liga"]
            font = TTFont(path)
            sub = subset.Subsetter(options=opts)
            sub.populate(text=CHARS)
            sub.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff2"
            font.save(buf)
            _FONT_CACHE[w] = base64.b64encode(buf.getvalue()).decode()
        weight = 400 if w == "Regular" else 600
        out.append(
            "@font-face{font-family:P;font-weight:%d;"
            "src:url(data:font/woff2;base64,%s) format('woff2')}" % (weight, _FONT_CACHE[w])
        )
    return "".join(out)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg_doc(w, h, body, css="", title="", fonts=True):
    style = (font_css() if fonts else "") + css
    t = f"<title>{esc(title)}</title>" if title else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">{t}'
        f"<style>{style}text{{font-family:P,'Poppins',system-ui,sans-serif}}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
        f"{body}</svg>"
    )


# ---- noise ----
def _hash2(x, y, seed=0):
    n = np.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453
    return n - np.floor(n)


def value_noise(x, y, seed=0):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a = _hash2(xi, yi, seed)
    b = _hash2(xi + 1, yi, seed)
    c = _hash2(xi, yi + 1, seed)
    d = _hash2(xi + 1, yi + 1, seed)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x, y, seed=0, octaves=4):
    s, amp, f = 0.0, 0.5, 1.0
    for o in range(octaves):
        s = s + amp * value_noise(x * f, y * f, seed + o * 13)
        amp *= 0.5
        f *= 2.0
    return s


# ---- the city, straight from skyline.ts (u, w, h in CN Towers; hue optional) ----
def _rgb(r, g, b):
    return (r / 255, g / 255, b / 255)


FAR = [(-1.5, .05, .2), (-.2, .06, .3), (.62, .07, .44), (1.05, .06, .47), (1.95, .06, .5),
       (2.38, .05, .36), (-7.4, .07, .2), (-7.2, .06, .27), (-7.0, .07, .3), (-6.82, .06, .24),
       (-6.6, .07, .28), (-6.4, .06, .19), (4.6, .018, .39)]
NEAR = [
    # west
    (-2.9, .08, .12, None), (-2.5, .1, .1, None), (-2.2, .06, .18, None), (-1.95, .09, .14, None),
    (-1.72, .07, .2, None), (-1.5, .08, .16, None), (-1.29, .055, .22, None), (-1.21, .05, .2, None),
    (-1.07, .08, .27, None), (-.94, .085, .28, None), (-.79, .1, .22, None), (-.72, .05, .15, None),
    (-.61, .09, .19, None), (-.23, .045, .19, None), (-.175, .07, .24, None), (-.085, .05, .23, None),
    # core
    (.08, .07, .2, None), (.19, .08, .25, None), (.34, .088, .36, _rgb(58, 70, 96)),
    (.42, .04, .3, _rgb(180, 190, 200)), (.5, .11, .485, _rgb(110, 150, 190)), (.595, .07, .495, None),
    (.7, .137, .35, None), (.855, .073, .5, None), (.945, .07, .53, None), (1.06, .1, .26, None),
    # banks
    (1.18, .085, .325, _rgb(196, 154, 74)), (1.28, .146, .41, _rgb(44, 48, 62)),
    (1.33, .113, .5, _rgb(214, 216, 218)), (1.43, .08, .38, None), (1.515, .09, .44, _rgb(150, 160, 172)),
    (1.575, .06, .44, _rgb(130, 144, 160)), (1.657, .082, .485, _rgb(150, 84, 70)), (1.76, .1, .32, None),
    (1.79, .07, .435, _rgb(96, 140, 186)), (1.865, .073, .41, _rgb(58, 70, 96)),
    (1.94, .045, .37, _rgb(170, 184, 200)), (2.01, .045, .38, None),
    # east
    (2.1, .06, .29, None), (2.2, .07, .56, _rgb(120, 150, 180)), (2.31, .06, .38, None), (2.42, .08, .22, None),
    (2.6, .07, .26, None), (2.78, .09, .16, None), (2.95, .06, .22, None), (3.15, .1, .12, None), (3.4, .08, .15, None),
]
GLASS_TONES = [_rgb(84, 122, 170), _rgb(88, 138, 160), _rgb(62, 90, 138), _rgb(146, 166, 190),
               _rgb(184, 180, 170), _rgb(172, 152, 130), _rgb(100, 146, 152), _rgb(116, 148, 188)]


def render_scene(cols, rows, horizon=0.78, cn_x=0.36, cn_h=0.66, city=True, water=True, seed=3, spread=0.55):
    """The Toronto dot picture as an RGB grid (rows x cols x 3, 0..1) plus masks."""
    y, x = np.mgrid[0:rows, 0:cols].astype(float)
    t = y / max(rows - 1, 1)
    base = rows * horizon if city else rows * 1.2

    # sky: pale blue overhead, warming to peach and pink at the horizon
    top = np.array([0.74, 0.81, 0.91])
    mid = np.array([0.84, 0.88, 0.94])
    low = np.array([0.95, 0.85, 0.82])
    k = np.clip(y / base, 0, 1)[..., None]
    sky = np.where(k < 0.55, top + (mid - top) * (k / 0.55), mid + (low - mid) * ((k - 0.55) / 0.45))
    # cloud
    c = fbm(x / 26.0, y / 9.0, seed, 5)
    cloud = np.clip((c - 0.48) * 2.6, 0, 1) * np.clip(1.15 - k[..., 0], 0, 1)
    img = sky + (np.array([0.97, 0.975, 0.985]) - sky) * cloud[..., None] * 0.85

    kind = np.zeros((rows, cols), dtype=np.int8)  # 0 sky, 1 tower, 2 water
    windows = []
    if city:
        H = rows * cn_h
        x0 = cols * cn_x
        unit = H  # one CN Tower in cells
        rng = random.Random(seed)
        # far towers: pale, hazed toward the sky
        for (u, w, h) in FAR:
            cx = x0 + u * unit * spread
            hw = max(w * unit * 0.5 * spread * 1.4, 0.6)
            m = (np.abs(x - cx) <= hw) & (y >= base - h * unit) & (y < base)
            col = np.array([0.68, 0.74, 0.84])
            img[m] = img[m] * 0.45 + col * 0.55
            kind[m] = 1
        for i, (u, w, h, hue) in enumerate(NEAR):
            cx = x0 + u * unit * spread
            hw = max(w * unit * 0.5 * spread * 1.55, 0.7)
            top_y = base - h * unit
            m = (np.abs(x - cx) <= hw) & (y >= top_y) & (y < base)
            col = np.array(hue if hue else GLASS_TONES[i % len(GLASS_TONES)])
            shade = 0.92 + 0.12 * (x - (cx - hw)) / max(2 * hw, 1)
            img[m] = (col[None, :] * shade[m][:, None]) * 0.85 + img[m] * 0.15
            kind[m] = 1
            # a few windows that catch the light
            ys, xs = np.nonzero(m)
            for _ in range(max(1, len(xs) // 14)):
                j = rng.randrange(len(xs))
                windows.append((xs[j], ys[j]))
        # the CN Tower: flared foot, long shaft, the pod about six tenths up, the aerial
        for yy in range(int(base - H), int(base)):
            v = (base - yy) / H
            if v < 0.6:
                hw = 0.045 * unit * (1.0 - v * 0.55) + 0.4
                col = (0.80, 0.80, 0.83)
            elif v < 0.668:
                hw = 0.1 * unit
                col = (0.62, 0.63, 0.68)
            elif v < 0.74:
                hw = 0.022 * unit + 0.3
                col = (0.74, 0.74, 0.78)
            else:
                hw = 0.45
                col = (0.55, 0.56, 0.62)
            m = (np.abs(x[yy] - x0) <= hw)
            img[yy][m] = col
            kind[yy][m] = 1
        if water:
            wm = y >= base
            depth = np.clip((y - base) / max(rows - base, 1), 0, 1)
            wcol = np.array([0.55, 0.66, 0.80]) * (1 - depth[..., None] * 0.25)
            # reflections: the row above the shore mirrored, broken by ripples
            ripple = (fbm(x / 3.0, y * 1.7, seed + 9, 2) - 0.5) * 6
            ry = np.clip((2 * base - y - 1).astype(int), 0, rows - 1)
            rx = np.clip((x + ripple * (0.4 + depth)).astype(int), 0, cols - 1)
            refl = img[ry, rx]
            rk = (kind[ry, rx] == 1)[..., None] * 0.7 * (1 - depth[..., None] * 0.6)
            out = wcol * (1 - rk) + refl * rk * 0.9 + wcol * rk * 0.1
            img = np.where(wm[..., None], out, img)
            kind[wm] = 2
    return np.clip(img, 0, 1), kind, windows


def dots(img, cell, ox=0, oy=0, size=0.74, kind=None, quant=10, alpha=1.0):
    """Every cell as one round dot, batched into one path per colour.

    A dot is a zero-length segment with round caps, so each costs ~12 bytes."""
    rows, cols, _ = img.shape
    q = np.clip(np.round(img * 255 / quant) * quant, 0, 255).astype(int)
    groups = {}
    for r in range(rows):
        for c in range(cols):
            key = tuple(q[r, c])
            groups.setdefault(key, []).append((c, r))
    d = cell * size
    parts = []
    for (R, G, B), pts in groups.items():
        path = "".join(f"M{ox + (c + .5) * cell:.1f} {oy + (r + .5) * cell:.1f}h0" for c, r in pts)
        parts.append(f'<path stroke="#{R:02x}{G:02x}{B:02x}" d="{path}"/>')
    op = f' opacity="{alpha}"' if alpha < 1 else ""
    return f'<g fill="none" stroke-width="{d:.2f}" stroke-linecap="round"{op}>' + "".join(parts) + "</g>"


def twinkles(points, cell, ox=0, oy=0, size=0.74, color="#fff4d6", seed=1):
    rng = random.Random(seed)
    out = []
    for (c, r) in points:
        dur = rng.uniform(2.5, 6.0)
        begin = rng.uniform(0, 6)
        out.append(
            f'<circle cx="{ox + (c + .5) * cell:.1f}" cy="{oy + (r + .5) * cell:.1f}" r="{cell * size / 2:.2f}" '
            f'fill="{color}" opacity="0"><animate attributeName="opacity" values="0;0.95;0.95;0" '
            f'keyTimes="0;0.2;0.6;1" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/></circle>'
        )
    return "".join(out)


# ---- glass panel (GLASS = [0.72, 0.66]: mostly its own surface, the picture frosted through) ----
def glass_defs(uid="g"):
    return (
        f'<filter id="{uid}frost" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="7"/></filter>'
        f'<filter id="{uid}lift" x="-20%" y="-20%" width="140%" height="160%">'
        '<feDropShadow dx="0" dy="1" stdDeviation="1" flood-color="#1f2638" flood-opacity="0.22"/>'
        '<feDropShadow dx="0" dy="8" stdDeviation="9" flood-color="#1f2638" flood-opacity="0.30"/></filter>'
        f'<linearGradient id="{uid}rim" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0.95"/><stop offset="0.35" stop-color="#fff" stop-opacity="0.25"/>'
        '<stop offset="0.7" stop-color="#fff" stop-opacity="0.15"/><stop offset="1" stop-color="#fff" stop-opacity="0.7"/></linearGradient>'
    )


def glass_panel(x, y, w, h, scene_id, uid="g", r=16, body=0.72):
    cid = f"{uid}c{int(x)}_{int(y)}"
    return (
        f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="#eef1f5" filter="url(#{uid}lift)"/>'
        f'<g clip-path="url(#{cid})"><use href="#{scene_id}" xlink:href="#{scene_id}" filter="url(#{uid}frost)"/></g>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="#f4f5f7" fill-opacity="{body}"/>'
        f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" rx="{r - 1}" fill="none" stroke="url(#{uid}rim)" stroke-width="1.4"/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" stroke="#121212" stroke-opacity="0.2"/>'
    )


# ---- glyphs from working-on-queue.tsx ----
SWARM_SCATTER = [(-6, -4), (5, -7), (7, 2), (2, 7), (-3, 5), (-7, 1), (0, -2), (4, 3)]


def swarm_glyph(cx, cy, scale, color=INK, uid="sw"):
    """8 dots scatter, then lock into a ring that spins (the swarm *is* the spinner)."""
    dots_ = []
    for k, (sx, sy) in enumerate(SWARM_SCATTER):
        a = k / 8 * 2 * math.pi
        rx, ry = math.cos(a) * 6, math.sin(a) * 6
        dots_.append(
            f'<circle r="1.15" fill="{color}" style="--sx:{sx}px;--sy:{sy}px;--rx:{rx:.2f}px;--ry:{ry:.2f}px;'
            f'animation-delay:{k * 45}ms" class="{uid}d"/>'
        )
    css = (
        f"@keyframes {uid}f{{0%,100%{{transform:translate(var(--sx),var(--sy))}}40%,80%{{transform:translate(var(--rx),var(--ry))}}}}"
        f"@keyframes {uid}s{{to{{transform:rotate(360deg)}}}}"
        f".{uid}d{{transform:translate(var(--rx),var(--ry));animation:{uid}f 3.2s cubic-bezier(.45,0,.55,1) infinite}}"
        f".{uid}g{{animation:{uid}s 6s linear infinite}}"
    )
    body = (
        f'<g transform="translate({cx} {cy}) scale({scale})"><g class="{uid}g">' + "".join(dots_) + "</g></g>"
    )
    return body, css


BRANCH = [("M24 44V26", "trunk", None), ("M24 33c-4-3-10-3-14-1", "side", (10, 32)),
          ("M24 30c4-3 10-4 14-2", "side", (38, 28)), ("M24 26C24 18 16 16 12 10", "fork", (12, 10)),
          ("M24 26c0-8 8-10 12-16", "fork", (36, 10))]


def branch_glyph(x, y, size, color=INK, uid="br"):
    s = size / 48
    paths = "".join(
        f'<path d="{d}" pathLength="1" class="{uid}{st}" style="stroke-dasharray:1"/>' for d, st, _ in BRANCH
    )
    tips = "".join(
        f'<circle cx="{t[0]}" cy="{t[1]}" r="4" fill="{color}" class="{uid}t{st}" style="transform-box:fill-box;transform-origin:center"/>'
        for d, st, t in BRANCH if t
    )
    css = (
        f"@keyframes {uid}T{{0%{{stroke-dashoffset:1}}20%,100%{{stroke-dashoffset:0}}}}"
        f"@keyframes {uid}S{{0%,9%{{stroke-dashoffset:1}}27%,100%{{stroke-dashoffset:0}}}}"
        f"@keyframes {uid}F{{0%,18%{{stroke-dashoffset:1}}40%,100%{{stroke-dashoffset:0}}}}"
        f"@keyframes {uid}bs{{0%,25%{{transform:scale(0)}}31%{{transform:scale(1.25)}}36%,100%{{transform:scale(1)}}}}"
        f"@keyframes {uid}bf{{0%,38%{{transform:scale(0)}}44%{{transform:scale(1.25)}}49%,100%{{transform:scale(1)}}}}"
        f"@keyframes {uid}fade{{0%,84%{{opacity:1}}95%,100%{{opacity:0}}}}"
        f".{uid}trunk{{animation:{uid}T 3.4s cubic-bezier(.33,0,.2,1) infinite}}"
        f".{uid}side{{animation:{uid}S 3.4s cubic-bezier(.33,0,.2,1) infinite}}"
        f".{uid}fork{{animation:{uid}F 3.4s cubic-bezier(.33,0,.2,1) infinite}}"
        f".{uid}tside{{animation:{uid}bs 3.4s ease-out infinite}}"
        f".{uid}tfork{{animation:{uid}bf 3.4s ease-out infinite}}"
        f".{uid}w{{animation:{uid}fade 3.4s ease-in-out infinite}}"
    )
    body = (
        f'<g transform="translate({x} {y}) scale({s:.4f})" class="{uid}w">'
        f'<g fill="none" stroke="{color}" stroke-width="3.6" stroke-linecap="round">{paths}</g>{tips}</g>'
    )
    return body, css


SPADE = "M10 1C7 6 2 8.5 2 12.5c0 2.6 2 4.3 4.2 4.3 1.3 0 2.4-.6 3-1.4-.2 1.9-.9 3.3-2.2 4.6h6c-1.3-1.3-2-2.7-2.2-4.6.6.8 1.7 1.4 3 1.4 2.2 0 4.2-1.7 4.2-4.3C18 8.5 13 6 10 1z"
MAPLE = ("M12 1l1.6 3.4 1.9-.9-.4 4.3 2.6-2.8.6 1.6 3.2-.6-1.1 3.3 1.3.6-4.3 3.6.5 1.6-4.2-.7.1 4.6h-1.6"
         "l.1-4.6-4.2.7.5-1.6L1.7 10.9l1.3-.6L1.9 7l3.2.6.6-1.6 2.6 2.8-.4-4.3 1.9.9z")
