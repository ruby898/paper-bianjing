import {Points,PointsMaterial,BufferGeometry,Float32BufferAttribute} from 'three';

// Reuse the game's stage classification. Only independently placed objects can be isolated.
export function createLayers(scene,stage,path,village){
  const hidden=[];
  const markers=new Points(new BufferGeometry(),new PointsMaterial({
    size:3,sizeAttenuation:false,color:0xae261c,transparent:true,opacity:.58,depthTest:false,depthWrite:false,
  }));
  markers.renderOrder=10000;
  markers.visible=false;
  scene.add(markers);
  return ({plants,people,buildings,blocked},focus)=>{
    for(const node of hidden)node.visible=true;
    hidden.length=0;
    function hide(node){
      if(!node?.visible)return;
      node.visible=false;
      hidden.push(node);
    }
    stage.forEachPiece(({group,kind,plant})=>{
      if(plants && (plant || kind==='tree'))hide(group);
      if(people && /^(near|far|farm-carrier)$|townsfolk|tracker|porter|walker|villager|rider|laborer|merchant|crowd/.test(kind))hide(group);
      if(buildings && /^(house|inn|thatch_house)$/.test(kind))hide(group);
    });
    if(people){
      hide(scene.getObjectByName('life_animals'));
      for(const node of [village.host,village.farmer,village.porter])hide(node);
    }
    markers.visible=!!blocked;
    if(!blocked)return;
    // Use the live dynamic obstacles and traveller radius, including the two sides of a seam.
    const xyz=[];
    const {left,right,top,bottom}=path.bounds;
    for(let x=Math.max(left,focus.x-10);x<=Math.min(right,focus.x+10);x+=.12){
      for(let z=top;z<=bottom;z+=.12){
        if(!path.isWalkable(x,z))xyz.push(x,path.heightAt(x,z)+.035,z);
      }
    }
    markers.geometry.dispose();
    markers.geometry=new BufferGeometry();
    markers.geometry.setAttribute('position',new Float32BufferAttribute(xyz,3));
  };
}
