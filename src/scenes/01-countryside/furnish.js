import {yardProps} from './planting.js';
import {addStock,placeStock} from '../../paper/actors/stock.js';
import {plant} from './stage.js';

// Point and bank coordinates still come from planting.js so they match the walking mask.
export function plantCountry(stock,stage,assets,materials,kind,x,z,scale,yaw){
  if(kind==='nest_tree'){
    const tree=placeStock(stock,'nesting_elm',{stage,materials,x,z,scale:scale*1.22,yaw,kind});
    addStock(stock,'courtyard_bird',tree.children[0],materials,{x:.37,y:1.136,z:.16,scale:.77,yaw:-.45});
    return tree;
  }
  if(kind==='reed' && x<-3.6 && z>0){
    return placeStock(stock,'reed_tips',{stage,materials,x,z,scale:scale*.83,yaw,kind});
  }
  return plant(stage,assets,materials,kind,x,z,scale,yaw);
}

export function furnishFarm(stock,stage,materials,shed){
  for(const [id,x,z,yaw,,,scale] of yardProps){
    const kind=id==='grazing_pony'?'horse':id==='load_donkey'?'donkey':'bale';
    placeStock(stock,id,{stage,materials,x,z,yaw,scale,kind});
  }
  // Planted rows follow the four beds printed in landscape.js. Keep the raised borders open.
  for(const x of [-34.8,-33.61]){
    for(const z of [-1.98,-1.31]){
      const onion=(x<-34)===(z<-1.6);
      const base=placeStock(stock,onion?'leaf_onion':'market_greens',
        {stage,materials,x:x+.21,z:z+.17,kind:'flowers',scale:.76});
      for(let i=1;i<8;i++){
        addStock(stock,onion?'leaf_onion':'market_greens',base.children[0],materials,
          {x:(i%4)*.31,z:(i>>2)*.33,yaw:.21*Math.sin(i*3.6),scale:.83+.16*Math.sin(i*2.4)});
      }
    }
  }
  // Clip the tools to the cottage crease. They rise with its doorway, out of the cattle lane.
  const porch=shed.children[0];
  for(const [id,x,z,yaw,scale] of [
    ['hoe',.51,.48,.21,.95],['rake',.29,.51,-.13,.94],['sickle',.07,.48,.39,.76],
    ['plough',-.48,.55,-.05,.79],
  ]){
    const tool=addStock(stock,id,porch,materials,{x,z,yaw,scale});
    if(id!=='plough')tool.rotation.x=-.14;
  }
}
