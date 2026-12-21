import * as T from 'three';
import {addStock,placeStock} from '../../paper/actors/stock.js';
import {plant, foldOpenness} from '../01-countryside/stage.js';
import {addArticulatedWalker, addPosedTownsfolk} from '../04-riverside-market/motion.js';
import {
  BRIDGE_LEFT,
  CRISIS_BARGE_CENTER,
  bridgeToWorld,
  southBank,
  road,
  dryLand,
} from './terrain.js';

function cloneAsset(source, name, materials) {
  const src = source.getObjectByName(name);
  if (!src) throw new Error(`Missing Rainbow Bridge west_south asset: ${name}`);
  const obj = src.clone(true);
  obj.position.set(0, 0, 0);
  obj.traverse(o => {
    if (!o.isMesh) return;
    o.material = materials.paper({vary: false});
    o.castShadow = o.receiveShadow = true;
  });
  return obj;
}

export function buildWestSouth({stock = null, gltfScene, sharedAssets, townsfolkAssets = null, dramaAssets = null, materials, stage, scenery, path}) {
  const root = new T.Group();
  root.name = 'rainbow-bridge-west-south';
  scenery.add(root);

  function placeFoldable(assetName, kind, x, z, yaw = 0, scale = 1) {
    const obj = cloneAsset(gltfScene, assetName, materials);
    obj.position.set(x, 0.012, z);
    obj.rotation.y = yaw;
    if (scale !== 1) obj.scale.setScalar(scale);
    root.add(obj);
    stage.add(obj, kind);
    return obj;
  }

  function placeBuilding(assetName, kind, x, z, yaw, bw, bh) {
    const obj = placeFoldable(assetName, kind, x, z, yaw);
    if (bw && bh) path.addBox(x, z, bw, bh, yaw);
    return obj;
  }

  function foldActor(rig, kind, flatHeight = 0.035, delay = 0) {
    const base = new T.Group();
    const leaf = new T.Group();
    leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight, wobble: 0.21, delay};
    leaf.add(rig);
    base.add(leaf);
    root.add(base);
    stage.add(base, kind, false);
    return base;
  }

  function placeShared(name, x, z, size = 1, angle = 0, collideR = 0) {
    if (!sharedAssets || !sharedAssets.getObjectByName(name)) return null;
    if (dryLand(x, z) < 0.55) return null;
    plant(stage, sharedAssets, materials, name, x, z, size, angle);
    if (collideR > 0) path.addCircle(x, z, collideR);
    return true;
  }

  // ---- 03-06: South-Bank Open Tavern, Bridgefoot Tea Shed & Old Willows -----------------------
  // Open-front tiled tavern facing south (+Z) on dry south bank (southBank(-76.4) ≈ 5.58).
  const openTavern = placeBuilding('sb_open_tavern', 'inn', -76.4, 7.55, -0.14, 1.72, 0.78);
  const tavernWaiter = openTavern.getObjectByName('sb_open_tavern_waiter');

  // South-east bridgefoot thatched tea shed + second riverside booth + south-edge tiled halls (03-06 密布瓦屋与茶棚).
  // Kept well east of bridge south exit bridgeToWorld(6.2, 0) ≈ (-85.81, 5.37).
  const bridgeExit = bridgeToWorld(6.2, 0);
  const teaBooth = placeBuilding('sw_umbrella_booth', 'inn', -81.45, 6.45, -0.22, 1.15, 0.52);
  if (stock) {
    const canopy = placeStock(stock, 'shade_mat', {
      stage, materials, path, x: -79.2, z: 6.95, yaw: -.16, scale: 1.18, kind: 'inn', box: [.55, .38],
    });
    const counter = addStock(stock, 'street_counter', canopy.getObjectByName('shade_mat'), materials, {z: .12});
    addStock(stock, 'sealed_wine', counter, materials, {x: -.21, y: .41, scale: .83});
    addStock(stock, 'wine_ewer', counter, materials, {x: .18, y: .41});
    addStock(stock, 'tea_cup', counter, materials, {x: .025, y: .41});
    placeStock(stock, 'lamps', {stage, materials, path, x: -79.92, z: 7.11, yaw: -.16, radius: .1});
  } else {
    placeBuilding('sw_umbrella_booth', 'inn', -79.2, 6.95, -0.16, 1.15, 0.52);
  }
  placeBuilding('sw_tile_hall', 'house', -80.66, 8.75, -0.32, 1.48, 0.76);
  placeBuilding('sb_open_tavern', 'inn', -72.94, 8.65, -0.26, 1.72, 0.78);

  // Fold the lane back at the tavern, keeping the river steps clear.
  placeBuilding('sw_umbrella_booth', 'inn', -78.42, 8.35, 1.24, 1.15, .52);
  placeBuilding('sw_umbrella_booth', 'inn', -88.82, 8.94, .19, 1.15, .52);

  // Iconic gnarled old willows & bank trees framing the south-east waterfront & rooftops.
  for (const [kind, x, z, size, ang, r] of [
    ['old_willow', -72.8, 7.25, 1.24, -0.35, 0.30],
    ['old_willow', -71.3, 8.05, 1.06, 0.28, 0.28],
    ['willow',     -74.9, 7.25, 0.96, -0.22, 0.24],
    ['bank_tree',  -76.61, 9.12, 0.98, 0.45, 0.24],
    ['old_willow', -78.55, 5.95, 0.53, -0.42, 0.17],
    ['willow',     -82.6, 8.15, 0.94, 0.32, 0.24],
    ['old_willow', -83.8, 7.35, 0.80, 0.18, 0.22],
    ['bank_tree',  -87.6, 9.05, 0.92, -0.35, 0.24],
    ['old_willow', -91.4, 8.45, 0.96, -0.25, 0.26],
  ]) {
    placeShared(kind, x, z, size, ang, r);
  }

  // ---- 03-05: Southwest Bridgehead Market, Tile Hall, Cutlery Stall & Ox Cart -----------------
  // Southeast two-story grey-tile hall with exposed gable truss & twin flat-top umbrellas facing north.
  const tileHall = placeBuilding('sw_tile_hall', 'house', -85, 8.55, 0.20, 1.48, 0.76);
  // Cover the twin front flat-top umbrellas (local z ≈ -1.24) with a separate collision box.
  const hallYaw = 0.20;
  const umbX = -85 + (-1.24) * Math.sin(hallYaw);
  const umbZ = 8.55 + (-1.24) * Math.cos(hallYaw);
  path.addBox(umbX, umbZ, 0.92, 0.44, hallYaw);
  const hallLantern = tileHall.getObjectByName('sw_tile_hall_lantern_pivot');

  // West-side cutlery & shears ground-mat stall under lattice bamboo awning on north side of road.
  const cutleryStall = placeBuilding('sw_cutlery_stall', 'bale', -89.6, 4.78, -0.04, 0.92, 0.40);

  // The ground mat and its two rows of shears stay in front. A second,
  // short workbench fits under the spare left end of the awning.
  addStock(stock, 'cutlery', cutleryStall.getObjectByName('sw_cutlery_stall_body'), materials,
    {x: -.55, z: -.08, yaw: Math.PI/2, scale: .76});

  // Heavy ox-drawn high-wheel cart group heading southwest along the southern lane of the market plaza.
  const oxCart = placeBuilding('sw_ox_cart', 'bale', -88.8, 7.42, -0.10, 1.32, 0.42);
  const oxHead = oxCart.getObjectByName('sw_ox_cart_ox_head');
  const oxTail = oxCart.getObjectByName('sw_ox_cart_ox_tail');

  // ---- Water Vessels (strictly in water: z < southBank(x) - 0.65) -----------------------------
  const boats = [];
  function addBoat(assetName, x, z, yaw, phase, amp = 0.022, alternate = null) {
    const rig = stock && alternate ? new T.Group() : cloneAsset(gltfScene, assetName, materials);
    if (alternate) addStock(stock, alternate, rig, materials, {scale: 1.18});
    const obj = foldActor(rig, 'boat', 0.025);
    obj.position.set(x, 0.03, z);
    obj.rotation.y = yaw;
    const rec = {obj, rig, x, z, yaw, phase, amp, name: assetName};
    boats.push(rec);
    return rec;
  }

  // 03-06 South-bank moored barge with rooftop shouter facing NW toward 03-02 crisis barge.
  const shouterBoat = addBoat('sb_shouter_boat', -75.28, 4.65, 0.16, 0.6, 0.024);
  const rooftopShouter = shouterBoat.rig.getObjectByName('sb_shouter_boat_shouter');
  const sideWaver = shouterBoat.rig.getObjectByName('sb_shouter_boat_waver');

  // 03-05 Southwest riverside moored cargo barge.
  // southBank(-91.1) ≈ 3.97 -> z = 2.65 is 1.32 inside water.
  const westBarge = addBoat('sw_west_barge', -91.1, 2.65, -0.06, 2.1, 0.020, 'cargo_punt');
  if (stock) {
    const spare = addStock(stock, 'stern_oar', westBarge.rig, materials, {x: -.14, y: .085, z: .373});
    spare.rotation.z = .207;
  }

  // ---- Southwest Market: Four porters balancing their loads + Elders, Children & Strollers

  for (const [px, pz, pyaw] of [
    [-86.8, 6.95, 0.55],
    [-89.8, 8.65, -0.35],
    [-87.62, 4.74, 0.22],
    [-90.8, 7.55, -0.65],
  ]) {
    const pRig = cloneAsset(gltfScene, 'sw_porter', materials);
    const pObj = foldActor(pRig, 'townsfolk', 0.035);
    pObj.position.set(px, 0.012, pz);
    pObj.rotation.y = pyaw;
    path.addCircle(px, pz, 0.20);
  }

  // Elders with canes, small children & citizens from the shared cut-paper Song library
  // (gracefully falling back to gltfScene assets when townsfolkAssets is not passed in unit tests).
  const staticFolks = [];
  const posedFolks = [];
  for (const [libRole, fallbackAsset, x, z, yaw, phase, r] of [
    ['elder_cane',  'sw_elder',    -85.8, 7.35,  0.35, 0.2, 0.18],
    ['child_drum',   'sw_child',    -86.2, 7.65, -0.25, 0.4, 0.15],
    ['elder_robe',  'sw_elder',    -89.6, 6.45,  0.45, 1.8, 0.18],
    ['child_pinwheel',  'sw_child',    -89.9, 6.75, -0.30, 2.1, 0.15],
    ['woman_ochre', 'sw_stroller', -88.4, 4.96,  0.20, 3.7, 0.18],
    ['fish_seller', 'sw_elder', -86.96, 4.75, -0.40, 4.4, 0.18],
  ]) {
    const posed = addPosedTownsfolk({townsfolkAssets, materials, stage, scenery: root, path, role: libRole, x, z, yaw, phase, radius: r});
    if (posed) {
      posedFolks.push(posed);
    } else {
      const rig = cloneAsset(gltfScene, fallbackAsset, materials);
      const obj = foldActor(rig, 'townsfolk', 0.035);
      obj.position.set(x, 0.012, z);
      obj.rotation.y = yaw;
      path.addCircle(x, z, r);
      staticFolks.push({obj, yaw, phase});
    }
  }

  const plazaWalkers = [
    ['merchant_hat',  -85.4, 5.55, -88.52, 5.53, 0.44, 0.6, 0.96],
    ['woman_lotus',   -87.96, 6.50, -89.19, 6.65, 0.42, 2.1, 0.96],
    ['scholar_white', -88.2, 6.04, -91.4, 6.15, 0.40, 3.6, 0.96],
    ['peddler_hat',   -89.0, 8.08, -90.32, 8.12, 0.38, 4.8, 0.96],
  ].map(([role, x0, z0, x1, z1, speed, phase, scale]) =>
    addArticulatedWalker({sharedAssets, townsfolkAssets, materials, stage, scenery: root, path, role, x0, z0, x1, z1, speed, phase, scale}),
  ).filter(Boolean);

  // Bustling 03-05 southwest plaza crowds (20+ Song townsfolk + 2 cargo-laden pack donkeys with handler!)
  const crowdSwayers = [];
  if (dramaAssets) {
    for (const [asset, x, z, yaw, collideR, phase] of [
      ['bridge_crowd_west',    -84.75, 5.75,  0.35, 0.22, 0.3],
      ['bridge_crowd_west_b',  -84.15, 6.35, -0.45, 0.22, 1.1],
      ['bridge_crowd_west_b',  -89.45, 4.95,  0.80, 0.22, 2.0],
      ['bridge_crowd_west',    -89.85, 5.75, -0.60, 0.22, 2.9],
      ['bridge_crowd_west_b',  -91.05, 6.65,  1.20, 0.22, 3.8],
      ['bridge_crowd_west',    -87.85, 8.25,  0.15, 0.22, 4.6],
      ['bridge_cargo_donkeys', -87.25, 6.55,  1.85, 0.26, 5.4],
      // South-east bank & bridgefoot onlookers aimed directly at the 03-02 crisis barge.
      // bridge_onlooker_* faces local +X, which rotates to (cos(yaw), -sin(yaw)), so yaw = atan2(-(tz-z), tx-x).
      ...([
        ['bridge_onlooker_group', -82.85, 5.45, 0.20, 0.7],
        ['bridge_onlooker_group', -81.95, 5.65, 0.20, 1.6],
        ['bridge_onlooker_pair',  -80.25, 5.75, 0.18, 2.4],
        ['bridge_onlooker_group', -77.95, 6.15, 0.20, 3.3],
        ['bridge_onlooker_pair',  -74.55, 6.55, 0.18, 4.2],
      ].map(([a, x, z, r, ph]) => [a, x, z, Math.atan2(z - CRISIS_BARGE_CENTER.z, CRISIS_BARGE_CENTER.x - x), r, ph])),
    ]) {
      if (!dramaAssets.getObjectByName(asset)) continue;
      const rig = cloneAsset(dramaAssets, asset, materials);
      const obj = foldActor(rig, 'townsfolk', 0.035);
      obj.position.set(x, 0.012, z);
      obj.rotation.y = yaw;
      if (collideR > 0) path.addCircle(x, z, collideR);
      crowdSwayers.push({obj, yaw, phase});
    }
  }

  // Gentle animations gated strictly by foldOpenness(node) so folded paper stays completely still.
  function update(dt, time, playerPos) {
    // 1. Boats gently bob & roll on Bian River water
    for (const b of boats) {
      const active = foldOpenness(b.obj);
      b.obj.position.y = 0.03 + Math.sin(time * 1.35 + b.phase) * 0.015 * active;
      b.obj.rotation.z = Math.sin(time * 1.15 + b.phase) * b.amp * active;
      b.obj.rotation.x = Math.cos(time * 0.92 + b.phase) * b.amp * 0.55 * active;
    }

    // 2. 03-06 Rooftop shouter urgent forward lean & side boatman arm-wave
    const shoutActive = foldOpenness(shouterBoat.obj);
    if (rooftopShouter) {
      rooftopShouter.rotation.x = Math.sin(time * 3.1) * 0.07 * shoutActive;
      rooftopShouter.rotation.z = Math.cos(time * 2.4) * 0.04 * shoutActive;
    }
    if (sideWaver) {
      sideWaver.rotation.z = Math.sin(time * 4.2 + 0.5) * 0.14 * shoutActive;
    }

    // 3. 03-05 Southeast hall hanging lantern gentle breeze sway
    if (hallLantern) {
      const hallActive = foldOpenness(tileHall);
      hallLantern.rotation.z = Math.sin(time * 2.1 + 0.7) * 0.12 * hallActive;
      hallLantern.rotation.x = Math.cos(time * 1.6 + 0.3) * 0.08 * hallActive;
    }

    // 4. 03-05 Ox-cart subtle head nod & tail swish (cart itself stays posed in classic scroll composition)
    const cartActive = foldOpenness(oxCart);
    if (oxHead) {
      oxHead.rotation.z = Math.sin(time * 1.1) * 0.07 * cartActive;
    }
    if (oxTail) {
      oxTail.rotation.x = Math.sin(time * 2.6 + 0.4) * 0.18 * cartActive;
    }

    // 5. 03-06 Open tavern waiter calm serving lean
    if (tavernWaiter) {
      const tavActive = foldOpenness(openTavern);
      tavernWaiter.rotation.z = Math.sin(time * 1.3) * 0.045 * tavActive;
    }

    // 6. Posed elders/children gentle conversational sway + articulated walking plaza citizens
    for (const f of staticFolks) {
      const active = foldOpenness(f.obj);
      f.obj.rotation.y = f.yaw + Math.sin(time * 1.2 + f.phase) * 0.04 * active;
    }
    for (const p of posedFolks) p.update(dt, time);
    for (const w of plazaWalkers) w.update(dt, time, playerPos);
    for (const g of crowdSwayers) {
      const active = foldOpenness(g.obj);
      g.obj.rotation.y = g.yaw + Math.sin(time * 1.1 + g.phase) * 0.04 * active;
    }
  }

  update(0, 0);

  const points = [
    {id: 'bridge-ox-cart', objects: [oxCart, cutleryStall, tileHall], anchors: [oxCart, cutleryStall]},
    {id: 'bridge-south-shouter', objects: [shouterBoat.obj, openTavern, teaBooth], anchors: [shouterBoat.obj, openTavern]},
  ];

  return {
    root,
    boats,
    points,
    bridgeExit,
    westLimit: BRIDGE_LEFT,
    roadAt: road,
    update,
  };
}
