import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {
  BRIDGE_SEAM_X,BRIDGE_LEFT,BRIDGE_CENTER,BRIDGE_YAW,NORTH_CORRIDOR,
  bridgeToWorld,createBridgePath,
} from './terrain.js';
import {bridgeLandscape} from './landscape.js';
import {loadStock} from '../../paper/actors/stock.js';
import {buildEastNorth} from './east_north.js';
import {buildBridgeDrama} from './drama.js';
import {buildWestSouth} from './west_south.js';

function cloneAsset(gltfScene,name,materials){
  const src=gltfScene.getObjectByName(name);
  if(!src)throw new Error(`Missing Rainbow Bridge asset: ${name}`);
  const copy=src.clone(true);
  copy.position.set(0,0,0);
  copy.traverse(o=>{
    if(o.isMesh){
      o.material=materials.paper({vary:false});
      o.castShadow=o.receiveShadow=true;
    }
  });
  return copy;
}

export function buildRainbowBridgeBase({gltfScene,materials,stage,scenery}){
  const root=new T.Group();
  root.name='rainbow-bridge-base';
  scenery.add(root);

  // Mount the A-grade Non-Pier Timber Arch Rainbow Bridge aligned with terrain.js (U -> +Z, V -> +X).
  const bridgeRig=cloneAsset(gltfScene,'rainbow_bridge',materials);
  const bridgeGroup=new T.Group();
  bridgeGroup.name='rainbow_bridge';
  bridgeGroup.position.set(BRIDGE_CENTER.x,0,BRIDGE_CENTER.z);
  bridgeGroup.rotation.y=BRIDGE_YAW;
  bridgeGroup.add(bridgeRig);
  root.add(bridgeGroup);
  stage.add(bridgeGroup,'rainbow_bridge',false);

  // North-bank stone revetment & waterside timber corridor visible under the arch.
  const corrRig=cloneAsset(gltfScene,'north_corridor',materials);
  const corrGroup=new T.Group();
  corrGroup.name='north_corridor';
  corrGroup.position.set(NORTH_CORRIDOR.x,0,NORTH_CORRIDOR.z);
  corrGroup.rotation.y=NORTH_CORRIDOR.yaw;
  corrGroup.add(corrRig);
  root.add(corrGroup);
  stage.add(corrGroup,'house',false);

  return {root,bridgeGroup,corrGroup};
}

export function createBridgePoints({base,drama,westSouth}){
  const anchor=(x,z)=>{const o=new T.Object3D();o.position.set(x,0,z);return o;};
  const crest=bridgeToWorld(0,0);
  const dispute=bridgeToWorld(1.2,0);
  return [
    {
      id:'bridge-arch',
      objects:[drama.crisisBarge,base.bridgeGroup],
      anchors:[anchor(crest.x,crest.z)],
    },
    {
      id:'bridge-dispute',
      objects:[drama.sedan,drama.official],
      anchors:[anchor(dispute.x,dispute.z)],
    },
    {
      id:'bridge-market',
      objects:[westSouth.root],
      anchors:[anchor(-90.4,6.0)],
    },
    {
      id:'bridge-shouter',
      objects:westSouth.boats.map(b=>b.obj),
      anchors:[anchor(-77.1,6.8)],
    },
  ];
}

export const bridgePacks=['table','home','market','boats','transport','flora','road'];

export async function mountRainbowBridge({scene,scenery,materials,stage,sharedAssets,townsfolkAssets=null,gltfs=null,stock=null,openLeft=false}){
  const loader=new GLTFLoader();
  const [bridgeGltf,eastNorthGltf,dramaGltf,westSouthGltf,library]=gltfs ? [...gltfs,stock] : await Promise.all([
    loader.loadAsync('./scenes/03-rainbow-bridge/bridge.glb'),
    loader.loadAsync('./scenes/03-rainbow-bridge/east_north.glb'),
    loader.loadAsync('./scenes/03-rainbow-bridge/drama.glb'),
    loader.loadAsync('./scenes/03-rainbow-bridge/west_south.glb'),
    loadStock(bridgePacks),
  ]);
  const {river}=bridgeLandscape(scene,materials,{openLeft});
  const path=createBridgePath();
  const base=buildRainbowBridgeBase({gltfScene:bridgeGltf.scene,materials,stage,scenery});
  const eastNorth=buildEastNorth({stock:library,gltfScene:eastNorthGltf.scene,sharedAssets,townsfolkAssets,materials,stage,scenery,path});
  const drama=buildBridgeDrama({stock:library,gltfScene:dramaGltf.scene,sharedAssets,materials,stage,scenery,path});
  const westSouth=buildWestSouth({stock:library,gltfScene:westSouthGltf.scene,sharedAssets,townsfolkAssets,dramaAssets:dramaGltf.scene,materials,stage,scenery,path});
  const points=createBridgePoints({base,drama,westSouth});
  return {
    left:BRIDGE_LEFT,
    right:BRIDGE_SEAM_X,
    path,
    base,
    eastNorth,
    drama,
    westSouth,
    points,
    update:(dt,motionTime,playerPos)=>{
      river.time.value=motionTime;
      eastNorth.update(dt,motionTime,playerPos);
      drama.update(dt,motionTime,playerPos);
      westSouth.update(dt,motionTime,playerPos);
    },
  };
}
