// Deterministically captures the real homepage opening sequence (scroll cover -> untie ->
// 6-chapter unroll & pop-up -> panorama title & seal -> parting mist -> 3D landing)
// at exact 1920x1080 30fps via Chrome DevTools Protocol + ffmpeg. Zero changes to src/.
import {spawn} from 'node:child_process';
import {mkdtemp, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const OUT_FILE = path.resolve(ROOT, '../trailer-clips/01-开卷立景.mp4');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const APP_URL = 'http://127.0.0.1:5173/';
const CDP_PORT = 9229;
const FPS = 30;
const WIDTH = 1920;
const HEIGHT = 1080;

const userDataDir = await mkdtemp(path.join(tmpdir(), 'bianjing-cdp-'));
const chrome = spawn(CHROME, [
  '--headless=new',
  `--remote-debugging-port=${CDP_PORT}`,
  `--user-data-dir=${userDataDir}`,
  `--window-size=${WIDTH},${HEIGHT}`,
  '--force-device-scale-factor=1',
  '--hide-scrollbars',
  '--autoplay-policy=no-user-gesture-required',
  '--enable-webgl',
  '--ignore-gpu-blocklist',
  'about:blank',
], {stdio: ['ignore', 'ignore', 'pipe']});

let chromeErr = '';
chrome.stderr.on('data', d => { chromeErr += d.toString(); });

async function waitForCdp() {
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`);
      if (r.ok) {
        const list = await r.json();
        const page = list.find(t => t.type === 'page' && t.webSocketDebuggerUrl);
        if (page) return page.webSocketDebuggerUrl;
      }
    } catch {}
    await new Promise(r => setTimeout(r, 150));
  }
  throw new Error('Chrome CDP did not start: ' + chromeErr.slice(0, 400));
}

function connectCdp(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl);
    let seq = 0;
    const pending = new Map();
    ws.addEventListener('open', () => resolve({
      send(method, params = {}) {
        const id = ++seq;
        ws.send(JSON.stringify({id, method, params}));
        return new Promise((res, rej) => pending.set(id, {res, rej}));
      },
      close() { ws.close(); },
    }));
    ws.addEventListener('error', reject);
    ws.addEventListener('message', ev => {
      const msg = JSON.parse(ev.data);
      if (msg.id && pending.has(msg.id)) {
        const {res, rej} = pending.get(msg.id);
        pending.delete(msg.id);
        if (msg.error) rej(new Error(msg.error.message));
        else res(msg.result);
      }
    });
  });
}

const virtualClockScript = `(() => {
  const realNow = performance.now.bind(performance);
  const realRAF = window.requestAnimationFrame.bind(window);
  const realCAF = window.cancelAnimationFrame.bind(window);
  let virtual = false;
  let vNow = 0;
  let rafId = 0;
  const rafQueue = new Map();
  Object.defineProperty(performance, 'now', {
    configurable: true,
    value: () => (virtual ? vNow : realNow()),
  });
  window.requestAnimationFrame = cb => {
    if (!virtual) return realRAF(cb);
    const id = ++rafId;
    rafQueue.set(id, cb);
    return id;
  };
  window.cancelAnimationFrame = id => {
    if (!virtual) return realCAF(id);
    rafQueue.delete(id);
  };
  window.__trailerClock = {
    enable() {
      if (virtual) return;
      vNow = realNow();
      virtual = true;
    },
    step(ms) {
      vNow += ms;
      const entries = [...rafQueue.entries()];
      rafQueue.clear();
      for (const [, cb] of entries) {
        try { cb(vNow); } catch (e) { console.error(e); }
      }
      return vNow;
    },
  };
})();`;

const ffmpeg = spawn('ffmpeg', [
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
  OUT_FILE,
], {stdio: ['pipe', 'inherit', 'inherit']});

const ffDone = new Promise((resolve, reject) => {
  ffmpeg.on('error', reject);
  ffmpeg.on('close', code => (code === 0 ? resolve() : reject(new Error(`ffmpeg exited ${code}`))));
});

let cdp;
try {
  const wsUrl = await waitForCdp();
  cdp = await connectCdp(wsUrl);
  await cdp.send('Page.enable');
  await cdp.send('Emulation.setDeviceMetricsOverride', {
    width: WIDTH,
    height: HEIGHT,
    deviceScaleFactor: 1,
    mobile: false,
  });
  await cdp.send('Page.addScriptToEvaluateOnNewDocument', {source: virtualClockScript});
  await cdp.send('Page.navigate', {url: APP_URL});

  const evalJs = async expr => {
    const r = await cdp.send('Runtime.evaluate', {expression: expr, awaitPromise: true, returnByValue: true});
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text);
    return r.result?.value;
  };

  // Wait for cover & fonts to settle, hide interactive buttons/hints for clean cinema framing
  for (let i = 0; i < 120; i++) {
    const ok = await evalJs(`Boolean(document.querySelector('#unseal') && document.fonts.status === 'loaded')`);
    if (ok) break;
    await new Promise(r => setTimeout(r, 150));
  }
  await evalJs(`(() => {
    const style = document.createElement('style');
    style.textContent = '#skip-opening,#toggle-sound,.opening-actions,#walk-hint,#status{display:none!important;opacity:0!important}';
    document.head.appendChild(style);
  })()`);
  await new Promise(r => setTimeout(r, 400));

  async function writeFrame() {
    const {data} = await cdp.send('Page.captureScreenshot', {format: 'jpeg', quality: 94});
    const buf = Buffer.from(data, 'base64');
    if (!ffmpeg.stdin.write(buf)) {
      await new Promise(r => ffmpeg.stdin.once('drain', r));
    }
  }

  // 1. Hold 1.2s (36 frames) on the gorgeous closed scroll cover
  console.log('▶ Capturing closed scroll cover (1.2s)...');
  const {data: coverJpg} = await cdp.send('Page.captureScreenshot', {format: 'jpeg', quality: 94});
  const coverBuf = Buffer.from(coverJpg, 'base64');
  for (let i = 0; i < Math.round(1.2 * FPS); i++) {
    if (!ffmpeg.stdin.write(coverBuf)) {
      await new Promise(r => ffmpeg.stdin.once('drain', r));
    }
  }

  // 2. Click unseal and wait for all 6 chapters to finish preloading (opening.playing starts!)
  console.log('▶ Clicking #unseal & preloading all 6 chapters...');
  await evalJs(`document.querySelector('#unseal').click()`);
  for (let i = 0; i < 300; i++) {
    const playing = await evalJs(`Boolean(document.querySelector('#opening')?.classList.contains('playing'))`);
    if (playing) break;
    await new Promise(r => setTimeout(r, 100));
  }

  // 3. Switch to deterministic 30fps virtual clock right as opening starts playing!
  await evalJs(`window.__trailerClock.enable()`);
  const dtMs = 1000 / FPS;
  const totalOpeningFrames = Math.round(35.8 * FPS); // 35.0s opening + 0.8s settled in 3D
  console.log(`▶ Stepping ${totalOpeningFrames} deterministic frames (35.8s @ 30fps)...`);
  for (let f = 0; f < totalOpeningFrames; f++) {
    await evalJs(`window.__trailerClock.step(${dtMs})`);
    await writeFrame();
    if (f % 90 === 0 || f === totalOpeningFrames - 1) {
      console.log(`  01-开卷立景: ${f + 1}/${totalOpeningFrames} frames`);
    }
  }

  ffmpeg.stdin.end();
  await ffDone;
  console.log(`✔ Saved ${OUT_FILE}`);
} finally {
  try { cdp?.close(); } catch {}
  chrome.kill('SIGTERM');
  await rm(userDataDir, {recursive: true, force: true}).catch(() => {});
}
