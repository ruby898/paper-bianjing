import {mulberry32} from '../../paper/core/rng.js';
import {stream} from './terrain.js';

// Fixed ink on the sheet behind the raised cards. All measurements are in
// scene units so the banks, furrows and paths meet at the same places.
// 76.8 texels per unit, same density as the opening square. Reserve a
// border on all four sides without allocating the empty half of a square.
export const sheet={x:-12,width:50,height:80/3,px:3840,py:2048};
export function fields(ctx,line){
  const rand=mulberry32(1701);
  const inks=['#96a868','#8fa468','#b0bb7b','#b2b77b','#9eae71','#88a36d'];
  function plot(x,z,w,h,angle){
    ctx.save();
    ctx.translate(x,z);
    ctx.rotate(angle);
    const skew=.1+rand()*.22;
    const edge=t=>skew*t+.038*Math.sin(t*4+x);
    ctx.beginPath();
    for(let i=0;i<=12;i++){
      const t=h*(i/12-.5);
      ctx.lineTo(-w/2+edge(t),t);
    }
    for(let i=12;i>=0;i--){
      const t=h*(i/12-.5);
      ctx.lineTo(w/2+edge(t),t);
    }
    ctx.closePath();
    ctx.fillStyle=inks[Math.floor(rand()*inks.length)];
    ctx.fill();
    ctx.strokeStyle='#dacc9d';
    ctx.lineWidth=.042;
    ctx.stroke();
    ctx.clip();
    const cross=rand()<.41;
    const rows=cross?w:h;
    const length=cross?h:w;
    for(let j=-rows/2+.07;j<rows/2;j+=.14){
      const row=t=>cross?[j+edge(t),t]:[t,j+.022*Math.sin(t*4+z)];
      line('#556d4369',.082,row,-length,length);
      line('#e0e4a85e',.024,row,-length,length);
      for(let t=-length*.5;t<length*.5;t+=.09+rand()*.075){
        const [u,v]=row(t);
        ctx.fillStyle=rand()<.5?'#d3d990a6':'#6c844db0';
        ctx.fillRect(u,v,.044,.036);
      }
    }
    ctx.restore();
  }

  // Alternating terraces, with broad headlands between them. Leave the
  // near bank clear for reeds and skip a patch here and there for pasture.
  for(const side of [-1,1]){
    for(let row=0;row<3;row++){
      const z=side*(5.95+row*2.08);
      for(let x=-21;x<21;){
        const w=1.2+rand()*2.35;
        const cx=x+w*.5, cz=z+.34*Math.sin(cx*.79+side);
        if(Math.abs(cx-stream(cz))>1.1+w*.5 && rand()>.16)
          plot(cx,cz,w,1.39+rand()*.4,.22*Math.cos(cx*.79+side)*side);
        x+=w+.24+rand()*.25;
      }
    }
  }
  for(const [x,z,w,h,a] of [
    [7.07,-4.68,2.16,1.32,.11],[8.91,-3.19,1.34,1.02,-.11],[9.29,3.31,1.18,1.51,.13],[6.63,1.74,1.42,.72,.1],[-8.71,-3.98,2.22,1.15,-.17],
    [7.19,2.99,1.38,.72,.12]]){
    plot(x,z,w,h,a);
  }
  for(const z of [-8.36,7.98,6.12]){
    for(let x=-35.5;x< -21;){
      const w=1.42+rand()*1.92;
      plot(x+w/2,z+rand()*.19,w,1.44,.13*Math.cos(x));
      x+=w+.21;
    }
  }
  for(const [x,z,w,h,a] of [[-32.88,-7.52,3.5,1.18,-.14],[-30.4,-7.8,1.24,1.41,.15],
    [-29.75,-5.64,1.86,2.46,.16],[-27.74,-5.71,1.69,1.87,.12],[-26.1,-5.84,1.28,1.07,-.24],
    [-32.65,-3.22,2.45,1.12,.17],[-31.34,-3.67,1.21,1.3,.16],[-34.06,-1.43,1.39,1.42,.08],
    [-32.73,-.57,1.02,1.03,-.14],[-19.81,-3.64,2.44,1.41,.19],
    [-32.06,4.18,2.98,1.32,-.14]])
    plot(x,z,w,h,a);
}
