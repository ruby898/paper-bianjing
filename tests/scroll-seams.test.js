import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Box3,Frustum,Matrix4,Scene,Group,MeshBasicMaterial,Vector3,Ray,Raycaster} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {createFollowCamera} from '../src/paper/camera/follow.js';
import {scrollFrame} from '../src/scroll-layout.js';
import {scrollCamera} from '../src/scroll-camera.js';
import {CONFIG} from '../src/paper/core/config.js';
import {createScrollWorld} from '../src/scroll-world.js';
import {paperStage} from '../src/scenes/01-countryside/stage.js';
import {path as basePath} from '../src/scenes/01-countryside/route.js';
import {paper} from '../src/scenes/01-countryside/terrain.js';
import {traveller} from '../src/scenes/01-countryside/traveller.js';
import * as wharf from '../src/scenes/02-wharf/terrain.js';
import * as bridge from '../src/scenes/03-rainbow-bridge/terrain.js';
import * as market from '../src/scenes/04-riverside-market/terrain.js';
import * as street from '../src/scenes/06-city-street/terrain.js';
import {STREET_STOCK,buildStreet} from '../src/scenes/06-city-street/index.js';
import * as gate from '../src/scenes/05-city-gate/terrain.js';
import {buildWharf} from '../src/scenes/02-wharf/wharf.js';
import {dressWharf} from '../src/paper/actors/collection.js';
import {buildEastNorth} from '../src/scenes/03-rainbow-bridge/east_north.js';
import {buildBridgeDrama} from '../src/scenes/03-rainbow-bridge/drama.js';
import {buildWestSouth} from '../src/scenes/03-rainbow-bridge/west_south.js';
import {buildEastCailou} from '../src/scenes/04-riverside-market/east_cailou.js';
import {buildRiverbendTeahouse} from '../src/scenes/04-riverside-market/riverbend_teahouse.js';
import {buildWheelwrightCarts} from '../src/scenes/04-riverside-market/wheelwright_carts.js';
import {buildMansionWest} from '../src/scenes/04-riverside-market/mansion_west.js';
import {buildMoatEast} from '../src/scenes/05-city-gate/moat_east.js';
import {buildGateTower} from '../src/scenes/05-city-gate/gate_tower.js';
import {buildInnerCamels} from '../src/scenes/05-city-gate/inner_camels.js';

import {structures} from '../src/scenes/01-countryside/landscape.js';
import {plantCountry} from '../src/scenes/01-countryside/furnish.js';
import {arrange,well,farmTrees,farmHut} from '../src/scenes/01-countryside/planting.js';
import {villagers} from '../src/scenes/01-countryside/villagers.js';
import {placeYard} from '../src/scenes/01-countryside/yard.js';
import {crossroads} from '../src/scenes/01-countryside/crossroads.js';
import {caravan} from '../src/scenes/01-countryside/caravan.js';
import {bank} from '../src/scenes/01-countryside/terrain.js';
import {wharfPacks} from '../src/scenes/02-wharf/index.js';
import {bridgePacks} from '../src/scenes/03-rainbow-bridge/index.js';
import {MARKET_STOCK} from '../src/scenes/04-riverside-market/index.js';
import {GATE_STOCK} from '../src/scenes/05-city-gate/index.js';

const loader=new GLTFLoader();
async function model(file){
  const buf=await readFile(new URL('../public/'+file+'.glb',import.meta.url));
  return (await loader.parseAsync(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.byteLength),'')).scene;
}

async function assemble(staticOnly=false){
  const scenery=new Scene(),stage=paperStage(scenery);
  const material=new MeshBasicMaterial();
  const common={
    scenery,stage,materials:{paper:()=>material},
    sharedAssets:await model('scenes/01-countryside/paper'),
    townsfolkAssets:await model('shared/townsfolk'),
    treeAssets:await model('shared/trees'),
    vehiclesAssets:await model('shared/vehicles'),
    dramaAssets:await model('scenes/03-rainbow-bridge/drama'),
  };
  const catalog=JSON.parse(await readFile(new URL('../tools/gallery/collection.json',import.meta.url)));
  const packs=new Map();
  for(const file of Object.keys(catalog)){
    packs.set(file.slice('shared/bianjing_'.length,-4),await model(file.slice(0,-4)));
  }
  function bundle(names){
    const group=new Group();
    for(const id of names)group.add(packs.get(id).clone());
    return group;
  }
  const country=bundle(['animals','home','fields','boats','transport','road','flora','buildings']);
  const {sharedAssets,materials}=common;
  structures(stage,materials,country);
  arrange((...args)=>plantCountry(country,stage,sharedAssets,materials,...args));
  const rim=scenery.getObjectByName('well-rim');
  const village=villagers(sharedAssets,materials,rim,country);
  scenery.add(village.root,caravan(sharedAssets,materials,stage,country).root);
  placeYard(stage,sharedAssets,materials,country);
  crossroads(stage,sharedAssets,materials,scenery,village,country);
  const scroll=createScrollWorld({paper,basePath});
  const {path}=scroll;
  const mounted=[];
  const segments=[
    [wharf.wharfPaper,wharf.createWharfPath(),wharf.road,'02-wharf',{paper:buildWharf}],
    [bridge.bridgePaper,bridge.createBridgePath(),bridge.road,'03-rainbow-bridge',{
      east_north:buildEastNorth,drama:buildBridgeDrama,west_south:buildWestSouth}],
    [market.marketPaper,market.createMarketPath(),market.road,'04-riverside-market',{
      east_cailou:buildEastCailou,riverbend_teahouse:buildRiverbendTeahouse,
      wheelwright_carts:buildWheelwrightCarts,mansion_west:buildMansionWest}],
    [gate.gatePaper,gate.createCityGatePath(),gate.road,'05-city-gate',{
      moat_east:buildMoatEast,city_gate:buildGateTower,inner_camels:buildInnerCamels}],
    [street.streetPaper,street.createStreetPath(),street.road,'06-city-street',{street:buildStreet}],
  ];
  for(const [i,[{left,right},segment,,dir,parts]] of segments.entries()){
    // For route checks, keep the scenery and omit the actor’s own collider.
    if(staticOnly)segment.addDynamicCircle=()=>{};
    const stock=bundle([wharfPacks,bridgePacks,MARKET_STOCK,GATE_STOCK,STREET_STOCK][i]);
    for(const [name,build] of Object.entries(parts)){
      let gltfScene=await model('scenes/'+dir+'/'+name);
      if(build===buildWharf)gltfScene=dressWharf(gltfScene,stock);
      mounted.push(build({...common,gltfScene,path:segment,stock}));
    }
    scroll.attachSegment({left,right,path:segment});
  }
  return {scenery,stage,common,catalog,rim,village,path,segments,mounted};
}

test('牛棚靠茶棚一侧三棵树向后退，马在树前，树和马都有阻挡',async()=>{
  const {stage,path,scenery}=await assemble(true);
  stage.setOverview(true);
  const [x,z]=farmHut;
  assert.equal(farmTrees.length,3);
  for(const [i,[kind,tx,tz]] of farmTrees.entries()){
    assert(tx<x && Math.abs(tz-z)<2);
    if(i)assert(tz<farmTrees[i-1][2]-.6);
    assert(scenery.children.some(o=>o.name===kind && o.position.x===tx && o.position.z===tz));
    assert(!path.isWalkable(tx,tz));
  }
  const horses=scenery.getObjectsByProperty('name','grazing_pony');
  const horse=horses.map(o=>o.getWorldPosition(new Vector3())).find(p=>p.x>paper.left && p.x<x);
  assert(horse && horse.z>farmTrees[0][2]);
  assert(!path.isWalkable(horse.x,horse.z));
});

test('码头主街穿过屋后，临水铺面连片，泊船与两岸留有余量',async()=>{
  const {scenery,stage,mounted,path}=await assemble(true);
  stage.setOverview(true);
  scenery.updateMatrixWorld(true);
  const frontage=[];
  stage.forEachPiece(({kind,group})=>{
    if(kind!=='inn' && kind!=='house')return;
    const {x,z}=group.position;
    if(x>=-56.5 && x<=-42 && z>wharf.road(x))frontage.push({x,z});
  });
  assert.ok(frontage.length>=4);
  frontage.sort((a,b)=>a.x-b.x);
  for(const [i,{x,z}] of frontage.entries()){
    const setback=wharf.northBank(x)-z;
    assert.ok(setback>=.65 && setback<=1.25,`临水房屋 x=${x} 离岸 ${setback}`);
    if(i)assert.ok(x-frontage[i-1].x<4.2,'屋间仅留短巷');
  }
  for(let x=wharf.SEAM_X;x>=wharf.WHARF_LEFT;x-=.05){
    assert.ok(path.isWalkable(x,wharf.road(x)),`屋后主街受阻 x=${x}`);
  }
  const tea=mounted[0].points.find(p=>p.id==='wharf-tea');
  const tavern=frontage.at(-1);
  assert.ok(tea.anchors.some(({position:p})=>Math.hypot(p.x-tavern.x,p.z-wharf.road(tavern.x))<3),'从屋后主街可读酒肆');
  const v=new Vector3();
  for(const {obj,x} of mounted[0].boats){
    let clearance=Infinity;
    obj.traverse(mesh=>{
      if(!mesh.isMesh)return;
      const positions=mesh.geometry.attributes.position;
      for(let i=0;i<positions.count;i++){
        v.fromBufferAttribute(positions,i).applyMatrix4(mesh.matrixWorld);
        clearance=Math.min(clearance,-wharf.dryLand(v.x,v.z));
      }
    });
    assert.ok(Number.isFinite(clearance) && clearance>.1,`泊船 x=${x} 岸线余量 ${clearance}`);
  }
});

test('修车铺南北街绕牛车和作坊折返，西岸摊前小路通到平桥',async()=>{
  const {path,stage,scenery}=await assemble(true);
  stage.setOverview(true);
  scenery.updateMatrixWorld(true);
  const x=market.crossStreetX;
  assert(x(.44)-x(5.4)>2 && x(.44)-x(-3.5)>1.4 && x(-8)-x(-3.5)>1.4);
  for(const [lane,from,to] of [[x,-9.4,9.4],[gate.westLaneX,-6.85,1.1]]){
    for(let z=from;z<=to;z+=.04){
      assert.equal(path.surfaceAt(lane(z),z),'path');
      assert(path.isWalkable(lane(z),z),'街心被挡 '+[lane(z),z]);
    }
  }
  for(let u=gate.GATE_SEAM_X;u>gate.moatEastBank(-4);u-=.05){
    assert.equal(path.surfaceAt(u,gate.feederZ(u)),'water');
    assert(!path.isWalkable(u,gate.feederZ(u)));
  }
  const houses=['moat_north_house_a_group','moat_north_house_b_group'];
  for(const name of houses){
    const house=scenery.getObjectByName(name);
    assert(house.position.z < -7.5 && house.position.x > -136.5, name);
    assert(!path.isWalkable(house.position.x,house.position.z));
  }
  const sides=[0,0];
  stage.forEachPiece(({group,kind})=>{
    const {x,z}=group.position;
    if(kind!=='townsfolk' || z < -2 || z > 3.3)return;
    if(x > -152.9 && x < -149.6)sides[0]++;
    if(x > -146.4 && x < -142.2)sides[1]++;
  });
  assert(sides.every(n=>n>=14),'城楼两侧都要有候行人群');
});

test('挑夫背向画面走上北岸，篮筐避开桥柱，遇到小书生先让行',async()=>{
  const {path,mounted,stage}=await assemble();
  const part=mounted.find(p=>p.mansionGateGroup);
  const bridge=market.DITCH_BRIDGE_WEST_X;
  const person=part.root.children.find(n=>n.name==='porter_pole' && Math.abs(n.position.x-bridge)<.5);
  const p=person.position,start=p.clone();
  const pole=person.getObjectByName('porter_pole_bamboo');
  assert(pole.scale.z>1.7 && pole.children.every(load=>load.getObjectByName('woven_basket')));
  stage.setOverview(true);
  part.update(1,0,start);
  stage.setOverview(false);
  part.update(1,0,new Vector3(p.x,0,p.z-.25));
  assert.equal(p.z,start.z);
  const reader=new Vector3(bridge-.38,.012,-1.5);
  const box=new Box3();
  for(let i=0;i<180;i++){
    const z=p.z;
    part.update(1/30,i/30,reader);
    assert(p.z<=z && Math.cos(person.rotation.y)<-.99);
    assert.equal(p.y,path.heightAt(p.x,p.z));
    assert(!path.isWalkable(p.x,p.z));
    assert(path.isWalkable(bridge-.31,p.z));
    person.updateWorldMatrix(true,true);
    box.setFromObject(pole,true);
    assert(box.max.x<bridge+.61 && box.min.x>bridge,'两筐保持在桥面右侧');
  }
  assert(p.z<market.DITCH_Z-.95 && path.isWalkable(start.x,start.z));
});

test('平桥西口能看见城楼屋脊和门洞，过门后恢复主街方向',async t=>{
  const {stage}=await assemble();
  globalThis.window=new EventTarget();
  const player={position:new Vector3(-143.3,.012,1.42),velocity:new Vector3()};
  const follow=createFollowCamera({aspect:1000/650,world:stage}),{camera}=follow;
  const view=scrollCamera(new EventTarget(),follow,{resetInput(){}},null,{matches:false},()=>0,scrollFrame);
  t.after(()=>{view.dispose();delete globalThis.window});
  view.update(0,player);
  follow.snap(player);
  for(let i=0;i<90;i++)view.update(1/30,player);
  for(const at of [player.position.clone(),new Vector3(-148.2,6.04,-.65),new Vector3(-146.4,0,.6)]){
    at.project(camera);
    assert(Math.abs(at.x)<.98 && Math.abs(at.y)<.98);
  }
  const direction=new Vector3();
  assert(camera.getWorldDirection(direction).x<-.4);
  for(let i=0;i<180;i++){
    player.position.x-=.04;
    view.update(1/30,player);
  }
  assert(Math.abs(camera.getWorldDirection(direction).x)<.05);
});

test('六章合装后五处接缝均可双向穿行，斜点地面与键盘共用禁行区',async()=>{
  const {scenery,stage,common,catalog,rim,village,path,segments}=await assemble();
  stage.setOverview(true);
  scenery.updateMatrixWorld(true);
  const attached=new Set(),decks=[];
  scenery.traverseVisible(node=>{
    if(!node.isMesh || !node.userData.prototypeId)return;
    attached.add(node.userData.prototypeId);
    assert.ok(node.matrixWorld.elements.every(Number.isFinite),node.name);
    if(node.userData.prototypeId==='foot_planks')decks.push(node);
  });
  assert.deepEqual(attached,new Set(Object.values(catalog).flatMap(p=>Object.keys(p.items))));
  assert.equal(decks.length,2);
  for(const {x,c,s} of market.ditchBridges){
    for(let i=-5;i<=5;i++){
      const u=x+i*.08*s,z=market.DITCH_Z+i*.08*c;
      const ray=new Raycaster(new Vector3(u,2,z),new Vector3(0,-1,0));
      const hit=ray.intersectObjects(decks,false)[0];
      assert.ok(hit && Math.abs(hit.point.y-path.heightAt(u,z))<1e-5,'板面和行走高度需一致');
      assert.ok(path.isWalkable(u,z),'挑夫与桥柱之间要能错身');
    }
  }
  assert.deepEqual(market.ditchBridges.map(b=>b.x),[-122.4,-129.6]);
  for(const {x} of market.ditchBridges){
    const west=x===market.DITCH_BRIDGE_WEST_X;
    // The porter occupies the right edge of the second bridge only.
    assert.equal(path.isWalkable(x+.29,market.DITCH_Z+.21),!west);
    for(let z=0;z>=-3.1;z-=.05){
      for(const dx of [-.31,0,.31]){
        if(west && dx>0 && Math.abs(z-market.DITCH_Z-.21)<.27)continue;
        assert(path.isWalkable(x+dx,z),'两座小桥的入口都应能错身 '+[x+dx,z]);
      }
    }
  }
  const bucket=rim.getObjectByName('pail'),rope=rim.getObjectByName('well-rope');
  const boat=village.root.getObjectByName('skiff');
  for(let t=0;t<5;t+=.25){
    village.update(t);
    scenery.updateMatrixWorld(true);
    const grip=bucket.localToWorld(new Vector3(0,.27,0));
    const end=rope.localToWorld(new Vector3(0,.5,0));
    assert.ok(end.distanceTo(grip)<1e-5 && rope.scale.y>.06);
    assert.ok(Math.hypot(grip.x-well[0],grip.z-well[1])<.02);
    const vertices=boat.geometry.attributes.position;
    for(let i=0;i<vertices.count;i++){
      const p=new Vector3().fromBufferAttribute(vertices,i).applyMatrix4(boat.matrixWorld);
      assert.ok(p.x>bank(p.z,-1)&&p.x<bank(p.z,1),'共享小船不能穿岸');
    }
  }
  const player=traveller({scene:await model('scholar')},common.materials,scenery,path);
  for(const [{right:x},,road,dir] of segments){
    const z=road(x);
    for(const sign of [-1,1]){
      player.teleport(x-sign*.65,z,sign,0);
      for(let i=0;i<180 && (player.position.x-x)*sign<.65;i++){
        player.update(1/60,path.along(player.position,sign));
        assert.ok(path.isWalkable(player.position.x,player.position.z),dir);
      }
      assert.ok((player.position.x-x)*sign>=.6,dir+' '+sign+' '+player.position.toArray());
    }
    for(let i=-5;i<=5;i++){
      const u=x+i*.1;
      for(const v of [z,-2.65,0,2,5]){
        const target=new Vector3(u,.012,v);
        const origin=target.clone().add(new Vector3(.1,4,1));
        const hit=path.pickRay(new Ray(origin,target.sub(origin).normalize()));
        assert.equal(Boolean(hit),path.isWalkable(u,v),dir+' '+[u,v]);
        assert.equal(Boolean(path.pick(u,v)),Boolean(hit));
        if(v===z)assert.ok(hit,dir+' '+u+' 主路不可点按');
      }
    }
  }
});

test('六章建筑在远处贴页，城门与两端延墙随接近展开，退出全景恢复原状',async()=>{
  const {stage}=await assemble();
  const player={position:new Vector3(50,0,0)};
  const walls=[];
  stage.forEachPiece(piece=>{
    if(['house','inn','thatch_house','city_gate','earth_wall'].includes(piece.kind))walls.push(piece);
  });
  const tower=walls.find(p=>p.kind==='city_gate');
  function height(group){
    return new Box3().setFromObject(group,true).max.y-group.position.y;
  }
  assert(walls.length>=105);
  assert(height(tower.group)<.08);
  stage.update(0,1,player,[],true,12);
  for(const {group} of walls)assert(height(group)<.24,group.name+' '+group.position.x);
  stage.setOverview(true);
  const full=height(tower.group);
  assert(full>5);
  stage.setOverview(false);
  player.position.copy(tower.group.position);
  player.position.x+=8;
  stage.update(.1,2,player,[],false,0);
  assert(height(tower.group)<.08);
  player.position.x-=4;
  let intermediate=false;
  for(let i=0;i<90;i++){
    stage.update(1/60,3+i/60,player,[],false,0);
    const h=height(tower.group);
    if(h>.1 && h<full-.1)intermediate=true;
  }
  assert(intermediate && Math.abs(height(tower.group)-full)<.1);
  player.position.x+=5;
  for(let i=0;i<90;i++)stage.update(1/60,5+i/60,player,[],false,0);
  assert(height(tower.group)<.08);
  // At the same point a wider shot must include buildings, too.
  stage.update(0,7,player,[],true,12);
  assert(Math.abs(height(tower.group)-full)<.1);
});

test('城内十字巷转过五档视角，画内的屋、树和摊具持续展开，远处仍贴页',async t=>{
  const {stage}=await assemble();
  globalThis.window=new EventTarget();
  const player={position:new Vector3(-167.8,.012,.4),velocity:new Vector3()};
  const follow=createFollowCamera({aspect:1190/770,world:stage}),{camera}=follow;
  const view=scrollCamera(new EventTarget(),follow,{resetInput(){}},null,{matches:false},()=>0,scrollFrame);
  t.after(()=>{view.dispose();delete globalThis.window});
  const frustum=new Frustum(),matrix=new Matrix4(),box=new Box3();
  view.update(0,player);
  follow.snap(player);
  view.update(0,player);
  stage.update(0,0,player,[],true,view.margin,view.inFrame);
  let time=0;
  for(let i=0;i<5;i++){
    window.dispatchEvent(Object.assign(new Event('keydown'),{code:'KeyV'}));
    for(let j=1;j<=60;j++){
      view.update(1/30,player);
      stage.update(1/30,time+=1/30,player,[],false,view.margin,view.inFrame);
      if(j%3)continue;
      frustum.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse));
      let visible=0,flat=0;
      stage.forEachPiece(({group,fold})=>{
        if(group.position.x>-132){if(fold.progress===0)flat++;return}
        if(!frustum.intersectsBox(box.setFromObject(group)))return;
        visible++;
        assert.equal(fold.target,1,group.name+' 意外折回');
        assert(fold.progress>(j===60 ? .95 : .75),[i,j,group.name,group.position.x,fold.progress].join(' '));
      });
      assert(visible>10 && flat>100);
    }
  }
});

test('码头至城内连续两分钟采样，独立行人与驮畜避开静物及其他人',async()=>{
  const {stage,mounted,path}=await assemble(true);
  stage.setOverview(true);
  const actors=[];
  stage.forEachPiece(({group,kind})=>{
    if(group.position.x<-28 && ['townsfolk','horse','peddler','porter','tracker','donkey'].includes(kind)){
      actors.push({group,start:group.position.clone(),moves:false});
    }
  });
  for(let i=0;i<=1200;i++){
    for(const part of mounted)part.update?.(i?.1:0,i*.1);
    for(const a of actors){
      const p=a.group.position;
      a.moves ||= p.distanceTo(a.start)>.05;
      if(!a.moves)continue;
      assert(path.isWalkable(p.x,p.z),a.group.name+' 路线穿过静物或岸缘 '+[p.x,p.z]);
      for(const b of actors){
        if(a===b || Math.abs(p.x-b.group.position.x)>.31)continue;
        assert(p.distanceTo(b.group.position)>=.31,a.group.name+' 与 '+b.group.name+' 重叠 '+[p.x,p.z]);
      }
    }
  }
  assert(actors.filter(a=>a.moves).length>=45);
});

test('从郊外沿正街走到城内卷尾，再沿原路返回',async()=>{
  const {scenery,common,path}=await assemble();
  const player=traveller({scene:await model('scholar')},common.materials,scenery,path);
  const start=player.position.x;
  for(const [dir,limit] of [[-1,street.STREET_LEFT+.45],[1,start-.08]]){
    for(let i=0;i<10000 && dir*(limit-player.position.x)>0;i++){
      player.update(1/30,path.along(player.position,dir));
    }
    assert(dir*(limit-player.position.x)<=0,'主路阻断 '+player.position.toArray());
  }
});

test('城内百业的正街和十字巷连续可点，六处读画都有落脚处',async()=>{
  const {mounted,path,stage}=await assemble();
  const {root,points}=mounted.at(-1);
  stage.setOverview(true);
  const html=await readFile(new URL('../index.html',import.meta.url),'utf8');
  assert.equal(new Set(points.map(p=>p.id)).size,6);
  for(const {id,objects,anchors} of points){
    assert.equal(html.split('id="'+id+'-text"').length,2,id);
    assert(objects.length && objects.every(o=>o?.isObject3D),id);
    assert(anchors.some(({position:p})=>path.isWalkable(p.x,p.z)),id);
  }
  const clear=(x,z)=>{
    assert(path.isWalkable(x,z),'街口禁行 '+[x,z]);
    assert(path.pickRay(new Ray(new Vector3(x,4,z),new Vector3(0,-1,0))));
  };
  for(let x=street.STREET_LEFT+.48;x<street.STREET_SEAM_X;x+=.05){
    for(const dz of [-.23,0,.23])clear(x,street.road(x)+dz);
  }
  for(let z=-8.8;z<8.6;z+=.05){
    for(const dx of [-.19,0,.19])clear(street.crossing+dx,z);
  }
  for(const id of ['four_mouth_well','umbrella_stall','sunyang_hall','barrel_cart','west_residence']){
    const p=root.getObjectByName(id).position;
    assert.equal(path.pick(p.x,p.z),null,id);
  }
  const joints=[];
  root.traverse(n=>{if(n.userData.gesture)joints.push(n)});
  assert.equal(joints.filter(n=>n.userData.gesture==='lantern' && n.name.startsWith('sunyang_hall')).length,4);
  const bucket=joints.find(n=>n.userData.gesture==='draw_water');
  const line=joints.find(n=>n.userData.gesture==='well_line');
  const start=bucket.position.y;
  for(let i=0;i<=24;i++){
    stage.previewGestures(i*.1);
    assert(Math.abs(line.position.y-.16*line.scale.y-bucket.position.y-.247)<1e-6);
  }
  assert(bucket.position.y>start+.04);
});

test('南街两侧分列解字棚和王家立牌，桶车朝向街口，卷尾前景收成树丛',async()=>{
  const {mounted,path,stage}=await assemble();
  stage.setOverview(true);
  const {root,points}=mounted.at(-1);
  const find=id=>root.getObjectByName(id);
  const pawn=find('pawn_canopy'),sign=find('wang_post'),inn=find('wang_lodging');
  const cart=find('barrel_cart');
  const geometry=node=>new Box3().setFromObject(node,true);
  assert(geometry(pawn).max.x<geometry(cart).min.x);
  assert(geometry(cart).max.x<street.crossing && street.crossing<geometry(sign).min.x);
  assert(sign.position.x<inn.position.x && sign.position.z<inn.position.z);
  assert(inn.userData.foldAnchor===sign);
  assert(cart.rotation.y>0 && cart.rotation.y<Math.PI/2);
  const board=find('jie_board'),li=find('li_stall'),donkey=find('held_donkey');
  assert(board.position.x<donkey.position.x && donkey.position.x<cart.position.x);
  assert(sign.position.x<li.position.x && li.position.z<inn.position.z);
  const ink=(obj,text)=>obj.getObjectByName(obj.name+'_ink_0')?.userData.inscription===text;
  assert(ink(board,'解') && ink(li,'李家輸賣') && ink(sign,'久住王員外家'));
  assert(board.getObjectByName('jie_board_ink_0').rotation.x<-.2);
  const heads=[];
  pawn.traverse(n=>{if(n.userData.gesture==='look')heads.push(n)});
  assert.equal(heads.length,9);
  const well=points.find(p=>p.id==='street-well');
  const lots=well.objects.find(n=>n.getObjectByName('lot_stand'));
  assert(lots && lots.position.x>pawn.position.x && lots.position.x<cart.position.x);
  for(const obj of [donkey,board,lots]){
    assert(obj.userData.foldAnchor===pawn && well.objects.includes(obj));
  }
  assert(points.find(p=>p.id==='street-wing').objects.includes(li));
  assert(points.find(p=>p.id==='street-crossing').objects.includes(sign));
  for(const obj of [sign,pawn,cart,inn,li,donkey,lots,board])assert.equal(path.pick(obj.position.x,obj.position.z),null);
  for(const [x,z] of [[street.crossing,4],[-170.6,6.2],[-170.6,8]]){
    assert.equal(path.surfaceAt(x,z),'path');
    assert.ok(path.pick(x,z));
  }
  const end=root.children.filter(n=>n.position.x<-179 && n.position.z>3);
  assert(end.some(n=>n.name==='old_elm'));
  assert(!end.some(n=>n.name==='courtyard_roof'));
});

test('北巷四马并挽，孙羊店听众面向说书人，井台两副担子避开主路',async()=>{
  const {stage,mounted,path}=await assemble();
  const {root,points}=mounted.at(-1);
  stage.setOverview(true);
  const find=id=>root.getObjectByName(id);
  const cart=find('four_horse_cart'),teller=find('street_storyteller');
  cart.updateWorldMatrix(true,true);
  const horses=cart.getObjectByName('four_horse_cart_leaf').children.filter(n=>/^cart_horse_/.test(n.name));
  assert.equal(horses.length,4);
  const rows=horses.map(n=>new Box3().setFromObject(n,true)).sort((a,b)=>a.min.x-b.min.x);
  for(let i=0;i<4;i++){
    const row=rows[i],c=row.getCenter(new Vector3());
    assert(Math.abs(row.min.y-.012)<.025 && row.max.y>.7,'马蹄着地 '+[row.min.y,row.max.y]);
    assert.equal(path.pick(c.x,c.z),null,'挽马位置禁行');
    if(i)assert(rows[i-1].max.x<row.min.x,'并排的马不能重叠');
    assert(Math.abs(row.max.z-rows[0].max.z)<.2,'四匹马应横排');
  }
  const listeners=root.children.filter(n=>n.userData.foldAnchor===teller);
  assert.equal(listeners.length,17);
  for(const n of listeners){
    const dir=teller.position.clone().sub(n.position).normalize();
    assert(dir.dot(new Vector3(0,0,1).applyQuaternion(n.quaternion))>.98,n.name);
    assert(points.find(p=>p.id==='street-wing').objects.includes(n));
  }
  const arm=teller.getObjectByName('street_storyteller_leaf_gesture_1');
  const before=arm.quaternion.clone();
  stage.previewGestures(1);
  assert(arm.quaternion.angleTo(before)>1e-6);
  assert.equal(root.children.filter(n=>n.name==='basket_hawker').length,2);
  for(const id of ['street_wheelbarrow','street_storyteller','straw_rider','trinket_vendor','basket_hawker']){
    const node=find(id);
    assert(points.some(p=>p.objects.includes(node)),id+' 缺读画');
    assert.equal(path.pick(node.position.x,node.position.z),null,id+' 缺占地');
  }
});

test('六章共用画边，四侧留一个脚距，键盘和点按都不能走进装裱',async()=>{
  const {path,segments}=await assemble();
  const {left,right,top,bottom}=path.bounds;
  assert.deepEqual(path.bounds,{left:street.STREET_LEFT,right:paper.right,top:paper.top,bottom:paper.bottom});
  for(const [sheet,segment] of [[paper,basePath],...segments]){
    for(const edge of ['left','right','top','bottom'])assert.equal(segment.bounds[edge],sheet[edge]);
  }
  for(const [x,z,dx,dz] of [[left,.31,1,0],[right,0,-1,0],
      [street.crossing,top,0,1],[street.crossing,bottom,0,-1]]){
    for(const inset of [-.25,0,.1,CONFIG.player.radius+.01]){
      const u=x+inset*dx,v=z+inset*dz,ok=inset>CONFIG.player.radius;
      assert.equal(path.isWalkable(u,v),ok,[u,v].join());
      assert.equal(Boolean(path.pick(u,v)),ok);
      assert.equal(Boolean(path.pickRay(new Ray(new Vector3(u,3,v),new Vector3(0,-1,0)))),ok);
    }
  }
});

test('负重骆驼等书生让路再跟进，碰撞随行，全景和抵达后停步',async()=>{
  const {mounted,stage,segments}=await assemble();
  const train=mounted.find(scene=>scene.camelsGroup);
  const camel=train.camelsGroup.getObjectByName('bactrian_camel_plume');
  const path=segments[3][1];
  const start=camel.position.clone();
  const reader=start.clone();
  reader.x+=.87;
  const step=n=>{for(let i=0;i<n;i++)train.update(1/30,i/30,reader)};
  step(60);
  assert.equal(camel.position.x,start.x);
  reader.z=.74;
  step(60);
  assert.ok(camel.position.x>start.x);
  const midway=camel.position.clone();
  stage.setOverview(true);
  step(60);
  assert.ok(camel.position.equals(midway));
  stage.setOverview(false);
  for(let i=0;i<170;i++){
    step(1);
    const {x,z}=camel.position;
    assert.ok(path.clearance(x,z)<0 && path.isWalkable(x,.74));
    let contact=0;
    for(const id of ['fl','fr','bl','br']){
      const leg=camel.getObjectByName('bactrian_camel_plume_leg_'+id);
      const foot=new Vector3(),v=leg.geometry.attributes.position;
      let y=1;
      for(let k=0;k<v.count;k++)y=Math.min(y,foot.fromBufferAttribute(v,k).applyQuaternion(leg.quaternion).y+leg.position.y);
      assert.ok(y>-.0001 && y<.056);
      if(y<.0001)contact++;
    }
    assert.ok(contact>=2);
  }
  const end=camel.position.clone();
  assert.ok(Math.abs(end.distanceTo(start)-1.52)<1e-6);
  assert.ok(path.isWalkable(start.x,start.z));
  step(120);
  assert.ok(camel.position.equals(end));
});

test('沿河与城内各轿的人与轿共用折轴，四顶行轿的前后横木始终压在肩垫内',async()=>{
  const {stage,mounted,scenery}=await assemble();
  const market=mounted.find(scene=>scene.sedansGroup),street=mounted.at(-1);
  const chairs=scenery.getObjectsByProperty('name','street-sedan');
  assert.equal(chairs.length,4);
  assert.equal(market.sedansGroup.getObjectsByProperty('name','sedan_bearer').length,4);
  assert.equal(street.root.getObjectsByProperty('name','sedan_bearer').length,4);
  stage.setOverview(true);
  for(let frame=0;frame<120;frame++){
    const t=frame/12;
    market.update(1/12,t);
    street.update(1/12,t);
    for(const holder of chairs){
      const rig=holder.getObjectByName('black_sedan');
      const porters=holder.getObjectsByProperty('name','sedan_bearer');
      assert.equal(porters.length,2);
      const [hinge]=holder.children;
      assert.ok(hinge.userData.hinge);
      // Test the contact in world coordinates including a partial fold.
      hinge.rotation.x=Math.sin(t)*.75;
      holder.updateWorldMatrix(true,true);
      for(const porter of porters){
        const barX=porter.position.x<0 ? .94 : -.94;
        const body=porter.getObjectByName('sedan_bearer_body');
        for(const x of [-.177,.177]){
          const bar=rig.localToWorld(new Vector3(barX,.415,-x));
          const pad=body.localToWorld(new Vector3(x,.226,-.058));
          assert.ok(bar.distanceTo(pad)<1e-6,'横木脱手 '+bar.distanceTo(pad));
        }
      }
    }
  }
});
