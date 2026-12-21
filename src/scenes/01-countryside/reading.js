import {Raycaster,Vector2} from 'three';

// The front of the shelter is a better reference than its roof centre.
// A stopped convoy can share the same stretch of road. Prefer the closest
// subject for E, but honour a direct tap on either visible subject.
export function sceneNotes({canvas,panel,scene,camera,player,procession,inn,yard,points=[],view,controls}){
  const events=new AbortController();
  const capture={capture:true,signal:events.signal};
  const ray=new Raycaster(),point=new Vector2();
  const animals=procession.root.children.filter(actor=>actor.name==='donkey');
  const notes=[
    {id:'inn',objects:[inn],distance:p=>Math.hypot(p.x-inn.position.x-.4,p.z-inn.position.z-.95)},
    {id:'caravan',objects:animals,distance:p=>Math.min(...animals.map(a=>Math.hypot(p.x-a.position.x,p.z-a.position.z)))},
  ];
  function addPoints(list){
    for(const {id,objects,anchors=objects} of list){
      if(!objects?.length || !anchors?.length)continue;
      notes.push({id,objects,distance:p=>Math.min(...anchors.map(o=>Math.hypot(p.x-o.position.x,p.z-o.position.z)))});
    }
  }
  const subjects=yard?[{id:'yard',objects:[yard.stone,...yard.homes]},...points]:points;
  addPoints(subjects);
  const ready=()=>!view.overview && panel.hidden && player.speed<.05;
  const nearby=()=>notes.filter(note=>note.distance(player.position)<3);
  function open(note){
    if(!note || !ready() || note.distance(player.position)>=3)return;
    if(![...panel.children].some(section=>section.id===note.id+'-text'))return;
    controls.resetInput();
    for(const section of panel.children)section.hidden=section.id!==note.id+'-text';
    panel.hidden=false;
    panel.scrollTop=0;
  }
  function consume(event){
    event.preventDefault();
    event.stopImmediatePropagation();
  }
  window.addEventListener('keydown',event=>{
    if(event.metaKey||event.altKey||event.ctrlKey||event.code==='KeyM')return;
    if(panel.hidden && (event.code!=='KeyE'||view.overview))return;
    consume(event);
    if(!panel.hidden){
      if(event.code==='ArrowDown' || event.code==='ArrowUp'){
        panel.scrollTop+=event.code==='ArrowDown'?40:-40;
        return;
      }
      if(event.code==='PageDown' || event.code==='PageUp'){
        panel.scrollTop+=(event.code==='PageDown'?1:-1)*Math.max(40,panel.clientHeight-32);
        return;
      }
    }
    if(event.repeat)return;
    if(panel.hidden)open(nearby().sort((a,b)=>a.distance(player.position)-b.distance(player.position))[0]);
    else if(event.code==='KeyE'||event.code==='Escape')panel.hidden=true;
  },capture);
  // A short screen may require scrolling the note before dismissing it.
  panel.addEventListener?.('click',()=>{panel.hidden=true},{signal:events.signal});
  window.addEventListener('pointerdown',event=>{
    if(panel.hidden || panel.contains?.(event.target))return;
    consume(event);
    panel.hidden=true;
  },capture);
  canvas.addEventListener('wheel',event=>{
    if(!panel.hidden)consume(event);
  },{...capture,passive:false});
  function inspect(event){
    if(!ready())return;
    const choices=nearby();
    if(!choices.length)return;
    const r=canvas.getBoundingClientRect();
    if(!r.width || !r.height)return;
    point.set((event.clientX-r.left)*2/r.width-1,1-(event.clientY-r.top)*2/r.height);
    ray.setFromCamera(point,camera);
    if(!choices.some(n=>ray.intersectObjects(n.objects,true).length))return;
    const hit=ray.intersectObjects(scene.children,true).find(({object})=>{
      if(object===controls.mark)return false;
      for(let node=object;node;node=node.parent)if(!node.visible)return false;
      return true;
    });
    for(let node=hit?.object;node;node=node.parent){
      const note=choices.find(n=>n.objects.includes(node));
      if(note)return ()=>open(note);
    }
  }
  return {inspect,addPoints,dispose(){events.abort()},get open(){return !panel.hidden}};
}
