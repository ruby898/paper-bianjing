import {beat} from '../../paper/actors/rhythm.js';
import * as T from 'three';
import {plant, foldOpenness} from '../01-countryside/stage.js';
import {spawnTownsfolk} from '../../paper/actors/townsfolk.js';
import {plantCutPaperTree} from '../../paper/actors/trees.js';
import {
  gatePaper,
  GATE_CENTER,
  GATE_WALL_YAW,
  GATE_ARCH_HALF_W,
  wallCenterX,
  dryLand,
} from './terrain.js';

const GATE_SCALE = 0.82;

function cloneGateAsset(source, name, materials) {
  const src = source?.getObjectByName(name);
  if (!src) throw new Error(`Missing 05-city-gate asset: ${name}`);
  const obj = src.clone(true);
  obj.position.set(0, 0, 0);
  obj.traverse(o => {
    if (!o.isMesh) return;
    o.material = materials.paper({vary: false});
    o.castShadow = o.receiveShadow = true;
  });
  return obj;
}

/** Convert local city_gate_tower coords (lx, lz) into world (wx, wz).
 *  With gateGroup.rotation.y = +GATE_WALL_YAW:
 *    local (0, 0, +1) -> (+sin(yaw), 0, +cos(yaw)) = (+0.2334, 0, +0.9724),
 *    so dx / dz = +tan(yaw) = +0.24 === GATE_WALL_SLOPE! */
function localToWorldXZ(lx, lz) {
  const c = Math.cos(GATE_WALL_YAW);
  const s = Math.sin(GATE_WALL_YAW);
  return {
    x: GATE_CENTER.x + lx * c + lz * s,
    z: GATE_CENTER.z - lx * s + lz * c,
  };
}

export function buildGateTower({
  gltfScene,
  sharedAssets = null,
  treeAssets = null,
  pineAssets = null,
  townsfolkAssets = null,
  materials,
  stage,
  scenery,
  path,
}) {
  const root = new T.Group();
  root.name = 'city-gate-tower-root';
  scenery.add(root);

  // ---- 1. A-Grade Centerpiece Landmark: 汴京城门楼与夯土城墙 ------------------------------------
  const gateGroup = cloneGateAsset(gltfScene, 'city_gate_tower', materials);
  gateGroup.name = 'city_gate_tower';
  gateGroup.position.set(GATE_CENTER.x, 0, GATE_CENTER.z);
  // Verified sign: Three.js +Y rotation maps local +Z -> (+sin(yaw), 0, +cos(yaw)),
  // matching wallCenterX(z) = GATE_CENTER.x + 0.24 * (z - GATE_CENTER.z) exactly.
  gateGroup.rotation.y = GATE_WALL_YAW;
  // Majestic architectural scale (0.82 -> total height ~6.1u, headroom ~2.0u, wall spans [-8.69, +8.69]).
  // Users can press '-' or scroll out (zoom up to 2.5x) to inspect the full gate tower panorama.
  gateGroup.scale.setScalar(GATE_SCALE);
  gateGroup.traverse(o => {
    if (o.userData) o.userData.wobble = 0;
  });
  root.add(gateGroup);

  // ---- 2. NW Upper-Veranda Onlooker (伏栏俯瞰者, attached inside gateGroup) --------------------
  const animatedActors = [];
  if (townsfolkAssets && townsfolkAssets.getObjectByName('scholar_blue')) {
    const onlooker = spawnTownsfolk(townsfolkAssets, materials, 'scholar_blue', {scale: 0.90 / GATE_SCALE});
    // Placed on the NW upper veranda right beside the red-brown balustrade (local y = 3.95)
    onlooker.root.position.set(-1.06, 3.95, -2.55);
    onlooker.root.rotation.y = -Math.PI * 0.62;
    gateGroup.add(onlooker.root);
    animatedActors.push({actor: onlooker, phase: 0.5, baseYaw: -Math.PI * 0.62, amp: 0.035});
  }

  // Match the gate body and the narrower stairs in tools/blender/gate_tower.py.
  // All dimensions below use the model's local axes before the 0.82 scale.
  function block(x, z, halfWidth, halfLength) {
    const center = localToWorldXZ(x * GATE_SCALE, z * GATE_SCALE);
    path.addBox(center.x, center.z, halfWidth * GATE_SCALE, halfLength * GATE_SCALE, GATE_WALL_YAW);
  }
  const towerEnd = 4.04;
  const stairEnd = 8.40;
  const opening = GATE_ARCH_HALF_W / GATE_SCALE;
  const cos = Math.cos(GATE_WALL_YAW);
  const slope = Math.tan(GATE_WALL_YAW);
  for (const side of [-1, 1]) {
    // Open leaves and their projecting ring handles narrow the inner passage.
    block(-.47, side * 1.43, .65, .096);
    block(0, side * (opening + towerEnd) / 2, 1.78, (towerEnd - opening) / 2);
    block(0, side * (towerEnd + stairEnd) / 2, 1.38, (stairEnd - towerEnd) / 2);

    // Continue the stair foot to the paper edge. Cut the outer end flush
    // with the trim so the rotated masonry never protrudes into the margin.
    const edge = side < 0 ? gatePaper.top : gatePaper.bottom;
    const end = (edge - GATE_CENTER.z) / (cos * GATE_SCALE);
    const halfWidth = 0.64;
    const start = side * (stairEnd - 0.06);
    const extension = new T.Group();
    extension.name = side < 0 ? 'wall_north' : 'wall_south';
    gateGroup.add(extension);
    const courses = [
      [0, 0.20, halfWidth, 0x9b927f],
      [0.20, 0.99, 0.59, 0xb6986d],
      [0.99, 1.10, 0.62, 0x837a6a],
    ];
    for (const [bottom, top, width, color] of courses) {
      const geometry = new T.BoxGeometry(width * 2, top - bottom, 1);
      const positions = geometry.attributes.position;
      for (let i = 0; i < positions.count; i++) {
        const outer = positions.getZ(i) * side > 0;
        positions.setZ(i, outer ? end + slope * positions.getX(i) : start);
      }
      geometry.computeVertexNormals();
      const layer = new T.Mesh(geometry, materials.paper({vary: false, color}));
      layer.position.y = (top + bottom) / 2;
      layer.castShadow = layer.receiveShadow = true;
      extension.add(layer);
    }
    // The rotated collision box reaches past the furthest trimmed corner.
    const outside = end + side * slope * halfWidth;
    block(0, (start + outside) / 2, halfWidth, Math.abs(outside - start) / 2);
  }

  // The extension courses and tower must rise as one assembly.
  stage.add(gateGroup, 'city_gate', false);

  // ---- 4. Outer Gate Guards / Clerks Flanking the East (+X) Gate Jambs -------------------------
  // Kept strictly outside the central lane (|worldZ - 0.85| >= 1.45)
  const guardSpecs = [
    {role: 'official_green', lx: 1.82, lz: -1.58, yaw: Math.PI * 0.35, phase: 1.2, scale: 0.96},
    {role: 'laborer_short',  lx: 1.82, lz:  2.15, yaw: Math.PI * 0.68, phase: 2.7, scale: 0.95},
  ];
  for (const g of guardSpecs) {
    if (!townsfolkAssets || !townsfolkAssets.getObjectByName(g.role)) continue;
    const pos = localToWorldXZ(g.lx, g.lz);
    if (Math.abs(pos.z - GATE_CENTER.z) < 1.45) continue;
    const actor = spawnTownsfolk(townsfolkAssets, materials, g.role, {scale: g.scale});
    actor.root.position.set(pos.x, 0.012, pos.z);
    actor.root.rotation.y = g.yaw;
    root.add(actor.root);
    stage.add(actor.root, 'townsfolk', false);
    path.addCircle(pos.x, pos.z, 0.22);
    animatedActors.push({actor, phase: g.phase, baseYaw: g.yaw, amp: 0.042});
  }

  // ---- 5. Perimeter willows Framing North & South Wall Feet ---------------------------------
  // Placed in open dry ground outside the battered wall footprint and clear of the gate mouth.
  const pineSrc = pineAssets?.getObjectByName('moat_pine') || null;
  const willowSpecs = [
    ['old_willow', -146.80, -4.80, 1.08, -0.25], // outer north wall foot
    ['willow',     -144.10,  6.95, 0.85, -0.18], // outer south-mid wall foot
    ['old_willow', -143.55,  8.25, 1.08,  0.28], // outer south wall foot
  ];
  for (const [kind, tx, tz, size, ang] of willowSpecs) {
    if (dryLand(tx, tz) < 0.40) continue;
    // Never overlap the battered wall body + tree canopy radius, or block the gate mouth
    if (Math.abs(tx - wallCenterX(tz)) < 2.55) continue;
    if (Math.abs(tz - GATE_CENTER.z) < 2.40) continue;
    if (treeAssets?.getObjectByName('song_willow')) {
      const variety = kind === 'old_willow' ? 'song_broadleaf' : 'song_willow';
      plantCutPaperTree(stage, treeAssets, materials, variety, tx, tz, size, ang);
    } else if (pineSrc) {
      const rig = cloneGateAsset(pineAssets, 'moat_pine', materials);
      const grp = new T.Group();
      const leaf = new T.Group();
      leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.04, wobble: 0.14, delay: 0.04};
      leaf.add(rig);
      grp.add(leaf);
      grp.position.set(tx, 0.012, tz);
      grp.rotation.y = ang;
      grp.scale.setScalar(size);
      root.add(grp);
      stage.add(grp, 'tree', false);
    } else if (sharedAssets && sharedAssets.getObjectByName(kind)) {
      plant(stage, sharedAssets, materials, kind, tx, tz, size, ang);
    }
    path.addCircle(tx, tz, 0.24);
  }

  // ---- 6. Gentle Live Micro-Motion Update ------------------------------------------------------
  function update(_dt = 0, motionTime = 0, _playerPos = null) {
    for (const item of animatedActors) {
      const open = foldOpenness(item.actor.root);
      const t=motionTime+item.phase;
      item.actor.pose(0,0,t,open);
      const watch=beat(t,10.3,1.6,3.85)-beat(t,10.3,6.6,2.8);
      item.actor.head.rotation.y+=.36*watch*open;
      if(item.actor.root.parent===gateGroup)item.actor.head.rotation.x+=.24*open;
      else item.actor.sleeves[0].rotation.x-=.56*beat(t,10.3,4.63,1.57)*open;
      item.actor.root.rotation.y =
        item.baseYaw + Math.sin(motionTime * 1.15 + item.phase) * item.amp * open;
    }
  }

  update(0, 0, null);

  return {
    root,
    gateGroup,
    update,
  };
}
