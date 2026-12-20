// A gesture has an approach, a hold and a release. Keeping rests in the
// cycle leaves neighbours time to answer. The same clocks drive the gallery.
import {MathUtils} from 'three';

export function beat(t,period,start,duration){
  const u=MathUtils.euclideanModulo(t-start,period)/duration;
  return MathUtils.smoothstep(u,0,.32)*(1-MathUtils.smoothstep(u,.53,1));
}

export function storyCue(t){
  return beat(t,9,0,1.7)*.56+beat(t,9,2.15,1.15)*.32+beat(t,9,4.12,1.75);
}

// A smooth half-turn around each reversal, while both feet come to rest.
// Keep the old path and period. Phase follows cumulative distance even on
// the return trip, so slowing down shortens the swing without walking in place.
export function turnAt(angle,rate){
  const range=Math.min(.56,Math.max(.045,rate*.47));
  return MathUtils.smoothstep(Math.sin(angle),-range,range);
}
export function distanceAt(angle,length){
  const trip=Math.floor(angle/Math.PI);
  return length*(trip+.5-.5*Math.cos(angle-trip*Math.PI));
}

// Stop short of the reader only when moving toward them. The original
// collision circle remains under the actor, and the route never leaves land.
export function yieldToReader(pos,reader,dx,dz,radius){
  if(!reader)return 1;
  const x=reader.x-pos.x,z=reader.z-pos.z;
  if(x*dx+z*dz<=0)return 1;
  const stop=radius+.17;
  return MathUtils.smoothstep(x*x+z*z,stop*stop,(stop+.23)**2);
}

// The wharf peddler faces -X. The baskets hang under their own pivots,
// counter-rotating against the bamboo as each foot lands.
export function rockLoad(pole,arm,step,pace){
  pole.rotation.z=.056*Math.cos(step*2)*pace;
  arm.rotation.z=pole.rotation.z;
  for(const load of pole.children)load.rotation.z=.108*Math.sin(step-.59)*pace-pole.rotation.z;
}
