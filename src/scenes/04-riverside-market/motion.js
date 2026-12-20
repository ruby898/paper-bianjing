import {distanceAt,turnAt,yieldToReader} from '../../paper/actors/rhythm.js';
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
  return shuttle(actor,path,{x0,z0,x1,z1,speed,phase,radius},false,isLibrary);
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
  actor.root.userData.idlePhase=phase;
  const rec = {actor, obj: actor.root, yaw, phase};
  let sleeping=false;
  rec.update = (_dt, motionTime) => {
    const active = foldOpenness(actor.root);
    if(!active && sleeping)return;
    sleeping=!active;
    actor.pose(phase,0,motionTime,active);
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
  return shuttle(actor,path,{x0,z0,x1,z1,speed,phase,radius},true,false);
}


function shuttle(actor,path,line,beast,library){
  const {x0,z0,x1,z1,speed,phase,radius}=line;
  const dx=x1-x0,dz=z1-z0;
  const dist=Math.hypot(dx,dz)||1, rate=speed*Math.PI/dist;
  const rec={...line,actor,obj:actor.root,dist,walkTime:0};
  actor.root.userData.idlePhase=phase;
  const heading=Math.atan2(dx,dz);
  let initialized=false,asleep=false;
  rec.update=(dt,time,reader)=>{
    const active=foldOpenness(actor.root);
    if(!active&&asleep)return;
    asleep=!active;
    const sign=Math.sin(rec.walkTime*rate+phase)>=0?1:-1;
    const free=initialized?yieldToReader(actor.root.position,reader,dx*sign,dz*sign,radius):1;
    initialized=true;
    rec.walkTime+=dt*active*free;
    const angle=rec.walkTime*rate+phase;
    const u=.5-.5*Math.cos(angle);
    const x=x0+dx*u,z=z0+dz*u;
    actor.root.position.set(x,path?.heightAt?.(x,z)??.012,z);
    actor.root.rotation.y=heading+Math.PI*(1-turnAt(angle,rate));
    const speedNow=Math.abs(Math.sin(angle))*speed*Math.PI*.5;
    const pace=active*free*T.MathUtils.smoothstep(speedNow,0,beast ? .47 : .55);
    const stride=(beast?1.03:.69)*actor.root.scale.x;
    const step=phase+distanceAt(angle,dist)*(2*Math.PI/stride);
    actor.pose(step,pace,library?time:rec.walkTime,active);
    if(!beast&&!library){
      const swing=Math.sin(step)*pace;
      actor.sleeves[0].rotation.x=.52*swing;
      actor.sleeves[1].rotation.x=-.52*swing;
    }
  };
  rec.update(0,0);
  return rec;
}
