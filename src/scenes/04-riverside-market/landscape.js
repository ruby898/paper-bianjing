import * as T from 'three';
import {mulberry32} from '../../paper/core/rng.js';
import {REFLECT} from '../../paper/render/water.js';
import {
  MARKET_SEAM_X,MARKET_LEFT,RIVER_EXIT_X,marketPaper,
  northBank,southBank,road,
  T_JUNCTION_X,ditchCenter,ditchHalfWidth,DITCH_EAST_X,DITCH_WEST_X,DITCH_BRIDGE_X,DITCH_BRIDGE_WEST_X,
} from './terrain.js';

const sheet={
  height:80/3,
  px:4096,
  py:2048,
};

function drawRiverBend(ctx,rand){
  function riverPath(depth){
    ctx.beginPath();
    ctx.moveTo(MARKET_SEAM_X+.35,northBank(MARKET_SEAM_X)+depth);
    for(let x=MARKET_SEAM_X+.35;x>=RIVER_EXIT_X-.3;x-=.25){
      const shelf=1+.18*Math.sin(x*1.6)+.08*Math.cos(x*3.7);
      ctx.lineTo(x,northBank(x)+depth*shelf);
    }
    for(let x=RIVER_EXIT_X-.3;x<=MARKET_SEAM_X+.35;x+=.25){
      const shelf=1+.16*Math.cos(x*1.9);
      ctx.lineTo(x,southBank(x)-depth*shelf);
    }
    ctx.closePath();
  }
  ctx.save();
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
  for(let i=0;i<360;i++){
    const x=RIVER_EXIT_X+rand()*(MARKET_SEAM_X-RIVER_EXIT_X);
    const nb=northBank(x)+.28, sb=southBank(x)-.28;
    if(sb<=nb)continue;
    const z=nb+rand()*(sb-nb);
    const len=.16+rand()*.55;
    const slope=(southBank(x-.5)-southBank(x+.5));
    ctx.strokeStyle=rand()<.55?'#e1f6d782':'#337c7e70';
    ctx.lineWidth=.014+rand()*.014;
    ctx.beginPath();
    ctx.moveTo(x,z);
    ctx.quadraticCurveTo(x-len*.5,z+slope*len*.22+(rand()-.5)*.12,x-len,z+slope*len*.4);
    ctx.stroke();
  }
  ctx.restore();
}

function drawDrainageDitch(ctx){
  // Organic, irregular hand-painted Song drainage ditch (不规则自然曲折浅水沟与木护坡)
  ctx.save();
  const x0=DITCH_WEST_X, x1=DITCH_EAST_X;
  function ditchPoly(pad){
    ctx.beginPath();
    const steps=120;
    for(let i=0;i<=steps;i++){
      const t=i/steps;
      const x=x0+(x1-x0)*t;
      const z=ditchCenter(x)-Math.max(0,ditchHalfWidth(x)+pad);
      i?ctx.lineTo(x,z):ctx.moveTo(x,z);
    }
    for(let i=steps;i>=0;i--){
      const t=i/steps;
      const x=x0+(x1-x0)*t;
      const z=ditchCenter(x)+Math.max(0,ditchHalfWidth(x)+pad);
      ctx.lineTo(x,z);
    }
    ctx.closePath();
  }

  for(const [pad,col] of [
    [.15,'#a6956c'],[.09,'#8e754f'],[.03,'#cbb992'],
    [0,'#7faea1'],[-.06,'#679a91'],[-.12,'#5b8f89'],
  ]){
    ditchPoly(pad);
    ctx.fillStyle=col;
    ctx.fill();
  }

  // Subtle hand-drawn water ripples inside the irregular ditch
  ditchPoly(-.02);
  ctx.save();
  ctx.clip();
  ctx.strokeStyle='#dcefd677';
  ctx.lineWidth=.016;
  for(let x=x0+.35;x<x1-.35;x+=.55){
    const cz=ditchCenter(x)+.04*Math.sin(x*5.1);
    ctx.beginPath();
    ctx.moveTo(x,cz);
    ctx.quadraticCurveTo(x+.18,cz+.03,x+.36,cz-.01);
    ctx.stroke();
  }
  ctx.restore();

  // Irregular weathered wooden bank stakes along the curving ditch edges (skipping both bridge openings)
  ctx.fillStyle='#5c452c';
  for(let x=x0+.3;x<=x1-.3;x+=.62+.12*Math.sin(x*3.3)){
    if(Math.abs(x-DITCH_BRIDGE_X)<.78 || Math.abs(x-DITCH_BRIDGE_WEST_X)<.78)continue;
    const cz=ditchCenter(x), hw=ditchHalfWidth(x);
    ctx.fillRect(x-.025,cz-hw-.07,.05,.08);
    ctx.fillRect(x+.04,cz+hw-.01,.05,.08);
  }
  ctx.restore();
}

function marketPageMap(openLeft=false){
  const leftEdge=openLeft?MARKET_LEFT:MARKET_LEFT-8;
  const width=MARKET_SEAM_X-leftEdge;
  const canvas=document.createElement('canvas');
  canvas.width=sheet.px;
  canvas.height=sheet.py;
  const ctx=canvas.getContext('2d');
  const rand=mulberry32(4041);

  const cx=(leftEdge+MARKET_SEAM_X)/2;
  ctx.translate(canvas.width/2,canvas.height/2);
  ctx.scale(sheet.px/width,sheet.py/sheet.height);
  ctx.translate(-cx,0);

  // Seamless warm compacted market earth matching Ch03 west boundary (z: -7.8..+9.4 at seam, ZERO vertical seam!).
  ctx.fillStyle='#98af79';
  ctx.fillRect(leftEdge,-sheet.height/2,width,sheet.height);
  ctx.fillStyle='#d4c79d';
  ctx.fillRect(leftEdge,-7.8,width,17.2);

  // Subtle green garden / willow-grove tint along north & south courtyard edges, faded in smoothly west of seam
  const northGarden=ctx.createLinearGradient(0,-8.5,0,-6.4);
  northGarden.addColorStop(0,'#9ab078cc');
  northGarden.addColorStop(1,'#9ab07800');
  ctx.fillStyle=northGarden;
  ctx.fillRect(leftEdge,-8.5,width-2.2,2.2);

  const southGarden=ctx.createLinearGradient(0,8.5,0,6.6);
  southGarden.addColorStop(0,'#9ab078b0');
  southGarden.addColorStop(1,'#9ab07800');
  ctx.fillStyle=southGarden;
  ctx.fillRect(leftEdge,6.5,width-2.2,2.1);

  // Paper mottles & subtle grass strokes
  for(let i=0;i<4200;i++){
    ctx.fillStyle=rand()<.52?'#fbefd51c':'#7c934614';
    ctx.beginPath();
    ctx.ellipse(leftEdge+rand()*width,(rand()-.5)*sheet.height,.12+rand()*.68,rand()*.26,0,0,7);
    ctx.fill();
  }
  for(let i=0;i<5000;i++){
    const x=leftEdge+rand()*width, z=(rand()-.5)*sheet.height;
    ctx.strokeStyle=rand()<.55?'#85995d28':'#b3be8430';
    ctx.lineWidth=.014+rand()*.012;
    ctx.beginPath();
    ctx.moveTo(x,z);
    ctx.lineTo(x+(rand()-.5)*.08,z-.06-rand()*.09);
    ctx.stroke();
  }

  // Draw ALL road outer edges FIRST, then ALL inner road fills SECOND so T-junctions & plazas
  // merge seamlessly with ZERO rounded brown rings cutting across the pavement!
  // East riverside half (x >= -108.5) is a narrower authentic Song street; west pure-land half widens.
  const eastRoadPts=[], westRoadPts=[];
  for(let x=MARKET_SEAM_X+.4;x>=-109.0;x-=.5)eastRoadPts.push([x,road(x)]);
  for(let x=-108.5;x>=MARKET_LEFT-.4;x-=.5)westRoadPts.push([x,road(x)]);
  const roads=[
    // Narrower authentic Song E-W street (no longer overly wide!)
    {pts:eastRoadPts,w0:2.75,w1:2.25,col:'#e5dac0'},
    {pts:westRoadPts,w0:2.90,w1:2.35,col:'#e5dac0'},
    // 04-05 / 04-06 Continuous SW->NE Cross-Street running straight from SOUTH border -> ox-cart -> junction -> wheelwright -> NORTH border!
    {pts:[[T_JUNCTION_X-3.8,9.6],[T_JUNCTION_X-2.3,4.2],[T_JUNCTION_X,road(T_JUNCTION_X)],[T_JUNCTION_X+0.85,-2.4],[T_JUNCTION_X+1.75,-6.0],[T_JUNCTION_X+2.55,-9.6]],w0:2.70,w1:2.20,col:'#e4d9bf'},
    // 04-07 Mansion gate forecourt apron & open square widening
    {pts:[[-120.0,0.5],[-122.8,-1.1],[-125.4,0.5]],w0:3.2,w1:2.65,col:'#e4d8be'},
    {pts:[[-122.4,-1.2],[-122.4,-4.4]],w0:2.1,w1:1.65,col:'#e3d8be'},
    // 04-08 NW city-wall cross-road passing cleanly over the 2nd small arch bridge (x = -129.6)
    {pts:[[-129.6,3.4],[-129.6,0.7],[-129.6,-2.65],[-130.6,-6.2],[-131.6,-9.4]],w0:2.1,w1:1.65,col:'#e3d8be'},
  ];
  ctx.save();
  ctx.lineCap='round';ctx.lineJoin='round';
  for(const r of roads){
    ctx.strokeStyle='#cbb890';ctx.lineWidth=r.w0;
    ctx.beginPath();
    r.pts.forEach(([x,z],i)=>i?ctx.lineTo(x,z):ctx.moveTo(x,z));
    ctx.stroke();
  }
  for(const r of roads){
    ctx.strokeStyle=r.col;ctx.lineWidth=r.w1;
    ctx.beginPath();
    r.pts.forEach(([x,z],i)=>i?ctx.lineTo(x,z):ctx.moveTo(x,z));
    ctx.stroke();
  }
  ctx.restore();

  // Broken wheel tracks keep the two cart lanes legible across the market square.
  const wear=mulberry32(407);
  for(const side of [-1,1]){
    for(let u=MARKET_LEFT+.25;u<-108;u+=.7+wear()*1.4){
      const length=.4+wear()*1.65;
      ctx.beginPath();
      for(let v=0;v<length;v+=.1){
        const x=u+v;
        ctx.lineTo(x,road(x)+side*.36+.12*Math.sin(x*1.2)+wear()*.025);
      }
      ctx.lineWidth=.025+wear()*.035;
      ctx.strokeStyle='#90643429';
      ctx.stroke();
    }
  }
  // Draw Bian River bend (exits north by x = -110.6) & Mansion drainage ditch
  drawRiverBend(ctx,rand);
  drawDrainageDitch(ctx);

  // Outer scroll mount & trim
  const {left,top,bottom,trim}=marketPaper;
  const x0=leftEdge, z0=-sheet.height/2;
  ctx.save();
  ctx.fillStyle='#dddcc0';
  ctx.beginPath();
  ctx.rect(x0,z0,width,sheet.height);
  ctx.rect(openLeft?left-.5:left,top,(MARKET_SEAM_X-left)+(openLeft?1:.5),bottom-top);
  ctx.fill('evenodd');
  for(const d of [0,.055,trim]){
    ctx.lineWidth=d===0?.067:.018;
    ctx.strokeStyle=d===0?'#546445':'#958957';
    ctx.beginPath();
    if(openLeft){
      ctx.moveTo(MARKET_SEAM_X+.2,top-d);ctx.lineTo(left-.2,top-d);
      ctx.moveTo(MARKET_SEAM_X+.2,bottom+d);ctx.lineTo(left-.2,bottom+d);
    }else{
      ctx.moveTo(MARKET_SEAM_X+.2,top-d);
      ctx.lineTo(left-d,top-d);
      ctx.lineTo(left-d,bottom+d);
      ctx.lineTo(MARKET_SEAM_X+.2,bottom+d);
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
  material.customProgramCacheKey=()=>cacheKey+'|market-river';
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
        float wave=sin(40.*p.y+5.*p.x-3.1*uFlowTime)+.42*sin(74.*p.y-4.*p.x-4.3*uFlowTime);
        vec4 projected=uReflMat*vec4(vPaperW,1.);
        vec2 uv=(projected.xy+uRefl.y*vec2(wave,.42*wave))/max(.001,projected.w);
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

export function marketLandscape(scene,materials,{openLeft=false}={}){
  const map=marketPageMap(openLeft);
  const leftEdge=openLeft?MARKET_LEFT:MARKET_LEFT-8;
  const w=MARKET_SEAM_X-leftEdge, h=120;
  map.repeat.set(1,h/sheet.height);
  map.offset.set(0,.5-map.repeat.y/2);
  const page=new T.Mesh(new T.PlaneGeometry(w,h),materials.paper({map,vary:false}));
  page.rotation.x=-Math.PI/2;
  page.position.set(leftEdge+w/2,0,0);
  page.receiveShadow=true;
  page.name='riverside-market-page';
  const river=attachRiverInk(page.material);
  scene.add(page);
  return {page,river};
}
