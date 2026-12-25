// Papertrails 5a284f7 modules used by this hand-placed scroll.
import * as shared from './config/shared.js';
import { palette, lights, QUALITY, post, dof } from './config/render.js';
import { spring } from './config/fold.js';
import { player, camera } from './config/player.js';
import { world, book } from './config/world.js';
import { audio } from './config/audio.js';

export const TILE_SIZE = shared.TILE_SIZE;
export const CONFIG = {
  ...shared, palette, player, world, book,
  QUALITY: { ...QUALITY, low: { ...QUALITY.low, maxDpr: 1.5 } },
  // Folding is visual only. Keep the traveller's surface-specific footsteps.
  audio:{...audio,flap:{...audio.flap,gain:0},music:{gain:1.35,overture:.75}},
  // Let the crease slow before it locks. A large roof should settle with
  // a small flex, and land without a sharp kick when the page closes.
  spring:{...spring,stiffness:48,damping:6.6,dampingLarge:.9,
    flutterDamping:.10,wobble:.038,downAnticipation:.45,
    downStiffness:9,downPull:3.6,restitution:.12},
  camera:{...camera,distance:13.4,pitchDeg:45,screenUp:.48,screenRight:-.79},
  // White stock in spring daylight. Keep the upstream fibre, shadow and grading passes.
  lights:{
    ...lights,background:'#cbd1bb',
    key:{...lights.key,color:'#fff1db'},
    fill:{...lights.fill,color:'#d9e5e0'},
    hemi:{...lights.hemi,sky:'#f5faf6',ground:'#c8bca4',intensity:.56},
    // 远处统一淡入同一种纸色，右侧不再单独加一层青白雾
    fade:{...lights.fade,color:'#c0c6af',amount:.36},
    paper:{...lights.paper,fibreCloud:.054,crumple:.62},
  },
  post:{...post,tint:[1,.99,1],greenDesat:.3,split:.009,contrast:1.04},
  dof:{...dof,focusBand:.62,farGain:.48,maxBlurPx:8.4},
};
export const qualitySettings = (level) => CONFIG.QUALITY[level] ?? CONFIG.QUALITY.med;
