// Stable package/node identifiers are shared by the browser, tests and the offline audit.
export function mergeCatalog(base,collection){
  const labels={...base};
  for(const [file,{items,script}] of Object.entries(collection)){
    if(labels[file] || !script)throw Error('重复模型包或缺少生成脚本 '+file);
    labels[file]={};
    for(const [id,item] of Object.entries(items)){
      if(!item.name || !item.category || !/^0[1-6]-\d\d$/.test(item.point))throw Error(file+'/'+id);
      labels[file][id]=item.name;
    }
  }
  return labels;
}

export const scripts={
  "scenes/01-countryside/paper.glb": "countryside",
  "scenes/02-wharf/paper.glb": "wharf",
  "scenes/03-rainbow-bridge/bridge.glb": "rainbow_bridge",
  "scenes/03-rainbow-bridge/drama.glb": "bridge_drama",
  "scenes/03-rainbow-bridge/east_north.glb": "bridge_east_north",
  "scenes/03-rainbow-bridge/west_south.glb": "bridge_west_south",
  "scenes/04-riverside-market/east_cailou.glb": "market_east_cailou",
  "scenes/04-riverside-market/mansion_west.glb": "market_mansion_west",
  "scenes/04-riverside-market/riverbend_teahouse.glb": "market_riverbend_teahouse",
  "scenes/04-riverside-market/wheelwright_carts.glb": "market_wheelwright_carts",
  "scenes/05-city-gate/city_gate.glb": "gate_tower",
  "scenes/05-city-gate/inner_camels.glb": "gate_inner_camels",
  "scenes/05-city-gate/moat_east.glb": "gate_moat_east",
  "scenes/06-city-street/street.glb": "city_street",
  "scholar.glb": "scholar",
  "shared/townsfolk.glb": "townsfolk",
  "shared/trees.glb": "trees",
  "shared/vehicles.glb": "vehicles"
};
