import {shots} from './shots.js';

// Initial camera positions for visual review, not calibrated evidence.
// Each tuple is [target X, target Z, vertical span, elevation in degrees].
const views = {
  '01-00':[-12,0,21,63], '02-00':[-52.9,0,19,63],
  '03-00':[-81.3,0,14,40], '03-01':[-74,-4,7,36],
  '03-02':[-80.8,1.5,7.4,21], '03-03':[-78,-5,6,39],
  '03-04':[-82,0,6,44], '03-05':[-87.7,4,8,40], '03-06':[-78,5,7,32],
  '04-00':[-112,0,11,34], '04-01':[-95.2,4,10,35], '04-02':[-101,5,8,36],
  '04-03':[-105.8,-4,8,40], '04-04':[-108,2,9,37], '04-05':[-113,1,9,39],
  '04-06':[-116,1,8,40], '04-07':[-122,0,10,40], '04-08':[-128,0,9,40],
  '05-00':[-144.7,0,13,38], '05-01':[-135,1,9,37], '05-02':[-139,-5,8,38],
  '05-03':[-139.55,1.65,7,35], '05-04':[-147.8,-1,12,25],
  '05-05':[-149,1,8,26], '05-06':[-153,0,10,38],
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
  const height=overhead && id.endsWith('-00') ? 21 : id.endsWith('-00') ? Math.max(span, (id==='01-00'?47:id==='04-00'?41:0)/aspect) : span;
  return {
    x:x+bounded(dx,0,-45,45), z:z+bounded(dz,0,-20,20), distance,
    yaw:overhead?0:(({ '05-04':43, '05-05':47, '03-02':28 }[id]||0)+bounded(yaw,0,-90,90))*Math.PI/180,
    pitch:(overhead?89.99:bounded(pitch+bounded(tilt,0,-30,55),pitch,10,85))*Math.PI/180,
    fov:360/Math.PI*Math.atan(height/(2*distance*bounded(zoom,1,.5,5))),
  };
}

export function mountReview({scroll,stage,camera,lights,post,player,materials,hint}){
  const send=(type,id)=>parent.postMessage({type,id},location.origin);
  player.group.visible=false;
  stage.setOverview(true);
  post.enabled=false;
  let last=null, revision=0;
  async function draw(request){
    const token=++revision;
    const {id}=request;
    if(typeof id!=='string')return;
    const pose=reviewCamera(request,camera.aspect);
    if(!pose)return send('compare-error',id);
    try{
      const chapter=Number(id.slice(0,2));
      while(scroll.segmentCount<chapter){
        if(!await scroll.ensureLoaded(0,true))throw Error('章节加载失败');
        if(token!==revision)return;
      }
      const {x,z,pitch,distance,fov,yaw}=pose;
      camera.fov=fov;
      const radial=distance*Math.cos(pitch);
      camera.position.set(x+radial*Math.sin(yaw),distance*Math.sin(pitch),z+radial*Math.cos(yaw));
      camera.lookAt(x,0,z);
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
      const focus=camera.position.clone().set(x,0,z);
      scroll.update(0,0,focus);
      materials.update(0);
      lights.update(0,{position:focus},camera);
      post.setFocus(focus);
      post.render(0);
      hint.hidden=true;
      send('compare-shown',id);
    }catch(error){
      console.error(error);
      if(token===revision)send('compare-error',id);
    }
  }
  window.addEventListener('message',e=>{
    if(e.origin!==location.origin || e.source!==parent || e.data?.type!=='compare-view')return;
    last=e.data;
    draw(last);
  });
  const refresh=()=>{if(last)draw(last)};
  window.addEventListener('resize',refresh);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
  send('compare-ready');
}
