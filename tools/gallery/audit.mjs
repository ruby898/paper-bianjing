// Read-only asset census. Run with --json for the per-model report.
import {readFile,readdir,access} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {Box3,Vector3} from 'three';
import {createGLTFLoader} from '../../src/paper/core/gltf.js';
import {mergeCatalog,scripts} from './catalog.js';
import {points} from '../review/points.js';

const root=new URL('../../',import.meta.url);
const read=path=>readFile(new URL(path,root));
const catalog=JSON.parse(await read('tools/gallery/collection.json'));
const labels=mergeCatalog(JSON.parse(await read('tools/gallery/labels.json')),catalog);
const paths=(await readdir(new URL('public/',root),{recursive:true})).map(f=>f.replaceAll('\\','/')).filter(f=>f.endsWith('.glb')).sort();
assert.deepEqual(paths,Object.keys(labels).sort(),'模型包与登记不一致');
const library=[],fingerprints=new Map(),loader=createGLTFLoader();
let bytes=0;
for(const file of paths){
  const buf=await read('public/'+file);
  const script=catalog[file]?.script||scripts[file];
  if(file!=='traveller.glb'){
    assert.ok(script,file+' 缺少脚本');
    await access(new URL('tools/blender/'+script+'.py',root));
  }
  const {scene}=await loader.parseAsync(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.byteLength),'');
  scene.updateMatrixWorld(true);
  bytes+=buf.byteLength;
  assert.deepEqual(scene.children.map(n=>n.name).sort(),Object.keys(labels[file]).sort(),file);
  for(const node of scene.children){
    const key=file+'/'+node.name;
    const box=new Box3().setFromObject(node,true);
    const size=box.getSize(new Vector3()),scale=Math.max(...size.toArray());
    assert.ok(scale>0&&Number.isFinite(scale),key);
    // Position sets intentionally ignore colour, triangle order, split UVs, translation and uniform scale.
    const vertices=new Set(),v=new Vector3();
    let triangles=0,meshes=0;
    node.traverse(n=>{
      if(!n.isMesh)return;
      meshes++;
      const {attributes:{position},index}=n.geometry;
      assert.ok(!index || index.array.every(i=>i<position.count),key);
      triangles+=(index||position).count/3;
      for(let i=0;i<position.count;i++){
        v.fromBufferAttribute(position,i).applyMatrix4(n.matrixWorld).sub(box.min).multiplyScalar(1e4/scale);
        assert.ok(Number.isFinite(v.x+v.y+v.z),key);
        vertices.add(Math.round(v.x)*1e10+Math.round(v.y)*1e5+Math.round(v.z));
      }
    });
    assert.ok(triangles>0&&Number.isInteger(triangles),key);
    const shape=createHash('sha256').update([...vertices].sort((a,b)=>a-b).join(',')).digest('hex');
    if(!fingerprints.has(shape))fingerprints.set(shape,[]);
    fingerprints.get(shape).push(key);
    library.push({key,name:labels[file][node.name],point:catalog[file]?.items[node.name]?.point||points[key],script,meshes,triangles,shape});
  }
}
const shared=library.filter(a=>a.key.startsWith('shared/'));
const shapes=new Set(shared.map(a=>a.shape));
const duplicates=[...fingerprints.values()].filter(list=>list.length>1);
const summary={packages:paths.length,bytes,nodes:library.length,shared:shared.length,sharedShapes:shapes.size,
  triangles:library.reduce((n,a)=>n+a.triangles,0),duplicateGroups:duplicates.length};
console.log(JSON.stringify(process.argv.includes('--json')?{summary,duplicates,library}:summary,null,2));
assert.equal(shapes.size,shared.length,'共享库存在相同轮廓，请检查 --json 中的 duplicates');
