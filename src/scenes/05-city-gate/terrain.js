import {CONFIG} from '../../paper/core/config.js';
import {
  MARKET_LEFT,
  road as marketRoad,
  marketPaper,
  DITCH_Z,
} from '../04-riverside-market/terrain.js';

export const GATE_SEAM_X = MARKET_LEFT; // -132.2
export const GATE_LEFT = -157.2;        // 25.0u = 4600 px @ 184 px/u

export const gatePaper = {
  left: GATE_LEFT,
  right: GATE_SEAM_X,
  top: marketPaper.top,
  bottom: marketPaper.bottom,
  trim: marketPaper.trim,
};

function ramp(t) {
  const k = Math.min(1, Math.max(0, t));
  return k * k * (3 - 2 * k);
}

function sampleCurve(pts, tVal) {
  if (tVal <= pts[0][0]) return pts[0][1];
  if (tVal >= pts.at(-1)[0]) return pts.at(-1)[1];
  let i = 1;
  while (i < pts.length - 1 && tVal > pts[i][0]) i++;
  const a = pts[i - 1], b = pts[i];
  const t = (tVal - a[0]) / (b[0] - a[0]);
  const w = 0.55 * t + 0.45 * ramp(t);
  return a[1] + (b[1] - a[1]) * w;
}

function sampleCurveDesc(pts, x) {
  if (x >= pts[0][0]) return pts[0][1];
  if (x <= pts.at(-1)[0]) return pts.at(-1)[1];
  let i = 1;
  while (i < pts.length - 1 && x < pts[i][0]) i++;
  const a = pts[i - 1], b = pts[i];
  const t = (x - a[0]) / (b[0] - a[0]);
  const w = 0.55 * t + 0.45 * ramp(t);
  return a[1] + (b[1] - a[1]) * w;
}

// ---- Curved S-Arc City Moat (弧形护城河：桥北先宽展成湾，再弧形折向西北延伸至城墙北侧) ----------
// Receives the Ch04 drainage ditch at (GATE_SEAM_X, DITCH_Z = -2.65), widens into a gentle curved
// basin north of the bridge, and sweeps in a graceful NW arc toward the north flank of the city wall.
const moatEastPts = [
  [-10.2, -140.5],
  [-7.2,  -138.34],
  [-4.6,  -137.52],
  [-2.2,  -137.26],
  [ 0.4,  -137.7],
  [ 2.4,  -137.4],
  [ 6.0,  -136.5],
  [ 10.2, -135.4],
];

const moatWestPts = [
  [-10.2, -145.5],
  [-7.2,  -143.45],
  [-4.6,  -142.75],
  [-2.2,  -142.35],
  [ 0.4,  -142.0],
  [ 2.4,  -141.5],
  [ 6.0,  -140.7],
  [ 10.2, -139.6],
];

export function moatEastBank(z) { return sampleCurve(moatEastPts, z); }
export function moatWestBank(z) { return sampleCurve(moatWestPts, z); }
export function westLaneX(z) { return moatWestBank(z) - 2.17; }

// ---- Flat Timber Moat Bridge Contract (护城河平桥) ---------------------------------------------
export const MOAT_BRIDGE_CENTER = {x: -139.55, z: 1.65};
export const MOAT_BRIDGE_HALF_LEN = 2.65; // x in [-142.20, -136.90]
export const MOAT_BRIDGE_HALF_W = 1.48;   // structural width 2.96u
export const MOAT_BRIDGE_WALK_W = 1.02;   // walkable clearance inside railings
export const MOAT_BRIDGE_Y = 0.36;        // gentle elevated flat timber deck

// Match the top edges of the Blender planks on both approaches.
const rampSegments = 8;
const rampRun = .65;
const flatHalf = MOAT_BRIDGE_HALF_LEN - rampRun;
const deckSections = [{left: -flatHalf, right: flatHalf, y: MOAT_BRIDGE_Y, slope: 0}];
for (let i = 0; i < rampSegments; i++) {
  const a = flatHalf + rampRun * i / rampSegments;
  const b = flatHalf + rampRun * (i + 1) / rampSegments;
  const ya = MOAT_BRIDGE_Y - (MOAT_BRIDGE_Y - .012) * ramp(i / rampSegments);
  const yb = MOAT_BRIDGE_Y - (MOAT_BRIDGE_Y - .012) * ramp((i + 1) / rampSegments);
  const slope = (yb - ya) / (b - a);
  deckSections.push({left: a, right: b, y: ya, slope}, {left: -b, right: -a, y: yb, slope: -slope});
}

export function moatBridgeDeckY(x) {
  const dx = x - MOAT_BRIDGE_CENTER.x;
  for (const section of deckSections) {
    if (dx >= section.left && dx <= section.right) return section.y + section.slope * (dx - section.left);
  }
  return .012;
}

export function onMoatBridge(x, z, margin = 0) {
  return (
    Math.abs(x - MOAT_BRIDGE_CENTER.x) <= MOAT_BRIDGE_HALF_LEN + margin &&
    Math.abs(z - MOAT_BRIDGE_CENTER.z) <= MOAT_BRIDGE_WALK_W + margin
  );
}

// ---- Battered City Wall & Square-Lintel Gate Arch Contract (汴京城墙与城门洞) -------------------
// Diagonal NW -> SE wall matching 05-04-city-gate-tower.png
export const GATE_CENTER = {x: -147.8, z: 0.85};
export const GATE_WALL_SLOPE = 0.24; // x_wall(z) = GATE_CENTER.x + GATE_WALL_SLOPE * (z - GATE_CENTER.z)
export const GATE_WALL_YAW = Math.atan2(GATE_WALL_SLOPE, 1); // ~0.2355 rad
export const GATE_ARCH_HALF_W = 1.25; // passable gate opening z in [-0.40, +2.10]

export function wallCenterX(z) {
  return GATE_CENTER.x + GATE_WALL_SLOPE * (z - GATE_CENTER.z);
}

// The feeder, its painted banks and the walkable shore share the same outline.
export function feederZ(x) {
  return DITCH_Z - 1.22 * ramp((GATE_SEAM_X - x) / 4.4);
}

export function feederHalfWidth(x) {
  return .22 + .58 * ramp((GATE_SEAM_X - x - 2.75) / 2.8);
}

export function dryLand(x, z) {
  let dEast = x - moatEastBank(z);
  if (x <= GATE_SEAM_X + .1 && dEast >= -.2) {
    dEast = Math.min(dEast, Math.abs(z - feederZ(x)) - feederHalfWidth(x));
  }
  const dWest = moatWestBank(z) - x;
  return Math.max(dEast, dWest);
}

// ---- Main Street Curve (seamless from Ch04 -> Moat Bridge -> City Gate Arch -> Inner City) -----
const seamRoadZ = marketRoad(GATE_SEAM_X); // ~0.75

const roadPts = [
  [GATE_SEAM_X, seamRoadZ],
  [-134.8, 1.35], // 05-01 east moat approach past big ox-cart & bamboo canopy
  [-136.9, 1.65], // 05-03 moat bridge east ramp
  [-142.2, 1.65], // 05-03 moat bridge west ramp
  [-144.6, 1.18], // 05-04 outer gate approach
  [-147.8, 0.85], // 05-04 center of city gate arch passage
  [-151.8, 0.78], // 05-05 inner gate & eastbound Bactrian camel caravan
  [-155.0, 0.75], // 05-06 inner tax office & bow-testing artisan
  [GATE_LEFT, 0.75], // seamless handoff to Chapter 06 Sunyang Zhengdian
];

export function road(x) { return sampleCurveDesc(roadPts, x); }

const probe = 0.42;

export function waterClearance(x, z) {
  // On the Moat Bridge: railings bound the walkway, overriding the moat water underneath!
  const dx = Math.abs(x - MOAT_BRIDGE_CENTER.x);
  if (dx <= MOAT_BRIDGE_HALF_LEN + 0.15) {
    const railSpace = MOAT_BRIDGE_WALK_W - Math.abs(z - MOAT_BRIDGE_CENTER.z);
    if (railSpace > -0.05) {
      if (dx <= MOAT_BRIDGE_HALF_LEN - 0.15) return Math.min(probe, railSpace);
      const d = dryLand(x, z);
      return Math.max(Math.min(probe, railSpace), d > 0 ? Math.min(probe, d) : railSpace);
    }
  }
  const d = dryLand(x, z);
  if (d <= 0) return d;
  return Math.min(probe, d);
}

export const bounds = {left:gatePaper.left, right:gatePaper.right, top:gatePaper.top, bottom:gatePaper.bottom};

export function createCityGatePath() {
  const obstacles = [];
  const dynamicObstacles = [];
  const radius = CONFIG.player.radius;

  function addCircle(x, z, r) {
    obstacles.push((u, v) => Math.hypot(u - x, v - z) - r);
  }
  function addDynamicCircle(getPos, r) {
    dynamicObstacles.push((u, v) => {
      const p = getPos();
      return Math.hypot(u - p.x, v - p.z) - r;
    });
  }
  function addBox(x, z, w, h, angle = 0, center = {x,z}) {
    const c = Math.cos(angle), s = Math.sin(angle);
    obstacles.push((u, v) => {
      const a = Math.abs((u - center.x) * c - (v - center.z) * s) - w;
      const b = Math.abs((u - center.x) * s + (v - center.z) * c) - h;
      return Math.max(a, b);
    });
  }

  function interiorClearance(x, z) {
    let space = waterClearance(x, z);
    for (const dist of obstacles) space = Math.min(space, dist(x, z));
    for (const dist of dynamicObstacles) space = Math.min(space, dist(x, z));
    return space;
  }

  function clearance(x, z) {
    const frame = Math.min(x - bounds.left, z - bounds.top, bounds.bottom - z);
    return Math.min(frame, interiorClearance(x, z));
  }

  const isWalkable = (x, z) => clearance(x, z) >= radius;

  function heightAt(x, z) {
    if (onMoatBridge(x, z, 0.25)) return moatBridgeDeckY(x);
    return 0.012;
  }

  function nearRoad(x, z) {
    if (onMoatBridge(x, z, 0.2)) return true;
    return x <= GATE_SEAM_X + 0.5 && x >= GATE_LEFT && Math.abs(z - road(x)) <= 1.05;
  }

  function surfaceAt(x, z) {
    if (onMoatBridge(x, z, 0)) return 'bridge';
    if (dryLand(x, z) < 0) return 'water';
    const alongShops = z >= -6.9 && z <= 1.1 && Math.abs(x - westLaneX(z)) <= .63;
    return nearRoad(x, z) || alongShops ? 'path' : 'grass';
  }

  function pick(x, z) {
    return isWalkable(x, z) ? {x, z} : null;
  }

  function pickElevatedRay({origin: o, direction: d}) {
    if (!(d.y < 0) || !(o.y > 0)) return null;
    // The first hit can be on a sloping plank. A single horizontal plane
    // displaces oblique taps towards the bridge centre at either landing.
    let nearest = Infinity;
    for (const {left, right, y, slope} of deckSections) {
      const rate = d.y - slope * d.x;
      if (rate >= 0) continue;
      const t = (y + slope * (o.x - MOAT_BRIDGE_CENTER.x - left) - o.y) / rate;
      if (t < 0 || t >= nearest) continue;
      const x = o.x + t * d.x, z = o.z + t * d.z;
      const dx = x - MOAT_BRIDGE_CENTER.x;
      if (dx < left - 1e-8 || dx > right + 1e-8 || !onMoatBridge(x, z, .05)) continue;
      nearest = t;
    }
    return Number.isFinite(nearest) ? pick(o.x + nearest * d.x, o.z + nearest * d.z) : null;
  }

  function pickRay(ray) {
    const br = pickElevatedRay(ray);
    if (br) return br;
    const {origin: o, direction: d} = ray;
    if (!(d.y < 0) || !(o.y > 0)) return null;
    const t = (0.012 - o.y) / d.y;
    if (t < 0) return null;
    return pick(o.x + t * d.x, o.z + t * d.z);
  }

  function along({x, z}, dir) {
    if (!dir || (x <= bounds.left + radius + 0.012 && dir < 0)) return {x: 0, z: 0};
    if (!nearRoad(x, z)) return {x: dir, z: 0};
    const dz = dir * (road(x + 0.04) - road(x - 0.04)) / 0.08 + (road(x) - z) * 1.9;
    const len = Math.hypot(1, dz);
    return {x: dir / len, z: dz / len};
  }

  return {
    bounds,
    addCircle,
    addDynamicCircle,
    addBox,
    interiorClearance,
    clearance,
    isWalkable,
    heightAt,
    surfaceAt,
    pick,
    pickElevatedRay,
    pickRay,
    along,
    nearRoad,
  };
}
