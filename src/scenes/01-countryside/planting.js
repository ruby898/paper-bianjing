import {mulberry32} from '../../paper/core/rng.js';
import {road,stream,lane,bank,shore,dryLand,nearTrail,coreTrails,paper} from './terrain.js';

export const innSite=[-9.46,-2.12,0,true];
export const houses=[
  [2.91,-3.46,-.2],[4.76,-2.32,.14,false,.84],
  innSite,[7.1,-2.12,-.27],
  [3.03,2.71],
  [6.7,-7.78,-.32,false,.78],[8.32,-8.32,-.35,false,.69],
  [3.1,6.45,.19,false,.79],[4.61,6.13,.16,false,.73],
  [-9.35,-4.65,1.31,false,.78],
];

// Keep the original sampling mask independent of the extension.
const oldHouses=houses.slice();
houses.push([-29.97,-.38,.24],[-27.98,-.78,-.22,false,.87],[3.15,-5.55,-.14,false,.82]);
// Preserve the clearing between the bridge and the roadside shop.
const clearings=[...oldHouses,[-5.13,-2.54],[-11.51,-3.42]];
// Keep the original meadow mask when sampling. A change in one village
// must not re-roll the opposite bank. Trim against current plots last.
const meadowMask=[...clearings,[-6.92,-6.58],[-8.63,-6.93]];
function plantCore(cut) {
  const trees=[
    [1.13,-3.84,.98,-.03],[2.25,1.35,.92,-.18],
    [-3.95,-1.31,.81,-.18],[-9.76,5.93,.76,.24],
    [-4.63,1.69,.83,.19],[4.22,2.35,.96,-.14],
    [-6.53,1.79,.69,-.54],[5.91,2.66,1.15,.16],
    [-11.14,1.74,1,.14],[-5.63,-4.55,1.07,.24],
    [-.38,-4.95,.85,.23],[-1.52,-6.45,.89,-.3],
    [1.72,-6.18,.89,.35],[-6.57,-1.77,.78,.46],
    [-5.73,-4.07,.82,-.12],[-7.15,-3.82,.78,-.27],
    [2.68,4.33,.75,.2]
  ];
  // Sparse split crowns frame the moving train. The gap between them
  // stays open all the way to the far bend.
  for(const [x,z,size,angle] of [
    [-3.74,1.03,1.29,-1.09],[-3.69,-.84,.87,-1.11],[-.55,.96,1.21,-.62],
    [2.03,-.45,1.08,-.85],[-2.47,-5.84,.96,.43],[-.85,-4.64,.83,-.2]
  ])cut('bank_tree',x,z,size,angle);
  cut('fan_tree',-7.92,-2.55,.93,.05);
  cut('slender_tree',-10.78,-1.24,1.12,.12);
  for(const [x,z,size,angle] of trees)cut('willow',x,z,size*.77,angle);
  // Small clumps of the lighter, two-panel tree break up the fields.
  const windbreak=mulberry32(527);
  for(const [cx,cz,count] of [
    [-10.6,-5.7,4],[-8.9,-8.1,4],[-5.7,-8.42,3],[-1.85,-8.7,4],
    [2.2,-7.4,3],[4.2,-6.44,4],[6.86,-5.5,3],[8.97,-4,3],
    [-7.31,-5.15,3],[-1.31,-5.3,2],[6.9,-3.13,2],
    [7.12,5.86,5],[4.9,4.79,3],[2.51,6.19,3],
    [-3.73,5.43,4],[-6.84,5.23,3],[-9.5,5.15,3],[-10.4,7.64,4],
    [-7.12,8.47,3],[-3.08,8.84,3],[3.53,8.44,4],[8.87,1.26,3],
    [-11.36,3.12,3],[9.68,-2.12,3],[-10.36,-.73,4]
  ]){
    for(let i=0;i<count;i++){
      const x=cx+(i-(count-1)/2)*.57;
      const z=cz+.41*windbreak()-.19+.28*(i%2);
      const s=.51+windbreak()*.31, a=windbreak()-.5;
      if(i%2===1)continue;
      if((x>bank(z,-1)-.18 && x<bank(z,1)+.18) || clearings.some(([u,v])=>Math.abs(u-x)<.94 && Math.abs(v-z)<.91))continue;
      if(Math.abs(z-road(x))<.89 || nearTrail(x,z,.4) || trees.some(([u,v])=>Math.hypot(u-x,v-z)<.56))continue;
      cut('copse',x,z,s,a);
    }
  }
  for(const side of [-1,1]){
    for(const z of [-9.3,-7.3,-6.48,5.76,7.68,9.4]){
      const x=bank(z,side)+side*(.11+.43*windbreak());
      if(!clearings.some(([u,v])=>Math.abs(u-x)<1 && Math.abs(v-z)<1))
        cut('reed',x,z,.68+windbreak()*.75,windbreak()-.5);
    }
  }
  const rng=mulberry32(73);
  for(const s of [-1,1]){
    for(let z=-5;z<=5;z+=.4+rng()*.34){
      if(Math.abs(z-.18)<1.05 || (z>0 && z<5) || (s===1 && z<0))continue;
      cut('reed',bank(z,s)+s*(.12+rng()*.16),z,.68+rng()*.77,(rng()-.5)*.74);
    }
  }
  const clumps=[];
  for(let i=0;i<180;i++){
    const x=rng()*21-12,z=rng()*10-5;
    if(nearTrail(x,z,.33) || Math.abs(z-road(x))<.95 || Math.abs(x-stream(z))<1.27)continue;
    if((x<2.3 && x> -3.65 && z>0) || Math.abs(z-lane(x))<.65 || (x<1.48 && x> -4 && z<.4) || (z>0 && z<3.75 && Math.abs(x-stream(z))<1.72))continue;
    if(x< -3.2 && x> -6.9 && z> .66 && z<3.23)continue;
    if(x< -3.95 && x> -6.55 && z< -.75 && z> -3.65)continue;
    if(clearings.some(([u,v])=>Math.abs(u-x)<1.48 && Math.abs(v-z)<1.18))continue;
    if(clumps.some(([u,v])=>Math.hypot(u-x,v-z)<1.45))continue;
    if(trees.some(([u,v])=>Math.hypot(u-x,v-z)<.55))continue;
    clumps.push([x,z]);
    cut('flowers',x,z,.46+rng()*.57,rng()-.5);
  }
}

// Shared by the model builder and the collision field.
export const fences=[
  [-.96,-6.16,6],[2.84,-6.65,7],[-8.46,-5.38,4],
  [2.6,5.51,6],[6.2,5.33,6],[-.28,5.73,4],[-3.63,-8.31,5],
  [6.52,-6.66,7],[-10.43,-.77,5],[3.26,-1.98,4],[-6.25,-1.64,4],
  [6.1,2.45,7],[8.35,1.42,4],[8.86,-.97,5],
];
export const bales=[[5.32,-1.18],[-7.34,1.75]];
export const well=[-31.55,-1.42];
export const farmHut=[-32.82,-5.75,.04,1.01];
export const cattle=[[-33.39,-4.27,.96],[-32.31,-4.63,-.78]];
export const stoneLog=[-31.29,-4.79,-.61];
export const walls=[[-29.85,.83,.11,2.02],[-27.91,.59,.15,1.93]];
export const hedges=[[-30.86,.58,1.58,.72],[-26.97,.12,1.48,.68],[-26.92,-.61,1.54,.78]];
// Tagged by type for both reading and collision. Positive z is the near side.
const oldWillows=[
  [-18.94,-1.38,.86,.18],[-19.43,road(-19.43)+2.78,.93,.32],
  [-20.42,road(-20.42)-1.03,.92,2.82],[-21.25,road(-21.25)+2.57,.78,3.08],
  [-22.59,road(-22.59)-1.26,1.08,-.36],[-23.46,road(-23.46)+2.68,.87,-.25],
  [-24.35,road(-24.35)-.97,.83,2.86],[-25.45,road(-25.45)+2.27,.68,3.47],
  [-19.85,-4.76,.78,-.45],[-23.07,-6.31,.63,2.94],
  [-28.32,-6.02,.61,.28],[-29.93,-6.31,.72,3.08],
  [-31.61,-5.76,.76,3.24],
  [-32.87,1.34,.75,-.25],[-25.28,-1.81,.83,-.31],
  [-34.71,4.62,1.34,.26],[-33.89,5.41,1.05,2.41],
  [-27.66,-1.97,.8,.28],[-24.79,-3.04,.81,-.26],
];

// Only the margins are populated procedurally. Keep a stable layout regardless
// of visit order, camera, fold state or branches taken by the visitor.
export function generateMargin(seed=3061){
  const rand=mulberry32(seed),items=[];
  const scatter=(x,z,edge)=>{
    if(x>10.53 || x< -13.6 || Math.abs(z)>9.52 || nearTrail(x,z,.44,coreTrails))return;
    const shore=Math.max(bank(z,-1)-x,x-bank(z,1));
    if(shore<.06 || meadowMask.some(([u,v])=>Math.abs(u-x)<1.05 && Math.abs(v-z)<.88))return;
    if(items.some(([,u,v])=>(x-u)**2+(z-v)**2<.18))return;
    const kind=shore<.49?'reed':shore<1.15?'willow':
      edge && rand()<.26?'bank_tree':rand()<.78?'copse':'flowers';
    items.push([kind,x,z,(kind==='bank_tree'?.62:.44)+rand()*.38,rand()*1.6-.8]);
  };
  for(const side of [-1,1]){
    for(let i=0;i<20;i++){
      const x=-12.6+i*1.13, z=side*(8.44+.36*Math.sin(x*.8));
      for(let j=0;j<4;j++)scatter(x+rand()*1.06,z+rand()-.5,false);
    }
  }
  for(let i=0;i<16;i++){
    const z=i-7.7;
    for(let j=0;j<4;j++){
      scatter(9.12+rand()*1.18,z+rand(),true);
      scatter(-12.94+rand()*1.95,z+rand(),false);
    }
  }
  // Move the former left windbreak out of the courtyard after sampling,
  // keeping the sequence on the bridge side stable.
  for(const item of items){
    if(item[1]<-10.9 && Math.abs(item[2])<7.8)item[1]+=paper.left+13.9;
  }
  const extra=mulberry32(seed+104);
  for(const side of [-1,1])for(let i=0;i<79;i+=3){
    const x=-18.83+.276*(i<21?i:20-i);
    if(x<=paper.left+.2)continue;
    items.push([extra()<.26?'flowers':'copse',x,side*(8.08+extra()*1.10),.44+extra()*.36,extra()]);
  }
  return items.filter(([,x,z],idx)=>{
    const keepRightTree=x>9.9 && x<10.6 && z>-4.5 && z<-3.5;
    if(!keepRightTree && (Math.abs(z)>7.6 || x>8.9) && idx%3!==0)return false;
    return dryLand(x,z)>.17 && !nearTrail(x,z,.44) &&
      !(x< -15.8 && Math.abs(z-road(x))<.95) && !(x< -32 && z> -7.2 && z<2) &&
      !(x< -11.9 && x> -17.62 && z> -5.18 && z< -.76) &&
      !houses.some(([u,v])=>Math.abs(u-x)<1.05 && Math.abs(v-z)<.88);
  });
}
export const plants=[];
plantCore((kind,x,z,...rest)=>{
  if(dryLand(x,z)>.14 && !(kind==='copse' && Math.abs(x-3.15)<.94 && Math.abs(z+5.55)<.91))plants.push([kind,x,z,...rest]);
});
// Sparse folds at the waterline leave the reflected silhouettes legible.
for(const [side,sites] of [
  [-1,[-21.81,-19.11,-16.11,-15.85,-12.29,-8.47,-5.71,-3.98]],
  [1,[-22.54,-20.65,-18.21,-17.85,-14.49,-12.46,-10.73,-6.32,-4.52]],
]){
  for(const x of sites)plants.push(['reed',x,shore(x,side)+side*.11,.74+.21*Math.sin(x*7),Math.cos(x*13)*.67]);
}
for(const item of generateMargin()){
  if(!plants.some(([,x,z])=>(x-item[1])**2+(z-item[2])**2<.19))plants.push(item);
}
// Tall, staggered trunks frame the eaves without closing the yard mouth.
for(const tree of [
  ['slender_tree',-17.05,-1.09,.95,-.43],['nest_tree',-15.12,-1.22,.97,-.37],
  ['slender_tree',-13.37,-5.41,1.01,.59],['slender_tree',-15.57,-5.56,1.06,.57],
  ['slender_tree',-17.16,-4.94,.81,.33],['bank_tree',-18.53,-3.14,.91,.21],
  ['slender_tree',-11.78,-3.24,1.10,.31],
  ['copse',-11.77,-6.81,.84,.21],['copse',-12.51,-6.32,.58,-.53],
  ['bank_tree',-12.15,6.28,.76,.72],['copse',-8.34,6.38,.63,.26],
  ['willow',-17.44,1.54,.8,-.08],['copse',-13.06,2.19,.66,.14],
  ['flowers',-14.39,1.96,.83,.23],['flowers',-12.5,1.45,.77,-.34],
  ['bank_tree',-14.68,2.66,.83,.29],['willow',-16.59,3.02,.8,-.27],
  ['copse',-15.38,-6.23,.72,-.41],['copse',-14.84,-6.01,.75,-.12],
])plants.push(tree);
// From the calf towards the tea shed, the trunks recede behind one another.
export const farmTrees=[
  ['slender_tree',-34.03,-4.13,1.13,-.32],
  ['bank_tree',-34.52,-5.10,1.06,.38],
  ['slender_tree',-35.04,-6.14,.98,.61],
];
plants.push(...farmTrees);
for(const site of oldWillows)plants.push(['old_willow',...site]);
for(const [x,z,s,yaw] of [
  [-20.68,-2.59,.91,.69],[-22.51,-2.41,.57,-.98],
  [-23.94,-2.96,.68,.37],
  [-30.9,1.22,.71,.37],
  [-31.29,5.18,.65,.29],[-26.87,4.26,.67,-.52],
  [-20.28,6.81,.72,.47],[-32.13,6.67,1,.7],[-18.3,3.18,.81,.38],
])plants.push(['slender_tree',x,z,s,yaw]);
const dots=mulberry32(105);
for(const [x,z] of [[-18.91,1.56],[-20.81,-3.91],[-27.9,4.73],
    [-31.5,4.21],[-33.23,.04],[-23.54,-1.48],[-34.37,6.37],
    [-19.1,7.19],[-22.9,7.54],[-27.06,6.78],[-30.12,7.25],[-20.53,-7.35]]){
  for(let i=-1;i<=1;i++){
    const u=x+.46*i,v=z+dots()*.29;
    if(dryLand(u,v)>.18 && !nearTrail(u,v,.41) && Math.abs(v-road(u))>.87)
      plants.push([i===0?'copse':'flowers',u,v,.55+dots()*.31,dots()-.5]);
  }
}
export function arrange(cut){
  for(const item of plants)cut(...item);
}

export const yardProps=[
  // [asset, x, z, yaw, width radius, depth radius, scale]
  ['grazing_pony',-34.91,-3.85,-2.76,.5,.14,1.13],
  ['load_donkey',-7.46,-2.15,2.93,.33,.19,.84],
  ['millstone',-13.31,-3.24,.31,.23,.19,.8],
];
