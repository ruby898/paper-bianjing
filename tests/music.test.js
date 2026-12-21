import {test} from 'node:test';
import assert from 'node:assert/strict';
import {barFor,createMusic} from '../src/paper/audio/music.js';
import {createScrollWorld} from '../src/scroll-world.js';

test('六章各有 48 小节旋律，每小节共享和声与六八拍位置',()=>{
  const themes=new Set();
  for(let chapter=0;chapter<6;chapter++){
    const part=[];
    for(let bar=0;bar<48;bar++){
      const [bass,melody]=barFor(chapter,bar);
      assert.equal(bass,barFor(0,bar)[0]);
      for(const line of [bass,melody]){
        const slots=line.split(' ');
        assert.equal(slots.length,6);
        for(const pitch of slots)assert.match(pitch,/^(?:\.|(?:A|B|C#|D|E|F#|G)[2-5])$/);
      }
      part.push(melody);
    }
    themes.add(part.join('|'));
  }
  assert.equal(themes.size,6);
});

test('预取不改变当前位置的配乐，跨界、折返和地图跳转按脚下分章',()=>{
  const scroll=createScrollWorld({paper:{left:-35.4,right:5},basePath:{}});
  for(const left of [-70.4,-92.2,-132.2,-157.2,-182.2]){
    scroll.attachSegment({left});
    assert.equal(scroll.chapterAt(.82),0);
  }
  const route=[-38,-71,-70,-100,-140,-168,-2];
  assert.deepEqual(route.map(scroll.chapterAt),[1,2,1,3,4,5,0]);
});

function playScore(t){
  let tick;
  t.mock.method(globalThis,'setInterval',fn=>{tick=fn;return 123});
  const cancel=t.mock.method(globalThis,'clearInterval',()=>{});
  const notes=[];
  const node=()=>({
    gain:{linearRampToValueAtTime(){}},frequency:{},delayTime:{},pan:{},
    connect(other){return other},disconnect(){},
    start(when){notes.push(when)},
  });
  const ctx={currentTime:0,state:'running',createBufferSource:node,createGain:node,
    createDelay:node,createStereoPanner:node,createBiquadFilter:node,
    createBuffer:()=>({getChannelData:()=>new Float32Array(256)})};
  const music=createMusic(ctx,node(),1,0);
  return {ctx,music,notes,tick,cancel};
}

test('换章时保留当前小节，下一小节接新旋律，静止时音频时钟继续',t=>{
  const {ctx,music,notes,tick,cancel}=playScore(t);
  const first=notes.slice();
  music.setChapter(1);
  music.setChapter(4);
  tick();
  assert.deepEqual(notes,first);
  ctx.currentTime=2.3;
  tick();
  const second=notes.slice(first.length);
  assert.equal(second.length,4);
  // 城门第二小节的上声部只有第一个八分音符。码头会多一个应答。
  const downbeat=.2+120/52;
  assert.ok(Math.abs(second[0]-downbeat)<1e-6);
  assert.ok(Math.abs(second.at(-1)-downbeat-.023)<1e-6);
  music.dispose();
  assert.equal(cancel.mock.calls[0].arguments[0],123);
});

test('切到后台提前排入下一小节，每秒唤醒一次仍能保留重拍，返回时不重播',t=>{
  const doc=globalThis.document=new EventTarget();
  t.after(()=>{delete globalThis.document});
  const {ctx,music,notes,tick}=playScore(t);
  const first=notes.length;
  ctx.currentTime=1.8;
  doc.hidden=true;
  doc.dispatchEvent(new Event('visibilitychange'));
  assert.ok(notes.length>first);
  for(let i=1;i<=7;i++){
    ctx.currentTime=1.8+i;
    tick();
  }
  const count=notes.length;
  doc.hidden=false;
  doc.dispatchEvent(new Event('visibilitychange'));
  assert.equal(notes.length,count);
  for(let bar=0;bar<4;bar++){
    const beat=.2+bar*120/52;
    assert.equal(notes.filter(when=>Math.abs(when-beat)<1e-6).length,1);
  }
  music.dispose();
  doc.hidden=true;
  ctx.currentTime=13;
  doc.dispatchEvent(new Event('visibilitychange'));
  assert.equal(notes.length,count);
});
