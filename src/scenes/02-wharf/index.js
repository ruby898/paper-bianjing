import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {SEAM_X,WHARF_LEFT,createWharfPath} from './terrain.js';
import {wharfLandscape} from './landscape.js';
import {buildWharf} from './wharf.js';

export async function mountWharf({scene,scenery,materials,stage,sharedAssets,gltf=null,openLeft=false}){
  const asset=gltf || await new GLTFLoader().loadAsync('./scenes/02-wharf/paper.glb');
  const {river}=wharfLandscape(scene,materials,{openLeft});
  const path=createWharfPath();
  const wharf=buildWharf({gltfScene:asset.scene,sharedAssets,materials,stage,scenery,path});
  return {
    left:WHARF_LEFT,
    right:SEAM_X,
    path,
    wharf,
    points:wharf.points,
    update:(dt,motionTime)=>{
      river.time.value=motionTime;
      wharf.update(dt,motionTime);
    },
  };
}
