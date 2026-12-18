import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {spawnTownsfolk} from '../../src/paper/actors/townsfolk.js';
import {traveller} from '../../src/scenes/01-countryside/traveller.js';
import {points} from '../review/points.js';
import labels from './labels.json';

const $=id=>document.getElementById(id);
const chapters=['共享库','郊外驴队','汴河码头','虹桥上下','沿河街市','城门内外','小书生','上游参考'];
const scripts={
  "scenes/01-countryside/paper.glb": "countryside",
  "scenes/02-wharf/paper.glb": "wharf",
  "scenes/03-rainbow-bridge/bridge.glb": "rainbow_bridge",
  "scenes/03-rainbow-bridge/drama.glb": "bridge_drama",
  "scenes/03-rainbow-bridge/east_north.glb": "bridge_east_north",
  "scenes/03-rainbow-bridge/west_south.glb": "bridge_west_south",
  "scenes/04-riverside-market/east_cailou.glb": "market_east_cailou",
  "scenes/04-riverside-market/mansion_west.glb": "market_mansion_west",
  "scenes/04-riverside-market/riverbend_teahouse.glb": "market_riverbend_teahouse",
  "scenes/04-riverside-market/wheelwright_carts.glb": "market_wheelwright_carts",
  "scenes/05-city-gate/city_gate.glb": "gate_tower",
  "scenes/05-city-gate/inner_camels.glb": "gate_inner_camels",
  "scenes/05-city-gate/moat_east.glb": "gate_moat_east",
  "scholar.glb": "scholar",
  "shared/townsfolk.glb": "townsfolk",
  "shared/trees.glb": "trees",
  "shared/vehicles.glb": "vehicles"
};
const sources=import.meta.glob('/src/scenes/**/*.js',{query:'?raw',import:'default',eager:true});
const paper=new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:1});
const materials={paper:()=>paper};
const loader=new GLTFLoader();
const packages=Object.keys(labels);
const groups=[];
function classify(name,chapter,file){
  if(chapter>5||file.includes('townsfolk'))return '人物';
  if(/船|舟/.test(name))return '船只';
  if(/桥|楼|店|屋|院|亭|铺|廊|酒肆|茶肆|厢|城门|仓房|厅|水榭|舍|作坊|官署|宅门/.test(name))return '建筑';
  if(/车|轿/.test(name))return '车轿';
  if(/树|柳|松|花|草|苇|灌木/.test(name))return '植物';
  if(/袖|靴|蹄|尾$|牛头|马头|驴头|驴身/.test(name))return '零件';
  if(/骑马官人/.test(name))return '人物';
  if(/牛|骆驼|驴|马/.test(name))return '动物';
  if(/人|夫|童|僧|夫|货郎|骑者|坐客|客|伙计|轿夫|骑|主|官|观者|书生|掌柜|民|扇人|押后/.test(name))return '人物';
  return '器物与组合';
}
async function read(file){
  const chapter=file.startsWith('shared')?0:file.startsWith('scenes')?Number(file.slice(7,9)):file==='scholar.glb'?6:7;
  const response=await fetch('/'+file);
  if(!response.ok)throw Error(file);
  const bytes=await response.arrayBuffer();
  const {scene}=await loader.parseAsync(bytes,'/');
  const script=scripts[file];
  groups.push({chapter,file});
  scene.traverse(n=>{if(n.isMesh)n.material=paper});
  return scene.children.map(node=>{
    const id=node.name,name=labels[file][id]||id;
    let meshes=0,triangles=0;
    node.traverse(n=>{
      if(n.isMesh){meshes++;triangles+=(n.geometry.index||n.geometry.attributes.position).count/3}
    });
    return {node,id,file,name,scene,chapter,script,meshes,triangles,size:bytes.byteLength,category:classify(name,chapter,file)};
  });
}
const renderer=new T.WebGLRenderer({alpha:true,antialias:true});
$('viewer').append(renderer.domElement);
const camera=new T.OrthographicCamera(-1,1,1,-1,.001,1000);
const controls=new OrbitControls(camera,renderer.domElement);
controls.enablePan=false;
controls.minZoom=.35;
controls.maxZoom=9;
const makeScene=()=>{
  const scene=new T.Scene();
  const light=new T.DirectionalLight(0xfff3dc,1.9);
  light.position.set(3,6,5);
  scene.add(light,new T.HemisphereLight(0xfffcf4,0xffebdd,2));
  return scene;
};
const stage=makeScene(),studio=makeScene();
const thumbCam=camera.clone();
const thumbRenderer=new T.WebGLRenderer({alpha:true,antialias:true});
thumbRenderer.setSize(300,210,false);
function mount(scene,model){
  const root=new T.Group();
  root.add(model);
  scene.add(root);
  const box=new T.Box3().setFromObject(root,true);
  root.position.copy(box.getCenter(new T.Vector3())).negate();
  return {root,radius:Math.max(.01,box.getSize(new T.Vector3()).length()*.5)};
}
function fit(cam,r,ratio){
  const h=r*1.06/Math.min(1,ratio);
  Object.assign(cam,{left:-h*ratio,right:h*ratio,top:h,bottom:-h});
  cam.updateProjectionMatrix();
}
const observer=new IntersectionObserver(entries=>{
  for(const {target,isIntersecting} of entries)if(isIntersecting){
    observer.unobserve(target);
    const {root,radius}=mount(studio,target.record.node.clone());
    fit(thumbCam,radius,300/210);
    thumbCam.position.set(.55,.37,1).setLength(radius*3);
    thumbCam.lookAt(0,0,0);
    thumbRenderer.render(studio,thumbCam);
    target.getContext('2d').drawImage(thumbRenderer.domElement,0,0);
    studio.remove(root);
  }
},{root:$('items')});
function inspect(a){
  if(a.file.endsWith('townsfolk.glb')){
    const actor=spawnTownsfolk(a.scene,materials,a.id);
    return {root:actor.root,animate:t=>actor.pose(t*6,1,t)};
  }
  if(a.chapter===6){
    const pivot=new T.Group(),root=new T.Group();
    const player=traveller({scene:a.scene},materials,root);
    player.teleport(player.position.x,player.position.z,0,1);
    const anchor=player.position.clone();
    pivot.add(root);root.position.copy(anchor).negate();
    return {root:pivot,animate:(_,dt)=>{player.update(dt,{x:0,z:1});player.position.copy(anchor)}};
  }
  const root=a.node.clone();
  if(a.id==='tracker')return {root,animate:t=>{
    const swing=Math.sin(t*2.6)*.28;
    root.getObjectByName('tracker_leg_l').rotation.z=swing;
    root.getObjectByName('tracker_leg_r').rotation.z=-swing;
  }};
  return {root};
}
let current,frame,actor,playing=false,time=0,dirty=true;
function resize(){
  const {clientWidth:w,clientHeight:h}=$('viewer');
  renderer.setPixelRatio(Math.min(2,devicePixelRatio));
  renderer.setSize(w,h,false);
  if(frame)fit(camera,frame.radius,w/h);
  dirty=true;
}
new ResizeObserver(resize).observe($('viewer'));
function angle(i){
  camera.position.set(Math.sin(i*Math.PI/4),.24,Math.cos(i*Math.PI/4)).setLength(frame.radius*3);
  controls.update();dirty=true;
}
function pause(){
  playing=false;
  $('play').textContent='播放动作';
}
function select(a){
  if(frame)stage.remove(frame.root);
  current=a;
  actor=inspect(a);
  frame=mount(stage,actor.root);
  time=0;pause();
  $('play').hidden=!actor.animate;
  $('title').textContent=a.name;
  $('subtitle').textContent=chapters[a.chapter]+'  /  '+a.category+'  ·  '+a.id;
  const paths=Object.entries(sources).filter(([,code])=>code.includes("'"+a.id+"'")||code.includes('"'+a.id+'"')).map(([path])=>path.slice(12));
  $('info').replaceChildren();
  function row(label,value){
    const div=document.createElement('div'),span=document.createElement('span');
    span.textContent=label;div.append(span,value);$('info').append(div);
  }
  row('几何',a.meshes+' 网格 · '+a.triangles.toLocaleString()+' 三角面');
  row('模型包',a.file+' · '+(a.size/1048576).toFixed(2)+' MB');
  row('来源',a.script?'tools/blender/'+a.script+'.py':'Papertrails 原版参考');
  row('同名引用',paths.join('、')||'未检出直接引用');
  if(a.chapter>=1 && a.chapter<=5){
    const point=points[a.file+'/'+a.id];
    const ref=point||('0'+a.chapter+(a.chapter<3?'-01':'-00'));
    const link=document.createElement('a');
    link.href='/tools/review/compare.html#'+ref;
    link.target='_blank';link.rel='noopener';
    link.textContent=(point?'局部对照':a.chapter<3?'章节起点':'章节全览')+' · '+ref+' ↗';
    row('原画',link);
  }
  camera.zoom=1;resize();angle(1);
  for(const btn of $('items').children)btn.classList.toggle('selected',btn.record===a);
  history.replaceState(null,'','#'+a.file+'/'+a.id);
}
const records=[];
const search=document.querySelector('input');
function list(){
  observer.disconnect();
  $('items').replaceChildren();
  const key=search.value.trim().toLowerCase();
  const filtered=records.filter(a=>
    (!$('chapter').value||chapters[a.chapter]===$('chapter').value)&&
    (!$('category').value||a.category===$('category').value)&&
    [a.name,a.id,a.file,a.script].join(' ').toLowerCase().includes(key));
  $('count').textContent=filtered.length?'共 '+filtered.length+' 项':'未找到匹配项';
  for(const a of filtered){
    const btn=document.createElement('button'),canvas=document.createElement('canvas');
    canvas.width=300;canvas.height=210;
    btn.record=canvas.record=a;
    btn.append(canvas,a.name);
    btn.classList.toggle('selected',current===a);
    btn.onclick=()=>select(a);
    btn.title=a.file+' / '+a.id;
    $('items').append(btn);observer.observe(canvas);
  }
  if(filtered.length&&!filtered.includes(current))select(filtered[0]);
}
async function start(){
  for(const file of packages)records.push(...await read(file));
  $('stats').textContent=records.length+' 个顶层节点 · '+groups.length+' 个模型包';
  for(const [id,title,items] of [['chapter','全部来源',chapters],['category','全部类别',new Set(records.map(a=>a.category))]]){
    $(id).add(new Option(title,''));
    for(const item of items)$(id).add(new Option(item,item));
    $(id).onchange=list;
  }
  search.oninput=list;
  $('layout').onclick=()=>{$('layout').textContent=$('items').classList.toggle('list')?'网格':'列表'};
  for(const [i,name] of ['正','右前','右','右后','背','左后','左','左前'].entries()){
    const btn=document.createElement('button');
    btn.textContent=name;btn.onclick=()=>angle(i);
    $('angles').append(btn);
  }
  $('play').onclick=()=>{if(playing)pause();else{playing=true;$('play').textContent='暂停动作'}};
  $('spin').onclick=()=>{$('spin').setAttribute('aria-pressed',String(controls.autoRotate=!controls.autoRotate))};
  $('reset').onclick=()=>{controls.autoRotate=false;$('spin').setAttribute('aria-pressed','false');select(current)};
  select(records.find(a=>a.file+'/'+a.id===location.hash.slice(1))||records.find(a=>a.id==='rainbow_bridge')||records[0]);
  list();
  controls.addEventListener('change',()=>dirty=true);
  let last=0;
  renderer.setAnimationLoop(now=>{
    const dt=Math.min(.05,(now-last)/1000);last=now;
    if(playing){time+=dt;actor.animate(time,dt);dirty=true}
    controls.update(dt);
    if(dirty){renderer.render(stage,camera);dirty=false}
  });
}
start().catch(error=>{$('title').textContent='加载失败';$('stats').textContent=error.message;console.error(error)});
