import * as T from 'three';
import {createGLTFLoader} from '../../src/paper/core/gltf.js';
import {state} from '../../src/paper/core/state.js';
import {createRenderer} from '../../src/paper/render/renderer.js';
import {createLights} from '../../src/paper/render/lights.js';
import {createMaterials} from '../../src/paper/render/materials.js';
import {createPost} from '../../src/paper/render/post.js';
import {createFollowCamera} from '../../src/paper/camera/follow.js';
import {createScrollWorld} from '../../src/scroll-world.js';
import {loadStock} from '../../src/paper/actors/stock.js';
import {plantCountry} from '../../src/scenes/01-countryside/furnish.js';
import {villagers} from '../../src/scenes/01-countryside/villagers.js';
import {crossroads} from '../../src/scenes/01-countryside/crossroads.js';
import {caravan} from '../../src/scenes/01-countryside/caravan.js';
import {placeYard} from '../../src/scenes/01-countryside/yard.js';
import {placeInn} from '../../src/scenes/01-countryside/inn.js';
import {arrange} from '../../src/scenes/01-countryside/planting.js';
import {traveller} from '../../src/scenes/01-countryside/traveller.js';
import {landscape} from '../../src/scenes/01-countryside/landscape.js';
import {paperStage} from '../../src/scenes/01-countryside/stage.js';
import {paper} from '../../src/scenes/01-countryside/terrain.js';
import {path} from '../../src/scenes/01-countryside/route.js';
import {SHOTS, FPS, WIDTH, HEIGHT} from './shots.js';

const statusEl = document.querySelector('#log');
const log = msg => {
  console.log('[trailer]', msg);
  if (statusEl) statusEl.textContent = msg;
};

const canvas = document.querySelector('#world');
canvas.style.cssText = `width:${WIDTH}px;height:${HEIGHT}px;display:block;`;
Object.defineProperty(window, 'devicePixelRatio', {value: 1});

function easeInOut(t) {
  const k = Math.max(0, Math.min(1, t));
  return k * k * (3 - 2 * k);
}

function lerpPose(a, b, u) {
  const lerp = T.MathUtils.lerp;
  return {
    x: lerp(a.x, b.x, u),
    z: lerp(a.z, b.z, u),
    distance: lerp(a.distance, b.distance, u),
    pitch: lerp(a.pitch, b.pitch, u),
    yaw: lerp(a.yaw, b.yaw, u),
    fov: lerp(a.fov, b.fov, u),
  };
}

function applyCamera(camera, pose) {
  const pitch = pose.pitch * Math.PI / 180;
  const yaw = pose.yaw * Math.PI / 180;
  const radial = pose.distance * Math.cos(pitch);
  camera.fov = pose.fov;
  camera.aspect = WIDTH / HEIGHT;
  camera.position.set(
    pose.x + radial * Math.sin(yaw),
    pose.distance * Math.sin(pitch),
    pose.z + radial * Math.cos(yaw),
  );
  camera.lookAt(pose.x, 0.35, pose.z);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
}

async function run() {
  log('Loading all 6 chapters...');
  const quality = (state.quality = 'med');
  const {renderer, setSize} = createRenderer({canvas, quality});
  setSize(WIDTH, HEIGHT);

  const scene = new T.Scene();
  const scenery = new T.Group();
  scenery.name = 'world';
  scene.add(scenery);

  const stage = paperStage(scenery);
  const follow = createFollowCamera({world: stage, aspect: WIDTH / HEIGHT});
  const {camera} = follow;
  const materials = createMaterials({quality});
  const lights = createLights({scene, quality});
  const post = createPost({renderer, scene, camera, quality});
  post.setSize(WIDTH, HEIGHT);

  const loader = createGLTFLoader();
  const [gltf, avatar, townsfolkGltf, vehiclesGltf, treesGltf, countryStock] = await Promise.all([
    loader.loadAsync('/scenes/01-countryside/paper.glb?v=willow-light'),
    loader.loadAsync('/scholar.glb'),
    loader.loadAsync('/shared/townsfolk.glb'),
    loader.loadAsync('/shared/vehicles.glb'),
    loader.loadAsync('/shared/trees.glb'),
    loadStock(['animals', 'home', 'fields', 'boats', 'transport', 'road', 'flora', 'buildings']),
    materials.ready,
  ]);

  const creek = landscape(scene, materials, stage, {openLeft: true, stock: countryStock});
  arrange((...args) => plantCountry(countryStock, stage, gltf.scene, materials, ...args));
  const village = villagers(gltf.scene, materials, scenery.getObjectByName('well-rim'), countryStock);
  scenery.add(village.root);
  placeInn(stage, gltf.scene, materials, village.host);
  placeYard(stage, gltf.scene, materials, countryStock);
  const west = crossroads(stage, gltf.scene, materials, scenery, village, countryStock);
  const procession = caravan(gltf.scene, materials, stage, countryStock);
  procession.root.name = 'life_animals';
  scene.add(procession.root);

  const scroll = createScrollWorld({
    seamX: paper.left,
    paper,
    basePath: path,
    loaders: [
      async () => {
        const {mountWharf} = await import('/src/scenes/02-wharf/index.js');
        return mountWharf({scene, scenery, materials, stage, sharedAssets: gltf.scene, openLeft: true});
      },
      async () => {
        const {mountRainbowBridge} = await import('/src/scenes/03-rainbow-bridge/index.js');
        return mountRainbowBridge({scene, scenery, materials, stage, sharedAssets: gltf.scene, townsfolkAssets: townsfolkGltf.scene, openLeft: true});
      },
      async () => {
        const {mountRiversideMarket} = await import('/src/scenes/04-riverside-market/index.js');
        return mountRiversideMarket({scene, scenery, materials, stage, sharedAssets: gltf.scene, townsfolkAssets: townsfolkGltf.scene, vehiclesAssets: vehiclesGltf.scene, treeAssets: treesGltf.scene, openLeft: true});
      },
      async () => {
        const {mountCityGate} = await import('/src/scenes/05-city-gate/index.js');
        return mountCityGate({scene, scenery, materials, stage, sharedAssets: gltf.scene, townsfolkAssets: townsfolkGltf.scene, vehiclesAssets: vehiclesGltf.scene, treeAssets: treesGltf.scene, openLeft: true});
      },
      async () => {
        const {mountCityStreet} = await import('/src/scenes/06-city-street/index.js');
        return mountCityStreet({scene, scenery, materials, stage, sharedAssets: gltf.scene, townsfolkAssets: townsfolkGltf.scene, vehiclesAssets: vehiclesGltf.scene, treeAssets: treesGltf.scene});
      },
    ],
  });

  while (scroll.segmentCount < 6) {
    if (!(await scroll.ensureLoaded(0, true))) throw new Error('Failed to load all 6 chapters');
  }

  const player = traveller(avatar, materials, scene, scroll.path);
  const token = document.body.dataset.token || '';
  const dt = 1 / FPS;
  const focusVec = new T.Vector3();
  const dummyAnchor = {position: new T.Vector3()};

  const filterIds = new URLSearchParams(location.search).get('shots')?.split(',').filter(Boolean);
  const queue = filterIds?.length ? SHOTS.filter(s => filterIds.includes(s.id)) : SHOTS;

  let motionTime = 0;
  for (const shot of queue) {
    const totalFrames = Math.round(shot.duration * FPS);
    log(`Starting ${shot.id} (${totalFrames} frames)...`);

    player.group.visible = !!shot.showPlayer;
    if (shot.mode === 'unfold') {
      // Start folded flat, then let the pop-up wave sweep across the countryside!
      stage.setOverview(false);
      dummyAnchor.position.set(shot.unfoldFromX, 0, 0);
      for (let w = 0; w < 90; w++) {
        stage.update(0.05, w * 0.05, dummyAnchor, [], false, 0, () => false);
      }
    } else {
      stage.setOverview(true);
      stage.update(0.1, motionTime, player, procession.root.children, false, 0);
    }

    if (shot.mode === 'walk' && shot.walkStart) {
      player.teleport(shot.walkStart[0], shot.walkStart[1], -1, 0);
    } else {
      player.teleport(shot.start.x, shot.start.z, -1, 0);
    }

    // Optional warmup so boats, walkers & donkeys are mid-stride on frame 0
    const warmupSteps = Math.round((shot.warmup || 0) * FPS);
    for (let w = 0; w < warmupSteps; w++) {
      motionTime += dt;
      village.update(motionTime);
      west.update(dt, motionTime, player.position);
      scroll.update(dt, motionTime, player.position);
      procession.update(dt, false);
      creek.time.value = motionTime;
      materials.update(dt);
    }

    await fetch(`/start/${encodeURIComponent(shot.id)}`, {
      method: 'POST',
      headers: {'x-token': token},
    });

    for (let f = 0; f < totalFrames; f++) {
      const u = easeInOut(f / Math.max(1, totalFrames - 1));
      const pose = lerpPose(shot.start, shot.end, u);
      motionTime += dt;
      state.time = motionTime;

      if (shot.mode === 'walk') {
        const dir = scroll.path.along(player.position, -1);
        player.update(dt, dir);
        // Track player smoothly while preserving gentle start->end framing drift
        pose.x = T.MathUtils.lerp(pose.x, player.position.x, 0.55);
        pose.z = T.MathUtils.lerp(pose.z, player.position.z, 0.35);
      } else {
        player.position.set(pose.x, 0.012, pose.z);
      }

      village.update(motionTime);
      west.update(dt, motionTime, player.position);
      scroll.update(dt, motionTime, player.position);
      procession.update(dt, shot.mode === 'walk');
      creek.time.value = motionTime;
      materials.update(dt);

      applyCamera(camera, pose);

      if (shot.mode === 'unfold') {
        const waveX = T.MathUtils.lerp(shot.unfoldFromX, shot.unfoldToX, u);
        dummyAnchor.position.set(waveX, 0, 0);
        stage.update(dt, motionTime, dummyAnchor, procession.root.children, false, 3.2, null);
      } else {
        stage.setOverview(true);
        stage.update(dt, motionTime, player, procession.root.children, false, 0);
      }

      focusVec.set(pose.x, 0.35, pose.z);
      lights.update(dt, {position: focusVec}, camera);

      post.enabled = shot.mode !== 'overview';
      post.setFocus(focusVec);
      post.render(dt);

      // Synchronously snapshot the drawing buffer right after render!
      const dataUrl = canvas.toDataURL('image/jpeg', 0.94);
      const bin = atob(dataUrl.split(',')[1]);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);

      const res = await fetch(`/frame/${encodeURIComponent(shot.id)}`, {
        method: 'POST',
        headers: {'x-token': token, 'content-type': 'image/jpeg'},
        body: bytes,
      });
      if (!res.ok) throw new Error(`Frame upload failed on ${shot.id} #${f}`);

      if (f % 30 === 0 || f === totalFrames - 1) {
        log(`${shot.id}: ${f + 1}/${totalFrames} frames`);
      }
    }

    const fin = await fetch(`/finish/${encodeURIComponent(shot.id)}`, {
      method: 'POST',
      headers: {'x-token': token},
    });
    if (!fin.ok) throw new Error(`Finish failed on ${shot.id}`);
  }

  await fetch('/done', {method: 'POST', headers: {'x-token': token}});
  log('ALL SHOTS RENDERED');
  document.title = 'TRAILER_DONE';
}

run().catch(err => {
  console.error(err);
  log('ERROR: ' + err.message);
  document.title = 'TRAILER_ERROR';
});
