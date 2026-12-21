import {beat} from '../../paper/actors/rhythm.js';
import * as T from 'three';
import {addStock, placeStock} from '../../paper/actors/stock.js';
import {plant, foldOpenness} from '../01-countryside/stage.js';
import {donkey} from '../01-countryside/caravan.js';
import {plantCutPaperTree} from '../../paper/actors/trees.js';
import {addArticulatedWalker, addPosedTownsfolk} from '../04-riverside-market/motion.js';

// The laden camel closes the gap once, then waits short of the open gate.
// Distance drives opposing diagonal pairs. Rotate about the hip and correct
// the lowest point of the broad padded foot, including on a halted stride.
function approachGate(obj,spec){
  const legs=['fl','fr','bl','br'].map(id=>{
    const node=obj.getObjectByName(spec.asset+'_leg_'+id);
    const vertices=node.geometry.attributes.position;
    const sole=[];
    for(let i=0;i<vertices.count;i++){
      if(vertices.getY(i)<.04-node.position.y)sole.push([vertices.getX(i),vertices.getY(i)]);
    }
    return {node,sole,rest:node.rotation.z,sign:Math.sign(node.rotation.z)};
  });
  const dx=Math.cos(spec.yaw),dz=-Math.sin(spec.yaw);
  let elapsed=0;
  return (dt,reader,open)=>{
    if(!reader||elapsed>=6||open<.98||obj.userData.foldStage?.overview)return;
    const x=reader.x-obj.position.x,z=reader.z-obj.position.z;
    if(x*x+z*z>36)return;
    const ahead=x*dx+z*dz,side=Math.abs(z*dx-x*dz);
    const free=ahead>0 && side<.49 ? T.MathUtils.smoothstep(ahead,.94,1.36) : 1;
    if(!free)return;
    elapsed=Math.min(6,elapsed+dt*free);
    const u=T.MathUtils.smoothstep(elapsed,0,6);
    obj.position.x=spec.x+1.52*u*dx;
    obj.position.z=spec.z+1.52*u*dz;
    const stride=4*Math.PI*u;
    const swing=Math.sin(stride), weight=Math.sin(Math.PI*u);
    for(const {node,sole,rest,sign} of legs){
      const angle=rest*(1-weight)+sign*.29*Math.cos(stride)*weight;
      const c=Math.cos(angle),s=Math.sin(angle);
      let floor=0;
      for(const [x,y] of sole)floor=Math.min(floor,x*s+y*c);
      node.rotation.z=angle;
      node.position.y=-floor+.054*Math.max(0,-sign*swing)*weight;
    }
  };
}

function cloneAsset(source, name, materials) {
  const src = source.getObjectByName(name);
  if (!src) throw new Error(`Missing Chapter 05 inner_camels asset: ${name}`);
  const obj = src.clone(true);
  obj.position.set(0, 0, 0);
  obj.rotation.set(0, 0, 0);
  obj.scale.set(1, 1, 1);
  obj.traverse(o => {
    if (!o.isMesh) return;
    o.material = materials.paper({vary: false});
    o.castShadow = o.receiveShadow = true;
  });
  return obj;
}

export function buildInnerCamels({
  gltfScene,
  stock = null,
  sharedAssets = null,
  treeAssets = null,
  pineAssets = null,
  townsfolkAssets = null,
  vehiclesAssets = null,
  materials,
  stage,
  scenery,
  path,
}) {
  void vehiclesAssets;

  const root = new T.Group();
  root.name = 'gate-inner-camels';
  scenery.add(root);

  const camelsGroup = new T.Group();
  camelsGroup.name = 'gate-camel-caravan';
  root.add(camelsGroup);

  const taxOfficeGroup = new T.Group();
  taxOfficeGroup.name = 'gate-tax-office';
  root.add(taxOfficeGroup);

  const bowShopGroup = new T.Group();
  bowShopGroup.name = 'gate-bow-shop';
  root.add(bowShopGroup);

  function placeAsset(assetName, kind, x, z, yaw = 0, scale = 1, parentGroup = root, flatHeight = 0.04) {
    const model = cloneAsset(gltfScene, assetName, materials);
    const base = new T.Group();
    base.name = assetName;
    const leaf = new T.Group();
    leaf.name = `${assetName}_hinge`;
    leaf.userData = {
      hinge: true,
      foldAngle: Math.PI / 2,
      flatHeight,
      wobble: kind === 'inn' || kind === 'house' ? 0.12 : 0.18,
    };
    leaf.add(model);
    base.add(leaf);
    base.position.set(x, 0.012, z);
    base.rotation.y = yaw;
    if (scale !== 1) base.scale.setScalar(scale);
    parentGroup.add(base);
    stage.add(base, kind, false);
    return base;
  }

  function placeSharedTree(name, x, z, size = 1, angle = 0, collideR = 0) {
    const variety = name === 'bank_tree' ? 'song_broadleaf' : 'song_willow';
    if (treeAssets?.getObjectByName(variety)) {
      plantCutPaperTree(stage, treeAssets, materials, variety, x, z, size, angle);
      if (path && collideR > 0) path.addCircle(x, z, collideR);
      return true;
    }
    if (pineAssets && pineAssets.getObjectByName('moat_pine')) {
      const rig = cloneAsset(pineAssets, 'moat_pine', materials);
      const grp = new T.Group();
      const leaf = new T.Group();
      leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.04, wobble: 0.14, delay: 0.04};
      leaf.add(rig);
      grp.add(leaf);
      grp.position.set(x, 0.012, z);
      grp.rotation.y = angle;
      grp.scale.setScalar(size);
      root.add(grp);
      stage.add(grp, 'tree', false);
      if (path && collideR > 0) path.addCircle(x, z, collideR);
      return true;
    }
    if (!sharedAssets || !sharedAssets.getObjectByName(name)) return null;
    plant(stage, sharedAssets, materials, name, x, z, size, angle);
    if (path && collideR > 0) path.addCircle(x, z, collideR);
    return true;
  }

  // ---- 1. Eastbound Bactrian Camel Caravan (05-05 + 05-04 east gate mouth) ----------------------
  // 3 eastbound laden camels (+X) kept south of road centerline (z ≈ 1.53..1.72) so the scholar
  // passes cleanly through the north half of the gate arch and along the inner-city avenue.
  const camelSpecs = [
    {asset: 'bactrian_camel',       x: -145.9, z: 3.55, yaw: 0.06, scale: 1.00, phase: 0.2},
    {asset: 'bactrian_camel_plume', x: -150.4, z: 2.75, yaw: -0.12, scale: 1.02, phase: 1.9, advance:true},
    {asset: 'bactrian_camel', stockId: 'caravan_camel', x: -152.3, z: 2.45, yaw: -0.12, scale: 0.98, phase: 3.6},
  ];
  const camels = camelSpecs.map(spec => {
    // Give the last animal its lighter travelling packs and lower head.
    const tailCamel = spec.stockId && placeStock(stock, spec.stockId, {
      stage, materials, path, x: spec.x, z: spec.z, yaw: spec.yaw, scale: 1.24, kind: 'horse',
    });
    if (tailCamel) {
      camelsGroup.add(tailCamel);
      for (const side of [-1, 1]) {
        addStock(stock, 'wrapped_cargo', tailCamel.children[0], materials, {
          x: -.06, y: .66, z: side * .122, scale: .52,
        });
      }
    }
    const obj = tailCamel || placeAsset(spec.asset, 'horse', spec.x, spec.z, spec.yaw, spec.scale, camelsGroup, 0.043);
    if (path) path.addBox(spec.x, spec.z, 0.52, 0.23, spec.yaw, obj.position);
    const body = obj.getObjectByName(`${spec.asset}_body`) || null;
    const head = obj.getObjectByName(`${spec.asset}_head`) || null;
    const tail = obj.getObjectByName(`${spec.asset}_tail`) || null;
    return {
      obj,
      advance:spec.advance ? approachGate(obj,spec) : null,
      body,
      head,
      tail,
      bodyBaseY: body ? body.position.y : 0,
      headBaseRotZ: head ? head.rotation.z : 0,
      headBaseRotY: head ? head.rotation.y : 0,
      phase: spec.phase,
    };
  });

  // 2 posed camel-drivers beside the inner-gate camels (gentle idle sway, zero ice-skating)
  const posedFolks = [
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: camelsGroup, path,
      role: 'merchant_hat', x: -151.35, z: 3.35, yaw: 1.38, scale: 0.96, radius: 0.16, phase: 0.5,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: camelsGroup, path,
      role: 'laborer_short', x: -153.25, z: 2.85, yaw: 1.48, scale: 0.95, radius: 0.16, phase: 2.1,
    }),
  ];

  // ---- 2. North Inner-Gate 3-Bay Tax Office Corridor (05-06 税务官署敞廊) -----------------------
  const office = placeAsset('inner_tax_office', 'inn', -152.6, -4.2, 0, 1.0, taxOfficeGroup, 0.03);
  // Local coordinates keep the ledger, weighing table and storage on their
  // respective plinths as the entire office folds down.
  const hall = office.getObjectByName('inner_tax_office_hinge');
  addStock(stock, 'slips', hall, materials, {x: -.37, y: .495, z: .25});
  addStock(stock, 'tea_cup', hall, materials, {x: .40, y: .495, z: .10});
  addStock(stock, 'drawers', hall, materials, {x: -1.75, y: .08, z: .06, yaw: Math.PI / 2});
  addStock(stock, 'altar', hall, materials, {x: -1.14, y: .08, z: .44, scale: 1.10});
  addStock(stock, 'steelyard', hall, materials, {x: -1.12, y: .454, z: .44, scale: .88});
  addStock(stock, 'travel_chest', hall, materials, {x: 1.50, y: .46, z: .31, scale: .88});
  addStock(stock, 'wrapped_cargo', hall, materials, {x: 1.11, y: .66, z: -.69, scale: .87});
  addStock(stock, 'bedroll', hall, materials, {x: 1.59, y: .66, z: -.69, scale: .72});
  addStock(stock, 'back_chair', hall, materials, {x: .97, y: .08, z: -.34, yaw: .56});
  const annex = placeStock(stock, 'inspection_bay', {
    stage, materials, path, x: -155.90, z: -4.59, scale: 1.08, kind: 'house', box: [.84, .50],
  });
  if (annex) {
    taxOfficeGroup.add(annex);
    addStock(stock, 'wrapped_cargo', annex.children[0], materials, {x: -.43, y: .41, z: .32});
    addStock(stock, 'slips', annex.children[0], materials, {x: -.07, y: .41, z: .34});
  }
  if (path) path.addBox(-152.6, -4.2, 2.18, 1.24, 0);

  // Tax official behind desk, clerks inspecting bales, porters with loads
  posedFolks.push(
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: taxOfficeGroup, path,
      role: 'official_red', x: -152.58, z: -4.32, yaw: 0.08, scale: 0.96, radius: 0, phase: 0.4,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: taxOfficeGroup, path,
      role: 'official_green', x: -153.08, z: -3.98, yaw: 0.62, scale: 0.94, radius: 0, phase: 1.6,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: taxOfficeGroup, path,
      role: 'merchant_cap', x: -151.25, z: -4.32, yaw: -0.18, scale: 0.94, radius: 0, phase: 2.8,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: taxOfficeGroup, path,
      role: 'porter_pole', x: -150.58, z: -2.44, yaw: -0.42, scale: 0.95, radius: 0.16, phase: 3.4,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: taxOfficeGroup, path,
      role: 'laborer_short', x: -152.35, z: -2.86, yaw: 0.48, scale: 0.95, radius: 0.16, phase: 4.7,
    }),
  );

  // The office floor is one step above the road. The two porters stay outside.
  for (const person of posedFolks) {
    if (person?.obj.parent === taxOfficeGroup && person.obj.position.z < -3.2) person.obj.position.y += .08;
  }

  // Two pack donkeys in front of the inspection office, on the north edge of the street.
  const packDonkey = placeStock(stock, 'load_donkey', {
    stage, materials, path, x: -153.40, z: -1.75, yaw: .18, scale: 1.06, kind: 'donkey', box: [.34,.20],
  });
  if (packDonkey) {
    taxOfficeGroup.add(packDonkey);
    const post = placeStock(stock, 'hitch', {
      stage, materials, path, x: -152.85, z: -1.97, yaw: -.2, radius: .08,
    });
    taxOfficeGroup.add(post);
  }

  let tetheredDonkey = null;
  if (sharedAssets?.getObjectByName('saddle_body')) {
    const d = donkey(sharedAssets, materials, 'saddle', false);
    addStock(stock, 'wrapped_cargo', d.body, materials, {y: .144, z: -.025, scale: .92});
    const leaf = new T.Group();
    leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.043, wobble: 0.18};
    for (const child of [...d.root.children]) leaf.add(child);
    d.root.add(leaf);
    d.root.position.set(-154.40, 0.012, -1.61);
    d.root.rotation.y = 1.38;
    d.root.scale.setScalar(0.94);
    taxOfficeGroup.add(d.root);
    stage.add(d.root, 'donkey', false);
    if (path) path.addCircle(d.root.position.x, d.root.position.z, .30);
    tetheredDonkey = d;
  }

  // ---- 3. Bow-Testing Artisan & Iron-Hooped Barrels Shop (05-06 张弓试箭铺面) -------------------
  placeAsset('bow_tester_shop', 'house', -155.8, -2.85, 0, 1.0, bowShopGroup, 0.03);
  if (path) path.addBox(-155.8, -2.85, 1.22, 0.90, 0);

  // 2 onlookers watching the artisan test the recurve bow
  posedFolks.push(
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: bowShopGroup, path,
      role: 'citizen_ochre', x: -155.02, z: -1.82, yaw: -2.55, scale: 0.95, radius: 0.16, phase: 1.1,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: bowShopGroup, path,
      role: 'citizen_indigo', x: -156.48, z: -1.76, yaw: 2.62, scale: 0.95, radius: 0.16, phase: 2.9,
    }),
  );

  // Gnarled ancient tree in open ground behind the bow-testing shop (clear of both roofs!)
  if (stock) {
    const elm = placeStock(stock, 'nesting_elm', {
      stage, materials, path, x: -154.53, z: -2.24, yaw: .16, scale: 1.24, kind: 'willow', radius: .15,
    });
    bowShopGroup.add(elm);
  } else {
    placeSharedTree('old_willow', -156.25, -5.85, .96, .25, .26);
  }

  // ---- 4. Freight Flat-Cart & South Gate Slanted-Awning Booth (05-05 + 05-06) -------------------
  // Behind the laden open cart the smaller covered wagon has a mule between
  // its shafts. The wagon origin is the axle, not the footprint centre.
  const wagon = placeStock(stock, 'covered_wagon', {
    stage, materials, path, x: -156.46, z: 1.75, yaw: -.04, scale: 1.02,
  });
  if (wagon) {
    root.add(wagon);
    addStock(stock, 'draft_mule', wagon.children[0], materials, {x: 1.06, scale: 1.08});
    addStock(stock, 'grain_sack', wagon.children[0], materials, {x: .16, y: .32, z: .06, scale: .73});
    path.addBox(-155.91, 1.77, 1.04, .33, -.04);
  }
  placeAsset('freight_flat_cart', 'bale', -154.35, 3.05, -0.08, 1.0, root, 0.04);
  if (path) path.addBox(-154.35, 3.05, 1.06, 0.50, -0.08);

  posedFolks.push(
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role: 'laborer_short', x: -155.55, z: 2.98, yaw: 1.48, scale: 0.96, radius: 0.16, phase: 0.9,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role: 'porter_pole', x: -153.25, z: 3.45, yaw: -1.62, scale: 0.96, radius: 0.16, phase: 2.4,
    }),
  );

  // South gate booth rotated yaw = PI so pavilion, slanted awning & twin umbrellas face -Z (street)
  // Placed at z = 5.65 -> backing house reaches z ≈ 6.91, strictly inside |z| <= 8.1!
  const booth = placeAsset('south_gate_booth', 'house', -151.8, 5.65, Math.PI, 1.0, root, 0.03);
  const awning = booth.getObjectByName('south_gate_booth_hinge');
  addStock(stock, 'wine_ewer', awning, materials, {x: -.47, y: .38, z: .21, scale: .85});
  addStock(stock, 'tea_cup', awning, materials, {x: -.63, y: .38, z: .34, scale: .9});
  addStock(stock, 'tea_cup', awning, materials, {x: -.36, y: .38, z: .35, scale: .9});
  addStock(stock, 'wide_dish', awning, materials, {x: -.50, y: .38, z: .40, scale: .65});
  addStock(stock, 'pitcher_stove', awning, materials, {x: -.86, z: .01});
  if (path) path.addBox(-151.8, 5.65, 2.25, 1.28, 0);

  // 2 patrons conversing under the slanted cloth awning
  posedFolks.push(
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role: 'citizen_cream', x: -150.72, z: 5.13, yaw: -1.45, scale: 0.92, radius: 0, phase: 1.3,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role: 'citizen_sage', x: -151.89, z: 5.05, yaw: 1.45, scale: 0.92, radius: 0, phase: 3.7,
    }),
  );

  // North & south margin trees strictly in open ground (clear of tax office, bow shop & south booth roofs!)
  for (const [kind, tx, tz, sz, ang] of [
    ['willow',    -152.85, -7.55, 0.90, -0.30],
    ['bank_tree', -155.35, -7.25, 0.92,  0.22],
    ['bank_tree', -155.65,  6.45, 0.92, -0.25],
    ['willow',    -153.85,  7.75, 0.88,  0.35],
  ]) {
    placeSharedTree(kind, tx, tz, sz, ang, 0.24);
  }

  // ---- 5. Articulated Street Walkers (strolling cleanly north of camel lane, NO whips!) ---------
  const walkers = [
    ['citizen_indigo', -150.20,  0.95, -152.4,  0.75, 0.42, 0.4, 0.95],
    ['woman_teal',     -152.8,   0.35, -156.4,  0.12, 0.38, 2.0, 0.94],
    ['merchant_hat',   -150.2,  -0.35, -154.1, -0.55, 0.40, 3.5, 0.96],
    ['elder_cane',     -154.4,   0.65, -156.6,  0.50, 0.32, 5.1, 0.94],
  ].map(([role, x0, z0, x1, z1, speed, phase, scale]) =>
    addArticulatedWalker({
      sharedAssets, townsfolkAssets, materials, stage, scenery: root, path,
      role, x0, z0, x1, z1, speed, phase, scale,
    }),
  ).filter(Boolean);

  // The crowd splits around the camel train. Keep the northern walking pair clear.
  for (const [role, x, z, yaw] of [
    ['official_green', -150.32, -1.04, -1.28], ['scribe_scroll', -150.85, -0.98, 1.96],
    ['merchant_cap', -150.97, -1.45, .82], ['shop_clerk', -151.66, -1.14, -.52],
    ['citizen_ochre', -152.09, -0.87, 2.58], ['woman_teal', -152.28, -1.36, .44],
    ['elder_cane', -149.88, 3.55, -.94], ['citizen_sage', -150.35, 3.88, 1.92],
    ['child_boy', -150.04, 4.12, -2.56], ['fan_stroller', -150.72, 3.50, .96],
    ['porter_pole', -151.28, 4.18, 1.6], ['woman_ochre', -152.05, 3.72, -1.8],
    ['child_girl', -152.42, 3.56, .84], ['merchant_hat', -152.64, 4.08, 2.47],
  ]) {
    posedFolks.push(addPosedTownsfolk({townsfolkAssets, materials, stage, scenery: root, path,
      role, x, z, yaw, radius: .14, scale: .95, phase: posedFolks.length * 1.61}));
  }

  const activePosed = posedFolks.filter(Boolean);

  function update(dt = 0, motionTime = 0, playerPos) {
    const t = motionTime || 0;

    // 1. Bactrian camel caravan subtle head-bob, breathing body sway & tail swish
    for (const c of camels) {
      const open = foldOpenness(c.obj);
      c.advance?.(dt,playerPos,open);
      if (c.body) {
        c.body.position.y = c.bodyBaseY + Math.sin(t * 1.65 + c.phase) * 0.010 * open;
        c.body.rotation.z = Math.sin(t * 0.85 + c.phase) * 0.018 * open;
      }
      if (c.head) {
        c.head.rotation.z = c.headBaseRotZ + (Math.sin(t * 1.45 + c.phase + 0.6)*.055-.18*beat(t+c.phase,8.9,1.15,3.54))*open;
        c.head.rotation.y = c.headBaseRotY + Math.cos(t * 0.95 + c.phase) * 0.045 * open;
      }
      if (c.tail) {
        c.tail.rotation.x = Math.sin(t * 4.1 + c.phase)*.27*beat(t+c.phase,7.82,.45,2.31)*open;
      }
    }

    // 2. Tethered tax-office pack donkey gentle idle pose
    if (tetheredDonkey) {
      const open = foldOpenness(tetheredDonkey.root);
      tetheredDonkey.pose(0.4, 0, t * open);
    }

    // 3. Posed townsfolk subtle idle sway & articulated walkers
    for (const p of activePosed) p.update(dt, t);
    for (const w of walkers) w.update(dt, t, playerPos);
  }

  update(0, 0);

  return {
    root,
    camelsGroup,
    taxOfficeGroup,
    bowShopGroup,
    update,
  };
}
