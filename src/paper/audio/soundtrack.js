import {createMusic} from './music.js';

// Loading the score never holds up a frame. If decoding finishes late, join
// the film at its current position. Never replay the pickup over the walk.
export function createSoundtrack(ctx, output, config) {
  let requested = false, buffer, source, piano;
  let finished = false;
  const intro = ctx.createGain();
  intro.connect(output);

  function prepare() {
    if (requested || finished) return;
    requested = true;
    fetch('./audio/overture.mp3?v=4')
      .then(response => {
        if (!response.ok) throw new Error('Overture: ' + response.status);
        return response.arrayBuffer();
      })
      .then(data => finished ? null : ctx.decodeAudioData(data))
      .then(decoded => { if (!finished) buffer = decoded; })
      .catch(() => {}); // The procedural piano and footsteps still work offline.
  }

  function openingAt(time) {
    prepare();
    if (!buffer || source || time >= buffer.duration || ctx.state !== 'running') return;
    source = ctx.createBufferSource();
    source.buffer = buffer;
    const now = ctx.currentTime;
    intro.gain.cancelScheduledValues(now);
    intro.gain.setValueAtTime(0, now);
    intro.gain.linearRampToValueAtTime(config.overture, now + (time < .04 ? .02 : .13));
    source.connect(intro);
    source.start(now, time);
  }

  function walk(chapter) {
    if (!finished) {
      finished = true;
      buffer = null;
      if (source) {
        const now = ctx.currentTime;
        intro.gain.setTargetAtTime(0, now, .26);
        source.stop(now + 1.4);
        source = null;
      }
    }
    if (!piano) piano = createMusic(ctx, output, config.gain, chapter);
    else piano.setChapter(chapter);
  }

  function dispose() {
    finished = true;
    buffer = null;
    source?.stop();
    intro.disconnect();
    piano?.dispose();
  }
  return {prepare, openingAt, walk, dispose};
}
