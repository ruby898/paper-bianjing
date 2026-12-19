import {addStock} from '../../paper/actors/stock.js';
import * as T from 'three';
import {walker} from './caravan.js';
import {stream} from './route.js';
import {innSite,well as site} from './planting.js';
import {foldOpenness} from './stage.js';

// The inn comes first on the far bank, followed by the plots and well.
// Positions condense the scroll for this study. No dialogue or inferred cargo.
export function villagers(assets,materials,well,stock){
  const root=new T.Group();
  const host=walker(assets,materials,'host');
  const farmer=walker(assets,materials,'farmer');
  const porter=walker(assets,materials,'porter');
  for(const actor of [host,farmer,porter]){
    actor.root.scale.setScalar(.94);
    root.add(actor.root);
  }
  // Keep the bucket, figure and lines in the same hinge frame as the rim.
  const work=new T.Group();
  if(well){
    well.add(work);
    work.position.copy(well.parent.position).negate();
  }else root.add(work);
  work.add(farmer.root);
  const bucket=addStock(stock,'pail_staves',work,materials,{scale:.76})||farmer.part(work,'pail');
  bucket.name='pail';
  const line=new T.Mesh(new T.BoxGeometry(.009,1,.009),materials.paper({color:'#5b4030'}));
  const drop=line.clone();
  drop.name='well-rope';
  work.add(line,drop);
  const guide=new T.Vector3(site[0]+(stock ? .04 : 0),stock ? .51 : .735,site[1]),delta=new T.Vector3();
  function cord(mesh,end){
    mesh.position.lerpVectors(guide,end,.5);
    mesh.scale.y=guide.distanceTo(end);
    mesh.quaternion.setFromUnitVectors(up,delta.subVectors(end,guide).normalize());
  }
  const up=new T.Vector3(0,1,0),hand=new T.Vector3(),grip=new T.Vector3();
  const pole=porter.part(porter.coat,'pole',.07,.19,0);
  const loads=[-1,1].map(sign=>addStock(stock,'pail_staves',pole,materials,
    {y:-.273,z:sign*.45,yaw:Math.PI/2,scale:.86})||porter.part(pole,'pail',0,-.31,sign*.45));
  const boat=addStock(stock,'crossing_skiff',root,materials,
    {x:stream(2.51)+.22,z:2.51,yaw:1.12-Math.PI/2,scale:.84})||
    farmer.part(root,'skiff',stream(2.51)+.22,.012,2.51);
  boat.name='skiff';
  if(!stock){
    boat.rotation.y=1.12;
    boat.scale.set(.74,.8,.89);
  }
  // The pail handles sit on the bent ends of the pole.
  let prevTime=0,farmerTime=0,porterTime=0,hostTime=0;
  function update(time){
    const dt=time===0?0:Math.max(0,time-prevTime);
    if(time===0){farmerTime=porterTime=hostTime=0;}
    prevTime=time;

    const fActive=foldOpenness(farmer.root);
    farmerTime+=dt*fActive;
    const lean=.5+.5*Math.sin(farmerTime*1.4);
    farmer.root.position.set(site[0]-.54,.012,site[1]+.07);
    farmer.root.rotation.y=Math.PI/2;
    farmer.pose(0,0,farmerTime);
    farmer.coat.rotation.x=.1+.46*lean;
    farmer.sleeves[0].rotation.x=-.78-1.84*lean;
    farmer.sleeves[1].rotation.x=-.56-1.51*lean;
    bucket.position.set(site[0],.065+(stock ? .166 : .322)*(1-lean),site[1]);
    bucket.rotation.z=.026*Math.sin(farmerTime*2.8)*fActive;

    // Keep the paper cord attached to the hand and to the rotating pail.
    farmer.sleeves[0].localToWorld(hand.set(0,-.162,.038));
    bucket.localToWorld(grip.set(0,stock ? .27 : .265,0));
    cord(line,work.worldToLocal(hand));
    cord(drop,work.worldToLocal(grip));

    // Turn at the ends of the strip of land between the willow and vegetable beds.
    const pActive=foldOpenness(porter.root);
    porterTime+=dt*pActive;
    const t=porterTime*.49+Math.PI;
    const pace=Math.abs(Math.sin(t))*pActive;
    porter.root.position.set(site[0]-1.91-.76*Math.cos(t),.012,site[1]-.99+.09*Math.sin(t));
    porter.root.rotation.y=Math.atan2(.76*Math.sin(t),.09*Math.cos(t));
    porter.pose(-11.5*Math.cos(t),pace,porterTime);
    porter.sleeves[1].rotation.x=-1.73;
    pole.rotation.x=-porter.coat.rotation.x+.052*Math.cos(2*t)*pActive;
    for(const load of loads)load.rotation.x=.095*pace*Math.sin(10*t)-pole.rotation.x-porter.coat.rotation.x;

    // Work along the side wall with a pause before turning back.
    const hActive=foldOpenness(host.root);
    hostTime+=dt*hActive;
    const angle=.32+hostTime*.78;
    const step=Math.cos(angle);
    const stride=Math.sin(angle);
    host.root.position.set(innSite[0]+1.3,.012,innSite[1]-.18-.45*step);
    host.root.rotation.y=Math.PI*(.5*Math.tanh(3.4*stride)-.5);
    host.pose(-5.75*step,Math.abs(stride)*hActive,hostTime);
    boat.rotation[stock?'x':'z']=.027*Math.sin(time*1.9);
    boat.position.y=.012+.006*Math.sin(time*1.6);
  }
  update(0);
  return {root,update,host:host.root,porter:porter.root,farmer:farmer.root};
}
