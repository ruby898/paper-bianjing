import {test} from 'node:test';
import assert from 'node:assert/strict';
import {existsSync} from 'node:fs';
import {mkdtemp,readFile,writeFile,unlink,rmdir,readdir} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createLoop} from '../src/paper/core/loop.js';
import {createPaperAudio} from '../src/paper/audio/paper.js';
import {bus} from '../src/paper/core/events.js';
import {showInscription} from '../src/inscription.js';
import {saveImage,checkImage} from '../tools/review/evidence.mjs';

test('动画从零时间戳启动，时钟回退、超长帧、暂停和恢复均不快进',t=>{
  const queue=new Map(),steps=[];
  let id=0;
  globalThis.requestAnimationFrame=cb=>{queue.set(++id,cb);return id};
  globalThis.cancelAnimationFrame=k=>queue.delete(k);
  t.after(()=>{delete globalThis.requestAnimationFrame;delete globalThis.cancelAnimationFrame});
  const loop=createLoop({update:dt=>steps.push(dt),render(){}});
  function frame(ms){
    assert.equal(queue.size,1);
    const [[k,cb]]=queue;
    queue.delete(k);
    cb(ms);
  }
  loop.start();loop.start();
  frame(0);frame(10);frame(9);frame(9900);
  loop.stop();
  assert.equal(queue.size,0);
  loop.start();frame(30000);loop.stop();
  assert.deepEqual(steps,[1/60,.01,0,.05,1/60]);
});

test('声音设备不可用时可以安全静音、恢复、释放',t=>{
  globalThis.window={AudioContext:class{constructor(){throw Error('unavailable')}}};
  t.after(()=>{delete globalThis.window});
  const audio=createPaperAudio();
  audio.unlock();audio.setMuted(true);audio.setMuted(false);
  assert.equal(audio.context,null);
  audio.dispose();
});

test('移动端音频解锁切换 playback 会话并在 interrupted 后随手势重唤',t=>{
  const listeners=new Map();
  let silentPlays=0;
  const session={type:'ambient'};
  const prevNav=Object.getOwnPropertyDescriptor(globalThis,'navigator');
  Object.defineProperty(globalThis,'navigator',{value:{audioSession:session},configurable:true});
  globalThis.Audio=class{
    constructor(src){this.src=src;this.paused=true}
    play(){silentPlays++;return Promise.resolve()}
    pause(){}
  };
  globalThis.window={
    addEventListener(type,fn){listeners.set(type,fn)},
    removeEventListener(type,fn){if(listeners.get(type)===fn)listeners.delete(type)},
    AudioContext:class{constructor(){throw Error('unavailable')}},
  };
  t.after(()=>{
    delete globalThis.window;
    delete globalThis.Audio;
    if(prevNav)Object.defineProperty(globalThis,'navigator',prevNav);
    else delete globalThis.navigator;
  });
  const audio=createPaperAudio();
  assert.ok(listeners.has('pointerdown')&&listeners.has('touchstart'));
  audio.unlock();
  assert.equal(session.type,'playback');
  assert.equal(silentPlays,1);
  // Subsequent touch gesture retries unlock while context is not running
  listeners.get('touchstart')();
  assert.equal(silentPlays,2);
  audio.dispose();
  assert.equal(listeners.size,0);
});

test('纸景收展不接入声音，仍监听旅人脚步',t=>{
  const listen=t.mock.method(bus,'on');
  const audio=createPaperAudio();
  const events=listen.mock.calls.map(call=>call.arguments[0]);
  audio.dispose();
  assert.ok(!events.includes('fold'));
  assert.ok(events.includes('step'));
});

test('单字题签无除零，取消动画不会残留文字',async t=>{
  let frames;
  globalThis.document={createElement:()=>({animate(f){frames=f;return {finished:Promise.reject(Error('cancel'))}}})};
  t.after(()=>{delete globalThis.document});
  const label={children:[{textContent:'春',replaceChildren(){},append(){},setAttribute(){}}],animate(){}};
  showInscription(label,false);
  await new Promise(resolve=>setImmediate(resolve));
  assert.ok(!frames[1].transform.includes('NaN'));
  assert.ok(label.hidden);
});

const hasOriginalRefs=existsSync(new URL('../doc/references/original/01-01.png',import.meta.url));
test('原稿均可完整解码，截断、尺寸不符或损坏的输出不覆盖上次文件',{skip:!hasOriginalRefs},async t=>{
  const root=new URL('../doc/',import.meta.url);
  const register=JSON.parse(await readFile(new URL('references/original/regions.json',root)));
  for(const {id,box} of register.regions){
    const [x,y,right,bottom]=id==='01-01'?register.comparison:box;
    const original=await readFile(new URL('references/original/'+id+'.png',root));
    checkImage(original,right-x,bottom-y);
  }
  const dir=await mkdtemp(join(tmpdir(),'inlet-proof-')),out=join(dir,'last.png');
  await writeFile(out,'previous');
  t.after(async()=>{await unlink(out);await rmdir(dir)});
  const png=await readFile(new URL('references/original/01-01.png',root));
  assert.throws(()=>checkImage(png,1,2));
  const bad=Buffer.from(png);
  bad[bad.length-20]^=4;
  for(const invalid of [png.subarray(0,50),bad]){
    await assert.rejects(saveImage(out,1130,700,file=>writeFile(file,invalid)));
    assert.equal(await readFile(out,'utf8'),'previous');
    assert.deepEqual(await readdir(dir),['last.png']);
  }
  await saveImage(out,1130,700,file=>writeFile(file,png));
  assert.deepEqual(await readFile(out),png);
});
