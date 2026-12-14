import * as T from 'three';
import {createFoldInstance} from '../../paper/world/fold.js';
import {bridgeX} from './route.js';

// Travel takes place along the scroll. Use an ellipse so both banks rise
// together. The wider closing threshold avoids chatter at the boundary.
// World units. Anchor both radii at the visitor's feet, independent of yaw
// or velocity. A change of heading must never turn the page by itself.
const riseRadius=5.4, foldRadius=6.8;

const trees=['willow','copse','bank_tree','fan_tree','slender_tree','nest_tree','old_willow'];
export function paperStage(scene){
  const pieces=[], occluders=[], ray=new T.Raycaster();
  let sightDirty=true;
  function add(group,kind){
    sightDirty=true;
    group.name=kind;
    scene.add(group);
    const fold=createFoldInstance(group,{tileId:kind+'-'+pieces.length});
    const plant=trees.includes(kind)||kind==='reed'||kind==='flowers';
    if(['house','inn','thatch_house'].includes(kind)||(trees.includes(kind)&&kind!=='copse'))occluders.push(group);
    pieces.push({group,kind,fold,plant});
    if(overview){
      fold.previewOpen(true);
      applyLayers(group,kind,fold,true);
    }
    return fold;
  }

  function sightBlocked(x,y,z,dx,dy,dz,limit){
    // A sight check can run before the renderer has applied the latest
    // fold matrices, particularly on the first frame after leaving Tab.
    if(sightDirty){
      for(const item of occluders)item.updateWorldMatrix(true,true);
      sightDirty=false;
    }
    ray.ray.origin.set(x,y,z);
    ray.ray.direction.set(dx,dy,dz);
    ray.far=limit;
    return ray.intersectObjects(occluders,true).length>0;
  }

  function update(dt,time,player,actors,reduced=false,margin=0){
    if(overview)return;
    sightDirty=true;
    const pos=player.position;
    const occupied=(Math.abs(pos.x-bridgeX)<2.1 && Math.abs(pos.z-.18)<.95) ||
      actors.some(({position:p})=>Math.abs(p.x-bridgeX)<2.15 && Math.abs(p.z-.18)<.95);
    for(const {group,kind,fold,plant} of pieces){
      const dx=group.position.x-pos.x;
      const dz=(group.position.z-pos.z)*.58;
      const dist=Math.hypot(dx,dz);
      const open=dist<margin+(fold.target?foldRadius:riseRadius) || (kind==='bridge' && occupied);
      if(reduced)fold.snap(open?1:0);
      else {
        fold.setTarget(open?1:0,time===0 && open ? dist*.062 : 0);
        fold.update(dt);
        if(plant)fold.applyWind(time,.7,0,Math.cos(group.rotation.y),Math.sin(group.rotation.y));
      }
      applyLayers(group,kind,fold,false);
    }
  }

  function applyLayers(group,kind,fold,preview){
    // Clearances between cut layers close as the card meets the page.
    for(const f of fold.flaps){
      const progress=preview?1:f.p;
      const p=T.MathUtils.smoothstep(progress,0,.84);
      const node=f.node;
      if(node.userData.lift){
        if(node.userData.thinFold)node.scale.z=.15+.85*p;
        node.position.y=T.MathUtils.lerp(.026,node.userData.lift,T.MathUtils.clamp(progress,0,1));
      }else if(node.userData.ridge){
        node.position.y=.028+1.38*T.MathUtils.clamp(progress,0,1);
        node.scale.y=.04+.96*p;
      }else if(kind!=='bridge'){
        node.scale.z=.045+.955*p;
        // The moving figure needs room on both sides of the crease when flat.
        if(node.userData.flatHeight)node.position.y=node.userData.flatHeight*(1-p);
      }
      // Bring the crossing slots together like the leaves of a book.
      if(node.userData.slotYaw!==undefined)node.parent.rotation.y=-node.userData.slotYaw*(1-p);
      node.castShadow=progress>.04;
    }
    if(kind==='bridge'){
      group.scale.y=.035+.965*T.MathUtils.smoothstep(preview?1:fold.progress,0,.95);
    }
  }

  let overview=false;
  function setOverview(enabled){
    if(overview===enabled)return;
    overview=enabled;
    sightDirty=true;
    for(const {group,kind,fold} of pieces){
      fold.previewOpen(enabled);
      applyLayers(group,kind,fold,enabled);
    }
  }
  return {add,update,sightBlocked,setOverview};
}

export function plant(stage,assets,materials,name,x,z,size,angle){
  const root=new T.Group();
  root.position.set(x,.009,z);
  root.rotation.y=angle;
  root.scale.setScalar(size);
  const model=assets.getObjectByName(name).clone();
  root.add(model);
  if(trees.includes(name)){
    for(const slot of [...model.children]){
      const spine=new T.Group();
      slot.userData.slotYaw=slot.rotation.y;
      model.add(spine);
      spine.add(slot);
    }
  }
  model.traverse(o=>{
    if(!o.isMesh)return;
    o.material=materials.paper();
    o.receiveShadow=true;
    const layer=o.userData.layer??0;
    o.position.y=layer*.004;
    o.userData.hinge=true;
    o.userData.foldAngle=(z<0?-1:1)*Math.PI/2;
  });
  return stage.add(root,name);
}
