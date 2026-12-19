import {addStock, placeStock} from '../../paper/actors/stock.js';
import * as T from 'three';
import {plant, foldOpenness} from '../01-countryside/stage.js';
import {T_JUNCTION_X, road} from './terrain.js';
import {addArticulatedWalker, addArticulatedBeast, addPosedTownsfolk} from './motion.js';
import {cloneVehicle, animateOxCart} from '../../paper/actors/vehicles.js';

function cloneAsset(source, name, materials) {
  const src = source.getObjectByName(name);
  if (!src) throw new Error(`Missing Chapter 04 wheelwright_carts asset: ${name}`);
  const obj = src.clone(true);
  obj.position.set(0, 0, 0);
  obj.traverse(o => {
    if (!o.isMesh) return;
    o.material = materials.paper({vary: false});
    o.castShadow = o.receiveShadow = true;
  });
  return obj;
}

export function buildWheelwrightCarts({gltfScene, stock = null, sharedAssets, townsfolkAssets = null, vehiclesAssets = null, materials, stage, scenery, path}) {
  const root = new T.Group();
  root.name = 'market-wheelwright-carts';
  scenery.add(root);

  function placeAsset(assetName, kind, x, z, yaw = 0, scale = 1) {
    const obj = cloneAsset(gltfScene, assetName, materials);
    obj.position.set(x, 0.012, z);
    obj.rotation.y = yaw;
    if (scale !== 1) obj.scale.setScalar(scale);
    root.add(obj);
    stage.add(obj, kind);
    return obj;
  }

  function placeSharedVehicle(name, fallbackName, kind, x, z, yaw = 0, scale = 1) {
    if (vehiclesAssets && vehiclesAssets.getObjectByName(name)) {
      const rig = cloneVehicle(vehiclesAssets, name, materials);
      const base = new T.Group();
      const leaf = new T.Group();
      leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.04, wobble: 0.14};
      leaf.add(rig);
      base.add(leaf);
      base.position.set(x, 0.012, z);
      base.rotation.y = yaw;
      if (scale !== 1) base.scale.setScalar(scale);
      root.add(base);
      stage.add(base, kind, false);
      return base;
    }
    return placeAsset(fallbackName, kind, x, z, yaw, scale);
  }

  function placeSharedTree(name, x, z, size = 1, angle = 0, collideR = 0) {
    if (!sharedAssets || !sharedAssets.getObjectByName(name)) return null;
    plant(stage, sharedAssets, materials, name, x, z, size, angle);
    if (collideR > 0) path.addCircle(x, z, collideR);
    return true;
  }

  // ---- 04-05 North Side & Continuous SW->NE Commercial Street (清晰贯穿南北的斜向大街) ----------
  // 1. A-grade Wheelwright Shop (修车铺) cleanly set back on the EAST curb of the NE street
  const wheelwrightGroup = placeAsset('wheelwright_shop', 'inn', T_JUNCTION_X + 2.05, -2.65, -0.28);
  path.addBox(T_JUNCTION_X + 2.05, -2.65, 1.12, 1.05, -0.28);
  const workshop = wheelwrightGroup.getObjectByName('wheelwright_shop_body');
  // Keep the flat wheel at x=-.78 and the artisan's moving adze completely clear.
  addStock(stock,'wheel_stand',workshop,materials,{x:.55,z:.53,yaw:-Math.PI/2,scale:.87});
  addStock(stock,'saw_bench',workshop,materials,{x:-.03,z:-.84,scale:.87});
  const mallet = addStock(stock,'maul',workshop,materials,{x:.27,y:.331,z:-.51,scale:.67});
  if (mallet) mallet.rotation.x = Math.PI/2;
  addStock(stock,'woven_basket',workshop,materials,{x:-.51,z:.88,scale:.83});
  const hammerer = wheelwrightGroup.getObjectByName('wheelwright_shop_hammerer');
  const hammerBaseRotZ = hammerer ? hammerer.rotation.z : 0;
  const hammerBaseRotX = hammerer ? hammerer.rotation.x : 0;
  const hangingBaskets = wheelwrightGroup.getObjectByName('wheelwright_shop_baskets');

  // 2. Storytelling Crowd (说书围观人群) neatly along the WEST curb of the NE street (leaving roadway wide open!)
  const storytellerCrowd = placeAsset('storyteller_crowd', 'townsfolk', T_JUNCTION_X - 1.35, -4.45, -0.24);
  path.addCircle(T_JUNCTION_X - 1.35, -4.45, 0.88);

  // 3. Lined Song shops set cleanly along the WEST & far-NE curbs so the open street corridor is unmistakable!
  const branchLaneNorth = placeAsset('branch_lane_north', 'townsfolk', T_JUNCTION_X + 1.25, -6.75, -0.26);
  path.addBox(T_JUNCTION_X + 1.25, -6.75, 1.25, 0.85, -0.26);
  // The two north-facing replicas become separate shop types along the side lane.
  if (stock) {
    placeStock(stock,'silk_front',{stage,materials,x:T_JUNCTION_X-2.15,z:-6.65,yaw:-.28,scale:1.32,kind:'house'});
    placeStock(stock,'lamps',{stage,materials,x:T_JUNCTION_X-3.25,z:-6.23,yaw:-.28,scale:.74});
  } else placeAsset('sw_open_shop', 'house', T_JUNCTION_X - 2.15, -6.65, -0.28);
  path.addBox(T_JUNCTION_X - 2.15, -6.65, 1.25, 0.80, -0.28);
  if (stock) {
    placeStock(stock,'mat_warehouse',{stage,materials,x:T_JUNCTION_X-1.15,z:-8.55,yaw:-.26,kind:'house'});
  } else placeAsset('sw_open_shop', 'house', T_JUNCTION_X - 1.15, -8.55, -0.26);
  path.addBox(T_JUNCTION_X - 1.15, -8.55, 1.25, 0.80, -0.26);
  // Soft invisible lane stopper deep in branch lane so player stays in T-junction view zone
  path.addBox(T_JUNCTION_X + 0.55, -5.05, 1.35, 0.35, -0.26);

  // 4. Iconic branch-lane pedestrians: foodbox carrier & pole walker (posed cleanly in place)
  const foodboxCarrier = placeAsset('foodbox_carrier', 'townsfolk', T_JUNCTION_X - 0.25, -2.35, -Math.PI * 0.45);
  path.addCircle(T_JUNCTION_X - 0.25, -2.35, 0.22);
  const poleWalker = placeAsset('pole_walker', 'townsfolk', T_JUNCTION_X + 0.25, -3.85, Math.PI * 0.52);
  path.addCircle(T_JUNCTION_X + 0.25, -3.85, 0.20);

  // 5. A-grade NW Heavy Grey-Tile House & Blue Pleated Cloth Awning Tavern (蓝布凉棚酒肆)
  const blueAwningGroup = placeAsset('blue_awning_tavern', 'inn', -116.85, -3.55, -0.04);
  path.addBox(-116.85, -3.55, 1.88, 1.48, -0.04);
  const tavern = blueAwningGroup.getObjectByName('blue_awning_tavern_body');
  addStock(stock,'pottery_shelf',tavern,materials,{x:-1.26,y:.03,z:-.19,scale:.92});
  addStock(stock,'jar_stand',tavern,materials,{x:.8,y:.03,z:-.2,scale:.86});
  addStock(stock,'carrying_box',tavern,materials,{x:-.95,y:.03,z:1.28,scale:.91});
  addStock(stock,'store_banner',tavern,materials,{x:1.8,y:.03,z:1.57,yaw:-.24,scale:.83});
  const blueValance = blueAwningGroup.getObjectByName('blue_awning_tavern_valance');

  // Backdrop lush canopy trees behind NW house transitioning smoothly toward 04-07 giant willow
  placeSharedTree('old_willow', -118.6, -5.35, 1.15, 0.32, 0.30);
  placeSharedTree('bank_tree', -115.4, -5.85, 0.92, -0.40, 0.24);

  // ---- Shared North-Curb Vehicles & Horse/Donkey Group (using refined Blender vehicles.glb!) ----
  const parkedTasselCart = placeSharedVehicle('parked_tassel_cart', 'parked_tassel_cart', 'bale', -117.85, -1.02, -0.04);
  path.addBox(-117.85, -1.02, 0.82, 0.48, -0.04);

  const parkedSedan = placeSharedVehicle('black_sedan', 'parked_sedan', 'bale', -116.15, -1.02, -0.04);
  path.addBox(-116.15, -1.02, 0.50, 0.34, -0.04);
  const sedanAttendant = addPosedTownsfolk({
    townsfolkAssets, materials, stage, scenery: root, path,
    role: 'citizen_ochre', x: -115.45, z: -1.05, yaw: -Math.PI * 0.5, radius: 0.16, phase: 0.7,
  });

  const horseDonkeyGroup = placeAsset('horse_donkey_group', 'townsfolk', -114.4, -0.98, -0.05);
  path.addBox(-114.4, -0.98, 0.78, 0.42, -0.05);
  const horseHead = horseDonkeyGroup.getObjectByName('horse_donkey_group_horse_head');

  // ---- 04-06 South Side & Diagonal Heavy Double-Ox Tassel Cart (sculpted oxen + articulated attendants!)
  const oxCartGroup = placeSharedVehicle('tassel_ox_cart', 'double_ox_tassel_cart', 'bale', -115.25, 3.65, 0.42);
  path.addBox(-115.25, 3.65, 1.55, 0.62, 0.42);
  const leadOxHead = oxCartGroup.getObjectByName('double_ox_tassel_cart_lead_ox_head');
  const cartCrew = [
    addPosedTownsfolk({townsfolkAssets, materials, stage, scenery: root, path, role: 'laborer_short', x: -114.15, z: 2.95, yaw: 0.85, radius: 0.16, phase: 0.4}),
    addPosedTownsfolk({townsfolkAssets, materials, stage, scenery: root, path, role: 'boat_tracker', x: -114.85, z: 4.35, yaw: 1.05, radius: 0.16, phase: 1.8}),
    addPosedTownsfolk({townsfolkAssets, materials, stage, scenery: root, path, role: 'porter_pole',   x: -116.35, z: 4.45, yaw: 1.15, radius: 0.16, phase: 3.1}),
    sedanAttendant,
  ].filter(Boolean);

  // 7. Cart-tail followers: black felt-hat horseman + stacked bamboo-cage porter right behind the cart in the street
  const cartTailFollowers = placeAsset('cart_tail_followers', 'townsfolk', -116.55, 5.45, 0.40);
  path.addBox(-116.55, 5.45, 0.78, 0.38, 0.40);

  // 8. SW Open Shop & Big Flat Round Umbrella set cleanly on the WEST curb of the south street
  const swOpenShop = placeAsset('sw_open_shop', 'house', -119.15, 5.75, -0.34);
  path.addBox(-119.15, 5.75, 1.35, 0.88, -0.34);
  // A parked chassis off the lane, beside the open-front shop.
  const chassis = placeStock(stock,'slatted_wagon',{stage,materials,path,x:-117.14,z:7.51,yaw:.17,scale:.81,box:[.45,.30]});
  if (chassis) {
    const bed = chassis.getObjectByName('slatted_wagon');
    addStock(stock,'wrapped_cargo',bed,materials,{x:-.23,y:.4,z:.04,scale:1.16});
    addStock(stock,'travel_chest',bed,materials,{x:.18,y:.4,z:.02});
    path.addBox(-116.38,7.38,.56,.2,.17);
  }
  const umbrellaPlaque = swOpenShop.getObjectByName('sw_open_shop_plaque');

  // 9. SE Tall Gable-Truss Hall set cleanly on the EAST curb of the south street
  const seGableHall = placeAsset('se_gable_hall', 'house', -112.15, 5.95, -0.22);
  path.addBox(-112.15, 5.95, 1.34, 1.20, -0.22);

  // 10. Second row of flanking Song shops on BOTH sides of the south SW->NE ox-cart street!
  if (stock) {
    // Keep the roof clear of the east wing and the axle of the parked wagon.
    placeStock(stock,'garden_gate',{stage,materials,path,x:-118.59,z:8.28,yaw:-.10,kind:'house',box:[.59,.27]});
  } else {
    placeAsset('sw_open_shop', 'house', -120.25, 8.05, -0.32, 0.90);
    path.addBox(-120.25, 8.05, 1.20, 0.76, -0.32);
  }
  if (stock) {
    placeStock(stock,'shade_mat',{stage,materials,x:-113.35,z:8.15,yaw:Math.PI-.24,scale:1.42,kind:'inn'});
    placeStock(stock,'buns',{stage,materials,x:-113.36,z:7.85,yaw:Math.PI-.24,scale:1.13});
    placeStock(stock,'steelyard',{stage,materials,x:-114.19,z:8.05,yaw:-.24,scale:.91});
  } else placeAsset('sw_open_shop', 'house', -113.35, 8.15, -0.24, 0.90);
  path.addBox(-113.35, 8.15, 1.20, 0.76, -0.24);

  // ---- North & South Margin Trees (kept strictly clear of the SW->NE cross-street & roofs!) ---
  for (const [kind, tx, tz, sz, ang] of [
    ['willow',    -118.6, -7.75, 0.88, -0.28],
    ['bank_tree', -111.2,  8.15, 0.86,  0.30],
  ]) {
    placeSharedTree(kind, tx, tz, sz, ang, 0.24);
  }

  // Articulated strolling Song citizens & walking pack-donkey along T-junction & blue awning tavern
  const walkers = [
    ['merchant_hat',   -111.6, 0.05, -114.2, -0.05, 0.44, 0.3, 0.96],
    ['wheelwright',    -112.2, 1.95, -115.6, 1.85, 0.42, 1.8, 0.96],
    ['citizen_sage',   -115.2, -0.05, -118.6, -0.15, 0.38, 3.2, 0.96],
    ['official_green', -116.2, 1.85, -119.0, 1.75, 0.45, 4.7, 0.96],
  ].map(([role, x0, z0, x1, z1, speed, phase, scale]) =>
    addArticulatedWalker({sharedAssets, townsfolkAssets, materials, stage, scenery: root, path, role, x0, z0, x1, z1, speed, phase, scale}),
  ).filter(Boolean);

  const beasts = [
    addArticulatedBeast({
      sharedAssets, materials, stage, scenery: root, path,
      bodyType: 'saddle', horse: true,
      x0: -112.0, z0: 1.36, x1: -117.4, z1: 1.28, speed: 0.38, phase: 2.2, scale: 0.94,
    }),
  ].filter(Boolean);

  function update(dt = 0, motionTime = 0, playerPos = null) {
    void playerPos;
    const t = motionTime || 0;

    // 1. Wheelwright craftsman rhythmic mallet tap & overhead bamboo baskets breeze sway
    const wwOpen = foldOpenness(wheelwrightGroup);
    if (hammerer) {
      hammerer.rotation.x = hammerBaseRotX + Math.sin(t * 3.8) * 0.12 * wwOpen;
      hammerer.rotation.z = hammerBaseRotZ + Math.cos(t * 3.8) * 0.05 * wwOpen;
    }
    if (hangingBaskets) {
      hangingBaskets.rotation.z = Math.sin(t * 1.6 + 0.4) * 0.055 * wwOpen;
      hangingBaskets.rotation.x = Math.cos(t * 1.25 + 0.8) * 0.035 * wwOpen;
    }

    // A loaded head must move with the supporting palm and stacked trays.
    foodboxCarrier.rotation.z = .014*Math.sin(t*1.35)*foldOpenness(foodboxCarrier);
    // 2. Blue cloth awning scalloped valance gentle breeze ripple
    if (blueValance) {
      const tavOpen = foldOpenness(blueAwningGroup);
      blueValance.rotation.x = Math.sin(t * 1.9 + 0.5) * 0.07 * tavOpen;
    }

    // 3. Shared north-curb saddled horse subtle head nod
    if (horseHead) {
      const hdOpen = foldOpenness(horseDonkeyGroup);
      horseHead.rotation.z = Math.sin(t * 1.2 + 0.3) * 0.06 * hdOpen;
    }

    // 4. Heavy double-ox cart sculpted oxen natural head nod, breathing & tail swish
    const oxOpen = foldOpenness(oxCartGroup);
    animateOxCart(oxCartGroup, t, oxOpen);
    if (leadOxHead) {
      leadOxHead.rotation.y = Math.sin(t * 1.2 + 0.7) * 0.09 * oxOpen;
      leadOxHead.rotation.z = Math.cos(t * 1.5) * 0.05 * oxOpen;
    }
    for (const c of cartCrew) c.update(dt, t);

    // 5. SW flat-top umbrella hanging vertical wooden plaque breeze sway
    if (umbrellaPlaque) {
      const swOpen = foldOpenness(swOpenShop);
      umbrellaPlaque.rotation.z = Math.sin(t * 2.2 + 1.1) * 0.10 * swOpen;
      umbrellaPlaque.rotation.x = Math.cos(t * 1.7 + 0.2) * 0.05 * swOpen;
    }

    // 6. Articulated walking street citizens & horse
    for (const w of walkers) w.update(dt, t);
    for (const b of beasts) b.update(dt, t);
  }

  update(0, 0, null);

  return {
    root,
    wheelwrightGroup,
    blueAwningGroup,
    oxCartGroup,
    parkedTasselCart,
    parkedSedan,
    horseDonkeyGroup,
    storytellerCrowd,
    branchLaneNorth,
    foodboxCarrier,
    poleWalker,
    cartTailFollowers,
    swOpenShop,
    seGableHall,
    roadAt: road,
    update,
  };
}
