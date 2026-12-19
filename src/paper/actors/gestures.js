// Embedded people share the building's fold. Only the little cut-outs turn.
export function bindGestures(root, seed = 0) {
  const joints = [];
  root.traverse(node => {
    if (!node.userData.gesture) return;
    const {gesture, facing = 0} = node.userData;
    const phase = (seed + joints.length) * 2.39996;
    joints.push({node, y:node.position.y, gesture, phase, sin: Math.sin(facing), cos: Math.cos(facing)});
  });
  if (!joints.length) return null;
  // Drive the yoke before both the grip and suspended baskets.
  joints.sort((a,b)=>Number(b.gesture==='balance')-Number(a.gesture==='balance'));
  for(const joint of joints){
    if(joint.gesture==='steady')joint.yoke=joint.node.parent.getObjectByName('sw_porter_yoke');
  }
  return (time, open = 1) => {
    for (const {node, y, gesture, phase, sin, cos, yoke} of joints) {
      const beat = time * (1.35 + .25 * Math.cos(phase)) + phase;
      const rise = (.5 + .5 * Math.sin(beat)) ** 3 * open;
      let tilt = 0, turn = 0;
      switch (gesture) {
        case 'lantern': tilt = .083 * Math.sin(beat) * open; break;
        case 'well_line':
        case 'draw_water': {
          const lift = .109 * (.5 - .5 * Math.cos(time * 1.85)) * open;
          if (gesture === 'well_line') node.scale.y = 1 - lift / .16;
          else node.position.y = y + lift;
          continue;
        }
        case 'look':
        case 'glance':
          turn = (.22 * Math.sin(beat * .64) + .07 * Math.sin(beat * 1.4)) * open;
          tilt = -.14 * rise;
          break;
        case 'sleep': tilt = -.06 * rise; break;
        case 'sip': tilt = .82 * rise; break;
        case 'offer':
        case 'gesture': tilt = .38 * rise; break;
        case 'point': tilt = .19 * rise; break;
        case 'balance': tilt = .044 * Math.sin(time * 2 + phase) * open; break;
        case 'pendulum':
          tilt = -node.parent.rotation.z;
          node.rotation.x = .065 * Math.sin(time * 2.2 + phase) * open;
          node.rotation.z = tilt;
          continue;
        case 'steady': tilt = yoke.rotation.z; break;
        case 'bundle': tilt = .11 * Math.sin(beat) * open; break;
        case 'rest': tilt = .14 * Math.sin(beat) * open; break;
      }
      node.rotation.set(-sin * tilt, turn, cos * tilt);
    }
  };
}
