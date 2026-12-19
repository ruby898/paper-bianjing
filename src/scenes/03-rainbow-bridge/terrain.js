import {CONFIG} from '../../paper/core/config.js';
import {WHARF_LEFT,road as wharfRoad,northBank as wharfNorthBank,southBank as wharfSouthBank,wharfPaper} from '../02-wharf/terrain.js';

export const BRIDGE_SEAM_X=WHARF_LEFT; // -70.4
export const BRIDGE_LEFT=-92.2;
export const bridgePaper={
  left:BRIDGE_LEFT,
  right:BRIDGE_SEAM_X,
  top:wharfPaper.top,
  bottom:wharfPaper.bottom,
  trim:wharfPaper.trim,
};

function ramp(t){
  const k=Math.min(1,Math.max(0,t));
  return k*k*(3-2*k);
}

// ---- Rainbow Bridge Diagonal Arch Coordinate Contract (A-grade landmark) -----------------------
// Spans diagonally from Northeast (North Abutment) to Southwest (South Abutment),
// matching the exact NE -> SW diagonal sweep in 03-00-overview.png.
export const BRIDGE_CENTER={x:-81.95,z:.525};
const _ax=-5.7, _az=7.15;
const _alen=Math.hypot(_ax,_az); // ~9.144
export const BRIDGE_U={x:_ax/_alen,z:_az/_alen}; // +U = North -> South along bridge centerline
export const BRIDGE_V={x:_az/_alen,z:-_ax/_alen}; // +V = East/Southeast (facing approaching crisis barge)
export const BRIDGE_YAW=Math.atan2(BRIDGE_U.x,BRIDGE_U.z); // Three.js Y-rotation aligning local +Z with +U
export const BRIDGE_HALF_LEN=6.2;   // u in [-6.2, +6.2] (total 12.4u including approach ramps)
export const BRIDGE_ARCH_SPAN=4.6;  // water arch span u in [-4.6, +4.6]
export const BRIDGE_HALF_W=1.45;    // structural deck half-width (total 2.9u)
export const BRIDGE_WALK_W=1.18;    // walkable clearance inside railings
export const BRIDGE_PEAK_Y=2.05;    // arch crest height above water (y=0)

export function worldToBridge(x,z){
  const dx=x-BRIDGE_CENTER.x, dz=z-BRIDGE_CENTER.z;
  return {
    u:dx*BRIDGE_U.x+dz*BRIDGE_U.z,
    v:dx*BRIDGE_V.x+dz*BRIDGE_V.z,
  };
}

export function bridgeToWorld(u,v){
  return {
    x:BRIDGE_CENTER.x+u*BRIDGE_U.x+v*BRIDGE_V.x,
    z:BRIDGE_CENTER.z+u*BRIDGE_U.z+v*BRIDGE_V.z,
  };
}

export const CRISIS_BARGE_CENTER=bridgeToWorld(-1.55,2.65);

export function bridgeDeckY(u){
  const a=Math.abs(u);
  if(a>=BRIDGE_HALF_LEN)return .012;
  const t=a/BRIDGE_HALF_LEN;
  return .012+(BRIDGE_PEAK_Y-.012)*(.5+.5*Math.cos(Math.PI*t));
}

export function onBridgeDeck(x,z,margin=0){
  const {u,v}=worldToBridge(x,z);
  return Math.abs(u)<=BRIDGE_HALF_LEN+margin && Math.abs(v)<=BRIDGE_WALK_W+margin;
}

// ---- Bian River Banks across Chapter 03 (seamless with 02-wharf at BRIDGE_SEAM_X = -70.4) ------
const seamNorthZ=wharfNorthBank(BRIDGE_SEAM_X);
const seamSouthZ=wharfSouthBank(BRIDGE_SEAM_X);

const northPts=[
  [BRIDGE_SEAM_X,seamNorthZ], // seamlessly continues cove from 02-wharf (-4.15)
  [-72.2,-4.65], // deepest part of northern cove right past lead tracker
  [-75,-3.85],
  [-79.1,-3.08], // north bridge abutment & stone revetment
  [-83.8,-2.82],
  [-88.6,-2.76],
  [BRIDGE_LEFT,-3.05],
];

// North-bank corridor faces the river through the open arch.
export const NORTH_CORRIDOR={x:-83.35,z:northBank(-83.35)-.15,yaw:.018,baseHeight:.36};

const southPts=[
  [BRIDGE_SEAM_X,seamSouthZ],
  [-75,5.80],  // south-bank open tavern & shouting skiff
  [-80,4.95],  // south-east bridgefoot tea shed
  [-84.8,4.12],  // south bridge abutment
  [-88.8,3.92],  // southwest market riverside
  [BRIDGE_LEFT,4.35],
];

function sampleCurve(pts,x){
  if(x>=pts[0][0])return pts[0][1];
  if(x<=pts.at(-1)[0])return pts.at(-1)[1];
  let i=1;
  while(i<pts.length-1 && x<pts[i][0])i++;
  const a=pts[i-1], b=pts[i];
  const t=(x-a[0])/(b[0]-a[0]);
  const w=.55*t+.45*ramp(t);
  return a[1]+(b[1]-a[1])*w+.03*Math.sin(x*2.0);
}

export function northBank(x){return sampleCurve(northPts,x);}
export function southBank(x){return sampleCurve(southPts,x);}

export function dryLand(x,z){
  const dNorth=northBank(x)-z;
  const dSouth=z-southBank(x);
  return Math.max(dNorth,dSouth);
}

// Main road curve (east towpath -> north bridgehead -> diagonal bridge -> southwest market plaza)
const seamRoadZ=wharfRoad(BRIDGE_SEAM_X);
const northEntry=bridgeToWorld(-BRIDGE_HALF_LEN,0); // (~-78.08, -4.32)
const southExit=bridgeToWorld(BRIDGE_HALF_LEN,0);   // (~-85.82, +5.37)

export function road(x){
  if(x>=northEntry.x){
    const t=ramp((BRIDGE_SEAM_X-x)/(BRIDGE_SEAM_X-northEntry.x));
    const coveBypass=-.75*Math.sin(t*Math.PI);
    return seamRoadZ*(1-t)+northEntry.z*t+coveBypass;
  }
  if(x>=southExit.x){
    const t=(northEntry.x-x)/(northEntry.x-southExit.x);
    return northEntry.z*(1-t)+southExit.z*t;
  }
  const t=ramp((southExit.x-x)/(southExit.x-BRIDGE_LEFT));
  return southExit.z*(1-t)+5.95*t+.28*Math.sin(t*Math.PI);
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

const northEdge=bankContour(BRIDGE_LEFT,BRIDGE_SEAM_X,420,northBank);
const southEdge=bankContour(BRIDGE_LEFT,BRIDGE_SEAM_X,420,southBank);

export function waterClearance(x,z){
  const {u,v}=worldToBridge(x,z);
  if(Math.abs(u)<=BRIDGE_HALF_LEN+.15){
    const railSpace=BRIDGE_WALK_W-Math.abs(v);
    if(railSpace>-0.05){
      // On the Rainbow Bridge deck: railings bound the walkway, overriding the river underneath.
      if(Math.abs(u)<=BRIDGE_HALF_LEN-.15)return Math.min(probe,railSpace);
      // At the land transition ramps, blend smoothly with dry land.
      return Math.max(Math.min(probe,railSpace),dryLand(x,z)>0?Math.min(probe,northEdge(x,z),southEdge(x,z)):railSpace);
    }
  }
  const d=dryLand(x,z);
  if(d<=0)return d;
  if(d>1.2)return probe;
  return Math.min(probe,northEdge(x,z),southEdge(x,z));
}

export const bounds = {left:bridgePaper.left, right:bridgePaper.right, top:bridgePaper.top, bottom:bridgePaper.bottom};

export function createBridgePath(){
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

  addBox(NORTH_CORRIDOR.x,NORTH_CORRIDOR.z,1.30,.425,NORTH_CORRIDOR.yaw);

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

  function heightAt(x,z){
    const {u,v}=worldToBridge(x,z);
    if(Math.abs(u)<=BRIDGE_HALF_LEN && Math.abs(v)<=BRIDGE_HALF_W){
      return bridgeDeckY(u);
    }
    return .012;
  }

  function nearRoad(x,z){
    if(onBridgeDeck(x,z,.2))return true;
    return x<=BRIDGE_SEAM_X+.5 && x>=BRIDGE_LEFT && Math.abs(z-road(x))<=.75;
  }

  function surfaceAt(x,z){
    if(onBridgeDeck(x,z,0))return 'bridge';
    if(dryLand(x,z)<0)return 'water';
    return nearRoad(x,z)?'path':'grass';
  }

  function pick(x,z){
    return isWalkable(x,z)?{x,z}:null;
  }

  // Ray-march the raised arched bridge deck so clicking anywhere on the arch picks accurately.
  function pickElevatedRay({origin:o,direction:d}){
    if(!(d.y<0) || !(o.y>0))return null;
    const tMax=(.012-o.y)/d.y;
    const tMin=Math.max(0,(BRIDGE_PEAK_Y+.8-o.y)/d.y);
    if(tMax<=tMin)return null;
    const steps=64;
    let prevDiff=1;
    for(let i=0;i<=steps;i++){
      const t=tMin+(tMax-tMin)*(i/steps);
      const px=o.x+t*d.x, py=o.y+t*d.y, pz=o.z+t*d.z;
      const {u,v}=worldToBridge(px,pz);
      if(Math.abs(u)<=BRIDGE_HALF_LEN+.15 && Math.abs(v)<=BRIDGE_HALF_W+.12){
        const deckY=bridgeDeckY(u);
        const diff=py-deckY;
        if(diff<=0 && prevDiff>=0){
          const cu=Math.max(-BRIDGE_HALF_LEN+.15,Math.min(BRIDGE_HALF_LEN-.15,u));
          const cv=Math.max(-BRIDGE_WALK_W+.25,Math.min(BRIDGE_WALK_W-.25,v));
          const cand=bridgeToWorld(cu,cv);
          if(isWalkable(cand.x,cand.z))return cand;
          // If clicked directly on a stall/sedan/rider, snap to the nearest walkable spot at this bridge station.
          for(const dv of [.18,-.18,.36,-.36,.54,-.54,0]){
            const nv=Math.max(-BRIDGE_WALK_W+.25,Math.min(BRIDGE_WALK_W-.25,dv===0?0:cv+dv));
            const alt=bridgeToWorld(cu,nv);
            if(isWalkable(alt.x,alt.z))return alt;
          }
        }
        prevDiff=diff;
      }else{
        prevDiff=1;
      }
    }
    return null;
  }

  function pickRay(ray){
    const archHit=pickElevatedRay(ray);
    if(archHit)return archHit;
    const {origin:o,direction:d}=ray;
    if(!(d.y<0) || !(o.y>0))return null;
    const t=(.012-o.y)/d.y;
    if(t<0)return null;
    return pick(o.x+t*d.x,o.z+t*d.z);
  }

  function along({x,z},dir){
    if(!dir || (x<=bounds.left+radius+.012 && dir<0))return {x:0,z:0};
    const {u,v}=worldToBridge(x,z);
    if(Math.abs(u)<=BRIDGE_HALF_LEN+.4 && Math.abs(v)<=BRIDGE_WALK_W+.25){
      // Follow the diagonal bridge centerline (+U when heading west dir<0, -U when heading east dir>0).
      const step=-dir;
      const tx=step*BRIDGE_U.x-v*BRIDGE_V.x*.9;
      const tz=step*BRIDGE_U.z-v*BRIDGE_V.z*.9;
      const len=Math.hypot(tx,tz)||1;
      return {x:tx/len,z:tz/len};
    }
    if(!nearRoad(x,z))return {x:dir,z:0};
    const dz=dir*(road(x+.04)-road(x-.04))/.08 + (road(x)-z)*2.0;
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
