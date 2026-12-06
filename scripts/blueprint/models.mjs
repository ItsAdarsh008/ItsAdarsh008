// The five storage media as flat-faced models, for the drawings made of
// lines: the pencil, the ASCII and the blueprint in the deck lab. The same
// shapes as the solids (solids.mjs), but as polygons, so each hand can draw
// their outlines and shade inside them.
//
// A model is a list of faces. Each face is a flat polygon in the object's own
// units (x right, y up, z towards you, about -1 to 1 across), wound
// anticlockwise as seen from outside, so a face turned away from the eye
// comes out clockwise on screen and is left out. Faces are drawn back to
// front; anything sitting on a face (a label, a window, a raised part) is
// one of its `kids`, drawn straight after it, so it's never lost behind it.
// A face says how dark it is with `tone`, 0 paper to 1 black, either a
// number or a function of the point on it, and how heavily it's outlined
// with `line`: bold, ink, soft, faint or none. `part` names the piece it
// belongs to (the label, a hub), for the blueprint's exploded view; what
// sits on a face moves with it.
//
// Every model takes t, 0 to 1 round a loop, for the drawings that move.

const { abs, min, max, hypot, sin, cos, atan2, sqrt, PI } = Math;
const TAU = 2 * PI;

// ---------- building faces ----------

const face = (pts, opts = {}) => ({ pts, tone: 0, line: "ink", kids: [], ...opts });

/** a flat outline in the z = z0 plane, facing out along +z (or -z, if back) */
const flat = (pts2, z, opts = {}, back = false) =>
  face((back ? [...pts2].reverse() : pts2).map(([x, y]) => [x, y, z]), opts);

/** a rectangle's corners, anticlockwise */
const rectPts = (cx, cy, hx, hy) => [
  [cx - hx, cy - hy],
  [cx + hx, cy - hy],
  [cx + hx, cy + hy],
  [cx - hx, cy + hy],
];
/** a circle's points, anticlockwise */
const circlePts = (cx, cy, r, n = 40) => Array.from({ length: n }, (_, i) => [cx + r * cos((TAU * i) / n), cy + r * sin((TAU * i) / n)]);
/** a rounded rectangle's points, anticlockwise */
const roundPts = (cx, cy, hx, hy, r, n = 5) => {
  const out = [];
  for (const [qx, qy, a0] of [
    [hx - r, -(hy - r), -PI / 2],
    [hx - r, hy - r, 0],
    [-(hx - r), hy - r, PI / 2],
    [-(hx - r), -(hy - r), PI],
  ]) {
    for (let i = 0; i <= n; i++) {
      const a = a0 + (PI / 2) * (i / n);
      out.push([cx + qx + r * cos(a), cy + qy + r * sin(a)]);
    }
  }
  return out;
};

/**
 * A flat outline pushed out between z0 and z1: its front, its back and a wall
 * along every edge. `front`, `back` and `walls` are the options for each;
 * walls: false leaves them off (for a part whose sides are hidden anyway).
 */
function prism(pts2, z0, z1, { front = {}, back = {}, walls = {}, kids = [] } = {}) {
  const faces = [flat(pts2, z1, { ...front, kids }), flat(pts2, z0, back, true)];
  if (walls !== false) {
    for (let i = 0; i < pts2.length; i++) {
      const [ax, ay] = pts2[i];
      const [bx, by] = pts2[(i + 1) % pts2.length];
      faces.push(
        face(
          [
            [ax, ay, z0],
            [bx, by, z0],
            [bx, by, z1],
            [ax, ay, z1],
          ],
          walls,
        ),
      );
    }
  }
  return faces;
}

/** a box centred at (cx, cy, cz), its faces' options by side: front, back, top, bottom, left, right */
function box(cx, cy, cz, hx, hy, hz, opts = {}, skip = []) {
  const x0 = cx - hx;
  const x1 = cx + hx;
  const y0 = cy - hy;
  const y1 = cy + hy;
  const z0 = cz - hz;
  const z1 = cz + hz;
  const sides = {
    front: [
      [x0, y0, z1],
      [x1, y0, z1],
      [x1, y1, z1],
      [x0, y1, z1],
    ],
    back: [
      [x1, y0, z0],
      [x0, y0, z0],
      [x0, y1, z0],
      [x1, y1, z0],
    ],
    right: [
      [x1, y0, z1],
      [x1, y0, z0],
      [x1, y1, z0],
      [x1, y1, z1],
    ],
    left: [
      [x0, y0, z0],
      [x0, y0, z1],
      [x0, y1, z1],
      [x0, y1, z0],
    ],
    top: [
      [x0, y1, z1],
      [x1, y1, z1],
      [x1, y1, z0],
      [x0, y1, z0],
    ],
    bottom: [
      [x0, y0, z0],
      [x1, y0, z0],
      [x1, y0, z1],
      [x0, y0, z1],
    ],
  };
  return Object.entries(sides)
    .filter(([side]) => !skip.includes(side))
    .map(([side, pts]) => face(pts, { side, ...(opts[side] ?? opts.rest ?? {}) }));
}

/** a line drawn on a face, as [x, y] points at depth z */
const mark = (pts2, z, line = "faint") => ({ mark: pts2.map(([x, y]) => [x, y, z]), line });

// ---------- the five media ----------

function cassette(t = 0) {
  const T = 0.12;
  const hubY = 0.08;
  const front = [
    // the label, its band and the line to write the title on
    flat(rectPts(0, 0.16, 0.86, 0.4), T, {
      part: "label",
      tone: (p) => (p[1] > 0.4 && p[1] < 0.47 ? 0.45 : 0),
      line: "soft",
      kids: [mark([[-0.78, -0.15], [0.78, -0.15]], T)],
    }),
    // the window onto the tape, and the hubs in their holes
    flat(roundPts(0, hubY, 0.2, 0.11, 0.04), T, { part: "window", tone: 0.82, kids: [mark([[-0.2, hubY - 0.02], [0.2, hubY - 0.05]], T, "soft")] }),
    ...[-0.43, 0.43].flatMap((hx) => {
      const turn = (TAU / 6) * t * (hx < 0 ? 1 : 1.6);
      return [
        flat(circlePts(hx, hubY, 0.175), T, { tone: 0.75 }),
        flat(circlePts(hx, hubY, 0.125, 30), T, {
          part: "hub",
          tone: 0,
          kids: [
            flat(circlePts(hx, hubY, 0.055, 18), T, { tone: 0.9, line: "soft" }),
            ...Array.from({ length: 6 }, (_, k) => {
              const a = turn + (TAU * k) / 6;
              return mark(
                [
                  [hx + 0.055 * cos(a), hubY + 0.055 * sin(a)],
                  [hx + 0.11 * cos(a), hubY + 0.11 * sin(a)],
                ],
                T,
                "soft",
              );
            }),
          ],
        }),
      ];
    }),
    // the raised guard along the bottom, with its holes
    ...prism(
      [
        [-0.74, -0.635],
        [0.74, -0.635],
        [0.56, -0.34],
        [-0.56, -0.34],
      ],
      T,
      T + 0.03,
      {
        front: { tone: 0.3, part: "guard" },
        back: { part: "guard" },
        walls: { tone: 0.55, line: "soft", part: "guard" },
        kids: [
          ...[-0.44, 0.44].map((x) => flat(circlePts(x, -0.5, 0.045, 14), T + 0.03, { tone: 0.95, line: "soft" })),
          ...[-0.16, 0.16].map((x) => flat(rectPts(x, -0.5, 0.045, 0.045), T + 0.03, { tone: 0.95, line: "soft" })),
        ],
      },
    ),
    // the screws in its corners
    ...[
      [-0.9, -0.53],
      [0.9, -0.53],
      [-0.9, 0.53],
      [0.9, 0.53],
    ].map(([x, y]) => flat(circlePts(x, y, 0.035, 10), T, { tone: 0.5, line: "soft", part: "screw" })),
  ];
  return box(0, 0, 0, 1, 0.635, T, {
    front: { tone: 0.35, line: "bold", kids: front },
    top: { tone: 0.15, line: "bold" },
    rest: { tone: 0.6, line: "bold" },
  });
}

function floppy(t = 0) {
  const T = 0.06;
  // the shutter slides across and back as it plays
  const open = 0.22 * (0.5 - 0.5 * cos(TAU * t));
  const outline = [
    [-0.957, -1],
    [0.957, -1],
    [0.957, 0.883],
    [0.84, 1],
    [-0.957, 1],
  ];
  const lines = [-0.22, -0.42, -0.62, -0.82].map((y) => mark([[-0.66, y], [0.66, y]], T));
  const brushed = Array.from({ length: 7 }, (_, i) => -0.3 + i * 0.1)
    .filter((x) => abs(x - 0.1) > 0.12)
    .map((x) =>
      mark(
        [
          [x + 0.02 - open, 0.4],
          [x + 0.02 - open, 0.98],
        ],
        T,
      ),
    );
  return prism(outline, -T, T, {
    front: { tone: 0.45, line: "bold" },
    back: { tone: 0.45, line: "bold" },
    walls: { tone: 0.7, line: "bold" },
    kids: [
      flat(rectPts(-0.06, 0.7, 0.66, 0.3), T, { tone: 0.55, line: "faint" }),
      // the disk behind the window, then the shutter over it
      flat(rectPts(0.12, 0.72, 0.1, 0.2), T, { tone: 0.92 }),
      flat(rectPts(0.02 - open, 0.69, 0.4, 0.31), T, {
        part: "shutter",
        tone: 0.08,
        kids: [flat(rectPts(0.12 - open, 0.72, 0.1, 0.2), T, { tone: 0.92 }), ...brushed],
      }),
      flat(rectPts(0, -0.5, 0.76, 0.48), T, { tone: 0, kids: lines, part: "label" }),
      ...[-0.83, 0.83].map((x) => flat(rectPts(x, -0.87, 0.055, 0.055), T, { tone: 1, line: "soft" })),
    ],
  });
}

function cd(t = 0) {
  const T = 0.022;
  // the two wedges of shine: where the grooves run across the light
  const at = 2.25 + PI * t;
  const shine = (p) => {
    const r = hypot(p[0], p[1]);
    if (r < 0.3) return r < 0.2 && r > 0.175 ? 0.1 : 0.3;
    if (r < 0.325) return 0.05;
    let a = (atan2(p[1], p[0]) - at) % PI;
    if (a < 0) a += PI;
    const off = min(a, PI - a);
    const lit = off < 0.16 ? 0 : off < 0.36 ? 0.35 : 0.72;
    return r > 0.78 ? lit * 0.85 : lit;
  };
  return [
    // the far side shows as a sliver round the near one: its thickness
    flat(circlePts(0, 0, 1, 64), -T, { tone: 0.6, line: "soft", always: true }),
    flat(circlePts(0, 0, 1, 64), T, {
      tone: shine,
      line: "bold",
      always: true,
      kids: [
        mark(circlePts(0, 0, 0.325, 40).concat([[0.325, 0]]), T, "soft"),
        mark(circlePts(0, 0, 0.2, 32).concat([[0.2, 0]]), T, "soft"),
        mark(circlePts(0, 0, 0.78, 56).concat([[0.78, 0]]), T, "faint"),
        flat(circlePts(0, 0, 0.11, 24), T, { tone: 0, line: "ink", hole: true }),
      ],
    }),
  ];
}

function usb(t = 0) {
  const B = { x: 0.22, hx: 0.54, hy: 0.25, hz: 0.11 };
  const C = { x: B.x - B.hx - 0.19, hx: 0.21, hy: 0.17, hz: 0.065 };
  const tip = C.x - C.hx;
  const lit = sin(TAU * t * 2) > 0;
  const body = box(B.x, 0, 0, B.hx, B.hy, B.hz, {
    front: {
      tone: 0.5,
      line: "bold",
      kids: [
        flat(roundPts(B.x - 0.04, 0, 0.3, 0.14, 0.05), B.hz, { tone: 0, line: "ink", part: "label" }),
        flat(circlePts(B.x - B.hx + 0.1, 0, 0.035, 12), B.hz, { tone: lit ? 0 : 0.6, line: "soft", part: "led" }),
        flat(circlePts(B.x + B.hx - 0.12, 0, 0.055, 14), B.hz, { tone: 1, line: "soft" }),
      ],
    },
    top: { tone: 0.25, line: "bold" },
    rest: { tone: 0.72, line: "bold" },
  });
  const plug = box(
    C.x,
    0,
    0,
    C.hx,
    C.hy,
    C.hz,
    {
      front: {
        part: "plug",
        tone: 0.1,
        line: "bold",
        kids: [-0.078, 0.078].map((y) => flat(rectPts(tip + 0.11, y, 0.05, 0.042), C.hz, { tone: 1, line: "soft" })),
      },
      left: {
        part: "plug",
        tone: 0.95,
        line: "bold",
        kids: [face(
          [
            [tip, -0.015 - 0.022, C.hy - 0.03],
            [tip, -0.015 - 0.022, -(C.hy - 0.03)],
            [tip, -0.015 + 0.022, -(C.hy - 0.03)],
            [tip, -0.015 + 0.022, C.hy - 0.03],
          ].map(([x, z, y]) => [x, y, z]),
          { tone: 0, line: "soft" },
        )],
      },
      top: { tone: 0.2, line: "bold", part: "plug" },
      rest: { tone: 0.45, line: "bold", part: "plug" },
    },
    ["right"],
  );
  return [...body, ...plug];
}

/** the cloud's outline: its puffs, flat along the bottom, as a polygon */
const PUFFS = [
  [-0.62, -0.22, 0.36],
  [-0.08, 0.14, 0.54],
  [0.52, -0.04, 0.42],
  [-0.3, -0.3, 0.36],
  [0.16, -0.3, 0.36],
  [0.74, -0.32, 0.3],
];
const inCloud = (x, y) => y > -0.6 && PUFFS.some(([px, py, r]) => hypot(x - px, y - py) < r);
const CLOUD = (() => {
  const c = [0.05, -0.1];
  return Array.from({ length: 96 }, (_, i) => {
    const a = (TAU * i) / 96;
    // the farthest point along this direction that's still cloud
    let r = 0;
    for (let s = 0; s < 1.6; s += 0.004) if (inCloud(c[0] + s * cos(a), c[1] + s * sin(a))) r = s;
    return [c[0] + r * cos(a), c[1] + r * sin(a)];
  });
})();

function cloud(t = 0) {
  const lift = 0.05 * sin(TAU * t);
  const arrow = [
    [-0.035, -0.4],
    [0.115, -0.4],
    [0.115, -0.02],
    [0.31, -0.02],
    [0.04, 0.3],
    [-0.23, -0.02],
    [-0.035, -0.02],
  ].map(([x, y]) => [x, y + lift]);
  // where a puff in front meets the one behind it: the creases
  const crease = (cx, cy, r, a0, a1) =>
    Array.from({ length: 16 }, (_, i) => a0 + ((a1 - a0) * i) / 15)
      .map((a) => [cx + r * cos(a), cy + r * sin(a)])
      .filter(([x, y]) => inCloud(x, y - 0.03) && inCloud(x + 0.03, y));
  const Z = 0.3;
  const shade = (p) => 0.08 + 0.4 * max(0, min(1, (-0.15 - p[1]) / 0.45)) + 0.2 * max(0, min(1, (p[0] - 0.55) / 0.4));
  return [
    flat(CLOUD, Z, {
      part: "cloud",
      tone: shade,
      line: "bold",
      always: true,
      kids: [
        mark(crease(-0.62, -0.22, 0.36, 0.2, 1.2), Z, "soft"),
        mark(crease(0.52, -0.04, 0.42, 1.7, 2.9), Z, "soft"),
        flat(arrow, Z, { tone: 0.85, line: "ink" }),
      ],
    }),
  ];
}

export const MODELS = { cassette, floppy, cd, usb, cloud };

/** the pieces models are built from, for a hand that adds parts of its own */
export { box, circlePts, face, flat, mark, prism, rectPts, roundPts };

// ---------- looking at them ----------

const mulV = (M, v) => [
  M[0][0] * v[0] + M[0][1] * v[1] + M[0][2] * v[2],
  M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2],
  M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2],
];
const mulM = (A, B) => A.map((row) => [0, 1, 2].map((j) => row[0] * B[0][j] + row[1] * B[1][j] + row[2] * B[2][j]));
const Rx = (a) => [
  [1, 0, 0],
  [0, cos(a), -sin(a)],
  [0, sin(a), cos(a)],
];
const Ry = (a) => [
  [cos(a), 0, sin(a)],
  [0, 1, 0],
  [-sin(a), 0, cos(a)],
];
const Rz = (a) => [
  [cos(a), -sin(a), 0],
  [sin(a), cos(a), 0],
  [0, 0, 1],
];
/** the inverse of a 3 by 3 */
function invert(M) {
  const [[a, b, c], [d, e, f], [g, h, i]] = M;
  const A = e * i - f * h;
  const B = -(d * i - f * g);
  const C = d * h - e * g;
  const det = a * A + b * B + c * C;
  return [
    [A / det, -(b * i - c * h) / det, (b * f - c * e) / det],
    [B / det, (a * i - c * g) / det, -(a * f - c * d) / det],
    [C / det, -(a * h - b * g) / det, (a * e - b * d) / det],
  ];
}

/**
 * Ways of looking. Each turns a point into [X, Y, near] — across, up, and
 * how near the eye it is — and a screen point back into the ray through it.
 *
 *  perspective(turn)  the halftone's camera: raised a little, the object
 *                     turned [x, y, z] radians (about z, then x, then y)
 *  oblique(turn)      depth running up and to the right at 45 degrees, at
 *                     half its length: lines that land on - | and /
 *  isometric(turn)    the three axes at 120 degrees, as drafting does
 */
export function perspective(turn, { elevation = 0.34, eye = 5.5 } = {}) {
  const M = mulM(Rx(elevation), mulM(Ry(turn[1]), mulM(Rx(turn[0]), Rz(turn[2]))));
  const inv = invert(M);
  return {
    at: (p) => {
      const [x, y, z] = mulV(M, p);
      const k = eye / (eye - z);
      return [x * k, y * k, z];
    },
    ray: (X, Y) => ({ o: mulV(inv, [0, 0, eye]), d: mulV(inv, [X, Y, -eye]) }),
  };
}
function parallel(M) {
  const inv = invert(M);
  return {
    at: (p) => mulV(M, p),
    ray: (X, Y) => ({ o: mulV(inv, [X, Y, 0]), d: mulV(inv, [0, 0, -1]) }),
  };
}
export function oblique(turn = [0, 0, 0], { k = 0.5 } = {}) {
  const T = mulM(Ry(turn[1]), mulM(Rx(turn[0]), Rz(turn[2])));
  // z towards the eye lands down and to the left, so what recedes goes up and right
  const S = [
    [1, 0, -k * Math.SQRT1_2],
    [0, 1, -k * Math.SQRT1_2],
    [0, 0, 1],
  ];
  return parallel(mulM(S, T));
}
export function isometric(turn = [0, 0, 0]) {
  const T = mulM(Ry(turn[1]), mulM(Rx(turn[0]), Rz(turn[2])));
  return parallel(mulM(Rx(Math.atan(1 / sqrt(2))), mulM(Ry(-PI / 4), T)));
}

const area = (pts) => {
  let s = 0;
  for (let i = 0; i < pts.length; i++) {
    const [ax, ay] = pts[i];
    const [bx, by] = pts[(i + 1) % pts.length];
    s += ax * by - bx * ay;
  }
  return s / 2;
};
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/**
 * A model as seen through a way of looking, fitted into `box` ([x0, y0, x1,
 * y1] on a canvas whose y runs down). What comes back, in drawing order:
 *
 *  { kind: "face", pts, line, tone(x, y), hidden: false, ... }
 *        a polygon on the canvas; tone answers for any canvas point inside it
 *  { kind: "mark", pts, line }
 *        a line on a face
 *
 * and, apart, `hidden`: the outlines of the faces turned away, for a hand
 * that shows hidden lines, and `at`, which puts any point of the model on
 * the canvas the same way.
 */
export function look(faces, view, box) {
  // fit: the bounds of every point, scaled into the box, centred
  const all = [];
  const walk = (fs) => {
    for (const f of fs) {
      if (f.mark) continue;
      all.push(...f.pts.map(view.at));
      walk(f.kids ?? []);
    }
  };
  walk(faces);
  const xs = all.map((p) => p[0]);
  const ys = all.map((p) => p[1]);
  const [bx0, bx1, by0, by1] = [min(...xs), max(...xs), min(...ys), max(...ys)];
  const s = min((box[2] - box[0]) / (bx1 - bx0), (box[3] - box[1]) / (by1 - by0));
  const ox = (box[0] + box[2]) / 2 - ((bx0 + bx1) / 2) * s;
  const oy = (box[1] + box[3]) / 2 + ((by0 + by1) / 2) * s;
  const toCanvas = ([X, Y]) => [ox + X * s, oy - Y * s];
  const fromCanvas = (x, y) => [(x - ox) / s, (oy - y) / s];

  const out = [];
  const hidden = [];
  const emit = (f) => {
    if (f.mark) {
      out.push({ kind: "mark", pts: f.mark.map((p) => toCanvas(view.at(p))), line: f.line });
      return;
    }
    const pts = f.pts.map((p) => toCanvas(view.at(p)));
    // the plane the face lies in, to find the point under any canvas point
    const n = cross(sub(f.pts[1], f.pts[0]), sub(f.pts[2], f.pts[0]));
    const onFace = (x, y) => {
      const { o, d } = view.ray(...fromCanvas(x, y));
      const k = dot3(n, sub(f.pts[0], o)) / dot3(n, d);
      return [o[0] + d[0] * k, o[1] + d[1] * k, o[2] + d[2] * k];
    };
    const tone = typeof f.tone === "function" ? (x, y) => f.tone(onFace(x, y)) : () => f.tone;
    out.push({ ...f, kind: "face", pts, tone, kids: undefined });
    order(f.kids ?? [], false);
  };
  // back to front: faces turned away are left out (or kept as hidden lines).
  // Only separate parts are sorted: what sits on a face lies in its plane,
  // so it's drawn in the order it was written (the hole, then the hub in it)
  const order = (fs, sorted) => {
    const shown = [];
    for (const f of fs) {
      if (f.mark) {
        shown.push({ f, near: Number.POSITIVE_INFINITY });
        continue;
      }
      const pts = f.pts.map((p) => toCanvas(view.at(p)));
      // y runs down on the canvas, so a face towards the eye winds clockwise there
      if (!f.always && area(pts) >= 0) {
        hidden.push(pts);
        continue;
      }
      const near = f.pts.reduce((a, p) => a + view.at(p)[2], 0) / f.pts.length;
      shown.push({ f, near });
    }
    if (sorted) shown.sort((a, b) => a.near - b.near);
    for (const { f } of shown) emit(f);
  };
  order(faces, true);
  return { items: out, hidden, at: (p) => toCanvas(view.at(p)) };
}

/** a test for points inside a polygon of [x, y] points */
export const inside = (pts) => (x, y) => {
  let hit = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i];
    const [xj, yj] = pts[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) hit = !hit;
  }
  return hit;
};
