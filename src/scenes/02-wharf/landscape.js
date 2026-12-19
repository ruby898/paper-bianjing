import * as T from 'three';
import {mulberry32} from '../../paper/core/rng.js';
import {REFLECT} from '../../paper/render/water.js';
import {SEAM_X,WHARF_LEFT,wharfPaper,road,northBank,southBank} from './terrain.js';

const sheet={
  left:WHARF_LEFT-8,
  right:SEAM_X,
  width:SEAM_X-(WHARF_LEFT-8),
  height:80/3,
  px:3840,
  py:2048,
};

function drawRiverWater(ctx,rand){
  function riverPath(depth){
    ctx.beginPath();
    const xStart=-36.6+Math.max(0,-depth)*1.1;
    ctx.moveTo(xStart,9.95);
    for(let x=xStart;x>=WHARF_LEFT-.6;x-=.25){
      const shelf=1+.22*Math.sin(x*1.8)+.12*Math.cos(x*4.3);
      ctx.lineTo(x,northBank(x)+depth*shelf);
    }
    ctx.lineTo(WHARF_LEFT-.6,12);
    ctx.lineTo(xStart,12);
    ctx.closePath();
  }
  ctx.save();
  // Exact same 8-step bank-to-deep-water palette as Chapter 01 creek.js.
  for(const [depth,ink] of [
    [-.18,'#949464'],[-.14,'#c4ae7b'],[-.08,'#93754f'],[-.045,'#ecd5ab'],
    [0,'#aebfa9'],[.12,'#93b2a4'],[.32,'#7ca59e'],[.58,'#699b98'],
  ]){
    riverPath(depth);
    ctx.fillStyle=ink;
    ctx.fill();
  }
  riverPath(0);
  ctx.clip();
  // Hand-drawn current ripples matching creek.js tones and density.
  for(let i=0;i<520;i++){
    const x=WHARF_LEFT+rand()*(SEAM_X-WHARF_LEFT-1.4);
    const nb=northBank(x)+.35;
    const sb=x<-62.5 ? southBank(x)-.35 : 9.6;
    if(sb<=nb)continue;
    const z=nb+rand()*(sb-nb);
    const len=.16+rand()*.68;
    ctx.strokeStyle=rand()<.55?'#e1f6d788':'#337c7e77';
    ctx.lineWidth=.014+rand()*.016;
    ctx.beginPath();
    ctx.moveTo(x,z);
    ctx.quadraticCurveTo(x-len*.5,z+(rand()-.5)*.08,x-len,z);
    ctx.stroke();
  }
  ctx.restore();
}

function wharfPageMap(openLeft=false){
  const leftEdge=openLeft?WHARF_LEFT:WHARF_LEFT-8;
  const width=SEAM_X-leftEdge;
  const canvas=document.createElement('canvas');
  canvas.width=sheet.px;
  canvas.height=sheet.py;
  const ctx=canvas.getContext('2d');
  const rand=mulberry32(2024);

  const cx=(leftEdge+SEAM_X)/2;
  ctx.translate(canvas.width/2,canvas.height/2);
  ctx.scale(sheet.px/width,sheet.py/sheet.height);
  ctx.translate(-cx,0);

  // Base meadow tone matching Chapter 01 seamlessly at SEAM_X.
  ctx.fillStyle='#98af79';
  ctx.fillRect(leftEdge,-sheet.height/2,width,sheet.height);

  // Slanted cultivated field strips across the north margin (continuing fields.js visual language).
  // Keep x > -39.5 below z = -6.8 open earth so the seam lane between Chapter 01 oxen and 02-01 tea shed matches the original scroll!
  const fieldInks=['#96a868','#8fa468','#b0bb7b','#b2b77b','#9eae71','#88a36d'];
  for(let x=SEAM_X-.6;x>=WHARF_LEFT+2;x-=2.8){
    for(const z of [-8.4,-6.2]){
      if(x<-46 && z>-7.2)continue;
      if(x>-40.5 && z>-7.2)continue;
      ctx.save();
      ctx.translate(x-rand()*.6,z+(rand()-.5)*.4);
      ctx.rotate((rand()-.5)*.14);
      const fw=1.8+rand()*1.1, fh=1.4+rand()*.9;
      ctx.fillStyle=fieldInks[Math.floor(rand()*fieldInks.length)];
      ctx.fillRect(-fw/2,-fh/2,fw,fh);
      ctx.strokeStyle='#dacc9d';
      ctx.lineWidth=.042;
      ctx.strokeRect(-fw/2,-fh/2,fw,fh);
      ctx.strokeStyle='#556d4369';
      ctx.lineWidth=.055;
      for(let y=-fh/2+.16;y<fh/2-.1;y+=.18){
        ctx.beginPath();ctx.moveTo(-fw/2+.06,y);ctx.lineTo(fw/2-.06,y);ctx.stroke();
      }
      ctx.restore();
    }
  }

  // Warm compacted wharf earth & market terrace smoothly feathered into Chapter 01's meadow green at SEAM_X (no hard vertical seam!).
  const earthFade=ctx.createLinearGradient(SEAM_X,0,SEAM_X-2.8,0);
  earthFade.addColorStop(0,'#d4c79d00');
  earthFade.addColorStop(.55,'#d4c79dcc');
  earthFade.addColorStop(1,'#d4c79dff');
  ctx.fillStyle=earthFade;
  ctx.beginPath();
  ctx.moveTo(SEAM_X+.1,northBank(SEAM_X));
  for(let x=SEAM_X;x>=WHARF_LEFT;x-=.4)ctx.lineTo(x,northBank(x)+.2);
  for(let x=WHARF_LEFT;x<=SEAM_X+.1;x+=.4)ctx.lineTo(x,Math.max(-8.0,road(x)-4.8));
  ctx.closePath();
  ctx.fill();

  // Same 4500 watercolor mottles + 8000 fine grass strokes as Chapter 01 landscape.js!
  for(let i=0;i<4500;i++){
    ctx.fillStyle=rand()<.5?'#fbefd51a':'#7c934616';
    ctx.beginPath();
    ctx.ellipse(sheet.left+rand()*sheet.width,(rand()-.5)*sheet.height,.1+rand()*.64,rand()*.27,0,0,7);
    ctx.fill();
  }
  for(let i=0;i<8000;i++){
    const x=sheet.left+rand()*sheet.width, z=(rand()-.5)*sheet.height;
    ctx.strokeStyle=rand()<.5?'#74884955':'#fff6c6a0';
    ctx.lineWidth=.013;
    ctx.beginPath();ctx.moveTo(x-.03,z-.03);ctx.lineTo(x,z);ctx.lineTo(x+.02,z-.044);ctx.stroke();
  }

  ctx.lineCap='round';
  ctx.lineJoin='round';

    // Connect Chapter 01's lower-left trail smoothly into the east bank willow corner.
  const sideTrails=[
    [[SEAM_X+.1,7.8],[-36.1,7.6],[-37.1,6.8]],
    // Back market street seamlessly meeting Chapter 01's farm lane at SEAM_X.
    [[SEAM_X+.1,-1.8],[-37.4,-1.4],[-40.0,-1.8],[-44.2,-3.1],[-48.8,-4.5],
     [-54.8,-5.5],[-61.2,-5.7],[-65.8,-6.1],[-70.4,-6.3]],
    // Narrow seam lane separating Chapter 01 oxen (-33.4) from the 02-01 eastern tea shed & tethered horse (-36.4).
    [[-35.65,road(-35.65)],[-35.70,-2.6],[-35.85,-4.8],[-36.10,-6.6]],
    // Cross alleys linking main dock road and back market street.
    [[-40.5,road(-40.5)],[-40.6,-1.9]],
    [[-48.6,road(-48.6)],[-48.8,-4.5]],
    [[-56.8,road(-56.8)],[-56.8,-5.6]],
    [[-64.2,road(-64.2)],[-64.2,-5.9]],
  ];
  for(const tr of sideTrails){
    for(const [w,col] of [[.64,'#b6ae7d'],[.54,'#d7c79e'],[.42,'#e0d3b0']]){
      ctx.beginPath();
      for(const [x,z] of tr)ctx.lineTo(x,z);
      ctx.strokeStyle=col;
      ctx.lineWidth=w;
      ctx.stroke();
    }
  }
  // Wide bustling 02-01 diagonal market street (河口闹市斜街) framed between riverside tavern & continuous open shops!
  const marketStreet=[[-39.2,-.2],[-41.4,-1.5],[-44.2,-2.75],[-47.4,-4.05],[-50.8,-4.95]];
  for(const [w,col] of [[1.38,'#b6ae7d'],[1.22,'#dccca9'],[1.04,'#e5d8b8']]){
    ctx.beginPath();
    for(const [x,z] of marketStreet)ctx.lineTo(x,z);
    ctx.strokeStyle=col;
    ctx.lineWidth=w;
    ctx.stroke();
  }
  // Wide 02-02/02-03 North-South market street (南北向斜街：彩楼东侧与水榭/茶棚西侧之间，马车与扛包脚夫穿行)
  const nsStreet=[[-57.5,-.3],[-56.8,-4.2],[-55.5,-9.4]];
  for(const [w,col] of [[2.35,'#b6ae7d'],[2.10,'#dccca9'],[1.82,'#e5d8b8']]){
    ctx.beginPath();
    for(const [x,z] of nsStreet)ctx.lineTo(x,z);
    ctx.strokeStyle=col;
    ctx.lineWidth=w;
    ctx.stroke();
  }

  // Main north-bank road & towpath with pebble grain matching Chapter 01.
  for(let i=0;i<8;i++){
    ctx.beginPath();
    for(let x=SEAM_X+.2;x>=WHARF_LEFT;x-=.12){
      ctx.lineTo(x,road(x)+.02*Math.sin(x*17+i)+.025*Math.sin(x*5));
    }
    ctx.strokeStyle=i<2?'#beb17a':'#ebdec4';
    ctx.lineWidth=1.12-i*.016;
    ctx.stroke();
  }
  for(let i=0;i<1500;i++){
    const x=WHARF_LEFT+rand()*(SEAM_X-WHARF_LEFT), z=road(x)+(rand()-.5)*1.08;
    ctx.fillStyle=rand()<.5?'#cfaf7f88':'#fff2ccbd';
    ctx.fillRect(x,z,.018+rand()*.05,.015+rand()*.02);
  }

  // Bian River water using exact Chapter 01 palette.
  drawRiverWater(ctx,rand);

  // Simple timber-and-stone wharf landing steps along the north bank (02-01, 02-02, west of 02-03 pavilion).
  for(const [sx,sw] of [[-41.9,1.25],[-49.4,1.35],[-55.4,1.15],[-64.2,1.10]]){
    const sz=northBank(sx);
    ctx.save();
    ctx.translate(sx,sz-.08);
    ctx.rotate(Math.atan2(northBank(sx-.5)-northBank(sx+.5),-1));
    for(let i=0;i<4;i++){
      ctx.fillStyle=i%2?'#bfb189':'#cfc29a';
      ctx.fillRect(-sw/2,-0.32+i*.15,sw,.13);
      ctx.strokeStyle='#7a6a4e88';
      ctx.lineWidth=.02;
      ctx.strokeRect(-sw/2,-0.32+i*.15,sw,.13);
    }
    ctx.restore();
  }

  // South bank corner (02-04) with matching bank rim & grass strokes.
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(-58.5,11);
  for(let x=-58.5;x>=WHARF_LEFT-.5;x-=.25)ctx.lineTo(x,southBank(x));
  ctx.lineTo(WHARF_LEFT-.5,11);
  ctx.closePath();
  ctx.fillStyle='#98af79';
  ctx.fill();
  ctx.strokeStyle='#c4ae7b';
  ctx.lineWidth=.32;
  ctx.stroke();
  ctx.strokeStyle='#93754f';
  ctx.lineWidth=.10;
  ctx.stroke();
  ctx.restore();

  // Outer mount & trim on top, bottom, and (when closed) west end.
  const {left,top,bottom,trim}=wharfPaper;
  const x0=leftEdge, z0=-sheet.height/2;
  ctx.save();
  ctx.fillStyle='#dddcc0';
  ctx.beginPath();
  ctx.rect(x0,z0,width,sheet.height);
  ctx.rect(openLeft?left-.5:left,top,(SEAM_X-left)+(openLeft?1:.5),bottom-top);
  ctx.fill('evenodd');
  for(const d of [0,.055,trim]){
    ctx.lineWidth=d===0?.067:.018;
    ctx.strokeStyle=d===0?'#546445':'#958957';
    ctx.beginPath();
    if(openLeft){
      ctx.moveTo(SEAM_X+.2,top-d);ctx.lineTo(left-.2,top-d);
      ctx.moveTo(SEAM_X+.2,bottom+d);ctx.lineTo(left-.2,bottom+d);
    }else{
      ctx.moveTo(SEAM_X+.2,top-d);
      ctx.lineTo(left-d,top-d);
      ctx.lineTo(left-d,bottom+d);
      ctx.lineTo(SEAM_X+.2,bottom+d);
    }
    ctx.stroke();
  }
  ctx.restore();

  const tex=new T.CanvasTexture(canvas);
  tex.colorSpace=T.SRGBColorSpace;
  tex.anisotropy=4;
  return tex;
}

// Attach the exact same dynamic wave + reflection shader used on Chapter 01's creek.
function attachRiverInk(material){
  const time={value:0};
  const base=material.onBeforeCompile;
  const cacheKey=material.customProgramCacheKey();
  material.customProgramCacheKey=()=>cacheKey+'|wharf-river';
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
        float wave=sin(42.*p.y+5.*p.x-3.2*uFlowTime)+.45*sin(78.*p.y-4.*p.x-4.6*uFlowTime);
        vec4 projected=uReflMat*vec4(vPaperW,1.);
        vec2 uv=(projected.xy+uRefl.y*vec2(wave,.45*wave))/max(.001,projected.w);
        vec4 ink=texture2D(uReflTex,uv);
        vec3 mirror=ink.rgb/max(ink.a,.02)*vec3(.55,.82,.78);
        outgoingLight=mix(outgoingLight,mirror,uRefl.x*ink.a*creekMask*.62);
        outgoingLight+=creekMask*.04*smoothstep(.9,1.4,wave);
      }
      #include <opaque_fragment>
    `);
  };
  material.needsUpdate=true;
  return {time};
}

export function wharfLandscape(scene,materials,{openLeft=false}={}){
  const map=wharfPageMap(openLeft);
  const leftEdge=openLeft?WHARF_LEFT:WHARF_LEFT-8;
  const w=SEAM_X-leftEdge, h=120;
  map.repeat.set(1,h/sheet.height);
  map.offset.set(0,.5-map.repeat.y/2);
  const page=new T.Mesh(new T.PlaneGeometry(w,h),materials.paper({map,vary:false}));
  page.rotation.x=-Math.PI/2;
  page.position.set(leftEdge+w/2,0,0);
  page.receiveShadow=true;
  page.name='wharf-page';
  const river=attachRiverInk(page.material);
  scene.add(page);
  return {page,river};
}
