import {test} from 'node:test';
import assert from 'node:assert/strict';
import {Vector3} from 'three';
import {createFollowCamera} from '../src/paper/camera/follow.js';
import {scrollCamera} from '../src/scroll-camera.js';
import {scrollFrame} from '../src/scroll-layout.js';
import {createScrollWorld} from '../src/scroll-world.js';
import {path as basePath} from '../src/scenes/01-countryside/route.js';
import {paper,road} from '../src/scenes/01-countryside/terrain.js';
import {WHARF_LEFT,createWharfPath,road as towpath} from '../src/scenes/02-wharf/terrain.js';
import {BRIDGE_LEFT,createBridgePath} from '../src/scenes/03-rainbow-bridge/terrain.js';
import {STREET_LEFT} from '../src/scenes/06-city-street/terrain.js';

test('人和镜头均能提前触发预取，等待期间只允许在已接入的路上走',async()=>{
  let release,calls=0;
  const scroll=createScrollWorld({paper,basePath,loaders:[
    ()=>{calls++;return new Promise(resolve=>{release=resolve})},
    ()=>{calls++;return {left:BRIDGE_LEFT,path:createBridgePath()}},
  ]});
  assert.equal(scroll.ensureLoaded(0),null);
  const pending=scroll.ensureLoaded(paper.left+28);
  assert(pending);
  assert.equal(scroll.ensureLoaded(-33,true),pending);
  assert.equal(calls,1);
  assert.equal(scroll.path.bounds.left,paper.left);
  assert.equal(scroll.path.pick(-36,towpath(-36)),null);
  assert.equal(scroll.path.isWalkable(-36,towpath(-36)),false);
  release({left:WHARF_LEFT,path:createWharfPath()});
  await pending;
  assert.equal(scroll.path.bounds.left,WHARF_LEFT);
  assert(scroll.path.pick(-36,towpath(-36)));
  assert.equal(scroll.ensureLoaded(0,false,WHARF_LEFT+15),null);
  await scroll.ensureLoaded(0,false,WHARF_LEFT+14);
  assert.equal(scroll.path.bounds.left,BRIDGE_LEFT);
  assert.equal(scroll.ensureLoaded(0,true),null);
  assert.equal(calls,2);
});

test('接入新章不会把漫游或缩放后的全景移回中央，预取依据投影的最西端',t=>{
  globalThis.window=new EventTarget();
  const press=code=>window.dispatchEvent(Object.assign(new Event('keydown'),{code}));
  const scroll=createScrollWorld({paper,basePath});
  const player={position:new Vector3(-33,.012,road(-33)),velocity:new Vector3()};
  const follow=createFollowCamera({aspect:1190/770}),{camera}=follow;
  const view=scrollCamera(new EventTarget(),follow,{resetInput(){}},null,{matches:true},()=>0,scrollFrame);
  t.after(()=>{view.dispose();delete globalThis.window});
  view.update(0,player);
  follow.snap(player);
  function frame(){
    view.update(0,player);
    return [...camera.matrixWorld.elements,...camera.projectionMatrix.elements];
  }
  const before=frame();
  scroll.attachSegment({left:WHARF_LEFT,path:createWharfPath()});
  assert.deepEqual(frame(),before);
  assert.equal(scrollFrame.left,STREET_LEFT);
  for(let i=0;i<5;i++){
    press('KeyV');
    press('Minus');
    view.update(.05,player);
    let west=Infinity;
    for(const x of [-1,1])for(const y of [-1,1]){
      const dir=new Vector3(x,y,0).unproject(camera).sub(camera.position);
      west=Math.min(west,camera.position.x-camera.position.y*dir.x/dir.y);
    }
    assert(Math.abs(view.westEdge-west)<1e-6);
  }
  press('Tab');
  press('Equal');
  const map=frame();
  scroll.attachSegment({left:BRIDGE_LEFT,path:createBridgePath()});
  assert.deepEqual(frame(),map);
});
