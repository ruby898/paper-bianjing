import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshBasicMaterial,Scene,Group,Vector3,Matrix4,Triangle} from 'three';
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
    assert(shore.x>deck.x+1 && shore.z<deck.z-1,'跳板从船头斜向画面右上方');
    assert(shore.distanceTo(new Vector3(-39.88,.023,2.65))<.001,'岸端固定');
    const bow=wharf.boats.find(b=>b.name==='barge_dock').obj;
    assert(bow.worldToLocal(deck.clone()).distanceTo(new Vector3(1.68,.428,-.135))<.001,'船端随船头起伏');
    assert(wharfLand(shore.x,shore.z)>0 && shore.y>0 && shore.y<.06);
    assert(wharfLand(deck.x,deck.z)<0 && deck.y>.43 && deck.y<.49);
  }
});

test('斜街两辆马车前后错开，三名脚夫从车前扛包上坡',async()=>{
  const ctx=await packFixture(wharfPacks,createWharfPath());
  const gltfScene=dressWharf(await load('scenes/02-wharf/paper.glb'),ctx.stock);
  const {walkers}=buildWharf({...ctx,gltfScene});
  ctx.stage.setOverview(true);
  ctx.scenery.updateMatrixWorld(true);
  const carts=ctx.scenery.getObjectsByProperty('name','slatted_wagon');
  const horses=ctx.scenery.getObjectsByProperty('name','bridled_horse');
  assert.equal(carts.length,2);
  const positions=carts.map(cart=>cart.getWorldPosition(new Vector3()));
  assert(Math.abs(positions[0].z-positions[1].z)>1.4);
  for(const cart of carts){
    const team=horses.map(h=>cart.worldToLocal(h.getWorldPosition(new Vector3())));
    assert.equal(team.filter(v=>v.x>1 && v.x<1.5 && Math.abs(v.z)<.02).length,1,'一车一马，马在双辕之间');
  }
  const crew=walkers.filter(w=>w.asset==='porter' && w.x0<-55 && w.x0>-59);
  assert.equal(crew.length,3);
  for(const w of crew){
    assert(w.x1<w.x0 && w.z1<w.z0 && w.z1>Math.max(...positions.map(p=>p.z)));
    const body=w.obj.getObjectByName('porter_body');
    body.geometry.computeBoundingBox();
    assert(body.geometry.boundingBox.max.y>.56,'货捆露出肩头');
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

test('四马各自低头时缰绳仍接到马衔，城内挑筐的提绳随杆端移动',async()=>{
  const street=await load('scenes/06-city-street/street.glb');
  const cart=street.getObjectByName('four_horse_cart');
  const carrier=street.getObjectByName('basket_hawker');
  const drive=bindGestures(cart),carry=bindGestures(carrier);
  const joints=(root,kind)=>{
    const result=[];
    root.traverse(node=>{if(node.userData.gesture===kind)result.push(node)});
    return result;
  };
  const reins=joints(cart,'rein').map(node=>{
    const neck=node.parent.children.find(c=>c.userData.gesture==='horse_neck');
    const delta=new Vector3().fromArray(node.userData.offset);
    const bit=delta.clone().add(node.position).sub(neck.position);
    return {node,neck,delta,bit};
  });
  assert.equal(new Set(reins.map(r=>r.neck)).size,4);
  assert.equal(joints(cart,'drive').length,1);
  assert.equal(joints(cart,'push_cart').length,1);
  const [yoke]=joints(carrier,'balance');
  const baskets=joints(carrier,'hanging_basket').map(node=>({node,arm:node.position.clone().sub(yoke.position)}));
  assert.equal(baskets.length,2);
  const dipped=new Set();
  for(let i=0;i<=100;i++){
    drive(i/10);
    carry(i/10);
    for(const {node,neck,delta,bit} of reins){
      const end=delta.clone().applyQuaternion(node.quaternion).multiplyScalar(node.scale.x).add(node.position);
      const jaw=bit.clone().applyQuaternion(neck.quaternion).add(neck.position);
      assert.ok(end.distanceTo(jaw)<1e-6);
      if(neck.rotation.z<-.09)dipped.add(neck);
    }
    for(const {node,arm} of baskets){
      const tip=arm.clone().applyQuaternion(yoke.quaternion).add(yoke.position);
      assert.ok(tip.distanceTo(node.position)<1e-6);
      assert.ok(Math.abs(node.rotation.z)<.03);
    }
  }
  assert.equal(dipped.size,4);
  drive(11,0);
  carry(11,0);
  for(const {node} of reins)assert.ok(Math.abs(node.scale.x-1)<1e-6);
  for(const {node,arm} of baskets)assert.ok(arm.clone().add(yoke.position).distanceTo(node.position)<1e-6);
});

test('修车匠抬锤两次再歇手，锤柄与双袖共用固定肩轴',async()=>{
  const shop=await load('scenes/04-riverside-market/wheelwright_carts.glb');
  let arm;
  shop.traverse(n=>{if(n.userData.gesture==='strike')arm=n});
  const pose=bindGestures(shop);
  const base=arm.position.clone();
  for(const [time,angle] of [[.67,.46],[1.32,0],[1.79,.46*.72],[2.9,0]]){
    pose(time);
    assert.ok(Math.abs(arm.rotation.z-angle)<1e-6);
    assert.ok(arm.position.equals(base));
  }
  pose(.67,0);
  assert.equal(arm.rotation.z,0);
});

test('汲水、挑筐、双手撑篙和接绳时，肘部相接且手掌不离握点',async()=>{
  const city=await load('scenes/06-city-street/street.glb');
  const bridge=await load('scenes/03-rainbow-bridge/drama.glb');
  for(const [rig,expected] of [
    [city.getObjectByName('four_mouth_well'),{well_line:2}],
    [city.getObjectByName('basket_hawker'),{balance:1}],
    [bridge.getObjectByName('crisis_barge'),{push_pole:8,catch_rope:2,winch:4}],
  ]){
    const animate=bindGestures(rig,41);
    const constraints=[],counts={},supports=new Map();
    rig.traverse(upper=>{
      if(upper.userData.gesture!=='upper_arm')return;
      const find=id=>upper.parent.children.find(n=>n.userData.slot===id);
      const lower=find(upper.userData.forearm),anchor=find(upper.userData.anchor);
      const type=anchor.userData.gesture;
      counts[type]=(counts[type]||0)+1;
      const offset=new Vector3().fromArray(upper.userData.grip);
      const arm=lower.position.clone().sub(upper.position);
      const palm=anchor.position.clone().add(offset).sub(lower.position);
      if(supports.has(anchor))assert.ok(offset.distanceTo(supports.get(anchor))>.035);
      supports.set(anchor,offset);
      assert.ok(arm.length()>.09 && palm.length()>.09 && arm.length()<.18 && palm.length()<.18);
      constraints.push(()=>{
        const elbow=arm.clone().applyQuaternion(upper.quaternion).add(upper.position);
        assert.ok(elbow.distanceTo(lower.position)<1e-6,upper.name);
        const grip=offset.clone().applyQuaternion(anchor.quaternion).add(anchor.position);
        const hand=palm.clone().applyQuaternion(lower.quaternion).add(lower.position);
        assert.ok(hand.distanceTo(grip)<1e-6,lower.name);
      });
    });
    assert.deepEqual(counts,expected);
    assert.equal(supports.size,expected.push_pole?6:1);
    for(let i=0;i<320;i++){
      animate(i/30,i<300?1:(319-i)/19);
      for(const check of constraints)check();
    }
  }
});

test('虹桥四根船篙的整个杆身与船工头部保持间隙',async()=>{
  const bridge=await load('scenes/03-rainbow-bridge/drama.glb');
  const crew=bridge.getObjectByName('crisis_barge_body');
  const poles=crew.children.filter(n=>n.userData.gesture==='push_pole');
  const heads=crew.children.filter(n=>n.userData.gesture==='watch');
  assert.equal(poles.length,4);
  assert.equal(heads.length,16);
  // Transform the actual bamboo triangles into each head's local axes.
  // Loose world-space boxes would falsely collide on diagonal strokes.
  const triangle=new Triangle(),matrix=new Matrix4();
  for(const head of heads)head.geometry.computeBoundingBox();
  for(const seed of [0,124]){
    const animate=bindGestures(crew,seed);
    for(let frame=0;frame<150;frame++){
      animate(frame/15);
      crew.updateMatrixWorld(true);
      for(const pole of poles){
        const {attributes:{position},index}=pole.geometry;
        for(const head of heads){
          if(head.position.distanceTo(pole.position)>1.25)continue;
          matrix.copy(head.matrixWorld).invert().multiply(pole.matrixWorld);
          for(let i=0;i<(index?.count??position.count);i+=3){
            triangle.setFromAttributeAndIndices(position,index?.getX(i)??i,index?.getX(i+1)??i+1,index?.getX(i+2)??i+2);
            triangle.a.applyMatrix4(matrix);
            triangle.b.applyMatrix4(matrix);
            triangle.c.applyMatrix4(matrix);
            assert.ok(!head.geometry.boundingBox.intersectsTriangle(triangle),pole.name+' 碰到 '+head.name);
          }
        }
      }
    }
    animate(0,0);
  }
});
