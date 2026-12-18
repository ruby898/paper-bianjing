import {paper} from './terrain.js';

// The mount only comes into view when fitting the whole scroll in Tab.
export function border(ctx,sheet,{openLeft=false}={}){
  const x0=sheet.x-sheet.width/2,z0=-sheet.height/2;
  const {left,right,top,bottom,trim}=paper;
  const clipLeft=openLeft?x0:left;
  const width=right-clipLeft,height=bottom-top;
  ctx.save();
  ctx.fillStyle='#dddcc0';
  ctx.beginPath();
  ctx.rect(x0,z0,sheet.width,sheet.height);
  ctx.rect(clipLeft,top,width,height);
  ctx.fill('evenodd');
  for(const d of [0,.055,trim]){
    ctx.lineWidth=d===0?.067:.018;
    ctx.strokeStyle=d===0?'#546445':'#958957';
    if(openLeft){
      ctx.beginPath();
      ctx.moveTo(x0,top-d);ctx.lineTo(right+d,top-d);
      ctx.lineTo(right+d,bottom+d);ctx.lineTo(x0,bottom+d);
      ctx.stroke();
    }else{
      ctx.strokeRect(left-d,top-d,width+d*2,height+d*2);
    }
  }
  ctx.beginPath();
  ctx.rect(x0+.08,z0+.08,sheet.width-.16,sheet.height-.16);
  ctx.rect(clipLeft-.2,top-.2,width+.4,height+.4);
  ctx.clip('evenodd');
  ctx.lineWidth=.013;
  ctx.strokeStyle='#88793520';
  for(const sign of [-1,1]){
    ctx.beginPath();
    for(let i=-sheet.width;i<sheet.width;i+=.41){
      ctx.moveTo(x0,i-sign*sheet.width/2);ctx.lineTo(x0+sheet.width,i+sign*sheet.width/2);
    }
    ctx.stroke();
  }
  ctx.restore();
}
