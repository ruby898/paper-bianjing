import * as T from 'three';
import {createViews} from './paper/camera/views.js';
import {CONFIG} from './paper/core/config.js';

// Keep both ends of the bridge and the waiting convoy in the opening shot.
// Apply the extra width only to the longer lenses so V still gives a close-up.
export function framing(aspect,pose,zoom){
  const base=pose?.distance??CONFIG.camera.distance;
  const wide=T.MathUtils.smoothstep(base,9,CONFIG.camera.distance);
  const fit=T.MathUtils.clamp(1.52/aspect,1,1.68);
  const distance=base*zoom*T.MathUtils.lerp(1,fit,wide);
  const leftBias=T.MathUtils.smoothstep(aspect,1.5,1.78);
  const screenRight=T.MathUtils.lerp(-.57,CONFIG.camera.screenRight,leftBias)*wide;
  const screenUp=(pose?.screenUp??CONFIG.camera.screenUp)+.86*T.MathUtils.smoothstep(aspect,1.23,1.52)*wide;
  return {distance,screenRight,screenUp};
}

// Allow a little more than half the visible road on either side. The
// opening and closing distances move together and never depend on heading.
export function revealMargin(aspect,zoom=1){
  const {distance}=framing(aspect,null,1);
  const halfWidth=distance*aspect*Math.tan(CONFIG.camera.fov*Math.PI/360);
  const base=T.MathUtils.clamp(halfWidth+1.68-5.4,0,2.2);
  return zoom>1 ? base+halfWidth*(zoom-1)*1.25 : base;
}

// Critically damped angle offset. Keep angular velocity across direction
// changes so a quick reversal never snaps the view to the other shoulder.
function easedAngle(){
  let value=0, rate=0;
  return (target,dt,reduced)=>{
    if(reduced){value=rate=0;return 0}
    const omega=4, decay=Math.exp(-omega*dt);
    const delta=value-target, step=(rate+omega*delta)*dt;
    rate=(rate-omega*step)*decay;
    value=target+(delta+step)*decay;
    return value;
  };
}

// At an oblique angle the far corners can see well past the centre
// of the viewport. Bound the actual four intersections with the page.
function pageFrame(camera,paper){
  const ray=new T.Vector3(),eye=new T.Vector3(),point=new T.Vector3();
  const clamp=T.MathUtils.clamp;
  return (focus,feet)=>{
    const {left,right,top,bottom,trim}=paper;
    // Near the trim a diagonal view cuts off the traveller before the
    // feet reach the edge. Ease the actual view (including sight assist)
    // towards the page axes and leave room above the hat.
    const side=Math.min(feet.x-left,right-feet.x);
    const rim=1-T.MathUtils.smoothstep(Math.min(side,feet.z-top,bottom-feet.z),.55,3);
    if(rim>0){
      const distance=eye.subVectors(camera.position,focus).length();
      const yaw=Math.atan2(eye.x,eye.z)*(1-rim);
      const pitch=Math.asin(eye.y/distance);
      const angle=T.MathUtils.lerp(pitch,T.MathUtils.degToRad(60),rim);
      camera.position.setFromSphericalCoords(distance,Math.PI/2-angle,yaw).add(focus);
      camera.lookAt(focus);
      camera.updateMatrixWorld();
    }
    // Lengthen the lens gradually near a boundary. This keeps the visible
    // scale at the target while reducing the flare of the far two corners.
    const tilt=camera.matrixWorld.elements[9];
    const tangent=Math.tan(camera.fov*Math.PI/360);
    const distance=focus.distanceTo(camera.position);
    const half=distance*tangent;
    const far=half/(tilt-Math.sqrt(1-tilt*tilt)*tangent);
    const roomX=Math.min(feet.x-left,right-feet.x)/(half*camera.aspect+far*Math.abs(camera.matrixWorld.elements[8]));
    const roomZ=Math.min(feet.z-top,bottom-feet.z)/far;
    const edge=1-T.MathUtils.smoothstep(Math.min(roomX,roomZ),.48,1.05);
    if(edge>0 || rim>0){
      // Leave enough depth behind the focus for the far corners.
      const length=Math.max(1,Math.min(1+edge*1.9+rim*2.4,camera.far*.8/distance));
      camera.position.sub(focus).multiplyScalar(length).add(focus);
      camera.fov=T.MathUtils.radToDeg(2*Math.atan(tangent/length));
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
    }
    eye.copy(camera.position);
    let x0=Infinity,x1=-Infinity,z0=Infinity,z1=-Infinity;
    for(let x=-1;x<=1;x+=2)for(let y=-1;y<=1;y+=2){
      ray.set(x,y,0).unproject(camera).sub(eye);
      ray.multiplyScalar(-eye.y/ray.y);
      x0=Math.min(x0,ray.x);x1=Math.max(x1,ray.x);
      z0=Math.min(z0,ray.z);z1=Math.max(z1,ray.z);
    }
    const fit=Math.min(1,(right-left+trim*2)/(x1-x0),(bottom-top+trim*2)/(z1-z0));
    function place(s){
      camera.position.set(
        clamp(feet.x+(eye.x-feet.x)*s,left-trim-x0*s,right+trim-x1*s),
        eye.y*s,
        clamp(feet.z+(eye.z-feet.z)*s,top-trim-z0*s,bottom+trim-z1*s)
      );
      camera.updateMatrixWorld();
    }
    function visible(){
      for(const h of [0,CONFIG.TRAVELLER_HEIGHT]){
        point.copy(feet);
        point.y+=h;
        point.project(camera);
        if(Math.abs(point.x)>.84+.08*rim || Math.abs(point.y)>.88+.07*rim)return false;
      }
      return true;
    }
    place(fit);
    if(visible())return;
    // When both the frame and a corner constrain the view, use the
    // longest distance that still shows the traveller from hat to feet.
    let lo=.08*fit,hi=fit;
    for(let i=0;i<12;i++){
      const s=(lo+hi)/2;
      place(s);
      if(visible())lo=s;else hi=s;
    }
    place(lo);
  };
}

// Keep overview pan and zoom separate from the five follow-camera poses.
export function scrollCamera(canvas,follow,controls,audio,reduced,pitchDip,paper,localDip=()=>0,onOverviewPick=null){
  const {camera}=follow;
  const keepInside=pageFrame(camera,paper);
  const turn=easedAngle(), lower=easedAngle();
  let walkingTime=0;
  let lastLeft=paper.left;
  const center=new T.Vector3((paper.left+paper.right)/2,0,0);
  let overview=false, drag=null, dragStart=null, dragged=false, zoom=1, target=1, mapZoom=1, pose=null;
  const events=new AbortController();
  const {signal}=events;
  function releaseDrag(e){
    if(!drag || (e?.pointerId!=null && e.pointerId!==drag.pointerId))return;
    const id=drag.pointerId;
    drag=null;
    dragStart=null;
    dragged=false;
    if(canvas.hasPointerCapture?.(id))canvas.releasePointerCapture(id);
  }
  const views=createViews({follow:{setPose(value){pose=value}}});
  function scale(factor){
    if(overview){
      const baseSpan=span(1);
      const minZoom=Math.min(1,14/Math.max(1,baseSpan));
      mapZoom=T.MathUtils.clamp(mapZoom*factor,minZoom,1);
    }
    else {
      const maxZoom=2.45/T.MathUtils.clamp(1.52/camera.aspect,1,1.68);
      target=T.MathUtils.clamp(target*factor,.72,maxZoom);
      follow.reconsider();
    }
  }
  canvas.addEventListener('wheel',event=>{
    if(event.metaKey)return;
    event.preventDefault();
    if(overview){
      if(event.ctrlKey){
        // Trackpad pinch-to-zoom (gentle curve, clamped so both riverbanks remain visible).
        scale(Math.exp(T.MathUtils.clamp(event.deltaY*.0045,-.16,.16)));
        return;
      }
      if(Math.abs(event.deltaX)>Math.abs(event.deltaY)*.45 && Math.abs(event.deltaX)>0 && canvas.clientHeight){
        // Two-finger horizontal trackpad swipe pans the zoomed overview scroll left/right.
        const unit=span()/canvas.clientHeight;
        center.x+=event.deltaX*unit;
        center.z+=event.deltaY*unit;
        return;
      }
    }
    scale(Math.exp(T.MathUtils.clamp(event.deltaY*.0015,-.23,.23)));
  },{passive:false,signal});
  window.addEventListener('keydown',event=>{
    if(event.metaKey||event.ctrlKey||event.altKey)return;
    if(event.code==='Tab')event.preventDefault();
    if(event.repeat && !['Equal','Minus'].includes(event.code))return;
    switch(event.code){
      case 'Escape': if(!overview)return;
      // fall through
      case 'Tab':
        overview=!overview;
        controls.resetInput();
        releaseDrag();
        break;
      case 'KeyV': if(!overview){views.next();follow.reconsider()}break;
      case 'KeyM': audio.setMuted(!audio.muted);break;
      case 'Equal': case 'NumpadAdd': scale(.88);break;
      case 'Minus': case 'NumpadSubtract': scale(1/.88);break;
      case 'Digit0':
        if(overview){center.set((paper.left+paper.right)/2,0,0);mapZoom=1}
        else {target=1;views.set(0);follow.reconsider()}
        break;
    }
  },{signal});
  canvas.addEventListener('pointerdown',event=>{
    if(!overview)return;
    event.stopImmediatePropagation();
    if(drag || event.button!==0)return;
    canvas.setPointerCapture?.(event.pointerId);
    drag=event;
    dragStart={x:event.clientX,y:event.clientY};
    dragged=false;
  },{capture:true,signal});
  canvas.addEventListener('pointermove',event=>{
    if(!drag||drag.pointerId!==event.pointerId||!canvas.clientHeight)return;
    if(dragStart && Math.hypot(event.clientX-dragStart.x,event.clientY-dragStart.y)>6)dragged=true;
    if(!dragged)return;
    const unit=span()/canvas.clientHeight;
    center.x+=(drag.clientX-event.clientX)*unit;
    center.z+=(drag.clientY-event.clientY)*unit;
    drag=event;
  },{signal});
  canvas.addEventListener('pointerup',event=>{
    if(!drag||drag.pointerId!==event.pointerId)return;
    const wasTap=overview && !dragged;
    releaseDrag(event);
    if(wasTap && onOverviewPick)onOverviewPick(event);
  },{signal});
  for(const type of ['pointercancel','lostpointercapture'])
    canvas.addEventListener(type,releaseDrag,{signal});
  window.addEventListener('blur',releaseDrag,{signal});
  globalThis.document?.addEventListener('visibilitychange',()=>{
    if(document.hidden)releaseDrag();
  },{signal});
  function span(z=mapZoom){
    // Keep both near corners on the page despite the perspective tilt.
    const height=paper.bottom-paper.top+2*paper.trim;
    const width=paper.right-paper.left+2*paper.trim;
    return Math.max(height*.97,width/camera.aspect+height*.1,width/(camera.aspect*(1-.342*height/160)))*z;
  }
  function update(dt,player){
    if(paper.left!==lastLeft){
      lastLeft=paper.left;
      if(mapZoom>=.99)center.x=(paper.left+paper.right)/2;
    }
    if(overview){
      const west=paper.left,east=paper.right,middle=(west+east)/2;
      const dist=Math.min(80,span()/(2*Math.tan(16*Math.PI/180)));
      const tangent=span()/(2*dist);
      // In a narrow split view keep the top ray below the horizon.
      const tilt=Math.min(.342,.45/tangent);
      const up=Math.sqrt(1-tilt*tilt);
      const far=span()*.5/(up-tilt*tangent);
      const near=span()*.5/(up+tilt*tangent);
      const halfWidth=up*far*camera.aspect;
      const roomX=Math.max(0,(east-west)/2+paper.trim-halfWidth);
      center.x=T.MathUtils.clamp(center.x,middle-roomX,middle+roomX);
      const north=paper.top-paper.trim,south=paper.bottom+paper.trim;
      // The nearer margin is magnified. Balance both projected edges
      // when the whole page fits, otherwise constrain panning to the trim.
      const offset=(Math.hypot(dist,tilt*(south-north))-dist)/(tilt*2);
      center.z=far+near>=south-north
        ? T.MathUtils.clamp(offset,south-near,north+far)
        : T.MathUtils.clamp(center.z,north+far,south-near);
      camera.fov=T.MathUtils.radToDeg(2*Math.atan(span()/(2*dist)));
      camera.position.set(0,up*dist,tilt*dist).add(center);
      camera.lookAt(center);
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
      return;
    }
    views.update(reduced.matches?1:dt);
    zoom=reduced.matches?target:T.MathUtils.damp(zoom,target,10,dt);
    // Only the journey view anticipates travel. Compose with the base pose
    // before the upstream sight assist, without modifying the V presets.
    const vx=player.velocity.x;
    // Ignore short taps. Let the existing follow window do most of the work.
    walkingTime=views.index===0 && !reduced.matches && Math.abs(vx)>.12 ? walkingTime+dt : 0;
    const moving=T.MathUtils.smoothstep(walkingTime,.15,.45)*T.MathUtils.smoothstep(Math.abs(vx),.12,.84);
    const yaw=turn(-Math.sign(vx)*1.5*moving,dt,reduced.matches);
    const {x,z}=player.position;
    const dip=lower(pitchDip(x,z)*moving+(views.index===0?localDip(x,z):0),dt,reduced.matches);
    const pitch=(pose?.pitchDeg??CONFIG.camera.pitchDeg)-dip;
    // A low manual angle can project the hat past the top edge even
    // with both feet on the page. Lift only within the last few rows.
    const lift=1-T.MathUtils.smoothstep(player.position.z-paper.top,2.5,5.25);
    follow.setPose({
      ...pose,...framing(camera.aspect,pose,zoom),
      yawDeg:(pose?.yawDeg??CONFIG.camera.yawDeg)+yaw,
      pitchDeg:pitch+Math.max(0,39-pitch)*lift,
      driftAmp:reduced.matches?0:CONFIG.camera.driftAmp,
    });
    follow.update(dt,player);
    keepInside(follow.target,player.position);
  }
  function closeOverview(nextZoom){
    if(!overview)return;
    overview=false;
    if(nextZoom!==undefined){
      const maxZoom=2.45/T.MathUtils.clamp(1.52/camera.aspect,1,1.68);
      zoom=target=T.MathUtils.clamp(nextZoom,.72,maxZoom);
    }
    controls.resetInput();
    releaseDrag();
  }
  return {update,closeOverview,dispose(){releaseDrag();events.abort()},get overview(){return overview},get zoom(){return zoom},get focus(){return overview?center:follow.focusPoint}};
}
