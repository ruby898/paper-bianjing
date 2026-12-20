import {beat} from '../../paper/actors/rhythm.js';
import {addStock} from '../../paper/actors/stock.js';
import * as T from 'three';
import {track} from './route.js';
import {foldOpenness} from './stage.js';

function attachPart(assets,material){
  return (parent,name,x=0,y=0,z=0)=>{
    const mesh=assets.getObjectByName(name).clone();
    mesh.material=material;
    mesh.castShadow=mesh.receiveShadow=true;
    mesh.position.set(x,y,z);
    parent.add(mesh);
    return mesh;
  };
}

export function walker(assets,materials,role){
  const rear=role==='rear';
  const root=new T.Group();
  root.name=role;
  const part=attachPart(assets,materials.paper({variant:'passerby',vary:false}));
  const coat=part(root,role,0,.224,0);
  const legs=[-1,1].map(s=>part(root,'boot',s*.046,.224,0));
  const fabric=rear?'blue_sleeve':role==='drover'?'sleeve':'linen_sleeve';
  const sleeves=[-1,1].map(s=>part(coat,fabric,s*.076,.151,0));
  const staff=role==='drover'||rear?part(sleeves[1],rear?'switch':'staff',0,-.161,.038):null;
  function pose(phase,pace,clock){
    const swing=Math.sin(phase)*pace;
    coat.position.y=.224+.012*Math.cos(2*phase)*pace+.003*Math.sin(clock*2)*(1-pace);
    coat.rotation.x=.06+.023*swing;
    for(const [i,leg] of legs.entries()){
      const sign=i?1:-1;
      leg.rotation.x=sign*.54*swing;
      leg.position.y=.224*Math.cos(leg.rotation.x)+.04*Math.max(0,-sign*Math.cos(phase))*pace;
    }
    sleeves[0].rotation.x=.53*swing;
    sleeves[1].rotation.x=-.58-.23*swing;
    if(rear)sleeves[1].rotation.x=-1.48-.29*Math.sin(clock*2);
    if(staff)staff.rotation.x=-sleeves[1].rotation.x-.06+.17*swing;
  }
  return {root,pose,coat,sleeves,legs,part};
}

export function donkey(assets,materials,bodyType='donkey',horse=false){
  const root=new T.Group();
  root.name='donkey';
  const part=attachPart(assets,materials.paper({variant:'passerby',vary:false}));
  const body=part(root,bodyType+'_body',0,.304,0);
  const head=part(body,horse?'horse_head':'donkey_head',0,.236,.306);
  const tail=part(body,'tail',0,.061,-.28);
  const legs=[];
  for(const side of [-1,1]){
    for(const end of [-1,1]){
      const leg=part(root,'hoof',side*.081,.304,end*.195);
      // Four separate beats: near hind, near fore, far hind, far fore.
      legs.push({leg,rest:side*end*.1,offset:(side===1?Math.PI:0)+(end===1?-Math.PI/2:0)});
    }
  }
  function pose(phase,pace,clock){
    body.position.y=.304+.012*Math.sin(2*phase)*pace;
    body.rotation.z=.037*Math.sin(phase)*pace;
    const restTime=clock+phase*.19;
    head.rotation.x=.078+.091*Math.cos(2*phase)*pace+.22*(1-pace)*beat(restTime,8.42,.58,3.13);
    head.rotation.y=.096*Math.sin(clock*1.7+phase*.19);
    tail.rotation.z=(.08+.34*beat(restTime,5.8,2,2.15))*Math.sin(clock*4+phase*.27);
    tail.rotation.x=.17+.1*Math.cos(phase);
    for(const {leg,offset,rest} of legs){
      const beat=phase+offset;
      // Settle with the hooves a little staggered, still planted on the page.
      leg.rotation.x=.39*Math.sin(beat)*pace+rest*(1-pace);
      leg.position.y=.304*Math.cos(leg.rotation.x)+.052*Math.max(0,-Math.cos(beat))*pace;
    }
  }
  return {root,pose,body};
}

// One procession per visit. Each actor remains in the scene at the far bank.
// Its simulation is independent of camera movement, visibility and fold state.
export function caravan(assets,materials,stage=null,stock=null){
  const root=new T.Group();
  const members=[];
  // Two handlers flank the five laden animals. The smaller leading
  // figure and the blue coat at the rear keep their roles distinct.
  const order=[[0,.86,'drover'],[.86,.99],[1.82,.96],[2.78,1.01],
    [3.74,.97],[4.7,1],[5.46,1.04,'rear']];
  for(const [gap,size,role] of order){
    const actor=role?walker(assets,materials,role):donkey(assets,materials);
    if(stock && !role && (members.length===2 || members.length===4)){
      const top=actor.body.geometry.boundingBox.max.y;
      addStock(stock,'bedroll',actor.body,materials,{y:top-.028,z:-.02,scale:.76});
    }
    if(stage){
      // Wrap interior children in a ground-level crease so the caravan pops up like paper cutouts.
      const leaf=new T.Group();
      leaf.userData={hinge:true,foldAngle:Math.PI/2,flatHeight:.043,wobble:.21};
      for(const child of [...actor.root.children])leaf.add(child);
      actor.root.add(leaf);
      stage.add(actor.root,role||'donkey',false);
    }
    actor.root.scale.setScalar(size);
    root.add(actor.root);
    members.push({...actor,start:gap+1.49,size,phase:gap*5,clock:0});
  }
  let travel=0,departed=false;
  function update(dt,walking=false){
    departed ||= walking;
    const stop=departed?11.01:.86;
    const anyOpen=members.some(m=>foldOpenness(m.root)>0);
    const previous=travel;
    const pace=anyOpen?Math.min(1,Math.sqrt(Math.max(0,stop-travel)/.35)):0;
    travel=Math.min(stop,travel+dt*.46*pace);
    for(const member of members){
      const {root:rig,start,size}=member;
      const active=foldOpenness(rig);
      member.clock+=dt*active;
      const s=rig.userData.routeDistance=start-travel;
      const {x,y,z}=track(s);
      const front=track(s-.19),back=track(s+.19);
      const dx=front.x-back.x,dz=front.z-back.z;
      const length=Math.hypot(dx,dz);
      rig.position.set(x,y+.013,z);
      rig.rotation.order='YXZ';
      rig.rotation.y=Math.atan2(dx,dz);
      rig.rotation.x=Math.atan2(back.y-front.y,length);
      member.phase+=(travel-previous)*length/.38*Math.PI/(size*(rig.name==='donkey' ? .252 : .246));
      member.pose(member.phase,pace*active,member.clock);
    }
  }
  update(0);
  return {root,update};
}
