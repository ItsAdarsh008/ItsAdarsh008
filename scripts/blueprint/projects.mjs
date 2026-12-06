// The projects as technical drawings, for the deck on the profile: flat-faced
// models in the site's own format (models.mjs, from adarshthoduvakkal.com's
// scripts/storage-art), packed the way its blueprint.mjs packs the storage
// media, so the site's own renderer (blueprint-draw.ts) draws them, cuts them
// open and pulls them apart exactly as it does the cassette and the floppy.
//
// x right, y up, z towards you, about -1 to 1 across.

import { box, circlePts, flat, prism, rectPts, roundPts } from "./models.mjs";

/** the site's view matrix (blueprint-draw.ts): pitch about x after yaw about y */
function viewMatrix({ yaw, pitch }) {
  const mul = (A, B) => {
    const o = Array(9).fill(0);
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) for (let k = 0; k < 3; k++) o[r * 3 + c] += A[r * 3 + k] * B[k * 3 + c];
    return o;
  };
  const X = (a) => [1, 0, 0, 0, Math.cos(a), -Math.sin(a), 0, Math.sin(a), Math.cos(a)];
  const Y = (a) => [Math.cos(a), 0, Math.sin(a), 0, 1, 0, -Math.sin(a), 0, Math.cos(a)];
  return mul(X(pitch), Y(yaw));
}
const SPEC_VIEW = { microbots: { yaw: -0.42, pitch: 0.55 }, microbot_v1: { yaw: -0.42, pitch: 0.36 }, cospray: { yaw: -0.4, pitch: 0.3 } };

const LINES = { faint: 1, soft: 2, ink: 3, bold: 4 };
const r3 = (n) => Math.round(n * 1000) / 1000;
const { PI, cos, sin } = Math;

// ---------- the site's solids (blueprint.mjs), unchanged ----------

function inset(pts, w) {
  const n = pts.length;
  const lines = pts.map(([ax, ay], i) => {
    const [bx, by] = pts[(i + 1) % n];
    const l = Math.hypot(bx - ax, by - ay);
    const [nx, ny] = [-(by - ay) / l, (bx - ax) / l];
    return { p: [ax + nx * w, ay + ny * w], d: [(bx - ax) / l, (by - ay) / l] };
  });
  return lines.map((L, i) => {
    const P = lines[(i - 1 + n) % n];
    const den = P.d[0] * L.d[1] - P.d[1] * L.d[0];
    const t = ((L.p[0] - P.p[0]) * L.d[1] - (L.p[1] - P.p[1]) * L.d[0]) / den;
    return [P.p[0] + P.d[0] * t, P.p[1] + P.d[1] * t];
  });
}

function build() {
  let next = 0;
  const tag = (faces, opts = {}) => {
    const s = next++;
    return faces.map((f) => ({ ...f, s, ch: (f.tone ?? 0) >= 0.4 ? 2 : 0, ...opts }));
  };
  const cavity = (faces) =>
    faces.map((f) => ({ ...f, pts: [...f.pts].reverse(), kids: [], inner: true, inside: true, tone: 0.2, line: "soft" }));
  return {
    solid: (faces, opts) => tag(faces, opts),
    hollowBox: (outer, [cx, cy, cz, hx, hy, hz], w, skip = []) => {
      const s = next++;
      return [
        ...outer.map((f) => ({ ...f, s, ch: 1 })),
        ...cavity(box(cx, cy, cz, hx - w, hy - w, hz - w, {}, skip)).map((f) => ({ ...f, s, ch: 1 })),
      ];
    },
    hollowPrism: (outer, pts2, z0, z1, w) => {
      const s = next++;
      return [
        ...outer.map((f) => ({ ...f, s, ch: 1 })),
        ...cavity(prism(inset(pts2, w), z0 + w, z1 - w)).map((f) => ({ ...f, s, ch: 1 })),
      ];
    },
    cyl: (cx, cy, z0, z1, r, n, { kids = [], ...opts } = {}) =>
      tag(
        prism(circlePts(cx, cy, r, n), z0, z1, {
          front: { tone: 0.3, line: "ink", ...opts },
          back: { tone: 0.3, line: "ink", ...opts },
          walls: { tone: 0.45, line: null, ...opts },
          kids,
        }),
        { inside: true },
      ),
    part: (cx, cy, cz, hx, hy, hz, opts = {}) =>
      tag(box(cx, cy, cz, hx, hy, hz, { rest: { tone: 0.3, line: "soft", ...opts }, front: { tone: 0.3, line: "ink", ...opts } }), { inside: true }),
  };
}

// ---------- turning things upright ----------

/** a quarter turn about x, z towards you becoming y up: a prism along z stands on end */
const upright = ([x, y, z]) => [x, z, -y];
function turn(f, fn = upright) {
  const g = { ...f };
  if (f.pts) g.pts = f.pts.map(fn);
  if (f.mark) g.mark = f.mark.map(fn);
  if (f.cut) g.cut = f.cut.map(fn);
  if (f.kids) g.kids = f.kids.map((k) => turn(k, fn));
  return g;
}
/** a cylinder standing up: its axis along y from y0 to y1 */
const column = (b, cx, cz, y0, y1, r, n, opts) => b.cyl(cx, -cz, y0, y1, r, n, opts).map((f) => turn(f));

// ---------- microbot v1: a Ø30 ball, an arm on each pole, a connector on each tip (assets/microbot_v1) ----------

function microbotV1() {
  const b = build();
  const R = 0.37; // Ø30 of 81
  const faces = [];
  const M = viewMatrix(SPEC_VIEW.microbot_v1);
  const toModel = ([x, y, z]) => [0, 1, 2].map((k) => M[k] * x + M[3 + k] * y + M[6 + k] * z);
  const depth = (p) => M[6] * p[0] + M[7] * p[1] + M[8] * p[2];
  const ring = (fn) => Array.from({ length: 97 }, (_, i) => fn((2 * PI * i) / 96)).filter((p) => depth(p) >= -0.01);
  // the ball, as drafting draws a sphere: a circle facing the eye, the near halves of its equator and a meridian
  faces.push({
    ...flat([], 0, { part: "ball", tone: 0.06, line: "bold", always: true }),
    pts: circlePts(0, 0, R, 72).map(([x, y]) => toModel([x, y, 0])),
    kids: [
      { mark: ring((t) => [R * cos(t), 0.001, R * sin(t)]), line: "faint", part: "ball" },
      { mark: ring((t) => [0, R * cos(t), R * sin(t)]), line: "faint", part: "ball" },
      flat(circlePts(0, 0, 0.085, 24), R + 0.001, { tone: 0.85, line: "ink", part: "port" }),
    ],
  });
  for (const side of [-1, 1]) {
    const id = side < 0 ? "armL" : "armR";
    // the turret across the pole, the arm through its clevis to the tip
    faces.push(...box(side * 0.42, 0, 0, 0.06, 0.12, 0.1, { rest: { part: id, tone: 0.35, line: "ink" } }));
    faces.push(...box(side * 0.68, 0, 0, 0.2, 0.05, 0.05, { rest: { part: id, tone: 0.15, line: "ink" } }));
    // the connector: a Ø10 Hirth face round its magnet, facing out along the arm
    const tip = side * 0.92;
    const disc = flat(circlePts(0, 0, 0.13, 32), 0, { part: id, tone: 0.2, line: "bold", always: true });
    disc.pts = disc.pts.map(([px, py]) => [tip, py, px]);
    disc.kids = [{ ...flat([], 0, { tone: 0.9, line: "soft" }), pts: circlePts(0, 0, 0.05, 16).map(([px, py]) => [tip + side * 0.002, py, px]) }];
    faces.push(disc);
  }
  void b;
  return faces;
}

// ---------- microbots: the floor bot, the warehouse helper from micro-bots.vercel.app ----------
// Its geometry is the site's own concept sketch ("The floor bot, as a concept",
// site/index.html), r 160 there and 1 here: a round base with three omni wheels
// at 120 degrees, a gearmotor for each, a battery in the middle, a board with a
// ring of eight infrared sensors, a shell and a lid with its status light.

const rotY = (a) => ([x, y, z]) => [x * Math.cos(a) + z * Math.sin(a), y, -x * Math.sin(a) + z * Math.cos(a)];

function microbots() {
  const b = build();
  const S = 1 / 160;
  const faces = [];
  // the base plate, and under it the three wheel units, each with its motor on the plate
  faces.push(...column(b, 0, 0, -0.05, 0.03, 0.97, 32, { part: "base", tone: 0.12 }).map((f) => ({ ...f, inside: false })));
  for (const a of [0, (2 * PI) / 3, (4 * PI) / 3]) {
    const turnA = (f) => turn(f, rotY(a));
    // the omni wheel (88 by 28 at r 126), its rollers drawn on its face
    const wheel = box(0, -0.15, -126 * S, 44 * S, 0.1, 14 * S, {
      front: { part: "base", tone: 0.92, line: "ink", kids: [-34, -18, 0, 18, 34].map((x) => ({ mark: [[x * S, -0.24, -112 * S + 0.002], [x * S, -0.06, -112 * S + 0.002]], line: "faint" })) },
      rest: { part: "base", tone: 0.92, line: "ink" },
    });
    // its gearmotor (44 by 70), lying on the plate toward the middle
    const motor = box(0, 0.08, -75 * S, 22 * S, 0.05, 35 * S, { rest: { part: "base", tone: 0.45, line: "soft" }, front: { part: "base", tone: 0.45, line: "ink" } });
    faces.push(...wheel.map(turnA), ...motor.map(turnA).map((f) => ({ ...f, inside: true })));
  }
  // the battery (144 by 76, set 16 toward you)
  faces.push(...b.part(0, 0.2, 16 * S, 72 * S, 0.06, 38 * S, { part: "battery", tone: 0.1 }));
  // the board, with its ring of eight infrared sensors
  faces.push(...column(b, 0, 0, 0.3, 0.34, 0.9, 32, { part: "board", tone: 0.3 }));
  for (let k = 0; k < 8; k++) {
    const a = ((22.5 + 45 * k) * PI) / 180;
    faces.push(...box(0, 0.37, -129 * S, 7 * S, 0.03, 5 * S, { rest: { part: "board", tone: 0.95, line: "soft" } }).map((f) => ({ ...turn(f, rotY(a)), inside: true })));
  }
  // the shell, a hollow drum over all of it
  const R = 1;
  const drum = prism(circlePts(0, 0, R, 32), -0.05, 0.5, { front: { tone: 0.9, line: "bold" }, back: { tone: 0.9, line: "bold" }, walls: { tone: 0.9, line: null } });
  // walls out of the hidden-line pass (32 of them would fence the drawing in
  // dashes); the half facing the eye drawn instead as one hatched band, its
  // outline and the front of its bottom edge marked the way a drafter shades a drum
  faces.push(...b.solid(drum).map((f) => ({ ...turn(f), part: "shell", ...(f.line === null ? { inside: true } : {}) })));
  const M = viewMatrix(SPEC_VIEW.microbots);
  const phi = Math.atan2(M[6], M[8]);
  const arc = (y) => Array.from({ length: 25 }, (_, i) => {
    const a = phi - PI / 2 + (PI * i) / 24;
    return [R * Math.sin(a), y, R * Math.cos(a)];
  });
  faces.push({ pts: [...arc(-0.05), ...arc(0.5).reverse()], tone: 0.9, line: null, always: true, part: "shell", kids: [] });
  faces.push({ mark: arc(-0.05), line: "bold", part: "shell", always: true });
  faces.push({ mark: [arc(-0.05)[0], arc(0.5)[0]], line: "bold", part: "shell", always: true });
  faces.push({ mark: [arc(-0.05)[24], arc(0.5)[24]], line: "bold", part: "shell", always: true });
  // the lid, and its status light
  faces.push(...column(b, 0, 0, 0.5, 0.54, 1.0, 32, { part: "lid", tone: 0.04, line: "bold" }).map((f) => ({ ...f, inside: false })));
  faces.push(...column(b, 0, 0, 0.54, 0.62, 0.14, 16, { part: "lid", tone: 0.85 }).map((f) => ({ ...f, inside: false })));
  return faces;
}

// ---------- brainbranch: a phone, the branch on its screen ----------

const BRANCH = [
  ["M", [24, 44], [24, 26]],
  ["C", [24, 26], [24, 18], [16, 16], [12, 10]],
  ["C", [24, 26], [24, 18], [32, 16], [36, 10]],
  ["C", [24, 33], [20, 30], [14, 30], [10, 32]],
  ["C", [24, 30], [28, 27], [34, 26], [38, 28]],
];
const bez = (a, b, c, d, n = 10) =>
  Array.from({ length: n + 1 }, (_, i) => {
    const t = i / n;
    const u = 1 - t;
    return [0, 1].map((k) => u * u * u * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t * t * t * d[k]);
  });

function brainbranch() {
  const b = build();
  const [W, H, T] = [0.5, 0.98, 0.07];
  const outline = roundPts(0, 0, W, H, 0.12, 6);
  // the mark, on a 48 grid, set on the screen
  const S = 0.0145;
  const at = ([gx, gy]) => [(gx - 24) * S, -(gy - 27) * S];
  const marks = BRANCH.map(([k, ...p]) => ({
    mark: (k === "M" ? p : bez(...p)).map((q) => [...at(q), T + 0.004]),
    line: "bold",
    part: "screen",
  }));
  const tips = [[12, 10], [36, 10], [10, 32], [38, 28]].map((t) => flat(circlePts(...at(t), 0.07, 16), T + 0.004, { tone: 0.9, line: "ink", part: "screen" }));
  const shell = prism(outline, -T, T, {
    front: { tone: 0.08, line: "bold" },
    kids: [flat(roundPts(0, 0.02, W - 0.05, H - 0.1, 0.07, 5), T + 0.002, { tone: 0.03, line: "ink", part: "screen" }), ...marks, ...tips],
    back: { tone: 0.3, line: "bold" },
    walls: { tone: 0.55, line: "ink" },
  });
  return [
    ...b.hollowPrism(shell, outline, -T, T, 0.012),
    ...b.part(0, -0.25, -0.02, 0.36, 0.42, 0.025, { part: "battery", tone: 0.8 }),
    ...b.part(0, 0.55, -0.02, 0.36, 0.22, 0.012, { part: "board", tone: 0.35 }),
    ...b.part(-0.18, 0.6, 0.0, 0.08, 0.08, 0.014, { part: "board", tone: 0.85 }),
    ...b.cyl(0.22, 0.78, -0.05, 0.03, 0.06, 16, { part: "camera", tone: 0.9 }),
  ];
}

// ---------- reelhouse: a film reel, its flanges, the film wound between ----------

function reelhouse() {
  const T = 0.05;
  const windows = (z) =>
    [0, 1, 2].map((i) => {
      const a0 = (i / 3) * 2 * PI + PI / 2;
      const pts = [];
      for (let k = 0; k <= 10; k++) pts.push([0.78 * cos(a0 - 0.62 + (1.24 * k) / 10), 0.78 * sin(a0 - 0.62 + (1.24 * k) / 10)]);
      for (let k = 10; k >= 0; k--) pts.push([0.36 * cos(a0 - 0.5 + (1.0 * k) / 10), 0.36 * sin(a0 - 0.5 + (1.0 * k) / 10)]);
      return flat(pts, z + 0.002, { tone: 0, line: "ink", hole: true });
    });
  const flange = (id, z, line) => ({
    ...flat(circlePts(0, 0, 1, 72), z, {
      part: id,
      tone: 0.15,
      line,
      always: true,
      kids: [...windows(z), { mark: circlePts(0, 0, 0.9, 64).concat([[0.9, 0]]).map(([x, y]) => [x, y, z + 0.002]), line: "faint" }],
    }),
    cut: circlePts(0, 0, 0.09, 20).map(([x, y]) => [x, y, z]),
  });
  const film = {
    ...flat(circlePts(0, 0, 0.66, 64), 0, {
      part: "film",
      tone: 0.8,
      line: "soft",
      always: true,
      kids: [0.3, 0.42, 0.54].map((r) => ({ mark: circlePts(0, 0, r, 48).concat([[r, 0]]).map(([x, y]) => [x, y, 0.002]), line: "faint" })),
    }),
    cut: circlePts(0, 0, 0.2, 24).map(([x, y]) => [x, y, 0]),
  };
  const hub = { ...flat(circlePts(0, 0, 0.2, 32), 0.001, { part: "hub", tone: 0.2, line: "ink", always: true }), cut: circlePts(0, 0, 0.09, 20).map(([x, y]) => [x, y, 0.001]) };
  return [flange("back", -T, "ink"), film, hub, flange("front", T, "bold")];
}

// ---------- retake: a clapperboard, its clapper open on the hinge ----------

const rotZ = (a, [hx, hy]) => ([x, y, z]) => {
  const dx = x - hx, dy = y - hy;
  return [hx + dx * Math.cos(a) - dy * Math.sin(a), hy + dx * Math.sin(a) + dy * Math.cos(a), z];
};

function retake() {
  const [W, H, T] = [0.92, 0.56, 0.05];
  const stripes = (cx, cy, hx, hy, z, part) => {
    const out = [];
    const w = 0.16;
    for (let x0 = cx - hx - 0.1; x0 < cx + hx; x0 += 2 * w) {
      const quad = [[x0, cy - hy], [x0 + w, cy - hy], [x0 + w + 0.11, cy + hy], [x0 + 0.11, cy + hy]];
      const clip = quad.map(([x, y]) => [Math.max(cx - hx, Math.min(cx + hx, x)), y]);
      if (Math.abs(clip[1][0] - clip[0][0]) + Math.abs(clip[2][0] - clip[3][0]) > 0.02) out.push(flat(clip, z, { tone: 0.95, line: "soft", part }));
    }
    return out;
  };
  const z = T + 0.002;
  const slate = box(0, -0.16, 0, W, H, T, {
    front: {
      tone: 0.05,
      line: "bold",
      part: "slate",
      kids: [
        // its ruled fields: production across the top, roll · scene · take, the date
        { mark: [[-W + 0.06, 0.16, z], [W - 0.06, 0.16, z]], line: "soft" },
        { mark: [[-W + 0.06, -0.16, z], [W - 0.06, -0.16, z]], line: "soft" },
        { mark: [[-W + 0.06, -0.44, z], [W - 0.06, -0.44, z]], line: "soft" },
        { mark: [[-0.31, 0.16, z], [-0.31, -0.44, z]], line: "soft" },
        { mark: [[0.31, 0.16, z], [0.31, -0.44, z]], line: "soft" },
        // chalk in the take field: 2
        { mark: [[0.5, 0.06, z], [0.56, 0.1, z], [0.62, 0.06, z], [0.5, -0.08, z], [0.63, -0.08, z]], line: "ink" },
        flat(rectPts(0.6, -0.58, 0.24, 0.07), z, { tone: 0.85, line: "ink", part: "slate" }),
      ],
    },
    rest: { tone: 0.6, line: "bold", part: "slate" },
  });
  const bar = (y, id) =>
    box(0, y, 0, W, 0.08, T, {
      front: { tone: 0.05, line: "bold", part: id, kids: stripes(0, y, W, 0.08, z, id) },
      rest: { tone: 0.6, line: "bold", part: id },
    });
  // the fixed bar on the slate, and the clapper above it, open on its hinge at the left
  const hinge = [-W, 0.48];
  const clapper = bar(0.58, "clapper").map((f) => turn(f, rotZ(0.32, hinge)));
  const pin = flat(circlePts(-W + 0.05, 0.48, 0.05, 16), T + 0.004, { tone: 0.9, line: "ink", part: "bar" });
  return [...slate, ...bar(0.48 - 0.08 - 0.001 + 0.0, "bar"), ...clapper, pin];
}

// ---------- cospray: the can the phone pretends to be, cut open ----------

/** a drum's front half, as one band (always drawn), its sides and its front bottom edge: how a drafter draws a cylinder
    without fencing it in with hidden lines */
function drumFront(view, r0, r1, y0, y1, opts) {
  const M = viewMatrix(view);
  const phi = Math.atan2(M[6], M[8]);
  const arc = (r, y) => Array.from({ length: 25 }, (_, i) => {
    const a = phi - PI / 2 + (PI * i) / 24;
    return [r * Math.sin(a), y, r * Math.cos(a)];
  });
  const lo = arc(r0, y0);
  const hi = arc(r1, y1);
  return [
    { pts: [...lo, ...hi.reverse()], line: null, always: true, kids: [], ...opts },
    { mark: arc(r0, y0), line: "bold", always: true, part: opts.part },
    { mark: [lo[0], arc(r1, y1)[0]], line: "bold", always: true, part: opts.part },
    { mark: [lo[24], arc(r1, y1)[24]], line: "bold", always: true, part: opts.part },
  ];
}
const frontArc = (view, r, y, line = "faint") => {
  const M = viewMatrix(view);
  const phi = Math.atan2(M[6], M[8]);
  return { mark: Array.from({ length: 25 }, (_, i) => { const a = phi - PI / 2 + (PI * i) / 24; return [r * Math.sin(a), y, r * Math.cos(a)]; }), line, always: true };
};

function cospray() {
  const b = build();
  const V = SPEC_VIEW.cospray;
  const R = 0.34;
  const n = 24;
  const walls = (f) => (f.line === null ? { ...f, inside: true } : f);
  // the body: a drum whose walls stay out of the hidden-line pass
  const body = prism(circlePts(0, 0, R, n), -0.72, 0.36, { front: { tone: 0.06, line: "bold" }, back: { tone: 0.06, line: "ink" }, walls: { tone: 0.06, line: null } });
  const out = [...b.hollowPrism(body, circlePts(0, 0, R, n), -0.72, 0.36, 0.02).map((f) => walls(turn(f))).map((f) => ({ ...f, part: f.inner ? undefined : "can" }))];
  out.push(...drumFront(V, R, R, -0.72, 0.36, { tone: 0.06, part: "can" }));
  // the label wrapped round its middle, hatched, and the rolled seams top and bottom
  out.push(...drumFront(V, R + 0.003, R + 0.003, -0.38, 0.12, { tone: 0.8, part: "can" }).slice(0, 1));
  for (const y of [-0.38, 0.12]) out.push(frontArc(V, R + 0.004, y, "soft"));
  for (const y of [-0.66, 0.31]) out.push(frontArc(V, R + 0.004, y, "faint"));
  // the shoulder, narrowing to the valve cup
  const shoulder = [];
  const k = 24;
  for (let i = 0; i < k; i++) {
    const a0 = (2 * PI * i) / k, a1 = (2 * PI * (i + 1)) / k;
    shoulder.push({ pts: [[R * cos(a0), 0.36, R * sin(a0)], [0.16 * cos(a0), 0.52, 0.16 * sin(a0)], [0.16 * cos(a1), 0.52, 0.16 * sin(a1)], [R * cos(a1), 0.36, R * sin(a1)]], tone: 0.06, line: null, inside: true, kids: [], part: "can" });
  }
  out.push(...shoulder, ...drumFront(V, R, 0.16, 0.36, 0.52, { tone: 0.06, part: "can" }));
  // the valve cup, the actuator, its nozzle
  out.push(...column(b, 0, 0, 0.52, 0.58, 0.16, 20, { part: "valve", tone: 0.35 }).map((f) => ({ ...walls(f), inside: f.line === null })));
  out.push(...drumFront(V, 0.16, 0.16, 0.52, 0.58, { tone: 0.35, part: "valve" }));
  out.push(...column(b, 0, 0, 0.58, 0.74, 0.11, 16, { part: "valve", tone: 0.85 }).map((f) => ({ ...f, inside: f.line === null })));
  out.push(...drumFront(V, 0.11, 0.11, 0.58, 0.74, { tone: 0.85, part: "valve" }));
  out.push(...box(0.13, 0.68, 0, 0.04, 0.025, 0.025, { rest: { part: "valve", tone: 0.9, line: "ink" } }));
  // the spray, leaving the nozzle
  for (const [dy, len] of [[0.05, 0.42], [0, 0.5], [-0.05, 0.42], [0.1, 0.3], [-0.1, 0.3]]) {
    out.push({ mark: [[0.2, 0.68, 0], [0.2 + len, 0.68 + dy * 3.2, 0]], line: "faint", always: true });
  }
  // inside: the dip tube down to the bottom, the mixing ball rattling at the foot
  out.push(...column(b, -0.05, 0, -0.68, 0.52, 0.025, 10, { part: "tube", tone: 0.8 }));
  out.push(...column(b, 0.12, 0, -0.68, -0.54, 0.07, 16, { part: "ball", tone: 0.9 }));
  return out;
}

// ---------- backline: the building, cut open on the floors that are burning ----------

function backline() {
  const b = build();
  const [W, H, D] = [0.62, 1.0, 0.42];
  const F = (k) => -H + (2 * H * k) / 5; // floor k's slab, 0 the ground
  const windows = [];
  for (let k = 0; k < 5; k++) for (const x of [-0.38, -0.12, 0.14, 0.4]) windows.push(flat(rectPts(x, F(k) + 0.2, 0.07, 0.09), D + 0.002, { tone: k === 1 || k === 2 ? 0.9 : 0.1, line: "soft" }));
  const shell = box(0, 0, 0, W, H, D, {
    front: { tone: 0.04, line: "bold", kids: [...[1, 2, 3, 4].map((k) => ({ mark: [[-W, F(k), D + 0.002], [W, F(k), D + 0.002]], line: "faint" })), ...windows] },
    top: { tone: 0.2, line: "bold" },
    rest: { tone: 0.45, line: "bold" },
  });
  const out = [...b.hollowBox(shell, [0, 0, 0, W, H, D], 0.03)];
  // the slabs between floors
  for (const k of [1, 2, 3, 4]) out.push(...b.part(0, F(k), 0, W - 0.03, 0.018, D - 0.03, { part: "slab", tone: 0.35 }));
  // floors 2 and 3: on fire
  for (const k of [1, 2]) out.push(...b.part(0, F(k) + 0.2, -0.02, W - 0.06, 0.17, D - 0.08, { part: "fire", tone: 0.92 }));
  // the two callers, on 1 and 4
  out.push(...b.part(-0.3, F(0) + 0.12, 0.15, 0.04, 0.1, 0.04, { part: "caller", tone: 0.85 }));
  out.push(...b.part(0.28, F(3) + 0.12, 0.15, 0.04, 0.1, 0.04, { part: "caller", tone: 0.85 }));
  return out;
}


// ---------- the talk card: a robot arm, for physical AI ----------

function robotArm() {
  // a UMI-style handheld gripper: a pistol grip and trigger, the body, a camera on top
  // looking down the fingers, two fin-ray fingers on a parallel jaw
  const out = [];
  const body = box(0.0, 0.12, 0, 0.36, 0.07, 0.1, { rest: { tone: 0.35, line: "ink" }, top: { tone: 0.05, line: "bold" }, right: { tone: 0.1, line: "bold" } });
  out.push(...body);
  out.push(...box(-0.24, -0.2, 0, 0.07, 0.26, 0.075, { rest: { tone: 0.55, line: "ink" }, front: { tone: 0.45, line: "bold" } }).map((f) => turn(f, rotZ(-0.28, [-0.24, 0.05]))));
  out.push(...box(-0.06, -0.04, 0, 0.03, 0.08, 0.035, { rest: { tone: 0.8, line: "ink" } }).map((f) => turn(f, rotZ(-0.28, [-0.06, 0.05]))));
  // the camera, its lens on the face that looks forward
  const lens = circlePts(0, 0, 0.055, 20).map(([u, v]) => [0.311, 0.33 + v, 0 - u]);
  out.push(...box(0.2, 0.33, 0, 0.11, 0.12, 0.09, { rest: { tone: 0.6, line: "ink" }, right: { tone: 0.2, line: "bold", kids: [{ pts: lens, tone: 0.9, line: "ink", kids: [] }] } }));
  // the jaw plate, the two fingers
  out.push(...box(0.4, 0.1, 0, 0.04, 0.1, 0.34, { rest: { tone: 0.5, line: "ink" }, right: { tone: 0.15, line: "bold" } }));
  const finger = (pts, ribs) => prism(pts, 0.03, 0.17, { front: { tone: 0.05, line: "bold" }, back: { tone: 0.3, line: "soft" }, walls: { tone: 0.55, line: "ink" }, kids: ribs.map((m) => ({ mark: m.map(([x, y]) => [x, y, 0.171]), line: "ink" })) }).map((f) => turn(f));
  const ribs = (s) => [0.55, 0.65, 0.75, 0.85].map((x) => { const t = (x - 0.44) / 0.51; return [[x, s * (0.11 + 0.01 * t)], [x, s * (0.3 - 0.18 * t)]]; });
  out.push(...finger([[0.44, -0.3], [0.95, -0.12], [0.44, -0.1]], ribs(-1)));
  out.push(...finger([[0.44, 0.1], [0.95, 0.12], [0.44, 0.3]], ribs(1)));
  return out;
}

// things lying on a top face: drawn in the face's own plane, then stood up
const onTop = (pts2, y, opts) => turn(flat(pts2, y, opts));
const line2 = (pts, z, line = "soft") => ({ mark: pts.map(([x, y]) => [x, y, z]), line });

function partRemotion() {
  // the repo's demo: a bar chart race in a frame of video, its clips on the timeline below
  const bars = [0.9, 0.84, 0.36, 0.33, 0.28, 0.24, 0.2, 0.17, 0.13, 0.1];
  const kids = [line2([[-0.7, 0.66], [-0.3, 0.66]], 0.042, "ink")];
  bars.forEach((w, i) => {
    const y = 0.56 - i * 0.064;
    kids.push(flat(rectPts(-0.42 + w * 0.6, y, w * 0.6, 0.026), 0.042, { tone: i < 2 ? 0.75 : 0.25, line: "ink" }));
  });
  kids.push(line2([[-0.44, 0.6], [-0.44, -0.08]], 0.042, "ink"));
  const out = box(0, 0.25, 0, 0.9, 0.5, 0.04, { front: { tone: 0.04, line: "bold", kids }, rest: { tone: 0.5, line: "bold" } });
  [[-0.9, -0.15], [-0.1, 0.45], [0.55, 0.9]].forEach(([x0, x1], i) => out.push(...box((x0 + x1) / 2, -0.48, 0, (x1 - x0) / 2 - 0.02, 0.08, 0.04, { front: { tone: i === 1 ? 0.85 : 0.1, line: "ink" }, rest: { tone: 0.5, line: "soft" } })));
  out.push({ mark: [[0.3, -0.62, 0.05], [0.3, 0.82, 0.05]], line: "ink", always: true });
  return out;
}

function partLook() {
  // one of its case studies: the osmanthus tea ad, a poster with the cup, the name, the sprigs
  const z = 0.027;
  const cup = [[-0.16, -0.5], [0.16, -0.5], [0.22, 0.12], [-0.22, 0.12]];
  const kids = [
    line2([[-0.3, 0.62], [0.3, 0.62]], z, "ink"),
    line2([[-0.1, 0.54], [0.1, 0.54]], z, "faint"),
    flat(cup, z, { tone: 0.06, line: "ink" }),
    flat([[-0.19, -0.18], [0.19, -0.18], [0.2, -0.06], [-0.2, -0.06]], z, { tone: 0.85, line: "ink" }),
    flat([...circlePts(0, 0.12, 0.25, 32).filter(([, y]) => y >= 0.12)], z, { tone: 0.02, line: "ink" }),
    flat(rectPts(0, 0.13, 0.27, 0.02), z, { tone: 0.3, line: "ink" }),
    line2([[0.04, 0.3], [0.16, 0.5]], z, "bold"),
    flat(rectPts(0, -0.66, 0.6, 0.12), z, { tone: 0.8, line: "ink" }),
  ];
  for (const [x, y] of [[-0.5, 0.1], [-0.42, 0.02], [-0.34, -0.06], [0.36, -0.34], [0.44, -0.26], [0.5, -0.42]]) kids.push(flat(circlePts(x, y, 0.025, 8), z, { tone: 0.6, line: "soft" }));
  kids.push(line2([[-0.6, 0.16], [-0.28, -0.1]], z, "faint"), line2([[0.3, -0.4], [0.6, -0.24]], z, "faint"));
  return box(0, 0, 0, 0.6, 0.78, 0.025, { front: { tone: 0.03, line: "bold", kids }, rest: { tone: 0.5, line: "bold" } });
}

function partHonk() {
  // its home screen: a browser window, the week grid, the classes that overlap
  const z = 0.032;
  const kids = [line2([[-0.9, 0.5], [0.9, 0.5]], z, "ink")];
  for (const x of [-0.82, -0.74, -0.66]) kids.push(flat(circlePts(x, 0.56, 0.022, 10), z, { tone: 0.3, line: "soft" }));
  kids.push(flat(roundPts(0, 0.36, 0.8, 0.07, 0.02, 4), z, { tone: 0.15, line: "ink" }));
  const days = 5, x0 = -0.8, cw = 0.32;
  kids.push(line2([[x0, 0.2], [x0 + days * cw, 0.2]], z, "soft"));
  for (let d = 0; d <= days; d++) kids.push(line2([[x0 + d * cw, 0.26], [x0 + d * cw, -0.56]], z, "faint"));
  const blocks = [[0, 0.06, 0.12, 0.35], [2, 0.06, 0.12, 0.35], [4, 0.06, 0.12, 0.35], [1, -0.16, 0.1, 0.8], [3, -0.16, 0.1, 0.8], [0, -0.42, 0.09, 0.5], [2, -0.42, 0.09, 0.5]];
  for (const [d, y, h, t] of blocks) kids.push(flat(roundPts(x0 + d * cw + cw / 2, y, cw / 2 - 0.035, h, 0.015, 3), z, { tone: t, line: "ink" }));
  return box(0, 0, 0, 0.9, 0.62, 0.03, { front: { tone: 0.03, line: "bold", kids }, rest: { tone: 0.5, line: "bold" } });
}

function partCard() {
  // the card as printed: name and line top left, the moon, the links panel, the lit skyline
  const z = 0.032;
  const kids = [
    line2([[-0.82, 0.4], [-0.22, 0.4]], z, "bold"),
    line2([[-0.82, 0.28], [-0.42, 0.28]], z, "soft"),
    flat(circlePts(0.8, 0.42, 0.06, 18), z, { tone: 0.15, line: "ink" }),
    flat(roundPts(-0.42, -0.24, 0.42, 0.24, 0.04, 4), z, { tone: 0.08, line: "ink" }),
  ];
  for (const y of [-0.08, -0.24, -0.4]) kids.push(flat(circlePts(-0.74, y, 0.035, 12), z, { tone: 0.4, line: "soft" }), line2([[-0.66, y], [-0.14, y]], z, "faint"));
  const town = [[0.12, 0.06, 0.2], [0.24, 0.05, 0.38], [0.36, 0.06, 0.1], [0.48, 0.05, 0.3], [0.6, 0.06, 0.46], [0.72, 0.05, 0.24], [0.84, 0.06, 0.34]];
  for (const [x, w, h] of town) {
    kids.push(flat([[x - w, -0.56], [x + w, -0.56], [x + w, -0.56 + h], [x - w, -0.56 + h]], z, { tone: 0.04, line: "soft" }));
    for (let y = -0.5; y < -0.58 + h; y += 0.07) kids.push(flat(rectPts(x, y, w * 0.45, 0.012), z + 0.001, { tone: 0.7, line: null }));
  }
  return prism(roundPts(0, 0, 0.95, 0.6, 0.06, 4), -0.03, 0.03, { front: { tone: 0.06, line: "bold" }, back: { tone: 0.3, line: "ink" }, walls: { tone: 0.5, line: "ink" }, kids });
}

function partPad() {
  // the pad as built: a near-square case, eight switches and the encoder in a three by three,
  // the access icon over the oled on the left, a window over the xiao along the front, four bolts
  const T = 0.1, on = [];
  const at = (x, z) => [x, -z];
  const sw = (x, z, cap = false) => on.push(...box(x, T + (cap ? 0.05 : 0.03), z, cap ? 0.1 : 0.085, cap ? 0.05 : 0.03, cap ? 0.1 : 0.085, { top: { tone: cap ? 0.02 : 0.08, line: "ink" }, rest: { tone: 0.45, line: "soft" } }, ["bottom"]));
  const cols = [-0.12, 0.16, 0.44], rows = [-0.42, -0.14, 0.14];
  rows.forEach((z, r) => cols.forEach((x, c) => {
    if (r === 1 && c === 1) return;
    sw(x, z, r === 1 && c === 0);
  }));
  // the encoder: a shaft and its knob in the middle of the grid
  on.push(...prism(circlePts(...at(cols[1], rows[1]), 0.075, 20), T, T + 0.16, { front: { tone: 0.1, line: "ink" }, back: { tone: 0.1, line: "ink" }, walls: { tone: 0.55, line: "soft" } }).map((f) => turn(f)));
  on.push(onTop(circlePts(...at(-0.42, -0.42), 0.07, 18), T + 0.002, { tone: 0.1, line: "ink" }));
  on.push(onTop(rectPts(...at(-0.42, -0.1), 0.07, 0.16), T + 0.002, { tone: 0.9, line: "ink" }));
  // the window along the front, the xiao seen through it
  on.push(onTop(rectPts(...at(0.02, 0.42), 0.56, 0.1), T + 0.002, { tone: 0.12, line: "ink" }));
  on.push(onTop(rectPts(...at(-0.4, 0.42), 0.1, 0.07), T + 0.003, { tone: 0.75, line: "soft" }));
  for (let k = 0; k < 9; k++) on.push(onTop(rectPts(...at(0.0 + k * 0.05, 0.42), 0.012, 0.03), T + 0.003, { tone: 0.6, line: null }));
  for (const [x, z] of [[-0.54, -0.52], [0.54, -0.52], [-0.54, 0.52], [0.54, 0.52]]) on.push(onTop(circlePts(...at(x, z), 0.03, 12), T + 0.002, { tone: 0.5, line: "soft" }));
  return box(0, 0, 0, 0.62, T, 0.6, { top: { tone: 0.03, line: "bold", kids: on }, rest: { tone: 0.4, line: "bold" } });
}

// ---------- the sheets ----------

const SPEC = {
  arm: {
    model: robotArm,
    parts: [],
    view: { yaw: -0.7, pitch: 0.5, tilt: 0, roll: 0 },
    reveal: { kind: "open", axis: [[0, -0.9, 0], [0, -0.85, 0]] },
    sheet: { size: "6 dof", dim: [[-0.42, -0.95, 0], [0.42, -0.95, 0], [0, -0.3, 0]] },
    centres: [[0, -0.55, 0.11, 0.2]],
  },
  part_remotion: { model: partRemotion, parts: [], view: { yaw: -0.4, pitch: 0.3, tilt: 0, roll: 0 }, reveal: { kind: "open", axis: [[0, 0, 0], [0, 0.1, 0]] }, sheet: { size: "", dim: [[0, 0, 0], [0.01, 0, 0], [0, 0, 0]] }, centres: [] },
  part_look: { model: partLook, parts: [], view: { yaw: -0.35, pitch: 0.2, tilt: 0, roll: 0 }, reveal: { kind: "open", axis: [[0, 0, 0], [0, 0.1, 0]] }, sheet: { size: "", dim: [[0, 0, 0], [0.01, 0, 0], [0, 0, 0]] }, centres: [] },
  part_honk: { model: partHonk, parts: [], view: { yaw: -0.35, pitch: 0.25, tilt: 0, roll: 0 }, reveal: { kind: "open", axis: [[0, 0, 0], [0, 0.1, 0]] }, sheet: { size: "", dim: [[0, 0, 0], [0.01, 0, 0], [0, 0, 0]] }, centres: [] },
  part_card: { model: partCard, parts: [], view: { yaw: -0.3, pitch: 0.45, tilt: 0, roll: 0 }, reveal: { kind: "open", axis: [[0, 0, 0], [0, 0.1, 0]] }, sheet: { size: "", dim: [[0, 0, 0], [0.01, 0, 0], [0, 0, 0]] }, centres: [] },
  part_pad: { model: partPad, parts: [], view: { yaw: -0.45, pitch: 0.5, tilt: 0, roll: 0 }, reveal: { kind: "open", axis: [[0, 0, 0], [0, 0.1, 0]] }, sheet: { size: "", dim: [[0, 0, 0], [0.01, 0, 0], [0, 0, 0]] }, centres: [] },
  microbot_v1: {
    model: microbotV1,
    parts: [
      { id: "ball", name: "ball", lift: [0, 0, 0] },
      { id: "port", name: "port", lift: [0, 0, 0.45] },
      { id: "armL", name: "arm", lift: [-0.55, 0, 0] },
      { id: "armR", name: "arm", lift: [0.55, 0, 0] },
    ],
    view: { yaw: -0.42, pitch: 0.36, tilt: 0, roll: 0 },
    reveal: { kind: "open", axis: [[-1.25, 0, 0], [1.25, 0, 0]] },
    sheet: { size: "81 mm", dim: [[-1.05, -0.37, 0], [1.05, -0.37, 0], [0, -0.42, 0]] },
    centres: [[0, 0, 0, 0.5]],
  },
  microbots: {
    model: microbots,
    parts: [
      { id: "base", name: "base", lift: [0, 0, 0] },
      { id: "battery", name: "battery", lift: [0, 0.5, 0] },
      { id: "board", name: "board", lift: [0, 1.1, 0] },
      { id: "shell", name: "shell", lift: [0, 2.55, 0] },
      { id: "lid", name: "lid", lift: [0, 3.55, 0] },
    ],
    view: { yaw: -0.42, pitch: 0.55, tilt: 0, roll: 0 },
    reveal: { kind: "open", axis: [[0, 0.7, 0], [0, 3.2, 0]] },
    sheet: { size: "$57 a bot", dim: [[-1, -0.05, 0], [1, -0.05, 0], [0, -0.85, 0]] },
    centres: [[0, 0.62, 0, 0.3]],
  },
  brainbranch: {
    model: brainbranch,
    parts: [
      { id: "screen", name: "screen", lift: [0, 0, 0.6] },
      { id: "battery", name: "battery", lift: [0, 0, 0.3] },
      { id: "board", name: "board", lift: [0, 0, 0.3] },
      { id: "camera", name: "camera", lift: [0, 0, 0.3] },
    ],
    view: { yaw: -0.4, pitch: 0.3, tilt: 0, roll: 0 },
    reveal: { kind: "cut", n1: [0, 0, 1], d1: 0, n2: [1, 0, 0], from: 0.62, to: -0.12, line: [[-0.12, -1.02, 0.07], [-0.12, 1.1, 0.07]] },
    sheet: { size: "100k+", dim: [[-0.5, -0.98, 0.07], [0.5, -0.98, 0.07], [0, -0.56, 0]] },
    centres: [[0.22, 0.78, 0.07, 0.1]],
  },
  reelhouse: {
    model: reelhouse,
    parts: [
      { id: "back", name: "flange", lift: [0, 0, 0] },
      { id: "film", name: "film", lift: [0.25, 0.08, -0.4] },
      { id: "hub", name: "hub", lift: [0.25, 0.08, -0.4] },
      { id: "front", name: "flange", lift: [0.5, 0.16, -0.8] },
    ],
    view: { yaw: -0.42, pitch: 0.36, tilt: 0, roll: 0 },
    reveal: { kind: "open", axis: [[-0.12, -0.05, 0.3], [0.62, 0.22, -1.1]] },
    sheet: { size: "200+ reels", dim: [[-1, 0, 0.05], [1, 0, 0.05], [0, -1.32, 0]] },
    centres: [[0, 0, 0.05, 1.1]],
  },
  retake: {
    model: retake,
    parts: [
      { id: "slate", name: "slate", lift: [0, 0, 0] },
      { id: "bar", name: "bar", lift: [0, 0.12, 0] },
      { id: "clapper", name: "clapper", lift: [0.05, 0.32, 0.08] },
    ],
    view: { yaw: -0.4, pitch: 0.36, tilt: 0, roll: 0 },
    reveal: { kind: "open", axis: [[0.98, 0.75, 0.05], [0.98, 1.4, 0.05]] },
    sheet: { size: "take 2", dim: [[-0.92, -0.72, 0.05], [0.92, -0.72, 0.05], [0, -0.42, 0]] },
    centres: [],
  },
  cospray: {
    model: cospray,
    parts: [
      { id: "valve", name: "valve", lift: [0, 0.5, 0] },
      { id: "tube", name: "dip tube", lift: [0, 0, 0.6] },
      { id: "ball", name: "ball", lift: [0, 0, 0.9] },
    ],
    view: { yaw: -0.4, pitch: 0.3, tilt: 0, roll: 0 },
    reveal: { kind: "cut", n1: [0, 0, 1], d1: 0, n2: [1, 0, 0], from: 0.45, to: -0.06, line: [[-0.06, -0.76, 0.34], [-0.06, 0.62, 0.34]] },
    sheet: { size: "36 h build", dim: [[-0.34, -0.72, 0.34], [0.34, -0.72, 0.34], [0, -0.48, 0]] },
    centres: [[0, 0.74, 0, 0.22]],
  },
  backline: {
    model: backline,
    parts: [
      { id: "slab", name: "slab", lift: [0, 0, 0.5] },
      { id: "fire", name: "fire 2–3", lift: [0, 0, 0.8] },
      { id: "caller", name: "caller", lift: [0, 0, 1.0] },
    ],
    view: { yaw: -0.42, pitch: 0.34, tilt: 0, roll: 0 },
    reveal: { kind: "cut", n1: [0, 0, 1], d1: 0, n2: [1, 0, 0], from: 0.75, to: -0.1, line: [[-0.1, -1.04, 0.42], [-0.1, 1.15, 0.42]] },
    sheet: { size: "40 on hold", dim: [[-0.62, -1, 0.42], [0.62, -1, 0.42], [0, -0.55, 0]] },
    centres: [],
  },
};

function pack(f, parts) {
  const flatPts = (pts) => pts.flatMap((p) => p.map(r3));
  const line = LINES[f.line] ?? 0;
  const part = f.part ? parts.findIndex((p) => p.id === f.part) : -1;
  if (f.mark) return { m: flatPts(f.mark), l: line, ...(part >= 0 && { part }), ...(f.always && { a: 1 }) };
  const mid = f.pts.reduce((a, p) => a.map((v, i) => v + p[i] / f.pts.length), [0, 0, 0]);
  const tone = typeof f.tone === "function" ? f.tone(mid) : f.tone;
  return {
    p: flatPts(f.pts),
    l: line,
    ...(f.cut && { c: flatPts(f.cut) }),
    ...(tone >= 0.75 && !f.hole && { h: 1 }),
    ...(f.always && { a: 1 }),
    ...(f.inside && { i: 1 }),
    ...(f.s !== undefined && { s: f.s, ch: f.ch ?? 0 }),
    ...(f.inner && { v: 1 }),
    ...(part >= 0 && { part }),
    ...(f.kids?.length && { k: f.kids.map((k) => pack(k, parts)) }),
  };
}

export function blueprint(name) {
  const s = SPEC[name];
  return {
    items: s.model().map((f) => pack(f, s.parts)),
    parts: s.parts.map(({ name: label, lift }) => ({ name: label, lift })),
    view: s.view,
    reveal: s.reveal,
    dim: { a: s.sheet.dim[0], b: s.sheet.dim[1], off: s.sheet.dim[2] },
    size: s.sheet.size,
    centres: s.centres,
  };
}

export const NAMES = Object.keys(SPEC);
