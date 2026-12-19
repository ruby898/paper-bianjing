import {Box3,Box3Helper,Vector3} from 'three';
import {createLayers} from './layers.js';
import {shots} from './shots.js';

// Initial camera positions for visual review, not calibrated evidence.
// Each tuple is [target X, target Z, vertical span, elevation in degrees].
const views = {
  '01-09':[-35.4,2.5,9,53], '02-09':[-70.4,-2,12,53],
  '03-09':[-92.2,3.4,10,53], '04-09':[-132.2,-.4,10,53],
  '01-00':[-12,0,21,63], '02-00':[-52.9,0,19,63],
  '03-00':[-81.3,0,14,40], '03-01':[-73.8,-1.3,8.7,30],
  '03-02':[-80.95,-1.9,4.64,18], '03-03':[-79.1,-4.95,4.5,31],
  '03-04':[-82,0,6,44], '03-05':[-88.1,5.7,6.3,38], '03-06':[-75.65,5.85,4.25,28],
  '04-00':[-112,0,11,34], '04-01':[-94.2,1.75,8.15,28], '04-02':[-98.9,.85,5.35,30],
  '04-03':[-105.7,-5.2,6.9,34], '04-04':[-108.4,.45,6.5,31], '04-05':[-113.5,-2.7,6.45,28],
  '04-06':[-115.7,.6,6,36], '04-07':[-123.1,-1.9,9.8,35], '04-08':[-127.8,.2,8,34],
  '05-09':[-157.2,.6,10,46],
  '06-00':[-169.7,0,15,44],
  '05-00':[-144.7,0,13,38], '05-01':[-135,1,9,37], '05-02':[-138.7,-6.48,5.5,30],
  '05-03':[-139.33,1.45,4.6,30], '05-04':[-149.8,-3.55,10.9,21],
  '05-05':[-150.6,0,6,32], '05-06':[-153.2,-4.25,5.3,29],
};

function bounded(value, fallback, min, max){
  return Number.isFinite(value) ? Math.max(min, Math.min(value,max)) : fallback;
}

export function reviewCamera({id,zoom,overhead,dx,dz,yaw,tilt},aspect){
  const shot=shots[id];
  if(!Object.hasOwn(views,id) && !Object.hasOwn(shots,id))return null;
  const [x,z,span,pitch]=shot
    ? [shot.x,shot.z,2*shot.distance*Math.tan(shot.fov*Math.PI/360),shot.pitch]
    : views[id];
  const distance=shot?.distance ?? 45;
  const height=overhead && id.endsWith('-00') ? 21 : id.endsWith('-00') ? Math.max(span, (id==='01-00'?47:id==='04-00'?41:id==='06-00'?26:0)/aspect) : span;
  return {
    x:x+bounded(dx,0,-45,45), z:z+bounded(dz,0,-20,20), distance,
    yaw:overhead?0:((shot?.yaw ?? { '01-07':21, '05-04':36, '05-05':-12, '03-02':20, '03-04':-14, '04-02':-12, '04-05':-19, '04-06':-15 }[id] ?? 0)+bounded(yaw,0,-90,90))*Math.PI/180,
    pitch:(overhead?89.99:bounded(pitch+bounded(tilt,0,-30,55),pitch,10,85))*Math.PI/180,
    fov:360/Math.PI*Math.atan(height/(2*distance*bounded(zoom,1,.5,5))),
  };
}

export function mountReview({scroll,stage,camera,lights,post,player,materials,hint,scene,renderer,village,advance}){
  const highlight=new Box3Helper(new Box3(),0xbb3018);
  highlight.visible=false;
  highlight.material.depthTest=false;
  highlight.material.transparent=true;
  highlight.renderOrder=10001;
  scene.add(highlight);
  const layers=createLayers(scene,stage,scroll.path,village);
  const send=(type,id,stats)=>parent.postMessage({type,id,stats},location.origin);
  player.group.visible=false;
  stage.setOverview(true);
  post.enabled=false;
  // A frame includes the scene and compositing passes. The default counter only sees the last quad.
  renderer.info.autoReset=false;
  let last=null,revision=0,animation=0,time=0;
  async function draw(request){
    cancelAnimationFrame(animation);
    const token=++revision;
    const {id}=request;
    if(typeof id!=='string')return;
    const pose=reviewCamera(request,camera.aspect);
    if(!pose)return send('compare-error',id);
    try{
      // Adjacent chapter must already exist at the western edge of a view.
      const chapter=request.find?6:Math.min(6,Number(id.slice(0,2))+1);
      while(scroll.segmentCount<chapter){
        if(!await scroll.ensureLoaded(0,true))throw Error('章节加载失败');
        if(token!==revision)return;
      }
      let target=null,height=0;
      highlight.visible=false;
      if(request.find){
        const ref=reviewCamera({id},camera.aspect);
        const origin=new Vector3(ref.x,0,ref.z),point=new Vector3();
        let best=Infinity;
        scene.traverse(node=>{
          if(!node.isMesh || node.userData.prototypeId!==request.find)return;
          const distance=node.getWorldPosition(point).distanceToSquared(origin);
          if(distance<best){best=distance;target=node}
        });
        if(target){
          const bounds=highlight.box.setFromObject(target,true);
          const center=bounds.getCenter(point);
          pose.x+=center.x-ref.x;
          pose.z+=center.z-ref.z;
          height=center.y;
          const span=Math.max(2.4,bounds.getSize(new Vector3()).length()*1.6)/bounded(request.zoom,1,.5,5);
          pose.fov=360/Math.PI*Math.atan(span/(2*pose.distance));
          if(!request.overhead)pose.pitch=Math.max(pose.pitch,.62);
        }
      }
      const {x,z,pitch,distance,fov,yaw}=pose;
      camera.fov=fov;
      const radial=distance*Math.cos(pitch);
      camera.position.set(x+radial*Math.sin(yaw),height+distance*Math.sin(pitch),z+radial*Math.cos(yaw));
      camera.lookAt(x,height,z);
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
      const focus=camera.position.clone().set(x,0,z);
      let tick=performance.now();
      function render(now){
        if(token!==revision || document.hidden)return;
        const dt=Math.max(0,Math.min(.05,(now-tick)/1000));
        tick=now;
        time+=dt;
        advance(dt,time,focus);
        scroll.update(dt,time,focus);
        stage.previewGestures(time);
        materials.update(dt);
        lights.update(dt,{position:focus},camera);
        layers(request,focus);
        if(target){
          target.updateWorldMatrix(true,false);
          highlight.box.setFromObject(target,true).expandByScalar(.025);
          highlight.visible=true;
          for(let o=target;o;o=o.parent)if(!o.visible)highlight.visible=false;
        }
        post.setFocus(focus);
        renderer.info.reset();
        post.render(dt);
        if(request.playing)animation=requestAnimationFrame(render);
      }
      // Count only meshes submitted by Three for this camera. Loading a package is insufficient.
      const drawn=new Set(),restore=[];
      scene.traverseVisible(node=>{
        const key=node.userData.prototypeId;
        if(!key || !node.isMesh)return;
        const original=node.onAfterRender;
        node.onAfterRender=function(...args){
          drawn.add(key);
          original.apply(this,args);
        };
        restore.push(()=>{node.onAfterRender=original});
      });
      try{render(tick)}finally{for(const undo of restore)undo()}
      hint.hidden=true;
      const {render:r,memory:m}=renderer.info;
      send('compare-shown',id,{calls:r.calls,triangles:r.triangles,geometries:m.geometries,textures:m.textures,stock:[...drawn].sort()});
    }catch(error){
      console.error(error);
      if(token===revision)send('compare-error',id);
    }
  }
  window.addEventListener('message',e=>{
    if(e.origin!==location.origin || e.source!==parent || e.data?.type!=='compare-view')return;
    if(e.data.stop){
      cancelAnimationFrame(animation);
      revision++;
      last=null;
      return;
    }
    last=e.data;
    draw(last);
  });
  const refresh=()=>{if(last)draw(last)};
  window.addEventListener('resize',refresh);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
  send('compare-ready');
}
