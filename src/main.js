import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createLoop } from './paper/core/loop.js';
import { state } from './paper/core/state.js';
import { createRenderer } from './paper/render/renderer.js';
import { createLights } from './paper/render/lights.js';
import { createMaterials } from './paper/render/materials.js';
import { createPost } from './paper/render/post.js';
import { createFollowCamera } from './paper/camera/follow.js';
import { createControls } from './paper/player/controls.js';
import { createPaperAudio } from './paper/audio/paper.js';
import { scrollCamera } from './scroll-camera.js';
import { createScrollWorld } from './scroll-world.js';
import { scrollFrame } from './scroll-layout.js';
import { showInscription } from './inscription.js';
import {loadStock} from './paper/actors/stock.js';
import {plantCountry} from './scenes/01-countryside/furnish.js';
import { villagers } from './scenes/01-countryside/villagers.js';
import { crossroads } from './scenes/01-countryside/crossroads.js';
import { sceneNotes } from './scenes/01-countryside/reading.js';
import { caravan } from './scenes/01-countryside/caravan.js';
import { placeYard } from './scenes/01-countryside/yard.js';
import { placeInn,porchDip } from './scenes/01-countryside/inn.js';
import { arrange } from './scenes/01-countryside/planting.js';
import { traveller } from './scenes/01-countryside/traveller.js';
import { landscape } from './scenes/01-countryside/landscape.js';
import { paperStage } from './scenes/01-countryside/stage.js';
import {paper} from './scenes/01-countryside/terrain.js';
import { path,bridgeDip } from './scenes/01-countryside/route.js';
import { createIntro } from './intro.js';

const canvas=document.querySelector('#world');
const hint=document.querySelector('#status');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');

async function start(){
  const quality=state.quality='med';
  const {renderer,setSize}=createRenderer({canvas,quality});
  const scene=new T.Scene();
  const scenery=new T.Group();
  scenery.name='world';
  scene.add(scenery);
  const stage=paperStage(scenery);
  const follow=createFollowCamera({world:stage});
  const {camera}=follow;
  const materials=createMaterials({quality});
  const lights=createLights({scene,quality});
  const post=createPost({renderer,scene,camera,quality});
  const loader=new GLTFLoader();
  const [gltf,avatar,townsfolkGltf,vehiclesGltf,treesGltf,countryStock]=await Promise.all([
    loader.loadAsync('./scenes/01-countryside/paper.glb?v=willow-light'),
    loader.loadAsync('./scholar.glb'),
    loader.loadAsync('./shared/townsfolk.glb'),
    loader.loadAsync('./shared/vehicles.glb'),
    loader.loadAsync('./shared/trees.glb'),
    loadStock(['animals','home','fields','boats','transport','road','flora','buildings']),
    materials.ready,
  ]);
  const creek=landscape(scene,materials,stage,{openLeft:true,stock:countryStock});
  arrange((...args)=>plantCountry(countryStock,stage,gltf.scene,materials,...args));
  const village=villagers(gltf.scene,materials,scenery.getObjectByName('well-rim'),countryStock);
  scenery.add(village.root);
  const inn=placeInn(stage,gltf.scene,materials,village.host);
  const yard=placeYard(stage,gltf.scene,materials,countryStock);
  const west=crossroads(stage,gltf.scene,materials,scenery,village,countryStock);
  const procession=caravan(gltf.scene,materials,stage,countryStock);
  let note=null;
  const scroll=createScrollWorld({
    seamX:paper.left,
    paper,
    basePath:path,
    loaders:[
      async()=>{
        const {mountWharf}=await import('./scenes/02-wharf/index.js');
        const seg=await mountWharf({scene,scenery,materials,stage,sharedAssets:gltf.scene,openLeft:true});
        note?.addPoints(seg.points);
        return seg;
      },
      async()=>{
        const {mountRainbowBridge}=await import('./scenes/03-rainbow-bridge/index.js');
        const seg=await mountRainbowBridge({scene,scenery,materials,stage,sharedAssets:gltf.scene,townsfolkAssets:townsfolkGltf.scene,openLeft:true});
        note?.addPoints(seg.points);
        return seg;
      },
      async()=>{
        const {mountRiversideMarket}=await import('./scenes/04-riverside-market/index.js');
        const seg=await mountRiversideMarket({scene,scenery,materials,stage,sharedAssets:gltf.scene,townsfolkAssets:townsfolkGltf.scene,vehiclesAssets:vehiclesGltf.scene,treeAssets:treesGltf.scene,openLeft:true});
        note?.addPoints(seg.points);
        return seg;
      },
      async()=>{
        const {mountCityGate}=await import('./scenes/05-city-gate/index.js');
        const seg=await mountCityGate({scene,scenery,materials,stage,sharedAssets:gltf.scene,townsfolkAssets:townsfolkGltf.scene,vehiclesAssets:vehiclesGltf.scene,treeAssets:treesGltf.scene,openLeft:true});
        note?.addPoints(seg.points);
        return seg;
      },
      async()=>{
        const {mountCityStreet}=await import('./scenes/06-city-street/index.js');
        const seg=await mountCityStreet({scene,scenery,materials,stage,sharedAssets:gltf.scene,townsfolkAssets:townsfolkGltf.scene,vehiclesAssets:vehiclesGltf.scene,treeAssets:treesGltf.scene});
        note?.addPoints(seg.points);
        return seg;
      },
    ],
  });
  const player=traveller(avatar,materials,scene,scroll.path);
  const audio=createPaperAudio();
  // While the opening prologue owns the camera, gameplay input is locked out.
  const introGate={locked:true};
  const controls=createControls({domElement:canvas,camera,traveller:player,path:scroll.path,inspect:event=>note.inspect(event),locked:()=>introGate.locked});
  const mapRay=new T.Raycaster(), mapNdc=new T.Vector2();
  let view=null;
  function jumpFromOverview(event){
    const r=canvas.getBoundingClientRect();
    if(!r.width || !r.height)return;
    mapNdc.set((event.clientX-r.left)*2/r.width-1,1-(event.clientY-r.top)*2/r.height);
    mapRay.setFromCamera(mapNdc,camera);
    let hit=scroll.path.pickRay(mapRay.ray);
    // If the user clicked right on a roof/tree edge, nudge to the nearest walkable spot within 1.1 units.
    if(!hit && mapRay.ray.direction.y<0){
      const t=(.012-mapRay.ray.origin.y)/mapRay.ray.direction.y;
      if(t>0){
        const gx=mapRay.ray.origin.x+t*mapRay.ray.direction.x;
        const gz=mapRay.ray.origin.z+t*mapRay.ray.direction.z;
        outer: for(const rad of [.35,.72,1.1]){
          for(let i=0;i<12;i++){
            const a=i*Math.PI/6;
            const cand=scroll.path.pick(gx+rad*Math.cos(a),gz+rad*Math.sin(a));
            if(cand){hit=cand;break outer;}
          }
        }
      }
    }
    if(!hit)return;
    player.teleport(hit.x,hit.z);
    view.closeOverview(1.28);
    stage.setOverview(false);
    follow.snap(player);
    view.update(0,player);
    stage.update(0,state.time,player,procession.root.children,reduced.matches,view.margin,view.inFrame);
  }
  view=scrollCamera(canvas,follow,controls,audio,reduced,bridgeDip,scrollFrame,porchDip,jumpFromOverview,()=>introGate.locked);
  procession.root.name='life_animals';
  scene.add(procession.root);
  note=sceneNotes({canvas,panel:document.querySelector('#scene-note'),scene,camera,player,procession,inn,yard,points:west.points,view,controls});
  let motionTime=0;
  function resize(){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(!w || !h)return;
    setSize(w,h);
    follow.setAspect(w/h);
    post.setSize(w,h);
    if(note.open)view.update(0,player);
  }
  window.addEventListener('resize',resize);
  resize();
  view.update(0,player);
  follow.snap(player);
  if(import.meta.env.DEV && parent!==window && new URLSearchParams(location.search).get('compare')==='1'){
    const {mountReview}=await import('../tools/review/live-view.js');
    controls.dispose();
    view.dispose();
    note.dispose();
    audio.dispose();
    mountReview({scroll,stage,camera,lights,post,player,materials,hint,scene,renderer,village,
      advance(dt,time,focus){
        village.update(time);
        west.update(dt,time,focus);
        procession.update(dt,false);
        creek.time.value=time;
      },
    });
    return;
  }
  // Keep the unpainted stretch of the scroll on the same mount while a
  // request is pending. It has no navigation, shadows or picking surface.
  const blank=new T.Mesh(new T.PlaneGeometry(1,120).translate(-.5,0,0),
    materials.paper({color:'#dddcc0',fibre:'world',vary:false}));
  blank.rotation.x=-Math.PI/2;
  blank.raycast=()=>{};
  scene.add(blank);

  const hud=document.querySelector('#overview-hud');
  const tagCountryside=hud?.querySelector('[data-chapter="countryside"]');
  const tagWharf=hud?.querySelector('[data-chapter="wharf"]');
  const tagBridge=hud?.querySelector('[data-chapter="rainbow-bridge"]');
  const tagMarket=hud?.querySelector('[data-chapter="riverside-market"]');
  const tagStreet=hud?.querySelector('[data-chapter="city-street"]');
  const tagGate=hud?.querySelector('[data-chapter="city-gate"]');
  const hudPt=new T.Vector3();
  function syncOverviewHud(){
    if(!hud)return;
    const on=view.overview && !note.open;
    hud.hidden=!on;
    hud.setAttribute('aria-hidden',String(!on));
    if(!on)return;
    const w=canvas.clientWidth, h=canvas.clientHeight;
    if(!w || !h)return;
    const placeTag=(el,x,show)=>{
      if(!el)return;
      if(!show){el.hidden=true;return;}
      hudPt.set(x,.02,scrollFrame.top-.45).project(camera);
      const sx=(hudPt.x*.5+.5)*w;
      const sy=(-.5*hudPt.y+.5)*h;
      const visible=hudPt.z>=-1 && hudPt.z<=1 && sx>=-60 && sx<=w+60 && sy>=-20 && sy<=h+20;
      el.hidden=!visible;
      if(visible){
        el.style.left=`${sx.toFixed(1)}px`;
        el.style.top=`${Math.max(44,sy-14).toFixed(1)}px`;
      }
    };
    placeTag(tagCountryside,(paper.left+paper.right)/2,true);
    placeTag(tagWharf,(-70.4+paper.left)/2,scroll.segmentCount>=2);
    placeTag(tagBridge,(-92.2-70.4)/2,scroll.segmentCount>=3);
    placeTag(tagMarket,(-132.2-92.2)/2,scroll.segmentCount>=4);
    placeTag(tagGate,(-157.2-132.2)/2,scroll.segmentCount>=5);
    placeTag(tagStreet,(scrollFrame.left-157.2)/2,scroll.segmentCount>=6);
  }
  let intro=null;
  let introReveal=false;
  function update(dt){
    if(note.open)return;
    const p=player.position;
    // ---- opening prologue ----
    if(intro){
      const owns=intro.update(dt,state.time);
      if(intro.stage==='opening' && !introReveal){
        // the click landed: the scroll opens over every piece, raised east to west
        introReveal=true;
        stage.seedFlat();
        stage.setReveal(x=>intro.pieceUpright(x));
      }
      if(owns){
        intro.applyCamera();
        stage.introUpdate(dt,state.time);
        // loose actors (not fold pieces) only show once the reveal edge reaches them
        const openAt=x=>!!intro.pieceUpright(x);
        player.group.visible=openAt(player.position.x);
        village.root.visible=openAt(village.root.position.x);
        // keep the living scene ticking under the prologue; the traveller stays put
        village.update(state.time);
        west.update(dt,state.time,player.position);
        procession.update(dt,false);
        creek.time.value=state.time;
        lights.update(dt,player,camera);
        syncOverviewHud();
        return;
      }
      if(intro.stage==='hidden'){
        // mist has cleared: hand the camera back to the normal follow camera at the scholar
        introGate.locked=false;
        player.group.visible=true;
        village.root.visible=true;
        showInscription(document.querySelector('#inscription'),reduced.matches);
        intro=null;
        stage.setReveal(null);
        follow.snap(player);
        view.update(0,player);
        stage.update(0,state.time,player,procession.root.children,reduced.matches,view.margin,view.inFrame);
        return;
      }
      if(intro.stage==='loading' || intro.stage==='ready')return;
    }
    stage.setOverview(view.overview);
    if(!view.overview){
      state.time+=dt;
      state.frame++;
      player.update(dt,controls.getInput(dt));
      Object.assign(state.traveller,{x:p.x,y:p.y,z:p.z,dirX:player.moveDir.x,dirZ:player.moveDir.z,speed:player.speed});
      const e=camera.matrixWorld.elements;
      Object.assign(state.listener,{x:p.x,z:p.z,rightX:e[0],rightZ:e[2]});
      if(!reduced.matches){
        motionTime+=dt;
        village.update(motionTime);
        west.update(dt,motionTime,player.position);
        scroll.update(dt,motionTime,player.position);
      }
      procession.update(dt,player.speed>.05);
      creek.time.value=motionTime;
      materials.update(dt);
    }
    view.update(dt,player);
    stage.update(dt,state.time,player,procession.root.children,reduced.matches,view.margin,view.inFrame);
    if(dt>0)scroll.ensureLoaded(p.x,view.overview,view.westEdge);
    blank.visible=scroll.paper.left>scrollFrame.left;
    blank.position.x=scroll.paper.left;
    blank.scale.x=scroll.paper.left-scrollFrame.left+8;
    lights.update(dt,player,camera);
    syncOverviewHud();
  }
  function render(dt){
    // The prologue's wide framings match the Tab overview: no tilt-shift, no far fade.
    const introWide=intro && ['unrolling','rising','overview','mist'].includes(intro.stage);
    const introOwned=intro && ['opening','unrolling','rising','overview','mist'].includes(intro.stage);
    post.enabled=!view.overview;
    if(introWide)post.enabled=false;
    post.fade=introOwned ? 0 : 1;
    post.setFocus(view.focus);
    post.render(dt);
  }
  // The 3D sheet sits behind the title page; frame it from the very first
  // paint so the opening shot is already live when the page loads.
  // The fixed-camera review shots (`tools/review/capture.mjs` sets data-shot)
  // pose the camera themselves, so the prologue is skipped there.
  const reviewShot=!!document.body.dataset.shot;
  if(!reviewShot)intro=createIntro({stage,view,follow,player,scroll,scrollFrame,reduced,scene,materials});
  if(!intro)introGate.locked=false;
  intro?.applyCamera();
  update(0);
  render(0);
  hint.hidden=true;
  // Preload the whole scroll straight away so the prologue can unroll it in
  // one motion without waiting on network while the mist is up.
  if(!reviewShot)scroll.loadAll().then(()=>{ intro?.setReady(); });
  const loop=createLoop({update,render});
  let lost=false;
  function syncPlayback(){
    if(lost || document.hidden){
      loop.stop();
      controls.resetInput();
    }else loop.start();
  }
  document.addEventListener('visibilitychange',syncPlayback);
  canvas.addEventListener('webglcontextlost',event=>{
    event.preventDefault();
    lost=true;
    hint.textContent='正在恢复画卷…';
    hint.hidden=false;
    syncPlayback();
  });
  canvas.addEventListener('webglcontextrestored',()=>{
    lost=false;
    resize();
    hint.hidden=true;
    syncPlayback();
  });
  syncPlayback();
  window.addEventListener('pagehide',event=>{
    if(event.persisted)return;
    loop.stop();
    intro?.dispose();
    controls.dispose();
    view.dispose();
    note.dispose();
    audio.dispose();
    post.dispose();
    lights.dispose();
    materials.dispose();
    renderer.dispose();
    window.removeEventListener('resize',resize);
    document.removeEventListener('visibilitychange',syncPlayback);
  });
}

start().catch(error=>{
  console.error(error);
  hint.hidden=false;
  hint.dataset.failed='true';
  hint.textContent='画卷加载失败，请刷新或检查 WebGL 2 支持';
});
