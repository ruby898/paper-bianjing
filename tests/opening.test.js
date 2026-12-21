import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {aim,captionAnchors,captionX,descentAt,duration,openingFrame,panoramaAt,panoramaTitleAt,paperLift,riseAt,settledAt} from '../src/opening-timeline.js';
import {scrollFrame} from '../src/scroll-layout.js';
import {paperStage} from '../src/scenes/01-countryside/stage.js';

test('六组题字固定在卷面上沿，随地标右移，双景经过时各在其侧',()=>{
  assert.equal(captionAnchors.length,6);
  for(const aspect of [.46,1,1.6,1.78,2.3]){
    const home=new T.PerspectiveCamera(32,aspect,.1,120);
    home.position.set(2,9,14);
    const camera=home.clone();
    const previous=Array(6).fill(-Infinity), frames=Array(6).fill(0);
    const seen=[],pairs=new Set();
    for(let i=120;i<=settledAt*100;i++){
      const t=i/100,frame=openingFrame(t,aspect);
      aim(camera,home,new T.Vector3(),frame);
      const visible=[];
      for(const [index,anchor] of captionAnchors.entries()){
        const x=captionX(index,camera);
        const ink=new T.Vector3(anchor,0,scrollFrame.top).project(camera);
        assert.ok(Math.abs(x-ink.x)<1e-9);
        assert.ok(x>=previous[index]-1e-8);
        previous[index]=x;
        if(index)assert.ok(previous[index-1]-x>.76);
        if(Math.abs(x)+.22<frame.span && t<=settledAt-.45){
          if(!frames[index]++)seen.push(index);
          visible.push(index);
        }
      }
      if(visible.length===2)pairs.add(visible.join(','));
    }
    assert.deepEqual(seen,[0,1,2,3,4,5]);
    assert.ok(frames.every(count=>count>=300),String(frames));
    assert.ok(pairs.has('1,2')&&pairs.has('4,5'));
    assert.ok(previous.slice(0,4).every(x=>x>1));
    assert.ok(previous[4]>0 && previous[5]<0);
  }
});

test('读卷和全幅时，透视下的画幅两端均留在轴杆内侧',()=>{
  const {left,right,top,bottom}=scrollFrame;
  for(const aspect of [.46,1,1.6,1.78,2.3]){
    const home=new T.PerspectiveCamera(32,aspect,.1,120);
    home.position.set(2,9,14);
    const camera=home.clone();
    for(const [time,edges] of [[5.6,[right]],[24.3,[left]],[settledAt,[left]],[panoramaAt,[left,right]]]){
      const f=openingFrame(time,aspect);
      aim(camera,home,new T.Vector3(),f);
      // Allow for half a spindle (35% of the .2353-height roll) in NDC.
      const height=f.back?Math.min(.72/aspect,Math.max(.18,Math.min(.32/aspect,.29))):Math.min(.8/aspect,.48);
      const innerEdge=f.span-height*.2353*.35;
      for(const x of edges)for(const z of [top,bottom]){
        const projected=new T.Vector3(x,0,z).project(camera);
        assert.ok(Math.abs(projected.x)<innerEdge,aspect+' @ '+time);
      }
    }
  }
});

test('手卷合拢时移到中央，向左展到第六章，再留出全幅停顿',()=>{
  const {left,right}=scrollFrame;
  for(const aspect of [.46,1,1.6,2.3]){
    const centered=openingFrame(1.16,aspect);
    assert.equal(centered.center,1);
    assert.equal(centered.span,0);
    let previous=right;
    for(let i=120;i<=panoramaAt*100;i++){
      const f=openingFrame(i/100,aspect);
      const west=f.x-f.width*f.span/2;
      assert.ok(west<=previous+.001);
      previous=west;
    }
    const whole=openingFrame(panoramaAt,aspect);
    assert.ok(previous<left);
    assert.ok(whole.x+whole.width*whole.span/2>right);
    assert.deepEqual(whole,openingFrame(descentAt,aspect));
    assert.equal(whole.arrive,0);
    assert.equal(whole.depthOfField,false);
  }
});

test('章名退场后才显题名，落款与印章依次出现，停足三秒后随镜头离场',()=>{
  assert.equal(panoramaTitleAt(settledAt),null);
  const first=panoramaTitleAt(panoramaAt-.5);
  assert.ok(first.ink>0 && first.ink<1);
  assert.equal(first.credit,0);
  const signing=panoramaTitleAt(panoramaAt+.32);
  assert.equal(signing.ink,1);
  assert.ok(signing.credit>0 && signing.credit<1);
  assert.equal(signing.seal,0);
  for(let t=descentAt-3;t<=descentAt;t+=.1){
    assert.deepEqual(panoramaTitleAt(t),{ink:1,credit:1,seal:1,exit:0});
  }
  assert.ok(panoramaTitleAt(descentAt+.42).exit>0);
  assert.equal(panoramaTitleAt(descentAt+1),null);
  assert.equal(panoramaTitleAt(duration),null);
});

test('同一位置依次立屋、树和人物，最迟一组在全景停留前落稳',()=>{
  for(let x=scrollFrame.right;x>=scrollFrame.left;x-=2){
    const house=riseAt(x,'house'),tree=riseAt(x,'willow'),walker=riseAt(x,'townsfolk');
    assert.ok(house<tree && tree<walker);
    assert.ok(house<riseAt(x-1,'house'));
    assert.equal(paperLift(house,walker),0);
    assert.ok(paperLift(house+.88,house)>1);
    assert.equal(paperLift(settledAt,walker),1);
  }
  assert.equal(paperLift(settledAt,riseAt(scrollFrame.left,'townsfolk')),1);
});

test('码头船与纤夫可共用仅含位置的锚点，立景后可恢复漫游折叠',()=>{
  const stage=paperStage(new T.Group());
  const anchor={position:new T.Vector3(-64.2,0,-.4)};
  const pieces=['boat','townsfolk'].map((kind,i)=>{
    const root=new T.Group(),hinge=new T.Group();
    root.position.x=i?-58:-70;
    hinge.userData={hinge:true,foldAngle:Math.PI/2};
    root.add(hinge);
    root.userData.foldAnchor=anchor;
    return stage.add(root,kind);
  });
  const wave=stage.openingWave(riseAt,paperLift);
  wave(riseAt(anchor.position.x,'boat')+.4);
  assert.ok(pieces[0].progress>0&&pieces[0].progress<1);
  assert.equal(pieces[0].progress,pieces[1].progress);
  wave(settledAt);
  assert.ok(pieces.every(p=>p.progress===1));
  stage.update(0,0,{position:new T.Vector3()},[],true);
  assert.ok(pieces.every(p=>p.progress===0));
});

test('云散后镜头严格回到漫游机位，焦点可以偏离画面中央',()=>{
  for(const aspect of [.46,1.6,2.3]){
    const home=new T.PerspectiveCamera(32,aspect,.1,120);
    home.position.set(2,9,14);
    home.lookAt(-1,0,1);
    const camera=home.clone();
    const last=openingFrame(duration,aspect);
    assert.equal(last.mist,0);
    assert.equal(last.arrive,1);
    assert.equal(last.depthOfField,true);
    aim(camera,home,new T.Vector3(.8,.4,1),last);
    assert.ok(camera.position.distanceTo(home.position)<1e-9);
    assert.ok(camera.quaternion.angleTo(home.quaternion)<1e-6);
    assert.ok(Math.abs(camera.fov-home.fov)<1e-9);
    assert.equal(camera.far,home.far);
  }
});

test('六章依次从卷轴下露出，再立景，最后一章完成前维持近景比例',()=>{
  const centers=[-12.3,-52.9,-81.3,-112.2,-144.7,-169.7];
  const cues=centers.map(x=>riseAt(x,'house'));
  assert.equal(duration,35);
  for(const [i,t] of cues.entries()){
    if(i)assert.ok(t-cues[i-1]>1.8);
    for(const aspect of [.46,1.6,2.3]){
      for(const u of [t,t+.45,t+1.42]){
        const f=openingFrame(u,aspect);
        assert.ok(f.width<=52 && Math.abs(f.x-centers[i])<f.span*f.width/2);
      }
    }
  }
  assert.equal(openingFrame(settledAt,1.6).back,0);
  assert.equal(descentAt-panoramaAt,4.25);
});
