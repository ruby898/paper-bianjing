// 60-second launch trailer storyboard: 8 clean, silent 1080p 30fps clips.
// Each clip includes ~1s breathing room so the editor can cut to any BGM beat in Jianying.
export const FPS = 30;
export const WIDTH = 1920;
export const HEIGHT = 1080;

export const SHOTS = [
  {
    id: '01-开卷立景',
    duration: 8.5,
    mode: 'unfold',
    // Sweep from east blank/folded paper into the countryside bridge so buildings & trees pop up on camera.
    start: {x: 5.5, z: 0.4, distance: 15.5, pitch: 28, yaw: -8, fov: 28},
    end:   {x: -3.2, z: 0.2, distance: 14.0, pitch: 25, yaw:  4, fov: 27},
    unfoldFromX: 9.5,
    unfoldToX: -5.5,
    showPlayer: false,
  },
  {
    id: '02-卷首驴队',
    duration: 8.0,
    mode: 'walk',
    // Scholar walks west across the countryside bridge past the coal-carrying donkey caravan.
    start: {x: 1.6, z: 0.3, distance: 11.8, pitch: 24, yaw: 6, fov: 25},
    end:   {x: -5.2, z: 0.5, distance: 12.2, pitch: 25, yaw: -4, fov: 25},
    walkStart: [1.8, 0.18],
    showPlayer: true,
    warmup: 2.0,
  },
  {
    id: '03-汴河码头',
    duration: 8.5,
    mode: 'glide',
    // Low riverside glide across Chapter 2: tea pavilion, moored barges & 5 barge trackers.
    start: {x: -41.5, z: 1.6, distance: 16.5, pitch: 26, yaw: 10, fov: 26},
    end:   {x: -66.5, z: 0.4, distance: 15.0, pitch: 25, yaw: -6, fov: 26},
    showPlayer: false,
    warmup: 1.5,
  },
  {
    id: '04-虹桥上下',
    duration: 10.0,
    mode: 'glide',
    // Hero centerpiece: Rainbow Bridge arch, crisis barge lowering mast, rescue ropes & bustling deck.
    start: {x: -74.5, z: 2.0, distance: 17.5, pitch: 29, yaw: 18, fov: 28},
    end:   {x: -87.5, z: 0.6, distance: 13.8, pitch: 23, yaw: -14, fov: 26},
    showPlayer: false,
    warmup: 2.0,
  },
  {
    id: '05-沿河街市',
    duration: 8.5,
    mode: 'glide',
    // Bustling riverside market street: wheelwright, covered ox-carts, mansion gate & dual sedans.
    start: {x: -110.5, z: 1.4, distance: 14.5, pitch: 27, yaw: 8, fov: 26},
    end:   {x: -130.5, z: 0.4, distance: 14.0, pitch: 26, yaw: -6, fov: 26},
    showPlayer: false,
    warmup: 1.5,
  },
  {
    id: '06-城门内外',
    duration: 9.5,
    mode: 'glide',
    // Freshly refined Chapter 5: wide moat bay, N-S riverside stalls & willows, moat bridge, city gate & camels.
    start: {x: -133.2, z: 2.6, distance: 16.8, pitch: 29, yaw: 10, fov: 27},
    end:   {x: -152.5, z: 1.8, distance: 14.8, pitch: 25, yaw: -8, fov: 26},
    showPlayer: false,
    warmup: 2.0,
  },
  {
    id: '07-城内百业',
    duration: 8.5,
    mode: 'glide',
    // Inner city commerce: Sunyang Zhengdian cailou, four-horse cart, crossroads well & umbrella stalls.
    start: {x: -158.0, z: 1.2, distance: 14.8, pitch: 29, yaw: 8, fov: 26},
    end:   {x: -176.5, z: 0.4, distance: 14.2, pitch: 27, yaw: -6, fov: 26},
    showPlayer: false,
    warmup: 1.5,
  },
  {
    id: '08-全卷俯览',
    duration: 8.5,
    mode: 'overview',
    // Grand finale: high-altitude overview sweep across all six unfolded chapters of the scroll.
    start: {x: -16.0, z: 0.0, distance: 56.0, pitch: 60, yaw: 0, fov: 33},
    end:   {x: -166.0, z: 0.0, distance: 64.0, pitch: 65, yaw: 0, fov: 34},
    showPlayer: false,
    warmup: 0.5,
  },
];
