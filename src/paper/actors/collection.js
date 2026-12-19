// Keep the chapter's anchors, ropes, fold metadata and path clearances. Only
// the printed mesh changes. Instances can still share their buffer geometry.
const wharfInserts={
  dtbl_set:'wine_table',
  bench_seat:'rest_seat',
  stall_table:'jar_stand',
  wb_cart:'freight_barrow',
  mooring_post_body:'dock_tie',
  ft_booth:'lot_stand',
};

export function dressWharf(scene,collection){
  const dressed=scene.clone(true);
  for(const [name,id] of Object.entries(wharfInserts)){
    const target=dressed.getObjectByName(name);
    const source=collection.getObjectByName(id);
    if(!target?.isMesh || !source?.isMesh)throw new Error(`Missing wharf insert ${name} / ${id}`);
    target.geometry=source.geometry;
    target.userData.prototypeId=id;
  }
  return dressed;
}
