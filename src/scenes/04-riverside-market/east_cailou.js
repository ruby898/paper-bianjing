import {addStock, placeStock} from '../../paper/actors/stock.js';
import * as T from 'three';
import {plant, foldOpenness} from '../01-countryside/stage.js';
import {dryLand, road} from './terrain.js';
import {addArticulatedWalker, addArticulatedBeast} from './motion.js';

function cloneAsset(source, name, materials) {
  const src = source.getObjectByName(name);
  if (!src) throw new Error(`Missing 04-riverside-market east_cailou asset: ${name}`);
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
 * Create a warm Song-paper vertical calligraphy decal plane using CanvasTexture.
 * Attached as a child of a foldable mesh so it folds cleanly with its parent.
 */
function makeCalligraphyPlane(lines, width, height, {
  bg = '#ede3c4',
  ink = '#2b2019',
  border = '#5b3f2d',
  fontSize = 64,
  pxW = 160,
  pxH = 240,
} = {}) {
  if (typeof document === 'undefined') {
    const fallback = new T.Mesh(
      new T.PlaneGeometry(width, height),
      new T.MeshStandardMaterial({color: bg, side: T.DoubleSide}),
    );
    fallback.castShadow = false;
    fallback.receiveShadow = true;
    return fallback;
  }
  const canvas = document.createElement('canvas');
  canvas.width = pxW;
  canvas.height = pxH;
  const ctx = canvas.getContext('2d');

  // Warm parchment fill + subtle ink frame
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, pxW, pxH);
  if (border) {
    ctx.strokeStyle = border;
    ctx.lineWidth = Math.max(3, Math.round(pxW * 0.035));
    ctx.strokeRect(6, 6, pxW - 12, pxH - 12);
  }

  // Draw vertical columns right-to-left (Song calligraphy layout)
  ctx.fillStyle = ink;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = `700 ${fontSize}px "Songti SC", "STSong", "Noto Serif CJK SC", "KaiTi", serif`;

  const colCount = lines.length;
  for (let c = 0; c < colCount; c++) {
    const chars = [...lines[c]];
    // Column 0 is rightmost in traditional vertical Chinese layout
    const cx = pxW * (1 - (c + 0.5) / colCount);
    const padY = pxH * 0.16;
    const usableH = pxH - padY * 2;
    const stepY = chars.length > 1 ? usableH / (chars.length - 1) : 0;
    for (let r = 0; r < chars.length; r++) {
      const cy = chars.length > 1 ? padY + r * stepY : pxH * 0.5;
      ctx.fillText(chars[r], cx, cy);
    }
  }

  const tex = new T.CanvasTexture(canvas);
  tex.colorSpace = T.SRGBColorSpace;
  tex.anisotropy = 4;

  const mat = new T.MeshStandardMaterial({
    map: tex,
    roughness: 0.92,
    metalness: 0.0,
    side: T.DoubleSide,
  });
  const mesh = new T.Mesh(new T.PlaneGeometry(width, height), mat);
  mesh.castShadow = false;
  mesh.receiveShadow = true;
  return mesh;
}

export function buildEastCailou({gltfScene, stock = null, sharedAssets, townsfolkAssets = null, materials, stage, scenery, path}) {
  const root = new T.Group();
  root.name = 'market-east-cailou';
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

  function placeBuilding(assetName, kind, x, z, yaw, bw, bh, scale = 1) {
    const obj = placeFoldable(assetName, kind, x, z, yaw, scale);
    if (bw && bh) path.addBox(x, z, bw, bh, yaw);
    return obj;
  }

  function placeProp(assetName, kind, x, z, yaw = 0, collideR = 0, scale = 1) {
    const obj = placeFoldable(assetName, kind, x, z, yaw, scale);
    if (collideR > 0) path.addCircle(x, z, collideR);
    return obj;
  }

  function placeSharedTree(name, x, z, size = 1, angle = 0, collideR = 0) {
    if (!sharedAssets || !sharedAssets.getObjectByName(name)) return null;
    if (dryLand(x, z) < 0.35) return null;
    plant(stage, sharedAssets, materials, name, x, z, size, angle);
    if (collideR > 0) path.addCircle(x, z, collideR);
    return true;
  }

  // ===============================================================================================
  // 04-01: 十千脚店彩楼与街角摊群 (x ∈ [-92.2, -98.1])
  // Main road runs along road(x): (-92.2, 5.95) -> (-95.4, 5.45) -> (-99.6, 4.35).
  // All static obstacles kept strictly outside |z - road(x)| <= 1.15!
  // ===============================================================================================

  // A-grade Landmark: 十千脚店彩楼欢门 (shifted east right beside Ch03 SW bridgehead market!)
  const cailouGroup = placeBuilding('shiqian_cailou', 'inn', -93.95, 3.85, 0.32, 1.08, 0.46);
  const cailouBody = cailouGroup.getObjectByName('shiqian_cailou_body');
  // Fine fittings share the same crease as the existing high bamboo tower.
  addStock(stock,'round_lantern',cailouBody,materials,{x:-.94,y:.96,z:.60,scale:.84});
  addStock(stock,'sealed_wine',cailouBody,materials,{x:-.75,y:.06,z:.28,scale:.89});
  addStock(stock,'wine_vat',cailouBody,materials,{x:-.44,y:.06,z:.25,scale:.77});
  const wineBanner = cailouGroup.getObjectByName('wine_banner');

  // Attach crisp Song-calligraphy decals directly to cailouBody & wineBanner so they fold cleanly!
  if (cailouBody) {
    // Square lantern sign box: "十千脚店" (front +Z & east +X faces)
    const signFront = makeCalligraphyPlane(['十千', '脚店'], 0.30, 0.41, {fontSize: 64, pxW: 180, pxH: 240});
    signFront.position.set(-0.64, 0.75, 0.916);
    cailouBody.add(signFront);

    const signSide = makeCalligraphyPlane(['十千', '脚店'], 0.26, 0.41, {fontSize: 60, pxW: 168, pxH: 240});
    signSide.position.set(-0.464, 0.75, 0.76);
    signSide.rotation.y = Math.PI * 0.5;
    cailouBody.add(signSide);

    // Vertical plaque: "美禄" on right inner column
    const plaqueMeilu = makeCalligraphyPlane(['美禄'], 0.115, 0.38, {fontSize: 58, pxW: 96, pxH: 220});
    plaqueMeilu.position.set(0.34, 0.87, 0.576);
    cailouBody.add(plaqueMeilu);

    // Vertical plaque: "天之" under front-right eave
    const plaqueTianzhi = makeCalligraphyPlane(['天之'], 0.115, 0.34, {fontSize: 56, pxW: 96, pxH: 200});
    plaqueTianzhi.position.set(1.02, 1.09, 0.736);
    cailouBody.add(plaqueTianzhi);
  }
  if (wineBanner) {
    // Subtle vertical calligraphy inside the center cream cartouche of the blue-white striped wine banner
    const bannerCartouche = makeCalligraphyPlane(['新酒'], 0.095, 0.23, {
      bg: '#ede3c4',
      ink: '#344759',
      border: null,
      fontSize: 44,
      pxW: 80,
      pxH: 180,
    });
    bannerCartouche.position.set(0.0, -0.42, 0.015);
    wineBanner.add(bannerCartouche);
  }

  // Tall slender chicken-finial cross-pole (鸡顶十字望杆) right west of Ch03 cutlery stall
  placeProp('chicken_pole', 'fence', -91.25, 4.55, 0.20, 0.14);

  // High-spoked-wheel arched cargo cart piled with baskets/bundles + 2 bending loaders (open plaza south-east of cailou, zero overlap!)
  placeBuilding('loaded_cart', 'bale', -91.95, 5.15, 0.24, 0.48, 0.24);

  // Tilted big dark umbrella food stall right in front-east of cailou (cleanly separated from cart & cailou)
  placeProp('umbrella_stall', 'bale', -93.05, 4.25, 0.22, 0.26);

  // Saddled horse/mule resting head-down outside the wooden picket fence
  const tetheredHorse = placeProp('tethered_horse', 'townsfolk', -94.25, 4.45, 0.28, 0.16);
  addStock(stock,'hitch',tetheredHorse.getObjectByName('tethered_horse_body'),materials,{x:.52,z:-.10});
  const horseTail = tetheredHorse.getObjectByName('tethered_horse_tail');

  // Foreground 3 iconic figure groups (posed in place — rigid single-mesh figures never ice-skate!)
  const fgWaiter = placeProp('street_waiter', 'townsfolk', -93.45, 6.85, 0.18, 0.16);
  const fgAdultChild = placeProp('adult_child', 'townsfolk', -92.65, 7.05, 0.08, 0.20);
  const fgPeddler = placeProp('straw_hat_peddler', 'townsfolk', -91.75, 7.15, -0.10, 0.18);

  // ===============================================================================================
  // 04-02: 二层酒楼雅座与合院瓦顶 (shifted east to close gap: x ∈ [-96.0, -104.2])
  // ===============================================================================================

  // A-grade Landmark: 二层五开间酒楼 (pulled south alongside the narrower road so the deep semicircular bay wraps behind it!)
  const pavilionGroup = placeBuilding('wine_pavilion', 'inn', -98.85, 3.15, -0.26, 1.82, 0.70);
  const pavilionBody = pavilionGroup.getObjectByName('wine_pavilion_body');
  // Second floor table in the left open bay, local top 1.12 + .28 + .032.
  addStock(stock,'wine_ewer',pavilionBody,materials,{x:-.94,y:1.432,z:.085,scale:.78});
  addStock(stock,'eating_set',pavilionBody,materials,{x:-.78,y:1.432,z:.173,scale:.92});
  addStock(stock,'plum_vase',pavilionBody,materials,{x:-.77,y:1.432,z:.026,scale:.77});
  const pavilionServer = pavilionGroup.getObjectByName('wine_pavilion_server');
  const pavilionBanquet = pavilionGroup.getObjectByName('wine_pavilion_banquet');

  // Compact courtyard wing bridging 04-01 cailou -> 04-02 wine pavilion (removed extra west wing so the semicircular river bay sweeps deep!)
  const wing = placeBuilding('courtyard_east', 'house', -96.45, 3.65, -0.22, 0.96, 0.50);
  addStock(stock,'bamboo_shade',wing.getObjectByName('courtyard_east_body'),materials,{x:.36,y:.486,z:.552,scale:1});
  placeBuilding('courtyard_west', 'house', -101.65, 2.05, -0.32, 0.94, 0.50);

  // Ancient gnarled leafless early-spring trees behind & beside the two-story wine pavilion
  for (const [tx, tz, yaw, sc] of [
    [-101.45, -0.05,  0.35, 1.08], // iconic thick gnarled ancient tree west-rear of pavilion
    [-99.85,  0.85, -0.45, 0.96], // rear-north bare tree behind ridge
    [-97.85,  1.80,  0.60, 0.92], // east-rear bare tree
    [-95.65,   2.75, -0.25, 0.88], // bare tree between cailou & pavilion
  ]) {
    if (dryLand(tx, tz) >= 0.30) {
      placeProp('gnarled_tree', 'old_willow', tx, tz, yaw, 0.22, sc);
    }
  }

  // ---- North-Bank Waterside Settlement (沿半圆形河湾连续铺开的临水人家、岸树与行人) ----------
  for (const [asset, nx, nz, nyaw, nsc, prototype] of [
    ['courtyard_east', -93.45,  -6.65, -0.08, 1.00],
    ['courtyard_west', -96.15,  -6.85, -0.18, 0.98, 'mat_warehouse'],
    ['thatch_stall',   -98.35,  -7.15, -0.32, 1.02, 'tea_bay'],
    ['courtyard_east', -100.35, -7.85, -0.48, 0.92, 'yard_cottage'],
    ['courtyard_west', -102.35, -8.55, -0.62, 0.88],
  ]) {
    if (dryLand(nx, nz) >= 0.35) {
      if (stock && prototype) {
        placeStock(stock,prototype,{stage,materials,x:nx,z:nz,yaw:nyaw,scale:nsc,kind:'house'});
      } else {
        placeProp(asset, 'house', nx, nz, nyaw, 0, nsc);
      }
      path.addBox(nx, nz, 0.88, 0.46, nyaw);
    }
  }
  for (const [kind, tx, tz, sz, ang] of [
    ['old_willow', -93.0,   -4.65, 0.94, -0.28],
    ['willow',     -95.05,  -5.05, 0.90,  0.30],
    ['bank_tree',  -97.25,  -5.55, 0.92, -0.18],
    ['old_willow', -99.35,  -6.25, 0.88,  0.25],
    ['willow',     -101.25, -7.15, 0.86, -0.35],
    ['bank_tree',  -103.15, -8.25, 0.84,  0.20],
    ['copse',      -94.15,  -4.25, 0.90,  0.15],
    ['copse',      -96.45,  -4.85, 0.86, -0.22],
    ['copse',      -98.55,  -5.65, 0.88,  0.28],
    ['copse',      -100.65, -6.65, 0.84, -0.18],
    ['flowers',    -93.7,   -4.05, 0.88,  0.10],
    ['flowers',    -95.95,  -4.65, 0.86, -0.15],
    ['flowers',    -98.05,  -5.40, 0.84,  0.20],
    ['flowers',    -100.15, -6.35, 0.82, -0.12],
  ]) {
    if (dryLand(tx, tz) >= 0.35) {
      if (stock && kind === 'flowers') {
        placeStock(stock,'river_rush',{stage,materials,x:tx,z:tz,scale:sz,yaw:ang,kind:'flowers'});
      } else placeSharedTree(kind, tx, tz, sz, ang, kind === 'flowers' ? 0 : 0.20);
    }
  }

  // Optional subtle shared bare willow accent on deep north-west bank if dry
  placeSharedTree('old_willow', -103.45, -0.65, 0.95, -0.30, 0.22);

  // Low airy foreground shrub branches south of the street (framing pavilion base without blocking road or 2nd floor)
  for (const [sx, sz, yaw, sc] of [
    [-97.25, 6.45,  0.15, 1.02],
    [-99.35, 5.95, -0.22, 1.08],
    [-101.65, 5.25,  0.30, 0.96],
    [-103.65, 4.65, -0.15, 0.94],
  ]) {
    const rz = road(sx);
    if (sz - rz > 1.35) {
      placeProp('foreground_shrub', 'copse', sx, sz, yaw, 0.16, sc);
    }
  }

  // The secondary shop entrance faces north; the tall Shiqian landmark remains distinct across the street.
  placeStock(stock,'wine_arch',{stage,materials,path,x:-94.92,z:7.11,yaw:Math.PI+.1,scale:.76,kind:'inn',box:[.5,.15]});

  // ---- North & South Margin Extensions (疏朗错落的院落瓦顶与庭院树，绝不拥挤或穿屋) ------------
  for (const [asset, mx, mz, myaw, msc] of [
    // Far north courtyard roofs behind north-bank waterside houses (spaced generously)
    ['courtyard_west', -94.0,  -8.15, -0.06, 0.92],
    ['courtyard_east', -98.8,  -8.25, -0.16, 0.90],
    // Ridges follow the lane up to the teahouse. Side wings turn into
    // the courtyards, so the near bank reads as joined roof groups.
    ['courtyard_east', -94.8, 8.24, .10, .92],
    ['courtyard_west', -96.36, 8.38, 1.32, .76],
    ['courtyard_east', -98.91, 7.89, -.16, .93],
    ['courtyard_west', -101.22, 7.08, -.32, 1.04],
    ['courtyard_east', -103.39, 6.04, -.43, .87],
    ['courtyard_west', -103.42, 8.16, 1.34, .89],
    ['courtyard_east', -100.25, 8.91, .05, .81],
  ]) {
    if (dryLand(mx, mz) >= 0.35) {
      placeProp(asset, 'house', mx, mz, myaw, 0, msc);
      path.addBox(mx, mz, 1.05*msc, .54*msc, myaw);
    }
  }
  for (const [kind, tx, tz, sz, ang] of [
    // Trees placed strictly in open courtyard gaps between houses (never inside roofs!)
    ['willow',     -96.4,  -8.15, 0.88,  0.22],
    ['old_willow', -97.41,  7.46, 0.86, -0.30],
    ['bank_tree',  -102.22, 8.32, 0.88,  0.20],
  ]) {
    if (dryLand(tx, tz) >= 0.35) {
      if (stock && kind === 'bank_tree') {
        placeStock(stock,'nesting_elm',{stage,materials,path,x:tx,z:tz,scale:sz,yaw:ang,kind,radius:.22});
      } else placeSharedTree(kind, tx, tz, sz, ang, 0.22);
    }
  }

  // ===============================================================================================
  // Articulated Walking Street Citizens & Pack Animals + Gentle In-Place Micro-Motion
  // (Zero ice-skating on rigid sculpted figures!)
  // ===============================================================================================
  const figureSwayers = [
    {obj: fgWaiter, baseYaw: 0.18, phase: 0.4, amp: 0.032},
    {obj: fgAdultChild, baseYaw: 0.08, phase: 1.7, amp: 0.025},
    {obj: fgPeddler, baseYaw: -0.10, phase: 3.1, amp: 0.030},
  ];

  // Articulated walking Song citizens from the shared cut-paper library (strictly clear of pavilion eaves!)
  const walkers = [
    ['tea_server',  -92.3,  6.35, -95.36,  6.05, 0.46, 0.4, 0.96],
    ['shop_clerk',  -96.0,  6.10, -99.67, 5.51, 0.42, 1.9, 0.96],
    ['scholar_blue',  -96.8,  5.05, -100.6, 4.45, 0.38, 3.1, 0.96],
    ['woman_parasol',    -100.0, 5.25, -103.8, 4.35, 0.44, 4.5, 0.96],
    // North-bank riverside residents strolling past the waterside houses toward the bend
    ['citizen_ochre', -92.6,  -5.55, -95.4,  -5.85, 0.36, 0.8, 0.94],
    ['citizen_cream', -95.85, -5.95, -97.36, -6.16, 0.34, 2.4, 0.94],
  ].map(([role, x0, z0, x1, z1, speed, phase, scale]) =>
    addArticulatedWalker({sharedAssets, townsfolkAssets, materials, stage, scenery: root, path, role, x0, z0, x1, z1, speed, phase, scale}),
  ).filter(Boolean);

  const beasts = [
    addArticulatedBeast({
      sharedAssets, materials, stage, scenery: root, path,
      bodyType: 'donkey', horse: false,
      x0: -95.99, z0: 6.66, x1: -100.27, z1: 5.93, speed: 0.36, phase: 1.1, scale: 0.92,
    }),
  ].filter(Boolean);

  function update(dt = 0, motionTime = 0, playerPos = null) {
    // 1. Blue-white striped wine banner gentle river-breeze sway (ONLY when unfolded!)
    if (wineBanner) {
      const cailouOpen = foldOpenness(cailouGroup);
      wineBanner.rotation.x = Math.sin(motionTime * 1.85) * 0.095 * cailouOpen;
      wineBanner.rotation.z = Math.cos(motionTime * 1.25 + 0.6) * 0.045 * cailouOpen;
    }

    // 2. Tethered horse occasional gentle tail swish
    if (horseTail) {
      const horseOpen = foldOpenness(tetheredHorse);
      horseTail.rotation.x = Math.sin(motionTime * 2.4 + 0.5) * 0.16 * horseOpen;
    }

    // 3. 2nd-floor wine pavilion server & banquet diners subtle lively lean
    const pavOpen = foldOpenness(pavilionGroup);
    if (pavilionServer) {
      pavilionServer.rotation.z = Math.sin(motionTime * 1.4) * 0.04 * pavOpen;
    }
    if (pavilionBanquet) {
      pavilionBanquet.rotation.y = Math.sin(motionTime * 1.15 + 0.8) * 0.03 * pavOpen;
    }

    // 4. In-place gesture sway on sculpted figures + real articulated street walkers & pack donkey
    for (const f of figureSwayers) {
      const active = foldOpenness(f.obj);
      f.obj.rotation.y = f.baseYaw + Math.sin(motionTime * 1.4 + f.phase) * f.amp * active;
    }
    for (const w of walkers) w.update(dt, motionTime, playerPos);
    for (const b of beasts) b.update(dt, motionTime, playerPos);
  }

  update(0, 0, null);

  return {
    root,
    cailouGroup,
    pavilionGroup,
    wineBanner,
    update,
  };
}
