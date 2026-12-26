import * as T from 'three';
import {createOpening} from './opening.js';
import { loadGLB } from './paper/core/gltf.js';
import { createPerfHud } from './paper/core/perf-hud.js';
import { createLoop } from './paper/core/loop.js';
import { state } from './paper/core/state.js';
import { createRenderer } from './paper/render/renderer.js';
import { createLights } from './paper/render/lights.js';
import { createMaterials } from './paper/render/materials.js';
import { Chapter,prunePropShadows } from './paper/render/chapter.js';
import { createPost } from './paper/render/post.js';
import { createFollowCamera } from './paper/camera/follow.js';
import { createControls } from './paper/player/controls.js';
import { createPaperAudio } from './paper/audio/paper.js';
import { scrollCamera } from './scroll-camera.js';
import { createScrollWorld } from './scroll-world.js';
import { scrollFrame } from './scroll-layout.js';
import { showInscription, showWalkHint } from './inscription.js';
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

const canvas=document.querySelector('#world');
const hint=document.querySelector('#status');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');

const review=import.meta.env.DEV && parent!==window && new URLSearchParams(location.search).get('compare')==='1';
const audio=createPaperAudio();
const opening=review||document.body.dataset.shot?null:createOpening(canvas,audio,reduced);
if(!opening)document.querySelector('#opening').remove();

function pickQuality(){
  const override=new URLSearchParams(location.search).get('quality');
  if(override==='low'||override==='med'||override==='high')return override;
  const isTouch=matchMedia('(pointer: coarse)').matches;
  const narrow=Math.min(innerWidth,innerHeight)<600;
  return (isTouch||narrow)?'low':'med';
}

async function start(){
  const quality=state.quality=pickQuality();
  const {renderer,setSize}=createRenderer({canvas,quality});
  const scene=new T.Scene();
  const world=new T.Group();
  world.name='world';
  scene.add(world);
  const scenery=new Chapter();
  world.add(scenery);
  const stage=paperStage(scenery);
  const follow=createFollowCamera({world:stage});
  const {camera}=follow;
  const materials=createMaterials({quality});
  const lights=createLights({scene,quality});
  const post=createPost({renderer,scene,camera,quality});
  // Lazy-load shared packs only needed by Chapters 3-6 so Chapter 1 enters ~40% faster.
  let townsfolkP=null, vehiclesP=null, treesP=null;
  const getTownsfolk=()=>townsfolkP||(townsfolkP=loadGLB('./shared/townsfolk.glb').catch(e=>{townsfolkP=null;throw e}));
  const getVehicles=()=>vehiclesP||(vehiclesP=loadGLB('./shared/vehicles.glb').catch(e=>{vehiclesP=null;throw e}));
  const getTrees=()=>treesP||(treesP=loadGLB('./shared/trees.glb').catch(e=>{treesP=null;throw e}));
  const countryPacks=['animals','home','fields','boats','transport','road','flora','buildings'];
  const [gltf,avatar,countryStock]=await Promise.all([
    loadGLB('./scenes/01-countryside/paper.glb?v=willow-light'),
    loadGLB('./scholar.glb'),
    loadStock(countryPacks),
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
  procession.root.name='life_animals';
  scenery.add(procession.root);
  let note=null;
  function prepareChapter(chapter){
    if(review)return;
    prunePropShadows(chapter);
    if(renderer.extensions.has('WEBGL_multi_draw'))chapter.batchPaper(materials);
  }
  prepareChapter(scenery);
  async function mountChapter(mount,assets={}){
    const chapter=new Chapter();
    const seg=await mount({scene,scenery:chapter,stage:stage.forChapter(chapter),
      materials,sharedAssets:gltf.scene,...assets});
    prepareChapter(chapter);
    world.add(chapter);
    note?.addPoints(seg.points);
    return {...seg,chapter};
  }
  let loadWarnTimer=0;
  const scroll=createScrollWorld({
    seamX:paper.left,
    paper,
    basePath:path,
    firstRoot:scenery,
    onError(){
      if(document.querySelector('#opening'))return;
      hint.textContent='网络波动，稍后自动续载画卷…';
      hint.hidden=false;
      clearTimeout(loadWarnTimer);
      loadWarnTimer=setTimeout(()=>{if(!lost&&!hint.dataset.failed)hint.hidden=true},3500);
    },
    loaders:[
      async()=>{
        const {mountWharf}=await import('./scenes/02-wharf/index.js');
        return mountChapter(mountWharf,{openLeft:true});
      },
      async()=>{
        const [{mountRainbowBridge},townsfolkGltf]=await Promise.all([
          import('./scenes/03-rainbow-bridge/index.js'),
          getTownsfolk(),
        ]);
        return mountChapter(mountRainbowBridge,{townsfolkAssets:townsfolkGltf.scene,openLeft:true});
      },
      async()=>{
        const [{mountRiversideMarket},townsfolkGltf,vehiclesGltf,treesGltf]=await Promise.all([
          import('./scenes/04-riverside-market/index.js'),
          getTownsfolk(),
          getVehicles(),
          getTrees(),
        ]);
        return mountChapter(mountRiversideMarket,{townsfolkAssets:townsfolkGltf.scene,vehiclesAssets:vehiclesGltf.scene,treeAssets:treesGltf.scene,openLeft:true});
      },
      async()=>{
        const [{mountCityGate},townsfolkGltf,vehiclesGltf,treesGltf]=await Promise.all([
          import('./scenes/05-city-gate/index.js'),
          getTownsfolk(),
          getVehicles(),
          getTrees(),
        ]);
        return mountChapter(mountCityGate,{townsfolkAssets:townsfolkGltf.scene,vehiclesAssets:vehiclesGltf.scene,treeAssets:treesGltf.scene,openLeft:true});
      },
      async()=>{
        const [{mountCityStreet},townsfolkGltf,vehiclesGltf,treesGltf]=await Promise.all([
          import('./scenes/06-city-street/index.js'),
          getTownsfolk(),
          getVehicles(),
          getTrees(),
        ]);
        return mountChapter(mountCityStreet,{townsfolkAssets:townsfolkGltf.scene,vehiclesAssets:vehiclesGltf.scene,treeAssets:treesGltf.scene});
      },
    ],
  });
  const player=traveller(avatar,materials,scene,scroll.path);
  const controls=createControls({domElement:canvas,camera,traveller:player,path:scroll.path,inspect:event=>note.inspect(event)});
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
    scroll.setView(player.position.x,view);
    stage.setOverview(false);
    follow.snap(player);
    view.update(0,player);
    stage.update(0,state.time,player,procession.root.children,reduced.matches,view.margin,view.inFrame);
  }
  view=scrollCamera(canvas,follow,controls,audio,reduced,bridgeDip,scrollFrame,porchDip,jumpFromOverview);
  note=sceneNotes({canvas,panel:document.querySelector('#scene-note'),scene,camera,player,procession,inn,yard,points:west.points,view,controls});
  let motionTime=0;
  let notePainted=false;
  function resize(){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(!w || !h)return;
    setSize(w,h);
    follow.setAspect(w/h);
    post.setSize(w,h);
    notePainted=false;
    if(note.open){
      view.update(0,player);
      scroll.setView(player.position.x,view);
      lights.update(0,player,camera);
    }
  }
  window.addEventListener('resize',resize);
  resize();
  view.update(0,player);
  follow.snap(player);
  if(review){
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
  const hudToggle=document.querySelector('#hud-toggle');
  const hudMenu=document.querySelector('#hud-menu');
  const hudMap=document.querySelector('#hud-map');
  const hudView=document.querySelector('#hud-view');
  const hudSound=document.querySelector('#hud-sound');
  const hudController=new AbortController();
  function setMenuOpen(open){
    if(hudMenu)hudMenu.hidden=!open;
    if(hudToggle)hudToggle.setAttribute('aria-expanded',String(open));
  }
  function syncMobileHud(){
    if(hudMap)hudMap.setAttribute('aria-pressed',String(view.overview));
    if(hudView)hudView.hidden=view.overview;
    if(hudSound)hudSound.setAttribute('aria-pressed',String(audio.muted));
  }
  hudToggle?.addEventListener('click',()=>{
    setMenuOpen(hudMenu?.hidden??false);
    syncMobileHud();
  },{signal:hudController.signal});
  hudMap?.addEventListener('click',()=>{
    view.toggleOverview();
    setMenuOpen(false);
    syncMobileHud();
  },{signal:hudController.signal});
  hudView?.addEventListener('click',()=>{
    view.nextView();
    setMenuOpen(false);
  },{signal:hudController.signal});
  hudSound?.addEventListener('click',()=>{
    audio.setMuted(!audio.muted);
    audio.unlock();
    syncMobileHud();
  },{signal:hudController.signal});
  canvas.addEventListener('pointerdown',()=>{if(hudMenu&&!hudMenu.hidden)setMenuOpen(false)},{passive:true,signal:hudController.signal});
  function syncOverviewHud(){
    const on=view.overview && !note.open;
    // 漫游画面不显示鼠标，Tab 全景（可拖动、可点选）恢复指针
    document.body.classList.toggle('is-overview',on);
    if(!hud)return;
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
  function update(dt){
    if(note.open)return;
    const p=player.position;
    scroll.setView(p.x,view);
    stage.setOverview(view.overview);
    if(!view.overview){
      state.time+=dt;
      state.frame++;
      player.update(dt,controls.getInput(dt));
      audio.walk(scroll.chapterAt(p.x));
      Object.assign(state.traveller,{x:p.x,y:p.y,z:p.z,dirX:player.moveDir.x,dirZ:player.moveDir.z,speed:player.speed});
      const e=camera.matrixWorld.elements;
      Object.assign(state.listener,{x:p.x,z:p.z,rightX:e[0],rightZ:e[2]});
      if(!reduced.matches){
        motionTime+=dt;
        if(scenery.visible){
          village.update(motionTime);
          west.update(dt,motionTime,player.position);
        }
        scroll.update(dt,motionTime,player.position);
      }
      if(scenery.visible)procession.update(dt,player.speed>.05);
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
    syncMobileHud();
  }
  const perfHud=createPerfHud({renderer,getMeta:()=>`${state.quality} ${scroll.segmentCount}/6`});
  let shadowTick=0;
  renderer.shadowMap.autoUpdate=false;
  renderer.shadowMap.needsUpdate=true;
  function draw(dt,overview=false){
    perfHud.beginFrame();
    try{
      for(const chapter of world.children)chapter.beginFrame(overview);
      post.render(dt);
    }finally{
      for(const chapter of world.children)chapter.endFrame();
    }
    perfHud.sample();
  }
  function render(dt){
    if(note.open && notePainted)return;
    notePainted=note.open;
    if(dt===0 || note.open){
      renderer.shadowMap.needsUpdate=true;
    }else{
      shadowTick++;
      const step=view.overview?4:(quality==='low'||player.speed<=.02)?2:1;
      if(shadowTick%step===0)renderer.shadowMap.needsUpdate=true;
    }
    post.enabled=!view.overview;
    post.setFocus(view.focus);
    draw(dt,view.overview);
  }
  if(opening){
    blank.visible=false;
    view.update(0,player);
    // Warm the GPU behind the closed cover, before the moving edge is visible.
    lights.update(0,player,camera);
    post.enabled=false;
    post.setFocus(view.focus);
    draw(0);
    await opening.play({scroll,stage,camera,player,view,render(dt,frame){
      renderer.shadowMap.needsUpdate=true;
      post.enabled=frame.depthOfField;
      post.setFocus(view.focus);
      lights.update(dt,player,camera);
      draw(dt);
    }});
    controls.resetInput();
    view.update(0,player);
    stage.update(0,0,player,procession.root.children,true,view.margin,view.inFrame);
  }
  update(0);
  render(0);
  opening?.finish();
  if(opening){
    showWalkHint(document.querySelector('#walk-hint'),reduced.matches);
    canvas.setAttribute('aria-describedby','walk-hint');
  }
  hint.hidden=true;
  // Skipping the opening still warms the next chapter.
  scroll.ensureLoaded(player.position.x,true);
  showInscription(document.querySelector('#inscription'),reduced.matches);
  const loop=createLoop({update,render});
  let lost=false;
  function syncPlayback(){
    if(lost || document.hidden){
      loop.stop();
      controls.resetInput();
    }else{
      if(audio.context&&audio.context.state!=='running')audio.context.resume().catch(()=>{});
      loop.start();
    }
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
    clearTimeout(loadWarnTimer);
    hudController.abort();
    perfHud.dispose();
    controls.dispose();
    view.dispose();
    note.dispose();
    audio.dispose();
    post.dispose();
    lights.dispose();
    for(const chapter of world.children)chapter.dispose();
    materials.dispose();
    renderer.dispose();
    window.removeEventListener('resize',resize);
    document.removeEventListener('visibilitychange',syncPlayback);
  });
}

start().catch(error=>{
  console.error(error);
  audio.dispose();
  if(document.querySelector('#opening'))opening?.finish(false);
  hint.hidden=false;
  hint.dataset.failed='true';
  hint.textContent='画卷加载失败，请刷新或检查 WebGL 2 支持';
});
