/**
 * Reusable Northern Song Cut-Paper Townsfolk Spawner.
 *
 * Loads articulated characters from `public/shared/townsfolk.glb` (built by
 * `tools/blender/townsfolk.py`). Each character root `<id>` faces +Z and holds:
 *   <id>_body -> (<id>_sleeve_l, <id>_sleeve_r)
 *   <id>_leg_l, <id>_leg_r
 *
 * Children are wrapped in a ground-level `hinge` group so `stage.add(root, 'townsfolk', false)`
 * folds cleanly like every other cut-paper standee in 纸上汴京.
 */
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
  'waiter_apron',
  'peddler_hat',
  'monk_robe',
  'taoist_robe',
  'fan_stroller',
];

const STEADY_RIGHT_ARM = new Set([
  'elder_cane',
  'official_red',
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
 * @returns {{ root: THREE.Group, pose: (phase: number, pace?: number, clock?: number) => void, body: THREE.Object3D | null, legs: THREE.Object3D[], sleeves: THREE.Object3D[], hinge: THREE.Group }}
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
  const isElder = role === 'elder_cane' || role === 'elder_robe';
  const strideAmp = isElder ? 0.38 : 0.52;

  function pose(phase, pace = 1, clock = 0) {
    const p = Math.max(0, Math.min(1, pace));
    const swing = Math.sin(phase) * p;
    const bob = 0.011 * Math.cos(2 * phase) * p + 0.0025 * Math.sin(clock * 2.1) * (1 - p);

    if (body) {
      body.position.y = bodyRestY + bob;
      body.rotation.x = (isElder ? 0.05 : 0.035) * p + 0.022 * swing;
      body.rotation.y = -0.055 * swing;
      body.rotation.z = 0.02 * Math.cos(phase) * p;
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

    if (sleeveL) {
      sleeveL.rotation.x = 0.46 * swing + 0.02 * Math.sin(clock * 1.8) * (1 - p);
    }
    if (sleeveR) {
      if (steadyRight) {
        // Holding cane, basket, or court tablet: steady forward carry with gentle cadence
        sleeveR.rotation.x = -0.22 - 0.14 * swing;
      } else if (fanRight) {
        // Strolling scholar / fan walker: gentle rhythmic fanning motion
        sleeveR.rotation.x = -0.36 - 0.16 * swing - 0.12 * Math.sin(clock * 3.4);
      } else {
        sleeveR.rotation.x = -0.46 * swing - 0.02 * Math.sin(clock * 1.8) * (1 - p);
      }
    }
  }

  return { root, pose, body, legs, sleeves, hinge };
}
