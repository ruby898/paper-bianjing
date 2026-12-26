import {BatchedMesh, Group, Vector3} from 'three';

// Only loose stock props qualify. Never classify a sleeve, roof layer or
// moving joint by its size, or measure a model in its compressed fold pose.
const decor=new Set([
  'leaf_onion','market_greens','woven_basket','wide_dish','wine_ewer','tea_cup',
  'bamboo_tray','eating_set','slips','plum_vase','oil_jar','grain_sack',
]);

export function prunePropShadows(root){
  const size=new Vector3();
  root.traverse(node=>{
    if(!node.isMesh || !node.castShadow || !decor.has(node.userData.prototypeId))return;
    const geometry=node.geometry;
    if(!geometry.boundingBox)geometry.computeBoundingBox();
    geometry.boundingBox.getSize(size);
    for(let p=node;p && p!==root;p=p.parent){
      // A compressed hinge can stretch back to its full depth.
      size.multiplyScalar(Math.max(Math.abs(p.scale.x),Math.abs(p.scale.y),
        Math.abs(p.scale.z),p.userData.hinge?1:0));
    }
    // The diagonal bounds the world extent even when the card rotates.
    if(size.length()<.25)node.castShadow=false;
  });
}

// Keep the original transform hierarchy (including joints), materials and
// picking targets. The proxy lives in the scene only during post.render().
class PaperBatch extends BatchedMesh {
  constructor(meshes,material){
    const ids=new Map();
    let vertices=0,indices=0;
    for(const {geometry} of meshes){
      if(ids.has(geometry))continue;
      vertices+=geometry.attributes.position.count;
      indices+=geometry.index.count;
      ids.set(geometry,null);
    }
    super(meshes.length,vertices,indices,material);
    this.castShadow=this.receiveShadow=true;
    // The whole-batch sphere goes stale as actors move. BatchedMesh still
    // tests and sorts each instance against each camera independently.
    this.frustumCulled=false;
    this.sources=meshes;
    this.nonCasters=[];
    for(const geometry of ids.keys())ids.set(geometry,this.addGeometry(geometry));
    for(const mesh of meshes)this.addInstance(ids.get(mesh.geometry));
  }

  sync(){
    this.nonCasters.length=0;
    for(let i=0;i<this.sources.length;i++){
      const mesh=this.sources[i];
      let visible=true;
      for(let p=mesh;p;p=p.parent){
        if(!p.visible){visible=false;break;}
      }
      this.setVisibleAt(i,visible);
      if(!visible)continue;
      this.setMatrixAt(i,mesh.matrixWorld);
      if(!mesh.castShadow)this.nonCasters.push(i);
    }
  }

  // A folded hinge stops casting even while its neighbours remain upright.
  onBeforeShadow(...args){
    for(const i of this.nonCasters)this.setVisibleAt(i,false);
    super.onBeforeShadow(...args);
  }

  onAfterShadow(){
    for(const i of this.nonCasters)this.setVisibleAt(i,true);
  }
}

// Chapter roots and their world parent are identity transforms. Their local
// coordinates already coincide with the scroll's world coordinates.
export class Chapter extends Group {
  batches=[];
  frozen=false;
  cachedOverview=false;

  batchPaper(materials){
    const plain=materials.paper(),solid=materials.paper({vary:false});
    const people=materials.paper({vary:false,variant:'passerby'});
    const varied=[],uniform=[],cuts=[];
    this.traverse(mesh=>{
      if(!mesh.isMesh || mesh.isSkinnedMesh || mesh.isInstancedMesh ||
        !mesh.receiveShadow || mesh.layers.mask!==1 || mesh.renderOrder!==0 ||
        mesh.morphTargetInfluences || mesh.customDepthMaterial)return;
      const {material,geometry:g}=mesh;
      if(material!==plain && material!==solid && material!==people)return;
      // GLB artwork and procedurally cut cards have distinct colour/UV
      // layouts. Keep dynamic ropes, labels and custom materials separate.
      const {color,uv1,uv,normal}=g.attributes;
      if(!g.index || !uv || !normal || !color || g.drawRange.start!==0 ||
        g.drawRange.count<g.index.count)return;
      if(uv1 && color.itemSize===4 && color.normalized && color.array instanceof Uint16Array){
        (material===plain?varied:uniform).push(mesh);
      }else if(!uv1 && material===plain && color.itemSize===3 && color.array instanceof Float32Array){
        cuts.push(mesh);
      }
    });
    for(const meshes of [varied,uniform,cuts]){
      if(meshes.length<2)continue;
      const material=materials.paper({vary:meshes!==uniform,variant:meshes===cuts?'batch-cuts':'batch'});
      this.batches.push(new PaperBatch(meshes,material));
    }
  }

  beginFrame(overview){
    if(!this.visible){this.cachedOverview=false;return;}
    if(!overview || !this.cachedOverview){
      this.updateMatrixWorld(true);
      for(const batch of this.batches)batch.sync();
    }
    this.cachedOverview=overview;
    this.frozen=true;
    for(const batch of this.batches){
      for(const mesh of batch.sources)mesh.layers.mask=0;
      this.add(batch);
    }
  }

  // Three otherwise walks even invisible subtrees on every camera pass.
  updateMatrixWorld(force){
    if(this.visible && !this.frozen)super.updateMatrixWorld(force);
  }

  endFrame(){
    if(!this.frozen)return;
    for(const batch of this.batches){
      this.remove(batch);
      for(const mesh of batch.sources)mesh.layers.mask=1;
    }
    this.frozen=false;
  }

  dispose(){
    for(const batch of this.batches)batch.dispose();
  }
}
