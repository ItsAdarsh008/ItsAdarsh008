"""The cafe behind the writing section, drawn in the deck's hand: thin ink lines,
hatching for shade, paper fill so near things cover far ones.

scene(n) returns the drawing's SVG body with the menu board sized for n posts,
and board(n) the board's face, where the caller writes the posts.
"""

import math
import random

W, H = 1280, 440
INK = "#0a0a0b"
PAPER = "#f6f6f4"
FLOOR = 410
LAMPS = (600, 800, 985)
STEAM = [(990, 268), (296, 322)]
BOARD_X0, BOARD_Y0, BOARD_X1 = 48, 44, 466


def board(n):
    return (BOARD_X0, BOARD_Y0, BOARD_X1, BOARD_Y0 + 106 + 52 * max(n, 2))


def defs():
    return (
        "<defs>"
        f'<pattern id="ch1" width="3.4" height="3.4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V3.4" stroke="{INK}" stroke-width="0.45"/></pattern>'
        f'<pattern id="ch2" width="2.2" height="2.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V2.2" stroke="{INK}" stroke-width="0.55"/></pattern>'
        f'<pattern id="ch3" width="3.4" height="3.4" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><path d="M0 0V3.4" stroke="{INK}" stroke-width="0.4"/></pattern>'
        "</defs>"
    )


class Pen:
    def __init__(self):
        self.out = []

    def p(self, d, w=1.0, fill="none", op=1.0, extra=""):
        o = f' stroke-opacity="{op}"' if op != 1 else ""
        self.out.append(f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="{w}"{o} stroke-linecap="round" stroke-linejoin="round"{extra}/>')

    def solid(self, d, w=1.0):            # a shape that hides what's behind it
        self.p(d, w, fill=PAPER)

    def shade(self, d, pat="ch1"):
        self.out.append(f'<path d="{d}" fill="url(#{pat})" fill-rule="evenodd" stroke="none"/>')


def rect(x0, y0, x1, y1):
    return f"M{x0} {y0}H{x1}V{y1}H{x0}Z"


def rrect(x0, y0, x1, y1, r):
    return (f"M{x0 + r} {y0}H{x1 - r}Q{x1} {y0} {x1} {y0 + r}V{y1 - r}Q{x1} {y1} {x1 - r} {y1}"
            f"H{x0 + r}Q{x0} {y1} {x0} {y1 - r}V{y0 + r}Q{x0} {y0} {x0 + r} {y0}Z")


def ell(cx, cy, rx, ry):
    return f"M{cx - rx} {cy}a{rx} {ry} 0 1 0 {2 * rx} 0a{rx} {ry} 0 1 0 {-2 * rx} 0Z"


def leaf(x, y, ang, s=1.0):
    """A leaf with its vein, pointing along ang."""
    c, si = math.cos(ang), math.sin(ang)
    P = lambda u, v: f"{x + (u * c - v * si) * s:.1f} {y + (u * si + v * c) * s:.1f}"
    return (f"M{P(0, 0)}C{P(3, -6)} {P(10, -6)} {P(13, 0)}C{P(10, 6)} {P(3, 6)} {P(0, 0)}Z", f"M{P(1, 0)}L{P(11, 0)}")


def scene(n):
    pen = Pen()
    rnd = random.Random(7)
    x0, y0, x1, y1 = board(n)

    # ---------- the back wall: a band of tile behind the counter ----------
    for r, y in enumerate(range(200, 300, 11)):
        pen.p(f"M528 {y}H1040", 0.5, op=0.22)
        off = 0 if r % 2 else 13
        for x in range(528 + off, 1040, 26):
            pen.p(f"M{x} {y}V{min(y + 11, 300)}", 0.5, op=0.22)
    pen.p("M528 200H1040", 0.7, op=0.5)

    # ---------- the window ----------
    wx0, wx1, base = 1062, 1234, 300
    cx, rr = (wx0 + wx1) / 2, (wx1 - wx0) / 2
    top = base - 170
    outer = f"M{wx0 - 9} {base + 8}V{top}A{rr + 9} {rr + 9} 0 0 1 {wx1 + 9} {top}V{base + 8}Z"
    inner = f"M{wx0} {base}V{top}A{rr} {rr} 0 0 1 {wx1} {top}V{base}Z"
    pen.solid(outer, 1.2)
    pen.p(inner, 1.0)
    # the street through the glass: rooftops, a tree, the far kerb
    pen.p(f"M{wx0} 262H{wx0 + 20}V226L{wx0 + 38} 212L{wx0 + 56} 226V250H{wx0 + 72}V232H{wx0 + 98}V262", 0.6, op=0.55)
    pen.p(f"M{wx0 + 30} 238h6v7h-6zM{wx0 + 44} 238h6v7h-6zM{wx0 + 80} 242h5v7h-5z", 0.5, op=0.5)
    pen.p(f"M{wx0} 272H{wx1}", 0.6, op=0.45)
    tcx, tcy = cx + 44, 172
    pts = []
    for k in range(17):
        a = 2 * math.pi * k / 17
        pts.append((tcx + (36 + rnd.uniform(-3, 4)) * math.cos(a), tcy + (30 + rnd.uniform(-3, 3)) * math.sin(a)))
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}" + "".join(f"A8 8 0 0 1 {x:.1f} {y:.1f}" for x, y in pts[1:] + pts[:1]) + "Z"
    pen.p(f"M{tcx - 3} 200V272M{tcx + 3} 200V272M{tcx} 222l-12 -12M{tcx} 214l10 -9", 0.7, op=0.6)
    pen.p(d, 0.7, op=0.65, fill=PAPER)
    pen.shade(d, "ch3")
    for k in range(5):                                       # reflection on the glass
        xx = wx0 + 12 + k * 7
        pen.p(f"M{xx} {top + 10 + k * 4}l18 -22", 0.6, op=0.35)
    pen.p(f"M{cx} {top - rr}V{base}M{wx0} 212H{wx1}", 1.4)
    # the sill and a monstera on it
    pen.solid(rect(wx0 - 16, base + 8, wx1 + 16, base + 16), 1.1)
    px = wx0 + 30
    for ang, ln in ((-2.4, 34), (-1.8, 44), (-1.2, 40), (-0.7, 30)):
        ex, ey = px + ln * math.cos(ang), base - 14 + ln * math.sin(ang)
        pen.p(f"M{px} {base - 14}Q{px + (ex - px) * 0.3:.1f} {ey + 10:.1f} {ex:.1f} {ey:.1f}", 0.7)
        lf, vn = leaf(ex, ey, ang, 1.6)
        pen.solid(lf, 0.8)
        pen.p(vn, 0.5, op=0.6)
    pen.solid(f"M{px - 14} {base - 14}H{px + 14}L{px + 11} {base + 8}H{px - 11}Z", 1.0)
    pen.p(f"M{px - 13} {base - 9}H{px + 13}", 0.5, op=0.6)

    # ---------- the shelf ----------
    sy = 176
    for bx in (560, 996):
        pen.solid(f"M{bx - 3} {sy + 6}H{bx + 3}V{sy + 12}Q{bx + 3} {sy + 30} {bx - 3} {sy + 32}Z", 0.9)
    pen.solid(rect(548, sy, 1012, sy + 6), 1.1)
    pen.p(f"M552 {sy + 3}H1008", 0.4, op=0.4)
    for jx in (566, 600, 634):                                # three jars of beans
        pen.solid(rrect(jx, sy - 42, jx + 26, sy, 4), 1.0)
        pen.solid(rect(jx + 2, sy - 49, jx + 24, sy - 42), 0.9)
        pen.p(f"M{jx + 4} {sy - 32}h18v10h-18z", 0.6)
        for k in range(15):
            bx_, by_ = jx + 5 + (k % 5) * 4 + (k // 5 % 2) * 2, sy - 4 - (k // 5) * 3.6
            pen.p(ell(bx_, by_, 1.6, 1.1), 0.5)
        pen.p(f"M{jx + 5} {sy - 39}v5", 0.6, op=0.5)
    bx_ = 684                                                 # a run of books, one leaning
    for bw, bh, sh in ((13, 52, ""), (10, 44, "ch1"), (15, 58, ""), (11, 47, "ch3"), (14, 40, ""), (9, 54, "ch1"), (13, 46, ""), (12, 50, "ch2")):
        pen.solid(rect(bx_, sy - bh, bx_ + bw, sy), 0.9)
        if sh:
            pen.shade(rect(bx_, sy - bh, bx_ + bw, sy), sh)
        pen.p(f"M{bx_ + 1} {sy - bh + 6}H{bx_ + bw - 1}M{bx_ + 1} {sy - bh + 9}H{bx_ + bw - 1}M{bx_ + 1} {sy - 7}H{bx_ + bw - 1}", 0.5, op=0.7)
        bx_ += bw + 1.5
    pen.solid(f"M{bx_ + 2} {sy}L{bx_ + 30} {sy - 46}L{bx_ + 41} {sy - 40}L{bx_ + 14} {sy}Z", 0.9)
    pen.p(f"M{bx_ + 8} {sy - 3}L{bx_ + 34} {sy - 44}", 0.5, op=0.6)
    for mx in (874, 906):                                     # two mugs
        pen.solid(rrect(mx, sy - 24, mx + 22, sy, 3), 1.0)
        pen.p(f"M{mx + 22} {sy - 19}c8 0 8 12 0 12", 1.0)
    px = 958                                                  # pothos, trailing over the edge
    pen.p(f"M{px - 4} {sy - 2}C{px - 22} {sy + 16} {px - 2} {sy + 40} {px - 14} {sy + 62}S{px - 6} {sy + 86} {px - 12} {sy + 96}", 0.7)
    pen.p(f"M{px + 4} {sy - 2}C{px + 20} {sy + 18} {px + 10} {sy + 40} {px + 16} {sy + 60}", 0.7)
    for vx, vy, a in ((px - 12, sy + 14, 2.4), (px - 9, sy + 34, 0.5), (px - 12, sy + 58, 2.6), (px - 9, sy + 78, 0.4), (px - 12, sy + 96, 1.9), (px + 13, sy + 18, 0.5), (px + 13, sy + 40, 2.5), (px + 16, sy + 60, 1.4)):
        lf, vn = leaf(vx, vy, a, 1.1)
        pen.solid(lf, 0.8)
        pen.p(vn, 0.45, op=0.6)
    for a in (-2.2, -1.6, -1.0):
        lf, vn = leaf(px + 1, sy - 30, a, 1.25)
        pen.solid(lf, 0.8)
        pen.p(vn, 0.45, op=0.6)
    pen.solid(f"M{px - 14} {sy - 30}H{px + 16}L{px + 12} {sy}H{px - 10}Z", 1.0)
    pen.shade(f"M{px - 14} {sy - 30}H{px + 16}L{px + 15} {sy - 24}H{px - 13}Z", "ch2")

    # ---------- on the counter: grinder, machine, pastry dome, a cup ----------
    gx = 548
    pen.solid(f"M{gx - 6} 202H{gx + 34}L{gx + 24} 234H{gx + 4}Z", 1.0)
    for k in range(10):
        pen.p(ell(gx + 6 + (k % 5) * 4.5, 226 - (k // 5) * 4, 1.8, 1.2), 0.5)
    pen.solid(rrect(gx, 234, gx + 28, 300, 3), 1.1)
    pen.p(ell(gx + 14, 250, 5, 5), 0.8)
    pen.p(f"M{gx + 14} 250l3 -3", 0.8)
    pen.p(f"M{gx + 9} 266h10v12h-10z", 0.8)
    pen.p(f"M{gx + 6} 292H{gx + 22}", 0.6, op=0.6)
    mx0, mx1, my0 = 592, 768, 214                             # the espresso machine
    for cxp in range(612, 760, 30):
        pen.solid(f"M{cxp - 9} {my0 - 16}H{cxp + 9}L{cxp + 7} {my0 - 2}H{cxp - 7}Z", 0.9)
        pen.p(f"M{cxp + 8} {my0 - 12}c5 0 5 7 0 7", 0.8)
    pen.p(f"M{mx0 + 4} {my0 - 2}H{mx1 - 4}", 1.0)
    pen.solid(rrect(mx0, my0, mx1, 300, 9), 1.3)
    pen.shade(rect(mx0 + 8, my0 + 9, mx1 - 8, my0 + 14), "ch2")
    pen.p(rect(mx0 + 8, my0 + 9, mx1 - 8, my0 + 14), 0.6)
    gcx, gcy = (mx0 + mx1) / 2, 247
    pen.solid(ell(gcx, gcy, 17, 17), 1.1)
    pen.p(ell(gcx, gcy, 13, 13), 0.5, op=0.6)
    for k in range(9):
        a = math.pi * (-0.2 + 1.4 * k / 8)
        pen.p(f"M{gcx + 9.5 * math.cos(a):.1f} {gcy - 9.5 * math.sin(a):.1f}L{gcx + 12.5 * math.cos(a):.1f} {gcy - 12.5 * math.sin(a):.1f}", 0.6)
    pen.p(f"M{gcx} {gcy}L{gcx + 6} {gcy - 7}", 1.0)
    pen.p(ell(gcx, gcy, 1.5, 1.5), 1.0, fill=INK)
    for hx in (630, 730):
        pen.p(f"M{hx - 22} 236h44v12h-44z", 0.6, op=0.5)
        pen.p(ell(hx, 242, 3, 3), 0.7)
        pen.solid(f"M{hx - 14} 258H{hx + 14}L{hx + 11} 268H{hx - 11}Z", 1.0)
        pen.solid(rrect(hx - 12, 268, hx + 12, 275, 2), 1.0)
        dn = -1 if hx < 680 else 1
        pen.solid(f"M{hx + dn * 12} 269L{hx + dn * 40} 273L{hx + dn * 40} 277L{hx + dn * 12} 275Z", 0.9)
        pen.p(f"M{hx - 2} 276v7M{hx + 2} 276v7", 0.5, op=0.7)
        pen.solid(f"M{hx - 9} 284H{hx + 9}L{hx + 7} 296H{hx - 7}Z", 1.0)
    pen.solid(rect(mx0 + 10, 296, mx1 - 10, 300), 0.9)
    for x in range(mx0 + 16, mx1 - 10, 6):
        pen.p(f"M{x} 296.6V299.4", 0.4, op=0.6)
    pen.p(f"M{mx1 - 2} 232c14 4 18 20 12 44l-2 6", 1.2)
    dcx = 888                                                 # the pastry dome on its stand
    pen.solid(f"M{dcx - 6} 300H{dcx + 6}L{dcx + 3} 292H{dcx - 3}Z", 0.9)
    pen.solid(ell(dcx, 290, 60, 5), 1.0)
    for kx, ky, s in ((dcx - 30, 280, 1), (dcx + 2, 276, 1.1), (dcx + 30, 281, 0.95)):
        pen.solid(f"M{kx - 16 * s:.1f} {ky + 6}Q{kx - 10 * s:.1f} {ky - 10 * s:.1f} {kx} {ky - 8 * s:.1f}Q{kx + 10 * s:.1f} {ky - 10 * s:.1f} {kx + 16 * s:.1f} {ky + 6}Q{kx} {ky + 2} {kx - 16 * s:.1f} {ky + 6}Z", 0.9)
        for t in (-0.45, 0, 0.45):
            pen.p(f"M{kx + t * 16 * s:.1f} {ky - 6 * s + abs(t) * 6:.1f}Q{kx + t * 18 * s:.1f} {ky} {kx + t * 16 * s:.1f} {ky + 4}", 0.5, op=0.7)
    pen.p(f"M{dcx - 54} 289C{dcx - 56} 230 {dcx - 30} 210 {dcx} 210C{dcx + 30} 210 {dcx + 56} 230 {dcx + 54} 289", 1.1)
    pen.p(f"M{dcx - 40} 262C{dcx - 40} 240 {dcx - 28} 226 {dcx - 12} 222", 0.7, op=0.45)
    pen.solid(ell(dcx, 205, 6, 5), 1.0)
    ccx = 990                                                 # a cup and saucer
    pen.solid(ell(ccx, 298, 24, 3.5), 0.9)
    pen.solid(f"M{ccx - 15} 274H{ccx + 15}Q{ccx + 14} 296 {ccx} 296Q{ccx - 14} 296 {ccx - 15} 274Z", 1.0)
    pen.p(f"M{ccx + 14} 278c9 0 9 10 0 11", 1.0)
    pen.p(ell(ccx, 274, 15, 2.2), 0.8)

    # ---------- the counter and its stools ----------
    cx0, cx1 = 520, 1256
    pen.solid(rect(cx0, 300, cx1, 312), 1.3)
    pen.p(f"M{cx0 + 2} 304H{cx1 - 2}", 0.5, op=0.45)
    pen.solid(rect(cx0 + 8, 312, cx1 - 8, FLOOR), 1.1)
    pen.shade(rect(cx0 + 8, 312, cx1 - 8, 320), "ch2")
    for x in range(cx0 + 20, cx1 - 8, 12):
        pen.p(f"M{x} 320V{FLOOR - 12}", 0.5, op=0.45)
    pen.p(f"M{cx0 + 8} {FLOOR - 12}H{cx1 - 8}", 0.8)
    for sx in (640, 800, 960, 1120):
        pen.p(f"M{sx - 22} 344L{sx - 30} {FLOOR}M{sx + 22} 344L{sx + 30} {FLOOR}M{sx - 8} 346L{sx - 11} {FLOOR}M{sx + 8} 346L{sx + 11} {FLOOR}", 1.0)
        pen.p(ell(sx, 384, 26, 4), 0.8)
        side = f"M{sx - 32} 336V342A32 6 0 0 0 {sx + 32} 342V336Z"
        pen.solid(side, 1.0)
        pen.shade(side, "ch1")
        pen.solid(ell(sx, 336, 32, 6), 1.1)

    # ---------- the menu board, and the table for two under it ----------
    pen.p(f"M{x0 + 30} 12H{x1 - 30}", 1.2)
    pen.p(f"M{x0 + 60} 12L{x0 + 60} {y0 - 8}M{x1 - 60} 12L{x1 - 60} {y0 - 8}", 0.6, op=0.7)
    frame = rrect(x0 - 12, y0 - 12, x1 + 12, y1 + 12, 4)
    pen.solid(frame, 1.3)
    pen.shade(frame + rect(x0, y0, x1, y1), "ch1")
    pen.solid(rect(x0, y0, x1, y1), 1.0)
    pen.p(rect(x0 + 6, y0 + 6, x1 - 6, y1 - 6), 0.5, op=0.35)
    for hx in (x0 + 60, x1 - 60):
        pen.p(ell(hx, y0 - 6, 2.6, 2.6), 0.8, fill=PAPER)

    tx, ty = (x0 + x1) / 2, 352
    for side in (-1, 1):                                      # bentwood chairs
        c = tx + side * 150
        pen.p(f"M{c - 22} 354L{c - 28} {FLOOR}M{c + 22} 354L{c + 28} {FLOOR}M{c - 6} 356L{c - 8} {FLOOR}M{c + 6} 356L{c + 8} {FLOOR}", 1.0)
        pen.p(ell(c, 386, 24, 4), 0.8)
        pen.p(f"M{c - 26} 350C{c - 30} 296 {c + 30} 296 {c + 26} 350", 1.2)
        pen.p(f"M{c - 20} 350C{c - 22} 306 {c + 22} 306 {c + 20} 350", 0.6, op=0.7)
        pen.solid(ell(c, 350, 30, 6), 1.1)
    pen.p(f"M{tx - 3} {ty + 8}V{FLOOR - 4}M{tx + 3} {ty + 8}V{FLOOR - 4}", 1.0)
    pen.solid(f"M{tx - 34} {FLOOR}Q{tx} {FLOOR - 10} {tx + 34} {FLOOR}Z", 1.0)
    pen.solid(f"M{tx - 92} {ty}V{ty + 4}A92 7 0 0 0 {tx + 92} {ty + 4}V{ty}Z", 1.0)
    pen.solid(ell(tx, ty, 92, 7), 1.2)
    for k, (bw, sh) in enumerate(((62, ""), (54, "ch1"), (58, ""))):
        yy = ty - 2 - (k + 1) * 9
        pen.solid(rect(tx - 76, yy, tx - 76 + bw, yy + 9), 0.9)
        if sh:
            pen.shade(rect(tx - 76, yy, tx - 76 + bw, yy + 9), sh)
        pen.p(f"M{tx - 76 + bw - 4} {yy + 2}V{yy + 7}", 0.5, op=0.6)
    pen.solid(ell(tx + 40, ty - 2, 18, 2.6), 0.9)
    pen.solid(f"M{tx + 29} {ty - 24}H{tx + 51}Q{tx + 50} {ty - 4} {tx + 40} {ty - 4}Q{tx + 30} {ty - 4} {tx + 29} {ty - 24}Z", 1.0)
    pen.p(f"M{tx + 50} {ty - 20}c8 0 8 9 0 10", 0.9)
    pen.p(ell(tx + 40, ty - 24, 11, 1.8), 0.7)

    # ---------- a fiddle-leaf fig in the corner ----------
    fx = 484
    pen.p(f"M{fx} {FLOOR - 40}C{fx - 4} 340 {fx + 6} 310 {fx} 270", 1.0)
    pen.p(f"M{fx + 1} 330C{fx + 12} 320 {fx + 18} 312 {fx + 20} 302M{fx - 1} 308C{fx - 12} 300 {fx - 16} 292 {fx - 18} 284", 0.8)
    for lx_, ly_, a, sc in ((fx, 270, -1.57, 2.3), (fx + 1, 284, -0.6, 2.2), (fx - 1, 292, -2.5, 2.2), (fx + 20, 302, -0.9, 2.0),
                            (fx - 18, 284, -2.3, 2.0), (fx + 1, 318, 0.1, 2.1), (fx - 1, 330, 3.0, 2.0), (fx, 350, -0.3, 1.8), (fx, 360, 3.4, 1.8)):
        lf, vn = leaf(lx_, ly_, a, sc)
        pen.solid(lf, 0.9)
        pen.p(vn, 0.5, op=0.6)
    pot = f"M{fx - 20} {FLOOR - 40}H{fx + 20}L{fx + 15} {FLOOR}H{fx - 15}Z"
    pen.solid(pot, 1.1)
    pen.shade(f"M{fx - 20} {FLOOR - 40}H{fx + 20}L{fx + 19} {FLOOR - 33}H{fx - 19}Z", "ch2")
    pen.p(f"M{fx - 18} {FLOOR - 26}H{fx + 18}", 0.5, op=0.5)

    # ---------- the lamps, over everything ----------
    for lx in LAMPS:
        pen.p(f"M{lx} 0V66", 0.8)
        for k in range(-3, 4):
            a = math.pi / 2 + k * 0.24
            pen.p(f"M{lx + 18 * math.cos(a):.1f} {118 + 10 * math.sin(a):.1f}L{lx + 46 * math.cos(a):.1f} {118 + 36 * math.sin(a):.1f}", 0.6, op=0.3, extra=' stroke-dasharray="2 3"')
        pen.solid(f"M{lx - 4} 64h8v9h-8z", 0.9)
        pen.solid(f"M{lx - 36} 106C{lx - 36} 84 {lx - 20} 72 {lx} 72C{lx + 20} 72 {lx + 36} 84 {lx + 36} 106Z", 1.2)
        pen.p(f"M{lx - 26} 96C{lx - 24} 86 {lx - 14} 80 {lx - 6} 79", 0.6, op=0.5)
        pen.solid(ell(lx, 106, 36, 4.5), 1.0)
        pen.shade(ell(lx, 106, 36, 4.5), "ch2")
        pen.solid(ell(lx, 113, 6, 6), 0.9)

    # ---------- the floor ----------
    pen.p(f"M20 {FLOOR}H{W - 20}", 1.2)
    for x in range(60, W - 20, 46):
        pen.p(f"M{x} {FLOOR}L{x - 26} {H - 8}", 0.5, op=0.3)
    return defs() + "".join(pen.out)
