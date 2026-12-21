import * as T from 'three';
import {createViews,VIEWS} from './paper/camera/views.js';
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

// Start raising the destination view at the key press, before the lens
// completes its glide. The actual frustum also protects oblique corners.
export function revealMargin(aspect,zoom=1,pose=null){
  const {distance}=framing(aspect,pose,zoom);
  const halfWidth=distance*aspect*Math.tan((pose?.fov??CONFIG.camera.fov)*Math.PI/360);
  return Math.max(0,halfWidth+1.68-5.4);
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

// Pan parallel to the image plane. This keeps the traveller at the same
// optical depth, so approaching the trim never changes the selected scale.
function pageFrame(camera,paper){
  const ray=new T.Vector3(),eye=new T.Vector3(),point=new T.Vector3();
  const corners=Array.from({length:4},()=>new T.Vector3());
  const clamp=T.MathUtils.clamp;
  const pan=(low,high)=>low>high ? (low+high)/2 : clamp(0,low,high);
  return (focus,feet,gate=0)=>{
    const {left,right,top,bottom}=paper;
    const side=Math.min(feet.x-left,right-feet.x);
    const edge=Math.min(side,feet.z-top,bottom-feet.z);
    const distance=eye.subVectors(camera.position,focus).length();
    const tanY=Math.tan(camera.fov*Math.PI/360),tanX=tanY*camera.aspect;
    // A long view can span the full depth of the scroll. See it more
    // nearly from above at the rim rather than cropping the far corners.
    const wide=T.MathUtils.smoothstep(distance*Math.max(tanY,tanX/1.8),4,10);
    const pitch=Math.asin(eye.y/distance);
    const farReach=distance*tanY/Math.max(.01,Math.sin(pitch)-Math.cos(pitch)*tanY);
    const oblique=T.MathUtils.smoothstep(farReach,bottom-top-6,bottom-top+9);
    const rim=Math.max(oblique*(1-gate),1-T.MathUtils.smoothstep(edge,.55,3+wide*4));
    if(rim>0){
      // Face the sheet squarely at its corners, keeping the chosen distance.
      const yaw=Math.atan2(eye.x,eye.z)*(1-rim);
      const angle=T.MathUtils.lerp(pitch,T.MathUtils.degToRad(60+wide*18),rim);
      camera.position.setFromSphericalCoords(distance,Math.PI/2-angle,yaw).add(focus);
      camera.lookAt(focus);
      camera.updateMatrixWorld();
    }

    const padX=clamp(distance*tanX*.22,.62,2.65);
    const padZ=clamp(distance*tanY*.28,.58,2.35);
    const north=top-Math.max(1.1,padZ),south=bottom+padZ;
    const m=camera.matrixWorld.elements;
    eye.copy(camera.position);

    // Bound the pan by the projected hat and feet, including on raised decks.
    // On a very wide screen the mount can extend further to keep both visible.
    const sideLimit=.84+.06*T.MathUtils.smoothstep(distance*tanX,5,10);
    let minX=-Infinity,maxX=Infinity,minY=-Infinity,maxY=Infinity;
    for(const h of [0,CONFIG.TRAVELLER_HEIGHT]){
      point.copy(feet);
      point.y+=h;
      point.applyMatrix4(camera.matrixWorldInverse);
      const w=-point.z*tanX*sideLimit, v=-point.z*tanY*.83;
      minX=Math.max(minX,point.x-w);
      maxX=Math.min(maxX,point.x+w);
      minY=Math.max(minY,point.y-v);
      maxY=Math.min(maxY,point.y+v);
    }

    // Ground hit = eye + eye.y * ray, with ray.y normalized to -1.
    // Translation along camera up changes the hit height and its footprint.
    let low=-Infinity,high=Infinity;
    for(let i=0;i<4;i++){
      ray.set(i&1?1:-1,i&2?1:-1,0).unproject(camera).sub(eye);
      const slope=corners[i].copy(ray).multiplyScalar(-1/ray.y);
      const z=eye.z+eye.y*slope.z;
      const rate=m[6]+m[5]*slope.z;
      if(rate>=-1e-6)continue;
      low=Math.max(low,(south-z)/rate);
      high=Math.min(high,(north-z)/rate);
    }
    // At the gate the tall roof occupies the upper frame. Let the far
    // rays land on the blank mount instead of panning down to the ground.
    const up=clamp(pan(low,high)*(1-gate),minY,maxY);
    camera.translateY(up);

    // The camera has no roll, so a horizontal pan preserves the new height.
    low=-Infinity;high=Infinity;
    for(const slope of corners){
      const x=camera.position.x+camera.position.y*slope.x;
      low=Math.max(low,(left-padX-x)/m[0]);
      high=Math.min(high,(right+padX-x)/m[0]);
    }
    camera.translateX(clamp(pan(low,high),minX,maxX));
    camera.updateMatrixWorld();

    // Use the actual westmost ground hit, including yaw and manual zoom.
    return camera.position.x+camera.position.y*Math.min(
      corners[0].x,corners[1].x,corners[2].x,corners[3].x
    );
  };
}

// A low-to-side glide can uncover a distant street faster than paper
// rises. Test both ends of the glide, independently of the rendered lens.
function revealWindow(camera,paper){
  const current=new T.Frustum(), incoming=new T.Frustum(), matrix=new T.Matrix4();
  const preview=new T.PerspectiveCamera();
  const framePreview=pageFrame(preview,paper);
  const eye=new T.Vector3();
  let changing=false;
  function frameEye(position,focus,feet,fov){
    preview.aspect=camera.aspect;
    preview.fov=fov;
    preview.updateProjectionMatrix();
    preview.position.copy(position);
    preview.lookAt(focus);
    preview.updateMatrixWorld();
    framePreview(focus,feet);
    position.copy(preview.position);
  }
  function project(frustum,lens){
    frustum.setFromProjectionMatrix(matrix.multiplyMatrices(lens.projectionMatrix,lens.matrixWorldInverse));
    // About 0.7 s of travel at running speed before the frame edge.
    for(const plane of frustum.planes)plane.constant+=1.5;
  }
  function update(focus,feet,destination,zoom){
    project(current,camera);
    changing=!!destination;
    if(!changing)return;
    const {distance}=framing(camera.aspect,destination,zoom);
    const pitch=T.MathUtils.degToRad(destination.pitchDeg??CONFIG.camera.pitchDeg);
    const yaw=T.MathUtils.degToRad(destination.yawDeg??CONFIG.camera.yawDeg);
    eye.setFromSphericalCoords(distance,Math.PI/2-pitch,yaw).add(focus);
    frameEye(eye,focus,feet,destination.fov??CONFIG.camera.fov);
    project(incoming,preview);
  }
  return {update,frameEye,intersects:box=>current.intersectsBox(box)||(changing && incoming.intersectsBox(box))};
}

// Keep overview pan and zoom separate from the five follow-camera poses.
export function scrollCamera(canvas,follow,controls,audio,reduced,pitchDip,paper,localDip=()=>0,onOverviewPick=null){
  const {camera}=follow;
  const keepInside=pageFrame(camera,paper);
  const reveal=revealWindow(camera,paper);
  follow.setAssistFrame(reveal.frameEye);
  const turn=easedAngle(), lower=easedAngle(), gateView=easedAngle();
  let walkingTime=0;
  let westEdge;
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
        if(!audio?.context)audio?.unlock();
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
    // Look up the east face from the bridge, then return to the walking axis
    // before the scholar crosses the threshold. Manual V views keep their poses.
    const approach=T.MathUtils.smoothstep(-x,136.8,142.3)
      * (1-T.MathUtils.smoothstep(-x,144.4,148.3))
      * (1-T.MathUtils.smoothstep(Math.abs(z-1.35),1.55,4.6));
    const gate=gateView(views.index===0 ? approach : 0,dt,reduced.matches)
      * (1-T.MathUtils.smoothstep(zoom,1.08,1.7))
      * T.MathUtils.smoothstep(pose?.distance??CONFIG.camera.distance,9,13.4);
    const dip=lower(pitchDip(x,z)*moving+(views.index===0?localDip(x,z):0),dt,reduced.matches);
    const pitch=(pose?.pitchDeg??CONFIG.camera.pitchDeg)-dip-20*gate;
    const frame=framing(camera.aspect,pose,zoom);
    const fov=pose?.fov??CONFIG.camera.fov;
    frame.distance*=1+.62*gate;
    frame.screenUp+=.55*gate;
    // A low manual angle can project the hat past the top edge even
    // with both feet on the page. Lift only within the last few rows.
    const lift=1-T.MathUtils.smoothstep(player.position.z-paper.top,2.5,5.25);
    // Above the arched deck, sight over the upstream rail and crowd.
    const deckLift=T.MathUtils.smoothstep(player.position.y,.03,.28);
    follow.setPose({
      ...pose,...frame,
      fov:fov-3.5*gate,
      yawDeg:(pose?.yawDeg??CONFIG.camera.yawDeg)+yaw+34*gate,
      targetHeight:2.55*gate,
      pitchDeg:pitch+Math.max(Math.max(0,39-pitch)*lift, Math.max(0,44-pitch)*deckLift*(1-gate)),
      driftAmp:reduced.matches?0:CONFIG.camera.driftAmp,
    });
    follow.update(dt,player);
    westEdge=keepInside(follow.target,player.position,gate);
    const changing=views.changing || Math.abs(target-zoom)>.01;
    reveal.update(follow.target,player.position,changing?VIEWS[views.index].cam:null,target);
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
  return {update,closeOverview,dispose(){releaseDrag();events.abort();follow.setAssistFrame(null)},get overview(){return overview},get zoom(){return zoom},
    inFrame:reveal.intersects,
    get margin(){return overview ? 0 : revealMargin(camera.aspect,Math.max(zoom,target),VIEWS[views.index].cam)},
    get westEdge(){return westEdge},get focus(){return overview?center:follow.focusPoint}};
}
