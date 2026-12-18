import * as T from 'three';

export const TREE_NAMES = [
  'song_pine',
  'song_old_pine',
  'song_willow',
  'song_broadleaf',
  'song_shrub',
  'song_flower_bush',
];

/**
 * Plant a slotted cut-paper pop-up book tree/shrub/flower-bush from `public/shared/trees.glb`.
 * Uses the exact same `slotYaw` book-leaf closing mechanism & gentle breeze sway as Ch01 `plant()`.
 */
export function plantCutPaperTree(stage, treeAssets, materials, name, x, z, size = 1, angle = 0) {
  const src = treeAssets?.getObjectByName(name);
  if (!src) return null;
  const root = new T.Group();
  root.position.set(x, 0.009, z);
  root.rotation.y = angle;
  root.scale.setScalar(size);
  const model = src.clone(true);
  root.add(model);

  // Wrap each crossing slotted card in a spine so `stage.js` folds them flat like book leaves!
  for (const slot of [...model.children]) {
    const spine = new T.Group();
    slot.userData.slotYaw = slot.rotation.y;
    model.add(spine);
    spine.add(slot);
  }

  model.traverse(o => {
    if (!o.isMesh) return;
    o.material = materials.paper();
    o.receiveShadow = true;
    const layer = o.userData.layer ?? 0;
    o.position.y = layer * 0.004;
    o.userData.hinge = true;
    o.userData.foldAngle = (z < 0 ? -1 : 1) * Math.PI / 2;
  });

  // Register as 'copse' for low shrubs/flowers (no sight-assist blocking), 'willow' for tall trees
  const kind = name === 'song_shrub' || name === 'song_flower_bush' ? 'copse' : 'willow';
  stage.add(root, kind);
  return root;
}
