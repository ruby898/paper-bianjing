import {test} from 'node:test';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Scene,MeshStandardMaterial,Ray,Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {paperStage} from '../src/scenes/01-countryside/stage.js';
import {paper as eastPaper} from '../src/scenes/01-countryside/terrain.js';
import {path as eastPath} from '../src/scenes/01-countryside/route.js';
import {traveller} from '../src/scenes/01-countryside/traveller.js';
import {createWharfPath,SEAM_X,WHARF_LEFT} from '../src/scenes/02-wharf/terrain.js';
import {
  BRIDGE_SEAM_X,BRIDGE_LEFT,
  northBank as bridgeNorthBank,southBank as bridgeSouthBank,road as bridgeRoad,
  createBridgePath,
} from '../src/scenes/03-rainbow-bridge/terrain.js';
import {
  MARKET_SEAM_X,MARKET_LEFT,RIVER_EXIT_X,
  DITCH_Z,DITCH_BRIDGE_X,ditchBridges,ditchCenter,ditchHalfWidth,
  northBank,southBank,road,dryLand,createMarketPath,
} from '../src/scenes/04-riverside-market/terrain.js';
import {buildEastCailou} from '../src/scenes/04-riverside-market/east_cailou.js';
import {buildRiverbendTeahouse} from '../src/scenes/04-riverside-market/riverbend_teahouse.js';
import {buildWheelwrightCarts} from '../src/scenes/04-riverside-market/wheelwright_carts.js';
import {buildMansionWest} from '../src/scenes/04-riverside-market/mansion_west.js';
import {createMarketPoints} from '../src/scenes/04-riverside-market/index.js';
import {TOWNSFOLK_ROLES,spawnTownsfolk} from '../src/paper/actors/townsfolk.js';
import {VEHICLE_NAMES,cloneVehicle,animateOxCart} from '../src/paper/actors/vehicles.js';
import {createScrollWorld} from '../src/scroll-world.js';

const loader=new GLTFLoader();
async function loadGlb(rel){
  const buf=await readFile(new URL(rel,import.meta.url));
  return new Promise((resolve,reject)=>loader.parse(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.byteLength),'',resolve,reject));
}

const [sharedGltf,townsfolkGltf,vehiclesGltf,scholar,eastGltf,riverbendGltf,wheelwrightGltf,mansionGltf]=await Promise.all([
  loadGlb('../public/scenes/01-countryside/paper.glb'),
  loadGlb('../public/shared/townsfolk.glb'),
  loadGlb('../public/shared/vehicles.glb'),
  loadGlb('../public/scholar.glb'),
  loadGlb('../public/scenes/04-riverside-market/east_cailou.glb'),
  loadGlb('../public/scenes/04-riverside-market/riverbend_teahouse.glb'),
  loadGlb('../public/scenes/04-riverside-market/wheelwright_carts.glb'),
  loadGlb('../public/scenes/04-riverside-market/mansion_west.glb'),
]);

const materials={paper:()=>new MeshStandardMaterial()};

test('第四章地形与第三章无缝衔接、总宽 40.0 单位且汴河在 x=-110.6 以西退出画幅',()=>{
  assert.equal(MARKET_SEAM_X,BRIDGE_LEFT);
  assert.ok(Math.abs((MARKET_SEAM_X-MARKET_LEFT)-40.0)<1e-6,'第四章宽度应为 40.0 单位');
  assert.ok(Math.abs(northBank(MARKET_SEAM_X)-bridgeNorthBank(BRIDGE_LEFT))<1e-3);
  assert.ok(Math.abs(southBank(MARKET_SEAM_X)-bridgeSouthBank(BRIDGE_LEFT))<1e-3);
  assert.ok(Math.abs(road(MARKET_SEAM_X)-bridgeRoad(BRIDGE_LEFT))<1e-3);

  // River exists in the eastern bend and completely vanishes west of RIVER_EXIT_X.
  assert.ok(dryLand(-102.3,-2.5)<0,'东段汴河水湾内应为水面');
  for(let x=RIVER_EXIT_X-.5;x>=MARKET_LEFT;x-=2.0){
    for(let z=-7.0;z<=7.0;z+=2.0){
      assert.ok(dryLand(x,z)>0,`x=${x} 以西应为纯陆路街市 (z=${z})`);
    }
  }
});

test('第四章四组 GLB 完整装配，主街全段畅通可走、可跨沟桥近观官府且河湾不可踏入',()=>{
  const world=new Scene();
  const stage=paperStage(world);
  const path=createMarketPath();
  const eastCailou=buildEastCailou({gltfScene:eastGltf.scene,sharedAssets:sharedGltf.scene,townsfolkAssets:townsfolkGltf.scene,materials,stage,scenery:world,path});
  const riverbendTeahouse=buildRiverbendTeahouse({gltfScene:riverbendGltf.scene,sharedAssets:sharedGltf.scene,townsfolkAssets:townsfolkGltf.scene,materials,stage,scenery:world,path});
  const wheelwrightCarts=buildWheelwrightCarts({gltfScene:wheelwrightGltf.scene,sharedAssets:sharedGltf.scene,townsfolkAssets:townsfolkGltf.scene,vehiclesAssets:vehiclesGltf.scene,materials,stage,scenery:world,path});
  const mansionWest=buildMansionWest({gltfScene:mansionGltf.scene,sharedAssets:sharedGltf.scene,townsfolkAssets:townsfolkGltf.scene,vehiclesAssets:vehiclesGltf.scene,materials,stage,scenery:world,path});

  assert.ok(eastCailou.cailouGroup);
  assert.ok(eastCailou.pavilionGroup);
  assert.ok(riverbendTeahouse.boats.length>=5);
  assert.ok(riverbendTeahouse.teahouseGroup);
  assert.ok(wheelwrightCarts.wheelwrightGroup);
  assert.ok(wheelwrightCarts.blueAwningGroup);
  assert.ok(wheelwrightCarts.oxCartGroup);
  assert.ok(mansionWest.fortuneStallGroup);
  assert.ok(mansionWest.mansionGateGroup);
  assert.ok(mansionWest.sedansGroup);

  // Every station along the main street must have a clear walkable passage near road(x).
  for(let x=MARKET_SEAM_X-.2;x>=MARKET_LEFT+.6;x-=.5){
    const rz=road(x);
    let ok=false;
    for(let dz=-.9;dz<=.9;dz+=.1){
      if(path.isWalkable(x,rz+dz)){ok=true;break;}
    }
    assert.ok(ok,`主街 x=${x.toFixed(1)} (road z=${rz.toFixed(2)}) 处必须保持可通行走廊`);
  }

  // Ditch bridge allows stepping north toward Mansion Gate, while river bend water is unwalkable.
  assert.ok(path.isWalkable(DITCH_BRIDGE_X,DITCH_Z),'单孔小沟桥应可通行');
  assert.equal(path.isWalkable(-102.3,-2.5),false,'汴河水湾不可踏入');
  assert.equal(path.pickRay(new Ray(new Vector3(-102.3,10,-2.5),new Vector3(0,-1,0))),null,'水湾水面不可点选');

  // Update loops run cleanly with no runtime errors.
  const dummyPos=new Vector3(-110.8,0,1);
  eastCailou.update(1/60,1.0,dummyPos);
  riverbendTeahouse.update(1/60,1.0,dummyPos);
  wheelwrightCarts.update(1/60,1.0,dummyPos);
  mansionWest.update(1/60,1.0,dummyPos);
});

test('小书生可从第三章西界连续漫游走完整个第四章沿河街市直抵西端',async ()=>{
  const world=new Scene();
  const stage=paperStage(world);
  const scroll=createScrollWorld({
    seamX:eastPaper.left,
    paper:eastPaper,
    basePath:eastPath,
    loaders:[
      async()=>({left:WHARF_LEFT,right:SEAM_X,path:createWharfPath()}),
      async()=>({left:BRIDGE_LEFT,right:BRIDGE_SEAM_X,path:createBridgePath()}),
      async()=>{
        const path=createMarketPath();
        buildEastCailou({gltfScene:eastGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
        buildRiverbendTeahouse({gltfScene:riverbendGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
        buildWheelwrightCarts({gltfScene:wheelwrightGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
        buildMansionWest({gltfScene:mansionGltf.scene,sharedAssets:sharedGltf.scene,materials,stage,scenery:world,path});
        return {left:MARKET_LEFT,right:MARKET_SEAM_X,path};
      },
    ],
  });
  await scroll.ensureLoaded(-91.8,true);
  await scroll.ensureLoaded(-91.8,true);
  await scroll.ensureLoaded(-91.8,true);
  assert.equal(scroll.segmentCount,4);
  assert.equal(scroll.paper.left,MARKET_LEFT);

  const player=traveller(scholar,materials,world,scroll.path);
  player.teleport(MARKET_SEAM_X+.6,bridgeRoad(MARKET_SEAM_X),-1,0);
  for(let i=0;i<3200;i++){
    const dir=scroll.path.along(player.position,-1);
    player.update(1/60,dir);
    assert.ok(scroll.path.isWalkable(player.position.x,player.position.z),`第${i}步 (${player.position.x.toFixed(2)},${player.position.z.toFixed(2)}) 越界或卡死`);
  }
  assert.ok(player.position.x<-129.8,`小书生应顺畅走完第四章直抵西端 (实测 x=${player.position.x.toFixed(2)})`);
});

test('沿河街市五处读画在 index.html 中均有对应文本且含合法 objects/anchors',async ()=>{
  const html=await readFile(new URL('../index.html',import.meta.url),'utf8');
  const world=new Scene();
  const stage=paperStage(world);
  const path=createMarketPath();
  const eastCailou=buildEastCailou({gltfScene:eastGltf.scene,sharedAssets:sharedGltf.scene,townsfolkAssets:townsfolkGltf.scene,materials,stage,scenery:world,path});
  const riverbendTeahouse=buildRiverbendTeahouse({gltfScene:riverbendGltf.scene,sharedAssets:sharedGltf.scene,townsfolkAssets:townsfolkGltf.scene,materials,stage,scenery:world,path});
  const wheelwrightCarts=buildWheelwrightCarts({gltfScene:wheelwrightGltf.scene,sharedAssets:sharedGltf.scene,townsfolkAssets:townsfolkGltf.scene,vehiclesAssets:vehiclesGltf.scene,materials,stage,scenery:world,path});
  const mansionWest=buildMansionWest({gltfScene:mansionGltf.scene,sharedAssets:sharedGltf.scene,townsfolkAssets:townsfolkGltf.scene,vehiclesAssets:vehiclesGltf.scene,materials,stage,scenery:world,path});
  const pts=createMarketPoints({eastCailou,riverbendTeahouse,wheelwrightCarts,mansionWest});
  assert.equal(pts.length,5);
  for(const p of pts){
    assert.ok(html.includes(`id="${p.id}-text"`),`缺少沿河街市读画节点 ${p.id}-text`);
    assert.ok(Array.isArray(p.objects) && p.objects.length>0,`${p.id} 缺少 objects`);
    assert.ok(Array.isArray(p.anchors) && p.anchors.length>0,`${p.id} 缺少 anchors`);
  }
});

test('宋代剪纸人物公共库 townsfolk.glb 至少 40 种轮廓，头部和四肢可独立驱动',()=>{
  assert.ok(new Set(TOWNSFOLK_ROLES).size>=40);
  assert.deepEqual(townsfolkGltf.scene.children.map(n=>n.name).sort(),[...TOWNSFOLK_ROLES].sort());
  const shapes=new Map();
  for(const role of TOWNSFOLK_ROLES){
    const actor=spawnTownsfolk(townsfolkGltf.scene,materials,role);
    // Ignore vertex colours, mesh names, duplicate vertices and triangle winding.
    const points=new Set();
    const point=new Vector3();
    actor.root.updateMatrixWorld(true);
    actor.root.traverse(node=>{
      if(!node.isMesh)return;
      const pos=node.geometry.attributes.position;
      for(let i=0;i<pos.count;i++){
        point.fromBufferAttribute(pos,i).applyMatrix4(node.matrixWorld);
        points.add(point.multiplyScalar(10000).round().toArray().join(','));
      }
    });
    const shape=createHash('sha256').update([...points].sort().join('|')).digest('hex');
    assert.ok(!shapes.has(shape),`${role} 和 ${shapes.get(shape)} 的几何形状相同`);
    shapes.set(shape,role);
    assert.equal(actor.head?.parent,actor.body);
    actor.pose(.2,0,1.5);
    assert.ok(Math.abs(actor.head.rotation.y)>.05,`${role} 应能侧头`);
    assert.ok(Math.abs(actor.body.rotation.y)<1e-6);
    assert.ok(actor.body,`${role} 缺少 body`);
    assert.equal(actor.legs.length,2,`${role} 应含独立双腿关节`);
    assert.equal(actor.sleeves.length,2,`${role} 应含独立双袖关节`);
    actor.pose(1.2,1.0,2.5);
    assert.ok(Math.abs(actor.legs[0].rotation.x)>0.05,`${role} 行走时腿部应真实摆动`);
  }
});

test('宋代剪纸车轿与耕牛公共库 vehicles.glb 含全部 4 套精雕车轿并可驱动耕牛呼吸点头',()=>{
  assert.equal(VEHICLE_NAMES.length,4);
  for(const name of VEHICLE_NAMES){
    const v=cloneVehicle(vehiclesGltf.scene,name,materials);
    assert.ok(v,`${name} 克隆失败`);
    animateOxCart(v,1.5,1.0);
  }
});

test('宅门水沟按画出的岸线阻挡，两座小桥的斜向点击落在实际木板高度',()=>{
  const path=createMarketPath();
  assert.equal(ditchCenter(MARKET_LEFT),DITCH_Z);
  assert.equal(ditchHalfWidth(MARKET_LEFT),.22);
  for(let x=MARKET_LEFT+.5;x<-120.8;x+=.05){
    if(ditchBridges.some(b=>Math.abs(x-b.x)<1))continue;
    const z=ditchCenter(x);
    assert.equal(path.surfaceAt(x,z),'water');
    assert.equal(path.pick(x,z),null);
    assert.ok(path.isWalkable(x,z+ditchHalfWidth(x)+.2));
  }
  for(const {x,c,s} of ditchBridges){
    assert.ok(Math.abs(path.heightAt(x,DITCH_Z)-.182)<1e-7);
    for(let i=-5;i<=5;i++){
      const u=x+s*i*.08,z=DITCH_Z+c*i*.08;
      assert.equal(path.surfaceAt(u,z),'bridge');
      const target=new Vector3(u,path.heightAt(u,z),z);
      const origin=target.clone().add(new Vector3(.3,2,1));
      const hit=path.pickRay(new Ray(origin,target.sub(origin).normalize()));
      assert.ok(hit && Math.hypot(hit.x-u,hit.z-z)<1e-6);
    }
    assert.ok(!path.isWalkable(x+.72,DITCH_Z));
  }
});
