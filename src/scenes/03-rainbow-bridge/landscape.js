import * as T from 'three';
import {mulberry32} from '../../paper/core/rng.js';
import {REFLECT} from '../../paper/render/water.js';
import {
  BRIDGE_SEAM_X,BRIDGE_LEFT,bridgePaper,
  northBank,southBank,road,bridgeToWorld,BRIDGE_HALF_LEN,
} from './terrain.js';

const sheet={
  left:BRIDGE_LEFT-8,
  right:BRIDGE_SEAM_X,
  width:BRIDGE_SEAM_X-(BRIDGE_LEFT-8),
  height:80/3,
  px:3072,
  py:2048,
};

function drawRiverWater(ctx,rand){
  function riverPath(depth){
    ctx.beginPath();
    ctx.moveTo(BRIDGE_SEAM_X+.3,northBank(BRIDGE_SEAM_X)+depth);
    for(let x=BRIDGE_SEAM_X+.3;x>=BRIDGE_LEFT-.6;x-=.25){
      const shelf=1+.2*Math.sin(x*1.7)+.1*Math.cos(x*4.1);
      ctx.lineTo(x,northBank(x)+depth*shelf);
    }
    for(let x=BRIDGE_LEFT-.6;x<=BRIDGE_SEAM_X+.3;x+=.25){
      const shelf=1+.18*Math.cos(x*1.9);
      ctx.lineTo(x,southBank(x)-depth*shelf);
    }
    ctx.closePath();
  }
  ctx.save();
  for(const [depth,ink] of [
    [-.18,'#949464'],[-.14,'#c4ae7b'],[-.08,'#93754f'],[-.045,'#ecd5ab'],
    [0,'#92c1ac'],[.12,'#75ada0'],[.32,'#64a19a'],[.58,'#599995'],
  ]){
    riverPath(depth);
    ctx.fillStyle=ink;
    ctx.fill();
  }
  riverPath(0);
  ctx.clip();
  // Turbulent swirling currents & ripples under and east of Rainbow Bridge (原画 03-02 涡旋急流)
  for(let i=0;i<420;i++){
    const x=BRIDGE_LEFT+rand()*(BRIDGE_SEAM_X-BRIDGE_LEFT);
    const nb=northBank(x)+.32, sb=southBank(x)-.32;
    if(sb<=nb)continue;
    const z=nb+rand()*(sb-nb);
    const len=.16+rand()*.62;
    ctx.strokeStyle=rand()<.55?'#e1f6d788':'#337c7e77';
    ctx.lineWidth=.014+rand()*.016;
    ctx.beginPath();
    ctx.moveTo(x,z);
    ctx.quadraticCurveTo(x-len*.5,z+(rand()-.5)*.14,x-len,z);
    ctx.stroke();
  }
  // Eddy whorls under the arch & approaching barge channel
  for(let i=0;i<26;i++){
    const x=-75.6-rand()*11, z=-1.5+rand()*4.5;
    if(z<=northBank(x)+.4 || z>=southBank(x)-.4)continue;
    const r=.14+rand()*.22;
    ctx.strokeStyle='#e1f6d766';
    ctx.lineWidth=.018;
    ctx.beginPath();
    ctx.arc(x,z,r,rand()*3,rand()*3+3.4);
    ctx.stroke();
  }
  ctx.restore();
}

function bridgePageMap(openLeft=false){
  const leftEdge=openLeft?BRIDGE_LEFT:BRIDGE_LEFT-8;
  const width=BRIDGE_SEAM_X-leftEdge;
  const canvas=document.createElement('canvas');
  canvas.width=sheet.px;
  canvas.height=sheet.py;
  const ctx=canvas.getContext('2d');
  const rand=mulberry32(3031);

  const cx=(leftEdge+BRIDGE_SEAM_X)/2;
  ctx.translate(canvas.width/2,canvas.height/2);
  ctx.scale(sheet.px/width,sheet.py/sheet.height);
  ctx.translate(-cx,0);

  // Seamless base meadow + warm compacted market earth matching Chapter 02 west end.
  ctx.fillStyle='#98af79';
  ctx.fillRect(leftEdge,-sheet.height/2,width,sheet.height);

  // Compacted warm earth across bustling north & south bridgehead market zones,
  // feathered smoothly into Chapter 02's green south bank at BRIDGE_SEAM_X (no vertical seam!).
  ctx.fillStyle='#d4c79d';
  ctx.fillRect(leftEdge,-7.8,width,12.2);
  const southFade=ctx.createLinearGradient(BRIDGE_SEAM_X,0,BRIDGE_SEAM_X-2.8,0);
  southFade.addColorStop(0,'#d4c79d00');
  southFade.addColorStop(.55,'#d4c79dcc');
  southFade.addColorStop(1,'#d4c79dff');
  ctx.fillStyle=southFade;
  ctx.fillRect(leftEdge,4.4,width,5.0);

  // Watercolor paper mottles & subtle grass strokes on outer margins.
  for(let i=0;i<3200;i++){
    ctx.fillStyle=rand()<.5?'#fbefd51a':'#7c934616';
    ctx.beginPath();
    ctx.ellipse(leftEdge+rand()*width,(rand()-.5)*sheet.height,.1+rand()*.60,rand()*.25,0,0,7);
    ctx.fill();
  }
  for(let i=0;i<4800;i++){
    const x=leftEdge+rand()*width, z=(rand()-.5)*sheet.height;
    ctx.strokeStyle=rand()<.55?'#768e5038':'#a9b67844';
    ctx.lineWidth=.014+rand()*.012;
    ctx.beginPath();
    ctx.moveTo(x,z);
    ctx.lineTo(x+(rand()-.5)*.08,z-.06-rand()*.10);
    ctx.stroke();
  }

  // North-bank approach road (from seam -> north bridgehead) and southwest market avenue.
  const nEnd=bridgeToWorld(-BRIDGE_HALF_LEN,0);
  const sEnd=bridgeToWorld(BRIDGE_HALF_LEN,0);
  const strokeRoad=(pts,w0,w1,col)=>{
    ctx.save();
    ctx.lineCap='round';ctx.lineJoin='round';
    for(const [w,c] of [[w0,'#cbb890'],[w1,col]]){
      ctx.strokeStyle=c;ctx.lineWidth=w;
      ctx.beginPath();
      pts.forEach(([x,z],i)=>i?ctx.lineTo(x,z):ctx.moveTo(x,z));
      ctx.stroke();
    }
    ctx.restore();
  };
  const northPts=[];
  for(let x=BRIDGE_SEAM_X+.3;x>=nEnd.x;x-=.5)northPts.push([x,road(x)]);
  northPts.push([nEnd.x,nEnd.z]);
  strokeRoad(northPts,2.45,2.05,'#e5dac0');

  // Southwest bridgehead market plaza & westward avenue (03-05).
  const swPts=[[sEnd.x,sEnd.z]];
  for(let x=sEnd.x-.4;x>=BRIDGE_LEFT-.5;x-=.5)swPts.push([x,road(x)]);
  strokeRoad(swPts,3.4,2.85,'#e5dac0');

  // South-east waterfront lane connecting south bridgehead to 03-06 open taverns.
  strokeRoad([[sEnd.x,sEnd.z],[-82.1,6.6],[-76.6,7.4],[-70.6,7.9]],2.2,1.8,'#dfd2b4');

  // Draw Bian River over the earth base.
  drawRiverWater(ctx,rand);

  // North-bank stone-block masonry abutment pad right under the arch (03-02 条石护岸).
  ctx.save();
  ctx.fillStyle='#b9ae95';
  ctx.strokeStyle='#6e6250';
  ctx.lineWidth=.04;
  ctx.fillRect(-81.8,-3.25,4.8,.52);
  ctx.strokeRect(-81.8,-3.25,4.8,.52);
  ctx.restore();

  // Outer mount & trim on top, bottom, and (when closed) west end.
  const {left,top,bottom,trim}=bridgePaper;
  const x0=leftEdge, z0=-sheet.height/2;
  ctx.save();
  ctx.fillStyle='#dddcc0';
  ctx.beginPath();
  ctx.rect(x0,z0,width,sheet.height);
  ctx.rect(openLeft?left-.5:left,top,(BRIDGE_SEAM_X-left)+(openLeft?1:.5),bottom-top);
  ctx.fill('evenodd');
  for(const d of [0,.055,trim]){
    ctx.lineWidth=d===0?.067:.018;
    ctx.strokeStyle=d===0?'#546445':'#958957';
    ctx.beginPath();
    if(openLeft){
      ctx.moveTo(BRIDGE_SEAM_X+.2,top-d);ctx.lineTo(left-.2,top-d);
      ctx.moveTo(BRIDGE_SEAM_X+.2,bottom+d);ctx.lineTo(left-.2,bottom+d);
    }else{
      ctx.moveTo(BRIDGE_SEAM_X+.2,top-d);
      ctx.lineTo(left-d,top-d);
      ctx.lineTo(left-d,bottom+d);
      ctx.lineTo(BRIDGE_SEAM_X+.2,bottom+d);
    }
    ctx.stroke();
  }
  ctx.restore();

  const tex=new T.CanvasTexture(canvas);
  tex.colorSpace=T.SRGBColorSpace;
  tex.anisotropy=4;
  return tex;
}

function attachRiverInk(material){
  const time={value:0};
  const base=material.onBeforeCompile;
  const cacheKey=material.customProgramCacheKey();
  material.customProgramCacheKey=()=>cacheKey+'|bridge-river';
  material.onBeforeCompile=shader=>{
    base(shader);
    Object.assign(shader.uniforms,REFLECT.uniforms,{uFlowTime:time});
    shader.fragmentShader=`
      uniform float uFlowTime;
      uniform mat4 uReflMat;
      uniform sampler2D uReflTex;
      uniform vec4 uRefl;
    `+shader.fragmentShader.replace('#include <opaque_fragment>',`
      float creekMask=smoothstep(.028,.125,diffuseColor.b-diffuseColor.r);
      if(creekMask>0.0){
        vec2 p=vPaperW.xz;
        float wave=sin(42.*p.y+5.*p.x-3.5*uFlowTime)+.45*sin(78.*p.y-4.*p.x-4.9*uFlowTime);
        vec4 projected=uReflMat*vec4(vPaperW,1.);
        vec2 uv=(projected.xy+uRefl.y*vec2(wave,.45*wave))/max(.001,projected.w);
        vec4 ink=texture2D(uReflTex,uv);
        vec3 mirror=ink.rgb/max(ink.a,.02)*vec3(.55,.82,.78);
        outgoingLight=mix(outgoingLight,mirror,uRefl.x*ink.a*creekMask*.62);
        outgoingLight+=creekMask*.045*smoothstep(.9,1.4,wave);
      }
      #include <opaque_fragment>
    `);
  };
  material.needsUpdate=true;
  return {time};
}

export function bridgeLandscape(scene,materials,{openLeft=false}={}){
  const map=bridgePageMap(openLeft);
  const leftEdge=openLeft?BRIDGE_LEFT:BRIDGE_LEFT-8;
  const w=BRIDGE_SEAM_X-leftEdge, h=120;
  map.repeat.set(1,h/sheet.height);
  map.offset.set(0,.5-map.repeat.y/2);
  const page=new T.Mesh(new T.PlaneGeometry(w,h),materials.paper({map,vary:false}));
  page.rotation.x=-Math.PI/2;
  page.position.set(leftEdge+w/2,0,0);
  page.receiveShadow=true;
  page.name='rainbow-bridge-page';
  const river=attachRiverInk(page.material);
  scene.add(page);
  return {page,river};
}
