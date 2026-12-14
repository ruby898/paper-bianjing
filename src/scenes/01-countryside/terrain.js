import {CONFIG} from '../../paper/core/config.js';

// The scroll starts on the right. All navigation and geometry share this centreline.
export const bridgeX = -2.1;
export const startX = .82;
// Keep the creek behind the bend of the caravan track. A wider pool
// downstream gives the skiff room to lie obliquely by the bank.
export const stream = z => bridgeX + (z<0
  ? -Math.min(2.86,.42*-z+.022*z*z)
  : .085*Math.sin(1.5*z)-.065*z);
function ramp(t){
  const k=Math.min(1,Math.max(0,t));
  return k*k*(3-2*k);
}
// Banks widen unevenly below the crossing. Rendering and picking use the same edge.
export function bank(z,side){
  const pool=ramp((z-.75)/1.5);
  const cove=side>0 ? 2.44*ramp((z-.96)/2.38)*ramp((6.08-z)/2.85) : 0;
  return stream(z)+side*(.9+.38*pool+cove+.022*Math.sin(z*6+side));
}
// Foreground inlet, read left to right. Each section is [x, village bank,
// near bank]. The eastern end overlaps the creek below the bridge.
const sections=[
  [-23.06,5.19,5.19],[-22.66,4.88,5.61],[-21.56,4.4,6.02],
  [-20.14,4.49,6.46],[-18.84,3.96,6.21],[-17.86,3.31,6.63],
  [-16.24,3.58,6.94],[-15.12,3.33,6.56],[-13.76,2.83,6.76],
  [-12.57,2.33,5.88],[-11.48,2.55,5.62],[-10.21,2.12,5.34],
  [-9.08,2.41,5.81],[-8.24,2.72,5.92],[-7.43,2.57,6.34],
  [-6.08,2.43,7.43],[-5.16,2.89,8.07],[-4.18,3.04,8.33],
  [-3.53,3.82,8.91],[-2.16,4.53,9.72],
];
export const inletStart=sections[0][0],inletEnd=sections.at(-1)[0];
export function shore(x,side){
  x=Math.max(inletStart,Math.min(inletEnd,x));
  const col=side<0?1:2;
  let i=1;
  while(i<sections.length-1 && x>sections[i][0])i++;
  const a=sections[i-1],b=sections[i],t=(x-a[0])/(b[0]-a[0]);
  const w=.55*t+.45*ramp(t);
  const grain=.046*Math.sin(x*4.4+side)+.022*Math.sin(x*12)+.009*Math.sin(x*23);
  return a[col]+(b[col]-a[col])*w+grain*ramp((x-inletStart)*3);
}

// Positive on land. Use the union for picking, collision and planting,
// including the overlap where the two water outlines meet.
export function dryLand(x,z){
  const creek=Math.max(bank(z,-1)-x,x-bank(z,1));
  if(x<inletStart-.5 || x>inletEnd || z<.8)return creek;
  const u=Math.max(inletStart,x);
  return Math.min(creek,Math.max(inletStart-x,z-shore(u,1),shore(u,-1)-z));
}

// Signed axis distances identify wet points, but overestimate foot room
// along sloping banks. Measure against the very same segments used in print.
// Only nearby segments can affect a foot or the controller's 0.34 probe.
export const creekSteps=1200,inletSteps=960;
const probe=.36;
function contour(from,to,steps,curve,side){
  const step=(to-from)/steps;
  const v=Float64Array.from({length:steps+1},(_,i)=>curve(from+i*step,side));
  return (x,y)=>{
    const lo=Math.max(0,Math.floor((x-probe-from)/step));
    const hi=Math.min(steps,Math.ceil((x+probe-from)/step));
    let best=probe*probe;
    for(let i=lo;i<hi;i++){
      const dx=x-(from+i*step),dy=y-v[i],s=v[i+1]-v[i];
      const t=Math.min(1,Math.max(0,(dx*step+dy*s)/(step*step+s*s)));
      best=Math.min(best,(dx-t*step)**2+(dy-t*s)**2);
    }
    return Math.sqrt(best);
  };
}
const creekEdges=[-1,1].map(side=>contour(-15,15,creekSteps,bank,side));
const inletEdges=[-1,1].map(side=>contour(inletStart,inletEnd,inletSteps,shore,side));
export function waterClearance(x,z){
  const d=dryLand(x,z);
  if(d<=0 || d>1.2)return Math.min(probe,d);
  return Math.min(creekEdges[0](z,x),creekEdges[1](z,x),
    inletEdges[0](x,z),inletEdges[1](x,z));
}

export const span = 1.36, deckRise=.265;
export const deck = x => deckRise * Math.max(0,1 - ((x-bridgeX)/span)**2);
// Start lowering the travelling view just before the deck, from either bank.
export const bridgeDip = (x,z) => .8*ramp((1.2-Math.abs(z-.18))/.65)*ramp((span+.75-Math.abs(x-bridgeX))/1.18);
export const roadEnd=8.84;
export function road(x){
  const t = Math.max(0, Math.abs(x-bridgeX) - span);
  const east=.18 + Math.sign(x-bridgeX)*.36*(1-Math.cos(t*1.12));
  const west=1.47+.41*Math.sin((x+21)*.92)+1.32*ramp((-x-24)/6);
  return east+(west-east)*ramp((-x-17.9)/4.8);
}
// Distance s decreases towards the bridge. On the near approach a circular
// hairpin joins a diagonal path tangentially. x alone cannot identify a bank.
export const bend = bridgeX + span;
const radius=1.24, turn=2.42;
export function lane(x){
  const t=Math.max(0,Math.min(1,bridgeX-x-span));
  return road(x)-.303-.16*t*t*(3-2*t);
}
export function track(s){
  if(s<=bend)return {x:s,z:lane(s),y:deck(s)};
  const angle=Math.min(turn,(s-bend)/radius);
  const tail=Math.max(0,s-bend-turn*radius);
  return {
    x:bend+radius*Math.sin(angle)+tail*Math.cos(angle),
    z:lane(bend)-radius*(1-Math.cos(angle))-tail*Math.sin(angle),
    y:0,
  };
}

export const paper={left:-35.4,right:10.8,top:-9.8,bottom:9.8,trim:.16};
// The ink frame is the limit. Allow for the hat beyond the feet at
// the far edge and the pack at either side. Route adds the foot radius.
const pack=2*CONFIG.player.radius;
export const bounds={
  left:paper.left+pack,right:paper.right-pack,
  top:paper.top+CONFIG.TRAVELLER_HEIGHT*.7,bottom:paper.bottom,
};
export const onBridge=(x,z)=>Math.abs(x-bridgeX)<=span && Math.abs(z-.18)<=.54;

// Footpaths terminate at a doorstep, another track or a strip of planted land.
// These control points also keep generated trees out of walking corridors.
export const coreTrails=[
  [[.86,road(.86)],[.94,-.73],[.63,-2.12],[.35,-3.8],[.57,-5.36],[1.14,-7.03]],
  [[.71,-1.52],[1.7,-1.96],[2.84,-2.45]],
  [[5.9,road(5.9)],[6.09,-1.06],[5.68,-2.57],[5.23,-4.12],[5.51,-5.56],[5.12,-7.24]],
  [[7.06,road(7.06)],[7.32,-1.08],[7.21,-1.34]],
  [[1.37,road(1.37)],[1.5,1.72],[2.01,2.57],[1.54,3.66],[1.31,5.24],[1.84,6.86]],
  [[1.56,3.76],[3.37,3.83],[4.96,3.44],[5.36,2.37],[5.12,road(5.12)]],
  [[5.05,3.46],[6.41,4.09],[7.87,3.45],[8.11,2.3],[7.94,road(7.94)]],
  [[-5.22,road(-5.22)],[-5.21,-1.18]],
  [[-6.98,road(-6.98)],[-7.11,-1.45],[-6.57,-2.59],[-6.79,-4.21],[-7.04,-5.02]],
  [[-6.61,-3.23],[-7.83,-3.73],[-9.06,-3.44],[-10.29,-3.65],[-10.14,-5.13],[-9.87,-7.18]],
  [[-9.14,road(-9.14)],[-9.08,-.8],[-9.12,-1.03]],
  [[-4.18,road(-4.18)],[-4.15,1.04],[-4.1,1.16]],
  [[-4.2,1.04],[-5.96,1.13],[-7.01,.97],[-7.97,.87],[-8.68,1.32],[-9.56,1.15],[-10.82,.76],[-12.19,1.22],[-13.82,1.52],[-15.41,1.46]],
  [[-9.56,1.15],[-9.27,1.85]],
  [[-7.87,road(-7.87)],[-7.97,.87]],
  // Paths across the outer fields join the same navigation network.
  [[-9.87,-7.18],[-9.65,-5.94],[-8.2,-5.98],[-7.26,-5.79],[-7.04,-5.02],[-6.04,-5.52]],
  [[-3.54,-6.95],[-1.43,-7.42],[1.14,-7.03],[3.24,-7.51],[5.12,-7.24],[6.06,-7.02],[7.16,-6.88]],
  [[-12.45,7.05],[-11.08,6.62],[-9.32,6.81],[-8.43,7.12],[-7.24,7.84]],
  [[-1,7.07],[.64,7.54],[1.84,6.86],[2.44,7.37],[3.97,7.3],[6.15,7.43],[8.36,7.12]],
];
// The far bend is shared by the ink, navigation and walking procession.
export const farBend=[[-29.96,-7.36],[-28,-7.7],[-26.1,-7.46],[-24.75,-6.9],
  [-24.07,-6.13],[-24.22,-5.32],[-25.15,-4.48],[-26.68,-3.82],
  [-28.46,-3.54],[-30.33,-3.13],[-31.15,-2.61]];
export const trails=[...coreTrails,
  // Leave the threshing floor open. The approach ends inside the gap.
  [[-13.54,road(-13.54)],[-13.42,-.67],[-13.33,-1.4],[-13.3,-2.22]],
  [[-17.91,road(-17.91)],[-17.83,-1.75],[-17.71,-3.33],[-17.86,-4.83],[-17.54,-6.97]],
  [[-15.51,road(-15.51)],[-15.41,1.46],[-15.69,2.62]],
  [[-15.41,1.46],[-16.48,1.66],[-17.82,2.38],[-19.15,2.16],[-20.95,2.64],[-22.14,3.04]],
  [[-21.62,road(-21.62)],[-21.36,-.42],[-21.68,-2.67],[-22.75,-4.2],[-24.22,-5.32]],
  [[-26.2,road(-26.2)],[-26.36,.57],[-26.02,-1.46],[-26.68,-3.82]],
  farBend,
  [[-31.15,-2.61],[-31.03,-1.48],[-31.16,.3],[-31.81,road(-31.81)]],
  [[-31.15,-2.61],[-32.96,-2.47],[-34.39,-2.66]],
  [[-31.16,.3],[-33.37,.7],[-34.02,road(-34.02)]],
  [[-22.4,road(-22.4)],[-22.14,3.04],[-22.5,4.07],[-23.64,4.98],[-24.08,6.26],[-24.95,6.1],[-27.35,5.41],[-28.57,road(-28.57)]],
  [[-17.54,-6.97],[-20.52,-6.26],[-22.27,-7.47],[-24.75,-6.9]],
  [[-12.45,7.05],[-14.07,7.49],[-15.23,7.27],[-16.61,7.65],[-18.18,7.22],[-19.91,7.33],[-21.84,6.74],[-23.19,6.32],[-24.08,6.26]],
  [[-27.35,5.41],[-30.73,6.16],[-32.87,5.5],[-33.5,road(-33.5)]],
];
export function nearTrail(x,z,r,paths=trails){
  for(const trail of paths){
    for(let i=1;i<trail.length;i++){
      const [a,b]=trail[i-1],dx=trail[i][0]-a,dz=trail[i][1]-b;
      const t=Math.max(0,Math.min(1,((x-a)*dx+(z-b)*dz)/(dx*dx+dz*dz)));
      if((x-a-t*dx)**2+(z-b-t*dz)**2<r*r)return true;
    }
  }
  return false;
}
