/**
 * Reusable Northern Song Cut-Paper Vehicle & Ox Spawner / Animator.
 *
 * Clones articulated vehicles from `public/shared/vehicles.glb` (built by
 * `tools/blender/vehicles.py`). All 4 vehicles face local +X and rest cleanly on y = 0:
 *   - `tassel_ox_cart`     (双牛拉流苏穹顶高轮大篷车)
 *   - `parked_tassel_cart` (停放流苏篷车 + 木桶)
 *   - `bamboo_ox_cart`     (东行菱格竹席拱顶双牛篷车)
 *   - `black_sedan`        (黑顶木格窗方轿)
 */

export const VEHICLE_NAMES = [
  'tassel_ox_cart',
  'parked_tassel_cart',
  'bamboo_ox_cart',
  'black_sedan',
];

/**
 * Clone a named Song vehicle from `vehicles.glb`, apply shared flat paper material,
 * and enable cast/receive shadows on all meshes.
 *
 * @param {import('three').Object3D} vehiclesScene - Loaded `gltf.scene` of `public/shared/vehicles.glb`
 * @param {string} name - One of `VEHICLE_NAMES`
 * @param {{ paper: (opts?: object) => import('three').Material }} materials - Shared paper material factory
 * @returns {import('three').Object3D}
 */
export function cloneVehicle(vehiclesScene, name, materials) {
  const source = vehiclesScene.getObjectByName(name);
  if (!source) {
    throw new Error(`Unknown vehicle "${name}" in vehicles.glb`);
  }

  const clone = source.clone(true);
  clone.name = name;
  clone.position.set(0, 0, 0);
  clone.rotation.set(0, 0, 0);
  clone.scale.set(1, 1, 1);

  const mat = materials.paper({ vary: false });
  clone.traverse((child) => {
    if (child.isMesh) {
      child.material = mat;
      child.castShadow = true;
      child.receiveShadow = true;
    }
  });

  return clone;
}

function collectOxAnimHandles(obj) {
  const oxen = [];
  for (const idx of ['1', '2']) {
    let body = null;
    let head = null;
    let tail = null;
    obj.traverse((child) => {
      if (!child.name) return;
      if (child.name.endsWith(`_ox${idx}_body`) || child.name === `ox${idx}_body`) body = child;
      else if (child.name.endsWith(`_ox${idx}_head`) || child.name === `ox${idx}_head`) head = child;
      else if (child.name.endsWith(`_ox${idx}_tail`) || child.name === `ox${idx}_tail`) tail = child;
    });
    if (body || head || tail) {
      oxen.push({
        phase: idx === '1' ? 0.0 : 1.75,
        body,
        bodyRestY: body ? body.position.y : 0,
        bodyRestRz: body ? body.rotation.z : 0,
        head,
        headRestRy: head ? head.rotation.y : 0,
        headRestRz: head ? head.rotation.z : 0,
        tail,
        tailRestRx: tail ? tail.rotation.x : 0,
        tailRestRz: tail ? tail.rotation.z : 0,
      });
    }
  }
  return oxen;
}

/**
 * Subtle idle breathing, head nod, and tail swish for double-ox carts (`tassel_ox_cart` / `bamboo_ox_cart`),
 * strictly gated by `active` (typically `foldOpenness(obj)` in [0, 1]) so folded paper stays still.
 *
 * @param {import('three').Object3D | null} obj - Cloned ox-cart root (or wrapper containing it)
 * @param {number} motionTime - Elapsed animation clock in seconds
 * @param {number} active - Fold openness scalar in [0, 1]
 */
export function animateOxCart(obj, motionTime, active) {
  if (!obj) return;
  const a = Math.max(0, Math.min(1, active || 0));

  let oxen = obj.userData._oxAnim;
  if (!oxen) {
    oxen = collectOxAnimHandles(obj);
    obj.userData._oxAnim = oxen;
  }

  for (const ox of oxen) {
    const t = motionTime + ox.phase;
    if (ox.body) {
      // Gentle slow ox breathing heave
      ox.body.position.y = ox.bodyRestY + 0.0045 * Math.sin(t * 1.45) * a;
      ox.body.rotation.z = ox.bodyRestRz + 0.010 * Math.sin(t * 1.45 - 0.4) * a;
    }
    if (ox.head) {
      // Calm heavy bovine head nod + slight side glance
      ox.head.rotation.z = ox.headRestRz + (0.048 * Math.sin(t * 1.15) + 0.016 * Math.sin(t * 2.3)) * a;
      ox.head.rotation.y = ox.headRestRy + 0.052 * Math.sin(t * 0.72) * a;
    }
    if (ox.tail) {
      // Natural intermittent-feeling tail swish
      ox.tail.rotation.x = ox.tailRestRx + 0.16 * Math.sin(t * 2.6 + 0.35 * Math.sin(t * 0.9)) * a;
      ox.tail.rotation.z = ox.tailRestRz + 0.045 * Math.cos(t * 1.8) * a;
    }
  }
}
