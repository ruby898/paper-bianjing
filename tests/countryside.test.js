import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Box3,Scene,Vector3,OrthographicCamera,Color,Raycaster,DoubleSide,MeshBasicMaterial } from 'three';
import { caravan } from '../src/scenes/01-countryside/caravan.js';
import { traveller } from '../src/scenes/01-countryside/traveller.js';
import { path,road,deck,bridgeX,startX,lane,track,stream,bend,bank,bridgeDip } from '../src/scenes/01-countryside/route.js';
import { paperStage,plant } from '../src/scenes/01-countryside/stage.js';
import { placeInn,porchDip } from '../src/scenes/01-countryside/inn.js';
import { crossroads } from '../src/scenes/01-countryside/crossroads.js';
import { sheet } from '../src/scenes/01-countryside/fields.js';
import { placeYard,cottages,hurdles,roller } from '../src/scenes/01-countryside/yard.js';
import { sceneNotes } from '../src/scenes/01-countryside/reading.js';
import { villagers } from '../src/scenes/01-countryside/villagers.js';
import { createControls } from '../src/paper/player/controls.js';
import { CONFIG } from '../src/paper/core/config.js';
import { state } from '../src/paper/core/state.js';
import { paper,trails,bounds,nearTrail,onBridge,shore,dryLand,inletStart,inletEnd } from '../src/scenes/01-countryside/terrain.js';
import { arrange,fences,generateMargin,houses,plants,well } from '../src/scenes/01-countryside/planting.js';
import { framing,revealMargin,scrollCamera } from '../src/scroll-camera.js';
import { createFollowCamera } from '../src/paper/camera/follow.js';
import { structures } from '../src/scenes/01-countryside/landscape.js';

async function load(file){
  const bytes=await readFile(new URL('../public/'+file,import.meta.url));
  return new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
}
const {scene}=await load('scenes/01-countryside/paper.glb');
const scholar=await load('scholar.glb');
const materials={paper:()=>scene.getObjectByName('reed').material};
const hero=()=>traveller(scholar,materials,new Scene());
const extent=node=>new Box3().setFromObject(node,true).getSize(new Vector3());

test('驴头和驮筐从左右两侧先看到墨色细节，印面朝外且层距对称',()=>{
  // Probe the exported surface rather than just checking that ink exists
  // somewhere behind the blanket. Local +Z points towards the muzzle.
  const samples=[
    ['donkey_head', .004,.079,'322928'], // eye
    ['donkey_head',-.129,.217,'493736'], // nostril
    ['donkey_head',-.058,.141,'a8412c'], // bridle
    ['donkey_head', .180,.024,'df9e79'], // ear
    ['donkey_body', .011,.017,'c59253'], // basket
    ['donkey_body', .046,.020,'f2cc89'], // weft
    ['donkey_body', .106,.020,'89603c'], // warp
    ['donkey_body', .046,.075,'6c462f'], // strap
    ['hoof',-.281,.012,'4d3e36'],
  ];
  for(const [name,y,z,ink] of samples){
    const mesh=scene.getObjectByName(name).clone();
    mesh.material=mesh.material.clone();
    mesh.material.side=DoubleSide;
    const sides=[-1,1].map(sign=>{
      const ray=new Raycaster(new Vector3(sign,y,z),new Vector3(-sign,0,0));
      const [hit]=ray.intersectObject(mesh);
      assert.ok(hit && hit.face.normal.x*sign>0,name+' '+ink+' 表面朝向');
      const color=new Color().fromBufferAttribute(mesh.geometry.attributes.color,hit.face.a);
      assert.equal(color.getHexString(),ink,name+' 印刷层被遮挡');
      return sign*hit.point.x;
    });
    assert.ok(Math.abs(sides[0]-sides[1])<1e-5,name+' 两侧层距');
    mesh.material.dispose();
  }
});

test('小书生双手空着、背负书箧、四向步态，停下后回到静止姿势，身高小于驮驴',()=>{
  const player=hero();
  const find=name=>player.group.getObjectByName(name);
  assert.equal(find('book'),undefined);
  for(const side of ['l','r'])assert.equal(find('arm_'+side).children.length,0);
  assert.equal(find('book_case').parent,find('body'));
  assert.equal(find('scroll').parent,find('book_case'));
  for(const part of ['head','body','arm_l','arm_r','leg_l','leg_r']){
    assert.ok(player.parts[part]?.pivot,part);
  }
  assert.ok(!find('lantern') && !find('base_tab'));
  const herd=caravan(scene,materials);
  const height=extent(find('traveller')).y;
  assert.ok(Math.abs(height-CONFIG.TRAVELLER_HEIGHT)<.01);
  assert.ok(extent(find('head')).x<.21 && extent(find('body')).z>.13);
  for(const animal of herd.root.children.filter(actor=>actor.name==='donkey'))assert.ok(extent(animal).y>height);
  for(const [x,z] of [[-1,0],[1,0],[0,-1],[0,1]]){
    player.teleport(startX,road(startX));
    let swing=0;
    for(let i=0;i<26;i++){
      player.update(1/60,{x,z});
      const a=find('arm_l_pivot').rotation.x,b=find('arm_r_pivot').rotation.x;
      swing=Math.max(swing,Math.abs(a));
      assert.ok(Math.abs(a+b)<1e-6);
    }
    assert.ok(swing>.25);
    assert.ok(player.gait.phase>0 && player.gait.blend>.7);
    assert.ok(player.group.getWorldDirection(new Vector3()).dot(new Vector3(x,0,z))>.98);
    for(let i=0;i<50;i++)player.update(1/60,{x:0,z:0});
    assert.equal(player.gait.blend,0);
  }
});

test('按键沿路双向跨桥，到卷边停下，桥边和驮筐各留出空间',()=>{
  const player=hero();
  for(const dir of [-1,1]){
    let crossed=false;
    const frames=Math.ceil((bounds.right-bounds.left)*1.35/CONFIG.player.speed*60);
    for(let i=0;i<frames;i++){
      const prev=player.position.clone();
      player.update(1/60,path.along(prev,dir));
      const {x,y,z}=player.position;
      assert.ok(path.isWalkable(x,z));
      assert.ok(prev.distanceTo(player.position)<.024);
      assert.ok(z-lane(x)>=.4699);
      if(deck(x)>0){
        crossed=true;
        assert.ok(Math.abs(y-deck(x)-.012)<.018);
        assert.ok(Math.abs(z-road(bridgeX))<=.371);
      }
    }
    assert.ok(crossed && dir*(player.position.x-bridgeX)>5);
    assert.equal(player.speed,0);
  }
});

test('河面不设目标，桥面点按会让开驴队',()=>{
  assert.equal(path.pick(bridgeX,1),null);
  const goal=path.pick(bridgeX,-.15);
  assert.equal(goal.x,bridgeX);
  assert.ok(path.isWalkable(goal.x,goal.z) && goal.z-lane(bridgeX)>.46);
});

test('一趟驴队在桥头等候，四蹄错步，80 秒内每位成员只过一次桥',()=>{
  const herd=caravan(scene,materials);
  const group=herd.root.children;
  assert.deepEqual(group.map(m=>m.name),['drover','donkey','donkey','donkey','donkey','donkey','rear']);
  const hoofs=group[1].children.filter(c=>c.name==='hoof');
  const originalPose=hoofs.map(h=>h.rotation.x);
  const boot=group[0].getObjectByName('boot');
  const initial=boot.rotation.x;
  herd.update(.11);
  assert.notEqual(initial,boot.rotation.x);
  assert.equal(hoofs.length,4);
  assert.ok(hoofs.every((h,i)=>Math.abs(h.rotation.x-originalPose[i])>.001));
  for(let i=0;i<600;i++)herd.update(.05);
  const feet=hoofs.map(leg=>new Vector3(0,-.299,0).applyEuler(leg.rotation).add(leg.position));
  assert.ok(feet.every(p=>Math.abs(p.y)<.006));
  assert.ok(Math.abs(feet[0].z-feet[2].z)>.05 && Math.abs(feet[1].z-feet[3].z)>.05);
  assert.ok(group[0].position.x>bridgeX+1.36);
  assert.ok(group[0].position.x-group.at(-1).position.x>3);
  assert.ok(group[0].position.z-group.at(-1).position.z>3);
  const crossings=group.map(()=>0);
  const player=hero();
  player.teleport(bridgeX,road(bridgeX)+.18);
  const fixed=player.position.clone();
  for(let i=0;i<1600;i++){
    const prev=group.map(a=>a.userData.routeDistance);
    herd.update(.05,i===0);
    player.update(.05,{x:0,z:0});
    assert.deepEqual(player.position,fixed);
    for(const [j,actor] of group.entries()){
      const {x,y,z}=actor.position;
      const s=actor.userData.routeDistance;
      const point=track(s);
      assert.ok(s<=prev[j] && prev[j]-s<.024);
      assert.ok(Math.hypot(point.x-x,point.z-z)<1e-6);
      if(j)assert.ok(s-group[j-1].userData.routeDistance>(j===1||j===6 ? .74 : .95));
      if(s>bend)assert.ok(x-stream(z)>1.1 && y===.013);
      else assert.ok(Math.abs(y-deck(x)-.013)<1e-5);
      if(prev[j]>bridgeX && s<=bridgeX)crossings[j]++;
    }
  }
  assert.deepEqual(crossings,[1,1,1,1,1,1,1]);
  assert.ok(group.at(-1).position.x<bridgeX-1.36);
});

test('四片柳树收展、折返、反向中断后均能重新稳定',()=>{
  const world=new Scene(),stage=paperStage(world),player=hero();
  const fold=plant(stage,scene,materials,'willow',1,-1,1,0);
  assert.equal(fold.flaps.length,4);
  let time=0;
  function walk(x,n){
    player.teleport(x,road(x));
    for(let i=0;i<n;i++)stage.update(1/60,time+=1/60,player,[]);
  }
  walk(1,160);
  const tree=world.children[0];
  assert.ok(fold.settled && fold.progress===1 && extent(tree).z>1 && extent(tree).y>1.6);
  walk(-6,12);
  assert.equal(fold.target,0);
  walk(1,160);
  assert.equal(fold.progress,1);
  walk(-6,180);
  assert.ok(fold.settled && fold.progress===0 && extent(tree).y<.04);
  walk(1,160);
  assert.equal(fold.progress,1);
});

test('屋墙和屋面可分别折叠，有队伍在桥上时桥面保持展开',()=>{
  const world=new Scene(),stage=paperStage(world),player=hero();
  structures(stage,materials);
  const house=world.getObjectByName('house'),bridge=world.getObjectByName('bridge');
  assert.equal(bridge.children.filter(o=>o.name==='trestle').length,2);
  assert.equal(house.children.filter(o=>o.userData.hinge).length,6);
  stage.update(0,0,player,[],true);
  assert.ok(extent(house).y>1.23 && extent(bridge).y>.25 && extent(bridge).y<.36);
  player.teleport(house.position.x-6,house.position.z);
  stage.update(0,0,player,[{position:{x:bridgeX,z:.18}}],true);
  // In the hysteresis band the open house stays open.
  assert.ok(extent(house).y>1.23);
  player.teleport(-7.8,road(-7.8));
  stage.update(0,0,player,[{position:{x:bridgeX,z:.18}}],true);
  assert.ok(extent(house).y<.07);
  // Only the right edge of this short prototype is beyond the bridge's closing radius.
  player.teleport(4.85,road(4.85));
  stage.update(0,0,player,[{position:{x:bridgeX,z:.18}}],true);
  assert.ok(extent(bridge).y>.25 && extent(bridge).y<.36);
  stage.update(0,0,player,[],true);
  assert.ok(extent(bridge).y<.04);
});

test('全景临时展开景物，退出时还原正在收折的纸件且不中断弹簧',()=>{
  const world=new Scene(),stage=paperStage(world),player=hero();
  const fold=plant(stage,scene,materials,'willow',1,-1,1,0);
  stage.update(0,0,player,[],true);
  player.teleport(-6,road(-6));
  for(let i=1;i<=30;i++)stage.update(1/60,i/60,player,[]);
  const progress=fold.progress;
  const before=extent(world);
  assert.ok(progress>0 && progress<1);
  stage.setOverview(true);
  assert.ok(extent(world).y>1.6);
  stage.setOverview(false);
  assert.ok(extent(world).distanceTo(before)<1e-6);
  assert.equal(fold.progress,progress);
  for(let i=0;i<130;i++)stage.update(1/60,1+i/60,player,[]);
  assert.equal(fold.progress,0);
});

test('相距十个单位的前后两棵柳树能同时展开，小步往返和转向不触发收折',()=>{
  const stage=paperStage(new Scene()),player=hero();
  const trees=[-5,5].map(x=>plant(stage,scene,materials,'willow',x,-1,1,0));
  player.teleport(0,road(0));
  stage.update(0,0,player,[],true);
  assert.deepEqual(trees.map(tree=>tree.progress),[1,1]);
  for(const dir of [-1,1,-1,1]){
    for(let i=0;i<60;i++){
      player.update(1/60,path.along(player.position,dir));
      stage.update(1/60,i/60,player,[]);
      assert.ok(trees.every(tree=>tree.target===1 && tree.settled));
    }
  }
  player.teleport(2,road(2));
  stage.update(1/60,5,player,[]);
  assert.deepEqual(trees.map(tree=>tree.target),[0,1]);
});

test('歇脚店各纸件开合，保留棚下空地，店旁人物不穿墙或树干',()=>{
  const world=new Scene(),stage=paperStage(world),player=hero();
  const village=villagers(scene,materials);
  const inn=placeInn(stage,scene,materials,village.host);
  const {x,z}=inn.position;
  player.teleport(x+.36,z+1.32);
  stage.update(0,0,player,[],true);
  world.updateMatrixWorld(true);
  assert.ok(inn.children.every(c=>c.userData.hinge));
  const size=extent(inn);
  assert.ok(size.y>1.2 && size.z>1.8 && size.x>2.2);
  const box=name=>new Box3().setFromObject(inn.getObjectByName('inn_'+name),true);
  for(const i of [0,1]){
    const seat=box('seat'+i);
    assert.ok(seat.intersectsBox(box('trestle'+i)));
    const p=seat.getCenter(new Vector3());
    assert.equal(path.pick(p.x,p.z),null);
  }
  assert.ok(box('posts').intersectsBox(box('shade')));
  for(const dx of [-.022,1.122])assert.equal(path.pick(x+dx,z+1.026),null);
  for(let t=.97;t<1.65;t+=.02)assert.ok(path.isWalkable(x+.34,z+t));
  for(let i=0;i<150;i++){
    village.update(i*.1);
    const p=village.host.getWorldPosition(new Vector3());
    assert.ok(path.isWalkable(p.x,p.z));
    assert.ok(Math.abs(p.y-.012)<.001);
  }
  // Compare the same stride. A moving boot changes the bounds of the assembly.
  village.update(0);
  player.teleport(startX,road(startX));
  stage.update(0,0,player,[],true);
  for(let i=0;i<60;i++){
    village.update(i*.2);
    world.updateMatrixWorld(true);
    assert.ok(new Box3().setFromObject(village.host,true).min.y>=0);
    assert.ok(extent(inn).y<.07);
  }
  village.update(0);
  stage.setOverview(true);
  assert.ok(extent(inn).y>1.2);
  stage.setOverview(false);
  assert.ok(extent(inn).y<.07);
  player.teleport(x,road(x));
  for(let i=0;i<160;i++)stage.update(1/60,i/60,player,[]);
  assert.ok(Math.abs(extent(inn).y-size.y)<.01);
});

test('茅舍前后各树展开后树冠保持间距，带鸟窝的树不压住篱口',()=>{
  const world=new Scene(),stage=paperStage(world),player=hero();
  for(const item of plants){
    const [type,x,z]=item;
    if(x< -10.5 && x> -17.6 && z<0 && z> -6 && ['nest_tree','slender_tree'].includes(type))
      plant(stage,scene,materials,...item);
  }
  player.teleport(-13.33,-2.22);
  stage.update(0,0,player,[],true);
  world.updateMatrixWorld(true);
  const boxes=world.children.map(tree=>new Box3().setFromObject(tree,true).expandByScalar(.04));
  assert.ok(boxes.length>=5);
  assert.ok(new Box3().setFromObject(world.getObjectByName('nest_tree'),true).max.x< -13.8);
  for(const [i,box] of boxes.entries())for(let j=0;j<i;j++)
    assert.ok(!box.intersectsBox(boxes[j]),'树冠相交 '+[world.children[i].position.x,world.children[j].position.x]);
});

test('进入低檐茅屋前按头部留净距，离开屋角仍能进场院',()=>{
  for(const [x,z,a,s] of cottages){
    for(const sign of [-1,1]){
      // Test the low edge, not just the wall footprint.
      const d=(.71*s+.12)*sign;
      assert.equal(path.pick(x+d*Math.sin(a),z+d*Math.cos(a)),null);
    }
  }
  assert.ok(path.isWalkable(-13.33,-2.22));
  assert.ok(path.isWalkable(-9.12,-1.1));
});

test('场院的屋墙、短篱与碾台独立挡路，院口双向通行，远离和退出全景时折回',()=>{
  const world=new Scene(),stage=paperStage(world),player=hero();
  const {homes,screens,stone}=placeYard(stage,scene,materials);
  for(const [x,z] of [...cottages,...hurdles,roller])assert.equal(path.pick(x,z),null);
  for(const [x,z,a,len] of hurdles){
    for(const t of [-.45,.45])assert.ok(!path.isWalkable(x+t*len*Math.cos(a),z-t*len*Math.sin(a)));
  }
  for(let z=road(-13.33);z>=-2.55;z-=.02)assert.ok(path.isWalkable(-13.33,z));
  player.teleport(-13.33,-2.22);
  stage.update(0,0,player,[],true);
  const open=()=>{
    assert.ok(homes.every(o=>extent(o).y>.79));
    assert.ok(screens.every(o=>extent(o).y>.26));
    assert.ok(extent(stone).y>.44 && extent(stone).y<.51);
  };
  const flat=()=>{
    for(const obj of [...homes,...screens,stone])assert.ok(extent(obj).y<.07,obj.name);
  };
  open();
  player.teleport(startX,road(startX));
  stage.update(0,0,player,[],true);
  flat();
  stage.setOverview(true);
  open();
  stage.setOverview(false);
  flat();
});

test('驴队、店棚和场院按 E 读最近的一处，行走和全景中不打开',t=>{
  globalThis.window=new EventTarget();
  t.after(()=>{delete globalThis.window});
  const panel={hidden:true,children:[{id:'inn-text'},{id:'caravan-text'},{id:'yard-text'}]};
  const player={position:new Vector3(-9,.012,-.93),speed:0};
  const view={overview:false};
  const herd=caravan(scene,materials);
  for(let i=0;i<900;i++)herd.update(1/30,true);
  const inn=placeInn(paperStage(new Scene()),scene,materials,villagers(scene,materials).host);
  const yard=placeYard(paperStage(new Scene()),scene,materials);
  const note=sceneNotes({canvas:new EventTarget(),panel,player,procession:herd,inn,yard,view,controls:{resetInput(){}}});
  const press=code=>window.dispatchEvent(Object.assign(new Event('keydown'),{code}));
  press('KeyE');
  assert.ok(note.open && !panel.children[0].hidden && panel.children[1].hidden);
  press('Escape');
  player.position.copy(herd.root.getObjectByName('donkey').position);
  press('KeyE');
  assert.ok(note.open && panel.children[0].hidden && !panel.children[1].hidden);
  press('KeyE');
  for(const [x,z] of [[-13.33,-2.22],[-16.45,-1.54]]){
    player.position.set(x,.012,z);
    press('KeyE');
    assert.ok(note.open);
    assert.deepEqual(panel.children.map(el=>el.hidden),[true,true,false]);
    press('Escape');
  }
  view.overview=true;
  press('KeyE');
  assert.ok(!note.open);
  view.overview=false;
  player.speed=1;
  press('KeyE');
  assert.ok(!note.open);
  player.speed=0;
  player.position.set(5,0,4);
  press('KeyE');
  assert.ok(!note.open);
});

test('井边汲水、店后行走、挑担和停船各有独立动作',()=>{
  const village=villagers(scene,materials);
  const objects=['host','farmer','porter','skiff'].map(name=>village.root.getObjectByName(name));
  assert.ok(objects.every(Boolean));
  const [host,farmer,porter,boat]=objects;
  const y=farmer.children[0].rotation.x, x=porter.position.x, z=host.position.z;
  const angle=boat.rotation.z;
  village.update(.9);
  assert.notEqual(y,farmer.children[0].rotation.x);
  assert.notEqual(x,porter.position.x);
  assert.notEqual(z,host.position.z);
  assert.notEqual(angle,boat.rotation.z);
  assert.equal(porter.getObjectByName('pole').children.length,2);
});

test('开场在窄窗和横屏均能同时容纳完整驴队、小桥、两岸柳树与房屋',()=>{
  const player=hero(), herd=caravan(scene,materials);
  for(let i=0;i<120;i++)herd.update(1/30);
  for(const aspect of [775/854,1,4/3,16/9]){
    const world=new Scene(), stage=paperStage(world);
    structures(stage,materials);
    arrange((...args)=>plant(stage,scene,materials,...args));
    stage.update(0,0,player,herd.root.children,true,revealMargin(aspect));
    const follow=createFollowCamera({aspect});
    follow.setPose(framing(aspect,null,1));
    follow.snap(player);
    const inside=object=>{
      const box=new Box3().setFromObject(object,true).applyMatrix4(follow.camera.projectionMatrix.clone().multiply(follow.camera.matrixWorldInverse));
      return box.max.x<1 && box.min.x> -1 && box.max.y<1 && box.min.y> -1;
    };
    assert.ok(inside(world.getObjectByName('bridge')));
    for(const actor of herd.root.children)assert.ok(inside(actor),actor.name+' '+aspect);
    const standing=world.children.filter(o=>o.name==='willow' && extent(o).y>.9 && inside(o));
    assert.ok(standing.some(o=>o.position.x<bridgeX) && standing.some(o=>o.position.x>bridgeX));
    assert.ok(world.children.filter(o=>o.name==='house' && extent(o).y>1 && inside(o)).length>=2,'houses '+aspect);
  }
});

test('斗笠宽度控制在肩宽附近，提桶的整段行程在井口内，收起时跟随井沿',()=>{
  for(const role of ['drover','farmer']){
    const size=extent(scene.getObjectByName(role));
    assert.ok(size.x<.32 && size.z<.34);
  }
  const world=new Scene(),stage=paperStage(world), player=hero();
  structures(stage,materials);
  const rim=world.getObjectByName('well-rim');
  const village=villagers(scene,materials,rim);
  const bucket=rim.getObjectByName('pail');
  const rope=rim.getObjectByName('well-rope');
  player.teleport(well[0]+.6,well[1]);
  stage.update(0,0,player,[],true);
  let high=0,low=1;
  for(let i=0;i<=160;i++){
    village.update(i/30);
    const pos=bucket.getWorldPosition(new Vector3());
    assert.ok(Math.hypot(pos.x-well[0],pos.z-well[1])<.035);
    assert.ok(rope.scale.y>.06);
    low=Math.min(low,pos.y);
    high=Math.max(high,pos.y);
  }
  assert.ok(low<.1 && high>.36);
  player.teleport(4.85,road(4.85));
  stage.update(0,0,player,[],true);
  village.update(1);
  assert.ok(extent(rim).y<.06);
});

test('林间弯道不撞树，桥头纸树分片，泊舟斜靠水边且不能点按上岸',()=>{
  const world=new Scene(),stage=paperStage(world);
  const trees=[];
  arrange((name,x,z,size,angle)=>{
    if(!['copse','willow','bank_tree'].includes(name))return;
    trees.push({x,z});
    assert.ok(x<bank(z,-1) || x>bank(z,1));
    if(name==='bank_tree')assert.equal(plant(stage,scene,materials,name,x,z,size,angle).flaps.length,2);
  });
  for(let i=-952;i<=695;i++){
    const {x,z}=track(i/100);
    assert.ok(trees.every(t=>Math.hypot(t.x-x,t.z-z)>.45));
  }
  const boat=villagers(scene,materials).root.getObjectByName('skiff');
  const {x,z}=boat.position;
  assert.ok(boat.rotation.y>.8 && boat.rotation.y<1.4);
  assert.ok(x-bank(z,-1)<bank(z,1)-x);
  assert.equal(path.pick(x,z),null);
  assert.equal(path.pick(.1,z),null);
  boat.updateMatrixWorld();
  const points=boat.geometry.getAttribute('position');
  for(let i=0;i<points.count;i++){
    const p=new Vector3().fromBufferAttribute(points,i).applyMatrix4(boat.matrixWorld);
    assert.ok(p.x>bank(p.z,-1) && p.x<bank(p.z,1));
  }
});

function cameraWalk(t,world){
  const keyboard=new EventTarget();
  globalThis.window=keyboard;
  t.after(()=>{delete globalThis.window});
  const player=hero(),follow=createFollowCamera({world}),reduced={matches:false};
  const view=scrollCamera(new EventTarget(),follow,{resetInput(){}},null,reduced,bridgeDip,paper,porchDip);
  const press=code=>keyboard.dispatchEvent(Object.assign(new Event('keydown'),{code}));
  const walk=(seconds,dir,fps=60)=>{
    for(let i=0;i<Math.round(seconds*fps);i++){
      if(!view.overview)player.update(1/fps,path.along(player.position,dir));
      view.update(1/fps,player);
    }
    return follow.pose;
  };
  view.update(0,player);
  follow.snap(player);
  return {view,follow,walk,press,player,reduced};
}

test('进棚轻降，棚沿让出胸口与帽子，停稳不换角，离开与手动镜头可恢复',t=>{
  const world=new Scene(),stage=paperStage(world);
  const inn=placeInn(stage,scene,materials,villagers(scene,materials).host);
  const {player,walk,follow,press,reduced}=cameraWalk(t,stage);
  player.teleport(-9.12,-1.10);
  stage.update(0,0,player,[],true);
  world.updateMatrixWorld(true);
  follow.snap(player);
  const pitch=walk(.25,0).pitchDeg;
  assert.ok(pitch<45 && pitch>41);
  walk(3,0);
  for(const z of [-.93,-1.03,-1.10,-1.19]){
    player.teleport(-9.12,z);
    assert.ok(path.isWalkable(-9.12,z));
    walk(2,0);
    assert.ok(Math.abs(follow.pose.pitchDeg-(45-porchDip(-9.12,z)))<.02);
    for(const y of [.35,.65,.95]){
      const p=player.position.clone();
      p.y+=CONFIG.TRAVELLER_HEIGHT*y;
      const ray=new Raycaster(p,follow.camera.position.clone().sub(p).normalize());
      assert.equal(ray.intersectObject(inn,true)[0]?.object.name,undefined,'遮挡 '+[z,y]);
    }
  }
  const stable=follow.camera.position.clone();
  walk(20,0);
  assert.ok(stable.distanceTo(follow.camera.position)<.001);
  press('KeyV');
  assert.ok(Math.abs(walk(3,0).pitchDeg-30)<.01);
  press('Digit0');
  reduced.matches=true;
  assert.equal(walk(.1,0).pitchDeg,45);
  reduced.matches=false;
  walk(3,0);
  player.teleport(-9.12,road(-9.12));
  assert.ok(Math.abs(walk(3,0).pitchDeg-45)<.01);
  assert.equal(porchDip(-13.33,-2.22),0);
});

test('默认镜头只随持续行走轻转，过桥微降，停在桥心平滑回正',t=>{
  const {walk,follow,player}=cameraWalk(t);
  assert.equal(follow.pose.yawDeg,0);
  assert.equal(follow.pose.pitchDeg,45);
  const tap=walk(.1,-1);
  assert.equal(tap.yawDeg,0);
  const approach=walk(.6,-1);
  assert.ok(approach.yawDeg>.5 && approach.yawDeg<1 && approach.pitchDeg===45);
  const mid=walk(1.9,-1);
  assert.ok(Math.abs(player.position.x-bridgeX)<.12);
  assert.ok(mid.yawDeg>1.45 && mid.yawDeg<=1.5);
  assert.ok(mid.pitchDeg>=44.2 && mid.pitchDeg<44.35);
  const release=walk(.2,0);
  assert.ok(release.yawDeg>1 && release.yawDeg<1.5 && release.pitchDeg<44.6);
  const still=walk(1.8,0);
  assert.ok(Math.abs(still.yawDeg)<.01 && Math.abs(still.pitchDeg-45)<.01);
  const back=walk(1,1);
  assert.ok(back.yawDeg< -1.1 && back.yawDeg>=-1.5 && back.pitchDeg<44.5);
  const reverse=walk(1/60,-1);
  assert.ok(Math.abs(reverse.yawDeg-back.yawDeg)<.1);
  assert.ok(walk(1,-1).yawDeg>.9);
  const bankView=walk(3,-1);
  assert.ok(bankView.pitchDeg>44.95);
});

test('Tab 冻结运镜并原位恢复，手动镜头与减少动态效果保留自己的角度',t=>{
  const {view,walk,follow,press,reduced,player}=cameraWalk(t);
  const before=walk(2,-1);
  const saved=follow.camera.matrixWorld.clone();
  press('Tab');
  view.update(0,player);
  const top=follow.camera.matrixWorld.clone();
  assert.ok(view.overview && !top.equals(saved));
  walk(2,1);
  assert.ok(top.equals(follow.camera.matrixWorld));
  press('Escape');
  view.update(0,player);
  assert.ok(!view.overview && saved.equals(follow.camera.matrixWorld));
  assert.equal(follow.pose.yawDeg,before.yawDeg);
  press('KeyV');
  const close=walk(2,-1);
  assert.ok(Math.abs(close.yawDeg)<.01 && Math.abs(close.pitchDeg-30)<.01);
  press('Digit0');
  walk(1,1);
  reduced.matches=true;
  const still=walk(.5,1);
  assert.deepEqual([still.yawDeg,still.pitchDeg,still.driftAmp],[0,45,0]);
});

test('不同帧率下过桥角度一致，走到路尽头保持按键也能回正',t=>{
  const {walk,player}=cameraWalk(t);
  const first=walk(2,-1,30);
  const end=walk(Math.ceil((startX-bounds.left)/CONFIG.player.speed)+3,-1,30);
  assert.ok(Math.abs(end.yawDeg)<.01);
  player.teleport(startX,road(startX)+.19);
  const second=walk(2,-1,120);
  assert.ok(Math.abs(first.yawDeg-second.yawDeg)<.05);
  assert.ok(Math.abs(first.pitchDeg-second.pitchDeg)<.15);
});

test('桥下水湾连到老柳，水面与两侧浅水不可走，岸上的布景不落水',()=>{
  for(let x=inletStart+.02;x<inletEnd;x+=.04){
    const a=shore(x,-1),b=shore(x,1);
    assert.ok(a<b);
    for(const z of [a+.005,(a+b)*.5,b-.005]){
      assert.equal(path.surfaceAt(x,z),'water');
      assert.equal(path.pick(x,z),null);
    }
    if(x< -4.5){
      assert.ok(dryLand(x,a-.28)>.2);
      assert.ok(dryLand(x,b+.28)>.2);
    }
  }
  for(let x=-22.3;x<=bridgeX;x+=.03)assert.equal(path.pick(x,5.12),null);
  for(const [type,x,z] of plants)assert.ok(dryLand(x,z)>0,type+' '+[x,z]);
  for(const [x,z] of houses)assert.ok(dryLand(x,z)>.65);
  for(const [x,z,n] of fences)for(let i=0;i<n;i++)assert.ok(dryLand(x+i*.21,z)>0);
  for(const [x,z] of [[-9.27,1.85],[-15.69,2.62],[-22.5,4.07],[-23.64,4.98],[-9.32,6.81]])
    assert.deepEqual(path.pick(x,z),{x,z});
});

test('支路、田间横路的中心线可以通行，主路外的溪岸、树干与院墙挡住脚步',()=>{
  for(const trail of trails){
    for(let j=1;j<trail.length;j++){
      const [a,b]=trail[j-1],[u,v]=trail[j];
      for(let k=0;k<=40;k++){
        const x=a+(u-a)*k/40,z=b+(v-b)*k/40;
        assert.ok(path.isWalkable(x,z),'路面被挡 '+[x,z]);
      }
    }
  }
  for(const [x,z] of [...houses,well,[bounds.left,0],[bounds.right,0],[0,bounds.top],[0,bounds.bottom]])
    assert.equal(path.pick(x,z),null);
  for(const [kind,x,z] of plants)if(!['reed','flowers'].includes(kind))assert.ok(!path.isWalkable(x,z));
  for(const [x,z,n] of fences){
    assert.ok(x-.105>bank(z,1) || x+.21*n<bank(z,-1));
    assert.ok(!path.isWalkable(x,z));
  }
  for(let z=bounds.top;z<bounds.bottom;z+=.08)if(Math.abs(z-.18)>.75)
    assert.equal(path.pick(stream(z),z),null);
  assert.ok(path.isWalkable(bridgeX,-4));
  assert.equal(path.heightAt(bridgeX,-4),.012);
  assert.equal(bridgeDip(bridgeX,-4),0);
});

test('四边的空地和上方田埂可点按，画框拦住脚步',()=>{
  for(const [x,z] of [[1.6,-9.15],[1.6,9.6],[-13.45,2],[10.4,-5]]){
    assert.deepEqual(path.pick(x,z),{x,z});
    assert.equal(path.surfaceAt(x,z),'grass');
  }
  for(const [x,z] of [[0,paper.top],[0,paper.bottom],[paper.left,2],[paper.right,-5]])
    assert.equal(path.pick(x,z),null);
  assert.equal(path.pick(10.4,-4),null); // Adjacent tree trunk.
  for(let z=-7.1;z>=-9.15;z-=.02)assert.ok(path.isWalkable(1.6,z));
});

test('同一颗种子复现边缘植被，换种子也不会长进支路、水面和核心区',()=>{
  assert.deepEqual(generateMargin(),generateMargin(3061));
  assert.notDeepEqual(generateMargin(),generateMargin(506));
  for(const seed of [3061,506,97])for(const [,x,z] of generateMargin(seed)){
    assert.ok(x<paper.right && x>paper.left && z>paper.top && z<paper.bottom);
    assert.ok(x< -10.9 || x>9 || Math.abs(z)>7.5);
    assert.ok(!nearTrail(x,z,.44) && dryLand(x,z)>0);
  }
});

function inputFixture(t){
  globalThis.window=new EventTarget();
  globalThis.document=new EventTarget();
  const saved=state.time,mul=state.speedMul;
  const canvas=Object.assign(new EventTarget(),{style:{},getBoundingClientRect:()=>({left:0,top:0,width:800,height:600})});
  const camera=new OrthographicCamera(-36,36,11,-11,.1,70);
  camera.position.set(0,25,0);
  camera.up.set(0,0,-1);
  camera.lookAt(0,0,0);
  camera.updateMatrixWorld();
  const player=hero();
  const controls=createControls({domElement:canvas,camera,traveller:player,path});
  t.after(()=>{controls.dispose();state.time=saved;state.speedMul=mul;delete globalThis.window;delete globalThis.document});
  function pointer(type,x,z){
    const host=type==='pointerdown'?canvas:window;
    host.dispatchEvent(Object.assign(new Event(type),{pointerType:'mouse',pointerId:1,button:0,clientX:(x/72+.5)*800,clientY:(z/22+.5)*600}));
  }
  function click(x,z){
    pointer('pointerdown',x,z);
    pointer('pointerup',x,z);
  }
  function tick(dt=1/60){
    state.time+=dt;
    player.update(dt,controls.getInput(dt));
    const {x,z}=player.position;
    assert.ok(path.isWalkable(x,z),'越界 '+[x,z]);
  }
  return {player,controls,canvas,click,pointer,tick};
}

test('田边点按可经桥绕到对岸并返回，点水取消目标，键盘可以走出主路',t=>{
  const {player,controls,click,tick}=inputFixture(t);
  player.teleport(-9.12,-1.03);
  for(const [x,z] of [[-13.33,-2.22],[-9.12,-1.03],[-21.36,-.42],[-24.22,-5.32],
    [-31.03,-1.48],[-28.57,road(-28.57)],[-13.33,-2.22]]){
    click(x,z);
    assert.ok(controls.target);
    for(let i=0;i<1400 && controls.target;i++)tick();
    assert.ok(Math.hypot(player.position.x-x,player.position.z-z)<.15,'郊外各段往返 '+player.position.toArray());
  }
  player.teleport(startX,road(startX));
  click(.35,-3.8);
  assert.ok(controls.target);
  click(stream(3),3);
  assert.equal(controls.target,null);
  click(-9.27,1.85);
  assert.ok(controls.target);
  click(-9.27,4.12);
  assert.equal(controls.target,null);
  for(const [code,sign] of [['ArrowUp',-1],['ArrowDown',1]]){
    player.teleport(startX,road(startX)+.19);
    window.dispatchEvent(Object.assign(new Event('keydown'),{code}));
    for(let i=0;i<115;i++)tick();
    window.dispatchEvent(Object.assign(new Event('keyup'),{code}));
    assert.ok((player.position.z-road(startX))*sign>1.6);
  }
  // Southern headland, between the trunks at (1.97,8.89) and (2.67,8.46).
  player.teleport(2.3,9.6);
  window.dispatchEvent(Object.assign(new Event('keydown'),{code:'ArrowUp'}));
  for(let i=0;i<140;i++)tick();
  window.dispatchEvent(Object.assign(new Event('keyup'),{code:'ArrowUp'}));
  assert.ok(player.position.z<7.1 && Math.abs(player.position.x-2.3)<.01);
  // Keep going through the green gap beyond the last painted path.
  player.teleport(1.6,-7.1);
  window.dispatchEvent(Object.assign(new Event('keydown'),{code:'ArrowUp'}));
  for(let i=0;i<210;i++)tick();
  window.dispatchEvent(Object.assign(new Event('keyup'),{code:'ArrowUp'}));
  assert.ok(player.position.z<bounds.top+.2 && Math.abs(player.position.x-1.6)<.04,
    '走到纸边后应停下 '+player.position.toArray());
  assert.equal(player.speed,0);
  window.dispatchEvent(Object.assign(new Event('keydown'),{code:'ArrowDown'}));
  // Returning from the trim now covers the old headroom as well.
  for(let i=0;i<165 && player.position.z<=-7.1;i++)tick();
  window.dispatchEvent(Object.assign(new Event('keyup'),{code:'ArrowDown'}));
  assert.ok(player.position.z> -7.1);
  player.teleport(.35,-3.8);
  for(const [tx,tz] of [[-6.79,-4.21],[1.84,6.86],[-9.32,6.81],[1.6,-8.94]]){
    click(tx,tz);
    // The long detour now includes the entire inlet and its western tip.
    const viaWillows=tz===6.81 || player.position.z>6 && player.position.x< -4;
    let crossed=false,rounded=false;
    const frames=viaWillows?60*55:2300;
    for(let i=0;i<frames && controls.target;i++){
      tick();
      const {x,z}=player.position;
      if(onBridge(x,z) && Math.abs(x-bridgeX)<.1)crossed=true;
      if(x<inletStart && Math.abs(z-5.19)<.1)rounded=true;
    }
    const {x,z}=player.position;
    assert.equal(rounded,viaWillows);
    assert.ok(crossed && Math.hypot(x-tx,z-tz)<.15,'停在 '+[x,z]+'，目标 '+[tx,tz]);
  }
});

test('整页覆盖边框，柳林、农事、岔路、轿队都能读画，两个队伍按距离独立启程且不重播',t=>{
  assert.ok(sheet.x-sheet.width/2<paper.left-paper.trim && sheet.x+sheet.width/2>paper.right+paper.trim);
  assert.ok(sheet.height/2>paper.bottom+paper.trim);
  assert.equal(sheet.px/sheet.width,sheet.py/sheet.height);
  const world=new Scene(),stage=paperStage(world),player=hero();
  structures(stage,materials);
  arrange((...args)=>plant(stage,scene,materials,...args));
  const village=villagers(scene,materials,world.getObjectByName('well-rim'));
  const inn=placeInn(stage,scene,materials,village.host);
  const yard=placeYard(stage,scene,materials);
  const {points,update}=crossroads(stage,scene,materials,world,village);
  const [grove,farm,near,far]=points;
  assert.equal(scene.getObjectByName('old_willow').children.length,3);
  assert.ok(grove.objects.length>=8 && farm.objects.length>=6);
  assert.ok(near.objects.filter(o=>o.getObjectByName('saddle_body')).length===2);
  const chair=far.objects.find(o=>o.getObjectByName('branch_litter'));
  const guide=near.objects[2].position;
  assert.ok(near.objects[0].position.x-paper.left<3.5,'近路行旅起步时已靠近码头河口');
  assert.ok(chair.position.z<guide.z && guide.distanceTo(chair.position)<9,'远路轿队与近路行旅同处一段岔路');
  assert.equal(chair.getObjectsByProperty('name','bearer').filter(o=>o.isGroup).length,2);
  update(.05,0,player.position);
  assert.equal(near.travel+far.travel,0);
  stage.update(0,0,player,[],true);
  assert.ok(extent(chair).y<.1);
  stage.setOverview(true);
  assert.ok(extent(chair).y>.9);
  stage.setOverview(false);
  globalThis.window=new EventTarget();
  t.after(()=>{delete globalThis.window});
  const panel={hidden:true,children:points.map(p=>({id:p.id+'-text'}))};
  const note=sceneNotes({canvas:new EventTarget(),panel,player,procession:caravan(scene,materials),inn,yard,points,
    view:{overview:false},controls:{resetInput(){}}});
  for(const [p,x,z] of [[grove,-21.36,-.42],[farm,-31.03,-1.48],[near,-28.57,road(-28.57)],[far,-24.22,-5.32]]){
    player.teleport(x,z);
    const key=()=>window.dispatchEvent(Object.assign(new Event('keydown'),{code:'KeyE'}));
    key();
    assert.equal(panel.children.find(s=>!s.hidden)?.id,p.id+'-text');
    key();
  }
  for(const party of [near,far]){
    player.teleport(party.objects[0].position.x,party.objects[0].position.z);
    for(let i=0;i<210;i++){
      update(.05,i*.05,player.position);
      for(const o of party.objects){
        assert.ok(path.isWalkable(o.position.x,o.position.z),party.id+' '+o.position.toArray());
      }
    }
    if(party===near)assert.equal(far.travel,0);
    const stop=party.travel;
    assert.ok(stop>2);
    player.teleport(startX,road(startX));
    update(.05,20,player.position);
    update(.05,21,party.objects[0].position);
    assert.equal(party.travel,stop);
  }
});

test('不同宽高比的全景都能容纳完整的田野和边缘林带',t=>{
  const {view,follow,player,press}=cameraWalk(t);
  press('Tab');
  for(const aspect of [.08,.25,.45,.75,1.25,1.6,16/9,2.2,4]){
    follow.setAspect(aspect);
    view.update(0,player);
    for(const x of [paper.left,paper.right])for(const z of [paper.top,paper.bottom]){
      const p=new Vector3(x,0,z).project(follow.camera);
      assert.ok(Math.abs(p.x)<1 && Math.abs(p.y)<1);
    }
  }
});

test('旅人停在屋后视线临界处，镜头避让后稳定，离开后正常恢复',()=>{
  const world=new Scene(),stage=paperStage(world),player=hero();
  const card=new MeshBasicMaterial({side:DoubleSide});
  structures(stage,{paper:()=>card});
  const follow=createFollowCamera({world:stage});
  follow.setPose(framing(16/9,null,1));
  for(const x of [3.295,3.575]){
    assert.ok(path.isWalkable(x,-4.22));
    player.teleport(x,-4.22);
    stage.update(0,0,player,[],true);
    world.updateMatrixWorld(true);
    follow.snap(player);
    const saved=follow.camera.matrixWorld.clone();
    assert.ok(Math.abs(follow.camera.position.x-follow.target.x)>.1);
    for(let i=0;i<400;i++){
      follow.update(.05,player);
      assert.ok(saved.equals(follow.camera.matrixWorld));
    }
    player.teleport(startX,road(startX));
    for(let i=0;i<160;i++)follow.update(.05,player);
    assert.ok(Math.abs(follow.camera.position.x-follow.target.x)<.05);
  }
  card.dispose();
});

test('停稳后枝叶反复遮挡不再换角度，主动调整镜头后重新选择',()=>{
  const player=hero();
  let blocked=false;
  const follow=createFollowCamera({world:{sightBlocked(x,y,z,dx,dy,dz){
    return blocked && dy/dz<1.16;
  }}});
  follow.snap(player);
  for(let i=0;i<60;i++)follow.update(1/30,player);
  const saved=follow.camera.matrixWorld.clone();
  for(let i=0;i<360;i++){
    blocked=i%90<45;
    follow.update(1/30,player);
    assert.ok(saved.equals(follow.camera.matrixWorld));
  }
  blocked=true;
  follow.reconsider();
  for(let i=0;i<90;i++)follow.update(1/30,player);
  assert.ok(!saved.equals(follow.camera.matrixWorld));
});

test('五档镜头靠边平移，缩放保持不变，装裱有限可见且小书生全身入画',t=>{
  const {view,follow,player,press,reduced}=cameraWalk(t);
  const {camera}=follow;
  reduced.matches=true;
  for(const aspect of [.45,1,16/9,2.4]){
    follow.setAspect(aspect);
    for(const zoom of ['Digit0','Equal','Minus']){
      const tolerance=zoom==='Minus'?6:3.5;
      press('Digit0');
      if(zoom!=='Digit0')for(let i=0;i<6;i++)press(zoom);
      for(let k=0;k<5;k++){
        if(k)press('KeyV');
        for(const x of [bounds.left+.13,0,bounds.right-.13])for(const z of [bounds.top+.13,0,bounds.bottom-.13]){
          player.teleport(x,z);
          view.update(1/30,player);
          follow.snap(player);
          view.update(1/30,player);
          const at=[aspect,zoom,k,x,z].join(' ');
          assert.equal(camera.fov,follow.pose.fov,at);
          const depth=-follow.target.clone().applyMatrix4(camera.matrixWorldInverse).z;
          assert.ok(Math.abs(depth-follow.pose.distance)<1e-5,at+' '+depth);
          let sawMount=false;
          for(const sx of [-1,1])for(const sy of [-1,1]){
            const ray=new Vector3(sx,sy,0).unproject(camera).sub(camera.position);
            const corner=ray.multiplyScalar(-camera.position.y/ray.y).add(camera.position);
            sawMount ||= corner.x<paper.left-paper.trim || corner.x>paper.right+paper.trim ||
              corner.z<paper.top-paper.trim || corner.z>paper.bottom+paper.trim;
            assert.ok(corner.x>=paper.left-tolerance && corner.x<=paper.right+tolerance,at+' '+corner.toArray());
            assert.ok(corner.z>=paper.top-tolerance && corner.z<=paper.bottom+tolerance,at+' '+corner.toArray());
          }
          if(x!==0 || z!==0)assert.ok(sawMount,at);
          for(const [dx,h,dz] of [[0,0,0],[0,.63,0],[-.15,.55,-.15],[.15,.55,-.15],[-.15,.55,.15],[.15,.55,.15]]){
            const point=new Vector3(x+dx,player.position.y+h,z+dz).project(camera);
            assert.ok(Math.abs(point.x)<1 && Math.abs(point.y)<1 && Math.abs(point.z)<1,at);
          }
        }
      }
    }
  }
});

test('弯岸、湾头与汇流口留出整只脚的净距，浅水边缘不能点穿',()=>{
  const r=CONFIG.player.radius;
  for(const side of [-1,1])for(let i=0;i<=400;i++){
    const u=inletStart+(inletEnd-inletStart)*i/400,v=-9+i*18/400;
    for(const [x,z] of [[u,shore(u,side)+side*(r+.005)],[bank(v,side)+side*(r+.005),v]]){
      if(!path.isWalkable(x,z)||onBridge(x,z))continue;
      for(let a=0;a<2*Math.PI;a+=.2){
        assert.ok(dryLand(x+(r-.002)*Math.sin(a),z+(r-.002)*Math.cos(a))>=0,[x,z].join());
      }
    }
  }
  assert.equal(path.pick(-23,shore(-23,1)+.121),null);
  assert.equal(path.pick(bank(1.3,1)+.121,1.3),null);
});

test('斜侧和低机位优先点到拱桥，桥面以外的溪水取消目标',()=>{
  for(const pitch of [25,30,45,51,90])for(const yaw of [-24,0,26]){
    const a=pitch*Math.PI/180,b=yaw*Math.PI/180;
    const dir=new Vector3(-Math.cos(a)*Math.sin(b),-Math.sin(a),-Math.cos(a)*Math.cos(b));
    for(const dx of [-.95,0,.95])for(const z of [-.3,.42]){
      const x=bridgeX+dx;
      const origin=new Vector3(x,path.heightAt(x,z),z).addScaledVector(dir,-9);
      const goal=path.pickRay({origin,direction:dir});
      assert.ok(goal && Math.abs(goal.x-x)<1e-6 && path.isWalkable(goal.x,goal.z));
    }
  }
  assert.equal(path.pickRay({origin:new Vector3(bridgeX,8,2),direction:new Vector3(0,-1,0)}),null);
});

test('拖到水上、触控取消、失焦和切到全景不会恢复旧目标，销毁后无残留快捷键',t=>{
  const {player,controls,canvas,click,pointer}=inputFixture(t);
  const view=scrollCamera(canvas,createFollowCamera({}),controls,null,{matches:false},bridgeDip,paper);
  const key=(code,repeat=false)=>window.dispatchEvent(Object.assign(new Event('keydown'),{code,key:code,repeat}));
  pointer('pointerdown',-9.27,1.85);
  assert.ok(controls.target);
  pointer('pointermove',-9.27,4.1);
  assert.equal(controls.target,null);
  pointer('pointermove',-9.27,1.85);
  assert.ok(controls.target);
  pointer('pointercancel',-9.27,1.85);
  assert.equal(controls.target,null);
  click(-9.27,1.85);
  window.dispatchEvent(new Event('blur'));
  assert.ok(!controls.target && !controls.mark.visible);
  pointer('pointerdown',-9.27,1.85);
  key('Tab');
  pointer('pointermove',-15.69,2.62);
  key('ArrowLeft');
  key('Tab');
  key('ArrowLeft',true);
  assert.equal(controls.target,null);
  assert.deepEqual(controls.getInput(.05),{x:0,z:0});
  const release=key=>window.dispatchEvent(Object.assign(new Event('keyup'),{key}));
  key('Control');
  release('Control');
  assert.equal(state.speedMul,1);
  key('Shift',true);
  assert.equal(state.speedMul,1);
  key('Shift');
  assert.equal(state.speedMul,CONFIG.player.runMul);
  release('Shift');
  assert.equal(state.speedMul,1);
  key('Shift');
  controls.dispose();
  view.dispose();
  key('Shift');key('Tab');
  assert.equal(state.speedMul,1);
  assert.equal(view.overview,false);
  assert.ok(player.position.x===startX);
});

test('19 段点按路线在步行、跑步及 20、60 帧下均不越界并抵达',t=>{
  const {player,controls,click,tick}=inputFixture(t);
  const stops=[[-9.27,1.85],[-15.69,2.62],[-22.5,4.07],[-23.64,4.98],[-9.32,6.81],
    [-9.12,-1.03],[-13.33,-2.22],[-21.36,-.42],[-24.22,-5.32],[-31.03,-1.48],
    [-28.57,road(-28.57)],[-13.33,-2.22],[1.6,-9.15],[1.6,9.6],[-13.45,2],
    [10.4,-5],[bridgeX,.4],[-6.79,-4.21],[1.84,6.86]];
  for(const fps of [20,60])for(const speed of [1,CONFIG.player.runMul]){
    state.speedMul=speed;
    for(const [i,from] of stops.entries()){
      const [x,z]=stops[(i+7)%stops.length];
      player.teleport(...from);
      click(x,z);
      const label=[fps,speed,from,x,z].join();
      for(let n=0;n<66*fps && controls.target;n++)tick(1/fps);
      assert.equal(controls.target,null,label);
      assert.ok(Math.hypot(player.position.x-x,player.position.z-z)<.16,label);
    }
  }
});

test('连续重算路线时，静止不动也会按时终止寻路',t=>{
  const {controls,click}=inputFixture(t);
  click(-9.32,6.81);
  assert.ok(controls.target);
  for(let n=0;n<30;n++)controls.getInput(.05);
  assert.equal(controls.target,null);
});

test('全景中误收更新仍保持原折叠进度，退出后视线检测读取当前矩阵',()=>{
  const world=new Scene(),stage=paperStage(world),player=hero();
  const fold=plant(stage,scene,materials,'willow',0,0,1,0);
  stage.setOverview(true);
  stage.update(.05,1,player,[],true);
  assert.equal(fold.progress,0);
  stage.setOverview(false);
  assert.equal(stage.sightBlocked(0,.24,2,0,0,-1,4),false);
  stage.update(.05,1,player,[],true);
  assert.equal(stage.sightBlocked(0,.24,2,0,0,-1,4),true);
});

test('井旁读画按走动的挑担人和汲水人定位，卸载后不再响应 E',t=>{
  globalThis.window=new EventTarget();
  t.after(()=>{delete globalThis.window});
  const world=new Scene(),stage=paperStage(world),player=hero();
  structures(stage,materials);
  const village=villagers(scene,materials,world.getObjectByName('well-rim'));
  const {points}=crossroads(stage,scene,materials,world,village);
  const farm=points.find(p=>p.id==='farm');
  const panel={hidden:true,children:[{id:'farm-text'}],scrollTop:90};
  const note=sceneNotes({canvas:new EventTarget(),panel,player,procession:caravan(scene,materials),
    inn:placeInn(stage,scene,materials,village.host),points:[farm],view:{overview:false},controls:{resetInput(){}}});
  village.update(0);
  player.teleport(-30,-2.41);
  // Isolate the moving figure from the other farm subjects.
  farm.anchors.splice(0,farm.anchors.length,village.porter);
  const press=()=>window.dispatchEvent(Object.assign(new Event('keydown'),{code:'KeyE'}));
  press();assert.ok(note.open);assert.equal(panel.scrollTop,0);
  window.dispatchEvent(Object.assign(new Event('keydown'),{code:'ArrowDown',repeat:true}));
  assert.equal(panel.scrollTop,40);
  assert.ok(note.open);
  press();village.update(Math.PI/.49);press();assert.ok(!note.open);
  note.dispose();village.update(0);press();assert.ok(!note.open);
});
