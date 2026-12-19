// Opening prologue.
//
// The page opens on a paper-yellow title card: an introduction to the
// handscroll, a translucent drifting strip of the original painting along the
// bottom, and a sealed scroll standing at the right. Pressing the scroll runs
// a single camera-driven unfold:
//
//   0.0 s  the rolled scroll is centred and close; the sheet is still a paper roll
//   1.35 s the roll slides west and the sheet unrolls leftwards (pieces stay flat)
//   4.6 s  paper pieces fold upright, east to west, behind a sweep line
//   8.0 s  the frame eases back to the wide overview (same framing as Tab)
//  10.6 s  a pale mist washes over the whole frame
//  12.2 s  mist clears on the scholar at the countryside start (camera handed back)
//
// While the prologue owns the camera, main.js skips its normal camera update
// and renders via `applyCamera()`. The stage's fold preview is driven by
// `pieceUpright(x)`.

import * as THREE from 'three';

const clamp01 = v => v < 0 ? 0 : v > 1 ? 1 : v;
const easeInOut = t => t < .5 ? 2 * t * t : 1 - 2 * (1 - t) * (1 - t);
const lerp = (a, b, t) => a + (b - a) * t;

export const INTRO_TIMING = {
  rise: 1.35,
  unroll: 2.9,
  settle: .35,
  risePieces: 3.4,
  overview: 2.6,
  mist: 1.65,
  handoff: .5,
};

export function createIntro({stage, view, follow, player, scroll, scrollFrame, reduced, scene, materials}) {
  const root = document.querySelector('#intro');
  const button = document.querySelector('#intro-enter');
  const mist = document.querySelector('#intro-mist');
  if (!root || !button) return null;

  const T = INTRO_TIMING;
  const camera = follow.camera;
  const baseFar = camera.far;
  const full = {left: scrollFrame.left, right: scrollFrame.right, top: scrollFrame.top, bottom: scrollFrame.bottom};
  const midX = (full.left + full.right) / 2;
  const midZ = (full.top + full.bottom) / 2;
  const spanX = full.right - full.left;
  const spanZ = full.bottom - full.top;
  const SPAN_FOV = 32;   // close unroll framing
  let fov = SPAN_FOV;

  // ---- timeline marks (seconds from the click) ------------------------------
  const mark = {
    riseAt: 0,
    unrollAt: T.rise,
    piecesAt: T.rise + T.unroll + T.settle,
    overviewAt: T.rise + T.unroll + T.settle + T.risePieces,
    mistAt: T.rise + T.unroll + T.settle + T.risePieces + T.overview,
    hideAt: T.rise + T.unroll + T.settle + T.risePieces + T.overview + T.mist,
  };

  // ---- the rolled-up cover --------------------------------------------------
  // Physically, a handscroll is laid out from right to left: the right side is
  // open, the left stays rolled. While the prologue runs we lay a paper cover
  // over everything west of the reveal edge and stand a paper roll at that
  // edge, sliding it west; the cover lifts away as the scroll finishes.
  let roll = null;
  function buildRoll() {
    if (!scene || !materials || roll) return;
    const g = new THREE.Group();
    g.name = 'intro-roll';
    const h = spanZ + 1.2;
    const cover = new THREE.Mesh(new THREE.PlaneGeometry(1, h).translate(.5, 0, 0),
      materials.paper({color: '#e7dbc0', fibre: 'world', vary: false}));
    cover.rotation.x = -Math.PI / 2;
    cover.position.set(full.left, .16, midZ);
    cover.receiveShadow = true;
    g.add(cover);
    const cyl = new THREE.Mesh(new THREE.CylinderGeometry(.34, .34, h, 20, 1, false),
      materials.paper({color: '#d9c9a3', fibre: 'world', vary: false}));
    cyl.rotation.x = Math.PI / 2;
    g.add(cyl);
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(.39, .39, .14, 20),
      materials.paper({color: '#8d6a38', fibre: 'none', vary: false}));
    cap.rotation.x = Math.PI / 2;
    g.add(cap);
    g.visible = false;
    scene.add(g);
    roll = {group: g, cover, cyl, cap, h};
  }
  function placeRoll(edge, show) {
    if (!roll) return;
    roll.group.visible = show;
    if (!show) return;
    const x = Math.max(full.left, Math.min(full.right, edge));
    roll.cyl.position.set(x, .36, midZ);
    roll.cap.position.set(x, .36, midZ + roll.h / 2 - .02);
    const width = Math.max(0, x - full.left);
    roll.cover.visible = width > .01;
    roll.cover.scale.x = width;
    roll.cover.position.x = full.left;
  }

  let state = 'loading';
  let started = false;
  let elapsed = 0;
  let target = null; // the player's start position (captured on begin)

  // ---- camera shots -----------------------------------------------------------
  // The camera always looks at `look`, from `eye`.
  const eye = {x: 0, y: 0, z: 0};
  const look = {x: 0, y: 0, z: 0};

  // A steep (near-top-down) shot framing a horizontal span of the sheet
  // (world x from `centre - span/2` to `centre + span/2`), leaning a little
  // south. `lean` is the offset from straight-down, in radians (like the Tab
  // overview's own tilt).
  function frameSpan(cx, span, lean = .30) {
    fov = SPAN_FOV;
    const dist = span / (2 * camera.aspect * Math.tan(fov * Math.PI / 360));
    eye.x = cx;
    eye.y = Math.cos(lean) * dist + .8;
    eye.z = midZ + Math.sin(lean) * dist;
    look.x = cx; look.y = 0; look.z = midZ;
  }

  function shotA(out) {
    // the rolled scroll seen from a little to the side, close, centred
    out.eye.x = full.right - .6;
    out.eye.y = 11.5;
    out.eye.z = midZ + 9.5;
    out.look.x = full.right - .6;
    out.look.y = .5;
    out.look.z = midZ;
  }
  // The exact Tab-key overview framing (see scroll-camera.js), so the prologue's
  // wide shot hands over to the overview without a jump: span() drives both the
  // eye distance and the lens angle.
  function overviewShot(out) {
    const trim = scrollFrame.trim || .16;
    const h = spanZ + 2 * trim;
    const w = spanX + 2 * trim;
    const span = Math.max(h * .97, w / camera.aspect + h * .1, w / (camera.aspect * (1 - .342 * h / 160)));
    const dist = Math.min(80, span / (2 * Math.tan(16 * Math.PI / 180)));
    const tangent = span / (2 * dist);
    const tilt = Math.min(.342, .45 / tangent);
    const up = Math.sqrt(1 - tilt * tilt);
    out.eye.x = midX;
    out.eye.y = up * dist;
    out.eye.z = midZ + tilt * dist;
    out.look.x = midX; out.look.y = 0; out.look.z = midZ;
    out.fov = THREE.MathUtils.radToDeg(2 * Math.atan(span / (2 * dist)));
  }
  function shotC(out) {
    overviewShot(out);
  }

  const A = {eye: {x: 0, y: 0, z: 0}, look: {x: 0, y: 0, z: 0}};
  const C = {eye: {x: 0, y: 0, z: 0}, look: {x: 0, y: 0, z: 0}};

  function use(out, wide=false) { eye.x = out.eye.x; eye.y = out.eye.y; eye.z = out.eye.z; look.x = out.look.x; look.y = out.look.y; look.z = out.look.z; fov = wide ? (out.fov ?? SPAN_FOV) : SPAN_FOV; }
  shotA(A); shotC(C); use(A);
  buildRoll();

  // The active camera setup, recomputed each tick.
  let revealEdge = full.right; // the rolled cover hides everything west of this edge
  let riseEdge = full.right;   // during the rise beat, pieces east of this edge stand up
  let revealed = 0;            // 0..1 unroll progress

  function setState(next) {
    if (state === next) return;
    state = next;
    root.dataset.stage = next;
    root.setAttribute('aria-hidden', String(next === 'hidden'));
    button.disabled = false; // clicking while loading queues the start
  }

  // ---- activation -------------------------------------------------------------
  // Clicking is always allowed: if the remaining chapters are still arriving,
  // the prologue holds at its opening beat until `ready` is signalled.
  let pendingStart = false;
  function begin() {
    if (started) return false;
    if (state === 'loading') { pendingStart = true; return false; }
    if (state !== 'ready') return false;
    started = true;
    elapsed = 0;
    target = {x: player.position.x, z: player.position.z};
    shotA(A);
    shotC(C);
    document.body.classList.remove('intro-open');
    if (mist) mist.classList.remove('on');
    setState('opening');
    return true;
  }
  button.addEventListener('click', begin);
  const onKey = event => {
    if (state !== 'ready' && state !== 'loading') return;
    if (event.code === 'Enter' || event.code === 'Space') { event.preventDefault(); begin(); }
  };
  window.addEventListener('keydown', onKey);

  // ---- per-frame drive ----------------------------------------------------------
  // Returns true while the prologue owns the camera.
  function update(dt, time) {
    if (state === 'loading' || state === 'ready') return state === 'ready' ? false : false;
    if (state === 'hidden') return false;
    elapsed += dt;
    const t = elapsed;

    if (t < mark.riseAt + T.rise) {
      // glide from the rolled close-up toward a centred framing of the first span
      const e = easeInOut(clamp01((t - mark.riseAt) / T.rise));
      frameSpan(lerp(full.right - 4, midX + spanX * .25, e), lerp(16, 46, e));
      const B = {eye: {x: eye.x, y: eye.y, z: eye.z}, look: {x: look.x, y: look.y, z: look.z}};
      const blend = (p) => ({eye: {x: lerp(A.eye.x, B.eye.x, p), y: lerp(A.eye.y, B.eye.y, p), z: lerp(A.eye.z, B.eye.z, p)},
        look: {x: lerp(A.look.x, B.look.x, p), y: lerp(A.look.y, B.look.y, p), z: lerp(A.look.z, B.look.z, p)}});
      use(blend(e));
      revealed = 0;
      revealEdge = full.right;
      if (state !== 'opening') setState('opening');
    } else if (t < mark.piecesAt) {
      const u = easeInOut(clamp01((t - mark.unrollAt) / T.unroll));
      revealed = u;
      revealEdge = lerp(full.right, full.left, u);
      frameSpan(midX, lerp(46, 150, easeInOut(clamp01((t - mark.riseAt) / (mark.piecesAt - mark.riseAt)))));
      if (state !== 'unrolling') setState('unrolling');
    } else if (t < mark.overviewAt) {
      const e = easeInOut(clamp01((t - mark.piecesAt) / T.risePieces));
      revealed = 1;
      revealEdge = full.left - 1;
      // pieces fold upright east-to-west behind a sweep line
      riseEdge = lerp(full.right, full.left, clamp01((t - mark.piecesAt) / T.risePieces));
      frameSpan(midX, lerp(150, 185, e));
      if (state !== 'rising') setState('rising');
    } else if (t < mark.mistAt) {
      const e = easeInOut(clamp01((t - mark.overviewAt) / T.overview));
      revealed = 1; revealEdge = full.left - 1;
      // glide to the Tab overview framing (the lens opens to its own wider field)
      const b = {eye: {x: eye.x, y: eye.y, z: eye.z}, look: {x: look.x, y: look.y, z: look.z}};
      fov = lerp(SPAN_FOV, C.fov, e);
      eye.x = lerp(b.eye.x, C.eye.x, e); eye.y = lerp(b.eye.y, C.eye.y, e); eye.z = lerp(b.eye.z, C.eye.z, e);
      look.x = lerp(b.look.x, C.look.x, e); look.y = lerp(b.look.y, C.look.y, e); look.z = lerp(b.look.z, C.look.z, e);
      if (state !== 'overview') setState('overview');
    } else if (t < mark.hideAt) {
      revealed = 1; revealEdge = full.left - 1;
      use(C, true);
      if (mist) mist.classList.add('on');
      if (state !== 'mist') setState('mist');
    } else {
      if (mist) mist.classList.remove('on');
      placeRoll(revealEdge, false);
      // give the lens back its gameplay far plane (the follow camera sets fov itself)
      if (camera.far !== baseFar) { camera.far = baseFar; camera.updateProjectionMatrix(); }
      setState('hidden');
      return false;
    }
    placeRoll(revealEdge, state !== 'overview' && state !== 'mist');
    return true;
  }

  function applyCamera() {
    camera.position.set(eye.x, eye.y, eye.z);
    camera.up.set(0, 1, 0);
    // the wide prologue framings stand further back than the gameplay camera's far plane
    const far=Math.max(camera.far, Math.hypot(eye.x-look.x, eye.y-look.y, eye.z-look.z)+80);
    if (camera.fov !== fov || camera.far !== far) {
      camera.fov = fov; camera.far = far; camera.updateProjectionMatrix();
    }
    camera.lookAt(look.x, look.y, look.z);
    camera.updateMatrixWorld();
    follow.focusPoint.copy(look);
  }

  /** Stage hook: is the piece at world x upright right now? */
  function pieceUpright(x) {
    if (state === 'opening' || state === 'unrolling') return 0; // sheet still rolling out flat
    if (state === 'rising') return x <= riseEdge + .6 ? 1 : 0;
    return 1; // overview / mist: the whole sheet stands
  }

  return {
    get stage() { return state; },
    get revealEdge() { return revealEdge; },
    get revealed() { return revealed; },
    get target() { return target; },
    begin,
    update,
    applyCamera,
    pieceUpright,
    setReady() {
      if (state !== 'loading') return;
      if (pendingStart) { pendingStart = false; setState('ready'); begin(); return; }
      setState('ready');
    },
    dispose() { window.removeEventListener('keydown', onKey); },
  };
}
