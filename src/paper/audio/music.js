import { variations } from './variations.js';

// 《柳岸慢行》 — original score for 纸上汴京. Each row is one 6/8 bar.
// Lower and upper voices, one slot per eighth note. Dots let the last note ring.
const score = [
  // Opening
  ['D3 . A3 . . .',  '. . . F#4 E4 .'],
  ['G2 . D3 . B3 .', 'B3 . . . . .'],
  ['B2 F#3 . D4 . .','. . A4 . F#4 .'],
  ['A2 . E3 . . .',  'E4 . . . . .'],

  // Theme
  ['D3 . A3 . F#3 .','F#4 . E4 B3 . D4'],
  ['G2 D3 . . A3 .', 'E4 . . D4 . .'],
  ['B2 . F#3 A3 . .','. D4 E4 F#4 . A4'],
  ['F#2 . C#3 . A3 .','F#4 . . . . .'],
  ['G2 . D3 . . B3', 'A4 . F#4 E4 . .'],
  ['D3 . . A3 . .',  'D4 . . B3 . A3'],
  ['E2 B2 . G3 . .', 'B3 . D4 E4 . F#4'],
  ['A2 . E3 . . .',  'E4 . . . . .'],

  ['B2 . F#3 . . A3','F#4 . E4 B3 . D4'],
  ['G2 . D3 . B3 .', 'E4 . . . F#4 A4'],
  ['D3 . A3 F#3 . .','B4 . . A4 . F#4'],
  ['A2 E3 . . A3 .', 'E4 . . . . .'],
  ['G2 . . D3 . B3', '. B3 D4 E4 . .'],
  ['F#2 C#3 . A3 . .','F#4 . A4 . E4 .'],
  ['E2 . B2 . G3 .', 'D4 . . B3 . .'],
  ['A2 . E3 . . .',  'A3 . . . . .'],

  // Higher answer, opening out into longer rests
  ['G2 D3 . . B3 .', '. . E4 A4 . B4'],
  ['A2 . E3 . C#4 .','A4 . . E4 . .'],
  ['F#2 . C#3 . A3 .','F#4 . . . A4 .'],
  ['B2 . . F#3 . .', 'D5 . . B4 . .'],
  ['G2 . D3 B3 . .', 'A4 . B4 . F#4 .'],
  ['D3 A3 . . F#3 .','E4 . . D4 . .'],
  ['E2 . B2 . . G3', '. B3 . E4 . D4'],
  ['A2 . E3 . . .',  'B3 . . . . .'],

  ['B2 . F#3 . . .', 'D4 . . . . .'],
  ['F#2 . C#3 . . .','. . . A3 . B3'],
  ['G2 . . D3 . .',  'D4 . . E4 . .'],
  ['D3 . A3 . . .',  'F#4 . . . . .'],
  ['E2 B2 . . G3 .', 'B3 . . D4 . E4'],
  ['B2 . F#3 . . D4','A4 . . F#4 . .'],
  ['G2 . D3 . B3 .', 'E4 . D4 . B3 .'],
  ['A2 . . E3 . .',  'A3 . . . . .'],

  // Return and coda
  ['D3 A3 . . F#3 .','F#4 . E4 B3 . D4'],
  ['G2 . D3 . . B3', 'E4 . . D4 . .'],
  ['B2 . . F#3 . .', '. D4 E4 F#4 . A4'],
  ['F#2 . C#3 . . .','F#4 . . . . .'],
  ['G2 D3 . . B3 .', 'B4 . A4 F#4 . .'],
  ['D3 . . A3 . .',  'E4 . . D4 . A3'],
  ['E2 . B2 G3 . .', 'B3 . . E4 . D4'],
  ['A2 . E3 . . .',  'A3 . . . . .'],
  ['G2 . D3 . . .',  '. . . F#4 E4 .'],
  ['D3 . A3 . . .',  'D4 . . . . .'],
  ['G2 . . D3 . .',  '. B3 . A3 . .'],
  ['D3 . . . . .',   'D4 . . . . .'],
];

const semitones = {C:0, 'C#':1, D:2, E:4, 'F#':6, G:7, A:9, B:11};
const eighth = 60 / (52 * 3);
const sampleRate = 32000;
// Leave headroom for denser passages on the bridge and in the last chapter.
const melodyGain = [.19, .17, .154, .167, .20, .154];

// Render a softly struck string. The short upper modes fade into a beating pair
// of fundamentals. A low soundboard resonance colours the first 90 ms.
function pianoKey(ctx, midi) {
  const hz = 440 * 2 ** ((midi - 69) / 12);
  const buffer = ctx.createBuffer(1, sampleRate * 4, sampleRate);
  const pcm = buffer.getChannelData(0);
  const tau = 2 * Math.PI / sampleRate;
  const brightness = [0, .64, .245, .102, .049, .025, .008, .003];
  for (let k = 1; k < brightness.length; k++) {
    const phase = hz * k * Math.sqrt(1 + .00017 * (k * k - 1)) * tau;
    const damping = (1.05 + hz / 650) * k ** 1.15;
    const decay = Math.exp(-damping / sampleRate);
    let amplitude = brightness[k];
    const end = Math.min(pcm.length, Math.ceil(9 * sampleRate / damping));
    for (let i = 0; i < end; i++) {
      pcm[i] += amplitude * Math.sin(i * phase + k * .8);
      amplitude *= decay;
    }
  }
  for (let i = 0; i < pcm.length; i++) {
    const t = i / sampleRate;
    const beat = .84 + .16 * Math.cos(t * (2.6 + hz * .006));
    const knock = t < .09 ? .085 * Math.sin(107 * tau * i) * Math.exp(-65 * t) : 0;
    const attack = Math.min(1, t / .012);
    pcm[i] = (pcm[i] * beat + knock) * attack * (2 - attack) * Math.min(1, (4 - t) * 4);
  }
  return buffer;
}

export function barFor(chapter, bar) {
  const original = score[bar];
  return chapter === 0 ? original : [original[0], variations[chapter-1][bar]];
}

export function createMusic(ctx, output, volume, chapter) {
  const piano = ctx.createGain();
  piano.gain.value = 0;
  let fadedIn = false;
  function startFadeIn() {
    if (fadedIn) return;
    fadedIn = true;
    const now = ctx.currentTime;
    // WebKit/iOS Safari requires an explicit setValueAtTime anchor before linearRampToValueAtTime,
    // otherwise the gain can stay pinned at 0 after entering walking mode.
    piano.gain.setValueAtTime?.(0, now);
    piano.gain.linearRampToValueAtTime(volume, now + 2);
  }
  if (ctx.state === 'running') startFadeIn();
  piano.connect(output);

  // Two quiet, filtered room reflections. No feedback into the next phrase.
  const room = ctx.createBiquadFilter();
  room.frequency.value = 1100;
  piano.connect(room);
  for (const [seconds, pan, amount] of [[.071, -.6, .15], [.119, .65, .1]]) {
    const delay = ctx.createDelay();
    const side = ctx.createStereoPanner();
    const wet = ctx.createGain();
    delay.delayTime.value = seconds;
    side.pan.value = pan;
    wet.gain.value = amount;
    room.connect(delay).connect(side).connect(wet).connect(output);
  }

  const keys = new Map();
  function play(pitch, when, strength) {
    const midi = 12 * (Number(pitch.at(-1)) + 1) + semitones[pitch.slice(0, -1)];
    if (!keys.has(midi)) keys.set(midi, pianoKey(ctx, midi));
    const key = ctx.createBufferSource();
    const level = ctx.createGain();
    const pan = ctx.createStereoPanner();
    key.buffer = keys.get(midi);
    level.gain.value = strength;
    pan.pan.value = (midi - 55) / 65;
    key.connect(level).connect(pan).connect(piano);
    key.start(when);
  }

  let bar = 0;
  let next = ctx.currentTime + .2;
  function schedule() {
    if (ctx.state !== 'running') return;
    startFadeIn();
    const now = ctx.currentTime;
    // Background timer ticks may be a second apart. Queue ahead there,
    // keeping the shorter foreground window for chapter changes.
    const lookahead = globalThis.document?.hidden ? 1.6 : .38;
    while (next < now + lookahead) {
      const phraseEnd = bar % 8 === 3;
      const pulse = eighth * (phraseEnd ? 1.07 : 1);
      for (const [hand, line] of barFor(chapter, bar).entries()) {
        line.split(' ').forEach((pitch, slot) => {
          if (pitch === '.') return;
          const when = next + pulse * slot + (hand ? .023 : 0);
          if (when < now) return;
          const weight = hand ? melodyGain[chapter] : slot === 0 ? .134 : .095;
          play(pitch, when, weight * (slot % 3 === 0 ? 1 : .82));
        });
      }
      next += pulse * 6;
      bar = (bar + 1) % score.length;
    }
  }
  const timer = setInterval(schedule, 150);
  globalThis.document?.addEventListener('visibilitychange',schedule);
  schedule();
  return {
    setChapter(index) { chapter = index; },
    dispose() {
      clearInterval(timer);
      globalThis.document?.removeEventListener('visibilitychange',schedule);
      piano.disconnect();
    },
  };
}
