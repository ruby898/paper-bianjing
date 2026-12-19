import {paper} from './scenes/01-countryside/terrain.js';

// Physical sheet for both cameras. Importing this must not load later scenes.
// The currently traversable part is maintained separately by scroll-world.
export const scrollFrame=Object.freeze({...paper,left:-182.2});
