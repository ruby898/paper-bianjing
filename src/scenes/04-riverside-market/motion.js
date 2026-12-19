import * as T from 'three';
import {walker, donkey} from '../01-countryside/caravan.js';
import {foldOpenness} from '../01-countryside/stage.js';
import {spawnTownsfolk} from '../../paper/actors/townsfolk.js';

/**
 * Spawn an articulated walking Song citizen (real moving legs & swinging sleeves).
 * Prefers the shared Blender cut-paper library (`townsfolkAssets`), falling back
 * gracefully to `sharedAssets` caravan walkers (with whips/staffs removed) when absent.
 */
export function addArticulatedWalker({
  sharedAssets,
  townsfolkAssets = null,
  materials,
  stage,
  scenery,
  path,
  role = 'citizen_indigo',
  fallbackRole = 'drover',
  x0,
  z0,
  x1,
  z1,
  speed = 0.44,
  phase = 0,
  scale = 0.94,
  radius = 0.20,
}) {
  let actor = null;
  let isLibrary = false;
  if (townsfolkAssets && townsfolkAssets.getObjectByName(role)) {
    actor = spawnTownsfolk(townsfolkAssets, materials, role, {scale});
    isLibrary = true;
  } else if (sharedAssets && sharedAssets.getObjectByName(fallbackRole)) {
    actor = walker(sharedAssets, materials, fallbackRole);
    for (const s of actor.sleeves) {
      for (const c of [...s.children]) s.remove(c);
    }
    const leaf = new T.Group();
    leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.04, wobble: 0.18};
    for (const child of [...actor.root.children]) leaf.add(child);
    actor.root.add(leaf);
    actor.root.scale.setScalar(scale);
  }
  if (!actor) return null;

  actor.root.position.set(x0, path?.heightAt?.(x0, z0) ?? 0.012, z0);
  scenery.add(actor.root);
  stage.add(actor.root, 'townsfolk', false);
  if (path && radius > 0) {
    path.addDynamicCircle(() => actor.root.position, radius);
  }
  const dist = Math.hypot(x1 - x0, z1 - z0) || 1;
  const rec = {actor, obj: actor.root, x0, z0, x1, z1, dist, speed, phase, walkTime: 0};

  rec.update = (dt, motionTime) => {
    const active = foldOpenness(actor.root);
    rec.walkTime += dt * active;
    const omega = rec.speed / rec.dist;
    const angle = rec.walkTime * omega * Math.PI + rec.phase;
    const cycle = 0.5 - 0.5 * Math.cos(angle);
    const dir = Math.sin(angle) >= 0 ? 1 : -1;
    const x = T.MathUtils.lerp(rec.x0, rec.x1, cycle);
    const z = T.MathUtils.lerp(rec.z0, rec.z1, cycle);
    actor.root.position.set(x, path?.heightAt?.(x, z) ?? 0.012, z);
    actor.root.rotation.y = Math.atan2((rec.x1 - rec.x0) * dir, (rec.z1 - rec.z0) * dir);
    const stridePace = active * Math.min(1, Math.abs(Math.sin(angle)) * 2.4 + 0.15);
    actor.pose(rec.walkTime * 6.4 + rec.phase, stridePace, motionTime);
    if (!isLibrary) {
      const swing = Math.sin(rec.walkTime * 6.4 + rec.phase) * stridePace;
      actor.sleeves[0].rotation.x = 0.52 * swing;
      actor.sleeves[1].rotation.x = -0.52 * swing;
    }
  };
  rec.update(0, 0);
  return rec;
}

/**
 * Spawn a standing/gesturing Song citizen from the shared cut-paper library
 * with subtle idle breathing/fanning/sway (zero sliding).
 */
export function addPosedTownsfolk({
  townsfolkAssets,
  materials,
  stage,
  scenery,
  path,
  role,
  x,
  z,
  yaw = 0,
  scale = 0.96,
  radius = 0.18,
  phase = 0,
}) {
  if (!townsfolkAssets || !townsfolkAssets.getObjectByName(role)) return null;
  const actor = spawnTownsfolk(townsfolkAssets, materials, role, {scale});
  actor.root.position.set(x, path?.heightAt?.(x, z) ?? 0.012, z);
  actor.root.rotation.y = yaw;
  scenery.add(actor.root);
  stage.add(actor.root, 'townsfolk', false);
  if (path && radius > 0) path.addCircle(x, z, radius);
  const rec = {actor, obj: actor.root, yaw, phase};
  rec.update = (_dt, motionTime) => {
    const active = foldOpenness(actor.root);
    actor.pose(phase, 0, motionTime * active);
    actor.root.rotation.y = yaw + Math.sin(motionTime * 1.15 + phase) * 0.035 * active;
  };
  rec.update(0, 0);
  return rec;
}

/**
 * Spawn an articulated walking horse or pack-donkey (real 4-beat stepping hooves, head nod & tail swish).
 */
export function addArticulatedBeast({
  sharedAssets,
  materials,
  stage,
  scenery,
  path,
  bodyType = 'saddle',
  horse = false,
  x0,
  z0,
  x1,
  z1,
  speed = 0.36,
  phase = 0,
  scale = 0.96,
  radius = 0.28,
}) {
  if (!sharedAssets || !sharedAssets.getObjectByName(bodyType + '_body')) return null;
  const actor = donkey(sharedAssets, materials, bodyType, horse);
  const leaf = new T.Group();
  leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.043, wobble: 0.18};
  for (const child of [...actor.root.children]) leaf.add(child);
  actor.root.add(leaf);
  actor.root.scale.setScalar(scale);
  actor.root.position.set(x0, path?.heightAt?.(x0, z0) ?? 0.012, z0);
  scenery.add(actor.root);
  stage.add(actor.root, horse ? 'horse' : 'donkey', false);
  if (path && radius > 0) {
    path.addDynamicCircle(() => actor.root.position, radius);
  }
  const dist = Math.hypot(x1 - x0, z1 - z0) || 1;
  const rec = {actor, obj: actor.root, x0, z0, x1, z1, dist, speed, phase, walkTime: 0};

  rec.update = (dt, motionTime) => {
    const active = foldOpenness(actor.root);
    rec.walkTime += dt * active;
    const omega = rec.speed / rec.dist;
    const angle = rec.walkTime * omega * Math.PI + rec.phase;
    const cycle = 0.5 - 0.5 * Math.cos(angle);
    const dir = Math.sin(angle) >= 0 ? 1 : -1;
    const x = T.MathUtils.lerp(rec.x0, rec.x1, cycle);
    const z = T.MathUtils.lerp(rec.z0, rec.z1, cycle);
    actor.root.position.set(x, path?.heightAt?.(x, z) ?? 0.012, z);
    actor.root.rotation.y = Math.atan2((rec.x1 - rec.x0) * dir, (rec.z1 - rec.z0) * dir);
    const stridePace = active * Math.min(1, Math.abs(Math.sin(angle)) * 2.4 + 0.15);
    actor.pose(rec.walkTime * 5.8 + rec.phase, stridePace, motionTime);
  };
  rec.update(0, 0);
  return rec;
}
