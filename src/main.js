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
import { scrollCamera,revealMargin } from './scroll-camera.js';
import { showInscription } from './inscription.js';
import { villagers } from './scenes/01-countryside/villagers.js';
import { crossroads } from './scenes/01-countryside/crossroads.js';
import { sceneNotes } from './scenes/01-countryside/reading.js';
import { caravan } from './scenes/01-countryside/caravan.js';
import { placeYard } from './scenes/01-countryside/yard.js';
import { placeInn,porchDip } from './scenes/01-countryside/inn.js';
import { arrange } from './scenes/01-countryside/planting.js';
import { traveller } from './scenes/01-countryside/traveller.js';
import { landscape } from './scenes/01-countryside/landscape.js';
import { paperStage,plant } from './scenes/01-countryside/stage.js';
import {paper} from './scenes/01-countryside/terrain.js';
import { path,bridgeDip } from './scenes/01-countryside/route.js';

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
  const [gltf,avatar]=await Promise.all([
    loader.loadAsync('./scenes/01-countryside/paper.glb?v=willow-light'),
    loader.loadAsync('./scholar.glb'),
    materials.ready,
  ]);
  const creek=landscape(scene,materials,stage);
  arrange((...args)=>plant(stage,gltf.scene,materials,...args));
  const village=villagers(gltf.scene,materials,scenery.getObjectByName('well-rim'));
  scenery.add(village.root);
  const inn=placeInn(stage,gltf.scene,materials,village.host);
  const yard=placeYard(stage,gltf.scene,materials);
  const west=crossroads(stage,gltf.scene,materials,scenery,village);
  const procession=caravan(gltf.scene,materials);
  const player=traveller(avatar,materials,scene);
  const audio=createPaperAudio();
  const controls=createControls({domElement:canvas,camera,traveller:player,path,inspect:event=>note.inspect(event)});
  const view=scrollCamera(canvas,follow,controls,audio,reduced,bridgeDip,paper,porchDip);
  procession.root.name='life_animals';
  scene.add(procession.root);
  const note=sceneNotes({canvas,panel:document.querySelector('#scene-note'),scene,camera,player,procession,inn,yard,points:west.points,view,controls});
  let margin=0;
  let motionTime=0;
  function resize(){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(!w || !h)return;
    setSize(w,h);
    follow.setAspect(w/h);
    margin=revealMargin(w/h);
    post.setSize(w,h);
    if(note.open)view.update(0,player);
  }
  window.addEventListener('resize',resize);
  resize();
  view.update(0,player);
  follow.snap(player);
  function update(dt){
    if(note.open)return;
    const p=player.position;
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
      }
      procession.update(dt,player.speed>.05);
      creek.time.value=motionTime;
      stage.update(dt,state.time,player,procession.root.children,reduced.matches,margin);
      materials.update(dt);
    }
    view.update(dt,player);
    lights.update(dt,player,camera);
  }
  function render(dt){
    post.enabled=!view.overview;
    post.setFocus(view.focus);
    post.render(dt);
  }
  update(0);
  render(0);
  hint.hidden=true;
  showInscription(document.querySelector('#inscription'),reduced.matches);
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
