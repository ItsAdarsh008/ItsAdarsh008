/**
 * Drawing a blueprint live, from the data scripts/storage-art/blueprint.mjs
 * writes: the medium seen the way its `view` says, turned a little more by
 * `yaw` and `pitch`, then either
 *
 *  - cut (`cut`, 0 to 1): a corner taken away by two planes, everything
 *    beyond both removed, the second plane sweeping across as it opens; every
 *    solid the cut passes through is capped with its cross-section, hatched,
 *    a hollow shell's cap a frame round its open cavity
 *  - or pulled apart (`open`, 0 to 1): each part lifting along its own line,
 *    one after another
 *
 * The same rules as the script's look(): faces turned away are left out, their
 * outlines kept as hidden lines; separate parts are drawn back to front; what
 * sits on a face is drawn straight after it, in the order it was written
 * while it's in place, then by how far forward it's lifted. Parts marked
 * inside are only drawn once it's opened up.
 *
 * Everything comes out as path data for a 200 by 200 box.
 */

export type Item = {
  /** a face: its points, x y z after x y z */
  p?: number[];
  /** a hole cut through the face */
  c?: number[];
  /** a mark: a line on a face */
  m?: number[];
  /** line weight: 0 none, then faint, soft, ink, bold */
  l: number;
  /** section-hatched */
  h?: 1;
  /** drawn whichever way it faces */
  a?: 1;
  /** inside: only drawn once it's opened up */
  i?: 1;
  /** the closed solid it's a face of, for capping a cut through it */
  s?: number;
  /** how a cut through its solid is hatched: 1 the shell's way, 2 the other way, 0 not at all */
  ch?: 0 | 1 | 2;
  /** a face of a hollow solid's cavity, facing in */
  v?: 1;
  part?: number;
  /** what sits on it */
  k?: Item[];
};

export type Part = { name: string; lift: number[] };

export type Reveal =
  | {
      kind: "cut";
      n1: number[];
      d1: number;
      n2: number[];
      from: number;
      to: number;
      line: number[][];
    }
  | { kind: "open"; axis: number[][] };

export type Blueprint = {
  items: Item[];
  parts: Part[];
  view: { yaw: number; pitch: number; tilt: number; roll: number };
  reveal: Reveal;
  dim: { a: number[]; b: number[]; off: number[] };
  size: string;
  centres: number[][];
};

export type Pose = { yaw: number; pitch: number; open: number; cut: number };

/**
 * Where the drawing sits: its scale, and the point of the model (its middle)
 * that's kept at (cx, cy) on the canvas however it's turned, so it turns in
 * place rather than swinging out of the box.
 */
export type Fit = { s: number; cx: number; cy: number; centre: number[] };

/**
 * What a frame is drawn from, in order. face: filled with the card's surface,
 * maybe hatched, outlined at `line` (0 when its outline comes as edges
 * instead, having been cut). edge: a stroke at full strength. mark: a lighter
 * stroke. cap: a cut face, filled and hatched (1 the shell's way, 2 the
 * other way, for what's inside), its outline left to the edges round it.
 */
export type Op = {
  kind: "face" | "edge" | "mark" | "cap";
  d: string;
  line: number;
  hatch: 0 | 1 | 2;
  /** the part it belongs to, its own or the face it sits on; -1 for none */
  part: number;
};

export type Frame = {
  ops: Op[];
  hidden: string[];
  /** a point on each part, to run its name's leader from */
  anchors: { part: number; x: number; y: number }[];
  /** where the dimension's figure goes, and the angle of the line it runs along */
  dim: {
    ext: string;
    line: string;
    arrows: string;
    x: number;
    y: number;
    angle: number;
  };
  centres: string;
  /** the mark at rest that promises the reveal: the section line A–A, or the axis parts come apart along */
  cue: { line: string; arrows: string; letters: { x: number; y: number }[] };
};

type V = number[];
type Plane = { n: number[]; d: number };

/** how much later each part starts coming apart than the one before it */
const STAGGER = 0.2;
/** how much less the pointer turns it once it's apart, where a spread-out stack would swing about */
const APART_TURN = 0.3;
const EPS = 1e-6;

const f = (n: number) => (Math.round(n * 10) / 10).toString();
export const smooth = (t: number) => {
  const c = Math.min(1, Math.max(0, t));
  return c * c * (3 - 2 * c);
};

/** the view: the medium laid back by tilt and set on its slant by roll, then turned by yaw and tipped by pitch */
function matrix(view: Blueprint["view"], yaw: number, pitch: number): number[] {
  const mul = (A: number[], B: number[]) => {
    const out = Array<number>(9).fill(0);
    for (let r = 0; r < 3; r++)
      for (let c = 0; c < 3; c++)
        for (let k = 0; k < 3; k++)
          out[r * 3 + c] += A[r * 3 + k] * B[k * 3 + c];
    return out;
  };
  const X = (a: number) => [
    1,
    0,
    0,
    0,
    Math.cos(a),
    -Math.sin(a),
    0,
    Math.sin(a),
    Math.cos(a),
  ];
  const Y = (a: number) => [
    Math.cos(a),
    0,
    Math.sin(a),
    0,
    1,
    0,
    -Math.sin(a),
    0,
    Math.cos(a),
  ];
  const Z = (a: number) => [
    Math.cos(a),
    -Math.sin(a),
    0,
    Math.sin(a),
    Math.cos(a),
    0,
    0,
    0,
    1,
  ];
  return mul(
    X(view.pitch + pitch),
    mul(Y(view.yaw + yaw), mul(X(view.tilt), Z(view.roll))),
  );
}

/** how far each part has come apart, staggered so they leave one by one */
function liftsAt(bp: Blueprint, open: number): number[][] {
  const n = bp.parts.length;
  return bp.parts.map((p, i) => {
    const delay = n > 1 ? (STAGGER * i) / (n - 1) : 0;
    const e = smooth((open - delay) / (1 - STAGGER));
    return [p.lift[0] * e, p.lift[1] * e, p.lift[2] * e];
  });
}

const area = (pts: number[][]) => {
  let s = 0;
  for (let i = 0; i < pts.length; i++) {
    const [ax, ay] = pts[i];
    const [bx, by] = pts[(i + 1) % pts.length];
    s += ax * by - bx * ay;
  }
  return s / 2;
};

const pathOf = (pts: number[][], close: boolean) =>
  `M${pts.map(([x, y]) => `${f(x)} ${f(y)}`).join("L")}${close ? "Z" : ""}`;

const triples = (flat: number[]): V[] => {
  const out: V[] = [];
  for (let j = 0; j < flat.length; j += 3)
    out.push([flat[j], flat[j + 1], flat[j + 2]]);
  return out;
};

// ---------- cutting ----------

/** which side of a plane a point is: over 0 is the side being cut away */
const side = (p: V, pl: Plane) =>
  pl.n[0] * p[0] + pl.n[1] * p[1] + pl.n[2] * p[2] - pl.d;
const flip = (pl: Plane): Plane => ({ n: pl.n.map((v) => -v), d: -pl.d });
const lerp3 = (a: V, b: V, t: number): V => [
  a[0] + (b[0] - a[0]) * t,
  a[1] + (b[1] - a[1]) * t,
  a[2] + (b[2] - a[2]) * t,
];

/** a polygon trimmed to the part of it on the near side of a plane (Sutherland–Hodgman) */
function keep(poly: V[], pl: Plane): V[] {
  const out: V[] = [];
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i];
    const b = poly[(i + 1) % poly.length];
    const da = side(a, pl);
    const db = side(b, pl);
    if (da <= EPS) out.push(a);
    if ((da < -EPS && db > EPS) || (da > EPS && db < -EPS))
      out.push(lerp3(a, b, da / (da - db)));
  }
  return out;
}

/** the stretch of a segment, as [from, to] of its length, that's inside the region beyond both planes */
function within(a: V, b: V, planes: Plane[]): [number, number] | null {
  let [lo, hi] = [0, 1];
  for (const pl of planes) {
    const da = side(a, pl);
    const db = side(b, pl);
    if (da <= EPS && db <= EPS) return null;
    if (da > EPS && db > EPS) continue;
    const t = da / (da - db);
    if (da > EPS) hi = Math.min(hi, t);
    else lo = Math.max(lo, t);
  }
  return hi - lo > 1e-4 ? [lo, hi] : null;
}

/** a line, less whatever of it is cut away, as the pieces left */
function trim(line: V[], planes: Plane[], closed: boolean): V[][] {
  const pieces: V[][] = [];
  let run: V[] = [];
  const n = closed ? line.length : line.length - 1;
  for (let i = 0; i < n; i++) {
    const a = line[i];
    const b = line[(i + 1) % line.length];
    const gone = within(a, b, planes);
    if (!gone) {
      if (!run.length) run.push(a);
      run.push(b);
      continue;
    }
    const [lo, hi] = gone;
    if (lo > 1e-4) {
      if (!run.length) run.push(a);
      run.push(lerp3(a, b, lo));
    }
    if (run.length > 1) pieces.push(run);
    run = hi < 1 - 1e-4 ? [lerp3(a, b, hi), b] : [];
  }
  if (run.length > 1) pieces.push(run);
  return pieces;
}

type Cut = { p1: Plane; p2: Plane };

/**
 * A face against the cut: untouched (null), cut away entirely ("gone"), or
 * what's left of it — the pieces to fill, its own edges where they survive,
 * and the new edges where it meets the cut.
 */
function cutFace(
  P: V[],
  cut: Cut,
): null | "gone" | { pieces: V[][]; edges: V[][]; seams: V[][] } {
  const s1 = P.map((p) => side(p, cut.p1));
  const s2 = P.map((p) => side(p, cut.p2));
  if (Math.max(...s1) <= EPS || Math.max(...s2) <= EPS) return null;
  if (Math.min(...s1) >= -EPS && Math.min(...s2) >= -EPS) return "gone";
  const pieces = [keep(P, cut.p2), keep(keep(P, flip(cut.p2)), cut.p1)].filter(
    (pc) => pc.length >= 3,
  );
  const edges = trim(P, [cut.p1, cut.p2], true);
  // what's cut away of the face, and those of its edges that lie on a plane
  const gone = keep(keep(P, flip(cut.p1)), flip(cut.p2));
  const seams: V[][] = [];
  for (let i = 0; i < gone.length; i++) {
    const a = gone[i];
    const b = gone[(i + 1) % gone.length];
    for (const pl of [cut.p1, cut.p2]) {
      if (Math.abs(side(a, pl)) < 1e-5 && Math.abs(side(b, pl)) < 1e-5)
        seams.push([a, b]);
    }
  }
  return { pieces, edges, seams };
}

/** where a plane slices a closed convex solid: its cross-section, anticlockwise about the plane's normal */
function section(faces: V[][], pl: Plane): V[] | null {
  const pts: V[] = [];
  for (const F of faces) {
    for (let i = 0; i < F.length; i++) {
      const a = F[i];
      const b = F[(i + 1) % F.length];
      const da = side(a, pl);
      const db = side(b, pl);
      if (Math.abs(da) <= EPS) pts.push(a);
      else if ((da < 0 && db > EPS) || (da > 0 && db < -EPS))
        pts.push(lerp3(a, b, da / (da - db)));
    }
  }
  const seen = new Set<string>();
  const uniq = pts.filter((p) => {
    const key = p.map((v) => Math.round(v * 1e4)).join(",");
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
  if (uniq.length < 3) return null;
  const c = [0, 1, 2].map(
    (k) => uniq.reduce((s, p) => s + p[k], 0) / uniq.length,
  );
  // a basis in the plane: u across it, w = n × u
  const n = pl.n;
  const u = Math.abs(n[0]) < 0.9 ? [0, n[2], -n[1]] : [-n[2], 0, n[0]];
  const ul = Math.hypot(...u);
  const uu = u.map((v) => v / ul);
  const w = [
    n[1] * uu[2] - n[2] * uu[1],
    n[2] * uu[0] - n[0] * uu[2],
    n[0] * uu[1] - n[1] * uu[0],
  ];
  const angle = (p: V) => {
    const q = [p[0] - c[0], p[1] - c[1], p[2] - c[2]];
    return Math.atan2(
      q[0] * w[0] + q[1] * w[1] + q[2] * w[2],
      q[0] * uu[0] + q[1] * uu[1] + q[2] * uu[2],
    );
  };
  return uniq.sort((p, q) => angle(p) - angle(q));
}

/** the solids, each as its outer faces, its cavity's if it's hollow, how its cut is hatched and the part it is: worked out once per drawing */
type Solid = { outer: V[][]; inner: V[][]; hatch: 0 | 1 | 2; part: number };
const solidsOf = new WeakMap<Blueprint, Map<number, Solid>>();
function solids(bp: Blueprint) {
  let found = solidsOf.get(bp);
  if (found) return found;
  found = new Map();
  for (const it of bp.items) {
    if (it.s == null || !it.p) continue;
    const entry = found.get(it.s) ?? {
      outer: [],
      inner: [],
      hatch: it.ch ?? 0,
      part: it.part ?? -1,
    };
    (it.v ? entry.inner : entry.outer).push(triples(it.p));
    found.set(it.s, entry);
  }
  solidsOf.set(bp, found);
  return found;
}

/** the two planes, part of the way across */
function planes(r: Extract<Reveal, { kind: "cut" }>, cut: number): Cut {
  return {
    p1: { n: r.n1, d: r.d1 },
    p2: { n: r.n2, d: r.from + (r.to - r.from) * smooth(cut) },
  };
}

// ---------- fitting ----------

type Fits = { closed: Fit; opened: Fit; cut: Fit };

/**
 * Where the drawing sits in the box: fitted to it whole, pulled apart, and
 * cut open, so it can ease from one to another as it opens. Apart and cut it
 * goes in `apart`, if that's given: narrower, to leave the sides for the
 * parts' names.
 */
export function fitFor(
  bp: Blueprint,
  whole: [number, number, number, number],
  apart = whole,
): Fits {
  const fitOpen = (
    open: number,
    box: [number, number, number, number],
  ): Fit => {
    const M = matrix(bp.view, 0, 0);
    const lifts = liftsAt(bp, open);
    const pts: number[][] = [];
    const walk = (items: Item[], off: number[]) => {
      for (const it of items) {
        if (it.i && open < 0.03) continue;
        const o = it.part != null ? lifts[it.part] : off;
        for (const p of triples(it.p ?? it.m ?? []))
          pts.push([p[0] + o[0], p[1] + o[1], p[2] + o[2]]);
        if (it.k) walk(it.k, o);
      }
    };
    walk(bp.items, [0, 0, 0]);
    // the middle of the model's own box, and how far the drawing reaches from it either way
    const centre = [0, 1, 2].map((k) => {
      const v = pts.map((p) => p[k]);
      return (Math.min(...v) + Math.max(...v)) / 2;
    });
    const Xc = M[0] * centre[0] + M[1] * centre[1] + M[2] * centre[2];
    const Yc = M[3] * centre[0] + M[4] * centre[1] + M[5] * centre[2];
    let [rx, ry] = [0, 0];
    for (const [x, y, z] of pts) {
      rx = Math.max(rx, Math.abs(M[0] * x + M[1] * y + M[2] * z - Xc));
      ry = Math.max(ry, Math.abs(M[3] * x + M[4] * y + M[5] * z - Yc));
    }
    return {
      s: Math.min((box[2] - box[0]) / 2 / rx, (box[3] - box[1]) / 2 / ry),
      cx: (box[0] + box[2]) / 2,
      cy: (box[1] + box[3]) / 2,
      centre,
    };
  };
  return {
    closed: fitOpen(0, whole),
    opened: fitOpen(1, apart),
    cut: fitOpen(0, apart),
  };
}

/** the fit part of the way open, or cut */
export function fitAt(fits: Fits, open: number, cut = 0): Fit {
  // the reframing waits until it's well open, so a peek (two thirds of the
  // way at most) shows the inside without the drawing shrinking to make room
  // for names it isn't going to show
  const mix = (a: Fit, b: Fit, t: number): Fit => {
    const e = smooth((t - 0.4) / 0.6);
    const m = (p: number, q: number) => p + (q - p) * e;
    return {
      s: m(a.s, b.s),
      cx: m(a.cx, b.cx),
      cy: m(a.cy, b.cy),
      centre: a.centre.map((v, k) => m(v, b.centre[k])),
    };
  };
  return mix(mix(fits.closed, fits.cut, cut), fits.opened, open);
}

// ---------- drawing ----------

/** one frame of the drawing */
export function draw(bp: Blueprint, pose: Pose, fit: Fit): Frame {
  const turn = 1 - APART_TURN * smooth(pose.open);
  const M = matrix(bp.view, pose.yaw * turn, pose.pitch * turn);
  const lifts = liftsAt(bp, pose.open);
  const cut =
    bp.reveal.kind === "cut" && pose.cut > 0.001
      ? planes(bp.reveal, pose.cut)
      : null;
  const opened = pose.open > 0.03 || pose.cut > 0.02;
  // the model's middle stays put on the canvas, whichever way it's turned
  const [mx, my, mz] = fit.centre;
  const ox = fit.cx - (M[0] * mx + M[1] * my + M[2] * mz) * fit.s;
  const oy = fit.cy + (M[3] * mx + M[4] * my + M[5] * mz) * fit.s;
  const toCanvas = (p: V, o: V = [0, 0, 0]): number[] => {
    const [x, y, z] = [p[0] + o[0], p[1] + o[1], p[2] + o[2]];
    return [
      ox + (M[0] * x + M[1] * y + M[2] * z) * fit.s,
      oy - (M[3] * x + M[4] * y + M[5] * z) * fit.s,
      M[6] * x + M[7] * y + M[8] * z,
    ];
  };
  const project = (pts: V[], o?: V) => pts.map((p) => toCanvas(p, o));
  const nearOf = (o: V) => M[6] * o[0] + M[7] * o[1] + M[8] * o[2];

  const ops: Op[] = [];
  const hidden: string[] = [];
  // where each part's name hangs from. Apart, the first face drawn of it;
  // cut, whatever of it shows most through the cut — its hatched cross-
  // section, or the stretch of a face that's in the cut — so a name never
  // points at something still hidden in the shell
  const anchored = new Map<number, { x: number; y: number; seen: number }>();
  const offer = (part: number, pts: number[][], seen: number) => {
    if (part < 0 || pts.length < 3) return;
    const had = anchored.get(part);
    if (had && (!cut || had.seen >= seen)) return;
    anchored.set(part, {
      x: pts.reduce((s, p) => s + p[0], 0) / pts.length,
      y: pts.reduce((s, p) => s + p[1], 0) / pts.length,
      seen,
    });
  };

  /** one face (and what sits on it) into ops */
  const emitFace = (
    it: Item,
    o: V,
    part: number,
    rest: V[],
    whole: number[][],
  ) => {
    let pieces = [rest];
    let edges: V[][] | null = null;
    let seams: V[][] = [];
    if (cut) {
      const r = cutFace(rest, cut);
      if (r === "gone") return;
      if (r) ({ pieces, edges, seams } = r);
    }
    let d = pieces.map((pc) => pathOf(project(pc, o), true)).join("");
    if (it.c) d += pathOf(project(triples(it.c), o), true);
    ops.push({
      kind: "face",
      d,
      line: edges ? 0 : it.l,
      hatch: it.h ? 1 : 0,
      part,
    });
    if (edges && it.l)
      ops.push({
        kind: "edge",
        d: edges.map((e) => pathOf(project(e, o), false)).join(""),
        line: it.l,
        hatch: 0,
        part,
      });
    if (seams.length)
      ops.push({
        kind: "edge",
        d: seams.map((e) => pathOf(project(e, o), false)).join(""),
        line: 3,
        hatch: 0,
        part,
      });
    if (it.part != null) {
      if (!cut) offer(it.part, whole, 0);
      else if (it.i) {
        const seen = project(keep(rest, flip(cut.p2)), o);
        offer(it.part, seen, Math.abs(area(seen)));
      }
    }
    if (it.k) order(it.k, o, part, false);
  };

  // Cut open, depth alone can't be trusted: a cavity's back wall is one huge
  // face just behind a thin disk, and their middles can sort either way. But a
  // section has an order of its own, so it's drawn in layers — the cavity's
  // walls (always behind what's inside), then what's inside and its cut
  // faces, then the shell's outside and its cut frame (always in front of
  // what's inside) — and by depth within each.
  const layerOf = (it: Item) => (!cut ? 0 : it.v ? 0 : it.i ? 1 : 2);
  type Shown = { near: number; idx: number; layer: number; emit: () => void };
  /** a list of items, culled, sorted (or kept in order) and emitted */
  const order = (
    items: Item[],
    off: V,
    parentPart: number,
    sorted: boolean,
    extra: Shown[] = [],
  ) => {
    const shown: Shown[] = [...extra];
    items.forEach((it, idx) => {
      if (it.i && !opened) return;
      const o = it.part != null ? lifts[it.part] : off;
      const part = it.part ?? parentPart;
      if (it.m) {
        const line = triples(it.m);
        shown.push({
          near: sorted ? Number.POSITIVE_INFINITY : nearOf(o),
          idx,
          layer: sorted ? layerOf(it) : 0,
          emit: () => {
            const pieces = cut ? trim(line, [cut.p1, cut.p2], false) : [line];
            const d = pieces
              .filter((pc) => pc.length > 1)
              .map((pc) => pathOf(project(pc, o), false))
              .join("");
            if (d) ops.push({ kind: "mark", d, line: it.l, hatch: 0, part });
          },
        });
        return;
      }
      const rest = triples(it.p ?? []);
      const whole = project(rest, o);
      if (!it.a && area(whole) >= 0) {
        // turned away: y runs down on the canvas, so a face towards the eye winds clockwise there
        if (!it.i && !cut) hidden.push(pathOf(whole, true));
        return;
      }
      const near = sorted
        ? whole.reduce((s, p) => s + p[2], 0) / Math.max(1, whole.length)
        : nearOf(o);
      shown.push({
        near,
        idx,
        layer: sorted ? layerOf(it) : 0,
        emit: () => emitFace(it, o, part, rest, whole),
      });
    });
    // ties (caps in one plane, say) go in the order they were written
    shown.sort(
      (a, b) =>
        a.layer - b.layer ||
        Math.round((a.near - b.near) * 1e4) ||
        a.idx - b.idx,
    );
    for (const s of shown) s.emit();
  };

  // the caps on the cut: worked out first, so they can be sorted in with the
  // rest. Which solids does the cut reach? Any with a face it trims.
  const caps: Shown[] = [];
  if (cut) {
    const all = solids(bp);
    all.forEach(({ outer, inner, hatch, part }, s) => {
      const reached = outer.some((F) => {
        const r = cutFace(F, cut);
        return r !== null;
      });
      if (!reached) return;
      for (const [pl, other] of [
        [cut.p1, cut.p2],
        [cut.p2, cut.p1],
      ] as const) {
        const sec = section(outer, pl);
        if (!sec) continue;
        // the cut face only exists where the other plane has taken material away
        const capPts = keep(sec, flip(other));
        if (capPts.length < 3) continue;
        const whole = project(capPts);
        if (area(whole) >= 0) continue;
        if (!inner.length) offer(part, whole, Math.abs(area(whole)));
        let d = pathOf(whole, true);
        const hole = inner.length ? section(inner, pl) : null;
        if (hole) {
          const holePts = keep(hole, flip(other));
          if (holePts.length >= 3) d += pathOf(project(holePts), true);
        }
        caps.push({
          near: whole.reduce((t, p) => t + p[2], 0) / whole.length,
          idx: 10000 + s,
          // a shell's cut frame goes with the shell, in front; anything else's with what's inside
          layer: inner.length ? 2 : 1,
          emit: () => ops.push({ kind: "cap", d, line: 0, hatch, part: -1 }),
        });
      }
    });
  }
  order(bp.items, [0, 0, 0], -1, true, caps);

  // the dimension: extension lines off the two ends, the line between, its
  // arrowheads, and its figure, running along it the right way up on the side
  // away from the object
  const { a, b, off } = bp.dim;
  const at = (p: number[], k: number) =>
    toCanvas([p[0] + off[0] * k, p[1] + off[1] * k, p[2] + off[2] * k]);
  const [a0, a1, b0, b1, aL, bL] = [
    at(a, 0.15),
    at(a, 1.15),
    at(b, 0.15),
    at(b, 1.15),
    at(a, 1),
    at(b, 1),
  ];
  const len = Math.hypot(bL[0] - aL[0], bL[1] - aL[1]) || 1;
  const [ux, uy] = [(bL[0] - aL[0]) / len, (bL[1] - aL[1]) / len];
  const head = (p: number[], dx: number, dy: number) => {
    const [bx, by] = [p[0] + dx * 4, p[1] + dy * 4];
    return `M${f(p[0])} ${f(p[1])}L${f(bx - dy * 1.5)} ${f(by + dx * 1.5)}L${f(bx + dy * 1.5)} ${f(by - dx * 1.5)}Z`;
  };
  const sideOut = Math.sign((a1[0] - aL[0]) * -uy + (a1[1] - aL[1]) * ux) || 1;
  let angle = (Math.atan2(uy, ux) * 180) / Math.PI;
  if (angle > 90) angle -= 180;
  if (angle < -90) angle += 180;
  const dim = {
    ext: `M${f(a0[0])} ${f(a0[1])}L${f(a1[0])} ${f(a1[1])}M${f(b0[0])} ${f(b0[1])}L${f(b1[0])} ${f(b1[1])}`,
    line: `M${f(aL[0])} ${f(aL[1])}L${f(bL[0])} ${f(bL[1])}`,
    arrows: head(aL, ux, uy) + head(bL, -ux, -uy),
    x: (aL[0] + bL[0]) / 2 - uy * sideOut * 4.5,
    y: (aL[1] + bL[1]) / 2 + ux * sideOut * 4.5,
    angle,
  };

  const centres = bp.centres
    .map(([x, y, z, r]) => {
      const [p, q, s, t] = [
        toCanvas([x - r, y, z]),
        toCanvas([x + r, y, z]),
        toCanvas([x, y - r, z]),
        toCanvas([x, y + r, z]),
      ];
      return `M${f(p[0])} ${f(p[1])}L${f(q[0])} ${f(q[1])}M${f(s[0])} ${f(s[1])}L${f(t[0])} ${f(t[1])}`;
    })
    .join("");

  // the cue: the section line, with an arrow off each end pointing the way
  // the section is looked at and an A by each; or the axis, an arrow at its end
  let cue: Frame["cue"];
  if (bp.reveal.kind === "cut") {
    const [p, q] = bp.reveal.line.map((v) => toCanvas(v));
    const n2 = bp.reveal.n2;
    const tip = (v: number[]) =>
      toCanvas([v[0] - n2[0] * 0.2, v[1] - n2[1] * 0.2, v[2] - n2[2] * 0.2]);
    const [pt, qt] = bp.reveal.line.map(tip);
    const arrow = (from: number[], to: number[]) => {
      const l = Math.hypot(to[0] - from[0], to[1] - from[1]) || 1;
      return `M${f(from[0])} ${f(from[1])}L${f(to[0])} ${f(to[1])}${head(to, -(to[0] - from[0]) / l, -(to[1] - from[1]) / l)}`;
    };
    const past = (from: number[], to: number[]) => {
      const l = Math.hypot(to[0] - from[0], to[1] - from[1]) || 1;
      return {
        x: to[0] + ((to[0] - from[0]) / l) * 5,
        y: to[1] + ((to[1] - from[1]) / l) * 5 + 2.5,
      };
    };
    cue = {
      line: `M${f(p[0])} ${f(p[1])}L${f(q[0])} ${f(q[1])}`,
      arrows: arrow(p, pt) + arrow(q, qt),
      letters: [past(p, pt), past(q, qt)],
    };
  } else {
    const [p, q] = bp.reveal.axis.map((v) => toCanvas(v));
    const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
    cue = {
      line: `M${f(p[0])} ${f(p[1])}L${f(q[0])} ${f(q[1])}`,
      arrows: head(q, -(q[0] - p[0]) / l, -(q[1] - p[1]) / l),
      letters: [],
    };
  }

  return {
    ops,
    hidden,
    anchors: [...anchored]
      .map(([part, p]) => ({ part, x: p.x, y: p.y }))
      .sort((x, y) => x.part - y.part),
    dim,
    centres,
    cue,
  };
}

/** a part's place among the names: which side it goes, and where in that side's column */
export type Side = { left: boolean; order: number };

const sidesOf = new WeakMap<
  Blueprint,
  Partial<Record<"cut" | "open", Map<number, Side>>>
>();
/**
 * Which side each part's name goes, and in what order down it: settled once,
 * from the drawing square on and all the way open (or cut), so turning it
 * moves the names along their columns but never swaps them over.
 */
export function sidesFor(
  bp: Blueprint,
  mode: "cut" | "open",
): Map<number, Side> {
  const known = sidesOf.get(bp) ?? {};
  const had = known[mode];
  if (had) return had;
  const box: [number, number, number, number] = [0, 0, 200, 200];
  const pose = {
    yaw: 0,
    pitch: 0,
    open: mode === "open" ? 1 : 0,
    cut: mode === "cut" ? 1 : 0,
  };
  const frame = draw(bp, pose, fitAt(fitFor(bp, box), pose.open, pose.cut));
  const sides = new Map<number, Side>();
  for (const a of frame.anchors)
    sides.set(a.part, { left: a.x < 100, order: a.y });
  known[mode] = sides;
  sidesOf.set(bp, known);
  return sides;
}

/**
 * The parts' names, once it's apart or cut: each in a column down its side
 * (from `sides`, so it stays put as the drawing turns), lined up with its part
 * as near as the others allow (no closer than a name and a half to the one
 * above or below), with a leader from the part to the near end of its name.
 * Names only ever stack in their own column, so they can't overlap each other
 * or anything else.
 */
export function callouts(
  frame: Frame,
  names: string[],
  {
    size = 6,
    top = 12,
    bottom = 182,
    edge = 5,
    sides,
  }: {
    size?: number;
    top?: number;
    bottom?: number;
    edge?: number;
    sides?: Map<number, Side>;
  } = {},
) {
  // a name and a half apart, so they never touch whatever size they're set
  const gap = size * 1.45;
  const wide = (name: string) => name.length * size * 0.6;
  const out: {
    part: number;
    name: string;
    /** where the name sits, and which end of it is there */
    x: number;
    y: number;
    end: "start" | "end";
    /** the point on the part its leader starts from */
    ax: number;
    ay: number;
    leader: string;
  }[] = [];
  const sideOf = (a: { part: number; x: number; y: number }) =>
    sides?.get(a.part) ?? { left: a.x < 100, order: a.y };
  for (const left of [true, false]) {
    const col = frame.anchors
      .filter((a) => sideOf(a).left === left && names[a.part])
      .sort((a, b) => sideOf(a).order - sideOf(b).order)
      .map((a) => ({ ...a, at: Math.min(bottom, Math.max(top, a.y)) }));
    // down the column pushing each clear of the one above, then back up
    // pushing each clear of the one below, so it fits between top and bottom
    for (let i = 1; i < col.length; i++)
      col[i].at = Math.max(col[i].at, col[i - 1].at + gap);
    for (let i = col.length - 1; i >= 0; i--) {
      col[i].at = Math.min(
        col[i].at,
        i === col.length - 1 ? bottom : col[i + 1].at - gap,
      );
      col[i].at = Math.max(col[i].at, top);
    }
    for (const a of col) {
      const name = names[a.part].toUpperCase();
      const x = left ? edge : 200 - edge;
      const near = left ? x + wide(name) + 2 : x - wide(name) - 2;
      out.push({
        part: a.part,
        name,
        x,
        y: a.at,
        end: left ? "start" : "end",
        ax: a.x,
        ay: a.y,
        leader: `M${f(a.x)} ${f(a.y)}L${f(near)} ${f(a.at - size * 0.35)}`,
      });
    }
  }
  return out;
}
