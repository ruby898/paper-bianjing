import {addStock, placeStock} from '../../paper/actors/stock.js';
import * as T from 'three';
import {foldOpenness} from '../01-countryside/stage.js';
import {donkey} from '../01-countryside/caravan.js';
import {addArticulatedWalker, addArticulatedBeast, addPosedTownsfolk} from './motion.js';
import {cloneVehicle, animateOxCart} from '../../paper/actors/vehicles.js';
import {plantCutPaperTree} from '../../paper/actors/trees.js';
import {
  DITCH_Z,
  ditchBridges,
  DITCH_BRIDGE_WEST_X,
  MARKET_LEFT,
  road,
} from './terrain.js';

function cloneAsset(source, name, materials) {
  const src = source.getObjectByName(name);
  if (!src) throw new Error(`Missing Chapter 04 Track D asset: ${name}`);
  const obj = src.clone(true);
  obj.position.set(0, 0, 0);
  obj.traverse(o => {
    if (!o.isMesh) return;
    o.material = materials.paper({vary: false});
    o.castShadow = o.receiveShadow = true;
  });
  return obj;
}

export function buildMansionWest({gltfScene, stock = null, sharedAssets, townsfolkAssets = null, vehiclesAssets = null, treeAssets = null, materials, stage, scenery, path}) {
  const root = new T.Group();
  root.name = 'riverside-market-mansion-west';
  scenery.add(root);

  function foldActor(rig, kind, flatHeight = 0.032, delay = 0) {
    const base = new T.Group();
    const leaf = new T.Group();
    leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight, wobble: 0.22, delay};
    leaf.add(rig);
    base.add(leaf);
    root.add(base);
    stage.add(base, kind, false);
    return base;
  }

  function placeAsset(assetName, kind, x, z, {yaw = 0, scale = 1, flatHeight = 0.032, delay = 0, box = null, circle = 0} = {}) {
    const rig = cloneAsset(gltfScene, assetName, materials);
    const obj = foldActor(rig, kind, flatHeight, delay);
    obj.position.set(x, 0.012, z);
    obj.rotation.y = yaw;
    if (scale !== 1) obj.scale.setScalar(scale);
    if (box) path.addBox(x, z, box[0], box[1], yaw);
    if (circle > 0) path.addCircle(x, z, circle);
    return {obj, rig};
  }

  // ---- 04-07: Giant Ancient Cut-Paper Tree, Dozing Man & Fortune-Telling Stall (神课 / 看命) ----
  placeAsset('giant_ancient_willow', 'old_willow', -119.7, -2.6, {
    yaw: 0.08,
    delay: 0.04,
    circle: 0.52,
  });

  const dozingMan = placeAsset('dozing_man', 'townsfolk', -119.15, -2.12, {
    yaw: -0.18,
    delay: 0.14,
    circle: 0.28,
  });

  const fortuneStall = placeAsset('fortune_stall', 'inn', -120.9, -1.65, {
    yaw: 0.0,
    delay: 0.08,
    box: [1.02, 0.56],
  });
  // The existing book and counting rods occupy the centre of the divination table.
  addStock(stock,'slips',fortuneStall.rig,materials,{x:-.32,y:.49,z:.08,scale:.93});
  addStock(stock,'tea_cup',fortuneStall.rig,materials,{x:.43,y:.49,z:.12,scale:.89});
  addStock(stock,'arm_screen',fortuneStall.rig,materials,{x:.02,z:-.54,scale:1.11});
  addStock(stock,'back_chair',fortuneStall.rig,materials,{x:.69,z:-.4,yaw:-.58,scale:.94});
  const fortuneStallGroup = fortuneStall.obj;
  const fortunePlaques = fortuneStall.rig.getObjectByName('fortune_stall_plaques');
  const fortuneMaster = fortuneStall.rig.getObjectByName('fortune_stall_master');

  // ---- 04-07: Mansion Gate, Compound Wall, Courtyard Horse & Lounging Guards ------------------
  const mansionGate = placeAsset('mansion_gate', 'house', -123.4, -5.2, {
    yaw: 0.0,
    delay: 0.02,
    box: [3.05, 0.72],
  });
  const mansionGateGroup = mansionGate.obj;
  const mansionHorse = mansionGate.rig.getObjectByName('mansion_gate_horse');
  const mansionSleeper = mansionGate.rig.getObjectByName('mansion_gate_sleeper');

  for(const {x,yaw} of ditchBridges){
    const {rig}=placeAsset('ditch_bridge','bale',x,DITCH_Z,{
      yaw,flatHeight:.018,delay:x===DITCH_BRIDGE_WEST_X ? .08 : .06,
    });
    if(stock){
      const planks=rig.getObjectByName('ditch_bridge_body');
      planks.geometry=stock.getObjectByName('foot_planks').geometry;
      planks.userData.prototypeId='foot_planks';
    }
  }
  const westBridgeWalker = addPosedTownsfolk({
    townsfolkAssets, materials, stage, scenery: root, path,
    role: 'porter_pole', x: DITCH_BRIDGE_WEST_X + 0.89, z: DITCH_Z - 0.56, yaw: Math.PI * 0.92, radius: 0.16, phase: 1.4,
  });
  // ---- 04-07: Enclosed Courtyard Ring Opposite Mansion Gate (官府对面合院一圈瓦房 + 院中大树) ----
  // Street-facing north wing of the courtyard compound
  placeAsset('south_flag_shops', 'house', -122.5, 5.15, {
    yaw: 0.0,
    delay: 0.04,
    box: [2.85, 0.85],
  });

  const wineFlagAsset = placeAsset('wine_flag', 'bale', -122.5, 4.05, {
    yaw: 0.05,
    delay: 0.10,
    circle: 0.22,
  });
  const wineFlag = wineFlagAsset.obj;
  const wineFlagBanner = wineFlagAsset.rig.getObjectByName('wine_flag_banner');

  // ---- 04-08: North-Lane Westbound Dual-Sedan Procession (refined black_sedan + articulated bearers!)
  // Keep the west bridge landing clear, including the horse's nose and swishing tail.
  const sedanX = -125.93;
  const horseX = sedanX - 2.32;
  // Crossbars are at y=.415 and ±.94 along each pole in black_sedan.
  // Keep the bar just behind the neck at the carriers' shoulder height.
  const carryLift = .026;
  let sedansGroup = null;
  let sedanFront = null;
  let sedanRear = null;
  let sedanLeadHorse = null;
  const sedanEntourage = [];
  if (vehiclesAssets && vehiclesAssets.getObjectByName('black_sedan') && townsfolkAssets) {
    sedansGroup = new T.Group();
    sedansGroup.name = 'dual_sedans_refined';
    sedansGroup.position.set(sedanX, 0.012, -1.18);
    sedansGroup.rotation.y = 0.02;
    root.add(sedansGroup);

    const mountSedan = (lx) => {
      const rig = cloneVehicle(vehiclesAssets, 'black_sedan', materials);
      rig.rotation.y = Math.PI; // face west (-X)
      const holder = new T.Group();
      const leaf = new T.Group();
      leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.04, wobble: 0.14, delay: 0.10};
      rig.position.y = carryLift;
      leaf.add(rig);
      holder.add(leaf);
      holder.position.set(lx, 0, 0);
      sedansGroup.add(holder);
      return rig;
    };
    sedanFront = mountSedan(-1.12);
    sedanRear = mountSedan(1.12);
    stage.add(sedansGroup, 'bale', false);

    // 4 refined Song sedan bearers (front & rear of each sedan), steward, lead groom & 2 trailing porters
    for (const [role, offset, wz, wyaw, ph] of [
      ['laborer_short',  -2.10, -1.14, -Math.PI * 0.5, 0.2], // front bearer of front sedan
      ['citizen_indigo', -.22, -1.17, -Math.PI * 0.5, 0.9], // rear bearer of front sedan
      ['citizen_ochre',   .14, -1.19, -Math.PI * 0.5, 1.5], // front bearer of rear sedan
      ['laborer_short',  2.02, -1.22, -Math.PI * 0.5, 2.2], // rear bearer of rear sedan
      ['official_green', -1.35, -.76, -Math.PI * 0.5, 2.8], // robed steward walking beside front sedan
      ['citizen_cream',  -2.48, -.99, -Math.PI * 0.5, 3.4], // lead horse groom
      ['porter_pole',    1.12, -1.85, -Math.PI * 0.5, 4.1], // trailing gift-box porter 1
      ['gift_bearer',    2.01, -1.83, -Math.PI * 0.5, 4.8], // trailing gift-box porter 2
    ]) {
      const p = addPosedTownsfolk({townsfolkAssets, materials, stage, scenery: root, path, role, x: sedanX + offset, z: wz, yaw: wyaw, radius: 0, phase: ph});
      if (p) {
        p.obj.userData.foldAnchor=sedansGroup;
        sedanEntourage.push(p);
      }
    }

    // Lead saddled horse from sharedAssets (slotted cut-paper horse!) at the west head of the procession
    if (sharedAssets && sharedAssets.getObjectByName('saddle_body')) {
      const h = donkey(sharedAssets, materials, 'saddle', true);
      const leaf = new T.Group();
      leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.043, wobble: 0.16, delay: 0.10};
      for (const ch of [...h.root.children]) leaf.add(ch);
      h.root.add(leaf);
      h.root.position.set(horseX, 0.012, -1.75);
      h.root.rotation.y = -Math.PI * 0.5;
      root.add(h.root);
      stage.add(h.root, 'horse', false);
      h.root.userData.foldAnchor=sedansGroup;
      sedanLeadHorse = h;
    }
    path.addBox(sedanX, -1.18, 2.23, .42, .02);
    path.addBox(horseX, -1.75, .56, .20);
    path.addCircle(sedanX - 2.48, -.99, .17);
    path.addBox(sedanX + 1.39, -1.84, .81, .17);
  } else {
    const dualSedans = placeAsset('dual_sedans', 'bale', sedanX, -1.18, {
      yaw: 0.02,
      delay: 0.10,
      box: [2.25, 0.40],
    });
    sedansGroup = dualSedans.obj;
    sedanFront = dualSedans.rig.getObjectByName('dual_sedans_front');
    sedanRear = dualSedans.rig.getObjectByName('dual_sedans_rear');
  }

  // ---- 04-08: South-Lane Eastbound Bamboo-Mat Double-Ox Cart (sculpted oxen + articulated attendants!)
  let oxCartGroup = null;
  let leadOx = null;
  if (vehiclesAssets && vehiclesAssets.getObjectByName('bamboo_ox_cart')) {
    const rig = cloneVehicle(vehiclesAssets, 'bamboo_ox_cart', materials);
    oxCartGroup = new T.Group();
    const leaf = new T.Group();
    leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.04, wobble: 0.14, delay: 0.12};
    leaf.add(rig);
    oxCartGroup.add(leaf);
    oxCartGroup.position.set(-129.0, 0.012, 2.75);
    oxCartGroup.rotation.y = 0.03;
    root.add(oxCartGroup);
    stage.add(oxCartGroup, 'bale', false);
    path.addBox(-129.0, 2.75, 1.55, 0.46, 0.03);
  } else {
    const bambooOxCart = placeAsset('bamboo_ox_cart', 'bale', -129.0, 2.75, {
      yaw: 0.03,
      delay: 0.12,
      box: [1.55, 0.46],
    });
    oxCartGroup = bambooOxCart.obj;
    leadOx = bambooOxCart.rig.getObjectByName('bamboo_ox_cart_lead_ox');
  }
  const oxCartCrew = [
    addPosedTownsfolk({townsfolkAssets, materials, stage, scenery: root, path, role: 'laborer_short', x: -127.85, z: 3.35, yaw: Math.PI * 0.5, radius: 0.16, phase: 0.6}),
    addPosedTownsfolk({townsfolkAssets, materials, stage, scenery: root, path, role: 'citizen_cream', x: -130.35, z: 2.85, yaw: Math.PI * 0.5, radius: 0.16, phase: 2.1}),
  ].filter(Boolean);

  const wanderingMonk = placeAsset('wandering_monk', 'townsfolk', -126.55, 2.45, {
    yaw: 0.08,
    delay: 0.16,
    circle: 0.24,
  });

  // ---- 04-08: West-End Crowd, Fan Man, Running Boy, 2nd Ox-Cart & West Awning -----------------
  const fanMan = placeAsset('fan_man', 'townsfolk', -130.75, 2.32, {
    yaw: 0.0,
    delay: 0.15,
    circle: 0.30,
  });
  let fanPivot = fanMan.rig.getObjectByName('fan_man_fan');
  if (stock) {
    const hand = fanPivot.position;
    fanPivot.removeFromParent();
    fanPivot = addStock(stock,'paper_fan',fanMan.rig,materials,{x:hand.x,y:hand.y-.05,z:hand.z,scale:1.07});
  }

  const runningBoy = placeAsset('running_boy', 'townsfolk', -131.25, 3.18, {
    yaw: 0.0,
    delay: 0.17,
    circle: 0.22,
  });

  placeAsset('west_ox_cart_half', 'bale', -131.65, 3.78, {
    yaw: 0.04,
    delay: 0.14,
    box: [0.62, 0.38],
  });

  placeAsset('west_edge_awning', 'inn', -131.55, -1.25, {
    yaw: 0.0,
    delay: 0.11,
    box: [0.58, 0.44],
  });

  // ---- 04-08: NW City-Wall Pig Alley, NE Ancient Willows & SW/SE Foreground -------------------
  const nwPigAlley = placeAsset('nw_pig_alley', 'house', -130.4, -5.25, {
    yaw: 0.0,
    delay: 0.06,
    box: [1.55, 1.15],
  });
  let alleyPigs = nwPigAlley.rig.getObjectByName('nw_pig_alley_pigs');
  if (stock) {
    // Preserve the original animated group pivot and the standoff from the willow.
    const herd = new T.Group();
    herd.position.copy(alleyPigs.position);
    for (const [x,z,yaw,scale] of [
      [-.26,-.16,.42,.68],[.05,-.27,.35,.74],[.27,-.07,.50,.65],
      [-.09,.08,.38,.71],[.2,.16,.45,.63],
    ]) addStock(stock,'alley_hog',herd,materials,{x,z,yaw,scale});
    alleyPigs.removeFromParent();
    nwPigAlley.rig.add(herd);
    herd.name = alleyPigs.name;
    alleyPigs = herd;
  }

  // The gate's west wall ends under a grove of ancient willows (04-08).
  placeAsset('ne_willows', 'old_willow', -126.6, -4.45, {
    yaw: 0, delay: .05, box: [1.45,.55],
  });

  placeAsset('south_west_foreground', 'house', -128.9, 5.65, {
    yaw: 0.0,
    delay: 0.04,
    box: [2.85, 0.95],
  });

  // Enclosing east, west & south wings of the courtyard compound opposite the Mansion Gate,
  // with a prominent cut-paper tree standing right in the open center!
  placeStock(stock,'yard_bamboo',{stage,materials,path,x:-124.57,z:6.52,scale:.91,yaw:.36,kind:'copse',radius:.19});
  const eastWing = placeAsset('south_flag_shops', 'house', -120.2, 6.95, {yaw: -Math.PI * 0.5, delay: 0.04, box: [0.80, 1.60]});
  eastWing.obj.scale.setScalar(0.58);
  const westWing = placeAsset('south_flag_shops', 'house', -125.6, 6.95, {yaw:  Math.PI * 0.5, delay: 0.04, box: [0.80, 1.60]});
  westWing.obj.scale.setScalar(0.58);
  const southWing = placeAsset('south_flag_shops', 'house', -122.9, 8.25, {yaw: Math.PI, delay: 0.04, box: [2.45, 0.78]});
  southWing.obj.scale.setScalar(0.84);

  if (treeAssets && treeAssets.getObjectByName('song_broadleaf')) {
    plantCutPaperTree(stage, treeAssets, materials, 'song_broadleaf', -122.9, 6.75, 1.15, 0.18);
    plantCutPaperTree(stage, treeAssets, materials, 'song_flower_bush', -122.1, 6.45, 0.90, -0.35);
    // North & SW margin cut-paper trees & shrubs
    placeAsset('south_flag_shops', 'house', -123.6, -7.85, {yaw: 0.03, delay: 0.03, box: [2.65, 0.85]});
    plantCutPaperTree(stage, treeAssets, materials, 'song_pine', -120.2, -7.85, 1.04,  0.25);
    plantCutPaperTree(stage, treeAssets, materials, 'song_old_pine', -127.6, -7.85, 1.06, -0.20);
    plantCutPaperTree(stage, treeAssets, materials, 'song_pine', -130.6,  7.85, 1.02, -0.15);
    plantCutPaperTree(stage, treeAssets, materials, 'song_shrub', -129.6, 7.25, 0.92, 0.65);
  } else {
    placeAsset('ne_willows', 'tree', -122.9, 6.75, {yaw: 0.18, delay: 0.05, box: [0.95, 0.45]});
    placeAsset('south_flag_shops', 'house', -123.6, -7.85, {yaw: 0.03, delay: 0.03, box: [2.65, 0.85]});
    placeAsset('ne_willows', 'tree', -120.2, -7.85, {yaw:  0.25, delay: 0.04, box: [1.10, 0.45]});
    placeAsset('ne_willows', 'tree', -127.6, -7.85, {yaw: -0.20, delay: 0.04, box: [1.10, 0.45]});
    placeAsset('ne_willows', 'tree', -130.6,  7.85, {yaw: -0.15, delay: 0.04, box: [1.05, 0.45]});
  }

  // ---- Articulated Walking Street Citizens & Pack Animals + In-Place Micro-Motion -------------
  // (Zero stiff sliding on rigid sculpted tableaux!)
  const walkers = [
    ['official_red', -119.4, -0.15, -122.0, -0.35, 0.42, 0.4, 0.96],
    ['taoist_robe',  -120.0, 1.85,  -124.4, 1.75,  0.46, 1.7, 0.96],
    ['monk_robe',    -122.8, -0.35, -125.34, -0.25, 0.38, 3.0, 0.96],
    ['fan_stroller', -125.0, 1.80,  -128.6, 1.80,  0.44, 4.3, 0.96],
    ['woman_lotus',  -125.8, -0.25, -130.4, -0.25, 0.40, 5.1, 0.96],
  ].map(([role, x0, z0, x1, z1, speed, phase, scale]) =>
    addArticulatedWalker({sharedAssets, townsfolkAssets, materials, stage, scenery: root, path, role, x0, z0, x1, z1, speed, phase, scale}),
  ).filter(Boolean);

  const beasts = [
    addArticulatedBeast({
      sharedAssets, materials, stage, scenery: root, path,
      bodyType: 'donkey', horse: false,
      x0: -120.2, z0: 1.29, x1: -125.2, z1: 1.22, speed: 0.35, phase: 0.8, scale: 0.92,
    }),
  ].filter(Boolean);

  function update(dt = 0, motionTime = 0, playerPos = null) {
    void playerPos;
    // 1. Tall 3-stripe wine flag swaying gently in the breeze
    if (wineFlagBanner) {
      const a = foldOpenness(wineFlag);
      wineFlagBanner.rotation.y = Math.sin(motionTime * 1.9 + 0.4) * 0.16 * a;
      wineFlagBanner.rotation.z = Math.cos(motionTime * 1.3 + 0.2) * 0.05 * a;
    }

    // 2. Fortune stall hanging plaques (神课 / 看命 / 决疑) & master nod
    const stallActive = foldOpenness(fortuneStallGroup);
    if (fortunePlaques) {
      fortunePlaques.rotation.x = Math.sin(motionTime * 1.7 + 0.8) * 0.065 * stallActive;
    }
    if (fortuneMaster) {
      fortuneMaster.rotation.z = Math.sin(motionTime * 1.2) * 0.04 * stallActive;
    }

    // 3. Dozing man & supine sleeping guard subtle breathing
    const dozeActive = foldOpenness(dozingMan.obj);
    dozingMan.rig.scale.y = 1 + Math.sin(motionTime * 1.4) * 0.015 * dozeActive;

    const gateActive = foldOpenness(mansionGateGroup);
    if (mansionSleeper) {
      mansionSleeper.scale.y = 1 + Math.sin(motionTime * 1.25 + 1.1) * 0.02 * gateActive;
    }
    if (mansionHorse) {
      mansionHorse.rotation.y = Math.sin(motionTime * 0.9 + 0.5) * 0.05 * gateActive;
    }

    // 4. Dual sedans gentle in-place carrier sway + articulated bearers & lead horse
    const sedanActive = foldOpenness(sedansGroup);
    const baseY = sedansGroup.name==='dual_sedans_refined' ? carryLift : 0;
    if (sedanFront) {
      sedanFront.position.y = baseY + Math.abs(Math.sin(motionTime * 2.4)) * .004 * sedanActive;
      sedanFront.rotation.z = Math.sin(motionTime * 2.4) * .005 * sedanActive;
    }
    if (sedanRear) {
      sedanRear.position.y = baseY + Math.abs(Math.sin(motionTime * 2.4 + 0.9)) * .004 * sedanActive;
      sedanRear.rotation.z = Math.sin(motionTime * 2.4 + 0.9) * .005 * sedanActive;
    }
    for (const p of sedanEntourage) p.update(dt, motionTime);
    if (westBridgeWalker) westBridgeWalker.update(dt, motionTime);
    if (sedanLeadHorse) {
      const hActive = foldOpenness(sedanLeadHorse.root);
      sedanLeadHorse.pose(0, 0, motionTime * hActive);
    }

    // 5. Bamboo-mat ox cart sculpted oxen breathing, head nod & tail swish
    const oxActive = foldOpenness(oxCartGroup);
    animateOxCart(oxCartGroup, motionTime, oxActive);
    if (leadOx) {
      leadOx.rotation.z = Math.sin(motionTime * 1.6) * 0.05 * oxActive;
    }
    for (const c of oxCartCrew) c.update(dt, motionTime);

    // 6. Wandering monk serene sway & fan man actively waving his round palm fan
    const monkActive = foldOpenness(wanderingMonk.obj);
    wanderingMonk.rig.rotation.z = Math.sin(motionTime * 1.2 + 0.6) * 0.028 * monkActive;
    if (fanPivot) {
      const fanActive = foldOpenness(fanMan.obj);
      fanPivot.rotation.z = Math.sin(motionTime * 4.2) * 0.28 * fanActive;
    }

    // 7. NW alley pigs in-place snuffling bob (zero sliding!)
    if (alleyPigs) {
      const pigActive = foldOpenness(nwPigAlley.obj);
      alleyPigs.position.y = Math.abs(Math.sin(motionTime * 3.4)) * 0.016 * pigActive;
      alleyPigs.rotation.z = Math.sin(motionTime * 2.2) * 0.03 * pigActive;
    }

    // 8. Real articulated walking street citizens & pack donkey
    for (const w of walkers) w.update(dt, motionTime);
    for (const b of beasts) b.update(dt, motionTime);
  }

  update(0, 0, null);

  return {
    root,
    fortuneStallGroup,
    mansionGateGroup,
    sedansGroup,
    oxCartGroup,
    wineFlag,
    update,
  };
}
