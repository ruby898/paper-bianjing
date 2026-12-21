import {CONFIG} from '../../paper/core/config.js';
import {
  BRIDGE_LEFT,
  road as bridgeRoad,
  northBank as bridgeNorthBank,
  southBank as bridgeSouthBank,
  bridgePaper,
} from '../03-rainbow-bridge/terrain.js';

export const MARKET_SEAM_X=BRIDGE_LEFT; // -92.2
export const MARKET_LEFT=-132.2;        // 40.0u = 7800 px @ 195 px/u
export const RIVER_EXIT_X=-110.6;       // Bian River bends north out of the scroll here

export const marketPaper={
  left:MARKET_LEFT,
  right:MARKET_SEAM_X,
  top:bridgePaper.top,
  bottom:bridgePaper.bottom,
  trim:bridgePaper.trim,
};

function ramp(t){
  const k=Math.min(1,Math.max(0,t));
  return k*k*(3-2*k);
}

function sampleCurve(pts,x){
  if(x>=pts[0][0])return pts[0][1];
  if(x<=pts.at(-1)[0])return pts.at(-1)[1];
  let i=1;
  while(i<pts.length-1 && x<pts[i][0])i++;
  const a=pts[i-1], b=pts[i];
  const t=(x-a[0])/(b[0]-a[0]);
  const w=.55*t+.45*ramp(t);
  return a[1]+(b[1]-a[1])*w+.025*Math.sin(Math.PI*t)*Math.sin(x*1.8);
}

// ---- Bian River Bend (04-01 -> 04-03, sweeps NNW and exits north border by x = -110.6) --------
const seamNorthZ=bridgeNorthBank(MARKET_SEAM_X);
const seamSouthZ=bridgeSouthBank(MARKET_SEAM_X);

const northPts=[
  [MARKET_SEAM_X,seamNorthZ], // seamless with Ch03 (~-3.05)
  [-95.8,-3.55],
  [-99.0,-4.75],
  [-101.4,-6.55],
  [-103.0,-8.85], // deep semicircular bay north rim exiting near top
  [-104.2,-11.2],
  [RIVER_EXIT_X,-12.5],
];

const southPts=[
  [MARKET_SEAM_X,seamSouthZ], // seamless with Ch03 (~+4.35)
  [-95.0,3.25],   // just north of Shiqian Jiaodian cailou
  [-98.8,1.85],   // curves deeply south behind 04-02 wine pavilion
  [-102.6,0.25],  // deep semicircular harbor bay!
  [-105.6,-2.25], // sweeping strongly upward around moored barges
  [-107.6,-5.65], // nearly half-circle arc behind 04-04 teahouse
  [RIVER_EXIT_X,-9.80], // exits north edge; pure land west of here
];

export function northBank(x){return sampleCurve(northPts,x);}
export function southBank(x){return sampleCurve(southPts,x);}

export function dryLand(x,z){
  if(x<=RIVER_EXIT_X)return 4.0;
  const dNorth=northBank(x)-z;
  const dSouth=z-southBank(x);
  return Math.max(dNorth,dSouth);
}

// ---- Main Street Curve (seamless from Ch03 SW bridgehead plaza -> pure-land market avenue) ----
const seamRoadZ=bridgeRoad(MARKET_SEAM_X); // ~5.95

const roadPts=[
  [MARKET_SEAM_X,seamRoadZ],
  [-95.4,5.62],   // 04-01 Shiqian Jiaodian front plaza
  [-99.4,4.99],   // 04-02 narrower riverside street south of two-story pavilion
  [-103.6,3.81],  // hugging the deep semicircular river bend
  [-108.0,2.10],  // 04-04 main street in front of open teahouse
  [-112.0,1.06],  // entering 04-05/04-06 T-junction
  [-116.0,1.08],  // 04-05/04-06 between parked tassel cart & moving ox cart
  [-119.3,0.78],
  [-122.0,0.49],  // 04-07 wide open square before fortune-teller & mansion gate
  [-125.3,0.61],
  [-128.2,0.91],  // 04-08 between westbound sedans & eastbound bamboo-mat ox cart
  [MARKET_LEFT,0.75], // seamless handoff to Chapter 05 city gate avenue
];

export function road(x){return sampleCurve(roadPts,x);}

// ---- Side lanes & micro-features (exported so landscape.js & sub-modules stay aligned) --------
export const T_JUNCTION_X=-113.2;
export const DITCH_Z=-2.65;
export const DITCH_EAST_X=-120.8;
export const DITCH_WEST_X=MARKET_LEFT; // extends continuously west to Ch05 city moat!
export const DITCH_BRIDGE_X=-122.4;
export const DITCH_BRIDGE_WEST_X=-129.6; // 2nd small arch bridge behind the front sedan leading to NW alley!

// Dimensions and the six planar planks match build_ditch_bridge in market_mansion_west.py.
export const ditchBridges=[
  {x:DITCH_BRIDGE_X,yaw:0},
  {x:DITCH_BRIDGE_WEST_X,yaw:.04},
].map(b=>({...b,c:Math.cos(b.yaw),s:Math.sin(b.yaw)}));
const halfDeck=.64,halfSpan=.48,plank=.16;
const deck=Array.from({length:7},(_,i)=>.012+.03+.14*Math.sin(Math.PI*i/6));

// From the ox carts, swing around the wheelwright's yard and back past the shops.
const crossStreet=[
  [9.7,-115.7],[7.4,-115.25],[5.4,-114.93],[4.48,-114.18],[3.7,-113.32],
  [2.4,-112.67],[.44,-112.28],[-.7,-112.66],[-2.2,-113.54],
  [-3.5,-113.92],[-4.55,-113.76],[-6.6,-112.58],[-8,-112.2],[-9.7,-111.92],
];
export function crossStreetX(z){return sampleCurve(crossStreet,z);}

export function ditchCenter(x){
  const u=x-DITCH_WEST_X;
  const free=Math.min(...ditchBridges.map(b=>Math.abs(x-b.x)));
  return DITCH_Z+ramp(u)*ramp(free-.5)*(.13*Math.sin(u*1.15)+.06*Math.sin(u*2.7));
}

export function ditchHalfWidth(x){
  const u=x-DITCH_WEST_X;
  return (.22+ramp(u)*(.055*Math.sin(u*1.9+.6)+.025*Math.cos(u*4.1)))*(.35+.65*ramp((DITCH_EAST_X-x)/.9));
}

function across(b,x,z){return (x-b.x)*b.c-(z-DITCH_Z)*b.s;}
function alongDeck(b,x,z){return (x-b.x)*b.s+(z-DITCH_Z)*b.c;}

function deckAt(x,z){
  if(x>DITCH_EAST_X || Math.abs(z-DITCH_Z)>.55)return null;
  for(const b of ditchBridges){
    const v=alongDeck(b,x,z);
    if(Math.abs(across(b,x,z))>halfDeck || Math.abs(v)>halfSpan)continue;
    const t=(v+halfSpan)/plank,i=Math.min(5,Math.floor(t));
    return deck[i]+(deck[i+1]-deck[i])*(t-i);
  }
  return null;
}

function ditchClearance(x,z){
  if(x>DITCH_EAST_X+probe || Math.abs(z-DITCH_Z)>1)return probe;
  const u=Math.min(DITCH_EAST_X,Math.max(DITCH_WEST_X,x));
  let space=Math.max(x-DITCH_EAST_X,Math.abs(z-ditchCenter(u))-ditchHalfWidth(u));
  for(const b of ditchBridges){
    const side=Math.abs(across(b,x,z));
    if(side>halfDeck+probe)continue;
    const v=Math.abs(alongDeck(b,x,z));
    space=Math.max(space,halfDeck-side);
    // Four posts stand just outside the deck corners.
    space=Math.min(space,Math.hypot(side-.67,v-halfSpan)-.032);
  }
  return Math.min(probe,space);
}

const probe=.42;
function bankContour(from,to,steps,fn){
  const step=(to-from)/steps;
  const v=Float64Array.from({length:steps+1},(_,i)=>fn(from+i*step));
  return (x,z)=>{
    const lo=Math.max(0,Math.floor((x-probe-from)/step));
    const hi=Math.min(steps,Math.ceil((x+probe-from)/step));
    let best=probe*probe;
    for(let i=lo;i<hi;i++){
      const x0=from+i*step, dx=x-x0, dz=z-v[i], s=v[i+1]-v[i];
      const t=Math.min(1,Math.max(0,(dx*step+dz*s)/(step*step+s*s)));
      best=Math.min(best,(dx-t*step)**2+(dz-t*s)**2);
    }
    return Math.sqrt(best);
  };
}

const northEdge=bankContour(RIVER_EXIT_X,MARKET_SEAM_X,320,northBank);
const southEdge=bankContour(RIVER_EXIT_X,MARKET_SEAM_X,320,southBank);

export function waterClearance(x,z){
  if(x<=RIVER_EXIT_X-probe)return ditchClearance(x,z);
  const d=dryLand(x,z);
  if(d<=0)return d;
  if(d>1.2)return probe;
  return Math.min(probe,northEdge(x,z),southEdge(x,z));
}

export const bounds = {left:marketPaper.left, right:marketPaper.right, top:marketPaper.top, bottom:marketPaper.bottom};

export function createMarketPath(){
  const obstacles=[];
  const dynamicObstacles=[];
  const radius=CONFIG.player.radius;

  function addCircle(x,z,r){
    obstacles.push((u,v)=>Math.hypot(u-x,v-z)-r);
  }
  function addDynamicCircle(getPos,r){
    dynamicObstacles.push((u,v)=>{
      const p=getPos();
      return Math.hypot(u-p.x,v-p.z)-r;
    });
  }
  function addBox(x,z,w,h,angle=0){
    const c=Math.cos(angle), s=Math.sin(angle);
    obstacles.push((u,v)=>{
      const a=Math.abs((u-x)*c-(v-z)*s)-w;
      const b=Math.abs((u-x)*s+(v-z)*c)-h;
      return Math.max(a,b);
    });
  }

  function interiorClearance(x,z){
    let space=waterClearance(x,z);
    for(const dist of obstacles)space=Math.min(space,dist(x,z));
    for(const dist of dynamicObstacles)space=Math.min(space,dist(x,z));
    return space;
  }

  function clearance(x,z){
    const frame=Math.min(x-bounds.left,z-bounds.top,bounds.bottom-z);
    return Math.min(frame,interiorClearance(x,z));
  }

  const isWalkable=(x,z)=>clearance(x,z)>=radius;
  const heightAt=(x,z)=>deckAt(x,z)??.012;

  function nearRoad(x,z){
    if(x>MARKET_SEAM_X+.5 || x<MARKET_LEFT)return false;
    return Math.abs(z-road(x))<=1.05;
  }

  function surfaceAt(x,z){
    if(deckAt(x,z)!==null)return 'bridge';
    if(dryLand(x,z)<0 || ditchClearance(x,z)<0)return 'water';
    return nearRoad(x,z)||Math.abs(x-crossStreetX(z))<.8?'path':'grass';
  }

  function pick(x,z){
    return isWalkable(x,z)?{x,z}:null;
  }

  function pickElevatedRay({origin:o,direction:d}){
    if(!(d.y<0))return null;
    let nearest=Infinity,hit=null;
    for(const b of ditchBridges){
      const start=alongDeck(b,o.x,o.z)+halfSpan;
      const speed=d.x*b.s+d.z*b.c;
      for(let i=0;i<6;i++){
        const slope=(deck[i+1]-deck[i])/plank;
        const t=(deck[i]+slope*(start-i*plank)-o.y)/(d.y-slope*speed);
        if(!(t>=0 && t<nearest))continue;
        const v=start+t*speed-i*plank;
        if(v < -1e-8 || v>plank+1e-8)continue;
        const x=o.x+d.x*t,z=o.z+d.z*t;
        if(Math.abs(across(b,x,z))>halfDeck)continue;
        nearest=t;
        hit=pick(x,z);
      }
    }
    return hit;
  }

  function pickRay(ray){
    const hit=pickElevatedRay(ray);
    if(hit)return hit;
    const {origin:o,direction:d}=ray;
    if(!(d.y<0) || !(o.y>0))return null;
    const t=(.012-o.y)/d.y;
    if(t<0)return null;
    return pick(o.x+t*d.x,o.z+t*d.z);
  }

  function along({x,z},dir){
    if(!dir || (x<=bounds.left+radius+.012 && dir<0))return {x:0,z:0};
    if(!nearRoad(x,z))return {x:dir,z:0};
    const dz=dir*(road(x+.04)-road(x-.04))/.08 + (road(x)-z)*1.8;
    const len=Math.hypot(1,dz);
    return {x:dir/len,z:dz/len};
  }

  return {
    bounds,
    addCircle,
    addDynamicCircle,
    addBox,
    interiorClearance,
    clearance,
    isWalkable,
    heightAt,
    surfaceAt,
    pick,
    pickElevatedRay,
    pickRay,
    along,
    nearRoad,
  };
}
