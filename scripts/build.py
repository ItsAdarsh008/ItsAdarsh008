"""Builds every static SVG in assets/.

  node scripts/blueprint/render.mts   # the project drawings, by the site's own blueprint renderer
  python scripts/build.py             # every card and panel
  python scripts/live.py              # the live pieces (the Action runs this)

The live ones (now.svg, chess board) are written by now.py and chess_move.py.
"""

import base64
import math
import io
import os
import sys

from PIL import Image
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import (DECK_INK, DECK_SURFACE, FAINT, INK, MAPLE, MUTED, SERIF, SPADE, branch_glyph, dots,
                 esc, glass_defs, glass_panel, render_scene, svg_doc, swarm_glyph, twinkles)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
os.makedirs(A, exist_ok=True)


def write(name, s):
    with open(os.path.join(A, name), "w") as f:
        f.write(s)
    print(f"{name:28s} {len(s) / 1024:7.1f} KB")


def scene_layer(w, h, cell, scene_id, twinkle=True, **kw):
    cols, rows = w // cell, h // cell
    img, kind, windows = render_scene(cols, rows, **kw)
    ox = (w - cols * cell) / 2
    oy = (h - rows * cell) / 2
    g = f'<g id="{scene_id}"><rect width="{w}" height="{h}" fill="#e3e9f2"/>{dots(img, cell, ox, oy)}</g>'
    tw = twinkles(windows[::2][:46], cell, ox, oy) if twinkle else ""
    return g, tw


def bullets(x, y, items, size=16.5, lh=27, gap=10, color="#202124"):
    out = []
    for lines in items:
        out.append(f'<circle cx="{x + 3}" cy="{y - size * 0.33:.1f}" r="3" fill="#121212" fill-opacity="0.55"/>')
        for i, ln in enumerate(lines):
            out.append(f'<text x="{x + 18}" y="{y + i * (lh - 3):.1f}" font-size="{size}" fill="{color}">{esc(ln)}</text>')
        y += lh - 3 + (len(lines) - 1) * (lh - 3) + gap
    return "".join(out)


# ------------------------------------------------------------------ hero: the swarm writes the name
import math
import random

import numpy as np
from PIL import ImageDraw, ImageFont

DEAL = ("@keyframes deal{0%{opacity:0;transform:translateY(28px) scale(.92)}100%{opacity:1;transform:none}}"
        ".deal{animation:deal .55s cubic-bezier(.22,1,.36,1) backwards;transform-box:fill-box;transform-origin:50% 100%}")


def paper(w, h, r=18, grid=12):
    return (
        f'<defs><pattern id="pg" width="{grid}" height="{grid}" patternUnits="userSpaceOnUse">'
        f'<path d="M{grid} 0H0V{grid}" fill="none" stroke="#0a0a0b" stroke-opacity="0.055" stroke-width="0.7"/></pattern></defs>'
        f'<rect width="{w}" height="{h}" rx="{r}" fill="{DECK_SURFACE}"/>'
        f'<rect width="{w}" height="{h}" rx="{r}" fill="url(#pg)"/>'
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{r}" fill="none" stroke="#000" stroke-opacity="0.08"/>'
    )


def letter_cells(text, size, pitch):
    font = ImageFont.truetype(os.path.join(ROOT, "scripts", "fonts", "Poppins-SemiBold.ttf"), size)
    im = Image.new("L", (size * len(text), size * 2), 0)
    ImageDraw.Draw(im).text((0, 0), text, font=font, fill=255)
    a = np.array(im)
    ys, xs = np.nonzero(a > 0)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    cells = []
    for r in range(0, a.shape[0], pitch):
        for c in range(0, a.shape[1], pitch):
            blk = a[r:r + pitch, c:c + pitch]
            if blk.mean() > 110:
                cells.append((c // pitch, r // pitch))
    return cells, a.shape[1] // pitch + 1, a.shape[0] // pitch + 1


def hero():
    W, H = 1280, 350
    pitch_px = 8.2
    cells, cw, ch = letter_cells("adarsh", 230, 9)
    ox = (W - cw * pitch_px) / 2
    oy = 70
    rng = random.Random(7)
    dur = 10
    g = []
    for (c, r) in cells:
        hx, hy = ox + (c + .5) * pitch_px, oy + (r + .5) * pitch_px
        # where it is before it finds its place, and where it goes after
        a = rng.uniform(0, 2 * math.pi)
        sx, sy = rng.uniform(30, W - 30), rng.uniform(66, H - 90)
        ex, ey = rng.uniform(30, W - 30), rng.uniform(66, H - 90)
        d1 = (sx - hx, sy - hy)
        d2 = (ex - hx, ey - hy)
        # it sweeps in from the left, a beat apart, so they arrive like a swarm
        begin = -dur + (hx / W) * 1.6 + rng.uniform(0, .5)
        rad = rng.uniform(2.6, 3.3)
        g.append(
            f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{rad:.2f}">'
            f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" begin="{begin:.2f}s" repeatCount="indefinite" '
            f'values="{d1[0]:.0f} {d1[1]:.0f};0 0;0 0;{d2[0]:.0f} {d2[1]:.0f};{d1[0]:.0f} {d1[1]:.0f}" keyTimes="0;0.3;0.72;0.9;1" '
            f'calcMode="spline" keySplines=".45 0 .2 1;0 0 1 1;.6 0 .8 .4;.4 0 .6 1"/></circle>'
        )
    # a few that never join: still wandering
    for k in range(70):
        x, y = rng.uniform(70, W - 70), rng.uniform(70, H - 110)
        pts = [(rng.uniform(-50, 50), rng.uniform(-30, 30)) for _ in range(4)]
        vals = ";".join(f"{a:.0f} {b:.0f}" for a, b in pts + [pts[0]])
        g.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.uniform(1.6, 2.4):.1f}" fill-opacity="{rng.uniform(.25, .5):.2f}">'
                 f'<animateTransform attributeName="transform" type="translate" dur="{rng.uniform(14, 24):.0f}s" values="{vals}" '
                 f'repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1;.4 0 .6 1;.4 0 .6 1"/></circle>')
    n = len(cells)
    mono = "font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
    body = (
        paper(W, H)
        + f'<text x="34" y="44" font-size="11.5" fill="{FAINT}" letter-spacing="0.6" style="{mono}">waterloo, on · 43.47° n  80.54° w</text>'
        + f'<clipPath id="hc"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
        + f'<g fill="{DECK_INK}" clip-path="url(#hc)">' + "".join(g) + "</g>"
        + f'<text x="{W / 2}" y="{oy + ch * pitch_px + 58:.0f}" text-anchor="middle" font-size="17" fill="#3a3a3a">'
          'microbots &amp; mobile apps  ·  cs + bba @ uwaterloo  ·  engineering @ magic hour (yc w24)</text>'
        # the one saturated colour: still open, still shipping
        + f'<g transform="translate({W - 34} 40)"><circle r="4.5" fill="#1f8a4c"><animate attributeName="opacity" values="1;.35;1" dur="2.4s" repeatCount="indefinite"/></circle>'
          f'<text x="-14" y="4" text-anchor="end" font-size="12.5" fill="#3a3a3a">open to spring 2027</text></g>'
    )
    write("hero.svg", svg_doc(W, H, body, title="adarsh thoduvakkal"))


def card_frame(w, h, x=10, y=8, r=10):
    gid = f"grid{w}"
    return (
        f'<defs><filter id="sh" x="-20%" y="-10%" width="140%" height="140%"><feDropShadow dx="0" dy="10" stdDeviation="9" flood-color="#000" flood-opacity="0.22"/></filter>'
        f'<pattern id="{gid}" width="12" height="12" patternUnits="userSpaceOnUse"><path d="M12 0H0V12" fill="none" stroke="#0a0a0b" stroke-opacity="0.06" stroke-width="0.7"/></pattern></defs>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{DECK_SURFACE}" filter="url(#sh)"/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="url(#{gid})"/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" stroke="#000" stroke-opacity="0.07"/>'
    )


# ------------------------------------------------------------------ project cards: the home deck's blueprint cards
MONO_FONTS = {}


def mono_css():
    out = []
    for w in (400, 600):
        if w not in MONO_FONTS:
            with open(os.path.join(ROOT, "scripts", "fonts", f"plex-mono-{w}.woff2"), "rb") as f:
                MONO_FONTS[w] = base64.b64encode(f.read()).decode()
        out.append("@font-face{font-family:M;font-weight:%d;src:url(data:font/woff2;base64,%s) format('woff2')}" % (w, MONO_FONTS[w]))
    return "".join(out)

import json

BP_CSS = (
    # plotted in, as the deck is: every line draws itself, then the hidden lines,
    # centre lines and figures fade up (globals.css .bp-plot)
    ".bp-ink{stroke-dasharray:1;animation:bpPlot 1.4s cubic-bezier(.45,0,.2,1) var(--d,0s) both}"
    ".bp-late{animation:bpLate .6s ease-out calc(var(--d,0s) + 1.1s) both}"
    "@keyframes bpPlot{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}@keyframes bpLate{from{opacity:0}}"
    # the cue's dashes marching slowly, as if to say there's more
    ".bp-march{animation:bpMarch 3s linear infinite}@keyframes bpMarch{to{stroke-dashoffset:-29}}"
)

CARDS = [
    # key, label (what the site's medium name is), name, the figure in the corner
    ("microbots", "nobody is in charge", "microbots", "floor bot"),
    ("brainbranch", "we build apps and grow them", None, "★ 4.4+"),
    ("reelhouse", "made every round. approved by text.", "reelhouse", "beta"),
    ("retake", "edit the words. the video follows.", "retake", "magic hour"),
    ("cospray", "the world is your wall", "cospray", "htn ’26"),
    ("backline", "911 overflow, answered", "backline", "yc × 11labs"),
]
# the peek: rest, the cut gliding open, held, gliding shut (blueprint.tsx PEEK)
REST, GLIDE, HOLD = 4.6, 1.2, 2.1


def reelhouse_mark(x, y, h):
    """Reelhouse's wordmark as usereelhouse.com sets it, the o a film reel; on the
    site the reel turns under the pointer, here it turns on its own, slowly."""
    wm = json.load(open(os.path.join(ROOT, "scripts", "blueprint", "reelhouse-wordmark.json")))
    k = h / wm["h"]
    cx, cy = wm["oc"]
    return (f'<g transform="translate({x} {y - h:.2f}) scale({k:.4f})" fill="{DECK_INK}"><path d="{wm["letters"]}"/>'
            f'<path d="{wm["o"]}"><animateTransform attributeName="transform" type="rotate" values="0 {cx} {cy};0 {cx} {cy};120 {cx} {cy};120 {cx} {cy}" '
            f'keyTimes="0;0.55;0.8;1" calcMode="spline" keySplines="0 0 1 1;.6 0 .2 1;0 0 1 1" dur="4.5s" repeatCount="indefinite"/></path></g>')


def wordmark(x, y, h):
    """BrainBranch's mark and wordmark, as brainbranch.app sets them: the branch, then BRAINBRANCH in Archivo 800 at wdth 115."""
    wm = json.load(open(os.path.join(ROOT, "scripts", "blueprint", "wordmark.json")))
    k = h / wm["cap"]
    mark_h = h * 1.55
    s = mark_h / 48
    br = "".join(
        [f'<g transform="translate({x} {y - mark_h * 0.78:.2f}) scale({s:.4f})" fill="none" stroke="{DECK_INK}" stroke-width="3.6" stroke-linecap="round">'
         '<path d="M24 44V26M24 26C24 18 16 16 12 10M24 26c0-8 8-10 12-16M24 33c-4-3-10-3-14-1M24 30c4-3 10-4 14-2"/>'
         + "".join(f'<circle cx="{cx}" cy="{cy}" r="4" fill="{DECK_INK}" stroke="none"/>' for cx, cy in ((12, 10), (36, 10), (10, 32), (38, 28)))
         + "</g>"])
    tx = x + mark_h + h * 0.55
    return br + f'<path transform="translate({tx:.2f} {y}) scale({k:.4f})" d="{wm["d"]}" fill="{DECK_INK}"/>'


def peek_frames(doc, begin):
    """The rest drawing and the peek's frames, swapped by SMIL on the site's timing."""
    steps = len(doc["peek"])
    seq = [("rest", REST)] + [(i, GLIDE / steps) for i in range(steps - 1)] + [(steps - 1, HOLD)] + [(i, GLIDE / steps) for i in range(steps - 2, -1, -1)]
    total = sum(d for _, d in seq)
    bounds, t = [], 0
    for _, d in seq:
        bounds.append(t / total)
        t += d
    out = []
    for key in ["rest"] + list(range(steps)):
        vis = ["visible" if k == key else "hidden" for k, _ in seq]
        frame = doc["rest"] if key == "rest" else doc["peek"][key]
        anim = (f'<animate attributeName="visibility" values="{";".join(vis)}" keyTimes="{";".join(f"{b:.4f}" for b in bounds)}" '
                f'dur="{total:.2f}s" begin="{begin:.2f}s" calcMode="discrete" repeatCount="indefinite"/>')
        out.append(f'<g visibility="{"visible" if key == "rest" else "hidden"}">{anim}{frame}</g>')
    return "".join(out)


def deck():
    for i, (key, label, name, figure) in enumerate(CARDS):
        if key == "microbots":
            microbots_card(i)
            continue
        doc = json.load(open(os.path.join(ROOT, "scripts", "blueprint", "out", f"{key}.json")))
        W, H = 340, 428
        x0, y0, w, h = 10, 8, 320, 400
        pad = 15
        art = w - 2 * pad + 4
        ax, ay = x0 + (w - art) / 2, y0 + 34
        delay = (i % 3) * 0.08
        g = [f'<g class="deal" style="animation-delay:{delay:.2f}s;--d:{0.3 + delay:.2f}s">', card_frame(w, h, x0, y0, 12)]
        g.append(f'<text x="{x0 + pad}" y="{y0 + 25}" font-size="9.5" letter-spacing="1.35" fill="{DECK_INK}" fill-opacity="0.6">{esc(label.upper())}</text>')
        g.append(f'<svg x="{ax:.1f}" y="{ay:.1f}" width="{art}" height="{art}" viewBox="0 0 200 200" style="color:{DECK_INK}" overflow="hidden">'
                 + doc["statics"] + peek_frames(doc, begin=2.2 + i * 1.1) + "</svg>")
        base = y0 + h - 18
        if key == "reelhouse":
            g.append(reelhouse_mark(x0 + pad, base + 1, 15))
        elif name:
            g.append(f'<text x="{x0 + pad}" y="{base}" font-size="15" font-weight="600" letter-spacing="-0.2" fill="{DECK_INK}">{esc(name)}</text>')
        else:
            g.append(wordmark(x0 + pad, base, 11))
        g.append(f'<text x="{x0 + w - pad}" y="{base}" text-anchor="end" font-size="11" fill="{DECK_INK}" fill-opacity="0.55">{esc(figure)}</text>')
        g.append("</g>")
        write(f"deck-{key}.svg", svg_doc(W, H, "".join(g), css=DEAL + BP_CSS + mono_css(), title=name or "brainbranch"))
    parts_strip()


def microbots_glyph(x, y, size, color=DECK_INK, step=0.42):
    """microbots' mark: eight places in a ring round an empty middle (no central
    brain), seven bots in them. The free place travels round the ring as each bot
    steps into it, so the swarm keeps moving with nobody in charge. Drawn still,
    it is the ring with one place free."""
    s = size / 3.0
    q = s * 0.78
    ring = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2), (0, 1)]
    n = len(ring)
    out = []
    for k in range(n):
        vals = ";".join("visible" if j == k else "hidden" for j in range(n)) + (";visible" if k == 0 else ";hidden")
        kt = ";".join(f"{j / n:.4f}" for j in range(n)) + ";1"
        cells = "".join(f'M{x + c * s + (s - q) / 2:.2f} {y + r * s + (s - q) / 2:.2f}h{q:.2f}v{q:.2f}h-{q:.2f}z' for i, (c, r) in enumerate(ring) if i != k)
        out.append(f'<path d="{cells}" fill="{color}" visibility="{"visible" if k == 0 else "hidden"}">'
                   f'<animate attributeName="visibility" values="{vals}" keyTimes="{kt}" dur="{n * step:.2f}s" calcMode="discrete" repeatCount="indefinite"/></path>')
    return "".join(out)


def microbots_mark(x, y, h, color=DECK_INK):
    """microbots' wordmark as micro-bots.vercel.app sets it: Handjet, a face built
    from small squares "because the bots are", at weight 350 (ELGR 1, ELSH 2).
    Its 616 squares are kept as squares rather than the font's outlines."""
    wm = json.load(open(os.path.join(ROOT, "scripts", "blueprint", "microbots-wordmark.json")))
    k = h / (wm["bottom"] - wm["top"])
    return f'<path transform="translate({x - wm["left"] * k:.2f} {y - wm["bottom"] * k:.2f}) scale({k:.4f})" d="{wm["d"]}" fill="{color}"/>'


def sequence(states, begin):
    """Several drawings in turn, each resting, peeking and resting again, swapped
    by SMIL: one list of (content, seconds) segments, each piece of content
    visible only in its own segments."""
    segs = []
    for st in states:
        doc = st["doc"]
        steps = len(doc["peek"])
        segs += [(st["key"], "rest", REST * 0.8)] + [(st["key"], i, GLIDE / steps) for i in range(steps - 1)] + [(st["key"], steps - 1, HOLD)] + [(st["key"], i, GLIDE / steps) for i in range(steps - 2, -1, -1)] + [(st["key"], "rest", 1.2)]
    total = sum(d for *_, d in segs)
    bounds, t = [], 0
    for *_, d in segs:
        bounds.append(t / total)
        t += d
    kt = ";".join(f"{x:.4f}" for x in bounds)

    def anim(pred, first):
        vals = ";".join("visible" if pred(s) else "hidden" for s in segs)
        return (f'<animate attributeName="visibility" values="{vals}" keyTimes="{kt}" dur="{total:.2f}s" begin="{begin:.2f}s" calcMode="discrete" repeatCount="indefinite"/>', first)

    out = []
    for si, st in enumerate(states):
        doc = st["doc"]
        frames = [("rest", doc["rest"] if si == 0 else doc["rest"].replace(' class="bp-ink" pathLength="1"', "").replace(' class="bp-late"', ""))] + list(enumerate(doc["peek"]))
        for key, markup in frames:
            a, _ = anim(lambda s, k=st["key"], f=key: s[0] == k and s[1] == f, None)
            vis = "visible" if (si == 0 and key == "rest") else "hidden"
            out.append(f'<g visibility="{vis}">{a}{markup}</g>')
    labels = []
    for si, st in enumerate(states):
        a, _ = anim(lambda s, k=st["key"]: s[0] == k, None)
        labels.append((a, "visible" if si == 0 else "hidden"))
    return "".join(out), labels


def microbots_card(i=0):
    v1 = json.load(open(os.path.join(ROOT, "scripts", "blueprint", "out", "microbot_v1.json")))
    floor = json.load(open(os.path.join(ROOT, "scripts", "blueprint", "out", "microbots.json")))
    W, H = 340, 428
    x0, y0, w, h = 10, 8, 320, 400
    pad = 15
    art = w - 2 * pad + 4
    ax, ay = x0 + (w - art) / 2, y0 + 34
    frames, labels = sequence([{"key": "v1", "doc": v1}, {"key": "floor", "doc": floor}], begin=2.0)
    g = ['<g class="deal" style="--d:.3s">', card_frame(w, h, x0, y0, 12)]
    g.append(f'<text x="{x0 + pad}" y="{y0 + 25}" font-size="9.5" letter-spacing="1.35" fill="{DECK_INK}" fill-opacity="0.6">NOBODY IS IN CHARGE</text>')
    g.append(f'<svg x="{ax:.1f}" y="{ay:.1f}" width="{art}" height="{art}" viewBox="0 0 200 200" style="color:{DECK_INK}" overflow="hidden">'
             + v1["statics"].replace('id="hmic"', 'id="hmic"') + floor["statics"] + frames + "</svg>")
    base = y0 + h - 18
    g.append(microbots_glyph(x0 + pad, base - 14, 16))
    g.append(microbots_mark(x0 + pad + 24, base + 2, 20))
    for (a, vis), text in zip(labels, ["v1 · 81 mm", "floor bot · $57"]):
        g.append(f'<text x="{x0 + w - pad}" y="{base}" text-anchor="end" font-size="11" fill="{DECK_INK}" fill-opacity="0.55" visibility="{vis}">{a}{esc(text)}</text>')
    g.append("</g>")
    write("deck-microbots.svg", svg_doc(W, H, "".join(g), css=DEAL + BP_CSS + mono_css(), title="microbots: microbot v1 and the floor bot"))


def parts_strip():
    """The rest of the bench as a parts drawer: a tray of compartments, a small
    blueprint of each part in its own, a tag with its number and what it is."""
    W, H = 1280, 344
    mono = "font-family:M,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
    parts = [
        ("remotion", "01", "magic-hour-remotion", "merged into remotion"),
        ("look", "02", "second look", "ad culture check"),
        ("honk", "03", "honk", "5 universities"),
        ("card", "04", "nfc business card", "$0.69 bom"),
        ("pad", "05", "access pad", "qmk macropad"),
    ]
    g = [paper(W, H, r=14),
         f'<text x="28" y="36" font-size="11" font-weight="600" letter-spacing="2" fill="{DECK_INK}" style="{mono}">PARTS DRAWER</text>',
         f'<text x="{W - 28}" y="36" text-anchor="end" font-size="13" fill="#3a3a3a">also on the bench</text>']
    tx0, ty0, tx1, ty1 = 22, 52, W - 22, H - 22
    # the tray: a thick rim, and inside it a lip of shade along the top of each compartment
    g.append(f'<rect x="{tx0}" y="{ty0}" width="{tx1 - tx0}" height="{ty1 - ty0}" rx="6" fill="none" stroke="{DECK_INK}" stroke-width="1.6"/>')
    g.append(f'<rect x="{tx0 + 6}" y="{ty0 + 6}" width="{tx1 - tx0 - 12}" height="{ty1 - ty0 - 12}" rx="3" fill="none" stroke="{DECK_INK}" stroke-opacity="0.45"/>')
    g.append('<defs><pattern id="lip" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V3" stroke="#0a0a0b" stroke-width="0.45"/></pattern></defs>')
    n = len(parts)
    cw = (tx1 - tx0 - 12) / n
    for i, (key, no, name, note) in enumerate(parts):
        cx0 = tx0 + 6 + i * cw
        if i:
            g.append(f'<line x1="{cx0:.1f}" y1="{ty0 + 6}" x2="{cx0:.1f}" y2="{ty1 - 6}" stroke="{DECK_INK}" stroke-width="1.4"/>')
            g.append(f'<line x1="{cx0 + 5:.1f}" y1="{ty0 + 6}" x2="{cx0 + 5:.1f}" y2="{ty1 - 6}" stroke="{DECK_INK}" stroke-opacity="0.3"/>')
        g.append(f'<rect x="{cx0 + (5 if i else 0):.1f}" y="{ty0 + 6}" width="{cw - (5 if i else 0):.1f}" height="9" fill="url(#lip)" fill-opacity="0.5"/>')
        # the real thing, from its repo, set in the compartment like a print in a tray
        jpg = base64.b64encode(open(os.path.join(ROOT, "scripts", "parts", f"{key}.jpg"), "rb").read()).decode()
        px, py, pw, ph = cx0 + 14, ty0 + 22, cw - 28, 188
        g.append(f'<clipPath id="cp{i}"><rect x="{px:.1f}" y="{py}" width="{pw:.1f}" height="{ph}" rx="4"/></clipPath>')
        g.append(f'<image href="data:image/jpeg;base64,{jpg}" x="{px:.1f}" y="{py}" width="{pw:.1f}" height="{ph}" preserveAspectRatio="xMidYMid slice" clip-path="url(#cp{i})"/>')
        g.append(f'<rect x="{px:.1f}" y="{py}" width="{pw:.1f}" height="{ph}" rx="4" fill="none" stroke="{DECK_INK}" stroke-opacity="0.5"/>')
        # its tag
        ty = ty1 - 50
        g.append(f'<rect x="{cx0 + 14:.1f}" y="{ty}" width="{cw - 28:.1f}" height="36" rx="4" fill="#fbfbfb" stroke="{DECK_INK}" stroke-opacity="0.35"/>')
        g.append(f'<text x="{cx0 + 24:.1f}" y="{ty + 15}" font-size="9" letter-spacing="1.2" fill="{FAINT}" style="{mono}">NO. {no}</text>')
        g.append(f'<text x="{cx0 + 24:.1f}" y="{ty + 29}" font-size="12.5" font-weight="600" fill="{DECK_INK}">{esc(name)}</text>')
        g.append(f'<text x="{cx0 + cw - 24:.1f}" y="{ty + 15}" text-anchor="end" font-size="9.5" fill="{DECK_INK}" fill-opacity="0.55" style="{mono}">{esc(note)}</text>')
    css = mono_css() + BP_CSS
    write("parts.svg", svg_doc(W, H, "".join(g), css=css, title="parts drawer: magic-hour-remotion, second look, honk, nfc business card, access pad"))


# ------------------------------------------------------------------ talk to me about
def talk():
    W, H = 1280, 210
    mono = "font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
    body = [paper(W, H)]
    body.append(f'<text x="44" y="58" font-size="12" letter-spacing="0.6" fill="{FAINT}" style="{mono}">talk to me about</text>')
    body.append('<text x="42" y="112" font-size="46" fill="#121212">BCIs, physical AI<tspan font-size="17" fill="#666" dx="14">&amp; anything new</tspan></text>')
    x1, x2 = 44, 760
    seg = (x2 - x1 - 24) / 3
    for k, (a, bb) in enumerate([("fall", "building"), ("winter", "open"), ("spring", "co-op")]):
        sx = x1 + k * (seg + 12)
        body.append(f'<line x1="{sx}" y1="148" x2="{sx + seg}" y2="148" stroke="#121212" stroke-opacity="{0.55 if k == 0 else 0.2}" stroke-width="2" stroke-linecap="round"/>')
        anchor = ["start", "middle", "end"][k]
        tx = [sx, sx + seg / 2, sx + seg][k]
        body.append(f'<text x="{tx}" y="175" text-anchor="{anchor}" font-size="11.5" font-weight="{600 if k == 0 else 400}" fill="#121212" '
                    f'fill-opacity="{1 if k == 0 else 0.55}" letter-spacing="0.3" style="{mono}">{a} · {bb}</text>')
    body.append(f'<circle cx="{x1 + seg * 0.78:.0f}" cy="148" r="5.5" fill="#121212"><animate attributeName="r" values="5.5;7;5.5" dur="2.4s" repeatCount="indefinite"/></circle>')
    # the right-hand column: a robot arm, drawn as the deck draws, then the call
    cx0, cx1 = 830, W - 40
    body.append(f'<line x1="{cx0 - 30}" y1="36" x2="{cx0 - 30}" y2="{H - 36}" stroke="#121212" stroke-opacity="0.12"/>')
    arm = json.load(open(os.path.join(ROOT, "scripts", "blueprint", "out", "arm.json")))
    body.append(f'<svg x="{cx0 - 10}" y="14" width="182" height="182" viewBox="0 0 200 200" style="color:#0a0a0b" overflow="visible">'
                + arm["statics"] + arm["rest"] + "</svg>")
    body.append(f'<text x="{cx1}" y="58" text-anchor="end" font-size="12" letter-spacing="0.6" fill="{FAINT}" style="{mono}">fig. 1 · six-axis arm</text>')
    by = H - 62
    body.append(f'<rect x="{cx1 - 236}" y="{by}" width="236" height="40" rx="11" fill="#fbfbfb" stroke="#121212" stroke-opacity="0.2"/>')
    body.append(f'<g transform="translate({cx1 - 220} {by + 10})" fill="none" stroke="#121212" stroke-width="1.5" stroke-linecap="round">'
                '<rect x="0" y="2" width="18" height="16" rx="2.5"/><line x1="0" y1="7" x2="18" y2="7"/>'
                '<line x1="5" y1="0" x2="5" y2="3.5"/><line x1="13" y1="0" x2="13" y2="3.5"/></g>')
    body.append(f'<text x="{cx1 - 190}" y="{by + 25}" font-size="14.5" fill="#121212">book a 30 min call</text>')
    body.append(f'<text x="{cx1 - 16}" y="{by + 25}" font-size="13" fill="#121212" text-anchor="end">↗</text>')
    write("talk.svg", svg_doc(W, H, "".join(body), css=mono_css() + BP_CSS, title="talk to me about BCIs, physical AI and anything new"))


# ------------------------------------------------------------------ footer
def footer():
    W, H = 1280, 132
    mono = "font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
    x0, y0, x1, y1 = 1, 1, W - 1, H - 1
    cols = [x0, 470, 690, 900, 1080, x1]
    mid = 66
    g = [paper(W, H, r=14)]
    g.append(f'<rect x="12" y="12" width="{W - 24}" height="{H - 24}" fill="none" stroke="{DECK_INK}" stroke-width="1.4"/>')
    for cx in cols[1:-1]:
        g.append(f'<line x1="{cx}" y1="12" x2="{cx}" y2="{H - 12}" stroke="{DECK_INK}" stroke-opacity="0.55"/>')
    g.append(f'<line x1="{cols[1]}" y1="{mid}" x2="{W - 12}" y2="{mid}" stroke="{DECK_INK}" stroke-opacity="0.55"/>')

    def cell(x, y, label, value, big=False):
        g.append(f'<text x="{x + 12}" y="{y + 18}" font-size="9" letter-spacing="1.4" fill="{FAINT}" style="{mono}">{label}</text>')
        g.append(f'<text x="{x + 12}" y="{y + (44 if big else 40)}" font-size="{22 if big else 14}" fill="{DECK_INK}">{value}</text>')

    cell(12, 18, "DRAWN BY", "adarsh thoduvakkal", big=True)
    g.append(f'<text x="24" y="{H - 28}" font-size="12.5" fill="#555">with love from<tspan dx="24">· toronto &amp; waterloo</tspan></text>'
             f'<g transform="translate(118 {H - 41}) scale(0.62)"><path d="{MAPLE}" fill="#e85a8c"/></g>')
    cell(cols[1], 12, "PROGRAM", "cs + bba · uwaterloo")
    cell(cols[2], 12, "NOW", "growth · magic hour")
    cell(cols[3], 12, "BUILDING", "microbots")
    cell(cols[4], 12, "STATUS", '<tspan fill="#1f8a4c">●</tspan> open · spring ’27')
    cell(cols[1], mid, "TALK TO ME ABOUT", "BCIs, physical AI")
    cell(cols[2], mid, "SCALE", "1 : 1")
    cell(cols[3], mid, "REV", "2026.12")
    cell(cols[4], mid, "SHEET", "1 of 1")
    write("footer.svg", svg_doc(W, H, "".join(g), title="title block: drawn by adarsh thoduvakkal"))


# ------------------------------------------------------------------ socials
ICONS = {
    "email": '<rect x="3" y="5" width="18" height="14" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M3.5 6.5l8.5 6 8.5-6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    "github": '<path transform="scale(1.5)" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/>',
    "linkedin": '<path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/>',
    "x": '<path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>',
    "substack": '<path d="M22.539 8.242H1.46V5.406h21.08v2.836zM1.46 10.812V24L12 18.11 22.54 24V10.812H1.46zM22.54 0H1.46v2.836h21.08V0z"/>',
    "spotify": '<path d="M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32.42.18.479.659.301 1.02zm1.44-3.3c-.301.42-.841.6-1.262.3-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721-.18-.601.18-1.2.72-1.381 4.26-1.26 11.28-1.02 15.721 1.621.539.3.719 1.02.42 1.56-.299.421-1.02.599-1.559.3z"/>',
    "strava": '<path d="M15.387 17.944l-2.089-4.116h-3.065L15.387 24l5.15-10.172h-3.066m-7.008-5.599l2.836 5.598h4.172L10.463 0l-7 13.828h4.169"/>',
    "hevy": '<g fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M6.5 6.5v11M17.5 6.5v11M3.5 9v6M20.5 9v6M6.5 12h11"/></g>',
}


def socials():
    for name, path in ICONS.items():
        body = (f'<rect x="1" y="1" width="42" height="42" rx="12" fill="#fbfbfb" stroke="#121212" stroke-opacity="0.14"/>'
                f'<g transform="translate(12 12) scale(0.8333)" fill="{INK}" color="{INK}">{path}</g>')
        write(f"s-{name}.svg", svg_doc(44, 44, body, fonts=False, title=name))


if __name__ == "__main__":
    hero()
    deck()
    talk()
    footer()
    socials()
