import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Scene, Vector3, MeshBasicMaterial } from 'three';
import { paperStage } from '../src/scenes/01-countryside/stage.js';
import { traveller } from '../src/scenes/01-countryside/traveller.js';
import { path as eastPath } from '../src/scenes/01-countryside/route.js';
import { paper as eastPaper, road as eastRoad } from '../src/scenes/01-countryside/terrain.js';
import { createScrollWorld } from '../src/scroll-world.js';
import { SEAM_X, WHARF_LEFT, road as wharfRoad, northBank, southBank, dryLand, createWharfPath } from '../src/scenes/02-wharf/terrain.js';
import { buildWharf } from '../src/scenes/02-wharf/wharf.js';

async function load(file){
  const bytes=await readFile(new URL('../public/'+file,import.meta.url));
  return new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
}

const sharedGltf=await load('scenes/01-countryside/paper.glb');
const wharfGltf=await load('scenes/02-wharf/paper.glb');
const scholar=await load('scholar.glb');
const mat=new MeshBasicMaterial();
const materials={paper:()=>mat};

test('第二章接缝道路连续、汴河水面禁行、所有泊船不穿岸',()=>{
  assert.ok(Math.abs(wharfRoad(SEAM_X)-eastRoad(SEAM_X))<1e-3,'接缝主路连续');
  const world=new Scene();
  const stage=paperStage(world);
  const wPath=createWharfPath();
  const wharf=buildWharf({gltfScene:wharfGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path:wPath});
  assert.ok(wharf.boatsInWater(),'所有船只均位于汴河水面内且不穿岸');
  assert.ok(wharf.boats.some(b=>b.name==='skiff_wharf') && wharf.boats.some(b=>b.name==='skiff_open'),'南岸应同时包含带篷倒水泊舟与敞口小划子');
  const scull=wharf.boats.find(b=>b.name==='barge_scull');
  let rowers=0;
  scull.obj.traverse(o=>{if(o.name.startsWith('barge_scull_rower_') && o.name.endsWith('_body'))rowers++;});
  assert.equal(rowers,7,'河心摇橹大船船尾应有 7 名齐力摇橹的船工');
  assert.ok(wharfGltf.scene.getObjectByName('pav_interior'),'临水高脚水榭应包含亭内桌椅与茶客');
  // Main road from seam to west end stays on dry walkable land.
  for(let x=SEAM_X;x>=WHARF_LEFT+1;x-=1.5){
    const z=wharfRoad(x);
    assert.ok(dryLand(x,z)>0.4,`主路(${x.toFixed(1)},${z.toFixed(1)})应远离河岸`);
    assert.ok(wPath.isWalkable(x,z),`主路(${x.toFixed(1)},${z.toFixed(1)})应可通行`);
  }
  // Mid-river points are unwalkable water.
  for(const [x,z] of [[-44,5.5],[-54,4.5],[-64,2.5],[-72,3.0]]){
    assert.ok(dryLand(x,z)<0,'河心应为水域');
    assert.equal(wPath.isWalkable(x,z),false,'河心不可走');
    assert.equal(wPath.surfaceAt(x,z),'water');
  }
});

test('纤绳依次穿过全部五名纤夫挂点并紧扣大船桅顶，街市行人持续移动',()=>{
  const world=new Scene();
  const stage=paperStage(world);
  const wPath=createWharfPath();
  const wharf=buildWharf({gltfScene:wharfGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path:wPath});
  assert.equal(wharf.trackers.length,5);
  const [rear,next,third]=wharf.trackers;
  assert.ok(rear.baseX-next.baseX > 1.5*(next.baseX-third.baseX));
  const hookPos=new Vector3(), mastPos=new Vector3();
  const walkerStart=wharf.walkers.map(w=>w.obj.position.clone());
  for(const t of [0, 1.2, 3.7, 6.4]){
    wharf.update(1.2,t);
    world.updateMatrixWorld(true);
    for(let i=0;i<wharf.trackers.length;i++){
      const tr=wharf.trackers[wharf.trackers.length-1-i];
      tr.hook.getWorldPosition(hookPos);
      assert.ok(wharf.towline.points[i].distanceTo(hookPos)<1e-4,`t=${t} 纤绳应穿过第${i+1}名纤夫挂点`);
    }
    wharf.towline.mastTop.getWorldPosition(mastPos);
    assert.ok(wharf.towline.points.at(-1).distanceTo(mastPos)<1e-4,`t=${t} 纤绳东端应紧扣大船桅顶`);
  }
  assert.ok(wharf.walkers.every((w,i)=>w.obj.position.distanceTo(walkerStart[i])>.05),'全部街市行人及脚夫均应移动');
});

test('分段按需加载并跨接缝走到汴河纤夫旁，折返郊外不跳景',async ()=>{
  const world=new Scene();
  const stage=paperStage(world);
  let loadCalls=0;
  const scroll=createScrollWorld({
    seamX:eastPaper.left,
    paper:eastPaper,
    basePath:eastPath,
    async loadNext(){
      loadCalls++;
      const wPath=createWharfPath();
      const wharf=buildWharf({gltfScene:wharfGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path:wPath});
      return {left:WHARF_LEFT,right:SEAM_X,path:wPath,update:(dt,t)=>wharf.update(dt,t)};
    },
  });
  // Without an explicit prefetch, the initial position is outside the lead distance.
  assert.equal(scroll.ensureLoaded(0,false),null);
  assert.equal(loadCalls,0);
  // The next segment starts 27.4 units ahead of the seam.
  await scroll.ensureLoaded(-8,false);
  assert.equal(loadCalls,1);
  assert.equal(scroll.loaded,true);
  assert.equal(scroll.paper.left,WHARF_LEFT);

  const player=traveller(scholar,materials,world,scroll.path);
  player.teleport(-33.5,eastRoad(-33.5),-1,0);
  // Walk westward across the seam into the wharf towpath.
  for(let i=0;i<540;i++){
    const dir=scroll.path.along(player.position,-1);
    player.update(1/60,dir);
    assert.ok(scroll.path.isWalkable(player.position.x,player.position.z),'跨段行走不越界不入水');
  }
  assert.ok(player.position.x<-40,'应顺利跨过接缝进入汴河码头');
  // Turn back eastward across the seam into countryside.
  for(let i=0;i<540;i++){
    const dir=scroll.path.along(player.position,1);
    player.update(1/60,dir);
  }
  assert.ok(player.position.x>-34,'应可原路折返第一章郊外');
});

test('汴河码头四处读画在 index.html 中均有对应文本',async ()=>{
  const html=await readFile(new URL('../index.html',import.meta.url),'utf8');
  const world=new Scene();
  const stage=paperStage(world);
  const wPath=createWharfPath();
  const wharf=buildWharf({gltfScene:wharfGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path:wPath});
  assert.equal(wharf.points.length,4);
  for(const pt of wharf.points){
    assert.ok(html.includes(`id="${pt.id}-text"`),`缺少读画节点 ${pt.id}-text`);
  }
});

test('小书生在第二章不会穿过纤夫、脚夫和坐姿人物',()=>{
  const world=new Scene();
  const stage=paperStage(world);
  const wPath=createWharfPath();
  const wharf=buildWharf({gltfScene:wharfGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path:wPath});
  const player=traveller(scholar,materials,world,wPath);
  // Walk straight toward a tracker on the north-bank towpath.
  const targetTracker=wharf.trackers[2].obj;
  const startX=targetTracker.position.x+1.2;
  const startZ=targetTracker.position.z;
  player.teleport(startX,startZ,-1,0);
  for(let i=0;i<180;i++){
    wharf.update(1/60,i/60);
    player.update(1/60,{x:-1,z:0});
    for(const tr of wharf.trackers){
      const d=Math.hypot(player.position.x-tr.obj.position.x,player.position.z-tr.obj.position.z);
      assert.ok(d>=.28,`小书生不应穿过纤夫 (d=${d.toFixed(3)})`);
    }
  }
  // Walk toward the seated tallyman at (-41.1, 1.35) and tethered donkey at (-38.45, -2.35).
  player.teleport(-40.1,1.35,-1,0);
  for(let i=0;i<150;i++){
    player.update(1/60,{x:-1,z:0});
    const d=Math.hypot(player.position.x-(-41.1),player.position.z-1.35);
    assert.ok(d>=.28,`小书生不应穿过坐姿掌柜 (d=${d.toFixed(3)})`);
  }
  // Walk toward the tethered donkey right beside the eastern tea shed at (-36.42, -3.38).
  player.teleport(-35.4,-3.38,-1,0);
  for(let i=0;i<150;i++){
    player.update(1/60,{x:-1,z:0});
    const d=Math.hypot(player.position.x-(-36.42),player.position.z-(-3.38));
    assert.ok(d>=.38,`小书生不应穿过茶棚门前拴驴 (d=${d.toFixed(3)})`);
  }
  // Verify paper-cutout folding: trackers fold flat when player is far, rise when near,
  // and folded walkers/trackers stay completely still until unfolded.
  const trLeaf=wharf.trackers[0].obj.children[0];
  player.teleport(-40,0,0,1);
  stage.update(1,1,player,[],true,0);
  assert.ok(Math.abs(trLeaf.rotation.x)>1.2,'远离时纤夫应折平贴于纸面');
  const farWalker=wharf.walkers.at(-1);
  const frozenPos=farWalker.obj.position.clone();
  for(let i=0;i<60;i++)wharf.update(1/60,1+i/60);
  assert.equal(farWalker.obj.position.distanceTo(frozenPos),0,'折平时远处行人不应继续走路');
  assert.equal(farWalker.legL.rotation.z,0,'折平时远处行人腿部应静止');
  player.teleport(wharf.trackers[0].obj.position.x,wharf.trackers[0].obj.position.z-1,0,1);
  stage.update(1,2,player,[],true,0);
  assert.ok(Math.abs(trLeaf.rotation.x)<.1,'靠近时纤夫应如纸片立起');
  for(let i=0;i<60;i++)wharf.update(1/60,2+i/60);
  assert.ok(farWalker.obj.position.distanceTo(frozenPos)>.05,'立起后行人应恢复行走');
});
