// Animation loop with a capped variable timestep.

export function createLoop({ update, render, maxDt = 1 / 20 }) {
  let raf = 0;
  let running = false;
  let last = null;
  let time = 0;
  let frame = 0;

  function tick(now) {
    if (!running) return;
    raf = requestAnimationFrame(tick);
    const raw = last === null ? 1000 / 60 : Math.max(0, now - last);
    last = now;
    const dt = Math.min(raw / 1000, maxDt);
    time += dt;
    frame++;
    update(dt);
    render(dt);
  }

  return {
    start() {
      if (running) return;
      running = true;
      last = null;
      raf = requestAnimationFrame(tick);
    },
    stop() { running = false; cancelAnimationFrame(raf); },
    get time() { return time; },
    get frame() { return frame; },
  };
}
