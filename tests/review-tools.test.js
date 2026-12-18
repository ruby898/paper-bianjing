import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {points} from '../tools/review/points.js';
import {reviewCamera} from '../tools/review/live-view.js';

const base=new URL('../',import.meta.url);
const files=async dir=>(await readdir(new URL(dir,base),{recursive:true})).map(p=>p.replaceAll('\\','/'));

test('展示馆登记覆盖正式 GLB 和顶层节点，关联原画的对象均存在',async()=>{
  const labels=JSON.parse(await readFile(new URL('tools/gallery/labels.json',base),'utf8'));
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
    const m=path.match(/(?:^|\/)(0[1-5]-\d\d)(?:-|\.)/);
    return m && path.endsWith('.png') ? [m[1]] : [];
  });
  assert.deepEqual(new Set(Object.values(points)),new Set(ids.filter(id=>!id.endsWith('-00'))));
  for(const id of ids){
    const a=reviewCamera({id},1.5);
    const b=reviewCamera({id,zoom:2,overhead:true},1.5);
    assert.ok(a && b && Object.values(a).every(Number.isFinite),id);
    assert.ok(b.fov>0 && b.fov<a.fov && b.pitch>a.pitch,id);
  }
  assert.equal(reviewCamera({id:'06-00'},1.5),null);
});
