import * as T from 'three';
import {mulberry32} from '../../paper/core/rng.js';
import {ditchInk} from '../04-riverside-market/landscape.js';
import {REFLECT} from '../../paper/render/water.js';
import {
  GATE_SEAM_X,
  GATE_LEFT,
  gatePaper,
  feederZ, feederHalfWidth,
  moatEastBank,
  moatWestBank, westLaneX,
  road,
  wallCenterX,
} from './terrain.js';

const sheet = {
  height: 80 / 3,
  px: 3072,
  py: 2048,
};

function drawMoatWater(ctx, rand) {
  function moatPath(depth) {
    ctx.beginPath();
    for (let z = -10.5; z <= 10.5; z += 0.3) {
      const shelf = 1 + 0.14 * Math.sin(z * 1.5);
      const x = moatEastBank(z) - depth * shelf;
      z === -10.5 ? ctx.moveTo(x, z) : ctx.lineTo(x, z);
    }
    for (let z = 10.5; z >= -10.5; z -= 0.3) {
      const shelf = 1 + 0.14 * Math.cos(z * 1.4);
      const x = moatWestBank(z) + depth * shelf;
      ctx.lineTo(x, z);
    }
    ctx.closePath();
  }

  // Feeder ditch connecting Ch04's western drainage ditch with a soft flared organic mouth into the moat bay
  const feederEastX = GATE_SEAM_X + 0.25;
  const feederWestX = moatEastBank(feederZ(GATE_SEAM_X - 5)) - 0.55;
  function feederPoly(pad) {
    ctx.beginPath();
    const steps = 36;
    for (const side of [-1, 1]) {
      for (let i = 0; i <= steps; i++) {
        const t = side < 0 ? i / steps : 1 - i / steps;
        const x = feederWestX + (feederEastX - feederWestX) * t;
        const z = feederZ(x) + side * Math.max(0, feederHalfWidth(x) + pad);
        if (side < 0 && !i) ctx.moveTo(x, z);
        else ctx.lineTo(x, z);
      }
    }
    ctx.closePath();
  }

  ctx.save();
  for (const [depth, ink] of [
    [-0.18, '#949464'], [-0.13, '#c4ae7b'], [-0.07, '#93754f'], [-0.035, '#ecd5ab'],
    [0, '#aebfa9'], [0.12, '#93b2a4'], [0.32, '#7ca59e'], [0.58, '#699b98'],
  ]) {
    moatPath(depth);
    ctx.fillStyle = ink;
    ctx.fill();
  }
  // Match both the bank widths and pigment at the chapter seam.
  for (const [pad, ink] of ditchInk) {
    const wash = ctx.createLinearGradient(feederWestX, 0, feederWestX + 1.15, 0);
    wash.addColorStop(0, ink + '00');
    wash.addColorStop(.65, ink);
    feederPoly(pad);
    ctx.fillStyle = wash;
    ctx.fill();
  }

  moatPath(0);
  ctx.clip();
  for (let i = 0; i < 320; i++) {
    const z = -9.6 + rand() * 19.2;
    const wb = moatWestBank(z) + 0.30, eb = moatEastBank(z) - 0.30;
    if (eb <= wb) continue;
    const x = wb + rand() * (eb - wb);
    const len = 0.18 + rand() * 0.52;
    ctx.strokeStyle = rand() < 0.55 ? '#e1f6d780' : '#337c7e6c';
    ctx.lineWidth = 0.014 + rand() * 0.014;
    ctx.beginPath();
    ctx.moveTo(x, z);
    ctx.quadraticCurveTo(x + (rand() - 0.5) * 0.12, z + len * 0.5, x, z + len);
    ctx.stroke();
  }
  ctx.restore();
}

function gatePageMap(openLeft = false) {
  const leftEdge = openLeft ? GATE_LEFT : GATE_LEFT - 8;
  const width = GATE_SEAM_X - leftEdge;
  const canvas = document.createElement('canvas');
  canvas.width = sheet.px;
  canvas.height = sheet.py;
  const ctx = canvas.getContext('2d');
  const rand = mulberry32(5051);

  const cx = (leftEdge + GATE_SEAM_X) / 2;
  ctx.translate(canvas.width / 2, canvas.height / 2);
  ctx.scale(sheet.px / width, sheet.py / sheet.height);
  ctx.translate(-cx, 0);

  // Seamless warm compacted city earth matching Ch04 west boundary
  ctx.fillStyle = '#98af79';
  ctx.fillRect(leftEdge, -sheet.height / 2, width, sheet.height);
  ctx.fillStyle = '#d4c79d';
  ctx.fillRect(leftEdge, -7.8, width, 17.2);

  // Subtle green willow-bank tint along far north & south margins
  const northGarden = ctx.createLinearGradient(0, -8.5, 0, -6.2);
  northGarden.addColorStop(0, '#9ab078cc');
  northGarden.addColorStop(1, '#9ab07800');
  ctx.fillStyle = northGarden;
  ctx.fillRect(leftEdge, -8.5, width, 2.3);

  const southGarden = ctx.createLinearGradient(0, 8.5, 0, 6.4);
  southGarden.addColorStop(0, '#9ab078b0');
  southGarden.addColorStop(1, '#9ab07800');
  ctx.fillStyle = southGarden;
  ctx.fillRect(leftEdge, 6.4, width, 2.1);

  // Watercolor paper mottles & subtle grass strokes
  for (let i = 0; i < 3000; i++) {
    ctx.fillStyle = rand() < 0.52 ? '#fbefd51c' : '#7c934614';
    ctx.beginPath();
    ctx.ellipse(leftEdge + rand() * width, (rand() - 0.5) * sheet.height, 0.12 + rand() * 0.65, rand() * 0.25, 0, 0, 7);
    ctx.fill();
  }
  for (let i = 0; i < 3600; i++) {
    const x = leftEdge + rand() * width, z = (rand() - 0.5) * sheet.height;
    ctx.strokeStyle = rand() < 0.55 ? '#85995d28' : '#b3be8430';
    ctx.lineWidth = 0.014 + rand() * 0.012;
    ctx.beginPath();
    ctx.moveTo(x, z);
    ctx.lineTo(x + (rand() - 0.5) * 0.08, z - 0.06 - rand() * 0.09);
    ctx.stroke();
  }

  // Main Song City Gate Avenue (two-pass seamless strokes: outer rim first, inner fill second)
  const mainPts = [];
  for (let x = GATE_SEAM_X + 0.4; x >= GATE_LEFT - 0.4; x -= 0.4) mainPts.push([x, road(x)]);
  const roads = [
    {pts: mainPts, w0: 3.15, w1: 2.60, col: '#e5dac0'},
    {pts: Array.from({length: 41}, (_, i) => {
      const z = 1.1 - i * .2;
      return [westLaneX(z), z];
    }), w0: 1.52, w1: 1.25, col: '#e4d8be'},
    {pts: [[-133,.65],[-133.65,-1.35],[-135.6,-2.55]], w0: 1.55, w1: 1.31, col: '#e4d8be'},
    // Inner-city north tax-office forecourt apron
    {pts: [[-151.2, 0.75], [-153.2, -1.6], [-155.8, -1.6]], w0: 2.8, w1: 2.3, col: '#e3d8be'},
  ];
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  for (const r of roads) {
    ctx.strokeStyle = '#cbb890';
    ctx.lineWidth = r.w0;
    ctx.beginPath();
    r.pts.forEach(([x, z], i) => (i ? ctx.lineTo(x, z) : ctx.moveTo(x, z)));
    ctx.stroke();
  }
  for (const r of roads) {
    ctx.strokeStyle = r.col;
    ctx.lineWidth = r.w1;
    ctx.beginPath();
    r.pts.forEach(([x, z], i) => (i ? ctx.lineTo(x, z) : ctx.moveTo(x, z)));
    ctx.stroke();
  }
  ctx.restore();

  // Subtle compacted earth shadow band along the battered rammed-earth city wall base
  ctx.save();
  ctx.strokeStyle = '#a8967488';
  ctx.lineWidth = 2.6;
  ctx.beginPath();
  ctx.moveTo(wallCenterX(-9.2), -9.2);
  ctx.lineTo(wallCenterX(9.2), 9.2);
  ctx.stroke();
  ctx.restore();

  // Draw the wide N-S City Moat & feeder ditch over the earth base
  drawMoatWater(ctx, rand);

  // Outer scroll mount & trim
  const {left, top, bottom, trim} = gatePaper;
  const x0 = leftEdge, z0 = -sheet.height / 2;
  ctx.save();
  ctx.fillStyle = '#dddcc0';
  ctx.beginPath();
  ctx.rect(x0, z0, width, sheet.height);
  ctx.rect(openLeft ? left - 0.5 : left, top, (GATE_SEAM_X - left) + (openLeft ? 1 : 0.5), bottom - top);
  ctx.fill('evenodd');
  for (const d of [0, 0.055, trim]) {
    ctx.lineWidth = d === 0 ? 0.067 : 0.018;
    ctx.strokeStyle = d === 0 ? '#546445' : '#958957';
    ctx.beginPath();
    if (openLeft) {
      ctx.moveTo(GATE_SEAM_X + 0.2, top - d); ctx.lineTo(left - 0.2, top - d);
      ctx.moveTo(GATE_SEAM_X + 0.2, bottom + d); ctx.lineTo(left - 0.2, bottom + d);
    } else {
      ctx.moveTo(GATE_SEAM_X + 0.2, top - d);
      ctx.lineTo(left - d, top - d);
      ctx.lineTo(left - d, bottom + d);
      ctx.lineTo(GATE_SEAM_X + 0.2, bottom + d);
    }
    ctx.stroke();
  }
  ctx.restore();

  const tex = new T.CanvasTexture(canvas);
  tex.colorSpace = T.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function attachMoatInk(material) {
  const time = {value: 0};
  const base = material.onBeforeCompile;
  const cacheKey = material.customProgramCacheKey();
  material.customProgramCacheKey = () => cacheKey + '|city-moat';
  material.onBeforeCompile = shader => {
    base(shader);
    Object.assign(shader.uniforms, REFLECT.uniforms, {uFlowTime: time});
    shader.fragmentShader = `
      uniform float uFlowTime;
      uniform mat4 uReflMat;
      uniform sampler2D uReflTex;
      uniform vec4 uRefl;
    ` + shader.fragmentShader.replace('#include <opaque_fragment>', `
      float creekMask=smoothstep(.028,.125,diffuseColor.b-diffuseColor.r);
      if(creekMask>0.0){
        vec2 p=vPaperW.xz;
        float wave=sin(38.*p.x+4.*p.y-2.6*uFlowTime)+.42*sin(68.*p.x-5.*p.y-3.8*uFlowTime);
        vec4 projected=uReflMat*vec4(vPaperW,1.);
        vec2 uv=(projected.xy+uRefl.y*vec2(wave,.42*wave))/max(.001,projected.w);
        vec4 ink=texture2D(uReflTex,uv);
        vec3 mirror=ink.rgb/max(ink.a,.02)*vec3(.55,.82,.78);
        outgoingLight=mix(outgoingLight,mirror,uRefl.x*ink.a*creekMask*.60);
        outgoingLight+=creekMask*.038*smoothstep(.9,1.4,wave);
      }
      #include <opaque_fragment>
    `);
  };
  material.needsUpdate = true;
  return {time};
}

export function cityGateLandscape(scene, materials, {openLeft = false} = {}) {
  const map = gatePageMap(openLeft);
  const leftEdge = openLeft ? GATE_LEFT : GATE_LEFT - 8;
  const w = GATE_SEAM_X - leftEdge, h = 120;
  map.repeat.set(1, h / sheet.height);
  map.offset.set(0, 0.5 - map.repeat.y / 2);
  const page = new T.Mesh(new T.PlaneGeometry(w, h), materials.paper({map, vary: false}));
  page.rotation.x = -Math.PI / 2;
  page.position.set(leftEdge + w / 2, 0, 0);
  page.receiveShadow = true;
  page.name = 'city-gate-page';
  const river = attachMoatInk(page.material);
  scene.add(page);
  return {page, river};
}
