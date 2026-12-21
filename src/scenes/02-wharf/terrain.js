import {CONFIG} from '../../paper/core/config.js';
import {road as eastRoad, paper as eastPaper} from '../01-countryside/terrain.js';

export const SEAM_X=eastPaper.left; // -35.4
export const WHARF_LEFT=-70.4;
export const wharfPaper={left:WHARF_LEFT,right:SEAM_X,top:eastPaper.top,bottom:eastPaper.bottom,trim:eastPaper.trim};

function ramp(t){
  const k=Math.min(1,Math.max(0,t));
  return k*k*(3-2*k);
}

// The through street runs between the inland shops and the backs of the
// waterside buildings. Only west of the landing does it join the towpath.
const street=[
  [SEAM_X,eastRoad(SEAM_X)],[-36.35,1.98],[-38.45,.28],[-40.6,-1.12],
  [-42.65,-1.96],[-45.45,-2.52],[-48.65,-2.97],[-51.7,-2.59],
  [-54.75,-2.44],[-57.65,-.99],[-59.85,-1.68],[-62.2,-3.19],
  [-64.3,-3.35],[-66.6,-4.13],[-68.6,-4.73],[WHARF_LEFT,-5.34],
];
export function road(x){return sampleCurve(street,x);}

// The willow landing starts at the paper edge. The water mask, ripples
// and walking clearance all start at this same point.
export const riverMouthX=SEAM_X-.08;
const northPts=[
  [riverMouthX,9.85],[-35.94,7.33],[-36.92,5.51],[-38.65,4.23],[-40.5,3.4],[-43.8,2.15],[-48.0,1.45],
  [-53.5,.55],[-59.2,-.45],[-64.2,-1.55],[-67.5,-2.65],[-70.4,-4.15],
];

// South bank emerges only in the western corner (02-04) ahead of the Rainbow Bridge.
const southPts=[
  [-58.5,9.95],[-62.5,8.65],[-66.5,7.35],[-70.4,6.55],
];

function sampleCurve(pts,x){
  if(x>=pts[0][0])return pts[0][1];
  if(x<=pts.at(-1)[0])return pts.at(-1)[1];
  let i=1;
  while(i<pts.length-1 && x<pts[i][0])i++;
  const a=pts[i-1],b=pts[i];
  const t=(x-a[0])/(b[0]-a[0]);
  const w=.55*t+.45*ramp(t);
  return a[1]+(b[1]-a[1])*w+.04*Math.sin(Math.PI*t)*Math.sin(x*2.1);
}

export function northBank(x){
  return sampleCurve(northPts,x);
}

export function southBank(x){
  return sampleCurve(southPts,x);
}

// Positive on walkable land, negative in the Bian River.
export function dryLand(x,z){
  if(x>=northPts[0][0])return 2;
  const nb=northBank(x);
  const dNorth=nb-z; // positive north of the river (z < nb)
  if(x>southPts[0][0])return dNorth;
  const sb=southBank(x);
  const dSouth=z-sb; // positive south of the river (z > sb)
  return Math.max(dNorth,dSouth);
}

// Accurate Euclidean distance to the sloping north & south banks within the probe radius.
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

const northEdge=bankContour(WHARF_LEFT,northPts[0][0],640,northBank);
const southEdge=bankContour(WHARF_LEFT,southPts[0][0],240,southBank);

export function waterClearance(x,z){
  const d=dryLand(x,z);
  if(d<=0)return d;
  if(d>1.2)return probe;
  return Math.min(probe,northEdge(x,z),southEdge(x,z));
}

export const bounds = {left:wharfPaper.left, right:wharfPaper.right, top:wharfPaper.top, bottom:wharfPaper.bottom};

export function createWharfPath(){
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
    const c=Math.cos(angle),s=Math.sin(angle);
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

  const nearRoad=(x,z)=>x<=SEAM_X+.5 && x>=WHARF_LEFT && Math.abs(z-road(x))<=.68;
  const isWalkable=(x,z)=>clearance(x,z)>=radius;

  return {
    bounds,
    addCircle,
    addDynamicCircle,
    addBox,
    interiorClearance,
    clearance,
    isWalkable,
    heightAt:()=>.012,
    surfaceAt:(x,z)=>dryLand(x,z)<0?'water':nearRoad(x,z)?'path':'grass',
    pick(x,z){
      return isWalkable(x,z)?{x,z}:null;
    },
    pickRay({origin:o,direction:d}){
      if(!(d.y<0) || !(o.y>0))return null;
      const t=(.012-o.y)/d.y;
      if(t<0)return null;
      return this.pick(o.x+t*d.x,o.z+t*d.z);
    },
    along({x,z},dir){
      if(!dir || (x<=bounds.left+radius+.012 && dir<0))return {x:0,z:0};
      if(!nearRoad(x,z))return {x:dir,z:0};
      const dz=dir*(road(x+.03)-road(x-.03))/.06 + (road(x)-z)*2.2;
      const len=Math.hypot(1,dz);
      return {x:dir/len,z:dz/len};
    },
    nearRoad,
  };
}
