import { createTraveller } from '../../paper/player/traveller.js';
import { road, startX, path } from './route.js';

// The scholar keeps the Papertrails joint names and faces local +Z.
// The controller drives these hinges by foot travel.
export function traveller(gltf,materials,scene,world=path){
  const model=gltf.scene.getObjectByName('traveller').clone();
  model.traverse(o=>{
    if(!o.isMesh)return;
    o.material=materials.paper({variant:'traveller',vary:false});
    o.castShadow=o.receiveShadow=true;
  });
  const player=createTraveller({scene,assets:{traveller:model},world,materials});
  player.teleport(startX,road(startX)+.19,-1,.45);
  return player;
}
