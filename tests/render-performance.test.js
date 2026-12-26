import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {Chapter,prunePropShadows} from '../src/paper/render/chapter.js';
import {createScrollWorld} from '../src/scroll-world.js';
import {paperStage} from '../src/scenes/01-countryside/stage.js';
import {createPerfHud} from '../src/paper/core/perf-hud.js';

test('远章暂停更新和矩阵遍历，接缝、预瞄与全景能唤醒',()=>{
  const firstRoot=new Chapter(),chapter=new Chapter(),actor=new T.Group();
  chapter.add(actor);
  let ticks=0;
  const paper={left:-80,right:10,top:-10,bottom:10};
  const scroll=createScrollWorld({paper,basePath:{bounds:paper},firstRoot});
  scroll.attachSegment({left:-110,chapter,update:()=>ticks++});
  function tick(x,view={}){
    scroll.setView(x,view);
    scroll.update(.01,1,{x});
    chapter.updateMatrixWorld(true);
  }
  actor.position.x=7;
  tick(0);
  assert.equal(ticks,0);
  assert.equal(actor.matrixWorld.elements[12],0);
  tick(0,{inFrame:box=>box.containsPoint(new T.Vector3(-90,0,0))});
  assert.equal(actor.matrixWorld.elements[12],7);
  tick(-80);
  assert(firstRoot.visible && chapter.visible);
  tick(0,{overview:true});
  assert(firstRoot.visible && chapter.visible);
  assert.equal(ticks,3);
});

test('收静的纸片不重复计算弹簧，跳转后能再次展开',()=>{
  const chapter=new Chapter(),stage=paperStage(new Chapter());
  const group=new T.Group(),flap=new T.Group();
  flap.userData.hinge=true;
  group.add(flap);
  const fold=stage.forChapter(chapter).add(group,'house');
  let calls=0;
  const advance=fold.update;
  fold.update=dt=>{calls++;advance(dt)};
  const tick=()=>stage.update(1/60,1,{position:new T.Vector3()},[]);
  chapter.visible=false;
  tick();
  assert.equal(calls,0);
  chapter.visible=true;
  tick();
  assert.equal(calls,1);
  assert.equal(fold.target,1);
});

test('只有按展开尺寸判断为微小的装饰道具才去除投影',()=>{
  const root=new Chapter(),hinge=new T.Group();
  root.add(hinge);
  hinge.userData.hinge=true;
  hinge.scale.z=.045;
  function prop(id,size){
    const mesh=new T.Mesh(new T.BoxGeometry(.03,.03,size));
    mesh.castShadow=true;
    mesh.userData.prototypeId=id;
    hinge.add(mesh);
    return mesh;
  }
  const cup=prop('tea_cup',.08),big=prop('woven_basket',.35),hand=prop('hand',.05);
  prunePropShadows(root);
  assert(!cup.castShadow && big.castShadow && hand.castShadow);
});

test('批次保留局部铰链、可见性与逐件投影，绘后仍以原物体拾取',()=>{
  const chapter=new Chapter(),arm=new T.Group(),geo=new T.BoxGeometry();
  geo.setAttribute('color',new T.Float32BufferAttribute(new Float32Array(geo.attributes.position.count*3),3));
  const plain=new T.MeshLambertMaterial();
  const materials={paper:opts=>opts?new T.MeshLambertMaterial():plain};
  const a=new T.Mesh(geo,plain),b=new T.Mesh(geo,plain);
  a.receiveShadow=b.receiveShadow=true;
  a.name='joint';
  a.castShadow=true;
  arm.add(a);
  b.position.x=2;
  chapter.add(arm,b);
  chapter.batchPaper(materials);
  arm.position.x=1;
  const bounds=new T.Box3().setFromObject(chapter);
  chapter.beginFrame(false);
  const [batch]=chapter.batches;
  assert.equal(batch.geometry.attributes.position.count,geo.attributes.position.count);
  assert.equal(batch.getMatrixAt(0,new T.Matrix4()).elements[12],1);
  assert.equal(a.layers.mask,0);
  const camera=new T.PerspectiveCamera();
  batch.onBeforeShadow({},batch,camera,camera,batch.geometry,batch.material);
  assert(batch.getVisibleAt(0) && !batch.getVisibleAt(1));
  batch.onAfterShadow();
  assert(batch.getVisibleAt(1));
  chapter.endFrame();
  assert.equal(chapter.getObjectByName('joint'),a);
  assert.equal(a.parent,arm);
  assert(new T.Box3().setFromObject(chapter).equals(bounds));
  const ray=new T.Raycaster(new T.Vector3(1,0,4),new T.Vector3(0,0,-1));
  assert.equal(ray.intersectObject(chapter)[0].object,a);
  arm.visible=false;
  chapter.beginFrame(true);
  assert(!batch.getVisibleAt(0));
  chapter.endFrame();
  chapter.dispose();
});

test('?fps 每帧仅清零一次，退出后恢复自动清零',t=>{
  globalThis.location={search:'?fps'};
  globalThis.document={createElement:()=>({style:{},setAttribute(){},remove(){}}),body:{append(){}}};
  t.after(()=>{delete globalThis.location;delete globalThis.document});
  const info={autoReset:true,render:{},reset(){this.render.calls=0}};
  const hud=createPerfHud({renderer:{info}});
  assert(!info.autoReset);
  hud.beginFrame();
  info.render.calls+=100;
  info.render.calls++;
  hud.sample();
  assert.equal(info.render.calls,101);
  hud.beginFrame();
  assert.equal(info.render.calls,0);
  hud.dispose();
  assert(info.autoReset);
});
