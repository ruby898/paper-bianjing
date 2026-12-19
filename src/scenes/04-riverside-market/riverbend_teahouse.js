import {addStock, placeStock} from '../../paper/actors/stock.js';
import * as T from 'three';
import {plant, foldOpenness} from '../01-countryside/stage.js';
import {dryLand} from './terrain.js';
import {addArticulatedWalker} from './motion.js';

function cloneAsset(source, name, materials) {
  const src = source.getObjectByName(name);
  if (!src) throw new Error(`Missing Chapter 04 riverbend_teahouse asset: ${name}`);
  const obj = src.clone(true);
  obj.position.set(0, 0, 0);
  obj.traverse(o => {
    if (!o.isMesh) return;
    o.material = materials.paper({vary: false});
    o.castShadow = o.receiveShadow = true;
  });
  return obj;
}

export function buildRiverbendTeahouse({gltfScene, stock = null, sharedAssets, townsfolkAssets = null, materials, stage, scenery, path}) {
  const root = new T.Group();
  root.name = 'market-riverbend-teahouse';
  scenery.add(root);

  const fleetGroup = new T.Group();
  fleetGroup.name = '04-03-riverbend-fleet';
  root.add(fleetGroup);

  const teahouseGroup = new T.Group();
  teahouseGroup.name = '04-04-riverside-teahouse';
  root.add(teahouseGroup);

  function placeFoldable(parent, assetName, kind, x, z, yaw = 0, scale = 1) {
    const obj = cloneAsset(gltfScene, assetName, materials);
    obj.position.set(x, 0.012, z);
    obj.rotation.y = yaw;
    if (scale !== 1) obj.scale.setScalar(scale);
    parent.add(obj);
    stage.add(obj, kind);
    return obj;
  }

  function placeBuilding(parent, assetName, kind, x, z, yaw, bw, bh) {
    const obj = placeFoldable(parent, assetName, kind, x, z, yaw);
    if (bw && bh) path.addBox(x, z, bw, bh, yaw);
    return obj;
  }

  function foldActor(parent, rig, kind, flatHeight = 0.032, delay = 0) {
    const base = new T.Group();
    const leaf = new T.Group();
    leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight, wobble: 0.20, delay};
    leaf.add(rig);
    base.add(leaf);
    parent.add(base);
    stage.add(base, kind, false);
    return base;
  }

  function placeShared(name, x, z, size = 1, angle = 0, collideR = 0) {
    if (!sharedAssets || !sharedAssets.getObjectByName(name)) return null;
    if (dryLand(x, z) < 0.70) return null;
    plant(stage, sharedAssets, materials, name, x, z, size, angle);
    if (collideR > 0) path.addCircle(x, z, collideR);
    return true;
  }

  // ===============================================================================================
  // 04-03: Bian Riverbend & Moored Fleet (6 distinct boats + NW bank cottages & 2 bank walkers)
  // ===============================================================================================
  const boats = [];
  function addBoat(assetName, x, z, yaw, phase, amp = 0.018, bobAmp = 0.012, prototype = null) {
    const rig = prototype && stock ? new T.Group() : cloneAsset(gltfScene, assetName, materials);
    if (prototype) addStock(stock,prototype,rig,materials);

    const obj = foldActor(fleetGroup, rig, 'boat', 0.025);
    obj.position.set(x, 0.03, z);
    obj.rotation.y = yaw;
    const rec = {obj, rig, x, z, yaw, phase, amp, bobAmp, name: assetName};
    boats.push(rec);
    return rec;
  }

  // 1. Southmost moored long barge hugging the deep semicircular bay
  addBoat('barge_1_mast', -102.4, -0.95, -0.42, 0.4, 0.015, 0.010);

  // 2. Arched reed-mat canopy skiff tucked just north of barge 1
  addBoat('barge_2_small', -104.0, -2.45, -0.32, 1.3, 0.018, 0.011);

  // 3. Mid-cove high-sided unloading cargo barge with side helm-hut & cleated gangplank + porter
  addBoat('barge_3_unloading', -105.4, -4.05, -0.45, 2.2, 0.006, 0.005);

  // 4. Northernmost moored wide-beam barge with plump woven mat canopy
  addBoat('barge_4_wide', -106.6, -5.95, -0.62, 3.1, 0.015, 0.010);

  // 5. Mid-river moving barge heading NW with 5 bow lookouts & 4 leaning stern scullers
  const scullingBoat = addBoat('barge_5_sculling', -100.2, -2.15, -0.42, 0.9, 0.026, 0.018);
  const scullingCrew = scullingBoat.rig.getObjectByName('barge_5_sculling_crew');

  // 6. Small low single-canopy skiff moored near north bank
  addBoat('skiff_6_north', -103.4, -6.20, -0.52, 4.0, 0.022, 0.013);

  // 7. North-bank long moored barge & upper-river approaching barge east of the bend (04-00-overview.png top-right)
  // Repeated distant boats share the same bobbing rig as the hero vessels.
  addBoat('barge_1_mast', -95.4, -2.55, -0.14, 1.9, 0.016, 0.010, 'towed_lighter');
  addBoat('barge_2_small', -98.7, -3.75, -0.26, 3.3, 0.019, 0.012, 'rush_skiff');

  // NW bank waterside cottages & 2 bank pedestrians near gangplank landing
  placeBuilding(fleetGroup, 'nw_cottage_a', 'house', -109.0, -4.75, -0.58, 0.82, 0.56);
  placeBuilding(fleetGroup, 'nw_cottage_b', 'house', -110.2, -5.95, -0.52, 0.90, 0.65);
  placeBuilding(fleetGroup, 'nw_cottage_c', 'house', -111.0, -7.25, -0.40, 0.80, 0.54);

  const bankWalkersRig = cloneAsset(gltfScene, 'nw_bank_walkers', materials);
  const bankWalkers = foldActor(fleetGroup, bankWalkersRig, 'townsfolk', 0.032);
  bankWalkers.position.set(-107.7, 0.012, -3.85);
  bankWalkers.rotation.y = 0.35;
  path.addCircle(-107.7, -3.85, 0.26);

  // Subtle NW bank trees framing upper-left waterside cottages (strictly on dry land)
  for (const [kind, x, z, size, ang, r] of [
    ['bank_tree',  -111.1, -4.65, 0.96, -0.30, 0.24],
    ['old_willow', -111.4, -5.85, 0.88,  0.22, 0.24],
    ['willow',     -108.6, -3.55, 0.78, -0.40, 0.20],
  ]) {
    placeShared(kind, x, z, size, ang, r);
  }

  // ===============================================================================================
  // 04-04: Riverside Teahouse, East Annex, Hollow Ancient Tree & Layered South Foreground Roofs
  // Main road corridor |z - road(x)| <= 1.15 stays 100% walkable & unobstructed!
  // ===============================================================================================
  // A-grade riverside teahouse (north of road, facing south toward street)
  const house = placeBuilding(teahouseGroup, 'riverside_teahouse', 'inn', -108.2, -1.20, -0.18, 1.72, 1.05);
  const tea = house.getObjectByName('riverside_teahouse_body');
  // The vacant west tables sit 1 cm lower than the indoor tables.
  const indoor = .12 + .282, outdoor = .12 + .272;
  addStock(stock,'pitcher_stove',tea,materials,{x:-1.55,y:outdoor,z:-.035,scale:.86});
  addStock(stock,'bamboo_tray',tea,materials,{x:-1.52,y:outdoor,z:.62,scale:.87});
  addStock(stock,'tea_cup',tea,materials,{x:-1.52,y:outdoor+.033,z:.62,scale:.84});
  addStock(stock,'wide_dish',tea,materials,{x:-.58,y:indoor,z:.02});
  addStock(stock,'tea_cup',tea,materials,{x:.53,y:indoor,z:.06});
  addStock(stock,'wine_ewer',tea,materials,{x:.71,y:indoor,z:-.04,scale:.76});
  addStock(stock,'round_stool',tea,materials,{x:.04,y:.12,z:.70,scale:.92});
  addStock(stock,'pail_staves',tea,materials,{x:1.19,y:.12,z:.02,scale:.9});

  // East annex: reed-mat shelter with seated vendor, big dark umbrella, boat-pointing man & 2 passersby
  placeBuilding(teahouseGroup, 'teahouse_east_annex', 'inn', -105.5, -0.45, -0.26, 0.92, 0.85);

  // Iconic gnarled corner tree with dark trunk knot anchoring 04-04 / 04-05 boundary
  placeFoldable(teahouseGroup, 'hollow_ancient_tree', 'old_willow', -111.05, -1.25, 0.05);
  path.addCircle(-111.05, -1.25, 0.42);
  placeStock(stock,'grazing_pony',{stage,materials,path,x:-110.62,z:-.38,yaw:.36,scale:1.03,kind:'townsfolk',box:[.40,.14]});

  // Carrying-pole porter along south edge of teahouse main street (posed in place; articulated walkers stroll past)
  const streetPorterRig = cloneAsset(gltfScene, 'market_street_porter', materials);
  const streetPorter = foldActor(teahouseGroup, streetPorterRig, 'townsfolk', 0.032);
  streetPorter.position.set(-107.3, 0.012, 2.95);
  streetPorter.rotation.y = -0.18;
  path.addCircle(-107.3, 2.95, 0.22);

  // 2 large dark round umbrellas peeking above the south eaves
  for (const [ux, uz, uyaw] of [
    [-107.2, 3.60, 0.15],
    [-105.9, 3.90, -0.22],
  ]) {
    if (stock) {
      const parasol = placeStock(stock,'market_parasol',{stage,materials,x:ux,z:uz,yaw:uyaw,scale:1.11});
      parasol.getObjectByName('market_parasol').material = materials.paper({vary:false,color:0x625862});
      placeStock(stock,'rest_seat',{stage,materials,x:ux,z:uz-.14,yaw:uyaw,scale:.79});
    } else placeFoldable(teahouseGroup, 'south_eave_umbrella', 'bale', ux, uz, uyaw);
    path.addCircle(ux, uz, 0.38);
  }

  // 5 layered low-profile south foreground grey-tile roofs (all ridge y <= 1.72, never blocking scholar)
  placeBuilding(teahouseGroup, 'south_roof_main',     'house', -107.4, 4.95, -0.16, 2.32, 0.92);
  placeBuilding(teahouseGroup, 'south_roof_west',     'house', -110.6, 4.45, -0.08, 1.20, 0.82);
  placeBuilding(teahouseGroup, 'south_roof_mid',      'house', -108.8, 6.25, -0.12, 1.40, 0.94);
  placeBuilding(teahouseGroup, 'south_roof_east',     'house', -105.3, 6.05, -0.20, 1.42, 0.90);
  placeBuilding(teahouseGroup, 'south_roof_sw_gable', 'house', -110.7, 6.95,  0.06, 1.05, 0.96);

  // ---- North-West & South Margin Extensions (疏朗庭院树与远景村舍，不压边不叠屋) --------------
  if (stock) {
    placeStock(stock,'yard_cottage',{stage,materials,path,x:-110.7,z:-8.15,yaw:-.25,kind:'house',box:[.82,.56]});
  } else placeBuilding(fleetGroup, 'nw_cottage_a', 'house', -110.7, -8.15, -0.25, 0.82, 0.56);
  for (const [kind, x, z, size, ang] of [
    ['willow',     -109.0, -8.05, 0.86,  0.20],
    ['bank_tree',  -106.5,  7.95, 0.88, -0.25],
    ['old_willow', -110.1,  8.15, 0.90,  0.18],
  ]) {
    placeShared(kind, x, z, size, ang, 0.22);
  }

  // ===============================================================================================
  // Lively Fold-Gated Animations (gliding sculling barge + articulated walking street townsfolk)
  // ===============================================================================================
  const walkers = [
    ['scribe_scroll', -104.6, 3.60, -106.78, 3.02, 0.44, 0.2, 0.96],
    ['porter_pole',   -106.0, 1.30, -110.2, 0.30, 0.40, 1.7, 0.96],
    ['flower_seller',   -108.6, 2.55, -111.4, 1.95, 0.46, 3.0, 0.96],
  ].map(([role, x0, z0, x1, z1, speed, phase, scale]) =>
    addArticulatedWalker({sharedAssets, townsfolkAssets, materials, stage, scenery: teahouseGroup, path, role, x0, z0, x1, z1, speed, phase, scale}),
  ).filter(Boolean);

  let scullTime = 0;

  function update(dt = 0, motionTime = 0, playerPos = null) {
    void playerPos;
    const t = motionTime || 0;

    // 1. Gentle Bian River water bobbing & roll for all boats
    for (const b of boats) {
      const active = foldOpenness(b.obj);
      b.obj.position.y = 0.03 + Math.sin(t * 1.25 + b.phase) * b.bobAmp * active;
      b.obj.rotation.z = Math.sin(t * 1.05 + b.phase) * b.amp * active;
      b.obj.rotation.x = Math.cos(t * 0.88 + b.phase) * b.amp * 0.55 * active;
    }

    // 2. Mid-river sculling barge glides smoothly on water with rhythmic crew push-pull
    const scullActive = foldOpenness(scullingBoat.obj);
    scullTime += dt * scullActive;
    const drift = Math.sin(scullTime * 0.35) * 0.85;
    scullingBoat.obj.position.x = scullingBoat.x - drift * Math.cos(0.42);
    scullingBoat.obj.position.z = scullingBoat.z - drift * Math.sin(0.42);
    if (scullingCrew) {
      scullingCrew.rotation.z = Math.sin(t * 2.8) * 0.085 * scullActive;
    }

    // 3. In-place subtle sway on sculpted porter & bank walkers + articulated walking street townsfolk
    const porterActive = foldOpenness(streetPorter);
    streetPorter.rotation.z = Math.sin(t * 2.4 + 0.5) * 0.025 * porterActive;
    const walkerActive = foldOpenness(bankWalkers);
    bankWalkers.rotation.z = Math.sin(t * 1.9 + 1.2) * 0.020 * walkerActive;
    for (const w of walkers) w.update(dt, t);
  }

  update(0, 0, null);

  return {
    root,
    fleetGroup,
    teahouseGroup,
    boats,
    update,
  };
}
