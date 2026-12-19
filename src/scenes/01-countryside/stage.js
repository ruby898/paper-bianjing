import {bindGestures} from '../../paper/actors/gestures.js';
import * as T from 'three';
import {createFoldInstance} from '../../paper/world/fold.js';
import {bridgeX} from './route.js';

// Travel takes place along the scroll. Use an ellipse so both banks rise
// together. The wider closing threshold avoids chatter at the boundary.
// The ellipse protects the immediate surroundings. Projected bounds can
// extend this region for wide views and during camera transitions.
const riseRadius=5.4, foldRadius=6.8;

const trees=['willow','copse','bank_tree','fan_tree','slender_tree','nest_tree','old_willow'];
// The gate sections use horizontal courses and share one vertical lift.
// Preserve enough thickness for the upper and lower roof faces to separate.
export const gateLift=p=>T.MathUtils.lerp(.011,1,T.MathUtils.smoothstep(p,0,.98));

export function foldOpenness(node){
  for(let o=node;o;o=o.parent){
    const f=o.userData?.fold;
    if(f){
      const st=o.userData.foldStage;
      if(st && !st.stepped)return 1;
      if(st?.overview)return 1;
      return T.MathUtils.smoothstep(f.progress,.55,.95);
    }
  }
  return 1;
}

export function paperStage(scene){
  const pieces=[], occluders=[], ray=new T.Raycaster();
  const stageState={stepped:false,overview:false};
  const bounds=new T.Box3();
  const openAnchors=new Set();
  let sightDirty=true;
  function add(group,kind,attach=true){
    sightDirty=true;
    if(attach){
      group.name=kind;
      scene.add(group);
    }
    const gestures=bindGestures(group,pieces.length);
    // Cache both silhouettes once, before folding and after flattening.
    // A projecting roof or the tip of a flat tree can enter before its base.
    group.updateWorldMatrix(true,false);
    const extent=new T.Box3().setFromObject(group);
    const fold=createFoldInstance(group,{tileId:kind+'-'+pieces.length});
    group.userData.fold=fold;
    group.userData.foldKind=kind;
    group.userData.foldStage=stageState;
    const plant=trees.includes(kind)||kind==='reed'||kind==='flowers';
    if(['house','inn','thatch_house'].includes(kind)||(trees.includes(kind)&&kind!=='copse'))occluders.push(group);
    const scaleY=group.scale.y;
    applyLayers(group,kind,fold,false,scaleY);
    extent.union(bounds.setFromObject(group));
    extent.min.sub(group.position);
    extent.max.sub(group.position);
    pieces.push({group,kind,fold,plant,gestures,scaleY,extent});
    if(stageState.overview){
      fold.previewOpen(true);
      applyLayers(group,kind,fold,true,scaleY);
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

  function update(dt,time,player,actors,reduced=false,margin=0,inFrame=null){
    stageState.stepped=true;
    if(stageState.overview)return;
    sightDirty=true;
    const pos=player.position;
    const occupied=(Math.abs(pos.x-bridgeX)<2.1 && Math.abs(pos.z-.18)<.95) ||
      actors.some(({position:p})=>Math.abs(p.x-bridgeX)<2.15 && Math.abs(p.z-.18)<.95);
    // Props, bearers and tow crews may share an anchor assigned after add().
    // Any visible member holds the whole group up, regardless of draw order.
    openAnchors.clear();
    for(const {group,kind,fold,extent} of pieces){
      const ref=group.userData.foldAnchor||group;
      if(openAnchors.has(ref))continue;
      const dist=Math.hypot(ref.position.x-pos.x,(ref.position.z-pos.z)*.58);
      const onRainbow=kind==='rainbow_bridge' && pos.x<-71.0 && pos.x>-94.5;
      if(dist<margin+(fold.target?foldRadius:riseRadius) || (kind==='bridge' && occupied) || onRainbow){
        openAnchors.add(ref);
      }else if(inFrame && !extent.isEmpty()){
        bounds.copy(extent).translate(group.position);
        if(fold.target)bounds.expandByScalar(foldRadius-riseRadius);
        if(inFrame(bounds))openAnchors.add(ref);
      }
    }
    for(const {group,kind,fold,plant,gestures,scaleY} of pieces){
      const ref=group.userData.foldAnchor||group;
      const open=openAnchors.has(ref);
      if(reduced)fold.snap(open?1:0);
      else {
        const delay=time===0 && open ? Math.min(.34,Math.hypot(ref.position.x-pos.x,(ref.position.z-pos.z)*.58)*.045) : 0;
        fold.setTarget(open?1:0,delay);
        fold.update(dt);
        if(plant)fold.applyWind(time,.7,0,Math.cos(group.rotation.y),Math.sin(group.rotation.y));
      }
      applyLayers(group,kind,fold,false,scaleY);
      if(gestures)gestures(reduced?0:time,foldOpenness(group));
    }
  }

  function applyLayers(group,kind,fold,preview,scaleY=1){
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
      }else if(kind!=='bridge' && kind!=='rainbow_bridge' && kind!=='city_gate' && kind!=='moat_bridge'){
        // Keep slightly thicker separation on folded house/inn walls so printed beams/windows never z-fight through DoubleSide.
        const minZ=(kind==='house'||kind==='inn')&&!node.userData.flatHeight?.24:.045;
        node.scale.z=minZ+(1-minZ)*p;
        // The moving figure needs room on both sides of the crease when flat.
        if(node.userData.flatHeight)node.position.y=node.userData.flatHeight*(1-p);
      }
      // Bring the crossing slots together like the leaves of a book.
      if(node.userData.slotYaw!==undefined)node.parent.rotation.y=-node.userData.slotYaw*(1-p);
      node.castShadow=progress>.04;
    }
    if(kind==='city_gate'){
      group.scale.y=scaleY*gateLift(preview?1:fold.progress);
    }
    if(kind==='bridge' || kind==='moat_bridge'){
      group.scale.y=.035+.965*T.MathUtils.smoothstep(preview?1:fold.progress,0,.95);
    }
  }

  function setOverview(enabled){
    if(stageState.overview===enabled)return;
    stageState.overview=enabled;
    sightDirty=true;
    for(const {group,kind,fold,scaleY} of pieces){
      fold.previewOpen(enabled);
      applyLayers(group,kind,fold,enabled,scaleY);
    }
  }
  // Opening prologue: hold every piece flat while the scroll unrolls, then
  // raise pieces in order of their world x (east first, west last) as the
  // camera's reveal edge sweeps across the sheet. Passing null hands control
  // back to the normal distance/reveal stage.
  //   fn(x) -> truthy once the piece at world x should stand upright.
  let introReveal=null;
  function setReveal(fn){
    introReveal=fn||null;
    sightDirty=true;
    if(!fn){
      for(const {group,kind,fold,scaleY} of pieces){
        applyLayers(group,kind,fold,false,scaleY);
      }
    }
  }
  function introUpdate(dt,time){
    if(!introReveal)return false;
    for(const {group,kind,fold,plant,gestures,scaleY} of pieces){
      const ref=group.userData.foldAnchor||group;
      const up=!!introReveal(ref.position.x);
      fold.setTarget(up?1:0,0);
      fold.update(dt);
      if(plant)fold.applyWind(time,.7,0,Math.cos(group.rotation.y),Math.sin(group.rotation.y));
      applyLayers(group,kind,fold,false,scaleY);
      if(gestures)gestures(time,foldOpenness(group));
    }
    return true;
  }
  // Pieces start flat when the intro takes over (they were never target 1).
  function seedFlat(){
    for(const {fold} of pieces)fold.snap(0);
  }
  function previewGestures(time){
    for(const {gestures} of pieces)if(gestures)gestures(time);
  }
  return {add,update,previewGestures,sightBlocked,setOverview,setReveal,seedFlat,introUpdate,forEachPiece:fn=>pieces.forEach(fn)};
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
