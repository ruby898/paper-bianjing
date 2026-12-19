import collection from '../gallery/collection.json';
import {points} from './points.js';
import {regions} from '../../doc/references/original/regions.json';

// Read chapter titles from the existing scene index. Only request the selected PNG.
const chapters=['郊外驴队','汴河码头','虹桥上下','沿河街市','城门内外','城内百业'];
const names=new Map(regions.map(r=>[r.id,r.name]));
const indices=import.meta.glob('/doc/scenes/*/README.md',{query:'?raw',import:'default',eager:true});
for(const markdown of Object.values(indices)){
  for(const line of markdown.split('\n')){
    const match=line.match(/^\|\s*`(\d\d-\d\d)`\s*\|([^|]+)/);
    if(match)names.set(match[1],match[2].trim());
  }
}
function byPoint(paths){
  return Object.fromEntries(Object.keys(paths).sort().flatMap(path=>{
    const key=path.match(/\/(\d\d-\d\d)(?:-|\.)/);
    return key?[[key[1],path]]:[];
  }));
}
const originals=byPoint(import.meta.glob('/doc/references/original/**/*.png',{query:'?url'}));
const stills=byPoint(import.meta.glob('/doc/scenes/*/implementation/*.png',{query:'?url'}));
const ids=Object.keys(originals);
const $=selector=>document.querySelector(selector);
const frame=$('iframe');
const pressed=(el,value)=>el.setAttribute('aria-pressed',String(value));
const chapterOf=id=>Number(id.slice(0,2));
let id,mode='pair',source='archive',ready=false,dx=0,dz=0,overhead=false;
let timer,playing=false,seam='';
const requestedModel=new URLSearchParams(location.search).get('find');
let target=null;
for(const [file,pkg] of Object.entries(collection)){
  if(Object.hasOwn(pkg.items,requestedModel)){
    target={file,id:requestedModel,name:pkg.items[requestedModel].name};
    source='live';
  }
}
const cameraKey=()=> 'bianjing.view.v1.'+(target?.id||seam||id);
const cameraPose=()=>({overhead,dx,dz,yaw:+$('#yaw').value,tilt:+$('#tilt').value,zoom:Number($('#zoom').value)});
function restore(){
  reset();
  try{
    const data=JSON.parse(localStorage.getItem(cameraKey()));
    if(!data)return;
    dx=Number(data.dx)||0;dz=Number(data.dz)||0;
    overhead=!!data.overhead;
    pressed($('#overhead'),overhead);
    for(const key of ['yaw','tilt','zoom'])$('#'+key).value=data[key];
    $('#save').textContent='机位已保存';
  }catch{}
}

function requestView(){
  if(!ready || frame.hidden)return;
  $('#result').textContent='取景中…';
  frame.contentWindow.postMessage({
    type:'compare-view',id:seam||id,find:target?.id,playing,...cameraPose(),
    plants:$('#plants').checked,people:$('#people').checked,buildings:$('#buildings').checked,blocked:$('#blocked').checked
  },location.origin);
}
window.addEventListener('message',event=>{
  if(event.origin!==location.origin || event.source!==frame.contentWindow || !event.data)return;
  const data=event.data;
  if(data.type==='compare-ready'){
    ready=true;
    clearTimeout(timer);
    requestView();
  }else if(data.id===(seam||id) && !frame.hidden){
    if(data.type==='compare-shown'){
      $('#result').textContent=seam?'实时取景 · 章节接缝':'实时取景 · 参考机位';
      const m=data.stats;
      if(m)$('#metrics').textContent=m.calls+' 次绘制 · '+m.triangles.toLocaleString()+' 三角面 · '+m.geometries+' 几何体 · '+m.textures+' 纹理 · '+m.stock.length+' 种共享物件';
      $('#metrics').title=m?.stock.join('、')||'';
      if(target)$('#result').textContent=m?.stock.includes(target.id)?'实景定位 · '+target.name:'当前镜头未显示目标';
    }
    if(data.type==='compare-error')$('#result').textContent='取景失败，请重试';
  }
});
function updateDisplay(){
  const single=mode==='single',live=source==='live'&&!single;
  for(const key of ['pair','overlay','single'])pressed($('#'+key),key===mode);
  for(const key of ['archive','live'])pressed($('#'+key),key===source&&!single);
  $('#stage').className=mode;
  $('#render').hidden=single;
  $('#blend').hidden=mode!=='overlay';
  $('#camera').hidden=!live;
  $('#still').hidden=live||single;
  frame.hidden=!live;
  $('#caption').textContent=live?'纸上汴京':'归档实图';
  $('#note').textContent=
    !stills[id]?'此处暂无归档实图。实时取景用于核对布局，机位需另行校准。':
    chapterOf(id)===2?'第二章归档为旧图，模型调整后需复拍。':'已有当前机位归档实图。';
  if(target && live)$('#note').textContent='红框标出离参考机位最近的一件。可切换俯视或隐藏遮挡物。';
  if(seam)$('#note').textContent='原画取自接缝邻近画段。右侧镜头跨越两章，便于核对道路和水岸。';
  if(live){
    if(!frame.hasAttribute('src')){
      $('#result').textContent='载入场景…';
      frame.src='/?compare=1';
      timer=setTimeout(()=>{if(!ready)$('#result').textContent='场景未就绪，请检查 WebGL 2 支持';},30000);
    }else requestView();
  }else{
    if(ready)frame.contentWindow.postMessage({type:'compare-view',stop:true},location.origin);
    $('#metrics').textContent='';
    $('#result').textContent=chapterOf(id)===2?'旧图 · 待复拍':'';
    if(!single)$('#still').src=stills[id];
  }
}
function reset(){
  $('#save').textContent='记住机位';
  dx=dz=0;
  overhead=false;
  pressed($('#overhead'),false);
  $('#zoom').value='1';
  $('#yaw').value=$('#tilt').value='0';
}
function select(key,joint=''){
  if(!ids.includes(key))return;
  if(id && target){
    target=null;
    history.replaceState(null,'',location.pathname);
  }
  id=key;
  seam=joint;
  for(const btn of $('#seams').children)pressed(btn,btn.dataset.joint===seam);
  restore();
  const chapter=chapterOf(id);
  history.replaceState(null,'','#'+(seam||id));
  $('nav').querySelectorAll('button').forEach((button,i)=>pressed(button,i+1===chapter));
  $('select').replaceChildren(...ids.filter(k=>chapterOf(k)===chapter).map(k=>new Option(k+'　'+(names.get(k)||'全章总览'),k)));
  $('select').value=id;
  $('#prev').disabled=id===ids[0];
  $('#next').disabled=id===ids.at(-1);
  $('#archive').disabled=!!seam||!stills[id];
  if(!stills[id])source='live';
  const model=target?target.file+'/'+target.id:Object.keys(points).find(key=>points[key]===id);
  $('#model').hidden=!model;
  if(model)$('#model').href='/tools/gallery/#'+model;
  $('#reference').href=originals[id];
  $('#size').textContent='';
  const img=$('#original');
  img.onload=()=>{
    $('#size').textContent=img.naturalWidth+' × '+img.naturalHeight;
    $('#stage').style.setProperty('--aspect',img.naturalWidth/img.naturalHeight);
    requestAnimationFrame(requestView);
  };
  img.onerror=()=>$('#size').textContent='原画载入失败';
  img.src=originals[id];
  updateDisplay();
}
$('#still').onerror=()=>$('#result').textContent='归档图载入失败';
chapters.forEach((name,i)=>{
  const button=document.createElement('button');
  button.textContent=name;
  button.onclick=()=>select(ids.find(k=>chapterOf(k)===i+1));
  $('nav').append(button);
});
$('select').onchange=e=>select(e.target.value);
$('#prev').onclick=()=>select(ids[ids.indexOf(id)-1]);
$('#next').onclick=()=>select(ids[ids.indexOf(id)+1]);
for(const key of ['pair','overlay','single'])$('#'+key).onclick=()=>{mode=key;updateDisplay()};
for(const key of ['archive','live'])$('#'+key).onclick=()=>{
  source=key;
  if(mode==='single')mode='pair';
  updateDisplay();
};
$('#alpha').oninput=e=>{
  $('#stage').style.setProperty('--alpha',e.target.value/100);
  $('output').textContent=e.target.value+'%';
};
for(const key of ['zoom','yaw','tilt'])$('#'+key).oninput=requestView;
$('#overhead').onclick=e=>{overhead=!overhead;pressed(e.target,overhead);requestView()};
$('#reset').onclick=()=>{
  try{localStorage.removeItem(cameraKey())}catch{}
  reset();requestView();
};
$('#save').onclick=()=>{
  try{
    localStorage.setItem(cameraKey(),JSON.stringify(cameraPose()));
    $('#save').textContent='机位已保存';
  }catch{$('#save').textContent='无法保存'}
};
$('#motion').onclick=()=>{
  playing=!playing;
  $('#motion').textContent=playing?'冻结动作':'播放动作';
  pressed($('#motion'),playing);
  requestView();
};
for(const input of document.querySelectorAll('#layers input'))input.onchange=requestView;
$('#camera').addEventListener('input',e=>{
  if(e.target.type==='range')$('#save').textContent='记住机位';
});
$('#camera').addEventListener('click',e=>{
  if(e.target.matches('#overhead,[data-dx],[data-dz]'))$('#save').textContent='记住机位';
});
for(const button of document.querySelectorAll('[data-dx],[data-dz]')){
  button.onclick=()=>{
    dx+=Number(button.dataset.dx||0);
    dz+=Number(button.dataset.dz||0);
    requestView();
  };
}
const requested=location.hash.slice(1);
const seams={'01-09':'01-06','02-09':'02-04','03-09':'04-01','04-09':'04-08','05-09':'05-06'};
for(const [joint,ref] of Object.entries(seams)){
  const button=document.createElement('button');
  const n=chapterOf(joint);
  button.textContent=n+'–'+(n+1);
  button.dataset.joint=joint;
  button.onclick=()=>{source='live';mode='pair';select(ref,joint)};
  $('#seams').append(button);
  if(requested===joint)button.click();
}
if(!seam)select(ids.includes(requested)?requested:ids[0]);
