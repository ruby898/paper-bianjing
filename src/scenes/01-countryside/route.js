import {cottages,hurdles,roller} from './yard.js';
import {CONFIG} from '../../paper/core/config.js';
import {yardProps,houses,plants,fences,bales,well,cattle,farmHut,stoneLog,walls,hedges} from './planting.js';
import {road,roadEnd,dryLand,waterClearance,bridgeX,span,deckRise,bounds,deck,lane,onBridge} from './terrain.js';
export {road,bank,bridgeX,span,deck,lane,track,bend,startX,stream,bridgeDip} from './terrain.js';

// Clearance is measured from the feet to static obstacles in the open diorama.
// A folded tree must still have the same footprint when a route is planned.
const cells=new Map();
const radius=CONFIG.player.radius;
const key=(x,z)=>Math.floor(x)*64+Math.floor(z);
function obstacle(x,z,extent,distance){
  const r=extent+.62;
  for(let i=Math.floor(x-r);i<=x+r;i++)for(let j=Math.floor(z-r);j<=z+r;j++){
    const k=key(i,j);
    if(!cells.has(k))cells.set(k,[]);
    cells.get(k).push(distance);
  }
}
function circle(x,z,r){
  obstacle(x,z,r,(u,v)=>Math.hypot(u-x,v-z)-r);
}
function box(x,z,w,h,angle=0){
  const c=Math.cos(angle),s=Math.sin(angle);
  obstacle(x,z,Math.hypot(w,h),(u,v)=>{
    const a=Math.abs((u-x)*c-(v-z)*s)-w;
    const b=Math.abs((u-x)*s+(v-z)*c)-h;
    return Math.max(a,b);
  });
}
for(const [x,z,angle,inn,size=1] of houses){
  if(!inn){
    const low=size<.9;
    box(x,z,(low?.86:.75)*size, (low?.67:.53)*size,angle);
    continue;
  }
  // The shade is overhead. Only the walls, feet of the posts and seats
  // take up ground, leaving a walkable gap between the two benches.
  box(x,z,.84,.46);
  box(x-.59,z+.765,.43,.305);
  for(const u of [-.022,1.122])circle(x+u,z+1.026,.024);
  for(const [u,v] of [[.42,.72],[.79,1.035]])box(x+u,z+v,.256,.069);
}
// Low thatch extends past the walls. A hat needs more room than a foot.
for(const [,x,z,yaw,w,h] of yardProps)box(x,z,w,h,yaw);
for(const [x,z,yaw,size] of [...cottages,farmHut])box(x,z,.93*size+.055,.71*size+.055,yaw);
for(const [x,z,yaw,w] of walls)box(x,z,w/2,.067,yaw);
for(const [x,z,yaw] of cattle)box(x,z,.24,.47,yaw);
box(stoneLog[0],stoneLog[1],.35,.18,stoneLog[2]);
for(const [x,z,yaw,len] of [...hurdles,...hedges])box(x,z,.5*len,.03,yaw);
circle(...roller,.472);
for(const [kind,x,z,scale] of plants){
  if(kind!=='flowers' && kind!=='reed')circle(x,z,(kind==='old_willow'?.26:.11)*scale);
}
for(const [x,z,n] of fences)box(x+.105*(n-1),z+.02,.1*n,.045);
for(const [x,z] of bales)box(x,z,.34,.15);
circle(...well,.27);
circle(well[0]-.54,well[1]+.07,.14);

function clearance(x,z){
  return Math.min(x-bounds.left,bounds.right-x,z-bounds.top,bounds.bottom-z,interiorClearance(x,z));
}

function interiorClearance(x,z){
  const dry=waterClearance(x,z);
  // The upper part of the deck is reserved for the panniers. At each
  // abutment the shared open ground takes over from the narrow crossing.
  const crossing=Math.min(span+2*radius-Math.abs(x-bridgeX),z-(lane(bridgeX)+.35),.707-z);
  let space=Math.max(dry,crossing);
  // Keep the clearance continuous at both bridge ends. A sudden jump
  // here can make the traveller step through the edge of the reserved lane.
  const offDeck=Math.max(Math.abs(x-bridgeX)-span,Math.abs(z-.18)-.54);
  space=Math.min(space,Math.max(offDeck,crossing));
  const nearby=cells.get(key(x,z));
  if(nearby)for(const dist of nearby)space=Math.min(space,dist(x,z));
  return space;
}
const nearRoad=(x,z)=>x<=roadEnd && Math.abs(z-road(x))<=.56;
const isWalkable=(x,z)=>clearance(x,z)>=radius;
export const path={
  bounds,clearance,interiorClearance,isWalkable,
  heightAt:(x,z)=>.012+(onBridge(x,z)?deck(x):0),
  surfaceAt:(x,z)=>onBridge(x,z)?'bridge':dryLand(x,z)<0?'water':nearRoad(x,z)?'path':'grass',
  // Test the raised deck before the paper. A shallow ray over the back
  // edge can land in water when intersected only with the ground plane.
  pickRay({origin:o,direction:d}){
    if(!(d.y<0) || !(o.y>0))return null;
    const ground=(.012-o.y)/d.y;
    if(ground<0)return null;
    const x=o.x+ground*d.x, z=o.z+ground*d.z;
    // Solve y = .012 + deck(x) going back from the paper toward the eye.
    const k=deckRise/(span*span), u=x-bridgeX;
    const a=k*d.x*d.x,b=-d.y-2*k*u*d.x,c=k*u*u-deckRise;
    const disc=b*b-4*a*c;
    if(disc>=0){
      const root=Math.sqrt(disc);
      const t=b>0?-2*c/(b+root):(-b+root)/(2*a);
      if(t>=0 && t<=ground && onBridge(x-t*d.x,z-t*d.z))
        return this.pick(x-t*d.x,z-t*d.z);
    }
    if(onBridge(x,z))return null;
    return this.pick(x,z);
  },
  pick(x,z){
    if(onBridge(x,z))z=Math.max(lane(bridgeX)+.49,Math.min(.55,z));
    return isWalkable(x,z)?{x,z}:null;
  },
  along({x,z},dir){
    if(!dir || x<=bounds.left+radius+.012 && dir<0 || x>=bounds.right-radius-.012 && dir>0)return {x:0,z:0};
    // A left/right stroll follows the ink on the main road. Away from it
    // use the screen-relative vector supplied by the keyboard controller.
    if(!nearRoad(x,z))return {x:dir,z:0};
    const dz=dir*(road(x+.03)-road(x-.03))/.06 + (road(x)+.22-z)*2.4;
    const len=Math.hypot(1,dz);
    return {x:dir/len,z:dz/len};
  },
  nearRoad,
};
