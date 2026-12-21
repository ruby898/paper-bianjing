import * as T from 'three';
import {scrollFrame} from './scroll-layout.js';

const {left,right}=scrollFrame;
const length=right-left;
// Leave room for the spindle and the nearer corners of the perspective
// projection. Only the first and last shots travel past the painted edge.
const margin=4;
const stops=[[1.2,right],[5.6,-35.4],[9.5,-70.4],[13,-92.2],
  [17.1,-132.2],[20.55,-157.2],[24.3,left]];
const travelSpan=.89;
const travelWidth=(right-stops[1][1])/travelSpan;
export const settledAt=26.55, panoramaAt=28.25, descentAt=32.5;
export const duration=descentAt+2.5;
export const mix=(a,b,p)=>a+(b-a)*p;
export function ease(time,start,end){
  const t=Math.min(1,Math.max(0,(time-start)/(end-start)));
  return t*t*(3-2*t);
}

// Use the film clock for the inscription as well, so blur and skip cannot
// leave an independent text animation running over the game.
export function panoramaTitleAt(time){
  const exit=ease(time,descentAt,descentAt+.86);
  if(time<=panoramaAt-1 || exit===1)return null;
  return {
    ink:ease(time,panoramaAt-1,panoramaAt+.3),
    credit:ease(time,panoramaAt-.14,panoramaAt+.56),
    seal:ease(time,panoramaAt+.38,panoramaAt+.72),
    exit,
  };
}

// Ink on the upper edge of the sheet. Use the same perspective as the
// scenery, including the changing field of view while the spindles part.
export const captionAnchors=[-10,-53.2,-81,-110,-149.8,-172.6];
const inkPoint=new T.Vector3();
export function captionX(index,camera){
  return inkPoint.set(captionAnchors[index],0,scrollFrame.top).project(camera).x;
}

// Follow the opening edge at reading scale. Ease through each seam without
// changing the camera target or stopping the paper between chapters.
function edgeAt(t,firstWidth){
  const split=ease(t,stops[0][0],stops[1][0]);
  if(split<1)return right-split*(travelSpan*mix(firstWidth,travelWidth,split)-margin);
  for(let i=2;i<stops.length;i++){
    const [end,x]=stops[i];
    if(t>end)continue;
    const [start,from]=stops[i-1];
    const u=(t-start)/(end-start);
    const last=i===stops.length-1;
    return mix(i===2?from+margin:from,last?x-margin:x,
      last?ease(u,0,1):mix(u,ease(u,0,1),.65));
  }
  return left-margin;
}

export function openingFrame(t,aspect){
  const split=ease(t,stops[0][0],stops[1][0]);
  const firstWidth=T.MathUtils.clamp(15*aspect,19,36);
  const back=ease(t,settledAt,panoramaAt);
  const landing=t-descentAt;
  const dive=ease(landing,0,2.32);
  const span=split*mix(travelSpan,.92,back);
  const fullMargin=length*.033;
  const width=mix(mix(firstWidth,travelWidth,split),(length+2*fullMargin)/.92,back);
  const west=mix(edgeAt(t,firstWidth),left-fullMargin,back);
  return {
    center:ease(t,0,1.15), untie:ease(t,.26,1.08), split, back, dive,
    width, span, x:west+width*span/2,
    depthOfField:landing>1.05,
    mist:ease(landing,.05,1.08)*(1-ease(landing,1.12,2.43)),
    arrive:ease(landing,1.6,2.43),
  };
}

const architecture=/house|inn|bridge|gate|wall|tower/;
const people=/drover|rear|convoy|guide|farmer|host|person|folk|porter|scholar|monk|donkey|horse|ox|man|woman|child|driver|walker|rider|cart|sedan|worker|boy|girl|merchant|carrier/;
export function riseAt(x,kind){
  // Invert the same travel curve once per fold anchor, using the narrowest
  // viewport so even a phone has uncovered the piece before its hinge moves.
  let lo=stops[0][0],hi=stops.at(-1)[0];
  for(let i=0;i<18;i++){
    const mid=(lo+hi)/2;
    if(edgeAt(mid,19)>x)lo=mid;
    else hi=mid;
  }
  return hi+.33+(architecture.test(kind)?0:people.test(kind) ? .36 : .18);
}

export function paperLift(time,start){
  const age=time-start;
  return ease(age,0,.88)+.024*ease(age,.52,.88)*(1-ease(age,.88,1.06));
}

// Keep the camera's optical axis on the exposed part of the page. During
// descent interpolate projected scale logarithmically, not eye coordinates.
export function aim(camera,home,focus,{width,x,back,dive,split}){
  const d=home.position.distanceTo(focus);
  const homeWidth=2*d*home.aspect*Math.tan(home.fov*Math.PI/360);
  const span=width*Math.pow(homeWidth/width,dive);
  const distance=Math.max(d,span*Math.max(1/camera.aspect,.9)*(1-dive)+d*dive);
  const center=new T.Vector3(x,0,0);
  if(dive>0){
    const target=home.getWorldDirection(new T.Vector3()).multiplyScalar(d).add(home.position);
    const pan=Math.abs(width-homeWidth)<1e-6?dive:(width-span)/(width-homeWidth);
    center.x=mix((scrollFrame.left+scrollFrame.right)/2,target.x,pan);
    center.y=target.y*dive;
    center.z=target.z*dive;
  }
  camera.rotation.set(-T.MathUtils.degToRad(mix(mix(44,55,split),69,back)),0,0);
  camera.quaternion.slerp(home.quaternion,dive);
  camera.position.set(0,0,distance).applyQuaternion(camera.quaternion).add(center);
  camera.far=Math.max(home.far,distance+40);
  camera.fov=T.MathUtils.radToDeg(2*Math.atan(span/(2*distance*camera.aspect)));
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
}
