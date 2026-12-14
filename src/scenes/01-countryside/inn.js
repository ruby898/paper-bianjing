import {Group,MathUtils} from 'three';
import {innSite} from './planting.js';

// Approach from the road or the side. The same position always asks for
// the same pitch, even at rest or when the walk direction is reversed.
export function porchDip(x,z){
  const side=Math.abs(x-innSite[0]-.55), depth=z-innSite[1];
  const {smoothstep}=MathUtils;
  return 4*(1-smoothstep(side,.45,.93))*smoothstep(depth,.31,.58)*(1-smoothstep(depth,1.1,1.84));
}

export function placeInn(stage,assets,materials,host){
  const shop=assets.getObjectByName('wayside_inn').clone();
  const [x,z]=innSite;
  shop.position.set(x,.01,z);
  const stock=materials.paper({vary:false});
  shop.traverse(node=>{
    if(!node.isMesh)return;
    node.material=stock;
    node.castShadow=node.receiveShadow=true;
  });
  // The animation in villagers.js uses page coordinates. Give the figure
  // a separate crease at the feet, independent of the moving roof.
  const base=new Group(),offset=new Group();
  base.position.set(1.3,0,-.18);
  base.userData={flatHeight:.029,hinge:true,foldAngle:-Math.PI/2,delay:.46,wobble:.22};
  offset.position.copy(base.position).negate().sub(shop.position);
  offset.add(host);
  base.add(offset);
  shop.add(base);
  stage.add(shop,'inn');
  return shop;
}
