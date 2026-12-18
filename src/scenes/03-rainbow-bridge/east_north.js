import * as T from 'three';
import {mulberry32} from '../../paper/core/rng.js';
import {plant,foldOpenness} from '../01-countryside/stage.js';
import {donkey} from '../01-countryside/caravan.js';
import {
  BRIDGE_SEAM_X,
  northBank,
  road,
  dryLand,
} from './terrain.js';

function cloneAsset(source,name,materials){
  const src=source.getObjectByName(name);
  if(!src)throw new Error(`Missing Rainbow Bridge east_north asset: ${name}`);
  const obj=src.clone(true);
  obj.position.set(0,0,0);
  obj.traverse(o=>{
    if(!o.isMesh)return;
    o.material=materials.paper({vary:false});
    o.castShadow=o.receiveShadow=true;
  });
  return obj;
}

export function buildEastNorth({gltfScene,sharedAssets,materials,stage,scenery,path}){
  const root=new T.Group();
  root.name='rainbow-bridge-east-north';
  scenery.add(root);

  function placeFoldable(assetName,kind,x,z,yaw=0,scale=1){
    const obj=cloneAsset(gltfScene,assetName,materials);
    obj.position.set(x,.012,z);
    obj.rotation.y=yaw;
    if(scale!==1)obj.scale.setScalar(scale);
    root.add(obj);
    stage.add(obj,kind,false);
    return obj;
  }

  function placeBuilding(assetName,kind,x,z,yaw,bw,bh){
    const obj=placeFoldable(assetName,kind,x,z,yaw);
    if(bw && bh)path.addBox(x,z,bw,bh,yaw);
    return obj;
  }

  function foldActor(rig,kind,flatHeight=.035,delay=0){
    const base=new T.Group();
    const leaf=new T.Group();
    leaf.userData={hinge:true,foldAngle:Math.PI/2,flatHeight,wobble:.21,delay};
    leaf.add(rig);
    base.add(leaf);
    root.add(base);
    stage.add(base,kind,false);
    return base;
  }

  function placeShared(name,x,z,size=1,angle=0,collideR=0){
    if(!sharedAssets || !sharedAssets.getObjectByName(name))return null;
    if(name==='flowers'){
      const hw=.45*size;
      const dx=hw*Math.cos(angle), dz=-hw*Math.sin(angle);
      if(dryLand(x,z)<.38 || dryLand(x+dx,z+dz)<.28 || dryLand(x-dx,z-dz)<.28)return null;
    }
    plant(stage,sharedAssets,materials,name,x,z,size,angle);
    if(collideR>0)path.addCircle(x,z,collideR);
    return true;
  }

  // ---- 03-01: North-Bank East Approach (四开间敞廊瓦舍 + 曲折竹篱笆 + 斜生岸柳) ----------------
  // Road arcs around the northern cove (z ~ -5.45 at x=-74); keep buildings at z <= -6.95 for wide clearance.
  placeBuilding('ne_open_shop','house',-72.15,-7.25,-.02,1.45,.58);
  placeBuilding('ne_bamboo_fence','fence',-75.25,-6.95,.04,1.62,.18);

  // Pair of leaning old willows at the west end of the bamboo fence (03-01 切片中上岸柳)
  placeShared('old_willow',-76.15,-7.10,.95,-.35,.26);
  placeShared('willow',-77.05,-6.90,.88,.25,.24);

  // ---- 03-01: Two Moored Song Cargo Barges Tucked into the Recessed Cove East of Rainbow Bridge
  const boats=[];
  function addBoat(assetName,x,z,yaw,phase,amp=.020){
    const rig=cloneAsset(gltfScene,assetName,materials);
    const obj=foldActor(rig,'boat',.025);
    obj.position.set(x,.03,z);
    obj.rotation.y=yaw;
    const rec={obj,x,z,yaw,phase,amp,name:assetName};
    boats.push(rec);
    return rec;
  }

  const innerBarge=addBoat('ne_moored_barge',-71.15,-3.25,.08,0,.018);
  addBoat('ne_moored_barge_outer',-73.15,-1.95,.05,1.7,.021);

  // Shore mooring post + live twin mooring lines tying inner barge bow to the cove bank
  const postX=-72.55, postZ=northBank(postX)-.24;
  const postRig=cloneAsset(gltfScene,'ne_mooring_post',materials);
  const postObj=foldActor(postRig,'fence',.02);
  postObj.position.set(postX,.012,postZ);
  path.addCircle(postX,postZ,.14);

  const postTie=postRig.getObjectByName('ne_mooring_post_tie');
  const bowTie=innerBarge.obj.getObjectByName('ne_moored_barge_bow_tie');
  let mooring=null;
  if(postTie && bowTie){
    const segs=6;
    const posArr=new Float32Array(segs*12*3);
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.BufferAttribute(posArr,3));
    const mat=new T.MeshBasicMaterial({color:0x5a4230,side:T.DoubleSide});
    const mesh=new T.Mesh(geo,mat);
    mesh.name='east-north-mooring-rope';
    mesh.frustumCulled=false;
    root.add(mesh);
    mooring={
      boat:innerBarge,mesh,postTie,bowTie,segs,posArr,geo,
      pts:Array.from({length:segs+1},()=>new T.Vector3()),
    };
  }

  // ---- 03-03: North Bridgehead Waterside Market (连排敞开茶肆 + 大伞摊档 + 双轮大车 + 西北瓦屋) -
  // Continuous open-front teahouse row (5 table/bench sets, rolled blinds & seated patrons)
  placeBuilding('nb_teahouse_row','inn',-80.85,-6.72,.04,1.82,.60);
  // Eastern bridgehead waterside shop & northwestern tiled hall framing the market square
  placeBuilding('ne_open_shop','house',-77.85,-7.15,-.02,1.45,.58);
  placeBuilding('ne_open_shop','house',-84.75,-6.60,.12,1.45,.58);

  // Continuous north-bank waterside houses, shops, fences, willows & moored barge west of Rainbow Bridge
  // all the way to the Chapter 04 seam (-92.2) (03-00-overview.png top-left 沿岸人家).
  placeBuilding('nb_teahouse_row','inn',-87.85,-6.45,.04,1.82,.60);
  placeBuilding('ne_open_shop','house',-90.85,-6.65,-.03,1.45,.58);
  placeBuilding('ne_bamboo_fence','fence',-86.45,-5.85,.08,1.15,.16);
  placeFoldable('nb_umbrella_stall','bale',-89.45,-5.35,.12,.88);
  path.addCircle(-89.45,-5.35,.30);
  addBoat('ne_moored_barge',-89.15,-1.95,-.05,2.4,.016);
  for(const [kind,tx,tz,sz,ang,r] of [
    ['willow',    -87.05,-4.45,.86,.25,.22],
    ['old_willow',-89.85,-4.15,.92,-.30,.24],
    ['bank_tree', -91.45,-4.35,.88,.18,.22],
    ['copse',     -88.35,-3.85,.92,.15,.16],
    ['copse',     -90.85,-3.85,.88,-.20,.16],
    ['flowers',   -87.65,-3.65,.90,.10,0],
    ['flowers',   -90.35,-3.65,.88,-.12,0],
  ]){
    placeShared(kind,tx,tz,sz,ang,r);
  }
  for(const [fx,fz,fyaw] of [
    [-87.4,-5.15,.35],
    [-89.0,-5.05,-.25],
    [-90.9,-5.10,.20],
  ]){
    const rig=cloneAsset(gltfScene,'nb_seated_folk',materials);
    const b=foldActor(rig,'patron');
    b.position.set(fx,.012,fz);
    b.rotation.y=fyaw;
    path.addCircle(fx,fz,.22);
  }

  // Willow grove screening the northwest tiled house (03-03 左上柳丛)
  placeShared('old_willow',-83.15,-5.95,.96,-.25,.26);
  placeShared('willow',-84.05,-5.65,.86,.35,.24);

  // Large parasol goods stall east of the teahouse + twin parasols near northwest house
  placeFoldable('nb_umbrella_stall','bale',-78.7,-5.85,.10);
  path.addCircle(-78.7,-5.85,.34);
  placeFoldable('nb_umbrella_stall','bale',-82.75,-5.55,.18,.90);
  path.addCircle(-82.75,-5.55,.30);
  placeFoldable('nb_umbrella_stall','bale',-81.95,-5.65,-.15,.84);
  path.addCircle(-81.95,-5.65,.28);

  // Parked two-wheeled wooden cargo cart on the wide north approach street (03-03 右上双轮大车)
  placeBuilding('nb_umbrella_cart','bale',-76.65,-5.58,.08,.68,.34);

  // ---- 03-03: North Bridgehead Official Rider, Donkey Group & Pedestrians ----------------------
  // Official rider in futou cap paused at the northwest bridgehead approach facing the bridge
  const riderRig=cloneAsset(gltfScene,'nb_rider',materials);
  const riderBase=foldActor(riderRig,'horse',.043);
  riderBase.position.set(-79.85,.012,-5.05);
  riderBase.rotation.y=-.58;
  path.addCircle(-79.85,-5.05,.38);
  const rider={
    base:riderBase,
    head:riderRig.getObjectByName('nb_rider_head_pivot'),
    tail:riderRig.getObjectByName('nb_rider_tail_pivot'),
  };

  // Reused Chapter 01 donkeys at the north bridgehead & beside the teahouse (03-03 毛驴群)
  const beasts=[];
  if(sharedAssets && sharedAssets.getObjectByName('saddle_body')){
    for(const [x,z,yaw,kind,phase] of [
      [-78.15,-5.75,-1.25,'loose',.5],
      [-80.75,-4.85,-.65,'saddle',1.9],
      [-81.65,-4.55,-.45,'saddle',3.4],
    ]){
      const actor=donkey(sharedAssets,materials,kind,false);
      const base=foldActor(actor.root,'donkey',.043);
      base.position.set(x,.012,z);
      base.rotation.y=yaw;
      path.addCircle(x,z,.34);
      beasts.push({actor,base,phase,clock:0});
    }
  }

  // Roadside seated folk beside the parasol stall (03-03 伞右地上坐者)
  const seatedRig=cloneAsset(gltfScene,'nb_seated_folk',materials);
  const seatedBase=foldActor(seatedRig,'patron');
  seatedBase.position.set(-77.65,.012,-5.55);
  seatedBase.rotation.y=.15;
  path.addCircle(-77.65,-5.55,.22);

  // Articulated walking townsfolk & twin-basket shoulder-pole porters along north approach
  const walkers=[];
  for(const [asset,x0,z0,x1,z1,speed,phase] of [
    ['nb_porter',-71.4,-4.72,-75.6,-4.78,.19,.4],
    ['nb_porter',-77.2,-5.12,-79.4,-5.32,.18,2.2],
    ['nb_pedestrian',-72,-3.95,-76.6,-4.02,.18,1.1],
    ['nb_pedestrian',-78.8,-4.95,-81.2,-5.35,.17,3.5],
  ]){
    const rig=cloneAsset(gltfScene,asset,materials);
    const obj=foldActor(rig,asset);
    path.addDynamicCircle(()=>obj.position,.20);
    walkers.push({
      asset,obj,x0,z0,x1,z1,speed,phase,walkTime:0,
      legL:rig.getObjectByName(`${asset}_leg_l`),
      legR:rig.getObjectByName(`${asset}_leg_r`),
      armL:rig.getObjectByName(`${asset}_arm_l`),
      armR:rig.getObjectByName(`${asset}_arm_r`),
    });
  }

  // ---- Subtle North Margin Woodland & Bank Reeds (seamless transition from 02-wharf) ----------
  const rand=mulberry32(3013);
  for(let x=BRIDGE_SEAM_X-.7;x>=-86.1;x-=1.55){
    const px=x+(rand()-.5)*.5;
    const pz=-(8.2+rand()*.85);
    if(path.interiorClearance(px,pz)>.25){
      const kind=rand()<.30?'flowers':'copse';
      placeShared(kind,px,pz,.48+rand()*.32,rand()*6.28,0);
    }
    if(x>=-77.6 && rand()<.55){
      const rx=x+(rand()-.5)*.45;
      const rz=northBank(rx)-.22-rand()*.12;
      if(path.interiorClearance(rx,rz)>.22){
        placeShared('reed',rx,rz,.54+rand()*.24,rand()*6.28,0);
      }
    }
  }

  // Reusable scratch vectors for live mooring rope geometry
  const mA=new T.Vector3(), mB=new T.Vector3();
  const _dir=new T.Vector3(), _side=new T.Vector3(), _up=new T.Vector3(0,1,0);

  function writeQuad(arr,base,a,b,off){
    const ax=a.x,ay=a.y,az=a.z, bx=b.x,by=b.y,bz=b.z;
    const ox=off.x,oy=off.y,oz=off.z;
    const v=[
      ax-ox,ay-oy,az-oz, ax+ox,ay+oy,az+oz, bx+ox,by+oy,bz+oz,
      ax-ox,ay-oy,az-oz, bx+ox,by+oy,bz+oz, bx-ox,by-oy,bz-oz,
    ];
    for(let k=0;k<18;k++)arr[base+k]=v[k];
  }

  function update(dt,time){
    // 1. Gentle river heave & roll on both east-approach moored barges (frozen when folded)
    for(const b of boats){
      const open=foldOpenness(b.obj);
      const bob=Math.sin(time*1.35+b.phase)*b.amp*open;
      b.obj.position.y=.03+bob;
      b.obj.rotation.z=Math.sin(time*1.05+b.phase)*.018*open;
      b.obj.rotation.x=Math.cos(time*.85+b.phase)*.010*open;
    }

    // 2. Sync live mooring rope between shore post and inner moored barge
    if(mooring){
      const mOpen=foldOpenness(mooring.boat.obj);
      mooring.mesh.visible=mOpen>.02;
      if(mooring.mesh.visible){
        root.updateMatrixWorld(true);
        mooring.postTie.getWorldPosition(mA);
        mooring.bowTie.getWorldPosition(mB);
        const sag=.07*mOpen;
        for(let s=0;s<=mooring.segs;s++){
          const t=s/mooring.segs;
          mooring.pts[s].set(
            T.MathUtils.lerp(mA.x,mB.x,t),
            T.MathUtils.lerp(mA.y,mB.y,t)-sag*Math.sin(Math.PI*t),
            T.MathUtils.lerp(mA.z,mB.z,t),
          );
        }
        const halfW=.011;
        for(let s=0;s<mooring.segs;s++){
          const a=mooring.pts[s], b=mooring.pts[s+1];
          _dir.subVectors(b,a).normalize();
          _side.crossVectors(_dir,_up).normalize().multiplyScalar(halfW);
          writeQuad(mooring.posArr,s*36,a,b,_side);
          writeQuad(mooring.posArr,s*36+18,a,b,_dir.set(0,halfW,0));
        }
        mooring.geo.attributes.position.needsUpdate=true;
      }
    }

    // 3. Subtle impatient head nod & tail swish on the bridgehead official's horse
    const riderOpen=foldOpenness(rider.base);
    if(rider.head)rider.head.rotation.z=Math.sin(time*1.8)*.06*riderOpen;
    if(rider.tail)rider.tail.rotation.z=Math.sin(time*2.6)*.10*riderOpen;

    // 4. Gentle idle animation on bridgehead donkeys
    for(const b of beasts){
      const open=foldOpenness(b.base);
      b.clock+=dt*open;
      if(open>0 || time===0)b.actor.pose(0,0,b.clock+b.phase);
    }

    // 5. Seated figure subtle torso sway
    const seatOpen=foldOpenness(seatedBase);
    seatedBase.rotation.y=.15+Math.sin(time*.85)*.05*seatOpen;

    // 6. Walking pedestrians & shoulder-pole porters (fully frozen when folded)
    for(const w of walkers){
      const open=foldOpenness(w.obj);
      w.walkTime+=dt*open;
      const dist=Math.hypot(w.x1-w.x0,w.z1-w.z0)||1;
      const cycle=(w.walkTime*w.speed/dist+w.phase)%2;
      const going=cycle<1;
      const t=going?cycle:2-cycle;
      w.obj.position.set(
        T.MathUtils.lerp(w.x0,w.x1,t),
        .012+Math.abs(Math.sin(w.walkTime*6.2+w.phase))*.016*open,
        T.MathUtils.lerp(w.z0,w.z1,t),
      );
      const dx=going?(w.x1-w.x0):(w.x0-w.x1);
      const dz=going?(w.z1-w.z0):(w.z0-w.z1);
      w.obj.rotation.y=Math.atan2(-dz,dx);
      const swing=Math.sin(w.walkTime*6.2+w.phase)*.38*open;
      if(w.legL)w.legL.rotation.z=swing;
      if(w.legR)w.legR.rotation.z=-swing;
      if(w.armL)w.armL.rotation.z=-swing*.45;
      if(w.armR)w.armR.rotation.z=swing*.45;
    }
  }

  return {root,update};
}
