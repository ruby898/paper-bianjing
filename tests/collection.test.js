import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshBasicMaterial,Scene,Group,Vector3} from 'three';
import {dressWharf} from '../src/paper/actors/collection.js';
import {bindGestures} from '../src/paper/actors/gestures.js';
import {paperStage} from '../src/scenes/01-countryside/stage.js';
import {buildWharf} from '../src/scenes/02-wharf/wharf.js';
import {wharfPacks} from '../src/scenes/02-wharf/index.js';
import {createWharfPath,dryLand as wharfLand} from '../src/scenes/02-wharf/terrain.js';
import {bridgePacks,createBridgePoints} from '../src/scenes/03-rainbow-bridge/index.js';
import {createBridgePath,bridgeToWorld,dryLand as bridgeLand} from '../src/scenes/03-rainbow-bridge/terrain.js';
import {buildEastNorth} from '../src/scenes/03-rainbow-bridge/east_north.js';
import {buildBridgeDrama} from '../src/scenes/03-rainbow-bridge/drama.js';
import {buildWestSouth} from '../src/scenes/03-rainbow-bridge/west_south.js';

const catalog=JSON.parse(await readFile(new URL('../tools/gallery/collection.json',import.meta.url)));
async function load(path){
  const bytes=await readFile(new URL('../public/'+path,import.meta.url));
  return (await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')).scene;
}

test('共享纸艺库逐件对应模型、原画点位和生成脚本，不以改色重复计数',async()=>{
  const seen=new Set(),ids=new Set();
  for(const [path,{script,items}] of Object.entries(catalog)){
    const library=await load(path);
    assert.equal(library.children.length,Object.keys(items).length);
    assert.equal(script,'bianjing_collection');
    for(const {name,geometry,userData} of library.children){
      assert(!ids.has(name),name);
      ids.add(name);
      const info=items[name];
      assert(info.name && info.category && info.point===userData.point,name);
      assert.match(info.point,/^0[1-6]-\d\d$/);
      const {position,color,uv}=geometry.attributes;
      assert.equal(color.count,position.count,name);
      assert.equal(uv.count,position.count,name);
      assert(position.array.every(Number.isFinite),name);
      const fingerprint=createHash('sha256').update(position.array).digest('hex');
      assert(!seen.has(fingerprint),name);
      seen.add(fingerprint);
    }
  }
  assert.ok(seen.size>=100);
});

test('码头将共享模型接入原折页，复用网格，保留系船挂点和桌凳净空',async()=>{
  const source=await load('scenes/02-wharf/paper.glb');
  const library=await load('shared/bianjing_table.glb');
  const dressed=dressWharf(source,library);
  const table=dressed.getObjectByName('dtbl_set');
  assert.equal(table.geometry,library.getObjectByName('wine_table').geometry);
  assert.notEqual(table.geometry,source.getObjectByName('dtbl_set').geometry);
  const bounds=table.geometry.boundingBox;
  assert(bounds.min.z>=-.425 && bounds.max.z<=.425 && bounds.max.x<=.285);
  const tie='mooring_post_tie';
  assert.deepEqual(source.getObjectByName(tie).position,dressed.getObjectByName(tie).position);
  const world=new Scene(),stage=paperStage(world);
  const mat=new MeshBasicMaterial();
  const wharf=buildWharf({gltfScene:dressed,sharedAssets:await load('scenes/01-countryside/paper.glb'),
    materials:{paper:()=>mat},stage,scenery:world,path:createWharfPath()});
  stage.setOverview(true);
  wharf.update(.016,0);
  const ids=new Set();
  world.traverse(o=>{if(o.userData.prototypeId)ids.add(o.userData.prototypeId);});
  assert.deepEqual([...ids].sort(),['dock_tie','freight_barrow','jar_stand','lot_stand','rest_seat','wine_table']);
  assert(wharf.boatsInWater());
});

async function packFixture(packs,path){
  const stock=new Group();
  for(const name of packs){
    const lib=await load('shared/bianjing_'+name+'.glb');
    stock.add(...lib.children);
  }
  const scenery=new Scene(),stage=paperStage(scenery);
  const material=new MeshBasicMaterial();
  return {scenery,stage,stock,path,sharedAssets:await load('scenes/01-countryside/paper.glb'),materials:{paper:()=>material}};
}

function assertMounted({scenery,stock},land,required){
  scenery.updateMatrixWorld(true);
  const ids=new Set(),v=new Vector3();
  const hulls=new Set(['towed_lighter','crossing_skiff','mat_barge','sculling_ferry','rush_skiff','cargo_punt']);
  scenery.traverse(node=>{
    const id=node.userData.prototypeId;
    if(!id)return;
    ids.add(id);
    assert.equal(node.geometry,stock.getObjectByName(id).geometry,id);
    assert(node.matrixWorld.elements.every(Number.isFinite),id);
    if(!hulls.has(id))return;
    const positions=node.geometry.attributes.position;
    for(let i=0;i<positions.count;i++){
      v.fromBufferAttribute(positions,i).applyMatrix4(node.matrixWorld);
      assert(land(v.x,v.z)<0,id+' 船体上岸 '+v.toArray());
    }
  });
  for(const id of required)assert(ids.has(id),id);
  return ids;
}

test('码头实装共享船具及摊货，后排新船不搁浅，纤夫与七人摇橹船保留原装配',async()=>{
  const ctx=await packFixture(wharfPacks,createWharfPath());
  const gltfScene=dressWharf(await load('scenes/02-wharf/paper.glb'),ctx.stock);
  const wharf=buildWharf({...ctx,gltfScene});
  ctx.stage.setOverview(true);
  for(const t of [0,1.6,3.4]){
    wharf.update(.016,t);
    const ids=assertMounted(ctx,wharfLand,['towed_lighter','crossing_skiff','mat_barge','sculling_ferry','river_pole',
      'wooden_capstan','rope_coil','draft_mule','bridled_horse','gangway','piles','water_porch','post_rail','stone_steps',
      'buns','pitcher_stove','slatted_wagon','mat_warehouse','tea_bay','ladder','river_swallow']);
    assert(ids.size>=40,ids.size);
    assert(wharf.boatsInWater());
    assert.equal(wharf.trackers.length,5);
    assert(wharf.towline.mastTop);
    assert(ctx.scenery.getObjectByName('barge_scull_rower_6_body'));
    assert(ctx.scenery.getObjectByName('skiff_core'));
    const ramp=ctx.scenery.getObjectByName('gangway');
    const shore=ramp.localToWorld(new Vector3(0,0,-.65));
    const deck=ramp.localToWorld(new Vector3(0,0,.65));
    assert(wharfLand(shore.x,shore.z)>0 && shore.y>0 && shore.y<.06);
    assert(wharfLand(deck.x,deck.z)<0 && deck.y>.35 && deck.y<.44);
  }
});

test('虹桥实装两岸货摊及船只后，桥面中央连续可走且保留两名轿夫的原轿',async()=>{
  const ctx=await packFixture(bridgePacks,createBridgePath());
  const part=name=>load('scenes/03-rainbow-bridge/'+name+'.glb');
  const dramaAssets=await part('drama');
  const east=buildEastNorth({...ctx,gltfScene:await part('east_north')});
  const drama=buildBridgeDrama({...ctx,gltfScene:dramaAssets});
  const west=buildWestSouth({...ctx,gltfScene:await part('west_south'),dramaAssets});
  const dispute=createBridgePoints({base:{},drama,westSouth:west}).find(p=>p.id==='bridge-dispute');
  assert.deepEqual(dispute.objects,[drama.sedan,drama.official]);
  ctx.stage.setOverview(true);
  for(const t of [0,2.1,4.3]){
    for(const section of [east,drama,west])section.update(.016,t);
    const ids=assertMounted(ctx,bridgeLand,['cargo_punt','rush_skiff','crossing_skiff','stern_oar','paper_fan',
      'open_litter','pack_frame','round_stool','plum_vase','cutlery','slips','carrying_box','shade_mat','peddler']);
    assert(ids.size>=25,ids.size);
    assert(drama.sedan.getObjectByName('bridge_sedan_body'));
    assert(drama.crisisBarge.getObjectByName('crisis_barge_body'));
    assert(ctx.scenery.getObjectByName('sb_shouter_boat_shouter'));
  }
  for(let u=-6;u<=6;u+=.2){
    const lanes=[-.52,-.36,-.18,0,.18,.36,.52].map(v=>bridgeToWorld(u,v));
    assert(lanes.some(({x,z})=>ctx.path.isWalkable(x,z)),u);
  }
});

// Sample the animated shoe vertices. Testing the route endpoints or a
// character's origin would miss a toe cutting across the inside of a bend.
function footprint(obj,land){
  const shoes=[];
  obj.traverse(mesh=>{
    if(!mesh.isMesh || !/_leg_[lr]$/.test(mesh.name))return;
    const {position}=mesh.geometry.attributes;
    const bottom=mesh.geometry.boundingBox.min.y;
    const points=new Map();
    for(let i=0;i<position.count;i++){
      if(position.getY(i)>bottom+.035)continue;
      const v=new Vector3().fromBufferAttribute(position,i);
      points.set(v.toArray().join(','),v);
    }
    shoes.push({mesh,points});
  });
  assert.equal(shoes.length,2,obj.name);
  const v=new Vector3();
  const last=new Vector3();
  let min=Infinity,minX=Infinity,maxX=-Infinity,minZ=Infinity,maxZ=-Infinity,travel=0;
  return {
    sample(){
      obj.updateWorldMatrix(true,true);
      const {x,z}=obj.position;
      // A porter can walk almost parallel to Z. Measure the full ground track.
      if(minX!==Infinity)travel+=Math.hypot(x-last.x,z-last.z);
      last.copy(obj.position);
      minX=Math.min(minX,x);maxX=Math.max(maxX,x);
      minZ=Math.min(minZ,z);maxZ=Math.max(maxZ,z);
      min=Math.min(min,land(x,z));
      for(const {mesh,points} of shoes){
        for(const point of points.values()){
          v.copy(point).applyMatrix4(mesh.matrixWorld);
          min=Math.min(min,land(v.x,v.z));
        }
      }
    },
    verify(){
      const span=Math.hypot(maxX-minX,maxZ-minZ);
      assert(span>.2 && travel>=1.98*span,(obj.name||shoes[0].mesh.name)+' 未走完整个往返');
      assert(min>.18,(obj.name||shoes[0].mesh.name)+' 鞋履越出岸缘或过于贴水 '+min);
    },
  };
}

test('码头和虹桥两岸的32名行人完整往返，双脚及转身全程在岸上',async()=>{
  const wharfCtx=await packFixture(wharfPacks,createWharfPath());
  const gltfScene=dressWharf(await load('scenes/02-wharf/paper.glb'),wharfCtx.stock);
  const wharf=buildWharf({...wharfCtx,gltfScene});
  wharfCtx.stage.setOverview(true);

  const ctx=await packFixture(bridgePacks,createBridgePath());
  ctx.townsfolkAssets=await load('shared/townsfolk.glb');
  const east=buildEastNorth({...ctx,gltfScene:await load('scenes/03-rainbow-bridge/east_north.glb')});
  const west=buildWestSouth({...ctx,gltfScene:await load('scenes/03-rainbow-bridge/west_south.glb')});
  ctx.stage.setOverview(true);
  const southwest=['merchant_hat','woman_lotus','scholar_white','peddler_hat'].map(name=>west.root.getObjectByName(name));
  const traces=[
    ...[...wharf.walkers,...wharf.trackers].map(({obj})=>footprint(obj,wharfLand)),
    ...east.walkers.map(({obj})=>footprint(obj,bridgeLand)),
    ...southwest.map(obj=>footprint(obj,bridgeLand)),
  ];
  assert.equal(traces.length,32);
  const blue=east.walkers.find(w=>w.role==='citizen_indigo');
  assert(blue.actor.head && blue.actor.sleeves.length===2);
  const post=east.root.getObjectByName('ne_mooring_post_tie');
  const postPos=post.getWorldPosition(new Vector3());
  // The longest cycle is 51.12 s. Sample every tenth of a second, including
  // the turn and both directions of travel, independent of initial phase.
  for(let i=0;i<=530;i++){
    for(const part of [wharf,east,west])part.update(i?.1:0,i*.1);
    for(const trace of traces)trace.sample();
    for(const {obj,asset} of wharf.walkers){
      if(asset==='peddler')assert(Math.hypot(obj.position.x+54.31,obj.position.z+3.65)>.95,'货郎挑担应绕开伞下柜台');
    }
    for(const {obj} of east.walkers){
      assert(Math.hypot(obj.position.x-postPos.x,obj.position.z-postPos.z)>.32,'北岸系船桩应避让行人');
    }
  }
  for(const trace of traces)trace.verify();
});

test('组合纸偶保留独立头部，挑夫扶杆的手臂与扁担同步，挂筐保持下垂',async()=>{
  const west=await load('scenes/04-riverside-market/mansion_west.glb');
  for(const [id,count] of Object.entries({
    dual_sedans:8,running_boy:1,wandering_monk:1,fan_man:3,
    west_ox_cart_half:2,nw_pig_alley:3,mansion_gate:7,
  })){
    const model=west.getObjectByName(id),heads=[];
    model.traverse(node=>{
      if(['look','sleep'].includes(node.userData.gesture))heads.push(node);
    });
    assert(heads.length>=count,id+' 缺少可动头部');
    const animate=bindGestures(model);
    animate(0);
    const initial=heads[0].quaternion.clone();
    animate(1);
    assert(initial.angleTo(heads[0].quaternion)>1e-5,id);
    animate(1,0);
    assert(heads.every(head=>Math.abs(head.quaternion.w-1)<1e-6),id+' 合页后仍有偏转');
  }
  const bridge=await load('scenes/03-rainbow-bridge/west_south.glb');
  const carrier=bridge.getObjectByName('sw_porter');
  const yoke=carrier.getObjectByName('sw_porter_yoke');
  const arm=carrier.getObjectByName('sw_porter_arm_r');
  const animate=bindGestures(carrier);
  for(let i=0;i<40;i++){
    animate(.1*i);
    assert.equal(arm.rotation.z,yoke.rotation.z);
    for(const side of ['l','r']){
      const basket=carrier.getObjectByName('sw_porter_basket_'+side);
      assert.equal(basket.parent,yoke);
      assert(Math.abs(basket.rotation.z+yoke.rotation.z)<1e-6);
    }
  }
});
