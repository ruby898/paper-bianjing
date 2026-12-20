/**
 * Reusable Northern Song Cut-Paper Townsfolk Spawner.
 *
 * Loads articulated characters from `public/shared/townsfolk.glb` (built by
 * `tools/blender/townsfolk.py`). Each character root `<id>` faces +Z and holds:
 *   <id>_body -> (<id>_head, <id>_sleeve_l, <id>_sleeve_r)
 *   <id>_leg_l, <id>_leg_r
 *
 * Children are wrapped in a ground-level `hinge` group so `stage.add(root, 'townsfolk', false)`
 * folds cleanly like every other cut-paper standee in 纸上汴京.
 */
import {beat} from './rhythm.js';
import * as THREE from 'three';

export const TOWNSFOLK_ROLES = [
  'scholar_blue',
  'scholar_white',
  'merchant_hat',
  'merchant_cap',
  'official_red',
  'official_green',
  'citizen_indigo',
  'citizen_ochre',
  'citizen_cream',
  'citizen_sage',
  'woman_lotus',
  'woman_teal',
  'woman_ochre',
  'elder_cane',
  'elder_robe',
  'child_boy',
  'child_girl',
  'porter_pole',
  'laborer_short',
  'sedan_bearer',
  'waiter_apron',
  'peddler_hat',
  'monk_robe',
  'taoist_robe',
  'fan_stroller',
  'child_drum',
  'child_pinwheel',
  'shop_clerk',
  'wheelwright',
  'boatman',
  'tea_server',
  'lamp_bearer',
  'taoist_whisk',
  'woman_parasol',
  'gift_bearer',
  'boat_tracker',
  'flower_seller',
  'cook_ladle',
  'scribe_scroll',
  'standard_bearer',
  'fish_seller',
];

const STEADY_RIGHT_ARM = new Set([
  'elder_cane',
  'official_red',
  'child_drum',
  'child_pinwheel',
  'shop_clerk',
  'wheelwright',
  'boatman',
  'tea_server',
  'lamp_bearer',
  'taoist_whisk',
  'woman_parasol',
  'gift_bearer',
  'boat_tracker',
  'flower_seller',
  'cook_ladle',
  'scribe_scroll',
  'standard_bearer',
  'fish_seller',
  'woman_ochre',
  'peddler_hat',
]);

const FAN_RIGHT_ARM = new Set([
  'scholar_white',
  'fan_stroller',
]);

/**
 * Spawn an articulated Song townsfolk character from `townsfolk.glb`.
 *
 * @param {THREE.Object3D} glbScene - Loaded `gltf.scene` of `public/shared/townsfolk.glb`
 * @param {object} materials - Shared paper material factory (`materials.paper(...)`)
 * @param {string} role - One of `TOWNSFOLK_ROLES`
 * @param {{ scale?: number, tint?: string | number | THREE.Color | null }} [opts]
 * @returns {{ root: THREE.Group, pose: (phase: number, pace?: number, clock?: number) => void, head: THREE.Object3D | null, body: THREE.Object3D | null, legs: THREE.Object3D[], sleeves: THREE.Object3D[], hinge: THREE.Group }}
 */
export function spawnTownsfolk(glbScene, materials, role, { scale = 1, tint = null } = {}) {
  const source = glbScene.getObjectByName(role);
  if (!source) {
    throw new Error(`Unknown townsfolk role "${role}" in townsfolk.glb`);
  }

  const root = new THREE.Group();
  root.name = role;

  const cloned = source.clone(true);
  cloned.position.set(0, 0, 0);
  cloned.rotation.set(0, 0, 0);
  cloned.scale.set(1, 1, 1);

  const paperOpts = { variant: 'passerby', vary: false };
  if (tint != null) {
    paperOpts.color = tint;
  }
  const mat = materials.paper(paperOpts);

  cloned.traverse((obj) => {
    if (obj.isMesh) {
      obj.material = mat;
      obj.castShadow = true;
      obj.receiveShadow = true;
    }
  });

  // Wrap interior children in a ground-level crease so stage.add(root, 'townsfolk', false) folds cleanly.
  const hinge = new THREE.Group();
  hinge.name = `${role}_hinge`;
  hinge.userData = {
    hinge: true,
    foldAngle: Math.PI / 2,
    flatHeight: 0.043,
    wobble: 0.21,
  };
  for (const child of [...cloned.children]) {
    hinge.add(child);
  }
  root.add(hinge);

  if (scale !== 1) {
    root.scale.setScalar(scale);
  }

  const body = hinge.getObjectByName(`${role}_body`) || null;
  const head = hinge.getObjectByName(`${role}_head`) || null;
  const legL = hinge.getObjectByName(`${role}_leg_l`) || null;
  const legR = hinge.getObjectByName(`${role}_leg_r`) || null;
  const sleeveL = hinge.getObjectByName(`${role}_sleeve_l`) || null;
  const sleeveR = hinge.getObjectByName(`${role}_sleeve_r`) || null;

  const legs = [legL, legR].filter(Boolean);
  const sleeves = [sleeveL, sleeveR].filter(Boolean);

  const bodyRestY = body ? body.position.y : 0.24;
  const legRestY = [legL ? legL.position.y : 0.24, legR ? legR.position.y : 0.24];
  const steadyRight = STEADY_RIGHT_ARM.has(role);
  const fanRight = FAN_RIGHT_ARM.has(role);
  const isElder = role === 'elder_cane' || role === 'elder_robe' || role === 'taoist_whisk';
  const isChild = role.startsWith('child_');
  const strideAmp = isElder ? 0.38 : 0.52;

  const pole=hinge.getObjectByName('porter_pole_bamboo');
  const wheel=hinge.getObjectByName('child_pinwheel_rotor');
  const standing=role==='waiter_apron'||role==='merchant_cap'||role==='merchant_hat';
  // Loaded hands keep their grips. Small movements are at the shoulder,
  // with a quiet interval between strokes, instead of swinging like a walker.
  function pose(phase, pace = 1, clock = 0, open = 1) {
    const p = Math.max(0, Math.min(1, pace));
    const swing = Math.sin(phase) * p;
    const idle=open*(1-p);
    const index=root.userData.listenerIndex;
    const listening=index!==undefined;
    const offset=root.userData.idlePhase??0;
    const t=clock*(1+.07*Math.sin(offset))+offset;
    const reply=listening?beat(clock,9,5.12+(index%6)*.125,1.05+.11*(index%4)):0;
    const nod=idle*(listening?reply:beat(t,7.4,2.7,1.09));
    const work=idle*beat(t,6.38,1.28,2.24);
    let right=0, roll=0, lean=0;
    switch(role){
      case 'tea_server': right=-.19*work; roll=.22*work; lean=.08*work; break;
      case 'cook_ladle': right=-.23*work; roll=.16*work*Math.sin(t*3.2); break;
      case 'wheelwright': right=-.42*idle*beat(t,3.6,.8,.92); lean=.065*idle*beat(t,3.6,1.32,.82); break;
      case 'scribe_scroll':
      case 'shop_clerk': right=-.28*work; lean=.045*work; break;
      case 'boat_tracker': lean=-.085*work; right=-.16*work; break;
      case 'boatman': right=.105*idle*Math.sin(t*1.4); lean=-.44*right; break;
      case 'child_drum': roll=.23*work*Math.sin(11*t); right=-.16*work; break;
      case 'child_pinwheel': right=-.13*work; break;
      case 'lamp_bearer': right=-.115*work; break;
      case 'taoist_whisk': right=-.17*work; roll=-.095*work; break;
      case 'woman_parasol': roll=-.085*work; break;
      case 'standard_bearer': roll=.045*idle*Math.sin(t*1.3); break;
      case 'flower_seller':
      case 'fish_seller': right=-.18*work; lean=.04*work; break;
      case 'gift_bearer':
      case 'official_red': right=-.08*work; lean=.075*work; break;
    }
    if(listening){right=roll=0;lean=.065*nod}
    if(wheel)wheel.rotation.z=(t*3.6+1.15*Math.sin(2*t)+.55*Math.sin(t))%(Math.PI*2);
    if(pole){
      pole.rotation.x=(.045*Math.sin(t*1.68)*idle+.074*Math.sin(2*phase)*p);
      for(const load of pole.children){
        load.rotation.x=-pole.rotation.x+.082*p*Math.sin(phase-.62)+.027*idle*Math.sin(t*1.68-.58);
      }
    }
    const bob = 0.011 * Math.cos(2 * phase) * p + 0.0025 * Math.sin(t * 2.1) * idle;

    if (body) {
      body.position.y = bodyRestY + bob;
      body.rotation.x = (isElder ? 0.05 : 0.035) * p + 0.022 * swing + lean;
      body.rotation.y = -0.055 * swing;
      body.rotation.z = 0.02 * Math.cos(phase) * p;
    }

    if (head) {
      const glance = Math.sin(t * 1.18);
      const attention=listening ? .34 : 1;
      head.rotation.y = (isChild ? 0.32 : 0.18) * glance * (1 - 0.6 * p) * attention * open;
      head.rotation.x = (isChild ? -0.11 : 0) + 0.035 * Math.sin(t * 2.1)*open - 0.024 * swing + .14*nod;
      if(role==='scribe_scroll'||role==='shop_clerk')head.rotation.x+=.19*work;
      if(role==='child_pinwheel'&&!listening)head.rotation.y-=.17*work;
    }

    if (legL) {
      const rx = -strideAmp * swing;
      legL.rotation.x = rx;
      legL.position.y = legRestY[0] * Math.cos(rx) + 0.034 * Math.max(0, Math.cos(phase)) * p;
    }
    if (legR) {
      const rx = strideAmp * swing;
      legR.rotation.x = rx;
      legR.position.y = legRestY[1] * Math.cos(rx) + 0.034 * Math.max(0, -Math.cos(phase)) * p;
    }

    if(role==='sedan_bearer')return; // Hands and the padded yoke stay together.
    if (sleeveL) {
      sleeveL.rotation.x = 0.46 * swing + 0.02 * Math.sin(t * 1.8) * idle;
      if(standing&&!listening)sleeveL.rotation.x-=.58*work;
      sleeveL.rotation.z=standing&&!listening ? .15*work : 0;
    }
    if (sleeveR) {
      if (pole) {
        sleeveR.rotation.x = pole.rotation.x;
      } else if (steadyRight) {
        // The elbow and grip are already posed in the model. Keep loaded hands level.
        sleeveR.rotation.x = -.055 * swing + right;
        sleeveR.rotation.z = roll;
      } else if (fanRight) {
        // Strolling scholar / fan walker: gentle rhythmic fanning motion
        sleeveR.rotation.x = -0.05 - 0.08 * swing - open * (.09+.105*beat(t,5,0,3.4)) * Math.sin(t * 4.1);
      } else {
        sleeveR.rotation.x = -0.46 * swing - 0.02 * Math.sin(t * 1.8) * idle;
      }
    }
  }

  return { root, pose, head, body, legs, sleeves, hinge };
}
