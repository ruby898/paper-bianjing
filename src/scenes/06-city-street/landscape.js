import * as T from 'three';
import {mulberry32} from '../../paper/core/rng.js';
import {streetPaper, STREET_LEFT, STREET_SEAM_X, crossStreet, road} from './terrain.js';

const sheet = {px:3072, py:2048, height:80/3};

function streetMap() {
  const leftEdge = STREET_LEFT - 8;
  const width = STREET_SEAM_X - leftEdge;
  const canvas = document.createElement('canvas');
  canvas.width = sheet.px;
  canvas.height = sheet.py;
  const ctx = canvas.getContext('2d');
  const rand = mulberry32(6061);

  const cx = (leftEdge + STREET_SEAM_X) / 2;
  ctx.translate(canvas.width / 2, canvas.height / 2);
  ctx.scale(sheet.px / width, sheet.py / sheet.height);
  ctx.translate(-cx, 0);

  // Seamless warm compacted city earth matching Ch05 west boundary
  ctx.fillStyle = '#98af79';
  ctx.fillRect(leftEdge, -sheet.height / 2, width, sheet.height);
  ctx.fillStyle = '#d4c79d';
  ctx.fillRect(leftEdge, -7.8, width, 17.2);

  // Subtle green garden tint along far north & south margins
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

  const street = [];
  for(let x=STREET_SEAM_X+.35; x>STREET_LEFT-1; x-=.22) street.push([x,road(x)]);
  const lanes = [
    [street, 2.35, 2.08],
    // Local aprons at the well and storyteller stop short of the lanes.
    [[[-177.65,-.45],[-175,-.12],[-172.98,-.62],[-171.54,-.27]],1.64,1.41],
    [[[-165.38,-.66],[-163.57,-.52],[-161.86,-.68],[-159,.51]],1.83,1.58],
    [[[-179,2.27],[-176.37,1.57],[-173.72,2.17],[-170.84,2.23]],1.44,1.18],
    [[[-167.38,2.37],[-164.15,2.76],[-161.11,2.09],[-159,2.67]],1.62,1.34],
    [[[-176,-6],[-175.2,-3.6],[-174,0]],1.62,1.39],
  ];
  ctx.lineCap='round';
  ctx.lineJoin='round';
  for(const rim of [true,false]){
    const edge=side=>crossStreet.map(([x,z,r])=>[x+side*(r+(rim ? .12 : 0)),z]);
    ctx.fillStyle=rim?'#cbb890':'#e5dac0';
    ctx.beginPath();
    for(const [x,z] of [...edge(-1),...edge(1).reverse()])ctx.lineTo(x,z);
    ctx.fill();
    for(const [points,outer,inner] of lanes){
      ctx.strokeStyle=rim?'#cbb890':'#e5dac0';
      ctx.lineWidth=rim?outer:inner;
      ctx.beginPath();
      for(const [x,z] of points)ctx.lineTo(x,z);
      ctx.stroke();
    }
  }
  // Broken tracks continue behind the wheels into the south street.
  for(const side of [-1,1]){
    for(let i=0;i<60;i++){
      const t=rand(),z=4.31+t*4.82;
      const x=-170.55-.36*(1-Math.exp(-t*9))+.425*side;
      ctx.fillStyle='#986f4014';
      ctx.fillRect(x+rand()*.062,z,.016+rand()*.025,.05+rand()*.23);
    }
  }
  for(let i=0;i<5200;i++){
    const x=STREET_LEFT+25*rand();
    const z=road(x)+(rand()-.5)*3.1;
    ctx.fillStyle=rand()<.53?'#9169421a':'#fff5da48';
    ctx.fillRect(x,z,.017+rand()*.093,.014);
  }
  for(const side of [-1,1]){
    for(let i=0;i<65;i++){
      const x=STREET_LEFT+24*rand(), z=road(x)+side*.38+(rand()-.5)*.12;
      ctx.strokeStyle='#986f4012';
      ctx.lineWidth=.015+rand()*.026;
      ctx.beginPath();
      ctx.moveTo(x,z);
      ctx.lineTo(x+.32+rand()*.84,z+rand()*.04);
      ctx.stroke();
    }
  }
  const {left,top,bottom,trim}=streetPaper;
  ctx.fillStyle='#dddcc0';
  ctx.beginPath();
  ctx.rect(leftEdge,-sheet.height/2,width,sheet.height);
  ctx.rect(left,top,STREET_SEAM_X-left+.5,bottom-top);
  ctx.fill('evenodd');
  for(const d of [0,.055,trim]){
    ctx.lineWidth=d===0 ? .067 : .018;
    ctx.strokeStyle=d===0?'#546445':'#958957';
    ctx.beginPath();
    ctx.moveTo(STREET_SEAM_X+.2,top-d);
    ctx.lineTo(left-d,top-d);
    ctx.lineTo(left-d,bottom+d);
    ctx.lineTo(STREET_SEAM_X+.2,bottom+d);
    ctx.stroke();
  }
  const tex = new T.CanvasTexture(canvas);
  tex.colorSpace = T.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

export function cityStreetLandscape(scene,materials) {
  const map=streetMap();
  const leftEdge=STREET_LEFT-8;
  const w = STREET_SEAM_X - leftEdge, h = 120;
  map.repeat.set(1, h / sheet.height);
  map.offset.set(0, 0.5 - map.repeat.y / 2);
  const page = new T.Mesh(new T.PlaneGeometry(w, h), materials.paper({map, vary: false}));
  page.rotation.x = -Math.PI / 2;
  page.position.set(leftEdge + w / 2, 0, 0);
  page.receiveShadow = true;
  page.name = 'city-street-page';
  scene.add(page);
  return page;
}
