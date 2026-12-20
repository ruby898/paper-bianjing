import {Vector3} from 'three';
import {beat,storyCue} from './rhythm.js';

// Reins are modelled from a fixed grip to the bit. Both are in the same
// local coordinate system, so a moving neck never pulls the hand off the reins.
function bindRein(node){
  const neck=node.parent.children.find(n=>n.userData.gesture==='horse_neck');
  const rest=new Vector3().fromArray(node.userData.offset);
  const bit=rest.clone().add(node.position).sub(neck.position);
  const length=rest.length(), delta=new Vector3();
  rest.normalize();
  return ()=>{
    delta.copy(bit).applyQuaternion(neck.quaternion).add(neck.position).sub(node.position);
    node.scale.setScalar(delta.length()/length);
    node.quaternion.setFromUnitVectors(rest,delta.normalize());
  };
}

// Two rigid sleeve sections meet at the elbow. Project the rest bend onto
// the plane normal to the new reach so the elbow never flips sides. All
// coordinates are local to one paper leaf, including while it folds.
function bindArm(upper){
  const {anchor,forearm,grip}=upper.userData;
  const bySlot=id=>upper.parent.children.find(child=>child.userData.slot===id);
  const support=bySlot(anchor),lower=bySlot(forearm);
  const socket=new Vector3().fromArray(grip);
  const restUpper=lower.position.clone().sub(upper.position);
  const restLower=socket.clone().add(support.position).sub(lower.position);
  const a=restUpper.length(),b=restLower.length();
  restUpper.normalize();
  restLower.normalize();
  const axis=new Vector3(),bend=new Vector3(),palm=new Vector3(),arm=new Vector3();
  return ()=>{
    palm.copy(socket).applyQuaternion(support.quaternion).add(support.position);
    axis.subVectors(palm,upper.position);
    const reach=Math.max(1e-6,axis.length());
    axis.divideScalar(reach);
    const along=(a*a-b*b+reach*reach)/(2*reach);
    const height=Math.sqrt(Math.max(0,a*a-along*along));
    bend.copy(restUpper).addScaledVector(axis,-restUpper.dot(axis)).normalize();
    arm.copy(axis).multiplyScalar(along).addScaledVector(bend,height);
    lower.position.copy(upper.position).add(arm);
    upper.quaternion.setFromUnitVectors(restUpper,arm.normalize());
    lower.quaternion.setFromUnitVectors(restLower,arm.subVectors(palm,lower.position).normalize());
  };
}

function waterStroke(time){
  return beat(time,5.25,.38,3.91);
}

// Embedded people share the building's fold. Only the little cut-outs turn.
export function bindGestures(root, seed = 0) {
  const joints = [],arms=[];
  root.traverse(node => {
    if (!node.userData.gesture) return;
    const {gesture, facing = 0} = node.userData;
    if(gesture==='grip')return;
    if(gesture==='upper_arm'){
      arms.push(bindArm(node));
      return;
    }
    const phase = (seed + joints.length) * 2.39996;
    joints.push({node, y:node.position.y, gesture, phase, sin: Math.sin(facing), cos: Math.cos(facing)});
  });
  if (!joints.length) return null;
  // Evaluate each support before the pieces attached to it, regardless of GLB order.
  const priority=({gesture})=>Number(gesture==='balance'||gesture==='horse_neck');
  joints.sort((a,b)=>priority(b)-priority(a));
  for(const joint of joints){
    if(joint.gesture==='ride')joint.mount=joint.node.parent.children.find(n=>n.userData.gesture==='horse_neck');
    if(joint.gesture==='rein')joint.follow=bindRein(joint.node);
    if(joint.gesture==='hanging_basket'){
      joint.yoke=joint.node.parent.children.find(n=>n.userData.gesture==='balance');
      joint.offset=joint.node.position.clone().sub(joint.yoke.position);
    }
    if(joint.gesture==='steady')joint.yoke=joint.node.parent.getObjectByName('sw_porter_yoke');
  }
  let sleeping=false;
  return (time, open = 1) => {
    if(!open&&sleeping)return;
    sleeping=!open;
    for (const {node, y, gesture, phase, sin, cos, yoke, offset, follow, mount} of joints) {
      const wave = time * (1.35 + .25 * Math.cos(phase)) + phase;
      const rise = (.5 + .5 * Math.sin(wave)) ** 3 * open;
      let tilt = 0, turn = 0;
      switch (gesture) {
        case 'horse_neck': {
          const dip=beat(time+phase,7.7,1.1,2.6);
          node.rotation.set(0,.044*Math.sin(wave*.52)*open,(-.135*dip+.02*Math.sin(wave))*open);
          continue;
        }
        case 'ride':
          tilt=.52*mount.rotation.z-.04*rise;
          turn=.17*Math.sin(wave*.52)*open;
          break;
        case 'drive':
        case 'push_cart': {
          // Glance along the traces, then the rear porter braces a beat later.
          const delay=gesture==='push_cart' ? .48 : 0;
          tilt=-.12*beat(time-delay,5.6,.75,1.86)*open;
          turn=(gesture==='push_cart' ? .08 : .21)*Math.sin(wave*.52)*open;
          break;
        }
        case 'horse_tail':
          node.rotation.x=.29*Math.sin(wave*2.8)*beat(time+phase,5.8,.6,1.95)*open;
          continue;
        case 'rein': follow(); continue;
        case 'hanging_basket':
          node.position.copy(offset).applyQuaternion(yoke.quaternion).add(yoke.position);
          node.rotation.x=.064*Math.sin(time*2+phase*.32)*open;
          node.rotation.z=.026*Math.sin(time*2+phase*.3)*open;
          continue;
        case 'fringe': tilt=.128*Math.sin(time*2.14+.18*phase)*open; break;
        case 'well_watch':
          node.rotation.x=(.34-.24*waterStroke(time))*open;
          continue;
        case 'watch': {
          const pitch=(.05+.15*beat(time+phase*.08,6.6,.22,2.5))*open;
          node.rotation.set(cos*pitch,.19*Math.sin(wave*.61)*open,-sin*pitch);
          continue;
        }
        case 'signal':
        case 'haul': {
          const pitch=(gesture==='haul' ? .24*beat(time,3,1.1,1.45):-.38*beat(time+phase*.05,6.6,.2,1.95))*open;
          node.rotation.set(cos*pitch,0,-sin*pitch);
          continue;
        }
        case 'winch':
          node.rotation.z=-.26*beat(time,3,1.1,1.45)*open;
          continue;
        case 'catch_rope':
          node.rotation.z=.17*beat(time,3,1.1,1.45)*open;
          continue;
        case 'push_pole':
          node.rotation.z=(.17*beat(time+phase*.04,3,.1,1.88)-.038)*open;
          continue;
        case 'strike': {
          // Two strokes and an inspection pause. Keep the tool above its rest stop.
          const stroke=beat(time,4.15,.28,.98)+.72*beat(time,4.15,1.42,.82);
          tilt=.46*stroke*open;
          break;
        }
        case 'lantern': tilt = .083 * Math.sin(wave) * open; break;
        case 'well_line':
        case 'draw_water':
          // The hands and pail travel together. The line stays taut.
          node.position.y=y+.109*waterStroke(time)*open;
          continue;
        case 'well_ripple': {
          // Appear only as the bottom crosses the surface, then sink below it.
          const t=time%5.25;
          const age=t<3.96 ? t-.86 : t-3.96;
          const progress=Math.min(1,Math.max(0,age/1.1));
          node.scale.setScalar(.51+.49*progress);
          node.position.y=y-.002+.004*Math.sin(progress*Math.PI)*open;
          continue;
        }
        case 'look':
        case 'glance':
          turn = (.22 * Math.sin(wave * .64) + .07 * Math.sin(wave * 1.4)) * open;
          tilt = -.14 * rise;
          break;
        case 'sleep': tilt = -.06 * rise; break;
        case 'sip': tilt = .82 * beat(time+phase,7.2,.73,3.14) * open; break;
        case 'offer':
        case 'gesture':
          tilt=node.name.startsWith('street_storyteller_') ? (.08+.59*storyCue(time))*open : .38*rise;
          break;
        case 'point': tilt = .19 * rise; break;
        case 'balance': tilt = .044 * Math.sin(time * 2 + phase) * open; break;
        case 'pendulum':
          tilt = -node.parent.rotation.z;
          node.rotation.x = .065 * Math.sin(time * 2.2 + phase) * open;
          node.rotation.z = tilt;
          continue;
        case 'steady': tilt = yoke.rotation.z; break;
        case 'bundle': tilt = .11 * Math.sin(wave) * open; break;
        case 'rest': tilt = .14 * Math.sin(wave) * open; break;
      }
      node.rotation.set(-sin * tilt, turn, cos * tilt);
    }
    for(const follow of arms)follow();
  };
}
