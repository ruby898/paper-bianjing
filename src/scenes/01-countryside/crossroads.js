import {addStock,placeStock} from '../../paper/actors/stock.js';
import {furnishFarm} from './furnish.js';
import {Group,Vector3,CatmullRomCurve3} from 'three';
import {walker,donkey} from './caravan.js';
import {road,farBend} from './terrain.js';
import {farmHut,cattle,stoneLog,walls,hedges,well} from './planting.js';
import {placeCut} from './yard.js';
import {foldOpenness} from './stage.js';

// A travelling assembly has a single crease at ground level. World motion
// belongs to the base, gait belongs to the rig inside that crease.
function foot(stage,rig,name,size=1){
  const base=new Group(),leaf=new Group();
  leaf.userData={hinge:true,foldAngle:Math.PI/2,flatHeight:.043,wobble:.21};
  leaf.add(rig);
  base.add(leaf);
  base.scale.setScalar(size);
  stage.add(base,name);
  return base;
}

export function crossroads(stage,assets,materials,scenery,village,stock){
  const cut=(name,site)=>placeCut(stage,assets,materials,name,site);
  const ink=materials.paper({vary:false});
  function model(name){
    const part=assets.getObjectByName(name).clone();
    part.material=ink;
    part.castShadow=part.receiveShadow=true;
    return part;
  }
  const [x,z,yaw,scale]=farmHut;
  const shed=placeStock(stock,'yard_cottage',{stage,materials,x,z,yaw,scale,kind:'thatch_house'})||
    cut('thatch_house',farmHut);
  if(stock)furnishFarm(stock,stage,materials,shed);
  for(const [x,z,yaw,width] of walls){
    if(!stock){cut('earth_wall',[x,z,yaw,width]);continue}
    for(const sign of [-1,1]){
      const quarter=sign*width*.25;
      const wall=placeStock(stock,'earthen_wall',{stage,materials,x:x+quarter*Math.cos(yaw),
        z:z-quarter*Math.sin(yaw),yaw,kind:'earth_wall'});
      wall.scale.set(width/2/1.05,.91,.78);
    }
  }
  for(const [x,z,yaw,width] of hedges){
    const fence=placeStock(stock,'wattle',{stage,materials,x,z,yaw,kind:'wattle'});
    if(fence)fence.scale.x=width/.83;
    else cut('wattle',[x,z,yaw,width]);
  }
  const log=stock?stock.getObjectByName('stone_drum').clone():model('stone_drum');
  if(stock){
    log.material=ink;
    log.castShadow=log.receiveShadow=true;
    log.userData.prototypeId='stone_drum';
    log.scale.set(1,.92,.62);
    log.position.z=-.09;
    addStock(stock,'panniers',log,materials,{x:.13,y:.012,z:-.39,yaw:-.08,scale:.71});
  }else{
    log.userData={};
    log.position.y=-.104;
  }
  const stone=foot(stage,log,'unhitched');
  stone.position.set(stoneLog[0],.012,stoneLog[1]);
  stone.rotation.y=stoneLog[2];

  const oxen=cattle.map(([x,z,yaw],i)=>{
    if(stock){
      const body=new Group();
      const animal=addStock(stock,i?'standing_ox':'resting_calf',body,materials,
        {yaw:-Math.PI/2,z:i?-.08:-.05,scale:i?1.02:1.19});
      const base=foot(stage,body,'ox');
      base.position.set(x,.012,z);
      base.rotation.y=yaw;
      return {base,animal,rest:animal.scale.y,clock:0};
    }
    const body=model(i?'ox_stand':'ox_rest'),head=model('ox_face');
    head.position.set(0,i?.431:.319,.369);
    body.add(head);
    const base=foot(stage,body,'ox');
    base.position.set(x,.012,z);
    base.rotation.y=yaw;
    return {base,head,clock:0};
  });

  function walk(role,cargo=false){
    const actor=walker(assets,materials,role);
    if(stock && role==='guide' && !cargo){
      const hand=new Group();
      actor.sleeves[1].add(hand);
      hand.position.set(0,-.161,.038);
      addStock(stock,'walking_staff',hand,materials,{y:-.26,scale:.68});
      const gait=actor.pose;
      actor.pose=(phase,pace,time)=>{
        gait(phase,pace,time);
        actor.sleeves[1].rotation.x=-.86-.13*Math.sin(phase)*pace;
        hand.rotation.x=-actor.sleeves[1].rotation.x-actor.coat.rotation.x+.16*Math.sin(phase)*pace;
      };
    }
    if(!cargo){
      if(stock && role==='farmer')addStock(stock,'pack_frame',actor.coat,materials,
        {z:-.159,y:-.023,yaw:Math.PI,scale:.84});
      return actor;
    }
    const pole=actor.part(actor.coat,'pole',.07,.19,0);
    const boxes=[-1,1].map(sign=>actor.part(pole,'bundle',0,-.282,sign*.45));
    for(const box of boxes){
      const strap=model('staff');
      strap.scale.y=.75;
      strap.position.y=.213;
      box.add(strap);
    }
    return {root:actor.root,pose(phase,speed,time){
      actor.pose(phase,speed,time);
      actor.sleeves[1].rotation.x=-1.72;
      pole.rotation.x=-actor.coat.rotation.x+.036*Math.cos(phase*2)*speed;
      for(const box of boxes)box.rotation.x=.073*speed*Math.sin(phase)-pole.rotation.x-actor.coat.rotation.x;
    }};
  }

  function mount(role,horse=false){
    const rig=donkey(assets,materials,role?'saddle':'loose',horse);
    rig.root.name=horse?'horse':'saddled';
    if(!role)return rig;
    const rider=walk(role);
    rig.body.add(rider.root);
    rider.root.position.set(0,-.057,-.026);
    rider.root.scale.setScalar(.91);
    for(const [i,leg] of rider.legs.entries()){
      leg.position.set(i?.129:-.129,.224,.025);
      leg.rotation.x=-.43;
    }
    rider.sleeves[0].rotation.x=-1.05;
    rider.sleeves[1].rotation.x=-1.24;
    return {root:rig.root,pose(phase,speed,time){
      rig.pose(phase,speed,time);
      rider.coat.rotation.x=.16-.045*Math.sin(2*phase)*speed;
      rider.coat.rotation.y=.16*Math.cos(time*.77);
    }};
  }

  function chair(){
    const root=new Group(),cabin=new Group();
    cabin.name='branch_litter';
    root.add(cabin);
    if(stock){
      // A 2-unit carrying pole at 0.74 scale spans the two bearers standing 1.226 units apart.
      addStock(stock,'curtained_litter',cabin,materials,{y:.296,yaw:Math.PI/2,scale:.74});
      for(const side of [-1,1]){
        addStock(stock,'blossom_branch',cabin,materials,{x:side*.11,y:.797,yaw:side*.64,scale:.62});
      }
    }else cabin.add(model('branch_litter'));
    const pair=[-1,1].map(s=>{
      const man=walk('bearer');
      man.root.position.z=s*.613;
      root.add(man.root);
      return man;
    });
    return {root,pose(phase,speed,time){
      for(const man of pair){
        man.pose(phase,speed,time);
        man.sleeves[0].rotation.x=man.sleeves[1].rotation.x=-1.38;
      }
      cabin.position.y=pair[0].coat.position.y-.224;
      cabin.rotation.z=.022*speed*Math.sin(phase);
    }};
  }

  // Progress is measured in ground distance on both routes. The far
  // road doubles back, so its x coordinate cannot serve as a clock.
  function party(name,path,order,run,rate){
    const curve=new CatmullRomCurve3(path.map(([x,z])=>new Vector3(x,.012,z)));
    const length=curve.getLength();
    const members=order.map(([at,rig,size])=>({at,rig,base:foot(stage,rig.root,name,size),clock:0}));
    const tangent=new Vector3();
    let started=false,travel=0;
    function update(dt,time,visitor){
      if(!started && visitor)started=members.some(({base})=>base.position.distanceTo(visitor)<3.8);
      const anyOpen=members.some(({base})=>foldOpenness(base)>0 || (visitor && base.position.distanceTo(visitor)<5.4));
      const step=started && anyOpen?Math.min(run-travel,dt*rate*Math.sqrt(Math.min(1,(run-travel)/.32))):0;
      travel+=step;
      for(const member of members){
        const {at,rig,base}=member;
        const active=foldOpenness(base);
        member.clock+=dt*active;
        const t=(at+travel)/length;
        curve.getPointAt(t,base.position);
        curve.getTangentAt(t,tangent);
        base.rotation.y=Math.atan2(tangent.x,tangent.z);
        rig.pose((travel+at)*Math.PI/(.246*base.scale.x),(dt?step/(dt*rate):0)*active,member.clock);
      }
    }
    update(0,0);
    return {id:name,objects:members.map(m=>m.base),update,get travel(){return travel}};
  }

  const near=party('near',Array.from({length:11},(_,i)=>{
    const x=-32.02+i*.68;
    return [x,road(x)-.29+.42*Math.sin((x+29.8)*.91)];
  }),[
    [.48,walk('farmer'),.88],[1.36,mount('rider'),.94],[2.47,walk('guide',true),.86],
    [3.35,mount('passenger'),.93],[4.2,walk('host'),.91],
  ],2.36,.37);

  const far=party('far',farBend,[
    [2.11,walk('porter',true),.76],[3.04,mount('farmer',true),.86],
    [3.94,walk('guide'),.76],[4.51,walk('host'),.73],[5.14,walk('porter'),.78],
    [6.34,chair(),.9],[7.48,walk('guide'),.76],
    [8.18,walk('host'),.76],[8.86,walk('porter'),.78],[10.02,mount(null,true),1.04],
  ],2.45,.43);

  const grove=scenery.children.filter(o=>o.name==='old_willow' && o.position.x> -25.9 && o.position.z> -3);
  const rim=scenery.getObjectByName('well-rim').parent;
  const porterFrame=new Group();
  porterFrame.add(village.porter);
  const carrier=foot(stage,porterFrame,'farm-carrier');
  carrier.position.set(well[0]-1.91,0,well[1]-.99);
  porterFrame.position.copy(carrier.position).negate();
  // Use the moving figure's page position for proximity, keeping the
  // stationary fold root for ray hits and the raising/tucking animation.
  const farm=[rim,shed,stone,...oxen.map(o=>o.base)];
  const points=[{id:'grove',objects:grove},
    {id:'farm',objects:[...farm,carrier],anchors:[...farm,village.porter,village.farmer]},near,far];
  function update(dt,time,visitor){
    for(const group of [near,far])group.update(dt,time,visitor);
    for(const [i,ox] of oxen.entries()){
      const active=foldOpenness(ox.base);
      ox.clock+=dt*active;
      if(ox.animal){
        ox.animal.scale.y=ox.rest*(1+.012*Math.sin(ox.clock*1.8+i));
        continue;
      }
      ox.head.rotation.y=.24*Math.sin(ox.clock*.64+i);
      ox.head.rotation.x=(i?.4:.03)+.112*Math.sin(ox.clock*1.07+i);
    }
  }
  return {points,update};
}
