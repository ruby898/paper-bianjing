import {REFLECT} from '../../paper/render/water.js';
import {stream,bank,shore,inletStart,inletEnd,creekSteps,inletSteps} from './terrain.js';

// Print each paper colour across both outlines at once. Winding them the
// same way keeps the confluence open, without a strip of bank across it.
export function printWater(ctx,line,rand,height){
  function outline(depth){
    ctx.beginPath();
    for(const side of [-1,1])for(let i=0;i<=creekSteps;i++){
      const z=side*(i*30/creekSteps-15);
      ctx.lineTo(bank(z,side)-side*depth,z);
    }
    ctx.closePath();
    const west=inletStart+Math.max(0,depth)*1.35;
    for(const side of [-1,1])for(let i=0;i<=inletSteps;i++){
      const t=side<0?i/inletSteps:1-i/inletSteps;
      const x=west+(inletEnd-west)*t;
      const shelf=1+.25*Math.sin(x*2+side)+.14*Math.cos(x*4.7);
      const sand=side>0 ? 1.5+1.24*Math.exp(-((x+11)**2)/3) : 1+1.6*Math.exp(-((x+4)**2));
      const offset=depth*(depth>0?shelf:sand);
      const z=shore(x,side)-side*offset;
      if(i===0 && side<0)ctx.moveTo(x,z);
      else ctx.lineTo(x,z);
    }
    ctx.closePath();
  }
  ctx.save();
  for(const [depth,ink] of [
    [-.16,'#949464'],[-.131,'#c4ae7b'],[-.075,'#93754f'],[-.05,'#ecd5ab'],
    [0,'#92c1ac'],[.09,'#75ada0'],[.26,'#64a19a'],[.48,'#599995'],
  ]){
    outline(depth);
    ctx.fillStyle=ink;
    ctx.fill();
  }
  outline(0);
  ctx.clip();
  for(let i=0;i<410;i++){
    const z=(rand()-.5)*height,x=bank(z,-1)+.09+rand()*(bank(z,1)-bank(z,-1)-.18), len=.06+rand()*.26;
    line(rand()<.5?'#f5f8d589':'#307a7b77',.012+rand()*.019,t=>[x+t*.55,z+.015*Math.sin(t*21)+t],0,len);
  }
  // Interrupt long open areas with low-contrast strokes along the bend.
  for(let i=0;i<238;i++){
    const x=inletStart+rand()*(inletEnd-inletStart);
    const z=shore(x,-1)+rand()*(shore(x,1)-shore(x,-1));
    const len=.12+rand()*.54;
    const tone=rand()<.56?'#e1f6d788':'#337c7e77';
    for(let j=0;j<(i%3===0?2:1);j++){
      line(tone,.012+rand()*.014,t=>[x+t+j*.12,z+.017*Math.sin(t*13+x)+.06*j],0,len/(1+j));
    }
  }
  ctx.restore();
}

// Feed the same planar reflection pass as the upstream book. The printed
// creek colour supplies coverage, so banks and paths stay dry at every zoom.
export function creekInk(material){
  REFLECT.count=0;
  for(let z=-13;z<=13;z+=2){
    REFLECT.cells.set([stream(z),z],2*REFLECT.count++);
  }
  for(let x=inletStart+.6;x<inletEnd;x+=1.5){
    for(let z=shore(x,-1)+.44;z<shore(x,1);z+=1.42)
      REFLECT.cells.set([x,z],2*REFLECT.count++);
  }
  const time={value:0};
  const paper=material.onBeforeCompile;
  const cacheKey=material.customProgramCacheKey();
  material.customProgramCacheKey=()=>cacheKey+'|creek';
  material.onBeforeCompile=shader=>{
    paper(shader);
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
        float wave=sin(48.*p.y+6.*p.x-3.5*uFlowTime)+.45*sin(89.*p.y-5.*p.x-5.*uFlowTime);
        vec4 projected=uReflMat*vec4(vPaperW,1.);
        vec2 uv=(projected.xy+uRefl.y*vec2(wave,.45*wave))/max(.001,projected.w);
        vec4 ink=texture2D(uReflTex,uv);
        vec3 mirror=ink.rgb/max(ink.a,.02)*vec3(.55,.82,.78);
        outgoingLight=mix(outgoingLight,mirror,uRefl.x*ink.a*creekMask*.68);
        outgoingLight+=creekMask*.04*smoothstep(.9,1.4,wave);
      }
      #include <opaque_fragment>
    `);
  };
  return {time};
}
