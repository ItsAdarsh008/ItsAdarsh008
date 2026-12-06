// Each project's blueprint as SVG markup, drawn by the site's own renderer
// (blueprint-draw.ts, copied unchanged) the way BlueprintSvg draws a deck card:
// at rest with its cue, then the peek, the section sweeping open and shut.
//
//   node scripts/blueprint/render.mts  →  scripts/blueprint/out/<name>.json

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { type Blueprint, callouts, draw, fitAt, fitFor, type Pose, sidesFor } from "./blueprint-draw.ts";
import { blueprint, NAMES } from "./projects.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(HERE, "out");
fs.mkdirSync(OUT, { recursive: true });

const WIDTH = [0, 0.35, 0.5, 0.75, 1.15];
const MONO = "M,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace";
const WHOLE: [number, number, number, number] = [24, 30, 176, 150];
const PEEK = 0.62;
/** drawings that only sit still (the talk card's arm, the parts drawer), framed tighter */
const STILL = new Set(["arm", "part_remotion", "part_look", "part_honk", "part_card", "part_pad"]);
const TIGHT: [number, number, number, number] = [16, 16, 184, 184];
/** how far a card opens when it peeks: far enough, for the floor bot, that its parts are named as the site's side view names them */
const PEEK_BY: Record<string, number> = { microbots: 1, microbot_v1: 1 };

function roomFor(names: string[]) {
  if (!names.length) return { size: 9, apart: WHOLE };
  const longest = Math.max(...names.map((n) => n.length));
  const size = Math.min(11, Math.max(7, 47 / (longest * 0.6)));
  const margin = longest * 0.6 * size + 11;
  return { size, apart: [margin, 16, 200 - margin, 180] as [number, number, number, number] };
}

const fade = (from: number, to: number, x: number) => Math.min(1, Math.max(0, (x - from) / (to - from)));

/** drawings whose parts spread to the edges: their names go in the clear band under them, not beside the parts */
const NAMES_BELOW: Record<string, number> = { microbot_v1: 132 };
/** the drawing being rendered, so its rules can be looked up by name */
let drawing = "";

/** one pose of a blueprint, as BlueprintSvg would draw it (less the names, which only come fully open) */
function frame(bp: Blueprint, pose: Pose, fits: ReturnType<typeof fitFor>, id: string, plot: boolean, nameSize = 9, still = false, thin = 1) {
  const f = draw(bp, pose, fitAt(fits, pose.open, pose.cut));
  const shut = 1 - fade(0.05, 0.45, Math.max(pose.open, pose.cut));
  const ink = plot ? ' class="bp-ink" pathLength="1"' : "";
  const late = plot ? ' class="bp-late"' : "";
  const out: string[] = ['<g stroke-linejoin="round" stroke-linecap="round">'];
  for (const op of f.ops) {
    const w = WIDTH[op.line] * thin;
    if (op.kind === "face" || op.kind === "cap") out.push(`<path fill="#f2f2f2" fill-rule="evenodd" d="${op.d}"/>`);
    if (op.hatch > 0) out.push(`<path fill="url(#${id}${op.hatch === 2 ? "b" : ""})" fill-opacity="${op.kind === "cap" ? 0.75 : 0.55}" fill-rule="evenodd" d="${op.d}"/>`);
    if (w > 0 && op.kind !== "cap") out.push(`<path${ink} fill="none" stroke="currentColor" stroke-width="${w}"${op.kind === "mark" ? ' stroke-opacity="0.7"' : ""} d="${op.d}"/>`);
  }
  out.push("</g>");
  if (shut > 0 && !still) {
    out.push(`<g${late} fill="none" stroke="currentColor" stroke-width="0.4" stroke-opacity="${(0.4 * shut).toFixed(3)}" stroke-dasharray="2 1.6">${f.hidden.map((d) => `<path d="${d}"/>`).join("")}</g>`);
    out.push(`<g opacity="${shut.toFixed(3)}">`);
    if (f.centres) out.push(`<path${late} d="${f.centres}" fill="none" stroke="currentColor" stroke-width="0.35" stroke-opacity="0.7" stroke-dasharray="6 1.5 1 1.5"/>`);
    out.push(`<g stroke="currentColor" stroke-width="0.4"><path${ink} d="${f.dim.ext}${f.dim.line}" fill="none"/><path${late} d="${f.dim.arrows}" fill="currentColor" stroke="none"/></g>`);
    out.push(`<text${late} x="${f.dim.x.toFixed(1)}" y="${f.dim.y.toFixed(1)}" transform="rotate(${f.dim.angle.toFixed(1)} ${f.dim.x.toFixed(1)} ${f.dim.y.toFixed(1)}) translate(0 7.5)" style="font-family:${MONO}" font-size="10" text-anchor="middle" dominant-baseline="middle" fill="currentColor" fill-opacity="0.75">${bp.size}</text>`);
    if (bp.reveal.kind !== "cut") out.push(`<g${late}><path class="bp-march" d="${f.cue.line}" fill="none" stroke="currentColor" stroke-width="0.9" stroke-dasharray="9 2 1.5 2" stroke-linecap="round"/><path d="${f.cue.arrows}" fill="currentColor" stroke="currentColor" stroke-width="0.7"/>`);
    if (bp.reveal.kind !== "cut") out.push("</g>");
    out.push("</g>");
  }
  const apart = fade(0.7, 0.95, pose.open);
  if (apart > 0) {
    const sides = sidesFor(bp, "open") ?? new Map();
    if (drawing === "microbot_v1") {
      // on the right the ball's leader runs under the arm's, so its name goes under the arm's
      // its parts, in the order the model lists them: ball, port, left arm, right arm
      sides.set(2, { left: true, order: 0 });
      sides.set(1, { left: true, order: 1 });
      sides.set(3, { left: false, order: 0 });
      sides.set(0, { left: false, order: 1 });
    }
    const names = callouts(f, bp.parts.map((p) => p.name), { size: nameSize, sides, top: NAMES_BELOW[drawing] ?? 12 });
    out.push(`<g opacity="${apart.toFixed(2)}" style="font-family:${MONO}" font-size="${nameSize.toFixed(1)}" font-weight="600" fill="currentColor">`);
    for (const n of names) out.push(`<path d="${n.leader}" fill="none" stroke="currentColor" stroke-width="0.4" stroke-opacity="0.8"/><circle cx="${n.ax}" cy="${n.ay}" r="0.9"/><text x="${n.x}" y="${n.y}" text-anchor="${n.end}" letter-spacing="0.4">${n.name}</text>`);
    out.push("</g>");
  }
  if (bp.reveal.kind === "cut") {
    const cutOpen = fade(0.45, 0.62, pose.cut);
    if (cutOpen > 0) out.push(`<text x="100" y="194" opacity="${cutOpen.toFixed(2)}" style="font-family:${MONO}" font-size="9" text-anchor="middle" fill="currentColor" letter-spacing="1.2">SECTION</text>`);
  }
  return out.join("");
}

/** the faint drafting grid and the two hatch patterns, as Static draws them */
function statics(id: string) {
  const pats = [45, -45]
    .map((deg, i) => {
      const s = (i ? 2.4 : 3);
      return `<pattern id="${id}${i ? "b" : ""}" width="${s}" height="${s}" patternUnits="userSpaceOnUse" patternTransform="rotate(${deg})"><path d="M0 0V${s}" stroke="currentColor" stroke-width="0.45"/></pattern>`;
    })
    .join("");
  const grid = Array.from({ length: 19 }, (_, i) => (i + 1) * 10)
    .map((v) => `<path d="M${v} 0V200M0 ${v}H200" stroke-opacity="${v % 50 === 0 ? 0.13 : 0.06}"/>`)
    .join("");
  return `<defs>${pats}</defs><g stroke="currentColor" stroke-width="0.3">${grid}</g>`;
}

for (const name of NAMES) {
  const bp = blueprint(name) as Blueprint;
  const room = roomFor(bp.parts.map((p) => p.name));
  const fits = fitFor(bp, STILL.has(name) ? TIGHT : WHOLE, room.apart);
  const id = `h${name.slice(0, 3)}`;
  drawing = name;
  const kind = bp.reveal.kind;
  // the peek, eased along a half cosine the way the site glides it
  const steps = 7;
  const depth = PEEK_BY[name] ?? PEEK;
  const at = (k: number) => depth * (1 - Math.cos(Math.PI * k)) / 2;
  const pose = (v: number): Pose => ({ yaw: 0, pitch: 0, open: kind === "open" ? v : 0, cut: kind === "cut" ? v : 0 });
  const peek = STILL.has(name) ? [] : Array.from({ length: steps }, (_, i) => frame(bp, pose(at((i + 1) / steps)), fits, id, false, room.size));
  const doc = {
    statics: statics(id),
    rest: frame(bp, pose(0), fits, id, true, room.size, STILL.has(name)),
    peek,
  };
  fs.writeFileSync(path.join(OUT, `${name}.json`), JSON.stringify(doc));
  console.log(name, (JSON.stringify(doc).length / 1024).toFixed(0), "KB");
}
