import * as T from 'three';
import {addStock,placeStock} from '../../paper/actors/stock.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {yardInk} from './yard.js';
import {border} from './border.js';
import {fields,sheet} from './fields.js';
import {innSite,houses,fences,bales,well as wellSite} from './planting.js';
import {creekInk,printWater} from './creek.js';
import {mulberry32} from '../../paper/core/rng.js';
import {road, roadEnd, paper, bridgeX, deck, track, bend, trails} from './terrain.js';

function pageMap(opts) {
  const canvas = document.createElement('canvas');
  canvas.width=sheet.px;
  canvas.height=sheet.py;
  const ctx = canvas.getContext('2d');
  const rand = mulberry32(193);
  ctx.translate(canvas.width/2,canvas.height/2);
  ctx.scale(sheet.px/sheet.width,sheet.py/sheet.height);
  ctx.translate(-sheet.x,0);
  function line(color,width,fn,from=-21,to=21) {
    ctx.beginPath();
    for(let t=from;t<=to;t+=.025) ctx.lineTo(...fn(t));
    ctx.strokeStyle=color;
    ctx.lineWidth=width;
    ctx.stroke();
  }
  ctx.fillStyle='#98af79';
  ctx.fillRect(sheet.x-sheet.width/2,-sheet.height/2,sheet.width,sheet.height);
  fields(ctx,line);
  for(let i=0;i<4500;i++){
    ctx.fillStyle=rand()<.5?'#fbefd51a':'#7c934616';
    ctx.beginPath();
    ctx.ellipse(sheet.x+(rand()-.5)*sheet.width,(rand()-.5)*sheet.height,.1+rand()*.64,rand()*.27,0,0,7);
    ctx.fill();
  }
  for(let i=0;i<8000;i++){
    const x=sheet.x+(rand()-.5)*sheet.width,z=(rand()-.5)*sheet.height;
    ctx.strokeStyle=rand()<.5?'#74884955':'#fff6c6a0';
    ctx.lineWidth=.013;
    ctx.beginPath();ctx.moveTo(x-.03,z-.03);ctx.lineTo(x,z);ctx.lineTo(x+.02,z-.044);ctx.stroke();
  }
  // Side lanes and strips of cultivated ground remain printed on the sheet.
  for(const [cx,cz] of [[1.45,-5.35],[-5.3,-5.81],[5,4],[.43,3.44],[3.84,-6.73]]){
    for(let j=0;j<13;j++){
      line(j%3?'#a3ad6c':'#aeb979',.092,t=>[cx+t+.06*j,cz+.135*j-.16*t],-1.6,1.65);
    }
  }
  // Narrow earthen borders between the planted strips, with an approach to the well.
  for(const [x,z] of [[-34.8,-1.98],[-33.61,-1.98],[-34.8,-1.31],[-33.61,-1.31]]){
    ctx.fillStyle='#c0b580';
    ctx.fillRect(x,z,1.12,.61);
    for(let j=0;j<5;j++)
      line(j%2?'#779352':'#899951',.079,t=>[x+t,z+.085+j*.108+.012*Math.sin(t*19+j)],.04,1.08);
  }
  yardInk(ctx);
  // Worn earth between the low porch, the trestles and the road.
  ctx.fillStyle='#d8ca9f';
  ctx.beginPath();
  ctx.ellipse(innSite[0]+.09,innSite[1]+.81,1.42,.94,-.02,0,Math.PI*2);
  ctx.fill();
  ctx.lineCap='round';
  ctx.lineJoin='round';
  for(const trail of trails){
    ctx.beginPath();
    for(const [x,z] of trail)ctx.lineTo(x,z);
    for(const [width,tone] of [[.49,'#b6ae7d'],[.44,'#d7c79e'],[.34,'#e0d3b0']]){
      ctx.strokeStyle=tone;
      ctx.lineWidth=width;
      ctx.stroke();
    }
  }
  for(const [width,tone] of [[.93,'#b6ac81'],[.86,'#dccca9'],[.69,'#e3d5b8']]){
    line(tone,width,s=>{const {x,z}=track(s);return [x,z]},bend,7.31);
  }
  for(let i=0;i<10;i++){
    line(i<2?'#beb17a':'#ebdec4',1.11-i*.014,x=>[x,road(x)+.022*Math.sin(x*17+i)+.03*Math.sin(x*5)],paper.left,roadEnd);
  }
  for(let i=0;i<1700;i++){
    const x=paper.left+rand()*(roadEnd-paper.left),z=road(x)+(rand()-.5)*1.09;
    ctx.fillStyle=rand()<.5?'#cfaf7f88':'#fff2ccbd';
    ctx.fillRect(x,z,.018+rand()*.05,.015+rand()*.02);
  }
  printWater(ctx,line,rand,sheet.height);
  border(ctx,sheet,opts);
  const tex=new T.CanvasTexture(canvas);
  tex.colorSpace=T.SRGBColorSpace;
  tex.anisotropy=4;
  return tex;
}

export function landscape(scene,materials,stage,opts={}) {
  const map=pageMap(opts);
  let page;
  if(opts.openLeft){
    // Trim the first sheet cleanly at paper.left so the next chapter's sheet meets it without overlap.
    const w=26-paper.left, h=120;
    map.repeat.set(w/sheet.width,h/sheet.height);
    map.offset.set(.5+(paper.left+w/2-sheet.x)/sheet.width-map.repeat.x/2,.5-map.repeat.y/2);
    page=new T.Mesh(new T.PlaneGeometry(w,h),materials.paper({map,vary:false}));
    page.position.x=paper.left+w/2;
  }else{
    const plane=160;
    map.repeat.set(plane/sheet.width,plane/sheet.height);
    map.offset.set(.5-map.repeat.x/2-sheet.x/sheet.width,.5-map.repeat.y/2);
    page=new T.Mesh(new T.PlaneGeometry(plane,plane),materials.paper({map,vary:false}));
  }
  page.rotation.x=-Math.PI/2;
  const creek=creekInk(page.material);
  page.receiveShadow=true;
  scene.add(page);

  structures(stage,materials,opts.stock);
  return creek;
}

export function structures(stage,materials,stock){
  // Merge ink and trim only within the same moving cut.
  function assembly(x,z,yaw=0){
    const root=new T.Group();
    root.position.set(x,.01,z);
    root.rotation.y=yaw;
    return root;
  }
  function cut(root,name,x,y,z,angle,delay,yaw=0){
    const geo=mergeGeometries(parts);
    parts.length=0;
    geo.translate(-x,-y,-z).rotateY(-yaw);
    const piece=new T.Mesh(geo,materials.paper());
    piece.name=name;
    piece.castShadow=piece.receiveShadow=true;
    piece.position.set(x-root.position.x,y,z-root.position.z);
    piece.rotation.y=yaw;
    piece.userData={hinge:true,foldAngle:angle,delay,wobble:.45};
    root.add(piece);
    return piece;
  }
  const parts=[];
  function card(x,y,z,w,h,d,tone,rx=0,ry=0,rz=0) {
    const geo=new T.BoxGeometry(w,h,d);
    const c=new T.Color(tone);
    const colors=new Float32Array(geo.attributes.position.count*3);
    for(let i=0;i<colors.length;i+=3)c.toArray(colors,i);
    geo.setAttribute('color',new T.BufferAttribute(colors,3));
    geo.rotateX(rx).rotateZ(rz).rotateY(ry).translate(x,y,z);
    parts.push(geo);
  }
  const center=road(bridgeX);
  const bridge=assembly(bridgeX,center);
  // Slim laminated decking over paired folded trestles, no raised handrail.
  for(let i=-8;i<=8;i++){
    const x=bridgeX+i*.16, a=-Math.atan((x-bridgeX)*.286);
    card(x,deck(x)-.019,center,.163,.039,1.08,['#b59670','#c1a47d','#ceb28c'][(i+9)%3],0,0,a);
    for(const sign of [-1,1]){
      card(x,deck(x)-.049,center+sign*.515,.172,.068,.038,'#71513b',0,0,a);
      card(x,deck(x)-.008,center+sign*.52,.171,.024,.044,'#a67c53',0,0,a);
    }
  }
  cut(bridge,'deck',bridgeX,0,center,0,0).userData.hinge=false;
  for(const sign of [-1,1]){
    const z=center+sign*.455;
    for(const offset of [-.88,-.32,.31,.87]){
      const x=bridgeX+offset,h=deck(x)-.048;
      card(x,h*.5,z,.039,h,.044,'#6c4934');
      card(x+.058,h*.5,z,.025,h,.048,'#9d7453');
      card(x,h-.018,z,.16,.04,.075,'#815b40');
    }
    cut(bridge,'trestle',bridgeX,0,z,sign*Math.PI/2,sign<0?0:.21);
  }
  stage.add(bridge,'bridge');
  function fence(x,z,count) {
    for(let i=0;i<count;i++)card(x+.21*i,.21,z,.059,.42+.025*(i%3),.046,'#ac713d');
    for(const y of [.115,.29])card(x+.105*(count-1),y,z+.035,count*.21,.058,.037,'#ce9656');
    const frame=assembly(x+.105*(count-1),z);
    frame.scale.set(.94,.8,1);
    cut(frame,'fence',frame.position.x,0,z,(z<0?-1:1)*Math.PI/2,0);
    stage.add(frame,'fence');
  }
  // The well rim is a folded octagonal strip. Keep a dark opening for the pail.
  const well=assembly(...wellSite);
  const [wx,wz]=wellSite;
  let rig;
  if(stock){
    rig=new T.Group();
    rig.userData={hinge:true,foldAngle:Math.PI/2,flatHeight:.028};
    well.add(rig);
    // Align the axle north–south, leaving the west side open to the farmer.
    addStock(stock,'draw_well',rig,materials,{yaw:Math.PI/2});
    card(wx,.02,wz,.27,.008,.27,'#334545');
    const water=cut(well,'well-water',wx,0,wz,0,0);
    water.userData.hinge=false;
  }else{
    for(let i=0;i<8;i++){
      const a=i*Math.PI/4;
      const x=wx+.218*Math.sin(a),z=wz+.218*Math.cos(a);
      card(x,.128,z,.18,.256,.031,i%2?'#908676':'#afa389',0,a);
      card(x,.263,z,.197,.045,.06,'#d2c8ac',0,a);
    }
    card(wx,.043,wz,.35,.008,.35,'#334545');
    // One rear post keeps the front of the well open to the visitor.
    card(wx,.401,wz-.247,.052,.803,.048,'#745239');
    card(wx,.767,wz-.115,.062,.05,.405,'#a3774e');
    card(wx,.65,wz-.17,.033,.245,.027,'#79593a',.76);
    card(wx,.735,wz,.074,.075,.048,'#614732');
    rig=cut(well,'well',wx,0,wz,Math.PI/2,0);
  }
  rig.name='well-rim';
  stage.add(well,'well');

  function house(x,z,angle=0,inn=false,scale=1){
    if(inn)return; // The separate GLB assembly replaces this whole plot.
    const straw=scale<1;
    // Flat printed walls slot into two gables, under a creased roof. Rotate
    // the whole assembly together so the cut edges read from the path.
    const root=assembly(x,z,angle);
    // Keep the doorway taller than the traveller while narrowing the frontage.
    root.scale.set(.75,.865,.78).multiplyScalar(scale);
    const wood='#704631';
    for(const s of [-1,1]){
      card(x+s*.917,.5,z,.025,1,1.28,'#ecd8ac');
      card(x+s*.936,.516,z,.009,.023,1.24,wood);
      for(const k of [-1,1])card(x+s*.935,.52,z+k*.43,.012,1,.036,wood);
      for(let i=0;i<16;i++){
        const h=.38-Math.abs(i-7.5)*.0415;
        card(x+s*.919,.993+h*.5,z+(i-7.5)*.078,.027,h,.08,'#f0dcb5');
      }
      for(const v of [-.59,0,.59])card(x+.97*s,.51,z+v,.04,1.02,.062,wood);
      for(const y of [.09,.84])card(x+.97*s,y,z,.04,.06,1.22,wood);
      cut(root,'gable',x+s*.92,.002,z,-s*Math.PI/2,.09,s*Math.PI/2);
    }
    card(x,.5,z-.599,1.916,1,.022,'#f5e5bf');
    cut(root,'back',x,.004,z-.599,Math.PI/2,.14);
    card(x,.5,z+.599,1.916,1,.022,'#f5e5bf');
    for(const u of [-.91,-.32,.32,.91])card(x+u,.52,z+.61,.067,1.03,.064,wood);
    for(const y of [.08,.8,.97])card(x,y,z+.62,1.92,.067,.067,wood);
    card(x,.39,z+.626,.58,.78,.04,'#9d6038');
    for(let i=-2;i<3;i++)card(x+i*.11,.39,z+.656,.018,.75,.025,wood);
    for(const s of [-1,1]){
      const a=x+.615*s;
      card(a,.52,z+.65,.44,.45,.043,wood);
      card(a,.52,z+.675,.376,.38,.019,'#ffd58a');
      for(let j=-1;j<2;j++)card(a+j*.1,.52,z+.69,.019,.39,.02,wood);
      card(a,.52,z+.69,.39,.023,.02,wood);
    }
    cut(root,'facade',x,.011,z+.599,-Math.PI/2,.22);
    for(const s of [-1,1]){
      card(x,1.18,z+.414*s,2.24,.027,.951,straw?'#aa8c59':'#566067',.49*s);
      card(x,1.162,z+.414*s,2.26,.012,.967,'#f8dbad',.49*s);
      card(x,1.146,z+.414*s,2.27,.018,.973,'#563e34',.49*s);
      for(let i=-10;i<=10;i++)card(x+i*.108,1.196,z+.422*s,straw ? .044 : .013,.006,.949,straw?'#dbc187':'#959281',.49*s);
      card(x,.945,z+.848*s,2.29,.035,.022,'#413637');
      for(const u of [-1,1]){
        card(x+u*1.125,1.01,z+.856*s,.345,.064,.067,'#393644',0,0,u*.39);
        card(x+u*1.12,1.235,z+.414*s,.068,.082,.97,'#4b505c',s*.49);
      }
      for(let i=-4;i<5;i++)card(x+i*.22,.884,z+.726*s,.053,.079,.187,wood);
      if(straw){
        for(const h of [.22,.56,.78])card(x,1.438-h*.534,z+s*h,2.28,.026,.031,'#81653e',s*.49);
      }
      if(s>0)card(x,1.435,z,2.37,.098,.11,'#514b48');
      // The ridge follows the gables while each half opens along its own crease.
      const roof=cut(root,'roof',x,1.408,z,-s*.49,.59);
      roof.geometry.rotateX(-s*.49);
      roof.rotation.x=s*.49;
      roof.userData.ridge=true;
    }
    stage.add(root,'house');
  }
  for(const layout of houses)house(...layout);
  for(const layout of fences)fence(...layout);
  // Reed drying frames and stacked straw bales next to the courtyards.
  for(const [x,z] of bales){
    if(stock){
      const hay=placeStock(stock,'straw_rick',{x,z,stage,materials,kind:'straw',scale:.88});
      hay.scale.z=.59;
      continue;
    }
    for(let j=0;j<3;j++){
      const u=x+(j===2?0:j-.5)*.41,h=j===2?.364:.129;
      card(u,h,z,.404,.236,.32,'#deb061');
      for(const k of [-1,1]) card(u+k*.125,h,z,.024,.243,.326,'#936039');
    }
    const straw=assembly(x,z);
    straw.scale.setScalar(.8);
    cut(straw,'straw',x,0,z,(z<0?-1:1)*Math.PI/2,0);
    stage.add(straw,'straw');
  }
}
