import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {SEAM_X,WHARF_LEFT,createWharfPath} from './terrain.js';
import {wharfLandscape} from './landscape.js';
import {loadStock} from '../../paper/actors/stock.js';
import {dressWharf} from '../../paper/actors/collection.js';
import {buildWharf} from './wharf.js';

export const wharfPacks=['table','home','market','buildings','fields','road','boats','animals','flora','transport'];

export async function mountWharf({scene,scenery,materials,stage,sharedAssets,gltf=null,furnishings=null,stock=null,openLeft=false}){
  const loader=new GLTFLoader();
  const [asset,library]=gltf?[gltf,stock]:await Promise.all([
    loader.loadAsync('./scenes/02-wharf/paper.glb'),
    loadStock(wharfPacks),
  ]);
  const table=library||furnishings?.scene;
  const gltfScene=table?dressWharf(asset.scene,table):asset.scene;
  const {river}=wharfLandscape(scene,materials,{openLeft});
  const path=createWharfPath();
  const wharf=buildWharf({stock:library,gltfScene,sharedAssets,materials,stage,scenery,path});
  return {
    left:WHARF_LEFT,
    right:SEAM_X,
    path,
    wharf,
    points:wharf.points,
    update:(dt,motionTime,playerPos)=>{
      river.time.value=motionTime;
      wharf.update(dt,motionTime,playerPos);
    },
  };
}
