"""The cafe behind the writing section, drawn the way the deck's blueprints are:
an axonometric of a counter, its shelf and a window seat, in hairlines on paper,
round things as true ellipses with their centre lines, the cut wall and floor
hatched, one dimension and a few named parts.

Everything is laid out in metres and projected here; objects are drawn back to
front with paper-filled faces, so nearer ones cover farther ones.
"""

import math

INK = "#0a0a0b"
FACE = "#f2f2f2"
W, H = 1280, 440

# the projection: x along the room, z toward you, y up (per metre, in px)
S = 98
EX = (S * math.cos(math.radians(5)), S * math.sin(math.radians(5)))
EZ = (-S * 0.43, S * 0.36)
OX, OY = 690, 300          # where the room's back-left floor corner lands

LW = {"bold": 1.25, "ink": 0.9, "soft": 0.6, "faint": 0.42}


def P(x, y, z):
    return (OX + x * EX[0] + z * EZ[0], OY + x * EX[1] + z * EZ[1] - y * S)


def fmt(pts, close=True):
    return "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in pts) + ("Z" if close else "")


class Sheet:
    def __init__(self):
        self.out = []

    def path(self, d, w="ink", fill="none", op=1.0, dash=None, extra=""):
        o = f' stroke-opacity="{op}"' if op != 1 else ""
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="{LW[w]}"{o}{da} stroke-linejoin="round" stroke-linecap="round"{extra}/>')

    def face(self, pts, w="ink", hatch=None):
        d = fmt(pts)
        self.out.append(f'<path d="{d}" fill="{FACE}"/>')
        if hatch:
            self.out.append(f'<path d="{d}" fill="url(#{hatch})"/>')
        if w:
            self.path(d, w)

    def line(self, a, b, w="soft", op=1.0, dash=None):
        self.path(fmt([a, b], False), w, op=op, dash=dash)

    def centre(self, a, b):
        self.line(a, b, "faint", 0.8, "7 2 1.2 2")

    # ---------- solids ----------
    def box(self, x0, x1, y0, y1, z0, z1, w="ink", top=True, hatch=None, front_kids=None, top_kids=None):
        """The faces that look at you: right (+x), front (+z) and top."""
        h = hatch or {}
        self.face([P(x1, y0, z1), P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1)], w, h.get("right"))
        self.face([P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], w, h.get("front"))
        if front_kids:
            front_kids(self)
        if top:
            self.face([P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)], w, h.get("top"))
            if top_kids:
                top_kids(self)

    def tbox(self, cx, cz, y0, y1, hx, hz, ang, w="ink", hatch=None, pages=True, tilt=0.0):
        """A box turned ang about its vertical axis (and tipped by tilt about its own long edge):
        a book lying, or leaning. Faces are drawn when they turn toward you."""
        c, si = math.cos(ang), math.sin(ang)
        def at(u, v, t):
            # u along the length, t through the height, v across; tilt lifts one long edge
            yy = y0 + t * math.cos(tilt) + (v + hz) * math.sin(tilt)
            vv = v * math.cos(tilt) - t * math.sin(tilt)
            return P(cx + u * c - vv * si, yy, cz + u * si + vv * c)
        hgt = y1 - y0
        corners = {(a, b, d): at(a * hx, b * hz, d * hgt) for a in (-1, 1) for b in (-1, 1) for d in (0, 1)}
        V = (1.0, 0.92, 2.32)
        def nrm(dx, dy, dz):
            return dx * V[0] + dy * V[1] + dz * V[2]
        ct, st = math.cos(tilt), math.sin(tilt)
        faces = [
            ((c, 0, si), [(1, -1, 0), (1, 1, 0), (1, 1, 1), (1, -1, 1)], "end"),
            ((-c, 0, -si), [(-1, 1, 0), (-1, -1, 0), (-1, -1, 1), (-1, 1, 1)], "end"),
            ((-si * ct, st, c * ct), [(-1, 1, 0), (1, 1, 0), (1, 1, 1), (-1, 1, 1)], "spine"),
            ((si * ct, -st, -c * ct), [(1, -1, 0), (-1, -1, 0), (-1, -1, 1), (1, -1, 1)], "fore"),
            ((si * st, ct, -c * st), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], "top"),
        ]
        for n, idx, kind in faces:
            if nrm(*n) <= 0:
                continue
            pts = [corners[k] for k in idx]
            self.face(pts, w, hatch if kind == "spine" else None)
            if pages and kind in ("end", "fore"):          # the page block, a few lines along it
                for f in (0.3, 0.55, 0.8):
                    a = (pts[0][0] + (pts[3][0] - pts[0][0]) * f, pts[0][1] + (pts[3][1] - pts[0][1]) * f)
                    b = (pts[1][0] + (pts[2][0] - pts[1][0]) * f, pts[1][1] + (pts[2][1] - pts[1][1]) * f)
                    self.line(a, b, "faint", 0.6)

    def ring(self, cx, y, cz, r, n=64):
        return [P(cx + r * math.cos(t), y, cz + r * math.sin(t)) for t in (2 * math.pi * i / n for i in range(n))]

    def drum(self, cx, cz, y0, y1, r0, r1=None, w="ink", hatch=None, cap=True, open_top=False):
        """A cylinder (or a frustum, r0 at the bottom, r1 at the top) standing on end."""
        r1 = r0 if r1 is None else r1
        ts = math.atan2(EZ[0], EX[0])           # where the sides turn away
        half = lambda y, r, a: [P(cx + r * math.cos(t), y, cz + r * math.sin(t)) for t in (a + math.pi * i / 32 for i in range(33))]
        lo_a, lo_b = half(y0, r0, ts), half(y0, r0, ts + math.pi)
        front = (lo_a if sum(p[1] for p in lo_a) > sum(p[1] for p in lo_b) else lo_b)
        a0 = ts if front is lo_a else ts + math.pi
        top_front = half(y1, r1, a0)
        body = front + top_front[::-1]
        self.out.append(f'<path d="{fmt(body)}" fill="{FACE}"/>')
        if hatch:
            self.out.append(f'<path d="{fmt(body)}" fill="url(#{hatch})"/>')
        self.path(fmt(front, False), w)
        self.line(front[0], top_front[0], w)
        self.line(front[-1], top_front[-1], w)
        if cap:
            ring = self.ring(cx, y1, cz, r1)
            if open_top:
                self.path(fmt(ring), w)
            else:
                self.face(ring, w)

    def disc(self, cx, cz, y, r, w="ink", fill=True):
        ring = self.ring(cx, y, cz, r)
        if fill:
            self.face(ring, w)
        else:
            self.path(fmt(ring), w)

    def callout(self, at, to, text, anchor="start"):
        self.path(fmt([at, to, (to[0] + (40 if anchor == "start" else -40), to[1])], False), "faint")
        self.out.append(f'<circle cx="{at[0]:.1f}" cy="{at[1]:.1f}" r="1.6" fill="{INK}"/>')
        tx = to[0] + (44 if anchor == "start" else -44)
        self.out.append(f'<text x="{tx:.1f}" y="{to[1] + 3:.1f}" text-anchor="{anchor}" class="cl">{text}</text>')


def defs():
    pat = lambda i, a, s, w: (f'<pattern id="{i}" width="{s}" height="{s}" patternUnits="userSpaceOnUse" patternTransform="rotate({a})">'
                              f'<path d="M0 0V{s}" stroke="{INK}" stroke-width="{w}"/></pattern>')
    return "<defs>" + pat("hc", 45, 3.2, 0.45) + pat("hd", -45, 2.4, 0.45) + pat("hl", 45, 5, 0.35) + "</defs>"


def scene(n_posts, painting=None):
    """painting: (png as base64, width over height) of the latest essay's art, hung on the wall."""
    s = Sheet()
    D = 1.75                      # the room's depth, wall face to the front edge of the floor
    L = 5.6                       # its length
    HW = 2.35                     # the wall's height

    # ---------- the floor slab, cut along its front and left edges ----------
    s.face([P(0, 0, 0), P(L, 0, 0), P(L, 0, D), P(0, 0, D)], "ink")
    for k in range(1, 14):        # boards
        z = D * k / 14
        s.line(P(0, 0, z), P(L, 0, z), "faint", 0.55)
    s.face([P(0, -0.1, D), P(L, -0.1, D), P(L, 0, D), P(0, 0, D)], "ink", "hc")
    s.face([P(L, -0.1, D), P(L, -0.1, 0), P(L, 0, 0), P(L, 0, D)], "ink", "hc")

    # ---------- the back wall: its face, its cut top and end ----------
    T = 0.14
    s.face([P(0, 0, 0), P(L, 0, 0), P(L, HW, 0), P(0, HW, 0)], "ink")
    s.face([P(0, HW, -T), P(L, HW, -T), P(L, HW, 0), P(0, HW, 0)], "ink", "hc")
    s.face([P(L, 0, 0), P(L, 0, -T), P(L, HW, -T), P(L, HW, 0)], "ink", "hc")
    # a band of tile behind the counter
    for k in range(9):
        y = 1.08 + k * 0.07
        s.line(P(0.45, y, 0), P(2.75, y, 0), "faint", 0.5)
        off = 0.0 if k % 2 else 0.1
        x = 0.45 + off
        while x < 2.75:
            if k < 8:
                s.line(P(x, y, 0), P(x, y + 0.07, 0), "faint", 0.4)
            x += 0.2
    # the arched window, its glazing bars, the street in it
    wx0, wx1, wy0, wy1 = 4.0, 4.98, 0.85, 1.75
    wr = (wx1 - wx0) / 2
    arch = lambda r_, y_: [P(wx0 + wr - r_ * math.cos(math.pi * i / 40), y_ + r_ * math.sin(math.pi * i / 40), 0) for i in range(41)]
    outer = [P(wx0 - 0.08, wy0 - 0.04, 0)] + arch(wr + 0.08, wy1) + [P(wx1 + 0.08, wy0 - 0.04, 0)]
    s.path(fmt(outer), "ink")
    glass = [P(wx0, wy0, 0)] + arch(wr, wy1) + [P(wx1, wy0, 0)]
    s.path(fmt(glass), "ink")
    s.line(P(wx0 + wr, wy0, 0), P(wx0 + wr, wy1 + wr, 0), "ink")
    s.line(P(wx0, wy0 + 0.5, 0), P(wx1, wy0 + 0.5, 0), "ink")
    for k in range(5):          # light across the glass
        a = P(wx0 + 0.12 + k * 0.07, wy1 + 0.05 - k * 0.05, 0)
        s.line(a, (a[0] + 16, a[1] - 18), "faint", 0.6)
    sky = [(0.0, 0.16), (0.12, 0.16), (0.12, 0.3), (0.26, 0.3), (0.26, 0.22), (0.36, 0.22), (0.36, 0.4), (0.44, 0.4), (0.44, 0.18),
           (0.6, 0.18), (0.6, 0.34), (0.7, 0.34), (0.7, 0.26), (0.84, 0.26), (0.84, 0.14), (1.0, 0.14)]
    s.path(fmt([P(wx0 + u, wy0 + v, 0) for u, v in sky], False), "faint", op=0.75)
    for u in (0.16, 0.2, 0.3, 0.39, 0.64, 0.75, 0.79):
        s.path(fmt([P(wx0 + u, wy0 + 0.09, 0), P(wx0 + u + 0.025, wy0 + 0.09, 0), P(wx0 + u + 0.025, wy0 + 0.12, 0), P(wx0 + u, wy0 + 0.12, 0)]), "faint", op=0.6)
    s.box(wx0 - 0.12, wx1 + 0.12, wy0 - 0.06, wy0, 0, 0.14)                                   # the sill

    # ---------- guide lines under everything solid: the lamps' cords and centres, their cones of light ----------
    for x in (1.45, 2.72, 3.86):
        z = 0.52
        s.line(P(x, 2.24, z), P(x, 2.56, z), "soft")

    # ---------- the latest essay's art, framed on the wall ----------
    if painting:
        png, aspect = painting
        ph = 0.56
        pw = ph * aspect
        px0, py0 = 3.32 - pw / 2, 1.06
        m = 0.05
        s.box(px0 - m, px0 + pw + m, py0 - m, py0 + ph + m, 0, 0.035, "ink")
        z = 0.036
        s.path(fmt([P(px0 - m * 0.45, py0 - m * 0.45, z), P(px0 + pw + m * 0.45, py0 - m * 0.45, z), P(px0 + pw + m * 0.45, py0 + ph + m * 0.45, z), P(px0 - m * 0.45, py0 + ph + m * 0.45, z)]), "faint")
        tl = P(px0, py0 + ph, z)
        a_, b_ = EX[0] * pw, EX[1] * pw
        s.out.append(f'<image href="data:image/png;base64,{png}" x="0" y="0" width="1" height="1" preserveAspectRatio="none" '
                     f'transform="matrix({a_:.3f} {b_:.3f} 0 {ph * S:.3f} {tl[0]:.2f} {tl[1]:.2f})"/>')
        s.path(fmt([P(px0, py0, z), P(px0 + pw, py0, z), P(px0 + pw, py0 + ph, z), P(px0, py0 + ph, z)]), "soft")

    # ---------- the shelf: jars of beans, a run of books, cups ----------
    sy = 1.86
    for bx in (0.75, 2.75):
        s.face([P(bx, sy, 0.02), P(bx, sy, 0.24), P(bx, sy - 0.2, 0.02)], "soft")
    s.box(0.6, 3.5, sy, sy + 0.04, 0, 0.26)
    for k, x in enumerate((0.74, 0.93)):
        s.drum(x, 0.12, sy + 0.04, sy + 0.3, 0.075)
        s.drum(x, 0.12, sy + 0.3, sy + 0.34, 0.08)
        s.line(P(x - 0.075, sy + 0.12, 0.12 + 0.03), P(x + 0.05, sy + 0.12, 0.12 + 0.07), "faint", 0.6)
    bx = 1.5
    books = ((0.06, 0.3, None), (0.045, 0.25, "hd"), (0.07, 0.34, None), (0.05, 0.27, None), (0.055, 0.23, "hl"), (0.045, 0.31, None), (0.065, 0.28, "hd"), (0.05, 0.25, None))
    shelf_books = []
    for bw, bh, ht in books:
        s.box(bx, bx + bw, sy + 0.04, sy + 0.04 + bh, 0.04, 0.22, hatch={"front": ht} if ht else None,
              front_kids=lambda sh, bx=bx, bw=bw, bh=bh: [sh.line(P(bx + 0.006, sy + 0.04 + bh - t, 0.22), P(bx + bw - 0.006, sy + 0.04 + bh - t, 0.22), "faint") for t in (0.04, 0.055)])
        shelf_books.append(bx)
        bx += bw + 0.01
    books_x = (1.5, bx - 0.01)
    # two leaning on the run, a third lying across the shelf beside them
    s.tbox(bx + 0.33, 0.13, sy + 0.04, sy + 0.08, 0.15, 0.1, 0.18, "ink")
    s.tbox(bx + 0.31, 0.13, sy + 0.08, sy + 0.115, 0.13, 0.085, -0.12, "ink", "hd")
    for k, (lean, dx) in enumerate(((0.5, 0.0), (0.38, 0.07))):
        bot = P(bx + 0.02 + dx, sy + 0.04, 0.22)
        hgt, th = (0.3 - 0.03 * k) * S, 0.05 * S
        top_ = (bot[0] + hgt * math.sin(lean), bot[1] - hgt * math.cos(lean))
        pts = [bot, (bot[0] + th * math.cos(lean), bot[1] + th * math.sin(lean)),
               (top_[0] + th * math.cos(lean), top_[1] + th * math.sin(lean)), top_]
        back = [(x - 0.17 * EZ[0] * 0.6, y - 0.17 * EZ[1] * 0.6) for x, y in pts]
        s.face([pts[3], back[3], back[2], pts[2]], "ink")          # its top edge
        s.face(pts, "ink", "hd" if k else None)                        # its cover
        mid_a = ((pts[0][0] + pts[3][0]) / 2, (pts[0][1] + pts[3][1]) / 2)
        s.line(mid_a, (mid_a[0] + th * math.cos(lean) * 0.6, mid_a[1] + th * math.sin(lean) * 0.6), "faint")
    for x in (2.88, 3.06):
        s.drum(x, 0.13, sy + 0.04, sy + 0.17, 0.06)
        h0, h1 = P(x + 0.06, sy + 0.14, 0.13), P(x + 0.06, sy + 0.07, 0.13)
        s.path(f"M{h0[0]:.1f} {h0[1]:.1f}c7 0 7 {h1[1] - h0[1]:.1f} 0 {h1[1] - h0[1]:.1f}", "ink")
    # a pot with a trailing plant, drawn the way an architect draws foliage
    s.drum(3.24, 0.12, sy + 0.04, sy + 0.22, 0.08, 0.1)
    def foliage(cx, cy, rx, ry, k=13, seed=0):
        pts = []
        for i in range(k + 1):
            t = 2 * math.pi * i / k
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}" + "".join(f"A{rx * 0.36:.1f} {ry * 0.36:.1f} 0 0 1 {x:.1f} {y:.1f}" for x, y in pts[1:])
        s.out.append(f'<path d="{d}Z" fill="{FACE}"/>')
        s.path(d + "Z", "soft")
        for i in range(k // 2):
            t = 2 * math.pi * (i * 2 + 0.5) / k
            s.line((cx, cy), (cx + rx * 0.7 * math.cos(t), cy + ry * 0.7 * math.sin(t)), "faint", 0.5)
    pc = P(3.24, sy + 0.3, 0.12)
    foliage(pc[0], pc[1], 18, 12)

    # ---------- behind the counter, on its top: grinder, machine, stand, cup ----------
    CT = 1.0                       # the counter top's height
    cz0, cz1 = 0.2, 0.82
    # the counter's top first only where things stand on it — the body comes after, in front
    s.box(0.42, 3.78, CT - 0.05, CT, cz0 - 0.06, cz1 + 0.06, "ink")
    # grinder: a body, a hopper of beans
    s.box(0.62, 0.84, CT, CT + 0.34, 0.32, 0.5, front_kids=lambda sh: (sh.path(fmt(sh.ring(0, 0, 0, 0)[:1], False)), None))
    s.drum(0.73, 0.41, CT + 0.34, CT + 0.6, 0.06, 0.12, open_top=True)
    for k in range(11):
        t, r_ = 2.4 * k, 0.025 + 0.07 * ((k * 37) % 11) / 11
        a = P(0.73 + r_ * math.cos(t), CT + 0.585, 0.41 + r_ * math.sin(t))
        s.out.append(f'<ellipse cx="{a[0]:.1f}" cy="{a[1]:.1f}" rx="1.9" ry="1.2" fill="{FACE}" stroke="{INK}" stroke-width="0.45"/>')
    s.line(P(0.68, CT + 0.12, 0.5), P(0.78, CT + 0.12, 0.5), "soft")
    # the espresso machine
    mx0, mx1, mz0, mz1, mh = 1.05, 1.95, 0.3, 0.66, 0.46
    for k in range(4):
        s.drum(1.18 + k * 0.2, 0.45, CT + mh, CT + mh + 0.07, 0.045, 0.055)
    def machine_front(sh):
        z = mz1
        g = P((mx0 + mx1) / 2, CT + 0.32, z)
        # the gauge, a circle on the front face, its ticks and needle
        ring = [P((mx0 + mx1) / 2 + 0.06 * math.cos(t), CT + 0.32 + 0.06 * math.sin(t), z) for t in (2 * math.pi * i / 40 for i in range(40))]
        sh.path(fmt(ring), "ink")
        for i in range(9):
            t = math.pi * (-0.2 + 1.4 * i / 8)
            a = P((mx0 + mx1) / 2 + 0.045 * math.cos(t), CT + 0.32 + 0.045 * math.sin(t), z)
            b = P((mx0 + mx1) / 2 + 0.056 * math.cos(t), CT + 0.32 + 0.056 * math.sin(t), z)
            sh.line(a, b, "faint")
        sh.line(g, P((mx0 + mx1) / 2 + 0.03, CT + 0.35, z), "soft")
        sh.line(P(mx0 + 0.05, CT + 0.42, z), P(mx1 - 0.05, CT + 0.42, z), "faint")
        sh.line(P(mx0 + 0.05, CT + 0.41, z), P(mx1 - 0.05, CT + 0.41, z), "faint")
        for hx in (mx0 + 0.2, mx1 - 0.2):
            sh.path(fmt([P(hx - 0.1, CT + 0.27, z), P(hx + 0.1, CT + 0.27, z), P(hx + 0.1, CT + 0.37, z), P(hx - 0.1, CT + 0.37, z)]), "faint")
    s.box(mx0, mx1, CT, CT + mh, mz0, mz1, "ink", front_kids=machine_front)
    for hx in (mx0 + 0.2, mx1 - 0.2):
        s.drum(hx, mz1 + 0.06, CT + 0.17, CT + 0.24, 0.05, 0.06)                         # group head
        s.drum(hx, mz1 + 0.06, CT + 0.13, CT + 0.17, 0.055)                              # basket
        side = -1 if hx < 1.5 else 1
        s.box(min(hx + side * 0.05, hx + side * 0.24), max(hx + side * 0.05, hx + side * 0.24), CT + 0.135, CT + 0.155, mz1 + 0.05, mz1 + 0.07, "soft")
    s.box(mx0 + 0.04, mx1 - 0.04, CT, CT + 0.03, mz1, mz1 + 0.14, "soft")                  # drip tray
    for hx in (mx0 + 0.2, mx1 - 0.2):
        s.drum(hx, mz1 + 0.06, CT + 0.03, CT + 0.1, 0.04, 0.045)                         # the cup under each head
    wand = [P(mx1 - 0.08, CT + 0.36, mz1), P(mx1 - 0.04, CT + 0.32, mz1 + 0.07), P(mx1 - 0.03, CT + 0.14, mz1 + 0.09)]
    s.path(fmt(wand, False), "ink")
    s.out.append(f'<circle cx="{wand[0][0]:.1f}" cy="{wand[0][1]:.1f}" r="1.8" fill="{FACE}" stroke="{INK}" stroke-width="{LW["soft"]}"/>')
    # the pastry stand under its cloche
    sx_, sz_ = 2.45, 0.5
    s.drum(sx_, sz_, CT, CT + 0.14, 0.025)
    s.drum(sx_, sz_, CT + 0.14, CT + 0.155, 0.22)
    dome = [P(sx_ - 0.2, CT + 0.155, sz_)] + [P(sx_ - 0.2 * math.cos(math.pi * i / 30), CT + 0.155 + 0.32 * math.sin(math.pi * i / 30), sz_) for i in range(31)]
    s.out.append(f'<path d="{fmt(dome)}" fill="{FACE}"/>')
    s.drum(sx_, sz_, CT + 0.155, CT + 0.26, 0.15, hatch="hl")
    for t in (0.6, 1.4, 2.4):
        s.line(P(sx_, CT + 0.26, sz_), P(sx_ + 0.15 * math.cos(t), CT + 0.26, sz_ + 0.15 * math.sin(t)), "faint")
    s.path(fmt(dome, False), "soft")
    s.path(fmt([P(sx_ - 0.14 * math.cos(math.pi * i / 30), CT + 0.2 + 0.22 * math.sin(math.pi * i / 30), sz_) for i in range(4, 12)], False), "faint", op=0.7)
    s.drum(sx_, sz_, CT + 0.475, CT + 0.51, 0.025)
    # a cup on its saucer
    s.drum(2.86, 0.62, CT, CT + 0.012, 0.11)
    s.drum(2.86, 0.62, CT + 0.012, CT + 0.11, 0.055, 0.065)
    h0, h1 = P(2.93, CT + 0.095, 0.62), P(2.93, CT + 0.04, 0.62)
    s.path(f"M{h0[0]:.1f} {h0[1]:.1f}c8 0 8 {h1[1] - h0[1]:.1f} 0 {h1[1] - h0[1]:.1f}", "ink")
    steam = [P(2.86, CT + 0.14, 0.62)]

    # ---------- the counter's body, slatted, its top's front edge ----------
    def slats(sh):
        x = 0.5
        while x < 3.7:
            sh.line(P(x, 0.1, cz1), P(x, CT - 0.09, cz1), "faint", 0.7)
            x += 0.08
        sh.line(P(0.45, 0.1, cz1), P(3.75, 0.1, cz1), "soft")
    s.box(0.45, 3.75, 0.0, CT - 0.05, cz0, cz1, "ink", top=False, front_kids=slats)
    s.box(0.42, 3.78, CT - 0.05, CT, cz1, cz1 + 0.06, "ink", top=False)

    # ---------- the stools along the front ----------
    stools = (1.15, 1.95, 2.75)
    for x in stools:
        z = 1.22
        s.centre(P(x, -0.02, z), P(x, 0.79, z))
        s.drum(x, z, 0, 0.02, 0.2)
        ring = s.ring(x, 0.26, z, 0.15)
        back = [p_ for p_, t in zip(ring, range(64)) if math.sin(2 * math.pi * t / 64) < 0]
        frontr = [p_ for p_, t in zip(ring, range(64)) if math.sin(2 * math.pi * t / 64) >= 0]
        s.path(fmt(back, False), "soft")
        s.drum(x, z, 0.02, 0.74, 0.025)
        s.path(fmt(frontr, False), "soft")
        s.drum(x, z, 0.74, 0.8, 0.2, w="ink")

    # ---------- a table for two at the window, a plant in the corner ----------
    tx, tz = 4.92, 1.05
    def chair(cx_):                                        # a chair, side on, its back away from the table
        cz_ = tz + 0.05
        for dz in (-0.14, 0.14):                           # the far legs first, then the near ones
            for dx in (-0.12, 0.12):
                s.line(P(cx_ + dx, 0, cz_ + dz * 0.86), P(cx_ + dx, 0.46, cz_ + dz * 0.86), "soft")
        s.box(cx_ - 0.17, cx_ + 0.17, 0.46, 0.5, cz_ - 0.17, cz_ + 0.17, "ink")
        bxx = cx_ + (0.15 if cx_ > tx else -0.15)
        s.box(bxx - 0.02, bxx + 0.02, 0.5, 0.92, cz_ - 0.16, cz_ + 0.16, "ink")
        s.line(P(bxx + 0.02, 0.62, cz_ - 0.16), P(bxx + 0.02, 0.62, cz_ + 0.16), "faint")
        s.line(P(bxx + 0.02, 0.78, cz_ - 0.16), P(bxx + 0.02, 0.78, cz_ + 0.16), "faint")
    chair(tx - 0.46)                                       # the far chair, behind the table
    s.centre(P(tx, -0.02, tz), P(tx, 0.75, tz))
    s.drum(tx, tz, 0, 0.02, 0.17)
    s.drum(tx, tz, 0.02, 0.72, 0.03)
    s.drum(tx, tz, 0.72, 0.76, 0.36)
    for k, (hx, hz, ang, th, ht) in enumerate(((0.14, 0.1, 0.1, 0.04, None), (0.125, 0.09, -0.22, 0.035, "hd"), (0.13, 0.095, 0.32, 0.03, None), (0.11, 0.08, -0.05, 0.028, "hl"))):
        y = 0.76 + sum(t for _, _, _, t, _ in ((0.14, 0.1, 0.1, 0.04, None), (0.125, 0.09, -0.22, 0.035, "hd"), (0.13, 0.095, 0.32, 0.03, None))[:k])
        s.tbox(tx - 0.08 + 0.01 * k, tz - 0.02, y, y + th, hx, hz, ang, "ink" if k == 0 else "soft", ht)
    s.drum(tx + 0.18, tz + 0.05, 0.76, 0.86, 0.045, 0.055)
    chair(tx + 0.46)                                       # the near chair, in front of it
    # the fig in the corner
    FX, FZ = 5.42, 0.2
    s.drum(FX, FZ, 0, 0.36, 0.11, 0.14)
    s.line(P(FX, 0.36, FZ), P(FX, 1.28, FZ), "soft")
    s.line(P(FX, 0.95, FZ), P(FX - 0.08, 1.08, FZ), "soft")
    s.line(P(FX, 1.02, FZ), P(FX + 0.08, 1.14, FZ), "soft")
    for (fx, fy, r) in ((FX, 1.42, 19), (FX - 0.09, 1.15, 15), (FX + 0.07, 1.2, 14), (FX, 0.92, 12)):
        c = P(fx, fy, FZ)
        foliage(c[0], c[1], r, r * 0.8, k=11)

    # ---------- the lamps over the counter ----------
    s.box(1.0, 4.2, 2.56, 2.66, 0.46, 0.58, "ink")             # the beam they hang from
    for x in (1.45, 2.72, 3.86):
        s.drum(x, 0.52, 2.54, 2.56, 0.04, cap=False)
    lamps = (1.45, 2.72, 3.86)
    for x in lamps:
        z = 0.52
        bulb = P(x, 2.05, z)
        s.out.append(f'<circle cx="{bulb[0]:.1f}" cy="{bulb[1]:.1f}" r="4.2" fill="{FACE}" stroke="{INK}" stroke-width="{LW["soft"]}"/>')
        s.drum(x, z, 2.2, 2.24, 0.03)
        s.drum(x, z, 2.06, 2.2, 0.16, 0.05, w="ink", cap=True)

    # ---------- the one dimension, and the named parts ----------
    # the run of books on the shelf is dimensioned as what it is: the essays
    zf = 0.26
    y_dim = sy - 0.13
    e0, e1 = P(books_x[0], sy - 0.03, zf), P(books_x[1], sy - 0.03, zf)
    a, b = P(books_x[0], y_dim, zf), P(books_x[1], y_dim, zf)
    s.line(e0, (a[0], a[1] + 4), "faint")
    s.line(e1, (b[0], b[1] + 4), "faint")
    s.line(a, b, "faint")
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    c, si = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for p_, sgn in ((a, 1), (b, -1)):
        l1 = (p_[0] + sgn * 6 * c - 2 * si, p_[1] + sgn * 6 * si + 2 * c)
        l2 = (p_[0] + sgn * 6 * c + 2 * si, p_[1] + sgn * 6 * si - 2 * c)
        s.out.append(f'<path d="{fmt([p_, l1, l2])}" fill="{INK}"/>')
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    word = f"{n_posts} essay" + ("s" if n_posts != 1 else "")
    tw = len(word) * 6.2 + 8
    s.out.append(f'<g transform="rotate({ang:.1f} {mid[0]:.1f} {mid[1]:.1f})"><rect x="{mid[0] - tw / 2:.1f}" y="{mid[1] + 2:.1f}" width="{tw:.1f}" height="12" fill="{FACE}"/>'
                 f'<text x="{mid[0]:.1f}" y="{mid[1] + 11.5:.1f}" text-anchor="middle" class="dm">{word}</text></g>')

    # the named parts, their labels kept clear of the drawing
    m = P(1.5, CT + 0.3, mz1)
    s.callout(m, (OX - 40, m[1] + 20), "espresso, 2 group", "end")
    g = P(0.73, CT + 0.52, 0.41)
    s.callout(g, (OX - 40, g[1] - 14), "grinder", "end")
    oc = P(0.45, 0.5, cz1)
    s.callout(oc, (OX - 40, oc[1] + 30), "oak counter", "end")
    return defs() + "".join(s.out), steam
