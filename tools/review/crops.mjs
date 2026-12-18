// Documentary extracts only. Coordinates refer to the unscaled source, including its mounting.
import { saveImage } from './evidence.mjs';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
const dir = fileURLToPath(new URL('../../doc/references/original/', import.meta.url));
const data = JSON.parse(await readFile(dir + 'regions.json'));
const source = fileURLToPath(new URL('../../../research/Alongtheriver_QingMing.jpg', import.meta.url));
if (createHash('sha1').update(await readFile(source)).digest('hex') !== data.sha1) throw Error('底图版本不符');
for (const [id,w,h] of [['01-01',1130,700],['01-02',5336,1770],['01-03',1040,700],['01-04',1420,875],['01-05',2730,1565],
    ['01-06',1770,1190],['01-07',1230,720],['01-08',840,730],
    ['02-01',2450,1700],['02-02',2900,1620],['02-03',2500,1240],['02-04',2550,1320]]) {
  const box=id==='01-01'?data.comparison:data.regions.find(r=>r.id===id).box;
  const [x,y,right,bottom]=box;
  const width=right-x, height=bottom-y;
  if (width!==w || height!==h || x<0 || y<0 ||
      right>data.size[0] || bottom>data.size[1]) throw Error('对照范围错误');
  await saveImage(dir+id+'.png',w,h,file=>execFileSync('sips', ['-c',String(height),String(width),'--cropOffset',String(y),String(x),
    '-s','format','png',source,'--out',file]));
}
