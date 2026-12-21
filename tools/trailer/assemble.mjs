// Programmatic final edit of the ~56s launch trailer (zero repetition between opening & finale).
// Output: ../trailer-clips/纸上汴京-宣传片.mp4 (1920x1080, 30fps, H.264 + AAC soundtrack).
import {spawn} from 'node:child_process';
import {mkdir, rm} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const CLIPS = path.resolve(ROOT, '../trailer-clips');
const WORK = path.join(CLIPS, '.edit-tmp');
const OUT_FINAL = path.join(CLIPS, '纸上汴京-宣传片.mp4');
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

const chapters = [
  {file: '02-卷首驴队.mp4', start: 3.0, dur: 4.2, title: '壹 · 郊外驴队', sub: '小书生过溪桥，与驮驴同行'},
  {file: '03-汴河码头.mp4', start: 1.0, dur: 4.8, title: '贰 · 汴河码头', sub: '泊岸大船摇曳，纤夫逆水行舟'},
  {file: '04-虹桥上下.mp4', start: 0.8, dur: 6.8, title: '叁 · 虹桥上下', sub: '木拱飞虹，桥上争道、船下放桅'},
  {file: '05-沿河街市.mp4', start: 1.2, dur: 4.6, title: '肆 · 沿河街市', sub: '彩楼商肆，牛车行轿穿街过巷'},
  {file: '06-城门内外.mp4', start: 0.8, dur: 6.2, title: '伍 · 城门内外', sub: '跨护城河平桥，穿城楼迎驼队'},
  {file: '07-城内百业.mp4', start: 0.8, dur: 5.4, title: '陆 · 城内百业', sub: '孙羊正店欢门，市井百业生烟'},
];

// 0. Generate crisp Songti PNG overlays & rice-paper end card
await runCmd('python3', [
  path.join(ROOT, 'tools/trailer/make_cards.py'),
  WORK,
  JSON.stringify(chapters),
], 'Generate Songti caption overlays & end card');

// 1. Graceful Opening (01-开卷立景.mp4 -> ~23.9s: readable unroll @ 1.8x + calligraphy title @ 1.15x + parting mist @ 1.0x)
const s1 = path.join(WORK, 's1_opening.mp4');
await runFF([
  '-i', path.join(CLIPS, '01-开卷立景.mp4'),
  '-filter_complex', [
    '[0:v]trim=0:1.2,setpts=PTS-STARTPTS[a]',
    '[0:v]trim=1.2:26.5,setpts=(PTS-STARTPTS)/1.8[b]',
    '[0:v]trim=26.5:32.5,setpts=(PTS-STARTPTS)/1.15[c]',
    '[0:v]trim=32.5:36.0,setpts=PTS-STARTPTS[d]',
    '[a][b][c][d]concat=n=4:v=1:a=0,fps=30,format=yuv420p[v]',
  ].join(';'),
  '-map', '[v]', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-an', s1,
], 'Speed-ramp opening scroll unroll (readable 1.8x)');

// 2. Six tightly trimmed chapter segments with smooth fading Songti captions
const segPaths = [s1];
const segDurs = [23.97];

for (let i = 0; i < chapters.length; i++) {
  const ch = chapters[i];
  const out = path.join(WORK, `s${i + 2}.mp4`);
  const capPng = path.join(WORK, `cap_${i}.png`);
  await runFF([
    '-ss', String(ch.start), '-t', String(ch.dur),
    '-i', path.join(CLIPS, ch.file),
    '-loop', '1', '-t', String(ch.dur), '-i', capPng,
    '-filter_complex', [
      `[1:v]format=rgba,fade=t=in:st=0.25:d=0.45:alpha=1,fade=t=out:st=${(ch.dur - 0.7).toFixed(2)}:d=0.45:alpha=1[cap]`,
      '[0:v][cap]overlay=0:0:shortest=1,fps=30,format=yuv420p[v]',
    ].join(';'),
    '-map', '[v]', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-an', out,
  ], `Prepare ${ch.title}`);
  segPaths.push(out);
  segDurs.push(ch.dur);
}

// 3. Xuan-paper End Card (4.8s) — completely distinct from opening panorama!
const endCard = path.join(WORK, 's8_endcard.mp4');
const endDur = 4.8;
await runFF([
  '-loop', '1', '-t', String(endDur), '-i', path.join(WORK, 'endcard.png'),
  '-vf', `fps=30,fade=t=out:st=${(endDur - 0.9).toFixed(2)}:d=0.9:color=0xede4cf,format=yuv420p`,
  '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-an', endCard,
], 'Render Songti rice-paper end card');
segPaths.push(endCard);
segDurs.push(endDur);

// 4. Chain all 8 segments with smooth 0.5s cross-dissolves + overture.mp3 soundtrack
const xfadeDur = 0.5;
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

const audioChain = [
  `[${bgmIdx}:a]atrim=0:31,asetpts=PTS-STARTPTS[a1]`,
  `[${bgmIdx}:a]atrim=0:31,asetpts=PTS-STARTPTS[a2]`,
  `[a1][a2]acrossfade=d=4.0:c1=tri:c2=tri,atrim=0:${totalDur.toFixed(2)},afade=t=in:st=0:d=0.6,afade=t=out:st=${(totalDur - 3.2).toFixed(2)}:d=3.2,volume=0.92[aout]`,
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
], `Assemble final ${totalDur.toFixed(1)}s cut with soundtrack`);

await rm(WORK, {recursive: true, force: true});
console.log(`✔ Final trailer ready: ${OUT_FINAL} (${totalDur.toFixed(1)}s)`);
