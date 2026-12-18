import {CONFIG} from './paper/core/config.js';

// Coordinates multi-segment scroll roaming. The opening chapter stays self-contained;
// when the next segment loads, its bounds, clearance, ground height and road guidance
// splice onto the seam without resetting actors or camera.
export function createScrollWorld({seamX,paper,basePath,loadNext,loaders}){
  const pack=2*CONFIG.player.radius;
  const radius=CONFIG.player.radius;
  const scrollPaper={...paper};
  const bounds={...basePath.bounds};
  const segments=[{left:paper.left,right:paper.right,path:basePath}];
  const updaters=[];
  const queue=loaders ? [...loaders] : (loadNext ? [loadNext] : []);
  let nextIdx=0;
  let loading=null;
  let loaded=false;

  function segmentAt(x){
    for(const seg of segments){
      if(x>=seg.left && x<=seg.right)return seg;
    }
    return x<segments.at(-1).left ? segments.at(-1) : segments[0];
  }

  function clearance(x,z){
    let space=Math.min(x-bounds.left,bounds.right-x,z-bounds.top,bounds.bottom-z);
    if(segments.length===1){
      return Math.min(space,basePath.clearance(x,z));
    }
    // Near the seam (within 0.6 units) combine both segments' interior obstacles
    // while ignoring the internal seam wall so the scholar walks across smoothly.
    const seg=segmentAt(x);
    if(seg.path.interiorClearance){
      space=Math.min(space,seg.path.interiorClearance(x,z));
    }else{
      const raw=seg.path.clearance(x,z);
      // When crossing the east-west seam, chapter 1's own bounds.left wall is removed.
      if(seg===segments[0] && x<basePath.bounds.left+1.4){
        const seamDist=x-basePath.bounds.left;
        if(raw>=seamDist-1e-4){
          space=Math.min(space,1);
        }else{
          space=Math.min(space,raw);
        }
      }else{
        space=Math.min(space,raw);
      }
    }
    // Check neighbouring segment obstacles within 0.6 of any internal seam.
    for(let i=0;i<segments.length-1;i++){
      const seam=segments[i].left;
      if(Math.abs(x-seam)<.6){
        const other=seg===segments[i]?segments[i+1]:segments[i];
        if(other.path.interiorClearance){
          space=Math.min(space,other.path.interiorClearance(x,z));
        }
      }
    }
    return space;
  }

  const isWalkable=(x,z)=>clearance(x,z)>=radius;

  const path={
    bounds,
    clearance,
    isWalkable,
    heightAt:(x,z)=>segmentAt(x).path.heightAt(x,z),
    surfaceAt:(x,z)=>segmentAt(x).path.surfaceAt(x,z),
    pickRay(ray){
      // First let any segment with a raised 3D bridge deck test its own ray pick.
      for(let i=segments.length-1;i>=1;i--){
        if(segments[i].path.pickElevatedRay){
          const hit=segments[i].path.pickElevatedRay(ray);
          if(hit)return hit;
        }
      }
      // Intersect ground plane to decide which segment owns the pick, then delegate.
      if(!(ray.direction.y<0) || !(ray.origin.y>0))return null;
      const t=(.012-ray.origin.y)/ray.direction.y;
      if(t<0)return null;
      const x=ray.origin.x+t*ray.direction.x;
      const seg=segmentAt(x);
      if(seg===segments[0] && segments.length>1){
        // On chapter 1 when chapter 2 is attached, still let pickRay test bridge first.
        const hit=seg.path.pickRay(ray);
        if(hit)return hit;
        const z=ray.origin.z+t*ray.direction.z;
        return this.pick(x,z);
      }
      return seg.path.pickRay ? seg.path.pickRay(ray) : this.pick(x,ray.origin.z+t*ray.direction.z);
    },
    pick(x,z){
      const seg=segmentAt(x);
      if(seg===segments[0] && segments.length>1){
        // Near seam, chapter 1's own pick rejects x < basePath.bounds.left + radius;
        // use unified clearance instead.
        if(x<basePath.bounds.left+radius+.2)return isWalkable(x,z)?{x,z}:null;
      }
      return seg.path.pick(x,z);
    },
    nearRoad:(x,z)=>segmentAt(x).path.nearRoad(x,z),
    along({x,z},dir){
      if(!dir || (x<=bounds.left+radius+.012 && dir<0) || (x>=bounds.right-radius-.012 && dir>0)){
        return {x:0,z:0};
      }
      const seg=segmentAt(x);
      const segIdx=segments.indexOf(seg);
      if(segIdx<segments.length-1 && x<=seg.left+pack+radius+.4 && dir<0){
        // Keep following the road seamlessly across the seam into the next chapter.
        return {x:-1,z:0};
      }
      return seg.path.along({x,z},dir);
    },
  };

  function attachSegment({left,right,path:segPath,update}){
    const segRight=right ?? scrollPaper.left;
    segments.push({left,right:segRight,path:segPath});
    scrollPaper.left=Math.min(scrollPaper.left,left);
    bounds.left=scrollPaper.left+pack;
    if(update)updaters.push(update);
    loaded=true;
  }

  function ensureLoaded(playerX,overview=false){
    if(loading || nextIdx>=queue.length)return loading;
    if(!overview && playerX>scrollPaper.left+11.4)return null;
    const loader=queue[nextIdx];
    loading=Promise.resolve(loader()).then(seg=>{
      nextIdx++;
      loading=null;
      if(seg)attachSegment(seg);
      return seg;
    }).catch(err=>{
      console.error('Failed to load next scroll segment:',err);
      loading=null;
      return null;
    });
    return loading;
  }

  function update(dt,motionTime,playerPos){
    for(const fn of updaters)fn(dt,motionTime,playerPos);
  }

  return {
    paper:scrollPaper,
    path,
    attachSegment,
    ensureLoaded,
    update,
    get loaded(){return loaded},
    get segmentCount(){return segments.length},
  };
}
