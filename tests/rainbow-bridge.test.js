import {scrollCamera} from '../src/scroll-camera.js';
import {createFollowCamera} from '../src/paper/camera/follow.js';
import {CONFIG} from '../src/paper/core/config.js';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Scene,MeshStandardMaterial,Ray,Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {paperStage} from '../src/scenes/01-countryside/stage.js';
import {paper as eastPaper} from '../src/scenes/01-countryside/terrain.js';
import {path as eastPath} from '../src/scenes/01-countryside/route.js';
import {traveller} from '../src/scenes/01-countryside/traveller.js';
import {createWharfPath,SEAM_X,WHARF_LEFT,road as wharfRoad} from '../src/scenes/02-wharf/terrain.js';
import {
  BRIDGE_SEAM_X,BRIDGE_LEFT,BRIDGE_CENTER,BRIDGE_PEAK_Y,
  bridgeToWorld,worldToBridge,bridgeDeckY,dryLand,createBridgePath,
} from '../src/scenes/03-rainbow-bridge/terrain.js';
import {buildRainbowBridgeBase,createBridgePoints} from '../src/scenes/03-rainbow-bridge/index.js';
import {buildEastNorth} from '../src/scenes/03-rainbow-bridge/east_north.js';
import {buildBridgeDrama} from '../src/scenes/03-rainbow-bridge/drama.js';
import {buildWestSouth} from '../src/scenes/03-rainbow-bridge/west_south.js';
import {createScrollWorld} from '../src/scroll-world.js';

const loader=new GLTFLoader();
async function loadGlb(rel){
  const buf=await readFile(new URL(rel,import.meta.url));
  return new Promise((resolve,reject)=>loader.parse(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.byteLength),'',resolve,reject));
}

const [sharedGltf,scholar,bridgeGltf,eastNorthGltf,dramaGltf,westSouthGltf]=await Promise.all([
  loadGlb('../public/scenes/01-countryside/paper.glb'),
  loadGlb('../public/scholar.glb'),
  loadGlb('../public/scenes/03-rainbow-bridge/bridge.glb'),
  loadGlb('../public/scenes/03-rainbow-bridge/east_north.glb'),
  loadGlb('../public/scenes/03-rainbow-bridge/drama.glb'),
  loadGlb('../public/scenes/03-rainbow-bridge/west_south.glb'),
]);

const materials={paper:()=>new MeshStandardMaterial()};

test('第三章虹桥四组 GLB 完整装配，桥面连续可走且高程平滑拱起至桥顶',()=>{
  const world=new Scene();
  const stage=paperStage(world);
  const path=createBridgePath();
  const base=buildRainbowBridgeBase({gltfScene:bridgeGltf.scene,materials,stage,scenery:world});
  const eastNorth=buildEastNorth({gltfScene:eastNorthGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
  const drama=buildBridgeDrama({gltfScene:dramaGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
  const westSouth=buildWestSouth({gltfScene:westSouthGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});

  assert.ok(base.bridgeGroup.getObjectByName('rainbow_bridge_arch'));
  assert.ok(base.corrGroup.getObjectByName('north_corridor_body'));
  assert.ok(drama.crisisBarge);
  assert.ok(eastNorth.root.children.length>5);
  assert.ok(westSouth.boats.length>=2);

  // Verify arch crest elevation & walkable corridor across entire bridge deck u in [-6.0, +6.0].
  const crest=bridgeToWorld(0,0);
  assert.ok(Math.abs(path.heightAt(crest.x,crest.z)-BRIDGE_PEAK_Y)<1e-3,'桥顶高程应等于 BRIDGE_PEAK_Y');
  assert.equal(path.surfaceAt(crest.x,crest.z),'bridge');
  for(let u=-6.0;u<=6.0;u+=.4){
    let hasWalkable=false;
    for(let v=-.95;v<=.95;v+=.05){
      const p=bridgeToWorld(u,v);
      if(path.isWalkable(p.x,p.z)){hasWalkable=true;break;}
    }
    assert.ok(hasWalkable,`桥面 u=${u.toFixed(1)} 处必须保留可通行错身通道`);
  }

  // Verify elevated ray pick hits the raised bridge arch while open river water is rejected.
  const hit=path.pickRay(new Ray(new Vector3(crest.x,10,crest.z),new Vector3(0,-1,0)));
  assert.ok(hit && Math.hypot(hit.x-crest.x,hit.z-crest.z)<.25,'俯射射线应准确拾取拱桥顶面');
  assert.equal(path.pickRay(new Ray(new Vector3(-76.1,10,1.5),new Vector3(0,-1,0))),null,'桥外汴河水面不可点选');

  // Verify update runs smoothly across all 3 parallel tracks.
  eastNorth.update(1/60,1.0);
  drama.update(1/60,1.0);
  westSouth.update(1/60,1.0);
});

test('小书生可从第二章西端跨接缝走上虹桥、跨过桥顶并下到西南桥头街市',async ()=>{
  const world=new Scene();
  const stage=paperStage(world);
  const scroll=createScrollWorld({
    seamX:eastPaper.left,
    paper:eastPaper,
    basePath:eastPath,
    loaders:[
      async()=>({left:WHARF_LEFT,right:SEAM_X,path:createWharfPath()}),
      async()=>{
        const path=createBridgePath();
        buildRainbowBridgeBase({gltfScene:bridgeGltf.scene,materials,stage,scenery:world});
        buildEastNorth({gltfScene:eastNorthGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
        buildBridgeDrama({gltfScene:dramaGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
        buildWestSouth({gltfScene:westSouthGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
        return {left:BRIDGE_LEFT,right:BRIDGE_SEAM_X,path};
      },
    ],
  });
  await scroll.ensureLoaded(-70,true);
  await scroll.ensureLoaded(-70,true);
  assert.equal(scroll.segmentCount,3);
  assert.equal(scroll.paper.left,BRIDGE_LEFT);

  const player=traveller(scholar,materials,world,scroll.path);
  player.teleport(BRIDGE_SEAM_X+.8,wharfRoad(BRIDGE_SEAM_X),-1,0);
  let maxY=0;
  for(let i=0;i<1600;i++){
    const dir=scroll.path.along(player.position,-1);
    player.update(1/60,dir);
    maxY=Math.max(maxY,player.position.y);
    assert.ok(scroll.path.isWalkable(player.position.x,player.position.z),`第${i}步 (${player.position.x.toFixed(2)},${player.position.z.toFixed(2)}) 越界或入水`);
  }
  assert.ok(maxY>1.8,`小书生应沿虹桥拱顶走过 (实测 maxY=${maxY.toFixed(2)})`);
  assert.ok(player.position.x<-88.6,`小书生应顺利下桥进入西南桥头街市 (实测 x=${player.position.x.toFixed(2)})`);
});

test('虹桥上下四处读画在 index.html 中均有对应文本且含合法 objects/anchors',async ()=>{
  const html=await readFile(new URL('../index.html',import.meta.url),'utf8');
  const world=new Scene();
  const stage=paperStage(world);
  const path=createBridgePath();
  const base=buildRainbowBridgeBase({gltfScene:bridgeGltf.scene,materials,stage,scenery:world});
  const drama=buildBridgeDrama({gltfScene:dramaGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
  const westSouth=buildWestSouth({gltfScene:westSouthGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
  const pts=createBridgePoints({base,drama,westSouth});
  assert.equal(pts.length,4);
  for(const p of pts){
    assert.ok(html.includes(`id="${p.id}-text"`),`缺少虹桥读画节点 ${p.id}-text`);
    assert.ok(Array.isArray(p.objects) && p.objects.length>0,`${p.id} 缺少 objects`);
    assert.ok(Array.isArray(p.anchors) && p.anchors.length>0,`${p.id} 缺少 anchors`);
  }
});

test('虹桥两岸木廊与大船分置拱后、拱前，船篙和桅杆随波摇摆时不穿梁、不搁岸',()=>{
  const world=new Scene();
  const stage=paperStage(world);
  const path=createBridgePath();
  const base=buildRainbowBridgeBase({gltfScene:bridgeGltf.scene,materials,stage,scenery:world});
  const drama=buildBridgeDrama({gltfScene:dramaGltf.scene,materials,stage,scenery:world,path});
  stage.setOverview(true);
  const {x,z}=base.corrGroup.position;
  assert.ok(worldToBridge(x,z).v<0);
  assert.ok(!path.isWalkable(x,z));
  const arch=base.bridgeGroup.getObjectByName('rainbow_bridge_arch');
  arch.geometry.computeBoundingBox();
  const beamEdge=arch.geometry.boundingBox.max.x;
  const hull=drama.crisisBarge.getObjectByName('crisis_barge_body');
  const points=hull.geometry.attributes.position;
  const p=new Vector3();
  for(let t=0;t<8;t+=.375){
    drama.update(1/60,t);
    hull.updateWorldMatrix(true,false);
    let gap=Infinity,land=-Infinity,keel=Infinity;
    for(let i=0;i<points.count;i++){
      p.fromBufferAttribute(points,i).applyMatrix4(hull.matrixWorld);
      gap=Math.min(gap,worldToBridge(p.x,p.z).v-beamEdge);
      land=Math.max(land,dryLand(p.x,p.z));
      if(Math.abs(points.getX(i))<=1.11)keel=Math.min(keel,p.y);
    }
    assert.ok(gap>.05, `船与梁端间隙 ${gap}，t=${t}`);
    assert.ok(land<0, `船体越岸 ${land}，t=${t}`);
    assert.ok(keel<0, `船底离水 ${keel}，t=${t}`);
  }
});

test('虹桥五个跟随机位放大后，镜头保持在桥面上方且帽顶和脚都入画',t=>{
  const keys=globalThis.window=new EventTarget();
  t.after(()=>{delete globalThis.window});
  const press=code=>keys.dispatchEvent(Object.assign(new Event('keydown'),{code}));
  for(const aspect of [1190/770,390/820,2]){
    const follow=createFollowCamera({aspect});
    const view=scrollCamera(new EventTarget(),follow,{},null,{matches:false},()=>0,{...eastPaper,left:-157.2});
    const hero={position:new Vector3(),velocity:new Vector3()};
    for(let i=0;i<4;i++)press('Equal');
    for(let u=-6;u<=6;u+=.5){
      const {x,z}=bridgeToWorld(u,0);
      hero.position.set(x,bridgeDeckY(u),z);
      follow.snap(hero);
      for(let k=0;k<5;k++){
        press('KeyV');
        for(let i=0;i<12;i++)view.update(.1,hero);
        assert(follow.camera.position.y>hero.position.y+1,[aspect,u,k]);
        for(const h of [0,CONFIG.TRAVELLER_HEIGHT]){
          const p=new Vector3(x,hero.position.y+h,z).project(follow.camera);
          assert(Math.abs(p.x)<1&&Math.abs(p.y)<1&&Math.abs(p.z)<1,[aspect,u,k,p.toArray()]);
        }
      }
    }
    view.dispose();
  }
});

test('桥上救绳固定于东栏，绳尾随船摇动仍连到接绳人的绳结',()=>{
  const world=new Scene(),stage=paperStage(world);
  const drama=buildBridgeDrama({gltfScene:dramaGltf.scene,materials,stage,scenery:world,path:createBridgePath()});
  stage.setOverview(true);
  const line=drama.rescueRope.getObjectByName('rescue_rope_body');
  const knot=drama.crisisBarge.getObjectByName('crisis_barge_body').children.find(o=>o.userData.gesture==='catch_rope');
  const {x,z}=bridgeToWorld(-.15,1.39);
  const rail=new Vector3(x,bridgeDeckY(-.15)+.40,z);
  for(let i=0;i<240;i++){
    drama.update(1/24,i/24);
    stage.previewGestures(i/24);
    const top=line.getWorldPosition(new Vector3());
    const end=line.localToWorld(new Vector3().fromArray(line.userData.tip));
    assert.ok(top.distanceTo(rail)<1e-6);
    assert.ok(end.distanceTo(knot.getWorldPosition(new Vector3()))<1e-6);
  }
});
