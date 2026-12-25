import {carriedSedan} from '../../src/paper/actors/sedan.js';
import {rockLoad} from '../../src/paper/actors/rhythm.js';
import {attachSigns} from '../../src/scenes/06-city-street/signs.js';
import {gateLift} from '../../src/scenes/01-countryside/stage.js';
import {bindGestures} from '../../src/paper/actors/gestures.js';
import * as T from 'three';
import {createGLTFLoader} from '../../src/paper/core/gltf.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {spawnTownsfolk} from '../../src/paper/actors/townsfolk.js';
import {donkey,walker} from '../../src/scenes/01-countryside/caravan.js';
import {traveller} from '../../src/scenes/01-countryside/traveller.js';
import {points} from '../review/points.js';
import {createFoldInstance} from '../../src/paper/world/fold.js';
import {plantCutPaperTree} from '../../src/paper/actors/trees.js';
import {animateOxCart} from '../../src/paper/actors/vehicles.js';
import base from './labels.json';
import collection from './collection.json';
import {mergeCatalog,scripts} from './catalog.js';

const labels=mergeCatalog(base,collection);
const keyOf=a=>a.file+'/'+a.id;
const storageKey='bianjing.gallery.reviews.v1';
let reviews={};
try{
  const saved=JSON.parse(localStorage.getItem(storageKey));
  if(saved && typeof saved==='object'&&!Array.isArray(saved))reviews=saved;
}catch{}
const status=a=>reviews[keyOf(a)]?.state||'未检查';

const $=id=>document.getElementById(id);
const chapters=['共享库','郊外驴队','汴河码头','虹桥上下','沿河街市','城门内外','城内百业','小书生','上游参考'];
const sources=import.meta.glob(['/src/scenes/**/*.js','/src/paper/actors/collection.js','/src/paper/actors/sedan.js'],{query:'?raw',import:'default',eager:true});
const paper=new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:1});
const materials={paper:()=>paper};
const loader=createGLTFLoader();
const packages=Object.keys(labels);
const groups=[];
const wire=paper.clone();
wire.wireframe=true;
function classify(name,chapter,file){
  if(chapter>6||file.includes('townsfolk'))return '人物';
  if(/船|舟/.test(name))return '船只';
  if(/桥|楼|店|屋|院|亭|铺|廊|酒肆|茶肆|厢|城门|仓房|厅|水榭|舍|作坊|官署|宅门/.test(name))return '建筑';
  if(/车|轿/.test(name))return '车轿';
  if(/树|柳|松|花|草|苇|灌木/.test(name))return '植物';
  if(/袖|靴|蹄|尾$|牛头|马头|驴头|驴身/.test(name))return '零件';
  if(/骑马官人|北巷骑者/.test(name))return '人物';
  if(/牛|骆驼|驴|马/.test(name))return '动物';
  if(/人|夫|童|僧|夫|货郎|小贩|骑者|坐客|客|伙计|轿夫|骑|主|官|观者|书生|掌柜|民|扇人|押后/.test(name))return '人物';
  return '器物与组合';
}
async function read(file){
  const chapter=file.startsWith('shared')?0:file.startsWith('scenes')?Number(file.slice(7,9)):file==='scholar.glb'?7:8;
  const response=await fetch('/'+file);
  if(!response.ok)throw Error(file);
  const bytes=await response.arrayBuffer();
  const {scene}=await loader.parseAsync(bytes,'/');
  const script=collection[file]?.script||scripts[file];
  groups.push({chapter,file});

  return scene.children.map(node=>{
    const id=node.name,name=labels[file][id]||id;
    const meta=collection[file]?.items[id];
    const originalMaterials=new Set();
    let meshes=0,triangles=0;
    node.traverse(n=>{
      if(n.isMesh){originalMaterials.add(n.material);n.material=paper;meshes++;triangles+=(n.geometry.index||n.geometry.attributes.position).count/3}
    });
    if(chapter===6)attachSigns(node);
    const paths=Object.entries(sources).filter(([,code])=>code.includes("'"+id+"'")||code.includes('"'+id+'"')).map(([path])=>path.replace(/^\/src\/scenes\//,'').replace('/src/paper/actors/collection.js','02-wharf → paper/actors/collection.js'));
    return {node,id,file,name,scene,chapter,script,paths,meshes,triangles,size:bytes.byteLength,
      materialCount:originalMaterials.size,category:meta?.category||classify(name,chapter,file),
      point:meta?.point||points[file+'/'+id]};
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
  const beast=/^(donkey|loose|saddle)_body$/.test(a.id);
  const person=/^(drover|rear|host|porter|rider|passenger|bearer|guide|farmer)$/.test(a.id);
  const sedan=a.id==='black_sedan'||a.id==='sedan_bearer';
  const expandable=sedan || (a.chapter===1 && (beast||person));
  $('assembly').hidden=!expandable;
  if(expandable && $('assembly').getAttribute('aria-pressed')==='true'){
    if(sedan){
      const chair=carriedSedan({materials,
        vehiclesAssets:records.find(r=>r.id==='black_sedan').scene,
        townsfolkAssets:records.find(r=>r.id==='sedan_bearer').scene,
      });
      return {root:chair.root,animate:t=>chair.pose(t)};
    }
    const rig=beast?donkey(a.scene,materials,a.id.split('_')[0]):walker(a.scene,materials,a.id);
    rig.pose(0,0,0);
    return {root:rig.root,animate:t=>rig.pose(t*6,1,t)};
  }
  if(a.file.endsWith('townsfolk.glb')){
    const actor=spawnTownsfolk(a.scene,materials,a.id);
    // Walk, settle, then show the same standing trade gesture as in town.
    return {root:actor.root,animate:t=>{
      const pace=1-T.MathUtils.smoothstep(t%11,2.5,3.3)+T.MathUtils.smoothstep(t%11,10.2,11);
      actor.pose(6*t,pace,t);
    }};
  }
  if(a.file==='shared/trees.glb'){
    const root=plantCutPaperTree({add(){}},a.scene,materials,a.id,0,0);
    return {root};
  }
  if(a.chapter===7){
    const pivot=new T.Group(),root=new T.Group();
    const player=traveller({scene:a.scene},materials,root);
    player.teleport(player.position.x,player.position.z,0,1);
    const anchor=player.position.clone();
    pivot.add(root);root.position.copy(anchor).negate();
    return {root:pivot,animate:(_,dt)=>{player.update(dt,{x:0,z:1});player.position.copy(anchor)}};
  }
  const root=a.node.clone();
  if(a.file.endsWith('vehicles.glb')&&a.id.endsWith('ox_cart'))return {root,animate:t=>animateOxCart(root,t,1)};
  const gestures=bindGestures(root);
  if((a.chapter===2 && ['porter','townsfolk','peddler','tracker'].includes(a.id)) ||
     ['nb_porter','nb_pedestrian'].includes(a.id)){
    const pole=root.getObjectByName('peddler_pole'),grip=root.getObjectByName('peddler_arm_r');
    const legs=['l','r'].map(side=>root.getObjectByName(a.id+'_leg_'+side));
    return {root,animate:t=>{
      const swing=Math.sin(t*4.5)*.29;
      if(pole)rockLoad(pole,grip,t*4.5,1);
      legs[0].rotation.z=swing;
      legs[1].rotation.z=-swing;
      gestures?.(t);
    }};
  }
  return gestures?{root,animate:t=>gestures(t)}:{root};
}
let current,frame,actor,fold,playing=false,time=0,dirty=true;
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
  const subject=new T.Group();
  subject.add(actor.root);
  fold=createFoldInstance(subject,{tileId:keyOf(a)});
  fold.snap(1);
  $('foldControl').hidden=!fold.flaps.length;
  $('fold').value=100;
  const box=new T.Box3().setFromObject(subject,true);
  const dimensions=box.getSize(new T.Vector3());
  $('ruler').disabled=a.chapter===7;
  if(a.chapter!==7 && $('ruler').getAttribute('aria-pressed')==='true'){
    const reference=records.find(r=>r.chapter===7).node.clone();
    const refBox=new T.Box3().setFromObject(reference,true);
    reference.position.add(new T.Vector3(box.max.x+.14-refBox.min.x,box.min.y-refBox.min.y,box.getCenter(new T.Vector3()).z-refBox.getCenter(new T.Vector3()).z));
    subject.add(reference);
  }
  frame=mount(stage,subject);
  applyWire();
  const variants=records.filter(b=>b.file===a.file&&b.category===a.category);
  $('variants').replaceChildren(...variants.map(b=>new Option(b.name,b.id)));
  $('variants').value=a.id;
  $('variants').hidden=variants.length<2;
  $('variants').onchange=()=>{
    const next=variants.find(b=>b.id===$('variants').value);
    search.value='';
    $('state').value='';
    select(next);list();
  };
  $('verdict').value=status(a);
  $('memo').value=reviews[keyOf(a)]?.memo||'';
  time=0;pause();
  $('play').hidden=!actor.animate;
  $('title').textContent=a.name;
  $('subtitle').textContent=chapters[a.chapter]+'  /  '+a.category+'  ·  '+a.id;
  $('info').replaceChildren();
  function row(label,value){
    const div=document.createElement('div'),span=document.createElement('span');
    span.textContent=label;div.append(span,value);$('info').append(div);
  }
  row('原件几何',a.meshes+' 网格 · '+a.triangles.toLocaleString()+' 三角面 · '+a.materialCount+' 种材质');
  row('展示尺寸',dimensions.toArray().map(v=>v.toFixed(2)).join(' × ')+' 世界单位');
  row('模型包',a.file+' · '+(a.size/1048576).toFixed(2)+' MB');
  row('来源',a.script?'tools/blender/'+a.script+'.py':'Papertrails 原版参考');
  row('同名引用',a.paths.join('、')||'未检出直接引用');
  if(collection[a.file]){
    const locationPoint=({plum_vase:'04-02',drawers:'05-06',mortar:'05-01',lamps:'03-06',silk_front:'04-05',
      walking_staff:'01-08',load_donkey:'01-03',open_litter:'03-03'})[a.id]||a.point;
    const link=document.createElement('a');
    link.href='/tools/review/compare.html?find='+encodeURIComponent(a.id)+'#'+locationPoint;
    link.target='_blank';link.rel='noopener';
    link.textContent='实景定位 ↗';
    row('画卷',link);
  }
  if(a.point || (a.chapter>=1 && a.chapter<=6)){
    const point=a.point;
    const ref=point||('0'+a.chapter+(a.chapter<3?'-01':'-00'));
    const link=document.createElement('a');
    link.href='/tools/review/compare.html#'+ref;
    link.target='_blank';link.rel='noopener';
    link.textContent=(point?'局部对照':a.chapter<3?'章节起点':'章节全览')+' · '+ref+' ↗';
    row('原画',link);
  }
  camera.zoom=1;resize();
  // Some baked groups face west. Start on the side that shows the gesture.
  const westFacing=['wandering_monk','sw_porter','parked_sedan','nb_rider','nb_seated_folk','nb_porter','nb_pedestrian'];
  const wharfActor=a.chapter===2 && ['peddler','porter','patron','townsfolk','tracker'].includes(a.id);
  angle(wharfActor || westFacing.includes(a.id) ? 7 : a.id==='running_boy' ? 0 : 1);
  for(const btn of $('items').children)btn.classList.toggle('selected',btn.record===a);
  history.replaceState(null,'','#'+a.file+'/'+a.id);
}
function applyWire(){
  const mat=$('wire').getAttribute('aria-pressed')==='true'?wire:paper;
  actor.root.traverse(n=>{
    if(!n.isMesh)return;
    if(n.parent?.userData.inscription)n.visible=mat!==wire;
    else n.material=mat;
  });
  dirty=true;
}
function save(){
  const state=$('verdict').value,memo=$('memo').value;
  if(state==='未检查'&&!memo)delete reviews[keyOf(current)];
  else reviews[keyOf(current)]={state,memo};
  try{localStorage.setItem(storageKey,JSON.stringify(reviews))}
  catch{$('stats').textContent='浏览器无法保存，请导出记录'}
}
$('memo').oninput=save;
$('verdict').onchange=()=>{save();list()};
$('export').onclick=()=>{
  const a=document.createElement('a');
  a.download='汴京资产检查.json';
  a.href=URL.createObjectURL(new Blob([JSON.stringify(reviews,null,2)],{type:'application/json'}));
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
$('fold').oninput=()=>{
  pause();
  const progress=Number($('fold').value)/100;
  fold.snap(progress);
  if(current.id==='city_gate_tower')actor.root.scale.y=gateLift(progress);
  dirty=true;
};
for(const id of ['wire','ruler','assembly'])$(id).onclick=()=>{
  $(id).setAttribute('aria-pressed',String($(id).getAttribute('aria-pressed')!=='true'));
  if(id==='assembly')$(id).textContent=$(id).getAttribute('aria-pressed')==='true'?'查看单件':'查看组合';
  if(id==='wire')applyWire();else select(current);
};
const records=[];
const search=document.querySelector('input[type=search]');
function list(){
  observer.disconnect();
  $('items').replaceChildren();
  const key=search.value.trim().toLowerCase();
  const filtered=records.filter(a=>
    (!$('chapter').value||chapters[a.chapter]===$('chapter').value)&&
    (!$('category').value||a.category===$('category').value)&&
    (!$('state').value||status(a)===$('state').value)&&
    [a.name,a.id,a.file,a.script,a.point,...a.paths].join(' ').toLowerCase().includes(key));
  const exact=filtered.find(a=>a.id===key || a.name===key);
  if(exact)filtered.unshift(...filtered.splice(filtered.indexOf(exact),1));
  $('count').textContent=filtered.length?'共 '+filtered.length+' 项':'未找到匹配项';
  for(const a of filtered){
    const btn=document.createElement('button'),canvas=document.createElement('canvas');
    canvas.width=300;canvas.height=210;
    if(status(a)!=='未检查')btn.dataset.state=status(a);
    btn.record=canvas.record=a;
    btn.append(canvas,a.name);
    btn.classList.toggle('selected',current===a);
    btn.onclick=()=>select(a);
    btn.title=a.file+' / '+a.id;
    $('items').append(btn);observer.observe(canvas);
  }
  if(exact && current!==exact)select(exact);
  else if(filtered.length&&!filtered.includes(current))select(filtered[0]);
}
async function start(){
  for(let i=0;i<packages.length;i+=4){
    const batch=await Promise.all(packages.slice(i,i+4).map(read));
    records.push(...batch.flat());
  }
  records.sort((a,b)=>Number(b.chapter===0)-Number(a.chapter===0));
  $('state').onchange=list;
  $('stats').textContent=records.filter(a=>a.chapter===0).length+' 件共享模型 · '+records.length+' 个顶层节点 · '+groups.length+' 个模型包';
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
  select(records.find(a=>a.file+'/'+a.id===location.hash.slice(1))||records.find(a=>a.id==='child_drum')||records[0]);
  list();
  const item=$('items').querySelector('.selected');
  if(item)$('items').scrollTop=Math.max(0,item.getBoundingClientRect().top-$('items').getBoundingClientRect().top-8);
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
