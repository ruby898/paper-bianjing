import * as T from 'three';
import {plant, foldOpenness} from '../01-countryside/stage.js';
import {donkey} from '../01-countryside/caravan.js';
import {plantCutPaperTree} from '../../paper/actors/trees.js';
import {addArticulatedWalker, addPosedTownsfolk} from '../04-riverside-market/motion.js';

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
    if (treeAssets && treeAssets.getObjectByName('song_pine')) {
      const variety = name === 'old_willow' ? 'song_old_pine' : (name === 'bank_tree' ? 'song_broadleaf' : 'song_pine');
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
  // 3 eastbound laden camels (+X) kept south of road centerline (z ≈ 0.78..1.05) so the scholar
  // passes cleanly through the north half of the gate arch and along the inner-city avenue.
  const camelSpecs = [
    {asset: 'bactrian_camel',       x: -145.9, z: 1.60, yaw: 0.06, scale: 1.00, phase: 0.2},
    {asset: 'bactrian_camel_plume', x: -150.4, z: 1.58, yaw: 0.03, scale: 1.02, phase: 1.9},
    {asset: 'bactrian_camel',       x: -152.3, z: 1.72, yaw: 0.05, scale: 0.98, phase: 3.6},
  ];
  const camels = camelSpecs.map(spec => {
    const obj = placeAsset(spec.asset, 'horse', spec.x, spec.z, spec.yaw, spec.scale, camelsGroup, 0.043);
    if (path) path.addBox(spec.x, spec.z, 0.52, 0.23, spec.yaw);
    const body = obj.getObjectByName(`${spec.asset}_body`) || null;
    const head = obj.getObjectByName(`${spec.asset}_head`) || null;
    const tail = obj.getObjectByName(`${spec.asset}_tail`) || null;
    return {
      obj,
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
      role: 'merchant_hat', x: -151.35, z: 2.28, yaw: 1.38, scale: 0.96, radius: 0.16, phase: 0.5,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: camelsGroup, path,
      role: 'laborer_short', x: -153.25, z: 1.98, yaw: 1.48, scale: 0.95, radius: 0.16, phase: 2.1,
    }),
  ];

  // ---- 2. North Inner-Gate 3-Bay Tax Office Corridor (05-06 税务官署敞廊) -----------------------
  placeAsset('inner_tax_office', 'inn', -152.6, -4.2, 0, 1.0, taxOfficeGroup, 0.03);
  if (path) path.addBox(-152.6, -4.2, 2.18, 1.24, 0);

  // Tax official behind desk, clerks inspecting bales, porters with loads
  posedFolks.push(
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: taxOfficeGroup, path,
      role: 'official_red', x: -152.58, z: -4.52, yaw: 0.08, scale: 0.96, radius: 0, phase: 0.4,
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
      role: 'porter_pole', x: -151.55, z: -2.80, yaw: -0.42, scale: 0.95, radius: 0.16, phase: 3.4,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: taxOfficeGroup, path,
      role: 'laborer_short', x: -152.35, z: -2.86, yaw: 0.48, scale: 0.95, radius: 0.16, phase: 4.7,
    }),
  );

  // 1 pack donkey tethered near the west edge of the tax office
  let tetheredDonkey = null;
  if (sharedAssets && sharedAssets.getObjectByName('bales_body')) {
    const d = donkey(sharedAssets, materials, 'bales', false);
    const leaf = new T.Group();
    leaf.userData = {hinge: true, foldAngle: Math.PI / 2, flatHeight: 0.043, wobble: 0.18};
    for (const child of [...d.root.children]) leaf.add(child);
    d.root.add(leaf);
    d.root.position.set(-154.48, 0.012, -1.68);
    d.root.rotation.y = 1.38;
    d.root.scale.setScalar(0.94);
    taxOfficeGroup.add(d.root);
    stage.add(d.root, 'donkey', false);
    if (path) path.addCircle(-154.48, -1.68, 0.30);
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
  placeSharedTree('old_willow', -156.25, -5.85, 0.96, 0.25, 0.26);

  // ---- 4. Freight Flat-Cart & South Gate Slanted-Awning Booth (05-05 + 05-06) -------------------
  placeAsset('freight_flat_cart', 'bale', -154.35, 2.65, -0.08, 1.0, root, 0.04);
  if (path) path.addBox(-154.35, 2.65, 1.06, 0.50, -0.08);

  posedFolks.push(
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role: 'laborer_short', x: -155.55, z: 2.62, yaw: 1.48, scale: 0.96, radius: 0.16, phase: 0.9,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role: 'porter_pole', x: -153.25, z: 2.42, yaw: -1.62, scale: 0.96, radius: 0.16, phase: 2.4,
    }),
  );

  // South gate booth rotated yaw = PI so pavilion, slanted awning & twin umbrellas face -Z (street)
  // Placed at z = 5.65 -> backing house reaches z ≈ 6.91, strictly inside |z| <= 8.1!
  placeAsset('south_gate_booth', 'house', -151.8, 5.65, Math.PI, 1.0, root, 0.03);
  if (path) path.addBox(-151.8, 5.65, 2.25, 1.28, 0);

  // 2 patrons conversing under the slanted cloth awning
  posedFolks.push(
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role: 'citizen_cream', x: -151.22, z: 5.26, yaw: -1.45, scale: 0.92, radius: 0, phase: 1.3,
    }),
    addPosedTownsfolk({
      townsfolkAssets, materials, stage, scenery: root, path,
      role: 'citizen_sage', x: -151.92, z: 5.26, yaw: 1.45, scale: 0.92, radius: 0, phase: 3.7,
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
    ['citizen_indigo', -149.0, -0.35, -152.6, -0.45, 0.42, 0.4, 0.95],
    ['woman_teal',     -152.8,  0.12, -156.4,  0.06, 0.38, 2.0, 0.94],
    ['merchant_hat',   -150.2, -0.82, -154.1, -0.88, 0.40, 3.5, 0.96],
    ['elder_cane',     -154.4,  0.22, -156.6,  0.18, 0.32, 5.1, 0.94],
  ].map(([role, x0, z0, x1, z1, speed, phase, scale]) =>
    addArticulatedWalker({
      sharedAssets, townsfolkAssets, materials, stage, scenery: root, path,
      role, x0, z0, x1, z1, speed, phase, scale,
    }),
  ).filter(Boolean);

  const activePosed = posedFolks.filter(Boolean);

  function update(dt = 0, motionTime = 0) {
    const t = motionTime || 0;

    // 1. Bactrian camel caravan subtle head-bob, breathing body sway & tail swish
    for (const c of camels) {
      const open = foldOpenness(c.obj);
      if (c.body) {
        c.body.position.y = c.bodyBaseY + Math.sin(t * 1.65 + c.phase) * 0.010 * open;
        c.body.rotation.z = Math.sin(t * 0.85 + c.phase) * 0.018 * open;
      }
      if (c.head) {
        c.head.rotation.z = c.headBaseRotZ + Math.sin(t * 1.45 + c.phase + 0.6) * 0.055 * open;
        c.head.rotation.y = c.headBaseRotY + Math.cos(t * 0.95 + c.phase) * 0.045 * open;
      }
      if (c.tail) {
        c.tail.rotation.x = Math.sin(t * 2.1 + c.phase) * 0.09 * open;
      }
    }

    // 2. Tethered tax-office pack donkey gentle idle pose
    if (tetheredDonkey) {
      const open = foldOpenness(tetheredDonkey.root);
      tetheredDonkey.pose(0.4, 0, t * open);
    }

    // 3. Posed townsfolk subtle idle sway & articulated walkers
    for (const p of activePosed) p.update(dt, t);
    for (const w of walkers) w.update(dt, t);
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
