import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {points} from '../tools/review/points.js';
import {checkImage} from '../tools/review/evidence.mjs';
import {shots} from '../tools/review/shots.js';
import {reviewCamera} from '../tools/review/live-view.js';

import {mergeCatalog} from '../tools/gallery/catalog.js';
const base=new URL('../',import.meta.url);
const files=async dir=>(await readdir(new URL(dir,base),{recursive:true})).map(p=>p.replaceAll('\\','/'));

test('展示馆登记覆盖正式 GLB 和顶层节点，关联原画的对象均存在',async()=>{
  const read=async file=>JSON.parse(await readFile(new URL('tools/gallery/'+file,base),'utf8'));
  const collection=await read('collection.json');
  const labels=mergeCatalog(await read('labels.json'),collection);
  const views=await files('doc/references/original/');
  for(const {items,script} of Object.values(collection)){
    await readFile(new URL('tools/blender/'+script+'.py',base));
    for(const {point} of Object.values(items)){
      assert.ok(views.some(v=>v.split('/').at(-1).startsWith(point)&&v.endsWith('.png')),point);
    }
  }
  const packages=(await files('public/')).filter(s=>s.endsWith('.glb'));
  assert.deepEqual(Object.keys(labels).sort(),packages.sort());
  const models=new Set();
  for(const path of packages){
    const glb=await readFile(new URL('public/'+path,base));
    const data=JSON.parse(glb.toString('utf8',20,20+glb.readUInt32LE(12)));
    const names=data.scenes[data.scene??0].nodes.map(i=>data.nodes[i].name);
    assert.deepEqual(names.sort(),Object.keys(labels[path]).sort(),path);
    for(const name of names)models.add(path+'/'+name);
  }
  for(const key of Object.keys(points))assert.ok(models.has(key),key);
});

test('已接入章节每处原画局部均有代表模型和可用的参考机位',async()=>{
  const ids=(await files('doc/references/original/')).flatMap(path=>{
    const m=path.match(/(?:^|\/)(0[1-6]-\d\d)(?:-|\.)/);
    return m && path.endsWith('.png') ? [m[1]] : [];
  });
  assert.deepEqual(new Set(Object.values(points)),new Set(ids.filter(id=>!id.endsWith('-00'))));
  for(const id of ids){
    const a=reviewCamera({id},1.5);
    const b=reviewCamera({id,zoom:2,overhead:true},1.5);
    assert.ok(a && b && Object.values(a).every(Number.isFinite),id);
    assert.ok(b.fov>0 && b.fov<a.fov && b.pitch>a.pitch,id);
  }
  for(const [index,x] of [-35.4,-70.4,-92.2,-132.2,-157.2].entries()){
    assert.equal(reviewCamera({id:'0'+(index+1)+'-09'},1.5).x,x);
  }
  assert.equal(reviewCamera({id:'07-00'},1.5),null);
});

test('城内百业六个机位各一张实图，与原画裁片同尺寸',async()=>{
  const refs='doc/references/original/06-city-street/';
  const path='doc/scenes/06-city-street/implementation/';
  const original=await files(refs);
  const current=(await files(path)).filter(n=>n.endsWith('.png'));
  assert.equal(current.length,6);
  for(let i=1;i<=6;i++){
    const id='06-0'+i;
    const {width,height}=shots[id];
    const file=original.find(n=>n.startsWith(id+'-') && n.endsWith('.png'));
    checkImage(await readFile(new URL(refs+file,base)),width,height);
    checkImage(await readFile(new URL(path+id+'.png',base)),width,height);
  }
});
