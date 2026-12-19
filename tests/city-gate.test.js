import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Box3, Scene, MeshStandardMaterial, Ray, Raycaster, Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {paperStage} from '../src/scenes/01-countryside/stage.js';
import {paper as eastPaper} from '../src/scenes/01-countryside/terrain.js';
import {path as eastPath} from '../src/scenes/01-countryside/route.js';
import {traveller} from '../src/scenes/01-countryside/traveller.js';
import {createWharfPath, SEAM_X, WHARF_LEFT} from '../src/scenes/02-wharf/terrain.js';
import {BRIDGE_SEAM_X, BRIDGE_LEFT, createBridgePath} from '../src/scenes/03-rainbow-bridge/terrain.js';
import {
  MARKET_SEAM_X,
  MARKET_LEFT,
  road as marketRoad,
  createMarketPath,
} from '../src/scenes/04-riverside-market/terrain.js';
import {
  GATE_SEAM_X,
  GATE_LEFT,
  MOAT_BRIDGE_CENTER,
  MOAT_BRIDGE_Y,
  GATE_CENTER,
  wallCenterX,
  road,
  dryLand,
  onMoatBridge,
  createCityGatePath,
} from '../src/scenes/05-city-gate/terrain.js';
import {buildMoatEast} from '../src/scenes/05-city-gate/moat_east.js';
import {buildGateTower} from '../src/scenes/05-city-gate/gate_tower.js';
import {buildInnerCamels} from '../src/scenes/05-city-gate/inner_camels.js';
import {GATE_STOCK, createCityGatePoints} from '../src/scenes/05-city-gate/index.js';
import {TREE_NAMES, plantCutPaperTree} from '../src/paper/actors/trees.js';
import {createScrollWorld} from '../src/scroll-world.js';

const loader = new GLTFLoader();
async function loadGlb(rel) {
  const buf = await readFile(new URL(rel, import.meta.url));
  return new Promise((resolve, reject) =>
    loader.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength), '', resolve, reject),
  );
}

const [sharedGltf, townsfolkGltf, vehiclesGltf, treesGltf, scholar, moatEastGltf, gateTowerGltf, innerCamelsGltf] =
  await Promise.all([
    loadGlb('../public/scenes/01-countryside/paper.glb'),
    loadGlb('../public/shared/townsfolk.glb'),
    loadGlb('../public/shared/vehicles.glb'),
    loadGlb('../public/shared/trees.glb'),
    loadGlb('../public/scholar.glb'),
    loadGlb('../public/scenes/05-city-gate/moat_east.glb'),
    loadGlb('../public/scenes/05-city-gate/city_gate.glb'),
    loadGlb('../public/scenes/05-city-gate/inner_camels.glb'),
  ]);

const stock = new Scene();
for (const gltf of await Promise.all(GATE_STOCK.map(name => loadGlb('../public/shared/bianjing_' + name + '.glb')))) {
  stock.add(gltf.scene);
}

const materials = {paper: () => new MeshStandardMaterial()};

test('第五章地形与第四章无缝衔接、总宽 25.0 单位且护城河与平木桥高程正确', () => {
  assert.equal(GATE_SEAM_X, MARKET_LEFT);
  assert.ok(Math.abs(GATE_SEAM_X - GATE_LEFT - 25.0) < 1e-6, '第五章宽度应为 25.0 单位');
  assert.ok(Math.abs(road(GATE_SEAM_X) - marketRoad(MARKET_LEFT)) < 1e-3, '主街中线应与第四章西界衔接');

  // Moat water outside bridge is unwalkable dryLand < 0
  assert.ok(dryLand(-140.4, -3.5) < 0, '桥北护城河水体应为水面');
  assert.ok(dryLand(-139.0, 5.2) < 0, '桥南护城河水体应为水面');
  assert.equal(onMoatBridge(MOAT_BRIDGE_CENTER.x, MOAT_BRIDGE_CENTER.z), true, '护城河平木桥中心应识别为桥面');

  const path = createCityGatePath();
  assert.equal(path.isWalkable(-140.4, -3.5), false, '护城河水面不可踏入');
  assert.equal(path.isWalkable(MOAT_BRIDGE_CENTER.x, MOAT_BRIDGE_CENTER.z), true, '护城河桥面可通行');
  assert.ok(
    Math.abs(path.heightAt(MOAT_BRIDGE_CENTER.x, MOAT_BRIDGE_CENTER.z) - MOAT_BRIDGE_Y) < 1e-3,
    '护城河桥面高程应为 MOAT_BRIDGE_Y',
  );
  const hit = path.pickRay(
    new Ray(new Vector3(MOAT_BRIDGE_CENTER.x, 10, MOAT_BRIDGE_CENTER.z), new Vector3(0, -1, 0)),
  );
  assert.ok(hit, '俯视射线应能点中抬高护城河桥面');
  assert.ok(Math.abs(hit.x - MOAT_BRIDGE_CENTER.x) < 0.05);
});

test('第五章三组 GLB 完整装配：护城河桥畅通、夯土城墙南北阻挡、方形城门洞可直穿', () => {
  const world = new Scene();
  const stage = paperStage(world);
  const path = createCityGatePath();
  const moatEast = buildMoatEast({
    gltfScene: moatEastGltf.scene,
    sharedAssets: sharedGltf.scene,
    townsfolkAssets: townsfolkGltf.scene,
    vehiclesAssets: vehiclesGltf.scene,
    materials,
    stage,
    scenery: world,
    path,
  });
  const gateTower = buildGateTower({
    gltfScene: gateTowerGltf.scene,
    sharedAssets: sharedGltf.scene,
    townsfolkAssets: townsfolkGltf.scene,
    materials,
    stage,
    scenery: world,
    path,
  });
  const innerCamels = buildInnerCamels({
    gltfScene: innerCamelsGltf.scene,
    sharedAssets: sharedGltf.scene,
    townsfolkAssets: townsfolkGltf.scene,
    vehiclesAssets: vehiclesGltf.scene,
    materials,
    stage,
    scenery: world,
    path,
  });

  assert.ok(moatEast.bridgeGroup);
  assert.ok(moatEast.eastStallGroup);
  assert.ok(gateTower.gateGroup);
  assert.ok(innerCamels.camelsGroup);
  assert.ok(innerCamels.taxOfficeGroup);
  assert.ok(innerCamels.bowShopGroup);

  // Main street corridor from east seam across moat bridge and through city gate to west edge must be clear
  for (let x = GATE_SEAM_X - 0.2; x >= GATE_LEFT + 0.6; x -= 0.4) {
    const rz = road(x);
    let ok = false;
    for (let dz = -0.8; dz <= 0.8; dz += 0.1) {
      if (path.isWalkable(x, rz + dz)) {
        ok = true;
        break;
      }
    }
    assert.ok(ok, `第五章主街 x=${x.toFixed(1)} (road z=${rz.toFixed(2)}) 处必须保持可通行走廊`);
  }

  // City gate arch is passable while battered rammed-earth north/south walls strictly block movement
  assert.equal(path.isWalkable(GATE_CENTER.x, GATE_CENTER.z), true, '城门洞正中必须畅通');
  assert.equal(path.isWalkable(GATE_CENTER.x - 1.0, -3.5), false, '城墙北段必须阻挡通行');
  assert.equal(path.isWalkable(GATE_CENTER.x + 0.9, 4.8), false, '城墙南段必须阻挡通行');

  // Every east-west bypass would cross this centerline. Check the whole
  // walkable height including the trim, then ray-test the actual end pieces.
  for (let z = path.bounds.top + 0.13; z < path.bounds.bottom - 0.12; z += 0.04) {
    if (Math.abs(z - GATE_CENTER.z) < 1.4) continue;
    assert.equal(path.isWalkable(wallCenterX(z), z), false, `城墙不可绕行 z=${z}`);
  }
  stage.setOverview(true);
  gateTower.gateGroup.updateWorldMatrix(true, true);
  for (const z of [-9.2, -8.8, -7, 8.2, 9.0, 9.6]) {
    const x = wallCenterX(z);
    const ray = new Raycaster(new Vector3(x - 1, 0.2, z), new Vector3(1, 0, 0), 0, 2);
    assert.ok(ray.intersectObject(gateTower.gateGroup, true).length, `墙端应有可见实体 z=${z}`);
    assert.equal(path.pick(x, z), null, `不可点穿墙端 z=${z}`);
  }
  stage.setOverview(false);

  // Update loops run cleanly with zero errors
  const dummyPos = new Vector3(-147.8, 0, 0.85);
  moatEast.update(1 / 60, 1.0, dummyPos);
  gateTower.update(1 / 60, 1.0, dummyPos);
  innerCamels.update(1 / 60, 1.0, dummyPos);
});

test('小书生可从第四章西界连续漫游，走过护城河平木桥并直穿城门洞抵达第五章西端', async () => {
  const world = new Scene();
  const stage = paperStage(world);
  const scroll = createScrollWorld({
    seamX: eastPaper.left,
    paper: eastPaper,
    basePath: eastPath,
    loaders: [
      async () => ({left: WHARF_LEFT, right: SEAM_X, path: createWharfPath()}),
      async () => ({left: BRIDGE_LEFT, right: BRIDGE_SEAM_X, path: createBridgePath()}),
      async () => ({left: MARKET_LEFT, right: MARKET_SEAM_X, path: createMarketPath()}),
      async () => {
        const path = createCityGatePath();
        buildMoatEast({
          gltfScene: moatEastGltf.scene, stock, treeAssets: treesGltf.scene,
          sharedAssets: sharedGltf.scene,
          townsfolkAssets: townsfolkGltf.scene,
          vehiclesAssets: vehiclesGltf.scene,
          materials,
          stage,
          scenery: world,
          path,
        });
        buildGateTower({
          gltfScene: gateTowerGltf.scene,
          sharedAssets: sharedGltf.scene,
          townsfolkAssets: townsfolkGltf.scene,
          materials,
          stage,
          scenery: world,
          path,
        });
        buildInnerCamels({
          gltfScene: innerCamelsGltf.scene, stock, treeAssets: treesGltf.scene,
          sharedAssets: sharedGltf.scene,
          townsfolkAssets: townsfolkGltf.scene,
          vehiclesAssets: vehiclesGltf.scene,
          materials,
          stage,
          scenery: world,
          path,
        });
        return {left: GATE_LEFT, right: GATE_SEAM_X, path};
      },
    ],
  });
  for (let k = 0; k < 4; k++) await scroll.ensureLoaded(-131.5, true);
  assert.equal(scroll.segmentCount, 5);
  assert.equal(scroll.paper.left, GATE_LEFT);

  const player = traveller(scholar, materials, world, scroll.path);
  player.teleport(GATE_SEAM_X + 0.6, marketRoad(GATE_SEAM_X), -1, 0);
  let maxBridgeY = 0;
  let passedGateArch = false;
  for (let i = 0; i < 2400; i++) {
    const dir = scroll.path.along(player.position, -1);
    player.update(1 / 60, dir);
    if (player.position.y > maxBridgeY) maxBridgeY = player.position.y;
    if (Math.abs(player.position.x - GATE_CENTER.x) < 0.5) passedGateArch = true;
    assert.ok(
      scroll.path.isWalkable(player.position.x, player.position.z),
      `第${i}步 (${player.position.x.toFixed(2)},${player.position.z.toFixed(2)}) 越界或卡死`,
    );
  }
  assert.ok(maxBridgeY >= MOAT_BRIDGE_Y - 0.02, `小书生应实际走上护城河桥面 (实测最高 y=${maxBridgeY.toFixed(3)})`);
  assert.ok(passedGateArch, '小书生应穿过城门洞');
  assert.ok(player.position.x < -155.0, `小书生应顺畅走完第五章抵达西端 (实测 x=${player.position.x.toFixed(2)})`);
  for (let i = 0; i < 2400 && player.position.x < GATE_SEAM_X; i++) {
    player.update(1 / 60, scroll.path.along(player.position, 1));
    assert.ok(scroll.path.isWalkable(player.position.x, player.position.z));
  }
  assert.ok(player.position.x >= GATE_SEAM_X, '可穿过城门与护城河桥返回第四章');
});

test('城门内外四处读画与总览标签在 index.html 中完整存在且含合法 objects/anchors', async () => {
  const html = await readFile(new URL('../index.html', import.meta.url), 'utf8');
  assert.ok(html.includes('data-chapter="city-gate"'), 'index.html 缺少城门内外总览标签');
  const world = new Scene();
  const stage = paperStage(world);
  const path = createCityGatePath();
  const moatEast = buildMoatEast({
    gltfScene: moatEastGltf.scene,
    sharedAssets: sharedGltf.scene,
    townsfolkAssets: townsfolkGltf.scene,
    vehiclesAssets: vehiclesGltf.scene,
    materials,
    stage,
    scenery: world,
    path,
  });
  const gateTower = buildGateTower({
    gltfScene: gateTowerGltf.scene,
    sharedAssets: sharedGltf.scene,
    townsfolkAssets: townsfolkGltf.scene,
    materials,
    stage,
    scenery: world,
    path,
  });
  const innerCamels = buildInnerCamels({
    gltfScene: innerCamelsGltf.scene,
    sharedAssets: sharedGltf.scene,
    townsfolkAssets: townsfolkGltf.scene,
    vehiclesAssets: vehiclesGltf.scene,
    materials,
    stage,
    scenery: world,
    path,
  });
  const pts = createCityGatePoints({moatEast, gateTower, innerCamels});
  assert.equal(pts.length, 4);
  for (const p of pts) {
    assert.ok(html.includes(`id="${p.id}-text"`), `缺少城门内外读画节点 ${p.id}-text`);
    assert.ok(Array.isArray(p.objects) && p.objects.length > 0, `${p.id} 缺少 objects`);
    assert.ok(Array.isArray(p.anchors) && p.anchors.length > 0, `${p.id} 缺少 anchors`);
  }
});

test('宋代立体书纸艺草木公共库 trees.glb 含全部 6 种插片植物并支持书页合拢折叠', () => {
  const world = new Scene();
  const stage = paperStage(world);
  assert.equal(TREE_NAMES.length, 6);
  for (const name of TREE_NAMES) {
    const planted = plantCutPaperTree(stage, treesGltf.scene, materials, name, -140, -4, 1.0, 0.2);
    assert.ok(planted, `公共草木库缺少 ${name}`);
    let slots = 0;
    planted.traverse(o => {
      if (o.userData?.slotYaw !== undefined) slots++;
    });
    assert.ok(slots >= 2, `${name} 应含至少 2 片交叉剪纸插片 (实测 ${slots})`);
  }
});

test('平桥两端每块坡板的实测网格高度、行走高程与斜向点选落点一致', () => {
  const path = createCityGatePath();
  const deck = moatEastGltf.scene.getObjectByName('moat_bridge_mesh');
  deck.updateWorldMatrix(true, false);
  for (const side of [-1, 1]) {
    for (let i = 0; i < 8; i++) {
      const dx = side * (2 + .65 * (i + .5) / 8);
      const x = MOAT_BRIDGE_CENTER.x + dx, z = MOAT_BRIDGE_CENTER.z;
      const ray = new Raycaster(new Vector3(dx, 1, 0), new Vector3(0, -1, 0));
      const surface = ray.intersectObject(deck, false)[0]?.point;
      assert.ok(surface && Math.abs(surface.y - path.heightAt(x, z)) < 1e-5, `坡板 ${dx} 脚底离地`);
      const origin = new Vector3(x + side * 1.2, 3, z + 2);
      const direction = new Vector3(x, surface.y, z).sub(origin).normalize();
      const hit = path.pickElevatedRay(new Ray(origin, direction));
      assert.ok(hit && Math.hypot(hit.x-x, hit.z-z) < 1e-5, `坡板 ${dx} 点选偏离`);
    }
  }
});

test('独轮车两侧推把对准手掌，车轮落在平桥上，牵引横带压在驴鞍上', () => {
  const world = new Scene();
  const stage = paperStage(world);
  const path = createCityGatePath();
  const {bridgeGroup, update} = buildMoatEast({
    gltfScene: moatEastGltf.scene, sharedAssets: sharedGltf.scene, townsfolkAssets: townsfolkGltf.scene,
    materials, stage, scenery: world, path,
  });
  stage.setOverview(true);
  const cart = bridgeGroup.getObjectByName('song_wheelbarrow_mesh');
  const donkey = bridgeGroup.getObjectByName('donkey');
  cart.geometry.computeBoundingBox();
  for (const time of [0, 1.7, 4.3, 9.2]) {
    update(1/60, time);
    bridgeGroup.updateWorldMatrix(true, true);
    const wheel = cart.localToWorld(new Vector3(0, cart.geometry.boundingBox.min.y, 0));
    assert.ok(Math.abs(wheel.y - path.heightAt(wheel.x, wheel.z)) < .002);
    assert.equal(path.isWalkable(wheel.x, wheel.z), false, '书生不能从车轮中间穿过');
    for (const side of ['l', 'r']) {
      const sleeve = bridgeGroup.getObjectByName('laborer_short_sleeve_' + side);
      const palm = sleeve.localToWorld(new Vector3(0, -.166, .026));
      const grip = cart.localToWorld(new Vector3(-1.11, .442, side === 'l' ? -.107 : .107));
      assert.ok(palm.distanceTo(grip) < .016, `t=${time} ${side} 手距车把 ${palm.distanceTo(grip)}`);
    }
    const strap = cart.localToWorld(new Vector3(1.29, .473, 0));
    const saddle = donkey.localToWorld(new Vector3(0, .472, .13));
    assert.ok(strap.distanceTo(saddle) < .01);
  }
});

test('第五章共享原型在实景使用原几何，摊案道具随折页收起，柳梢留在岸边', async () => {
  const world = new Scene();
  const stage = paperStage(world);
  const path = createCityGatePath();
  const assets = {
    stock, sharedAssets: sharedGltf.scene, townsfolkAssets: townsfolkGltf.scene,
    vehiclesAssets: vehiclesGltf.scene, treeAssets: treesGltf.scene, materials, stage, scenery: world, path,
  };
  const moat = buildMoatEast({...assets, gltfScene: moatEastGltf.scene});
  const inner = buildInnerCamels({...assets, gltfScene: innerCamelsGltf.scene});
  stage.setOverview(true);
  world.updateMatrixWorld(true);
  const seen = new Set();
  world.traverse(node => {
    const id = node.userData.prototypeId;
    if (!id) return;
    seen.add(id);
    assert.equal(node.geometry, stock.getObjectByName(id).geometry);
    let parent = node.parent;
    while (parent && !parent.userData.hinge) parent = parent.parent;
    assert.ok(parent, id + ' 必须随所属折页收起');
    const {x, z} = node.getWorldPosition(new Vector3());
    if (id === 'willow_switch') assert.ok(dryLand(x, z) > 0 && dryLand(x, z) < .6);
    if (id === 'covered_wagon' || id === 'inspection_bay') assert.equal(path.isWalkable(x, z), false);
  });
  const registry = JSON.parse(await readFile(new URL('../tools/gallery/collection.json', import.meta.url)));
  for (const {items} of Object.values(registry)) {
    for (const [id, item] of Object.entries(items)) {
      if (item.point.startsWith('05-')) assert.ok(seen.has(id), id + ' 应在第五章使用');
    }
  }
  assert.ok(moat.bridgeGroup.getObjectByName('woven_basket'));
  assert.ok(inner.camelsGroup.getObjectByName('caravan_camel'));
  assert.ok(inner.taxOfficeGroup.getObjectByName('drawers'));
  assert.ok(inner.taxOfficeGroup.getObjectByName('load_donkey'));
  assert.ok(inner.taxOfficeGroup.getObjectByName('saddle_body')?.getObjectByName('wrapped_cargo'));
  assert.equal(world.getObjectByName('mortar').parent, world.getObjectByName('street_counter').parent);
});

test('食摊木勺有凹面，厨子抬手和落手时勺柄都高于案面', () => {
  const world = new Scene();
  const stage = paperStage(world);
  const moat = buildMoatEast({
    gltfScene: moatEastGltf.scene, stock, sharedAssets: sharedGltf.scene,
    townsfolkAssets: townsfolkGltf.scene, vehiclesAssets: vehiclesGltf.scene,
    treeAssets: treesGltf.scene, materials, stage, scenery: world, path: createCityGatePath(),
  });
  stage.setOverview(true);
  world.updateMatrixWorld(true);
  const sleeve = world.getObjectByName('cook_ladle_sleeve_r');
  const counter = new Box3().setFromObject(world.getObjectByName('street_counter'), true);
  for (const id of ['mortar', 'bamboo_tray', 'oil_jar']) {
    const base = new Box3().setFromObject(world.getObjectByName(id), true).min.y;
    assert.ok(Math.abs(base - counter.max.y) < .002, id + ' 应落在案面上');
  }
  // Sample the actual triangles along the scoop normal in shoulder space.
  const along = new Vector3(-.81, .54, .24).normalize();
  const across = new Vector3(.48, .45, .75).cross(along).normalize();
  const normal = along.clone().cross(across);
  const grip = new Vector3(0, -.076, .123);
  const {index, attributes: {position}} = sleeve.geometry;
  const vertex = i => new Vector3().fromBufferAttribute(position, index ? index.getX(i) : i);
  function sample(offset) {
    const origin = grip.clone().addScaledVector(along, .156)
      .addScaledVector(across, offset).addScaledVector(normal, .05);
    const ray = new Ray(origin, normal.clone().negate());
    let depth = Infinity;
    for (let i = 0; i < (index?.count ?? position.count); i += 3) {
      const hit = ray.intersectTriangle(vertex(i), vertex(i+1), vertex(i+2), false, new Vector3());
      if (hit) depth = Math.min(depth, hit.distanceTo(origin));
    }
    assert.ok(Number.isFinite(depth), '勺面不应有孔洞');
    return depth;
  }
  const centre = sample(0);
  for (const rim of [-.030, .030]) assert.ok(centre - sample(rim) > .012, '勺心应低于两侧勺沿');
  const heights = [];
  for (let frame = 0; frame <= 32; frame++) {
    moat.update(1/8, frame/8);
    const hand = sleeve.localToWorld(grip.clone());
    heights.push(hand.y);
    const butt = sleeve.localToWorld(grip.clone().addScaledVector(along, -.029));
    assert.ok(butt.y > counter.max.y, '勺柄末端不应没入柜台');
  }
  assert.ok(Math.max(...heights) - Math.min(...heights) > .01, '厨子应有抬手动作');
});
