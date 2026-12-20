import {Group, Vector3} from 'three';
import {spawnTownsfolk} from './townsfolk.js';
import {cloneVehicle} from './vehicles.js';
import {beat} from './rhythm.js';

// Match black_sedan in vehicles.py and the padded sleeve in townsfolk.py.
// The pair shares a single fold with the chair. Keep both sets of feet on
// the road and take up the small pitch of the poles at the hips.
export function carriedSedan({vehiclesAssets,townsfolkAssets,materials},phase=0){
  const root=new Group(),leaf=new Group();
  root.name='street-sedan';
  leaf.userData={hinge:true,foldAngle:Math.PI/2,flatHeight:.04,wobble:.14};
  root.add(leaf);
  const chair=cloneVehicle(vehiclesAssets,'black_sedan',materials);
  chair.rotation.y=Math.PI;
  leaf.add(chair);
  const barHeight=.415,padHeight=.466,padBack=.058;
  const bearers=[.94,-.94].map((x,i)=>{
    const actor=spawnTownsfolk(townsfolkAssets,materials,'sedan_bearer');
    actor.root.position.x=-x-padBack;
    actor.root.rotation.y=-Math.PI/2;
    actor.root.userData.idlePhase=phase+i*2.17;
    delete actor.hinge.userData.hinge;
    leaf.add(actor.root);
    return {actor,bar:new Vector3(x,barHeight,0),rest:actor.body.position.clone()};
  });
  const contact=new Vector3();
  let resting=false;
  function pose(time,open=1){
    if(!open && resting)return;
    resting=!open;
    const t=time+phase;
    const brace=beat(t,7.3,.23,2.6);
    chair.position.y=padHeight-barHeight+open*(.003*Math.sin(2.16*t)-.007*brace);
    chair.rotation.z=open*(.004*Math.sin(2.16*t+.48)+.005*brace);
    chair.updateMatrix();
    for(const {actor,bar,rest} of bearers){
      actor.pose(0,0,time,open);
      contact.copy(bar).applyMatrix4(chair.matrix);
      actor.body.position.y=rest.y+contact.y-padHeight;
      actor.body.position.z=rest.z-(contact.x+bar.x);
    }
  }
  pose(0,0);
  return {root,pose};
}
