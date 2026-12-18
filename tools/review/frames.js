// One fixed view per registered comparison.
const canvas = document.querySelector('#world');
const {shot,width,height}=document.body.dataset;
canvas.style.cssText = 'width:'+width+'px;height:'+height+'px';
Object.defineProperty(window, 'devicePixelRatio', { value: 1 });
let nextId=0;
const queue=new Map();
window.requestAnimationFrame=cb=>{queue.set(++nextId,cb);return nextId};
window.cancelAnimationFrame=id=>queue.delete(id);
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
try {
  await import('/src/main.js');
  for (let n = 0; !document.querySelector('#status').hidden; n++) {
    if(document.querySelector('#status').dataset.failed)throw Error('加载失败');
    if (n > 1200) throw Error('加载超时');
    await pause(50);
  }
  const totalFrames=shot.startsWith('02-')?90:60;
  for (let frame = 1; frame <= totalFrames; frame++) {
    await pause(shot.startsWith('02-')?16:5);
    if (!queue.size) throw Error('没有可执行的渲染帧');
    for (const id of [...queue.keys()]){
      const tick=queue.get(id);
      queue.delete(id);
      tick?.(frame*50);
    }
  }
  const image = await new Promise(resolve => canvas.toBlob(resolve));
  if(!image || !document.querySelector('#status').hidden)throw Error('取景中断');
  const result = await fetch('/save-frame/'+shot, {
    method: 'POST', body: image, headers: { 'x-token': document.body.dataset.token },
  });
  if (!result.ok) throw Error('保存失败');
  document.title = shot+' 对照图已保存';
} catch (error) {
  document.title = error.message;
  console.error(error);
}
