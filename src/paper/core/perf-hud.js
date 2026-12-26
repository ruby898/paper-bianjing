/**
 * Lightweight ?fps performance overlay (zero DOM/CPU overhead when ?fps is absent).
 * Tracks rolling FPS, worst frame spike (ms) over 2s, WebGL draw calls, triangles, and quality tier.
 */
export function createPerfHud({ renderer, getMeta = () => '' } = {}) {
  const enabled = typeof location !== 'undefined' && new URLSearchParams(location.search).has('fps');
  if (!enabled || typeof document === 'undefined') {
    return { beginFrame() {}, sample() {}, dispose() {} };
  }

  // A frame includes the shadow pass, scene and every post-processing quad.
  const autoReset = renderer.info.autoReset;
  renderer.info.autoReset = false;

  const el = document.createElement('aside');
  el.id = 'perf-hud';
  el.setAttribute('aria-label', '性能监控');
  Object.assign(el.style, {
    position: 'fixed',
    top: 'calc(env(safe-area-inset-top) + 10px)',
    left: 'calc(env(safe-area-inset-left) + 10px)',
    zIndex: '20',
    pointerEvents: 'none',
    padding: '6px 10px',
    borderRadius: '6px',
    background: 'rgba(22, 24, 29, 0.82)',
    color: '#e6ecf5',
    font: '500 11px/1.45 ui-monospace, SFMono-Regular, Menlo, monospace',
    letterSpacing: '0.02em',
    whiteSpace: 'pre',
    backdropFilter: 'blur(4px)',
    boxShadow: '0 2px 10px rgba(0,0,0,0.28)',
  });
  document.body.append(el);

  let lastTs = 0;
  let lastPaint = 0;
  let frames = 0;
  let fps = 0;
  let fpsWindowStart = 0;
  let maxMs = 0;
  let maxWindowStart = 0;

  function sample() {
    const now = performance.now();
    if (lastTs > 0) {
      const frameMs = now - lastTs;
      if (frameMs > maxMs) maxMs = frameMs;
    }
    lastTs = now;
    frames++;
    if (!fpsWindowStart) fpsWindowStart = now;
    if (!maxWindowStart) maxWindowStart = now;

    if (now - fpsWindowStart >= 500) {
      fps = Math.round((frames * 1000) / (now - fpsWindowStart));
      frames = 0;
      fpsWindowStart = now;
    }
    if (now - maxWindowStart >= 2000) {
      maxMs = 0;
      maxWindowStart = now;
    }
    if (now - lastPaint < 250) return;
    lastPaint = now;

    const info = renderer?.info?.render;
    const calls = info ? info.calls : 0;
    const tris = info ? (info.triangles / 1000).toFixed(0) + 'k' : '0k';
    const meta = getMeta();
    const spikeColor = maxMs >= 50 ? '#ff7b72' : maxMs >= 33 ? '#f2cc60' : '#7ee787';
    el.innerHTML =
      `FPS <b>${fps}</b>  Max <span style="color:${spikeColor}">${maxMs.toFixed(1)}ms</span>\n` +
      `Calls ${calls}  Tris ${tris}${meta ? '  ' + meta : ''}`;
  }

  return {
    beginFrame() { renderer.info.reset(); },
    sample,
    dispose() {
      renderer.info.autoReset = autoReset;
      el.remove();
    },
  };
}
