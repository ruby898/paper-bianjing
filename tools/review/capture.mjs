// Local evidence only. Vite applies this camera override to the review server,
// leaving the production app, models, lighting and scene layout untouched.
import { saveImage } from './evidence.mjs';
import { createServer } from 'vite';
import { randomUUID } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { buffer } from 'node:stream/consumers';
import { fileURLToPath } from 'node:url';

process.chdir(fileURLToPath(new URL('../../', import.meta.url)));
const shots = {
  '01-01': {page:'review',width:1130,height:700,x:-1.09,z:-2.05,pitch:15,distance:28,fov:8},
  '01-02': {page:'inlet',width:2668,height:885,x:-10.78,z:-.4,pitch:25,distance:56,fov:9.6,unfold:true},
  '01-03': {page:'inn',feet:[-9.14,.1],width:1040,height:700,x:-9.18,z:-3.84,pitch:21,distance:24,fov:9.35},
  '01-04': {page:'yard',feet:[-13.4,-1],width:1420,height:875,x:-14.79,z:-5.12,pitch:18.5,distance:28,fov:10.25},
  '01-05': {page:'grove',feet:[-22,1],width:2730,height:1565,x:-22.08,z:-1.42,pitch:19,distance:32,fov:10.5},
  '01-06': {page:'farm',feet:[-31.07,-2.61],width:1770,height:1190,x:-31.14,z:-4.95,pitch:36,distance:29,fov:11.35},
  '01-07': {page:'near',feet:[-28.7,3.2],width:1230,height:720,x:-28.33,z:1.17,pitch:24,distance:26,fov:7.15},
  '01-08': {page:'far',feet:[-24.26,-5.1],width:840,height:730,x:-25.05,z:-6.15,pitch:37,distance:23,fov:10.4},
};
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
    camera.position.set(x,distance*Math.sin(pitch),z+distance*Math.cos(pitch));
    camera.lookAt(x,0,z);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    post.enabled=false;
`;
const server = await createServer({
  server: { host:'127.0.0.1', port:53619, strictPort:true, cors:false, hmr:false },
  plugins: [{
    name:'local-review',
    transform(code,id) {
      if (!id.endsWith('/src/main.js')) return;
      for(const key of ['post.enabled=!view.overview;','let margin=0;',"matchMedia('(prefers-reduced-motion: reduce)')"])
        if(!code.includes(key))throw Error('取景接口已变更 '+key);
      return code.replace('post.enabled=!view.overview;',reviewView)
        .replace('lost || document.hidden','lost')
        .replace("matchMedia('(prefers-reduced-motion: reduce)')",'{matches:false}')
        .replace('let margin=0;', `const feet=(${JSON.stringify(shots)})[document.body.dataset.shot]?.feet;
          if(feet)player.teleport(...feet);let margin=0;`);
    },
    configureServer(vite) {
      vite.middlewares.use(async (req, res, next) => {
        const id = Object.keys(shots).find(key=>req.url==='/'+shots[key].page+'.html');
        if (id) {
          res.setHeader('Content-Type', 'text/html;charset=utf-8');
          return res.end(page.replace('<body ', '<body data-shot="'+id+'" data-width="'+shots[id].width+'" data-height="'+shots[id].height+'" '));
        }
        const match = /^\/save-frame\/(01-0[1-8])$/.exec(req.url);
        if (!match) return next();
        const output = 'doc/scenes/01-countryside/implementation/'+match[1]+'.png';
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
