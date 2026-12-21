import * as T from 'three';
import {loadStock} from '../../paper/actors/stock.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {GATE_SEAM_X, GATE_LEFT, createCityGatePath} from './terrain.js';
import {cityGateLandscape} from './landscape.js';
import {buildMoatEast} from './moat_east.js';
import {buildGateTower} from './gate_tower.js';
import {buildInnerCamels} from './inner_camels.js';

export function createCityGatePoints({moatEast, gateTower, innerCamels}) {
  const anchor = (x, z) => {
    const o = new T.Object3D();
    o.position.set(x, 0, z);
    return o;
  };
  return [
    {
      id: 'gate-moat-bridge',
      objects: [moatEast.bridgeGroup, moatEast.eastStallGroup, moatEast.westStalls?.[0]].filter(Boolean),
      anchors: [anchor(-139.55, 1.65), anchor(-135.4, 0.4), anchor(-143.15, .95)],
    },
    {
      id: 'gate-tower',
      objects: [gateTower.gateGroup].filter(Boolean),
      anchors: [anchor(-147.8, 0.85)],
    },
    {
      id: 'gate-camels',
      objects: [innerCamels.camelsGroup].filter(Boolean),
      anchors: [anchor(-150.4, 1.4), anchor(-146.1, 1.3)],
    },
    {
      id: 'gate-tax-bow',
      objects: [innerCamels.taxOfficeGroup, innerCamels.bowShopGroup].filter(Boolean),
      anchors: [anchor(-152.6, -2.5), anchor(-155.6, -1.8)],
    },
  ];
}

export const GATE_STOCK = ['flora', 'home', 'market', 'animals', 'transport', 'buildings', 'road'];

export async function mountCityGate({
  scene,
  scenery,
  materials,
  stage,
  sharedAssets,
  townsfolkAssets = null,
  vehiclesAssets = null,
  treeAssets = null,
  gltfs = null,
  stock = null,
  openLeft = false,
}) {
  const loader = new GLTFLoader();
  const [moatEastGltf, gateTowerGltf, innerCamelsGltf, loadedStock] =
    gltfs ||
    (await Promise.all([
      loader.loadAsync('./scenes/05-city-gate/moat_east.glb'),
      loader.loadAsync('./scenes/05-city-gate/city_gate.glb'),
      loader.loadAsync('./scenes/05-city-gate/inner_camels.glb'),
      stock ?? loadStock(GATE_STOCK),
    ]));
  const {river} = cityGateLandscape(scene, materials, {openLeft});
  const path = createCityGatePath();
  const moatEast = buildMoatEast({
    gltfScene: moatEastGltf.scene,
    stock: loadedStock ?? stock,
    sharedAssets,
    treeAssets,
    townsfolkAssets,
    vehiclesAssets,
    materials,
    stage,
    scenery,
    path,
  });
  const gateTower = buildGateTower({
    gltfScene: gateTowerGltf.scene,
    sharedAssets,
    treeAssets,
    pineAssets: moatEastGltf.scene,
    townsfolkAssets,
    materials,
    stage,
    scenery,
    path,
  });
  const innerCamels = buildInnerCamels({
    gltfScene: innerCamelsGltf.scene,
    stock: loadedStock ?? stock,
    sharedAssets,
    treeAssets,
    pineAssets: moatEastGltf.scene,
    townsfolkAssets,
    vehiclesAssets,
    materials,
    stage,
    scenery,
    path,
  });
  const points = createCityGatePoints({moatEast, gateTower, innerCamels});
  return {
    left: GATE_LEFT,
    right: GATE_SEAM_X,
    path,
    moatEast,
    gateTower,
    innerCamels,
    points,
    update: (dt, motionTime, playerPos) => {
      river.time.value = motionTime;
      moatEast.update(dt, motionTime, playerPos);
      gateTower.update(dt, motionTime, playerPos);
      innerCamels.update(dt, motionTime, playerPos);
    },
  };
}
