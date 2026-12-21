// King-Bomb Combo Launch Trailer (~52s, 1920x1080 30fps, H.264 + AAC):
//   0–4.2s  : Real Zhang Zeduan Rainbow Bridge painting -> glowing scanline wipe -> ALIVE 3D Rainbow Bridge!
//   4.2–8.4s: 3x 1.4s zoomed macro "heartbeat" motion hard-cuts (wharf barges, city gate camels, inner city crowd)
//   8.4–19s : Snappy 4.5x speed-ramped homepage scroll unroll + calligraphy title + parting mist
//   19–47s  : 6-chapter immersive journey with clean Songti captions & 0.4s dissolves
//   47–52s  : Xuan-paper end card ("纸上汴京 · 别只看画，走进来走走")
import {spawn} from 'node:child_process';
import {mkdir, rm} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const CLIPS = path.resolve(ROOT, '../trailer-clips');
const WORK = path.join(CLIPS, '.kingbomb-tmp');
const OUT_FINAL = path.join(CLIPS, '纸上汴京-王炸版.mp4');
const ORIG_BRIDGE = path.join(ROOT, 'doc/references/original/03-rainbow-bridge/03-02-arch-and-boat.png');
const BGM = path.join(ROOT, 'public/audio/overture.mp3');

await rm(WORK, {recursive: true, force: true});
await mkdir(WORK, {recursive: true});

function runCmd(bin, args, label) {
  return new Promise((resolve, reject) => {
    console.log(`▶ ${label}...`);
    const p = spawn(bin, args, {stdio: 'inherit'});
    p.on('error', reject);
    p.on('close', code => (code === 0 ? resolve() : reject(new Error(`${label} failed (code ${code})`))));
  });
}

const runFF = (args, label) => runCmd('ffmpeg', ['-y', '-loglevel', 'error', ...args], label);

const beats = [
  {file: '03-汴河码头.mp4', start: 2.5, dur: 1.4, label: '水在流  ·  船在摇', crop: 'iw/1.45:ih/1.45:(iw-ow)/2:(ih-oh)*0.62'},
  {file: '06-城门内外.mp4', start: 5.5, dur: 1.4, label: '驼队穿门而出', crop: 'iw/1.45:ih/1.45:(iw-ow)*0.45:(ih-oh)*0.55'},
  {file: '07-城内百业.mp4', start: 3.0, dur: 1.4, label: '百业人声鼎沸', crop: 'iw/1.45:ih/1.45:(iw-ow)*0.52:(ih-oh)*0.52'},
];

const chapters = [
  {file: '02-卷首驴队.mp4', start: 3.0, dur: 4.0, title: '壹 · 郊外驴队', sub: '小书生过溪桥，与驮驴同行'},
  {file: '03-汴河码头.mp4', start: 1.2, dur: 4.6, title: '贰 · 汴河码头', sub: '泊岸大船摇曳，纤夫逆水行舟'},
  {file: '04-虹桥上下.mp4', start: 3.2, dur: 6.2, title: '叁 · 虹桥上下', sub: '木拱飞虹，桥上争道、船下放桅'},
  {file: '05-沿河街市.mp4', start: 1.5, dur: 4.2, title: '肆 · 沿河街市', sub: '彩楼商肆，牛车行轿穿街过巷'},
  {file: '06-城门内外.mp4', start: 0.8, dur: 5.4, title: '伍 · 城门内外', sub: '跨护城河平桥，穿城楼迎驼队'},
  {file: '07-城内百业.mp4', start: 1.2, dur: 4.8, title: '陆 · 城内百业', sub: '孙羊正店欢门，市井百业生烟'},
];

// 0. Generate all graphics & typography overlays
await runCmd('python3', [
  path.join(ROOT, 'tools/trailer/make_kingbomb_cards.py'),
  WORK,
  ORIG_BRIDGE,
  JSON.stringify({beats: beats.map(b => b.label), chapters}),
], 'Generate King-Bomb hook plates, scan beam & captions');

// 1. HOOK (0–4.2s): Static original Rainbow Bridge -> glowing scanline wipe (0.9–2.6s) -> ALIVE 3D Rainbow Bridge!
const hookClip = path.join(WORK, '00_hook.mp4');
const hookDur = 4.2;
const wipeStart = 0.9;
const wipeDur = 1.7;
await runFF([
  '-loop', '1', '-t', String(wipeStart + wipeDur + 0.2), '-i', path.join(WORK, 'orig_bridge.jpg'),
  '-ss', '0.4', '-t', String(hookDur - wipeStart + 0.4), '-i', path.join(CLIPS, '04-虹桥上下.mp4'),
  '-loop', '1', '-t', String(hookDur), '-i', path.join(WORK, 'hook_flat.png'),
  '-loop', '1', '-t', String(hookDur), '-i', path.join(WORK, 'hook_alive.png'),
  '-loop', '1', '-t', String(hookDur), '-i', path.join(WORK, 'scan_beam.png'),
  '-filter_complex', [
    // Wipe from right to left (wipeleft): right side reveals living 3D Rainbow Bridge!
    `[0:v]fps=30,format=yuv420p[orig]`,
    `[1:v]fps=30,format=yuv420p[live]`,
    `[orig][live]xfade=transition=wipeleft:duration=${wipeDur}:offset=${wipeStart}[wiped]`,
    // Glowing scanline beam tracking the exact wipe frontier from x=1920 -> x=-80 between 0.9s and 2.6s
    `[4:v]format=rgba,fade=t=in:st=${wipeStart}:d=0.12:alpha=1,fade=t=out:st=${(wipeStart + wipeDur - 0.14).toFixed(2)}:d=0.14:alpha=1[beam]`,
    `[wiped][beam]overlay=x='1920-(t-${wipeStart})/${wipeDur}*2000-40':y=0:enable='between(t,${wipeStart},${wipeStart + wipeDur})'[wbeam]`,
    // "900 年前，它是平的。" (0.05s -> 1.15s)
    `[2:v]format=rgba,fade=t=in:st=0.05:d=0.25:alpha=1,fade=t=out:st=0.95:d=0.25:alpha=1[t1]`,
    `[wbeam][t1]overlay=0:0[wt1]`,
    // "今天，它活了。" (2.35s -> 4.15s)
    `[3:v]format=rgba,fade=t=in:st=2.35:d=0.30:alpha=1,fade=t=out:st=3.80:d=0.35:alpha=1[t2]`,
    `[wt1][t2]overlay=0:0,trim=0:${hookDur},setpts=PTS-STARTPTS,fps=30,format=yuv420p[v]`,
  ].join(';'),
  '-map', '[v]', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-an', hookClip,
], 'Render 4.2s scanline-wipe hook');

// 2. HEARTBEAT MACRO 3-CUTS (4.2–8.4s, hard cuts for punchy rhythm!)
const beatPaths = [];
for (let i = 0; i < beats.length; i++) {
  const b = beats[i];
  const out = path.join(WORK, `01_beat_${i}.mp4`);
  await runFF([
    '-ss', String(b.start), '-t', String(b.dur),
    '-i', path.join(CLIPS, b.file),
    '-loop', '1', '-t', String(b.dur), '-i', path.join(WORK, `beat_${i}.png`),
    '-filter_complex', [
      `[0:v]crop=${b.crop},scale=1920:1080:flags=lanczos,setsar=1[z]`,
      `[1:v]format=rgba,fade=t=in:st=0.05:d=0.18:alpha=1,fade=t=out:st=${(b.dur - 0.22).toFixed(2)}:d=0.18:alpha=1[lbl]`,
      `[z][lbl]overlay=0:0:shortest=1,fps=30,setsar=1,format=yuv420p[v]`,
    ].join(';'),
    '-map', '[v]', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-an', out,
  ], `Render macro heartbeat cut ${i + 1}: ${b.label}`);
  beatPaths.push(out);
}

// Concatenate Hook + 3 Heartbeat Hard Cuts into one 8.4s high-energy opener!
const openerClip = path.join(WORK, '02_opener.mp4');
await runFF([
  '-i', hookClip,
  '-i', beatPaths[0],
  '-i', beatPaths[1],
  '-i', beatPaths[2],
  '-filter_complex', '[0:v][1:v][2:v][3:v]concat=n=4:v=1:a=0,fps=30,format=yuv420p[v]',
  '-map', '[v]', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-an', openerClip,
], 'Concatenate high-energy 8.4s opener');

// 3. SNAPPY SCROLL UNROLL & PARTING MIST CALLBACK (~10.5s)
const unrollClip = path.join(WORK, '03_unroll.mp4');
await runFF([
  '-i', path.join(CLIPS, '01-开卷立景.mp4'),
  '-filter_complex', [
    '[0:v]trim=1.2:26.5,setpts=(PTS-STARTPTS)/4.5[a]',
    '[0:v]trim=26.5:32.5,setpts=(PTS-STARTPTS)/2.2[b]',
    '[0:v]trim=32.5:35.8,setpts=(PTS-STARTPTS)/1.35[c]',
    '[a][b][c]concat=n=3:v=1:a=0,fps=30,format=yuv420p[v]',
  ].join(';'),
  '-map', '[v]', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-an', unrollClip,
], 'Render snappy 10.8s scroll-unroll callback');

// 4. SIX IMMERSIVE CHAPTER SEGMENTS
const segPaths = [openerClip, unrollClip];
const segDurs = [8.4, 10.79];

for (let i = 0; i < chapters.length; i++) {
  const ch = chapters[i];
  const out = path.join(WORK, `04_ch_${i}.mp4`);
  await runFF([
    '-ss', String(ch.start), '-t', String(ch.dur),
    '-i', path.join(CLIPS, ch.file),
    '-loop', '1', '-t', String(ch.dur), '-i', path.join(WORK, `cap_${i}.png`),
    '-filter_complex', [
      `[1:v]format=rgba,fade=t=in:st=0.22:d=0.40:alpha=1,fade=t=out:st=${(ch.dur - 0.62).toFixed(2)}:d=0.40:alpha=1[cap]`,
      '[0:v][cap]overlay=0:0:shortest=1,fps=30,format=yuv420p[v]',
    ].join(';'),
    '-map', '[v]', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-an', out,
  ], `Prepare ${ch.title}`);
  segPaths.push(out);
  segDurs.push(ch.dur);
}

// 5. XUAN-PAPER INVITATION END CARD (4.8s)
const endCard = path.join(WORK, '05_endcard.mp4');
const endDur = 4.8;
await runFF([
  '-loop', '1', '-t', String(endDur), '-i', path.join(WORK, 'endcard.png'),
  '-vf', `fps=30,fade=t=out:st=${(endDur - 0.9).toFixed(2)}:d=0.9:color=0xede4cf,format=yuv420p`,
  '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-an', endCard,
], 'Render Xuan-paper end card');
segPaths.push(endCard);
segDurs.push(endDur);

// 6. FINAL ASSEMBLY with 0.4s dissolves + dramatic audio drop right at 0.85s (scanline wipe!)
const xfadeDur = 0.4;
const inputs = [];
for (const p of segPaths) inputs.push('-i', p);
inputs.push('-i', BGM);
const bgmIdx = segPaths.length;

const vChains = [];
let offset = segDurs[0] - xfadeDur;
let prev = '[0:v]';
for (let i = 1; i < segPaths.length; i++) {
  const outLabel = i === segPaths.length - 1 ? '[vout]' : `[v${i}]`;
  vChains.push(`${prev}[${i}:v]xfade=transition=fade:duration=${xfadeDur}:offset=${offset.toFixed(3)}${outLabel}`);
  prev = outLabel;
  offset += segDurs[i] - xfadeDur;
}
const totalDur = offset + xfadeDur;

// Keep 0.0–0.85s hushed while static painting sits on screen, then bloom soundtrack right as wipe sweeps!
const audioChain = [
  `[${bgmIdx}:a]atrim=0:31,asetpts=PTS-STARTPTS[a1]`,
  `[${bgmIdx}:a]atrim=0:31,asetpts=PTS-STARTPTS[a2]`,
  `[a1][a2]acrossfade=d=4.0:c1=tri:c2=tri,adelay=850|850,atrim=0:${totalDur.toFixed(2)},afade=t=in:st=0.85:d=0.45,afade=t=out:st=${(totalDur - 3.2).toFixed(2)}:d=3.2,volume=0.95[aout]`,
].join(';');

await runFF([
  ...inputs,
  '-filter_complex', `${vChains.join(';')};${audioChain}`,
  '-map', '[vout]',
  '-map', '[aout]',
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
  '-c:a', 'aac', '-b:a', '192k',
  '-movflags', '+faststart',
  OUT_FINAL,
], `Assemble King-Bomb final cut (${totalDur.toFixed(1)}s)`);

await rm(WORK, {recursive: true, force: true});
console.log(`✔ King-Bomb trailer ready: ${OUT_FINAL} (${totalDur.toFixed(1)}s)`);
