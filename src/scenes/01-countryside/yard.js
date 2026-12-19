import {placeStock} from '../../paper/actors/stock.js';
import {mulberry32} from '../../paper/core/rng.js';

// Each row is a separate paper fold. Yaw points the door towards the yard.
// The same placements are used for the model, sight lines and foot clearance.
export const cottages=[
  [-16.45,-2.35,.19,.97],[-14.55,-2.46,.31,.9],
  [-14.22,-4.39,1.37,.92],[-16.15,-4.12,.43,.8],
];
export const roller=[-12.53,-2.34];
export const hurdles=[
  [-12.48,-1.39,.04,1.12],[-11.49,-1.35,-.03,.91],
  [-11.83,-1.92,1.39,1.04],[-11.74,-2.72,1.57,.62],
  [-13.93,-1.30,.06,.6],[-17.44,-1.56,1.26,.64],
];

export function placeCut(stage,assets,materials,name,[x,z,yaw=0,size=1]){
  const stock=materials.paper({vary:false});
  const cut=assets.getObjectByName(name).clone();
  cut.position.set(x,.012,z);
  cut.rotation.y=yaw;
  if(name==='wattle'||name==='earth_wall')cut.scale.x=size;
  else cut.scale.setScalar(size);
  cut.traverse(node=>{
    if(!node.isMesh)return;
    node.material=stock;
    node.castShadow=node.receiveShadow=true;
  });
  stage.add(cut,name);
  return cut;
}

export function placeYard(stage,assets,materials,stock){
  const place=(name,site)=>placeCut(stage,assets,materials,name,site);
  const homes=cottages.map(([x,z,yaw,scale],i)=>stock && (i===0 || i===3)
    ?placeStock(stock,'yard_cottage',{stage,materials,x,z,yaw,scale,kind:'thatch_house'})
    :place('thatch_house',[x,z,yaw,scale]));
  const screens=hurdles.map(([x,z,yaw,len])=>{
    if(!stock)return place('wattle',[x,z,yaw,len]);
    const fence=placeStock(stock,'wattle',{stage,materials,x,z,yaw,kind:'wattle'});
    fence.scale.x=len/.83;
    return fence;
  });
  const stone=placeStock(stock,'stone_drum',{stage,materials,x:roller[0]-.08,z:roller[1]-.11,yaw:.64,kind:'stone_roller',scale:1.16})
    ||place('stone_roller',[...roller,.64]);
  return {homes,screens,stone};
}

export function yardInk(ctx){
  // Disturbed soil softens into the grass. Short strokes describe the sweep
  // of the yard without drawing an artificial boundary across the entrance.
  ctx.save();
  ctx.translate(-13.13,-2.75);
  ctx.rotate(-.07);
  ctx.scale(1.23,1);
  const ground=ctx.createRadialGradient(0,0,.66,0,0,1.87);
  ground.addColorStop(0,'#e5d4ac');
  ground.addColorStop(.62,'#cfbb8d');
  ground.addColorStop(1,'#cbb58700');
  ctx.fillStyle=ground;
  ctx.fillRect(-2,-2,4,4);
  const rand=mulberry32(104);
  for(let i=0;i<380;i++){
    const a=rand()*2*Math.PI,r=Math.sqrt(rand())*1.62;
    ctx.fillStyle=i%3?'#93684048':'#fff2d9a8';
    ctx.fillRect(r*Math.cos(a),r*Math.sin(a),.01+.059*rand(),.011);
  }
  ctx.restore();
}
