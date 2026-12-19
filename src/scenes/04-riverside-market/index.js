import * as T from 'three';
import {loadStock} from '../../paper/actors/stock.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MARKET_SEAM_X,MARKET_LEFT,createMarketPath} from './terrain.js';
import {marketLandscape} from './landscape.js';
import {buildEastCailou} from './east_cailou.js';
import {buildRiverbendTeahouse} from './riverbend_teahouse.js';
import {buildWheelwrightCarts} from './wheelwright_carts.js';
import {buildMansionWest} from './mansion_west.js';

export function createMarketPoints({eastCailou,riverbendTeahouse,wheelwrightCarts,mansionWest}){
  const anchor=(x,z)=>{const o=new T.Object3D();o.position.set(x,0,z);return o;};
  return [
    {
      id:'market-cailou',
      objects:[eastCailou.cailouGroup,eastCailou.pavilionGroup].filter(Boolean),
      anchors:[anchor(-94.0,5.2),anchor(-99.2,4.1)],
    },
    {
      id:'market-teahouse',
      objects:[riverbendTeahouse.teahouseGroup,riverbendTeahouse.fleetGroup].filter(Boolean),
      anchors:[anchor(-108.2,1.4)],
    },
    {
      id:'market-wheelwright',
      objects:[wheelwrightCarts.wheelwrightGroup,wheelwrightCarts.blueAwningGroup,wheelwrightCarts.oxCartGroup].filter(Boolean),
      anchors:[anchor(-113.0,1.0),anchor(-116.0,.9)],
    },
    {
      id:'market-mansion',
      objects:[mansionWest.fortuneStallGroup,mansionWest.mansionGateGroup].filter(Boolean),
      anchors:[anchor(-121.0,.5),anchor(-122.6,-3.5)],
    },
    {
      id:'market-sedans',
      objects:[mansionWest.sedansGroup,mansionWest.oxCartGroup].filter(Boolean),
      anchors:[anchor(-128.0,.7)],
    },
  ];
}

export const MARKET_STOCK = ['home','market','fields','buildings','flora','animals','road','boats','transport','table'];

export async function mountRiversideMarket({scene,scenery,materials,stage,sharedAssets,townsfolkAssets=null,vehiclesAssets=null,treeAssets=null,gltfs=null,stock=null,openLeft=false}){
  const loader=new GLTFLoader();
  // Injected chapter GLBs stay entirely offline in tools and tests.
  const [eastGltf,riverbendGltf,wheelwrightGltf,mansionGltf,prototypes]=gltfs ? [...gltfs,stock] : await Promise.all([
    loader.loadAsync('./scenes/04-riverside-market/east_cailou.glb'),
    loader.loadAsync('./scenes/04-riverside-market/riverbend_teahouse.glb'),
    loader.loadAsync('./scenes/04-riverside-market/wheelwright_carts.glb'),
    loader.loadAsync('./scenes/04-riverside-market/mansion_west.glb'),
    stock ?? loadStock(MARKET_STOCK),
  ]);
  const {river}=marketLandscape(scene,materials,{openLeft});
  const path=createMarketPath();
  const eastCailou=buildEastCailou({stock:prototypes,gltfScene:eastGltf.scene,sharedAssets,townsfolkAssets,materials,stage,scenery,path});
  const riverbendTeahouse=buildRiverbendTeahouse({stock:prototypes,gltfScene:riverbendGltf.scene,sharedAssets,townsfolkAssets,treeAssets,materials,stage,scenery,path});
  const wheelwrightCarts=buildWheelwrightCarts({stock:prototypes,gltfScene:wheelwrightGltf.scene,sharedAssets,townsfolkAssets,vehiclesAssets,materials,stage,scenery,path});
  const mansionWest=buildMansionWest({stock:prototypes,gltfScene:mansionGltf.scene,sharedAssets,townsfolkAssets,vehiclesAssets,treeAssets,materials,stage,scenery,path});
  const points=createMarketPoints({eastCailou,riverbendTeahouse,wheelwrightCarts,mansionWest});
  return {
    left:MARKET_LEFT,
    right:MARKET_SEAM_X,
    path,
    eastCailou,
    riverbendTeahouse,
    wheelwrightCarts,
    mansionWest,
    points,
    update:(dt,motionTime,playerPos)=>{
      river.time.value=motionTime;
      eastCailou.update(dt,motionTime,playerPos);
      riverbendTeahouse.update(dt,motionTime,playerPos);
      wheelwrightCarts.update(dt,motionTime,playerPos);
      mansionWest.update(dt,motionTime,playerPos);
    },
  };
}
