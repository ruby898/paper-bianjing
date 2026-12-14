import {randomUUID} from 'node:crypto';
import {readFile,rename,unlink} from 'node:fs/promises';
import {crc32,inflateSync} from 'node:zlib';

// A cancelled render must leave the previous comparison intact. The two
// producers here (sips and canvas) write non-interlaced PNGs.
export function checkImage(png,width,height){
  if(png.length<45 || png.toString('hex',0,8)!=='89504e470d0a1a0a' ||
      png.toString('ascii',12,16)!=='IHDR' || png.readUInt32BE(8)!==13 ||
      png.readUInt32BE(16)!==width || png.readUInt32BE(20)!==height)
    throw Error('对照图格式或尺寸错误');
  const channels=({2:3,6:4})[png[25]];
  if(!channels || png[24]!==8 || png[28]!==0)throw Error('对照图像素格式错误');
  const data=[];
  for(let p=8;p+12<=png.length;){
    const n=png.readUInt32BE(p),type=png.toString('ascii',p+4,p+8);
    if(p+12+n>png.length)break;
    if(crc32(png.subarray(p+4,p+8+n))!==png.readUInt32BE(p+8+n))throw Error('对照图校验失败');
    if(type==='IDAT')data.push(png.subarray(p+8,p+8+n));
    p+=12+n;
    if(type==='IEND' && p===png.length && !n && data.length){
      const size=(1+width*channels)*height;
      if(inflateSync(Buffer.concat(data),{maxOutputLength:size}).length===size)return;
    }
  }
  throw Error('对照图不完整');
}

export async function saveImage(output,width,height,produce){
  const tmp=output+'.'+randomUUID()+'.png';
  try{
    await produce(tmp);
    checkImage(await readFile(tmp),width,height);
    await rename(tmp,output);
  }finally{
    await unlink(tmp).catch(e=>{if(e.code!=='ENOENT')throw e});
  }
}
