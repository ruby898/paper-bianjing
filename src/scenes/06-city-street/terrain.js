import {scrollFrame} from '../../scroll-layout.js';
import {CONFIG} from '../../paper/core/config.js';
import {GATE_LEFT, gatePaper, road as gateRoad} from '../05-city-gate/terrain.js';

export const STREET_LEFT = scrollFrame.left;
export const STREET_SEAM_X = GATE_LEFT;
export const streetPaper = {...gatePaper, left: STREET_LEFT, right: STREET_SEAM_X};
export const crossing = -167.8;

// The southern mouth widens toward the carts, then narrows past the stalls.
export const crossStreet = [
  [crossing,-9.9,1.03],[crossing,.25,1.13],[crossing-.87,3.8,1.97],
  [crossing-1.58,6.2,2.46],[crossing-1.53,7.35,2.17],[crossing-1.44,9.6,1.88],
];
function onCrossStreet(x,z){
  for(let i=1;i<crossStreet.length;i++){
    const [x1,z1,r1]=crossStreet[i];
    if(z>z1)continue;
    const [x0,z0,r0]=crossStreet[i-1];
    const t=(z-z0)/(z1-z0);
    return Math.abs(x-(x0+(x1-x0)*t))<=r0+(r1-r0)*t;
  }
  return false;
}

export function road(x) {
  if (x >= STREET_SEAM_X) return gateRoad(x);
  const t = Math.min(1, (STREET_SEAM_X - x) / 23);
  return gateRoad(STREET_SEAM_X) - .44 * t * t * (3 - 2 * t);
}

export const bounds = {left:streetPaper.left, right:streetPaper.right, top:streetPaper.top, bottom:streetPaper.bottom};

export function createStreetPath() {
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
  function addBox(x, z, w, h, angle = 0) {
    const c = Math.cos(angle), s = Math.sin(angle);
    obstacles.push((u, v) => {
      const a = Math.abs((u - x) * c - (v - z) * s) - w;
      const b = Math.abs((u - x) * s + (v - z) * c) - h;
      return Math.max(a, b);
    });
  }

  function interiorClearance(x, z) {
    let space = Infinity;
    for (const dist of obstacles) space = Math.min(space, dist(x, z));
    for (const dist of dynamicObstacles) space = Math.min(space, dist(x, z));
    return space;
  }

  function clearance(x, z) {
    const frame = Math.min(x - bounds.left, z - bounds.top, bounds.bottom - z);
    return Math.min(frame, interiorClearance(x, z));
  }

  const isWalkable = (x, z) => clearance(x, z) >= radius;

  const heightAt = () => .012;
  const nearRoad = (x,z) => Math.abs(z-road(x)) <= 1.1;
  const surfaceAt = (x,z) => nearRoad(x,z) || onCrossStreet(x,z) ? 'path' : 'grass';
  const pick = (x,z) => isWalkable(x,z) ? {x,z} : null;
  function pickRay({origin:o, direction:d}) {
    if (d.y >= 0 || o.y < heightAt()) return null;
    const t = (heightAt()-o.y)/d.y;
    return pick(o.x+t*d.x, o.z+t*d.z);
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
    pickRay,
    along,
    nearRoad,
  };
}
