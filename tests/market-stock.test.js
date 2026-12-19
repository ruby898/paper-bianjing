import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Box3,Group,MeshStandardMaterial,Scene,Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {paperStage} from '../src/scenes/01-countryside/stage.js';
import {MARKET_STOCK} from '../src/scenes/04-riverside-market/index.js';
import {buildEastCailou} from '../src/scenes/04-riverside-market/east_cailou.js';
import {buildRiverbendTeahouse} from '../src/scenes/04-riverside-market/riverbend_teahouse.js';
import {buildWheelwrightCarts} from '../src/scenes/04-riverside-market/wheelwright_carts.js';
import {buildMansionWest} from '../src/scenes/04-riverside-market/mansion_west.js';
import {MARKET_LEFT,MARKET_SEAM_X,createMarketPath,ditchBridges,DITCH_Z,road} from '../src/scenes/04-riverside-market/terrain.js';

const loader=new GLTFLoader();
async function model(path){
  const buf=await readFile(new URL('../public/'+path+'.glb',import.meta.url));
  return (await loader.parseAsync(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.byteLength),'')).scene;
}

const stock=new Group();
for(const group of await Promise.all(MARKET_STOCK.map(name=>model('shared/bianjing_'+name)))){
  stock.add(...group.children.slice());
}
const [sharedAssets,townsfolkAssets,vehiclesAssets,treeAssets]=await Promise.all([
  'scenes/01-countryside/paper','shared/townsfolk','shared/vehicles','shared/trees',
].map(model));
const scenery=new Scene(),stage=paperStage(scenery),path=createMarketPath();
const materials={paper:()=>new MeshStandardMaterial()};
const parts=[];
for(const [file,build] of [
  ['east_cailou',buildEastCailou],['riverbend_teahouse',buildRiverbendTeahouse],
  ['wheelwright_carts',buildWheelwrightCarts],['mansion_west',buildMansionWest],
]){
  const gltfScene=await model('scenes/04-riverside-market/'+file);
  parts.push(build({stock,gltfScene,sharedAssets,townsfolkAssets,vehiclesAssets,treeAssets,materials,stage,scenery,path}));
}
stage.setOverview(true);
const meshes=[];
scenery.traverse(o=>{if(o.userData.prototypeId)meshes.push(o);});

test('街市接入原型时保留专用古柳、空心树和车匠动作，摆件随父级折起',()=>{
  const used=new Set(meshes.map(o=>o.userData.prototypeId));
  for(const id of ['hitch','sealed_wine','round_lantern','wine_arch','tea_cup','pitcher_stove','wide_dish',
    'round_stool','grazing_pony','wheel_stand','saw_bench','maul','pottery_shelf','carrying_box',
    'slatted_wagon','arm_screen','slips','back_chair','garden_gate','yard_bamboo','paper_fan','alley_hog']){
    assert.ok(used.has(id),id);
  }
  assert.ok(used.size>=40);
  assert.equal(meshes.filter(o=>o.userData.prototypeId==='alley_hog').length,5);
  for(const name of ['giant_ancient_willow_body','hollow_ancient_tree_body','ne_willows_body',
    'wheelwright_shop_hammerer','wine_pavilion_server','shiqian_cailou_body']){
    assert.ok(scenery.getObjectByName(name),name);
  }
  for(const mesh of meshes){
    const id=mesh.userData.prototypeId;
    assert.equal(mesh.geometry,stock.getObjectByName(id).geometry);
    let leaf=mesh.parent;
    while(leaf && !leaf.userData.hinge)leaf=leaf.parent;
    assert.ok(leaf,id+' 需要归属折页');
    const bounds=new Box3().setFromObject(mesh,true);
    assert.ok(bounds.min.y>-.05 && bounds.max.y<4,id+' 高度异常');
  }
  for(const part of parts)part.update(1/60,2,new Vector3(-110,0,1));
});

test('共享模型不占用主街通道和两座沟桥',()=>{
  for(let x=MARKET_SEAM_X-.2;x>MARKET_LEFT+.4;x-=.2){
    const z=road(x);
    assert.ok(Array.from({length:19},(_,i)=>z-.9+.1*i).some(at=>path.isWalkable(x,at)),x.toFixed(2));
  }
  for(const {x,c,s} of ditchBridges){
    // The porter may stand on one plank. Require a continuous route down the same side.
    assert.ok([-.4,-.2,0,.2,.4].some(u=>[-.44,-.3,-.15,0,.15,.3,.44].every(v=>
      path.isWalkable(x+c*u+s*v,DITCH_Z-s*u+c*v)
    )),x.toFixed(2));
  }
});

test('南街院门屋檐与侧厢、货车分别留有间隔',()=>{
  scenery.updateMatrixWorld(true);
  const gate=new Box3().setFromObject(scenery.getObjectByName('garden_gate'),true);
  scenery.traverse(o=>{
    if(o.name==='south_flag_shops'||o.name==='slatted_wagon'){
      assert.equal(gate.intersectsBox(new Box3().setFromObject(o,true)),false,o.name);
    }
  });
});
