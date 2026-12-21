import {turnAt,distanceAt,yieldToReader} from '../../paper/actors/rhythm.js';
import * as T from 'three';
import {addStock, placeStock} from '../../paper/actors/stock.js';
import {plant, foldOpenness} from '../01-countryside/stage.js';
import {donkey} from '../01-countryside/caravan.js';
import {spawnTownsfolk} from '../../paper/actors/townsfolk.js';
import {cloneVehicle, animateOxCart} from '../../paper/actors/vehicles.js';
import {plantCutPaperTree} from '../../paper/actors/trees.js';
import {
  MOAT_BRIDGE_CENTER,
  moatEastBank,
  moatWestBank,
  MOAT_BRIDGE_Y,
  dryLand,
  moatBridgeDeckY,
  onMoatBridge,
  road,
  wallCenterX,
} from './terrain.js';

function cloneAsset(source, name, materials) {
  const src = source.getObjectByName(name);
  if (!src) throw new Error(`Missing Chapter 05 Track A asset: ${name}`);
  const obj = src.clone(true);
  obj.position.set(0, 0, 0);
  obj.traverse(o => {
    if (!o.isMesh) return;
    o.material = materials.paper({vary: false});
    o.castShadow = o.receiveShadow = true;
  });
  return obj;
}

/**
 * Spawn an articulated Song walker whose elevation tracks the moat bridge ramps & deck
 * (`terrain.heightAt(x, z)` -> 0.012 on ground, smoothly rising to 0.36 across the bridge).
 */
function addBridgeWalker({
  townsfolkAssets,
  materials,
  stage,
  scenery,
  path,
  role,
  x0,
  x1,
  zOffset = 0,
  speed = 0.42,
  phase = 0,
  scale = 0.94,
  radius = 0.18,
}) {
  if (!townsfolkAssets || !townsfolkAssets.getObjectByName(role)) return null;
  const actor = spawnTownsfolk(townsfolkAssets, materials, role, {scale});

  const samplePos = t => {
    const x = T.MathUtils.lerp(x0, x1, t);
    const z = road(x) + zOffset;
    const y = path && typeof path.heightAt === 'function'
      ? path.heightAt(x, z)
      : (onMoatBridge(x, z, 0.25) ? moatBridgeDeckY(x) : 0.012);
    return {x, y, z};
  };

  const p0 = samplePos(0.5 - 0.5 * Math.cos(phase));
  actor.root.position.set(p0.x, p0.y, p0.z);
  scenery.add(actor.root);
  stage.add(actor.root, 'townsfolk', false);
  if (path && radius > 0) {
    path.addDynamicCircle(() => actor.root.position, radius);
  }

  actor.root.userData.idlePhase=phase;
  const dist = Math.abs(x1 - x0) || 1;
  const rec = {actor, obj: actor.root, walkTime: 0};

  rec.update = (dt, motionTime,reader) => {
    const active=foldOpenness(actor.root);
    if(!active&&rec.asleep)return;
    rec.asleep=!active;
    const rate=Math.PI*speed/dist;
    const dir=Math.sign((x1-x0)*Math.sin(rec.walkTime*rate+phase));
    const free=yieldToReader(actor.root.position,reader,dir,0,radius);
    rec.walkTime+=dt*active*free;
    const angle=rec.walkTime*rate+phase;
    const cycle=.5-.5*Math.cos(angle);
    const cur=samplePos(cycle),prev=samplePos(Math.max(0,cycle-.015)),next=samplePos(Math.min(1,cycle+.015));
    actor.root.position.set(cur.x,cur.y,cur.z);
    actor.root.rotation.y=Math.atan2(next.x-prev.x,next.z-prev.z)+Math.PI*(1-turnAt(angle,rate));
    const pace=active*free*T.MathUtils.smoothstep(Math.abs(Math.sin(angle)),0,.76);
    actor.pose(distanceAt(angle,dist)*9.6+phase,pace,motionTime,active);
  };

  rec.update(0, 0);
  return rec;
}

/**
 * Spawn a posed Song citizen standing on ground or elevated bridge deck (`y`),
 * with optional forward railing-lean pitch for bridge onlookers.
 */
function addDeckTownsfolk({
  townsfolkAssets,
  materials,
  stage,
  scenery,
  path,
  role,
  x,
  y = 0.012,
  z,
  yaw = 0,
  scale = 0.95,
  radius = 0,
  phase = 0,
  lean = 0,
  foldAngle = Math.PI / 2,
  register = true,
  stance = null,
}) {
  if (!townsfolkAssets || !townsfolkAssets.getObjectByName(role)) return null;
  const actor = spawnTownsfolk(townsfolkAssets, materials, role, {scale});
  actor.root.traverse(o => {
    if (o.userData?.hinge) o.userData.foldAngle = foldAngle;
  });
  actor.root.position.set(x, y, z);
  actor.root.rotation.y = yaw;
  scenery.add(actor.root);
  if (register) stage.add(actor.root, 'townsfolk', false);
  if (path && radius > 0) path.addCircle(x, z, radius);

  actor.root.userData.idlePhase=phase;
  const bodyRestY=actor.body.position.y;
  const rec = {actor, obj: actor.root, yaw, phase, lean};
  rec.update = (_dt, motionTime) => {
    const active = foldOpenness(actor.root);
    actor.pose(phase, 0, motionTime,active);
    actor.root.rotation.y = yaw + Math.sin(motionTime * 1.1 + phase) * 0.04 * active;
    if (actor.body && lean !== 0) {
      actor.body.rotation.x += lean * active;
    }
    if (stance === 'push') {
      // The two grips stay fixed while the labourer glances up the road.
      actor.root.rotation.y = yaw;
      actor.body.position.y=bodyRestY;
      for (const sleeve of actor.sleeves) sleeve.rotation.x = -1.05;
    } else if (stance === 'ride') {
      // Seat the rider astride the saddle rather than standing on its top.
      for (const leg of actor.legs) {
        const side = Math.sign(leg.position.x);
        leg.position.x = side * .087;
        leg.rotation.z = side * .30;
        leg.rotation.x = -.32;
      }
      for (const sleeve of actor.sleeves) sleeve.rotation.x = -.86;
    }
  };
  rec.update(0, 0);
  return rec;
}

export function buildMoatEast({
  gltfScene,
  stock = null,
  sharedAssets = null,
  treeAssets = null,
  townsfolkAssets = null,
  vehiclesAssets = null,
  materials,
  stage,
  scenery,
  path,
}) {
  const root = new T.Group();
  root.name = 'city-gate-moat-east';
  scenery.add(root);

  function placeFoldedAsset(assetName, kind, x, y, z, {
    yaw = 0,
    scale = 1,
    flatHeight = 0.035,
    delay = 0,
    wobble = 0.18,
    box = null,
    circle = 0,
  } = {}) {
    const rig = cloneAsset(gltfScene, assetName, materials);
    const group = new T.Group();
    group.name = `${assetName}_group`;
    const leaf = new T.Group();
    leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight, wobble, delay};
    leaf.add(rig);
    group.add(leaf);
    group.position.set(x, y, z);
    group.rotation.y = yaw;
    if (scale !== 1) group.scale.setScalar(scale);
    root.add(group);
    // CRITICAL: register the world-positioned top-level group so stage.js folds by world X!
    stage.add(group, kind, false);
    if (box) path.addBox(x, z, box[0], box[1], yaw);
    if (circle > 0) path.addCircle(x, z, circle);
    return {group, rig};
  }

  function placeSharedTree(name, x, z, size = 1, angle = 0, collideR = 0.24) {
    if (!sharedAssets || !sharedAssets.getObjectByName(name)) return null;
    if (dryLand(x, z) < 0.45) return null;
    plant(stage, sharedAssets, materials, name, x, z, size, angle);
    if (collideR > 0) path.addCircle(x, z, collideR);
    return true;
  }

  const posedActors = [];

  // ===============================================================================================
  // 1. A-Grade Flat Timber Moat Bridge (05-03 护城河平桥)
  //    Flattens cleanly in place (`foldAngle = 0`, `stage.js` scales Y flat like Ch01 bridge)
  //    and carries all bridge-deck figures & carts inside `bridgeGroup` so nobody falls into water!
  // ===============================================================================================
  const bridgeGroup = new T.Group();
  bridgeGroup.name = 'moat_bridge_group';
  bridgeGroup.position.set(MOAT_BRIDGE_CENTER.x, 0.0, MOAT_BRIDGE_CENTER.z);
  const bridgeRig = cloneAsset(gltfScene, 'moat_bridge', materials);
  const bridgeLeaf = new T.Group();
  bridgeLeaf.userData = {hinge: true, foldAngle: 0, flatHeight: 0, wobble: 0, delay: 0.02};
  bridgeLeaf.add(bridgeRig);
  bridgeGroup.add(bridgeLeaf);
  root.add(bridgeGroup);

  // Solid railing obstacle boxes along north & south edges of the bridge so scholar stays inside deck
  path.addBox(MOAT_BRIDGE_CENTER.x, MOAT_BRIDGE_CENTER.z - 1.44, 2.55, 0.14, 0);
  path.addBox(MOAT_BRIDGE_CENTER.x, MOAT_BRIDGE_CENTER.z + 1.44, 2.55, 0.14, 0);

  // ===============================================================================================
  // 2. Bridge Onlookers, Donkey-Pulled Wheelbarrow, 2 Porters & Donkey Riders (05-02 / 05-03)
  //    Attached inside `bridgeGroup` at local coords & folding INWARD onto the wooden deck!
  // ===============================================================================================
  const bx = wx => wx - MOAT_BRIDGE_CENTER.x;
  const bz = wz => wz - MOAT_BRIDGE_CENTER.z;
  const bridgeDonkeys = [];
  function placeBridgeDonkey(x, y, z, yaw, sc = 0.86, collideR = 0) {
    if (!sharedAssets || !sharedAssets.getObjectByName('saddle_body')) return null;
    const d = donkey(sharedAssets, materials, 'saddle', false);
    const leaf = new T.Group();
    leaf.userData = {hinge: true, foldAngle: 0, flatHeight: 0, wobble: 0, delay: 0.04};
    for (const ch of [...d.root.children]) leaf.add(ch);
    d.root.add(leaf);
    d.root.position.set(bx(x), y, bz(z));
    d.root.rotation.y = yaw;
    d.root.scale.setScalar(sc);
    bridgeGroup.add(d.root);
    if (collideR > 0) path.addCircle(x, z, collideR);
    bridgeDonkeys.push(d);
    return d;
  }

  // 2a. North-railing onlookers in 3 organic clusters — fold INWARD (-Math.PI/2) onto the bridge deck!
  for (const [role, x, z, yaw, ph, sc] of [
    // West pair
    ['citizen_indigo', -140.82, 0.44, Math.PI + 0.14, 0.2, 1.05],
    ['citizen_cream',  -140.42, 0.46, Math.PI - 0.22, 1.0, 1.04],
    // Center-east tight cluster of 4 + child tucked beside them
    ['scholar_white',  -139.26, 0.43, Math.PI + 0.08, 1.8, 1.08],
    ['merchant_cap',   -138.94, 0.45, Math.PI - 0.16, 2.5, 1.06],
    ['citizen_ochre',  -138.62, 0.43, Math.PI + 0.18, 3.3, 1.05],
    ['child_boy',      -138.45, 0.56, Math.PI - 0.10, 4.1, 0.92],
    ['citizen_sage',   -138.28, 0.45, Math.PI - 0.12, 4.6, 1.06],
    // Far-east pair right near east end
    ['woman_teal',     -137.82, 0.44, Math.PI + 0.10, 5.1, 1.04],
    ['citizen_indigo', -137.56, 0.46, Math.PI - 0.18, 5.7, 1.05],
  ]) {
    const a = addDeckTownsfolk({
      townsfolkAssets, materials, stage, scenery: bridgeGroup, path,
      role, x: bx(x), y: MOAT_BRIDGE_Y, z: bz(z), yaw, scale: sc, radius: 0, phase: ph, lean: 0.22,
      foldAngle: -Math.PI / 2, register: false,
    });
    if (a) posedActors.push(a);
  }

  // The baskets belong to the bridge leaf, so they rise with their owners.
  addStock(stock, 'woven_basket', bridgeRig, materials, {
    x: bx(-139.57), y: MOAT_BRIDGE_Y, z: bz(.49), scale: 1.28,
  });
  addStock(stock, 'carrying_box', bridgeRig, materials, {
    x: bx(-140.14), y: MOAT_BRIDGE_Y, z: bz(.47), yaw: -.16, scale: .85,
  });

  // 2b. South-railing onlookers: 5 people clustered tightly — fold INWARD (-Math.PI/2) onto the bridge deck!
  for (const [role, x, z, yaw, ph, sc] of [
    ['merchant_hat',   -140.42, 2.86,  0.14, 0.7, 1.06],
    ['citizen_cream',  -140.06, 2.87, -0.08, 1.5, 1.04],
    ['elder_robe',     -139.68, 2.85,  0.04, 2.3, 1.08],
    ['citizen_indigo', -139.24, 2.87, -0.14, 3.1, 1.05],
    ['citizen_ochre',  -138.88, 2.86,  0.10, 4.0, 1.06],
  ]) {
    const a = addDeckTownsfolk({
      townsfolkAssets, materials, stage, scenery: bridgeGroup, path,
      role, x: bx(x), y: MOAT_BRIDGE_Y, z: bz(z), yaw, scale: sc, radius: 0, phase: ph, lean: 0.24,
      foldAngle: -Math.PI / 2, register: false,
    });
    if (a) posedActors.push(a);
  }

  // 2c. West-half bridge: Donkey-pulled Song Wheelbarrow (驴拉独轮车) + 2 basket porters (2个挑担子的人)
  const wbRig = cloneAsset(gltfScene, 'song_wheelbarrow', materials);
  // All contact points follow the same centreline as the cart in gate_moat_east.py.
  const cartX = -140.34, cartZ = .94, cartScale = .80;
  wbRig.position.set(bx(cartX), MOAT_BRIDGE_Y, bz(cartZ));
  wbRig.scale.setScalar(cartScale);
  bridgeGroup.add(wbRig);
  path.addBox(cartX, cartZ, .46, .30);
  const pusher = addDeckTownsfolk({
    townsfolkAssets, materials, stage, scenery: bridgeGroup, path,
    role: 'laborer_short', x: bx(cartX - 1.11 * cartScale - .184), y: MOAT_BRIDGE_Y, z: bz(cartZ),
    yaw: Math.PI / 2, scale: 1.04, phase: .6, lean: .16, stance: 'push', foldAngle: 0, register: false,
  });
  if (pusher) posedActors.push(pusher);
  const driver = addDeckTownsfolk({
    townsfolkAssets, materials, stage, scenery: bridgeGroup, path,
    role: 'merchant_hat', x: bx(cartX + 1.59 * cartScale), y: MOAT_BRIDGE_Y, z: bz(cartZ + .28),
    yaw: Math.PI * .58, scale: 1.04, phase: 1.9, lean: .12, foldAngle: 0, register: false,
  });
  if (driver) posedActors.push(driver);
  placeBridgeDonkey(cartX + 1.16 * cartScale, MOAT_BRIDGE_Y, cartZ, Math.PI / 2, cartScale, .14);

  // 2 twin-basket shoulder-pole porters on the south-west bridge & west bridge mouth
  for (const [x, z, yaw, ph, sc] of [
    [-141.18, 2.36, Math.PI * 0.46, 0.9, 1.06],
    [-142.34, 2.32, Math.PI * 0.52, 2.4, 1.05],
  ]) {
    const py = onMoatBridge(x, z, 0.25) ? moatBridgeDeckY(x) : 0.012;
    const a = addDeckTownsfolk({
      townsfolkAssets, materials, stage, scenery: bridgeGroup, path,
      role: 'porter_pole', x: bx(x), y: py, z: bz(z), yaw, scale: sc, radius: 0, phase: ph, lean: 0.08,
      foldAngle: 0, register: false,
    });
    if (a) posedActors.push(a);
  }

  // 2d. East-half bridge (right behind the covered cart): Bearded donkey rider (骑驴老者) + small donkey (小驴) + attendants
  placeBridgeDonkey(-138.28, MOAT_BRIDGE_Y, 2.26, Math.PI * 0.48, 0.86, 0);
  const eastRider = addDeckTownsfolk({
    townsfolkAssets, materials, stage, scenery: bridgeGroup, path,
    role: 'elder_robe', stance: 'ride', x: bx(-138.30), y: MOAT_BRIDGE_Y + .176, z: bz(2.26), yaw: Math.PI * 0.48, scale: 0.98, radius: 0, phase: 1.2,
    foldAngle: 0, register: false,
  });
  if (eastRider) posedActors.push(eastRider);

  // Small donkey (一头小驴) trailing right behind the bearded rider + boy & chatting companion
  placeBridgeDonkey(-138.96, MOAT_BRIDGE_Y, 2.30, Math.PI * 0.52, 0.68, 0);
  for (const [role, x, z, yaw, ph, sc] of [
    ['child_boy',     -138.94, 2.02, Math.PI * 0.45, 2.1, 0.94],
    ['laborer_short', -138.54, 1.98, Math.PI * 0.36, 3.2, 1.02],
    ['merchant_cap',  -137.76, 2.28, Math.PI * 0.56, 4.3, 1.04],
  ]) {
    const a = addDeckTownsfolk({
      townsfolkAssets, materials, stage, scenery: bridgeGroup, path,
      role, x: bx(x), y: MOAT_BRIDGE_Y, z: bz(z), yaw, scale: sc, radius: 0, phase: ph,
      foldAngle: 0, register: false,
    });
    if (a) posedActors.push(a);
  }

  // Register the unified bridge + bridge-deck figures as ONE `moat_bridge` pop-up unit!
  stage.add(bridgeGroup, 'moat_bridge', false);

  // ===============================================================================================
  // 3. East Bank Market, Bamboo Canopy Stall, Wheelbarrow & Multi-Ox Cart (05-01)
  // ===============================================================================================
  // 3a. Tilted square bamboo canopy + snack counter + baskets + twin oiled-paper umbrellas
  const {group: eastStallGroup} = placeFoldedAsset(
    'east_bamboo_stall',
    'inn',
    -135.48,
    0.012,
    -1.38,
    {yaw: 1.05, scale: .9, delay: .06, box: [1.25, .50]},
  );

  // The eastern edge of the food stall continues under a separate reed mat.
  // Keep the grinding bowl and tray on the worktop as the whole counter folds.
  const foodBay = placeStock(stock, 'shade_mat', {
    stage, materials, path, x: -133.01, z: -.64, yaw: -.06, scale: 1.10, kind: 'inn', box: [.50,.35],
  });
  if (foodBay) {
    const canopy = foodBay.children[0];
    // Keep the cook's working hand above the counter and the pestle clear of the spoon.
    const counter = addStock(stock, 'street_counter', canopy, materials, {z: .14});
    counter.scale.y = .67;
    const top = .41 * counter.scale.y;
    addStock(stock, 'bamboo_tray', canopy, materials, {x: -.18, y: top, z: .14, scale: .85});
    addStock(stock, 'mortar', canopy, materials, {x: .08, y: top, z: .14, scale: .86});
    addStock(stock, 'oil_jar', canopy, materials, {x: .29, y: top, z: .14, scale: .61});
    addStock(stock, 'grain_sack', canopy, materials, {x: .27, z: -.14});
    addStock(stock, 'pail_staves', canopy, materials, {x: -.28, z: -.15});
  }

  // Stall vendor & browsing customer
  for (const [role, x, z, yaw, ph] of [
    ['waiter_apron', -135.53, -1.69,  1.11, 0.5],
    ['merchant_hat', -134.51, -1.82, -1.47, 2.2],
    ...(foodBay ? [['cook_ladle', -133.01, -.77, .14, .82]] : []),
  ]) {
    const a = addDeckTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role, x, y: 0.012, z, yaw, scale: 0.95, radius: 0.16, phase: ph,
    });
    if (a) posedActors.push(a);
  }

  // At the west landing the stalls follow the bank north, facing the lane.
  const westStalls = [];
  if (stock) {
    for (const [roof, z, yaw, goods, vendor] of [
      ['market_parasol', -.22, -1.03, 'woven_basket', 'fish_seller'],
      ['shade_mat', -1.78, -1.43, 'grain_sack', 'shop_clerk'],
      ['market_parasol', -3.33, -1.28, 'oil_jar', 'merchant_cap'],
      ['shade_mat', -5.12, -1.39, 'woven_basket', 'citizen_ochre'],
    ]) {
      const x = moatWestBank(z) - .82;
      const stall = placeStock(stock, roof, {stage, materials, path, x, z, yaw,
        kind: 'inn', box: [.49,.39]});
      const leaf = stall.children[0];
      const table = addStock(stock, 'street_counter', leaf, materials, {z: .28, scale: .8});
      table.scale.y = .68;
      for (const side of [-1, 1]) {
        addStock(stock, goods, leaf, materials, {x: side * .16, y: .41 * .68, z: .28, scale: .6});
      }
      const keeper = addDeckTownsfolk({
        townsfolkAssets, materials, stage, scenery: root, path, role: vendor,
        x: x - .17 * Math.cos(yaw), z: z + .17 * Math.sin(yaw), yaw, phase: -z,
      });
      if (keeper) {
        keeper.obj.userData.foldAnchor = stall;
        posedActors.push(keeper);
      }
      westStalls.push(stall);
    }
  }

  // Separate the queues beside the gate from the crossing and its two ramps.
  for (const [role, x, z, yaw] of [
    ['woman_teal', -143.66, -.54, 1.94], ['child_boy', -143.76, -.13, 1.25],
    ['citizen_cream', -143.91, -1.8, 1.34], ['merchant_hat', -144.25, -3.12, 1.8],
    ['laborer_short', -144.64, -5.37, 1.1], ['citizen_sage', -144.62, .04, -1.2],
    ['elder_robe', -145.03, .38, 1.54], ['scribe_scroll', -145.25, -.16, .86],
    ['porter_pole', -144.94, -.92, -1.43], ['citizen_ochre', -145.59, -1.31, .8],
    ['shop_clerk', -144.92, -1.7, -.93], ['woman_lotus', -145.26, -3.93, -.45],
    ['child_pinwheel', -145.45, -3.46, 2.49],
    ['merchant_cap', -145.83, -.34, .36], ['citizen_indigo', -146.08, .08, 1.95],
    ['child_girl', -145.63, .41, 2.82], ['peddler_hat', -143.31, .65, -1.26],
    ['porter_pole', -144.78, 2.4, 1.54], ['boatman', -144.49, 2.94, -.74],
    ['woman_ochre', -143.98, 2.64, 1.84], ['child_drum', -143.56, 2.55, -1.41],
    ['scholar_blue', -143.11, 3.13, 2.28], ['citizen_sage', -142.66, 2.92, -1.12],
    ['fan_stroller', -142.84, 2.4, -.58],
    ['waiter_apron', -134.81, -.64, -2.34], ['citizen_sage', -134.43, -.93, 2.66],
    ['woman_lotus', -133.76, -.42, .94], ['child_boy', -133.38, -.12, -1.75],
  ]) {
    const actor = addDeckTownsfolk({townsfolkAssets, materials, stage, scenery: root, path,
      role, x, z, yaw, scale: .94, radius: .14, phase: posedActors.length * 1.73});
    if (actor) posedActors.push(actor);
  }

  // 3b. Two Covered Ox-Carts (2个竹篷牛车, south of road centerline so scholar passes cleanly north!)
  const oxCarts = [];
  if (vehiclesAssets && vehiclesAssets.getObjectByName('bamboo_ox_cart')) {
    for (const [name, x, z, yaw, sc, delay] of [
      ['moat_east_ox_cart_1', -135.75, 2.75, -0.04, 0.96, 0.11],
      ['moat_east_ox_cart_2', -133.35, 3.35,  0.34, 0.94, 0.13],
    ]) {
      const rig = cloneVehicle(vehiclesAssets, 'bamboo_ox_cart', materials);
      const grp = new T.Group();
      grp.name = name;
      const leaf = new T.Group();
      leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.04, wobble: 0.14, delay};
      leaf.add(rig);
      grp.add(leaf);
      grp.position.set(x, 0.012, z);
      grp.rotation.y = yaw;
      grp.scale.setScalar(sc);
      root.add(grp);
      stage.add(grp, 'bale', false);
      path.addBox(x, z, 1.35, 0.42, yaw);
      oxCarts.push({grp, rig});
    }
  }

  // Carters striding beside the oxen & running boy looking back between the two carts (05-01)
  for (const [role, x, z, yaw, ph, sc] of [
    ['laborer_short', -134.55, 3.38,  Math.PI * 0.52, 0.9, 0.98],
    ['child_boy',     -134.45, 2.28, -Math.PI * 0.62, 2.6, 0.90],
    ['merchant_hat',  -132.85, 2.48,  Math.PI * 0.42, 3.4, 0.96],
  ]) {
    const a = addDeckTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role, x, y: 0.012, z, yaw, scale: sc, radius: 0.16, phase: ph,
    });
    if (a) posedActors.push(a);
  }

  // 3c. Open SE Ground Passersby & Conversing Townsfolk (原画右下开阔地交谈路人与孩童，不放多余房屋)
  for (const [role, x, z, yaw, ph, sc] of [
    ['elder_cane',     -133.47, 5.10,  Math.PI * 0.42, 0.4, 1.00],
    ['child_girl',     -133.09, 5.31,  Math.PI * 0.35, 1.9, 0.88],
    ['citizen_indigo', -132.65, 5.10, -Math.PI * 0.48, 3.1, 1.00],
    ['citizen_cream',  -134.08, 5.59,  Math.PI * 0.28, 4.2, 0.98],
    ['scholar_white',  -133.96, 4.68, -Math.PI * 0.18, 5.0, 0.98],
  ]) {
    const a = addDeckTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role, x, y: 0.012, z, yaw, scale: sc, radius: 0.18, phase: ph,
    });
    if (a) posedActors.push(a);
  }

  // ===============================================================================================
  // 4. North-bank houses and the willow groves framing the open water (05-02).
  // ===============================================================================================
  placeFoldedAsset(
    'moat_north_house_a',
    'house',
    -133.29, .012, -8.45,
    {yaw: .07, scale: .67, delay: .04, box: [1.34, .71]},
  );
  placeFoldedAsset(
    'moat_north_house_b', 'house',
    -136.03, .012, -7.78,
    {yaw: .42, scale: .65, delay: .05, box: [1.12, .68]},
  );

  // Match the scroll's bare, branching crowns with a few first leaves at the waterline.
  let treeIndex = 0;
  function placeBankTree(x, z, scale = 1.0, yaw = 0, collideR = 0.24) {
    if (dryLand(x, z) < 0.35) return null;
    if (Math.abs(x - wallCenterX(z)) < 2.55) return null;
    const index = treeIndex++;
    if (stock && z < -1.5 && index % 4 === 2) {
      return placeStock(stock, 'nesting_elm', {
        stage, materials, path, x, z, scale, yaw, kind: 'willow', radius: collideR,
      });
    }
    const variety = z < 0 ? 'song_willow' : index % 2 ? 'song_broadleaf' : 'song_willow';
    if (treeAssets && treeAssets.getObjectByName(variety)) {
      plantCutPaperTree(stage, treeAssets, materials, variety, x, z, scale, yaw);
      if (collideR > 0) path.addCircle(x, z, collideR);
      return true;
    }
    if (placeSharedTree('old_willow', x, z, scale, yaw, collideR)) return true;
    placeFoldedAsset('moat_pine', 'tree', x, 0.012, z, {
      yaw,
      scale,
      flatHeight: 0.04,
      delay: 0.04,
      wobble: 0.14,
      circle: collideR,
    });
    return true;
  }

  for (const [x, z, sc, ang, r] of [
    // The grove recedes towards the houses, leaving the second crossing visible.
    [-136.70, -2.48, .89, -.42, .18],
    [-136.25, -2.91, .76, .33, .17],
    [-136.88, -5.23, 1.07, -.35, .22],
    [-135.85, -5.06, .92, .48, .22],
    [-134.94, -4.69, .91, -.92, .20],
    [-134.10, -5.63, .86, .15, .19],
    [-133.25, -4.51, .78, -.78, .17],
    [-134.80, -6.29, .94, .65, .22],
    [-137.45, -6.84, .95, -.42, .21],
    [-137.83, -8.31, 1.06, 1.05, .22],
    [-146.18, -2.55, .94, 1.15, .22],
    [-146.85, -5.15, 1.18, .88, .22],
    [-147.85, -6.45, 1.14, -.52, .22],
    [-146.60, -6.95, 1.06, .34, .22],
    [-144.62, -7.68, .98, -.31, .21],
    // ---- Trees framing the south railing ----
    [-136.24,  4.55, 0.72, -0.30, 0.17],
    [-135.45,  7.15, 1.00, -0.82, 0.22],
    [-141.85,  6.08, 0.85,  0.78, 0.20],
    [-142.55,  6.95, 1.04, -0.52, 0.22],
  ]) {
    placeBankTree(x, z, sc, ang, r);
  }

  // Bare crowns trace the outside of the wall behind the bridge crowd.
  for (const [tree,x,z,scale,yaw] of [
    ['slender_tree',-146.22,-1.85,1.34,.63], ['bank_tree',-146.73,-3.62,1.64,-.37],
    ['fan_tree',-147.5,-4.73,1.56,.18], ['slender_tree',-145.93,-5.42,1.25,.35],
    ['nest_tree',-145.43,-7.79,1.38,-.36], ['bank_tree',-147.36,-8.21,1.52,-.47],
  ]) placeSharedTree(tree,x,z,scale,yaw,.16);

  // Anchor new shoots and reeds to the curved shoreline. Keep the middle of
  // the moat clear, and leave the tributary mouth and the bridge approaches open.
  if (stock) {
    for (const [bank, side, stations] of [
      [moatEastBank, 1, [-7.82, -6.62, -5.36, -2.70, -1.33]],
      [moatWestBank, -1, [-5.42, -4.30, -3.21, -2.08, -.94]],
    ]) {
      stations.forEach((z, i) => {
        const x = bank(z);
        const yaw = side * (.32 + .14 * (i%3));
        placeStock(stock, i%3 === 1 ? 'reed_tips' : 'river_rush', {
          stage, materials, path, x: x + side * .065, z, yaw, scale: .65 + .13 * (i%3), kind: 'reed',
        });
        if (i%2 === 0) placeStock(stock, 'willow_switch', {
          stage, materials, path, x: x + side * .30, z: z - .14, yaw, scale: 1.25 + i*.08, kind: 'copse',
        });
      });
    }
    placeStock(stock, 'old_stump', {
      stage, materials, path, x: moatEastBank(-5.84) + .47, z: -5.84, yaw: .5, scale: .85, radius: .15,
    });
    placeStock(stock, 'yard_bamboo', {
      stage, materials, path, x: -132.68, z: -6.63, yaw: 1.49, scale: .70, kind: 'copse',
    });
  }

  // Break up the long open foreground of the moat with two uneven
  // groups of trees. Follow the banks, leaving the bridge ramps clear.
  for(const [z,side,offset,scale,yaw] of [
    [5.32,-1,2.98,.76,.48],[6.12,-1,1.36,.82,-.21],
    [7.28,-1,.7,1.32,.82],[8.42,-1,2.54,1.12,-.62],
    [5.73,1,.48,1.18,.3],[7.62,1,.66,1.35,-.75],[8.68,1,1.62,1.14,.55],
  ]){
    const bank=side<0?moatWestBank:moatEastBank;
    placeBankTree(bank(z)+side*offset,z,scale,yaw);
  }

  // Low cut-paper shrubs & spring flower bushes softening the curved moat banks
  if (treeAssets && treeAssets.getObjectByName('song_shrub')) {
    for (const [kind, sx, sz, sc, ang] of [
      ['song_shrub',       -137.10, -0.75, 0.92,  0.3],
      ['song_flower_bush', -136.55, -2.55, 0.88, -0.4],
      ['song_shrub',       -142.45, -1.15, 0.95,  0.8],
      ['song_shrub',       -136.15,  3.55, 0.90, -0.6],
      ['song_flower_bush', -141.75,  3.60, 0.88,  0.5],
      ['song_shrub',       -139.20, -5.35, 0.95,  1.1],
    ]) {
      if (dryLand(sx, sz) >= 0.30 && Math.abs(sx - wallCenterX(sz)) >= 2.2) {
        plantCutPaperTree(stage, treeAssets, materials, kind, sx, sz, sc, ang);
      }
    }
  }

  // ===============================================================================================
  // 5. Articulated Bridge & East-Approach Walkers (tracking terrain.heightAt(x, z))
  // ===============================================================================================
  const walkers = [
    ['porter_pole',  -137.2, -142.6,  0.24, 0.44, 0.5, 0.94],
    ['scholar_blue', -133.0, -138.6, -0.61, 0.40, 2.1, 0.95],
    ['woman_teal',   -134.2, -141.8, -0.16, 0.38, 3.9, 0.93],
    ['fan_stroller', -132.8, -136.6,  0.48, 0.42, 5.2, 0.95],
  ].map(([role, x0, x1, zOffset, speed, phase, scale]) =>
    addBridgeWalker({
      townsfolkAssets, materials, stage, scenery: root, path,
      role, x0, x1, zOffset, speed, phase, scale, radius: 0.14,
    }),
  ).filter(Boolean);

  function update(dt = 0, motionTime = 0, playerPos = null) {
    for (let i = 0; i < oxCarts.length; i++) {
      const c = oxCarts[i];
      animateOxCart(c.rig, motionTime + i * 1.4, foldOpenness(c.grp));
    }
    for (let i = 0; i < bridgeDonkeys.length; i++) {
      const d = bridgeDonkeys[i];
      const a = foldOpenness(d.root);
      d.pose(0.4 + i * 1.1, 0.08 * a, motionTime);
    }
    for (const a of posedActors) a.update(dt, motionTime);
    for (const w of walkers) w.update(dt, motionTime,playerPos);
  }

  return {
    root,
    bridgeGroup,
    eastStallGroup,
    westStalls,
    update,
  };
}
