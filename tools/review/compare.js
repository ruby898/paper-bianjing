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
let timer;

function requestView(){
  if(!ready || frame.hidden)return;
  $('#result').textContent='取景中…';
  frame.contentWindow.postMessage({
    type:'compare-view',id,chapter:chapterOf(id),overhead,dx,dz,yaw:+$('#yaw').value,tilt:+$('#tilt').value,zoom:Number($('#zoom').value)
  },location.origin);
}
window.addEventListener('message',event=>{
  if(event.origin!==location.origin || event.source!==frame.contentWindow || !event.data)return;
  const data=event.data;
  if(data.type==='compare-ready'){
    ready=true;
    clearTimeout(timer);
    requestView();
  }else if(data.id===id && !frame.hidden){
    if(data.type==='compare-shown')$('#result').textContent='实时取景 · 参考机位';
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
  $('#note').textContent=chapterOf(id)===6?'第六章尚未接入，当前仅展示原画。':
    !stills[id]?'此处暂无归档实图。实时取景用于核对布局，机位需另行校准。':
    chapterOf(id)===2?'第二章归档为旧图，模型调整后需复拍。':'第一章已有归档实图。';
  if(live){
    if(!frame.hasAttribute('src')){
      $('#result').textContent='载入场景…';
      frame.src='/?compare=1';
      timer=setTimeout(()=>{if(!ready)$('#result').textContent='场景未就绪，请检查 WebGL 2 支持';},30000);
    }else requestView();
  }else{
    $('#result').textContent=chapterOf(id)===2?'旧图 · 待复拍':'';
    if(!single)$('#still').src=stills[id];
  }
}
function reset(){
  dx=dz=0;
  overhead=false;
  pressed($('#overhead'),false);
  $('#zoom').value='1';
  $('#yaw').value=$('#tilt').value='0';
}
function select(key){
  if(!ids.includes(key))return;
  if(id && chapterOf(id)===6 && chapterOf(key)!==6) mode="pair";
  id=key;
  reset();
  const chapter=chapterOf(id);
  history.replaceState(null,'','#'+id);
  $('nav').querySelectorAll('button').forEach((button,i)=>pressed(button,i+1===chapter));
  $('select').replaceChildren(...ids.filter(k=>chapterOf(k)===chapter).map(k=>new Option(k+'　'+(names.get(k)||'全章总览'),k)));
  $('select').value=id;
  $('#prev').disabled=id===ids[0];
  $('#next').disabled=id===ids.at(-1);
  $('#archive').disabled=!stills[id];
  $('#live').disabled=$('#pair').disabled=$('#overlay').disabled=chapter===6;
  if(chapter===6)mode='single';
  if(!stills[id])source='live';
  const model=Object.keys(points).find(key=>points[key]===id);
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
$('#reset').onclick=()=>{reset();requestView()};
for(const button of document.querySelectorAll('[data-dx],[data-dz]')){
  button.onclick=()=>{
    dx+=Number(button.dataset.dx||0);
    dz+=Number(button.dataset.dz||0);
    requestView();
  };
}
const requested=location.hash.slice(1);
select(ids.includes(requested)?requested:ids[0]);
