// Local evidence only. Vite applies this camera override to the review server,
// leaving the production app, models, lighting and scene layout untouched.
import { saveImage } from './evidence.mjs';
import { createServer } from 'vite';
import { randomUUID } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { buffer } from 'node:stream/consumers';
import { fileURLToPath } from 'node:url';

process.chdir(fileURLToPath(new URL('../../', import.meta.url)));
import {shots} from './shots.js';
const origin = 'http://127.0.0.1:53619';
const token = randomUUID();
const page = (await readFile('index.html', 'utf8'))
  .replace('/src/main.js', '/tools/review/frames.js')
  .replace('<body>', '<body data-token="' + token + '">');
const reviewView = `
    player.group.visible=false;
    const shot=(${JSON.stringify(shots)})[document.body.dataset.shot];
    if(shot.unfold)stage.setOverview(true);
    const {x,z,distance,fov}=shot;
    const pitch=shot.pitch*Math.PI/180;
    camera.fov=fov;
    const yaw=(shot.yaw??0)*Math.PI/180;
    const radial=distance*Math.cos(pitch);
    camera.position.set(x+radial*Math.sin(yaw),distance*Math.sin(pitch),z+radial*Math.cos(yaw));
    camera.lookAt(x,0,z);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    post.enabled=false;
    const hudEl=document.querySelector('#overview-hud');
    if(hudEl)hudEl.hidden=true;
`;
const server = await createServer({
  server: { host:'127.0.0.1', port:53619, strictPort:true, cors:false, hmr:false },
  plugins: [{
    name:'local-review',
    transform(code,id) {
      if (!id.endsWith('/src/main.js')) return;
      for(const key of ['post.enabled=!view.overview;','let motionTime=0;',"matchMedia('(prefers-reduced-motion: reduce)')"])
        if(!code.includes(key))throw Error('取景接口已变更 '+key);
      return code.replace('post.enabled=!view.overview;',reviewView)
        .replace('lost || document.hidden','lost')
        .replace('scroll.ensureLoaded(player.position.x,true);','')
        .replace("matchMedia('(prefers-reduced-motion: reduce)')",'{matches:false}')
        .replace('let motionTime=0;', `const feet=(${JSON.stringify(shots)})[document.body.dataset.shot]?.feet;
          const chapter=Number(document.body.dataset.shot.slice(0,2));
          while(scroll.segmentCount<chapter){
            if(!await scroll.ensureLoaded(0,true))throw Error('取景章节加载失败');
          }
          if(feet)player.teleport(...feet);let motionTime=0;`);
    },
    configureServer(vite) {
      vite.middlewares.use(async (req, res, next) => {
        const id = Object.keys(shots).find(key=>req.url==='/'+shots[key].page+'.html');
        if (id) {
          res.setHeader('Content-Type', 'text/html;charset=utf-8');
          return res.end(page.replace('<body ', '<body data-shot="'+id+'" data-width="'+shots[id].width+'" data-height="'+shots[id].height+'" '));
        }
        const match = /^\/save-frame\/(01-0[1-8]|02-0[1-4]|06-0[1-6])$/.exec(req.url);
        if (!match) return next();
        const folder = shots[match[1]].dir || '01-countryside';
        const output = 'doc/scenes/'+folder+'/implementation/'+match[1]+'.png';
        if (req.method !== 'POST' || req.headers.origin !== origin ||
            req.headers['x-token'] !== token || !(Number(req.headers['content-length']) <= shots[match[1]].width*shots[match[1]].height*5)) {
          res.writeHead(403).end();
          return;
        }
        try {
          const png = await buffer(req);
          const {width,height}=shots[match[1]];
          await saveImage(output,width,height,file=>writeFile(file,png,{flag:'wx'}));
          console.log(output);
          res.end('ok');
        } catch (error) {
          console.error(error);
          res.writeHead(500).end();
        }
      });
    },
  }],
});
await server.listen();
for(const shot of Object.values(shots))console.log(origin+'/'+shot.page+'.html');
