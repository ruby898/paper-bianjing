import {Group} from 'three';
import {loadGLB} from '../core/gltf.js';

// Overlapping chapter requests share downloads and geometry, never parent transforms.
const packages=new Map();
function loadPackage(name){
  if(!packages.has(name)){
    packages.set(name,loadGLB('./shared/bianjing_'+name+'.glb')
      .then(gltf=>gltf.scene)
      .catch(error=>{packages.delete(name);throw error}));
  }
  return packages.get(name);
}

export async function loadStock(names,onItem=null){
  const stock=new Group();
  const unique=[...new Set(names)];
  const scenes=await Promise.all(unique.map(name=>loadPackage(name).then(scene=>{onItem?.(name);return scene})));
  for(const scene of scenes){
    for(const child of scene.children)stock.add(child.clone());
  }
  return stock;
}

// Assets are authored in metres relative to the bottom of the paper standee.
export function addStock(stock,id,parent,materials,{x=0,y=0,z=0,yaw=0,scale=1}={}){
  if(!stock)return null;
  const source=stock.getObjectByName(id);
  if(!source?.isMesh)throw Error('找不到共享模型 '+id);
  const mesh=source.clone();
  mesh.material=materials.paper({vary:false});
  mesh.castShadow=mesh.receiveShadow=true;
  mesh.position.set(x,y,z);
  mesh.rotation.y=yaw;
  mesh.scale.setScalar(scale);
  mesh.userData.prototypeId=id;
  parent.add(mesh);
  return mesh;
}

export function placeStock(stock,id,{stage,materials,path,x,z,y=.012,yaw=0,scale=1,kind='bale',radius=0,box=null}){
  if(!stock)return null;
  const base=new Group(),leaf=new Group();
  base.position.set(x,y,z);
  base.rotation.y=yaw;
  base.scale.setScalar(scale);
  leaf.userData={hinge:true,foldAngle:Math.PI/2,flatHeight:.022,wobble:.17};
  base.add(leaf);
  addStock(stock,id,leaf,materials);
  stage.add(base,kind);
  if(radius>0)path.addCircle(x,z,radius);
  if(box)path.addBox(x,z,box[0],box[1],yaw);
  return base;
}
