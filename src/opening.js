import {aim,captionX,descentAt,duration,ease,mix,openingFrame,panoramaTitleAt,paperLift,riseAt,settledAt} from './opening-timeline.js';

// Browsers can stop painting a hidden tab. Keep loading and music cues
// moving at low frequency, then paint immediately when frames resume.
function nextFrame(){
  return new Promise(resolve=>{
    const frame=requestAnimationFrame(()=>{
      clearTimeout(timer);
      resolve();
    });
    const timer=setTimeout(()=>{
      cancelAnimationFrame(frame);
      resolve();
    },250);
  });
}
const seenKey='bianjing.seenOpening';

// Install before the first GLB request so the cover works on a cold cache.
export function createOpening(canvas,audio,reduced){
  const root=document.querySelector('#opening');
  const find=selector=>root.querySelector(selector);
  const roll=find('#unseal'), skip=find('#skip-opening'), sound=find('#toggle-sound');
  const aperture=find('.unfurled'), retry=find('.binding button'), status=find('[role=status]');
  const knot=find('.cord'), wrap=find('.brocade'), fog=find('.vapour'), actions=find('.opening-actions');
  const painting=find('.painting');
  const title=find('.panorama-title'), letters=title.querySelectorAll('.panorama-name span');
  const credit=find('.panorama-credit'), seal=find('.panorama-name b');
  const pattern=find('#caption-pattern'), strip=find('.caption-strip');
  const captions=Array.from(document.querySelectorAll('#overview-labels .chapter-tag'),(tag,index)=>{
    const caption=pattern.content.firstElementChild.cloneNode(true);
    caption.querySelector('span').textContent='壹贰叁肆伍陆'[index];
    caption.querySelector('h2').append(tag.textContent);
    caption.querySelector('.verse').textContent=tag.dataset.verse;
    caption.querySelector('.brief').textContent=tag.dataset.short;
    strip.append(caption);
    return caption;
  });
  const copy=root.querySelectorAll('.foreword,.imprint,.invitation');
  const controller=new AbortController();
  const options={signal:controller.signal};
  const startBox=getComputedStyle(roll);
  let startHeight=roll.offsetHeight;
  let startX=parseFloat(startBox.left)/innerWidth,startY=parseFloat(startBox.top)/innerHeight;
  let requested=false, bypass=false, failed=false, loading=false, count=0, initDone=0, initTotal=0;
  let wake;
  const ready=new Promise(resolve=>{wake=resolve});
  canvas.inert=true;
  try{skip.hidden=!localStorage.getItem(seenKey)}catch{/* Storage is optional. */}
  function progress(){
    if(!requested)return;
    skip.hidden=bypass;
    skip.textContent=failed?'先入郊外':'跳过动画';
    retry.hidden=!failed||bypass;
    const initLabel=initTotal>0?`正在备卷　${initDone} / ${initTotal}`:'正在装裱　0 / 6';
    status.textContent=bypass?'正在入画…':failed?'后续画卷未能载入':count===0?initLabel:count<6?'正在装裱　'+count+' / 6':'';
    if(bypass||count===6)wake();
  }
  function setInitProgress(done,total){
    initDone=done;
    initTotal=total;
    if(count===0)progress();
  }
  function enter(direct){
    requested=true;
    bypass=direct||reduced.matches;
    audio.unlock();
    if(!bypass)audio.prepareOpening();
    roll.disabled=true;
    progress();
    if(!bypass)skip.focus({preventScroll:true});
  }
  function mute(){
    audio.setMuted(!audio.muted);
    sound.setAttribute('aria-pressed',String(audio.muted));
    audio.unlock();
  }
  sound.addEventListener('click',mute,options);
  roll.addEventListener('click',()=>enter(false),options);
  skip.addEventListener('click',()=>enter(true),options);
  window.addEventListener('keydown',e=>{
    e.stopImmediatePropagation();
    if(e.repeat)return;
    if(e.code==='Escape'&&requested)enter(true);
    if(e.code==='KeyM'&&!e.metaKey&&!e.ctrlKey)mute();
  },{...options,capture:true});
  window.addEventListener('resize',()=>{
    if(root.classList.contains('playing'))return;
    startHeight=roll.offsetHeight;
    startX=parseFloat(startBox.left)/innerWidth;
    startY=parseFloat(startBox.top)/innerHeight;
  },options);

  async function preload(scroll){
    if(loading)return;
    loading=true;
    failed=false;
    count=scroll.segmentCount;
    progress();
    while(!bypass && count<6){
      await nextFrame();
      if(bypass)break;
      const seg=await scroll.ensureLoaded(0,true);
      if(bypass)break;
      if(!seg){failed=true;break}
      count=scroll.segmentCount;
      progress();
    }
    loading=false;
    if(!bypass)progress();
  }

  function showTitle(t,finalHeight){
    const phase=panoramaTitleAt(t);
    title.hidden=!phase;
    if(!phase)return;
    title.style.setProperty('--mount',finalHeight+'px');
    title.style.opacity=1-phase.exit;
    for(let i=0;i<letters.length;i++){
      const ink=ease(phase.ink,i*.112,i*.112+.55);
      letters[i].style.opacity=ink;
      letters[i].style.filter=ink===1?'none':'blur('+(1-ink)*.064+'em)';
    }
    credit.style.opacity=phase.credit;
    seal.style.opacity=phase.seal;
  }

  function bind(t,f){
    const w=innerWidth,h=innerHeight;
    const centered=Math.min(h*.79,w*1.28);
    const rolled=mix(startHeight,centered,f.center);
    const finalHeight=Math.min(h*.72,Math.max(w*.18,Math.min(h*.32,w*.29)));
    const reading=mix(rolled,Math.min(h*.8,w*.48),f.split);
    const height=mix(mix(reading,finalHeight,f.back),h*1.22,ease(t,descentAt,descentAt+1.46));
    const end=ease(t,descentAt,descentAt+.86);
    root.style.setProperty('--height',height+'px');
    root.style.setProperty('--gap',w*mix(f.span/2,.55,end)+'px');
    root.style.setProperty('--end',end);
    showTitle(t,finalHeight);
    roll.style.left=mix(startX,.5,f.center)*100+'%';
    roll.style.top=mix(startY,.5,f.center)*100+'%';
    roll.style.transform='translate(-50%,-50%) rotate('+6*(1-f.center)+'deg)';
    roll.style.opacity=1-end;
    wrap.style.opacity=1-ease(t,1,1.35);
    wrap.style.transform='scaleX('+(1-.68*ease(t,.94,1.35))+')';
    knot.style.transform='translate('+18*f.untie+'%,'+30*f.untie+'%) rotate('+21*f.untie+'deg)';
    knot.style.opacity=1-f.untie;
    for(const el of copy)el.style.opacity=1-ease(t,0,.78);
    painting.style.opacity=.89*(1-ease(t,0,1));
    aperture.style.visibility=f.split>0?'visible':'hidden';
    fog.style.opacity=f.mist*.94;
    fog.style.transform='translateX('+mix(-20,20,ease(t,descentAt-.08,duration))+'%)';
    actions.style.opacity=1-ease(t,duration-.58,duration);
  }

  async function play({scroll,stage,camera,player,view,render}){
    retry.addEventListener('click',()=>preload(scroll),options);
    preload(scroll);
    await ready;
    if(bypass)return;
    const wave=stage.openingWave(riseAt,paperLift);
    const home=camera.clone(),focus=view.focus.clone();
    const original=player.group.quaternion.clone();
    const gl=canvas.getContext('webgl2');
    root.classList.add('playing');
    aperture.append(canvas);
    const start=performance.now();
    let lastPaint=0;
    try{
      while(lastPaint<duration){
        await nextFrame();
        if(bypass||reduced.matches)break;
        const time=Math.min(duration,(performance.now()-start)/1000);
        if(time<descentAt+.8)audio.openingAt(time);
        else audio.walk(0);
        // Skip invisible draws. At the end wait for the first visible frame
        // before handing over input and showing the short-lived walk hint.
        if(document.hidden||gl.isContextLost()){
          if(time===duration)await new Promise(requestAnimationFrame);
          continue;
        }
        const dt=time-lastPaint;
        lastPaint=time;
        if(camera.aspect!==home.aspect){
          view.update(0,player);
          home.copy(camera);
          focus.copy(view.focus);
        }
        const frame=openingFrame(time,camera.aspect);
        bind(time,frame);
        if(frame.split===0)continue;
        if(time-dt<settledAt)wave(time);
        player.group.visible=frame.arrive>0;
        player.group.rotation.x=(frame.arrive-1)*Math.PI/2;
        aim(camera,home,focus,frame);
        if(time<settledAt){
          if(strip.hidden)strip.hidden=false;
          strip.style.opacity=1-ease(time,settledAt-.45,settledAt);
          for(let i=0;i<captions.length;i++){
            const offset=captionX(i,camera)*innerWidth/2;
            captions[i].style.transform='translate(-50%,-50%) translateX('+offset+'px)';
          }
        }else if(!strip.hidden)strip.hidden=true;
        render(dt,frame);
      }
    }finally{
      camera.copy(home);
      player.group.visible=true;
      player.group.quaternion.copy(original);
    }
  }
  function finish(success=true){
    controller.abort();
    root.after(canvas);
    root.remove();
    canvas.inert=false;
    canvas.focus({preventScroll:true});
    if(!success)return;
    try{localStorage.setItem(seenKey,'1')}catch{/* private mode */}
  }
  return {play,finish,setInitProgress};
}
