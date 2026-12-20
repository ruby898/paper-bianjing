import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Group,MeshBasicMaterial,Raycaster,Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {spawnTownsfolk,TOWNSFOLK_ROLES} from '../src/paper/actors/townsfolk.js';
import {distanceAt,turnAt} from '../src/paper/actors/rhythm.js';
import {addArticulatedWalker} from '../src/scenes/04-riverside-market/motion.js';
import {paperStage} from '../src/scenes/01-countryside/stage.js';

const data=await readFile(new URL('../public/shared/townsfolk.glb',import.meta.url));
const townsfolkAssets=(await new GLTFLoader().parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.length),'')).scene;
const mat=new MeshBasicMaterial();
const materials={paper:()=>mat};

test('共享人物腰带正面与腰结保持层距，轿夫衣襟不露侧片',()=>{
  townsfolkAssets.updateMatrixWorld();
  const ray=new Raycaster(new Vector3(),new Vector3(0,0,-1));
  for(const name of TOWNSFOLK_ROLES){
    const body=townsfolkAssets.getObjectByName(name+'_body');
    // Blender patterns use mm. The hip pivot at 240 mm scales with stature.
    const waistY=body.position.y*338.2/240;
    for(const x of [-3.7,1.6,5.4,7.2,10.3,16.4]){
      ray.ray.origin.set(x/1000,waistY,.15);
      const [front,next]=ray.intersectObject(body,false);
      assert.ok(front && next && next.distance-front.distance>.0002,name+' 腰前 '+x+' mm');
    }
    if(name==='sedan_bearer'){
      ray.ray.origin.set(.0013,.3674,.15);
      const [chest]=ray.intersectObject(body,false);
      assert.ok(Math.abs(chest.point.z-.0295)<1e-6);
    }
  }
});

test('往返转身角度连续，掉头前后步程不倒退，迎面遇书生停步再走',()=>{
  for(const t of [0,Math.PI,2*Math.PI,3*Math.PI]){
    assert.ok(Math.abs(turnAt(t-1e-5,.5)-turnAt(t+1e-5,.5))<.001);
    assert.ok(distanceAt(t-.01,3)<distanceAt(t+.01,3));
  }
  const scenery=new Group(),stage=paperStage(scenery);
  const w=addArticulatedWalker({scenery,stage,townsfolkAssets,materials,x0:0,z0:0,x1:4,z1:0,phase:1});
  const reader=w.obj.position.clone().add(new Vector3(1,0,0));
  for(let j=0;j<100;j++)w.update(.05,j*.05,reader);
  const gap=reader.x-w.obj.position.x;
  assert.ok(gap>.35 && gap<.39);
  reader.z=1;
  for(let j=0;j<30;j++)w.update(.05,5+j*.05,reader);
  assert.ok(w.obj.position.x>reader.x);
});

test('共享纸偶可独立抬头，风车绕轴转，挑夫扶杆不甩手',()=>{
  assert.ok(TOWNSFOLK_ROLES.length>=41);
  for(const name of TOWNSFOLK_ROLES){
    const actor=spawnTownsfolk(townsfolkAssets,materials,name);
    actor.pose(0,0,0);
    const initial=actor.head.quaternion.clone();
    actor.pose(0,0,1.5);
    assert.ok(initial.angleTo(actor.head.quaternion)>.05,name);
    if(name==='child_pinwheel')assert.ok(Math.abs(actor.root.getObjectByName('child_pinwheel_rotor').rotation.z)>.3);
    if(name!=='porter_pole')continue;
    const pole=actor.root.getObjectByName('porter_pole_bamboo');
    const grip=actor.root.getObjectByName('porter_pole_sleeve_r');
    assert.equal(pole.children.length,2);
    for(let i=0;i<80;i++){
      actor.pose(i*.1,1,i*.02);
      assert.equal(grip.rotation.x,pole.rotation.x);
      for(const load of pole.children)assert.ok(Math.abs(load.rotation.x+pole.rotation.x)<.083);
    }
  }
});
