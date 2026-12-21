// Local trailer clip renderer: serves tools/trailer/director.js via Vite and pipes
// deterministic 1920x1080 30fps JPEG frames straight into ffmpeg -> H.264 MP4 clips.
import {createServer} from 'vite';
import {spawn} from 'node:child_process';
import {randomUUID} from 'node:crypto';
import {mkdir} from 'node:fs/promises';
import {buffer} from 'node:stream/consumers';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {FPS, WIDTH, HEIGHT} from './shots.js';

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
process.chdir(ROOT);

const OUT_DIR = path.resolve(ROOT, '../trailer-clips');
await mkdir(OUT_DIR, {recursive: true});

const PORT = 53621;
const token = randomUUID();
const encoders = new Map();

function startEncoder(shotId) {
  const outFile = path.join(OUT_DIR, `${shotId}.mp4`);
  const proc = spawn('ffmpeg', [
    '-y',
    '-loglevel', 'error',
    '-f', 'image2pipe',
    '-vcodec', 'mjpeg',
    '-r', String(FPS),
    '-i', 'pipe:0',
    '-c:v', 'libx264',
    '-preset', 'medium',
    '-crf', '17',
    '-pix_fmt', 'yuv420p',
    '-movflags', '+faststart',
    '-an',
    outFile,
  ], {stdio: ['pipe', 'inherit', 'inherit']});
  const done = new Promise((resolve, reject) => {
    proc.on('error', reject);
    proc.on('close', code => (code === 0 ? resolve(outFile) : reject(new Error(`ffmpeg exited ${code}`))));
  });
  encoders.set(shotId, {proc, done, outFile, frames: 0});
}

const html = `<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>纸上汴京 · 分镜渲染器</title>
  <style>
    html,body{margin:0;padding:0;background:#1a1a1a;overflow:hidden}
    #world{width:${WIDTH}px;height:${HEIGHT}px;display:block}
    #log{position:fixed;top:8px;left:8px;background:rgba(0,0,0,.65);color:#fff;font:13px monospace;padding:6px 10px;border-radius:4px;z-index:99}
  </style>
</head>
<body data-token="${token}">
  <div id="log">Initializing...</div>
  <canvas id="world" width="${WIDTH}" height="${HEIGHT}"></canvas>
  <script type="module" src="/tools/trailer/director.js"></script>
</body>
</html>`;

const server = await createServer({
  server: {host: '127.0.0.1', port: PORT, strictPort: true, cors: false, hmr: false},
  plugins: [{
    name: 'trailer-capture',
    configureServer(vite) {
      vite.middlewares.use(async (req, res, next) => {
        const url = new URL(req.url, `http://127.0.0.1:${PORT}`);
        if (url.pathname === '/trailer.html') {
          res.setHeader('Content-Type', 'text/html;charset=utf-8');
          return res.end(html);
        }
        if (req.method !== 'POST') return next();
        if (req.headers['x-token'] !== token) {
          res.writeHead(403).end('forbidden');
          return;
        }
        try {
          if (url.pathname.startsWith('/start/')) {
            const shotId = decodeURIComponent(url.pathname.slice('/start/'.length));
            startEncoder(shotId);
            console.log(`▶ Recording ${shotId}...`);
            res.end('ok');
            return;
          }
          if (url.pathname.startsWith('/frame/')) {
            const shotId = decodeURIComponent(url.pathname.slice('/frame/'.length));
            const enc = encoders.get(shotId);
            if (!enc) { res.writeHead(404).end('no encoder'); return; }
            const chunk = await buffer(req);
            enc.frames++;
            if (!enc.proc.stdin.write(chunk)) {
              await new Promise(r => enc.proc.stdin.once('drain', r));
            }
            res.end('ok');
            return;
          }
          if (url.pathname.startsWith('/finish/')) {
            const shotId = decodeURIComponent(url.pathname.slice('/finish/'.length));
            const enc = encoders.get(shotId);
            if (!enc) { res.writeHead(404).end('no encoder'); return; }
            enc.proc.stdin.end();
            const outFile = await enc.done;
            encoders.delete(shotId);
            console.log(`✔ Saved ${outFile} (${enc.frames} frames)`);
            res.end('ok');
            return;
          }
          if (url.pathname === '/done') {
            console.log('ALL_CLIPS_DONE');
            res.end('ok');
            setTimeout(() => { server.close(); process.exit(0); }, 250);
            return;
          }
        } catch (err) {
          console.error(err);
          res.writeHead(500).end(String(err));
          return;
        }
        next();
      });
    },
  }],
});

await server.listen();
console.log(`TRAILER_SERVER_READY http://127.0.0.1:${PORT}/trailer.html`);
