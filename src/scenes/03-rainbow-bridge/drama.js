import * as T from 'three';
import {addStock} from '../../paper/actors/stock.js';
import {foldOpenness} from '../01-countryside/stage.js';
import {
  BRIDGE_YAW,NORTH_CORRIDOR,CRISIS_BARGE_CENTER,
  bridgeToWorld,
  bridgeDeckY,
} from './terrain.js';

function cloneAsset(source,name,materials){
  const src=source.getObjectByName(name);
  if(!src)throw new Error(`Missing Rainbow Bridge drama asset: ${name}`);
  const obj=src.clone(true);
  obj.position.set(0,0,0);
  obj.traverse(o=>{
    if(!o.isMesh)return;
    o.material=materials.paper({vary:false});
    o.castShadow=o.receiveShadow=true;
  });
  return obj;
}

// Store the rope in the same fold as the boat. The hanging end meets the
// crewman's knot in deck coordinates. In the upright pose only the boat
// moves, so convert the fixed rail back into the boat's frame each tick.
function hitchRope(boat,rope,rail,heading){
  const knot=boat.getObjectByName('crisis_barge_body').children
    .find(node=>node.userData.gesture==='catch_rope').position;
  const tip=rope.getObjectByName('rescue_rope_body').userData.tip;
  const original=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),BRIDGE_YAW-heading);
  const rest=new T.Vector3().fromArray(tip).applyQuaternion(original);
  const length=rest.length(),span=new T.Vector3();
  const inverse=new T.Quaternion(),twist=new T.Quaternion();
  rest.normalize();
  boat.add(rope);
  return (center,orientation,sway)=>{
    inverse.copy(orientation).invert();
    rope.position.subVectors(rail,center).applyQuaternion(inverse);
    span.subVectors(knot,rope.position);
    rope.scale.setScalar(span.length()/length);
    span.normalize();
    twist.setFromAxisAngle(span,sway);
    rope.quaternion.setFromUnitVectors(rest,span).multiply(original).premultiply(twist);
  };
}

function deckSlopeAt(u){
  const du=.18;
  return Math.atan2(bridgeDeckY(u+du)-bridgeDeckY(u-du),2*du);
}

/**
 * Build Chapter 03 Rainbow Bridge core drama (03-02 Arch & Crisis Barge + 03-04 Bridge Dispute & Market).
 * Strictly honors terrain.js coordinate contract, arch clearance envelope, and >= 0.55u continuous walkway.
 */
export function buildBridgeDrama({stock=null,gltfScene,sharedAssets,materials,stage,scenery,path}){
  const root=new T.Group();
  root.name='rainbow-bridge-drama';
  scenery.add(root);

  function foldActor(rig,kind='rainbow_bridge',flatHeight=.03,delay=.08){
    const base=new T.Group();
    const leaf=new T.Group();
    leaf.userData={hinge:true,foldAngle:Math.PI/2,flatHeight,wobble:.2,delay};
    leaf.add(rig);
    base.add(leaf);
    root.add(base);
    stage.add(base,kind,false);
    return base;
  }

  /**
   * Place a foldable asset directly on the arched Rainbow Bridge deck at bridge coords (u, v).
   * localYaw rotates around deck normal; matchSlope pitches along bridge U so feet/legs sit flush on slope.
   */
  function placeOnBridge(assetName,u,v,{localYaw=0,matchSlope=false,delay=.12,collideR=0,scale=1}={}){
    const rig=cloneAsset(gltfScene,assetName,materials);
    if(scale!==1)rig.scale.setScalar(scale);
    const obj=foldActor(rig,'rainbow_bridge',.028,delay);
    const {x,z}=bridgeToWorld(u,v);
    const y=bridgeDeckY(u);
    obj.position.set(x,y,z);
    obj.rotation.order='YXZ';
    obj.rotation.y=BRIDGE_YAW+localYaw;
    if(matchSlope){
      // Bridge local +Z is +U; rising slope (dy/du > 0) pitches local +Z upward => negative X rotation.
      const slope=deckSlopeAt(u);
      obj.rotation.x=-slope*Math.cos(localYaw);
      obj.rotation.z=slope*Math.sin(localYaw);
    }
    if(collideR>0 && path)path.addCircle(x,z,collideR);
    return {obj,rig,u,v,x,z,y,baseYaw:obj.rotation.y};
  }

  // ---- 1. 03-02 Core Crisis Barge (大漕船斜逼桥孔，船头距桥拱东沿留足净空，半倒桅杆绝不穿拱) ----
  // Local -X points at the arch, bow left and stern right as seen from the river.
  const bargePos=CRISIS_BARGE_CENTER;
  const bargeRig=cloneAsset(gltfScene,'crisis_barge',materials);
  const bargeBaseY=.03,bargeYaw=.74;
  const ropePos=bridgeToWorld(-.15,1.39);
  const rail=new T.Vector3(ropePos.x,bridgeDeckY(-.15)+.40,ropePos.z);
  const rescueRope=cloneAsset(gltfScene,'rescue_rope',materials);
  const setLine=hitchRope(bargeRig,rescueRope,rail,bargeYaw);
  const start=new T.Vector3(bargePos.x,bargeBaseY,bargePos.z);
  setLine(start,new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),bargeYaw),0);
  const crisisBarge=foldActor(bargeRig,'rainbow_bridge',.025,.05);
  crisisBarge.name='crisis_barge';
  crisisBarge.position.copy(start);
  crisisBarge.rotation.y=bargeYaw;

  // ---- 2. 03-02 North-Bank Corridor Watchers (桥下北岸临水木廊内 2 名探身接应人物) --------------
  const corrWatchRig=cloneAsset(gltfScene,'corridor_watcher',materials);
  const corrWatchers=foldActor(corrWatchRig,'house',.025,.10);
  corrWatchers.rotation.y=NORTH_CORRIDOR.yaw;
  corrWatchers.position.set(NORTH_CORRIDOR.x,NORTH_CORRIDOR.baseHeight,NORTH_CORRIDOR.z);
  corrWatchers.translateZ(.22);
  corrWatchers.translateX(-.22);

  // ---- 3. Dense Shoulder-to-Shoulder Bridge Crowds Fused with Bridge (原画密密麻麻桥上人群) ------
  // Zero extra blocking circles on rail-hugging crowds so the scholar glides smoothly down the center!
  const onlookers=[];
  const eastCrowdSpecs=[
    ['bridge_onlooker_group', -4.25,1.16,.10,0.1],
    ['bridge_onlooker_pair',  -3.45,1.16,.11,0.6],
    ['bridge_onlooker_group', -2.75,1.16,.12,1.1],
    ['bridge_onlooker_group', -1.90,1.16,.13,1.6],
    ['bridge_onlooker_group', -1.05,1.16,.14,2.2],
    ['bridge_onlooker_group', -0.20,1.16,.15,2.8],
    ['bridge_onlooker_group',  0.65,1.16,.15,3.4],
    ['bridge_onlooker_group',  1.45,1.16,.16,4.0],
    ['bridge_onlooker_pair',   2.15,1.16,.17,4.6],
    ['bridge_onlooker_group',  3.55,1.16,.18,5.1],
    ['bridge_onlooker_pair',   4.85,1.10,.19,5.6],
  ];
  for(const [asset,u,v,delay,phase] of eastCrowdSpecs){
    const rec=placeOnBridge(asset,u,v,{localYaw:0,matchSlope:true,delay,collideR:0});
    onlookers.push({...rec,phase});
  }
  const westCrowdSpecs=[
    ['bridge_crowd_west',     -5.15,-0.98,.09,0.1],
    ['bridge_crowd_west',     -4.45,-1.04,.10,0.4],
    ['bridge_crowd_west_b',   -3.45,-1.12,.12,1.2],
    ['bridge_crowd_west',     -2.45,-1.08,.13,2.0],
    ['bridge_crowd_west_b',   -1.35,-1.14,.14,2.8],
    ['bridge_crowd_west',     -0.25,-1.08,.15,3.5],
    ['bridge_crowd_west_b',    0.65,-1.10,.15,3.9],
    ['bridge_crowd_west_b',    1.65,-1.06,.16,4.2],
    ['bridge_crowd_west',      2.45,-1.08,.16,4.6],
    ['bridge_crowd_west',      3.35,-1.10,.17,4.9],
    ['bridge_crowd_west_b',    4.85,-1.04,.18,5.5],
    ['bridge_crowd_west',      5.45,-0.95,.19,5.9],
    // Extra lively pedestrians tucked along the inner-east approach & bridge flanks
    ['bridge_crowd_west_b',   -5.10, 0.96,.10,0.8],
    ['bridge_crowd_west',      5.40, 0.94,.19,6.2],
  ];
  for(const [asset,u,v,delay,phase] of westCrowdSpecs){
    const rec=placeOnBridge(asset,u,v,{localYaw:0,matchSlope:true,delay,collideR:0});
    onlookers.push({...rec,phase});
  }

  // ---- 4. 03-04 Bridge Market Stalls (两侧紧贴栏杆内侧的菱格竹席方棚与竹骨大圆伞摊) ------------
  // Kept strictly at |v| in [1.00, 1.06] with tight outer collision circles (r=0.20) so center walkway stays wide open.
  const stalls=[];
  const stallSpecs=[
    // West side (-V railing, stall fronts open toward +V center => localYaw = Math.PI)
    ['bridge_umbrella_stall', 1.05,-1.02,Math.PI,.16,0.5],
    ['bridge_mat_stall',      2.55,-1.04,Math.PI,.18,1.9],
    ['bridge_umbrella_stall', 4.15,-1.02,Math.PI,.20,3.2],
    // East side (+V railing, stall fronts open toward -V center => localYaw = 0)
    ['bridge_mat_stall',      2.85, 1.04,0,      .18,2.6],
    ['bridge_umbrella_stall', 4.35, 1.02,0,      .20,4.1],
  ];
  for(const [asset,u,v,localYaw,delay,phase] of stallSpecs){
    const rec=placeOnBridge(asset,u,v,{localYaw,matchSlope:true,delay,collideR:.20});
    // The original vendor stands at +X. Keep new wares on the three trays
    // along the inward edge, below the canopy and inside the existing footprint.
    if(asset==='bridge_mat_stall'){
      const goods=v>0?['plum_vase','tea_cup','oil_jar']:['woven_basket','slips','eating_set'];
      goods.forEach((id,i)=>addStock(stock,id,rec.rig,materials,{x:-.08,y:.38,z:(i-1)*.22,scale:.69}));
    }else{
      addStock(stock,'carrying_box',rec.rig,materials,{x:-.12,z:.105,y:.37,scale:.63});
    }
    stalls.push({...rec,phase});
  }

  // ---- 5. 03-04 Organic Center-Bridge Traffic & Scattered Pedestrians (桥心散列人流、轿马与驴担)
  // Placed organically right in the middle of the bridge (no empty bowling lane down v=0!),
  // staggered along u with compact collision radii so the scholar weaves naturally through the crowd.
  const sedan=placeOnBridge('bridge_sedan',1.95,.14,{
    localYaw:.04,
    matchSlope:true,
    delay:.22,
    collideR:.18,
  });
  sedan.obj.name='bridge_sedan';

  const official=placeOnBridge('bridge_official_rider',-.55,-.08,{
    localYaw:-.06,
    matchSlope:true,
    delay:.20,
    collideR:.18,
  });
  official.obj.name='bridge_official_rider';

  // North-slope cargo donkeys with handler & south-slope porters/riders scattered through the center
  placeOnBridge('bridge_cargo_donkeys',-2.35,.22,{
    localYaw:.08,
    matchSlope:true,
    delay:.16,
    collideR:.16,
  });
  placeOnBridge('bridge_south_porters',3.45,-.12,{
    localYaw:-.05,
    matchSlope:true,
    delay:.22,
    collideR:.15,
  });
  placeOnBridge('bridge_official_rider',4.65,.18,{
    localYaw:Math.PI+.08,
    matchSlope:true,
    delay:.22,
    collideR:.16,
  });

  // Scattered center-deck pedestrians weaving naturally across the bridge (collideR=0 so scholar never gets stuck)
  const centerCrowdSpecs=[
    ['bridge_onlooker_single', -4.85,  .22,  .35, .10, 0.3],
    ['bridge_onlooker_single', -3.95, -.28, 2.80, .12, 1.1],
    ['bridge_onlooker_single', -3.20,  .06, -.20, .13, 1.9],
    ['bridge_onlooker_single', -1.55, -.38,  .40, .14, 2.5],
    ['bridge_onlooker_single', -1.15,  .42, 3.05, .15, 3.1],
    ['bridge_onlooker_single',  0.35,  .28, -.15, .16, 3.8],
    ['bridge_onlooker_single',  0.85, -.32, 2.95, .16, 4.4],
    ['bridge_onlooker_single',  1.40, -.48,  .20, .17, 5.0],
    ['bridge_onlooker_single',  2.75,  .36, 3.10, .18, 5.5],
    ['bridge_onlooker_single',  2.95, -.42, -.30, .18, 6.0],
    ['bridge_onlooker_single',  4.10,  .42, 2.75, .19, 0.9],
    ['bridge_onlooker_single',  5.25, -.18,  .15, .20, 1.6],
  ];
  for(const [asset,u,v,localYaw,delay,phase] of centerCrowdSpecs){
    const rec=placeOnBridge(asset,u,v,{localYaw,matchSlope:true,delay,collideR:0});
    onlookers.push({...rec,phase});
  }

  // ---- 6. 03-04 East-Rail Cross Watch Pole & South Bridge-Foot Open Skiff -----------------------
  // Tall watch/lantern pole with upper cross-bars standing just outside the southern east bridge rail
  const polePos=bridgeToWorld(4.35,1.72);
  const poleRig=cloneAsset(gltfScene,'bridge_cross_pole',materials);
  const crossPole=foldActor(poleRig,'rainbow_bridge',.02,.15);
  crossPole.name='bridge_cross_pole';
  crossPole.position.set(polePos.x,.012,polePos.z);
  crossPole.rotation.y=BRIDGE_YAW;

  // Slender pointed open wooden skiff moored strictly on water beside the south-east bridge foot
  const skiffPos=bridgeToWorld(2.45,2.65);
  const skiffRig=cloneAsset(gltfScene,'bridge_foot_skiff',materials);
  if(stock){
    skiffRig.getObjectByName('bridge_foot_skiff_body').removeFromParent();
    addStock(stock,'crossing_skiff',skiffRig,materials,{scale:.94});
    addStock(stock,'rope_coil',skiffRig,materials,{x:.38,y:.019,scale:.66});
  }
  const footSkiff=foldActor(skiffRig,'rainbow_bridge',.02,.12);
  footSkiff.name='bridge_foot_skiff';
  const skiffBaseY=.028;
  const skiffYaw=BRIDGE_YAW-.12;
  footSkiff.position.set(skiffPos.x,skiffBaseY,skiffPos.z);
  footSkiff.rotation.y=skiffYaw;

  // ---- Animation Loop (all motion scaled by foldOpenness so folded pieces stay completely still) -
  function update(dt,time){
    // 1. Crisis barge: subtle urgent rocking & heave in the rushing eddy, never clipping arch
    const bargeOpen=foldOpenness(crisisBarge);
    crisisBarge.position.y=bargeBaseY+Math.sin(time*2.2)*.014*bargeOpen;
    crisisBarge.rotation.z=Math.sin(time*1.9)*.018*bargeOpen;
    crisisBarge.rotation.x=Math.cos(time*1.5)*.014*bargeOpen;

    // Rotate the slack around the span so neither endpoint drifts.
    setLine(crisisBarge.position,crisisBarge.quaternion,.10*Math.sin(time*1.8)*bargeOpen);

    // 3. East-railing onlookers: lively leaning & shouting micro-motion
    for(const o of onlookers){
      const act=foldOpenness(o.obj);
      o.obj.rotation.y=o.baseYaw+Math.sin(time*1.7+o.phase)*.045*act;
      o.obj.rotation.z=Math.sin(time*2.4+o.phase)*.032*act;
    }

    // 4. Corridor watchers subtle lean
    const corrOpen=foldOpenness(corrWatchers);
    corrWatchers.rotation.x=Math.sin(time*1.6+1.1)*.035*corrOpen;

    // 5. South bridge-foot open skiff gentle water bob
    const skiffOpen=foldOpenness(footSkiff);
    footSkiff.position.y=skiffBaseY+Math.sin(time*1.4+2.2)*.012*skiffOpen;
    footSkiff.rotation.z=Math.sin(time*1.2+2.2)*.022*skiffOpen;
  }

  update(0,0);

  return {
    root,
    crisisBarge,
    rescueRope,
    sedan:sedan.obj,
    official:official.obj,
    crossPole,
    footSkiff,
    update,
  };
}
