import {Box3,Vector3} from 'three';
import {CONFIG} from './paper/core/config.js';

// Coordinates multi-segment scroll roaming. The opening chapter stays self-contained;
// when the next segment loads, its bounds, clearance, ground height and road guidance
// splice onto the seam without resetting actors or camera.
export function createScrollWorld({seamX,paper,basePath,firstRoot,loadNext,loaders,onError=null}){
  const radius=CONFIG.player.radius;
  const scrollPaper={...paper};
  const bounds={...basePath.bounds};
  function segment(left,right,path,root,update){
    // Include overhanging roofs and the mirrored silhouettes below the page.
    const volume=new Box3(new Vector3(left-5,-10,paper.top-5),new Vector3(right+5,10,paper.bottom+5));
    return {left,right,path,root,update,volume,active:true};
  }
  const segments=[segment(paper.left,paper.right,basePath,firstRoot)];
  const queue=loaders ? [...loaders] : (loadNext ? [loadNext] : []);
  let nextIdx=0;
  let loading=null;
  let loaded=false;
  let retryAt=0;

  function segmentAt(x){
    for(const seg of segments){
      if(x>=seg.left && x<=seg.right)return seg;
    }
    return x<segments.at(-1).left ? segments.at(-1) : segments[0];
  }

  function nearSeam(x){
    for(let i=0;i<segments.length-1;i++){
      if(Math.abs(x-segments[i].left)<.6)return true;
    }
    return false;
  }

  function clearance(x,z){
    let space=Math.min(x-bounds.left,bounds.right-x,z-bounds.top,bounds.bottom-z);
    if(segments.length===1){
      return Math.min(space,basePath.clearance(x,z));
    }
    // Near the seam (within 0.6 units) combine both segments' interior obstacles
    // while ignoring the internal seam wall so the scholar walks across smoothly.
    const seg=segmentAt(x);
    const interior=seg.path.interiorClearance||seg.path.clearance;
    space=Math.min(space,interior(x,z));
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
      // Ground picks and keyboard movement share bounds even across former page edges.
      const z=ray.origin.z+t*ray.direction.z;
      if(nearSeam(x))return this.pick(x,z);
      const seg=segmentAt(x);
      return seg.path.pickRay ? seg.path.pickRay(ray) : this.pick(x,z);
    },
    pick(x,z){
      if(nearSeam(x)){
        return isWalkable(x,z)?{x,z}:null;
      }
      return segmentAt(x).path.pick(x,z);
    },
    nearRoad:(x,z)=>segmentAt(x).path.nearRoad(x,z),
    along({x,z},dir){
      if(!dir || (x<=bounds.left+radius+.012 && dir<0) || (x>=bounds.right-radius-.012 && dir>0)){
        return {x:0,z:0};
      }
      const seg=segmentAt(x);
      const segIdx=segments.indexOf(seg);
      if(segIdx<segments.length-1 && x<=seg.left+radius+.4 && dir<0){
        // Keep following the road seamlessly across the seam into the next chapter.
        return {x:-1,z:0};
      }
      return seg.path.along({x,z},dir);
    },
  };

  function attachSegment({left,right,path:segPath,chapter,update}){
    const segRight=right ?? scrollPaper.left;
    segments.push(segment(left,segRight,segPath,chapter,update));
    scrollPaper.left=Math.min(scrollPaper.left,left);
    bounds.left=scrollPaper.left;
    loaded=true;
  }

  function ensureLoaded(playerX,force=false,westEdge=playerX){
    if(loading || nextIdx>=queue.length)return loading;
    if(!force && Date.now()<retryAt)return null;
    // Allow a full street block for decoding, and at least 14 units beyond
    // the viewport even in the wide or oblique views. X decreases westward.
    if(!force && playerX-scrollPaper.left>28 && westEdge-scrollPaper.left>14)return null;
    const loader=queue[nextIdx];
    loading=Promise.resolve(loader()).then(seg=>{
      nextIdx++;
      loading=null;
      retryAt=0;
      if(seg)attachSegment(seg);
      return seg;
    }).catch(err=>{
      console.error('Failed to load next scroll segment:',err);
      loading=null;
      retryAt=Date.now()+4000;
      onError?.(err);
      return null;
    });
    return loading;
  }

  // Keep a generous shadow/animation apron. For wide screens and camera
  // changes the live and destination frusta can extend it in either direction.
  function setView(x,{overview,margin=0,inFrame}){
    const reach=45+margin;
    for(const seg of segments){
      seg.active=overview || (x>=seg.left-reach && x<=seg.right+reach) || !!inFrame?.(seg.volume);
      if(seg.root)seg.root.visible=seg.active;
    }
  }

  function update(dt,motionTime,playerPos){
    for(const seg of segments)if(seg.active)seg.update?.(dt,motionTime,playerPos);
  }

  return {
    paper:scrollPaper,
    path,
    chapterAt:x=>segments.indexOf(segmentAt(x)),
    setView,
    attachSegment,
    ensureLoaded,
    update,
    get loaded(){return loaded},
    get segmentCount(){return segments.length},
  };
}
