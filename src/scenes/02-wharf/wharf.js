import {turnAt,distanceAt,yieldToReader,rockLoad} from '../../paper/actors/rhythm.js';
import * as T from 'three';
import {addStock,placeStock} from '../../paper/actors/stock.js';
import {mulberry32} from '../../paper/core/rng.js';
import {plant,foldOpenness} from '../01-countryside/stage.js';
import {placeCut} from '../01-countryside/yard.js';
import {donkey} from '../01-countryside/caravan.js';
import {SEAM_X,WHARF_LEFT,road,northBank,southBank,dryLand} from './terrain.js';

function cloneAsset(source,name,materials){
  const src=source.getObjectByName(name);
  if(!src)throw new Error(`Missing wharf asset: ${name}`);
  const obj=src.clone(true);
  obj.traverse(o=>{
    if(!o.isMesh)return;
    o.material=materials.paper({vary:false});
    o.castShadow=o.receiveShadow=true;
  });
  return obj;
}

export function buildWharf({stock=null,gltfScene,sharedAssets,materials,stage,scenery,path}){
  const root=new T.Group();
  root.name='wharf-actors';
  scenery.add(root);

  function placeFoldable(assetName,kind,x,z,yaw=0,scale=1){
    const obj=cloneAsset(gltfScene,assetName,materials);
    obj.position.set(x,.012,z);
    obj.rotation.y=yaw;
    if(scale!==1)obj.scale.setScalar(scale);
    stage.add(obj,kind);
    return obj;
  }

  function place(id,x,z,yaw=0,scale=1,options={}){
    return placeStock(stock,id,{stage,materials,path,x,z,yaw,scale,...options});
  }
  function placeBuilding(assetName,kind,x,z,yaw,bw,bh,prototype=null,scale=1){
    const obj=stock && prototype ? place(prototype,x,z,yaw,scale,{kind}) : placeFoldable(assetName,kind,x,z,yaw);
    if(bw && bh)path.addBox(x,z,bw,bh,yaw);
    return obj;
  }

  // Keep the old placements, alternating cut reed clumps at the waterline.
  function placeShared(name,x,z,size=1,angle=0,collideR=0){
    if(stock && name==='reed'){
      const variety=Math.floor(-x)%2?'reed_tips':'river_rush';
      return place(variety,x,z,angle,size,{kind:'reed'});
    }
    if(!sharedAssets || !sharedAssets.getObjectByName(name))return null;
    // Flowers are wide cut-out strips (~0.8u across): keep the entire strip strictly on dry land!
    if(name==='flowers'){
      const hw=.45*size;
      const dx=hw*Math.cos(angle), dz=-hw*Math.sin(angle);
      if(dryLand(x,z)<.38 || dryLand(x+dx,z+dz)<.28 || dryLand(x-dx,z-dz)<.28)return null;
    }
    plant(stage,sharedAssets,materials,name,x,z,size,angle);
    if(collideR>0)path.addCircle(x,z,collideR);
    return true;
  }

  // ---- 02-01: Bustling diagonal market street (两排敞开连廊商铺与临水酒肆夹出闹市斜街) --------
  // Align the waterfront row to the changing bank, leaving two short
  // loading alleys rather than a second road between the roofs and boats.
  function frontage(name,x,setback,w,h){
    const yaw=-Math.atan2(northBank(x+1)-northBank(x-1),2);
    return placeBuilding(name,name==='river_tavern'?'inn':'house',x,northBank(x)-setback,yaw,w,h);
  }
  const riverTavern=frontage('river_tavern',-45.32,1.06,1.45,.62);
  const {x:tx,z:tz}=riverTavern.position,angle=riverTavern.rotation.y;
  path.addBox(tx+1.965*Math.cos(angle),tz-1.965*Math.sin(angle),.68,.48,angle);
  place('oil_paper',-42.04,.06,-.24,1.22)||placeFoldable('umbrella','bale',-42.04,.06,-.24);
  path.addCircle(-42.04,.06,.22);
  frontage('open_shop',-48.63,1.06,1.32,.6);
  const warehouse=frontage('warehouse',-52.24,1.02,1.42,.68);
  frontage('street_shop',-55.02,.93,1.08,.56);
  if(stock){
    for(const x of [-44.07,-44.9,-45.73])place('piles',x,northBank(x)-.08,-.18,1,{kind:'fence',box:[.41,.09]});
  }else placeBuilding('revetment','fence',-44.9,northBank(-44.9)-.08,-.18,1.25,.09);

  // Continuous north-side open-front colonnaded shops seamlessly adjoining the twin thatched tea sheds!
  placeBuilding('tea_shed','inn',-37.65,-3.65,-.12,1.18,.58);
  const teaShed=placeBuilding('tea_shed','inn',-40.10,-3.24,-.20,1.18,.58);
  const shopA=placeBuilding('open_shop','house',-42.75,-4.12,-.34,1.32,.60);
  placeBuilding('open_shop','house',-45.55,-5.14,-.34,1.32,.60);
  const shopC=placeBuilding('open_shop_wide','house',-48.50,-6.18,-.32,1.50,.62);
  // Street-side Song festive cailou archway cleanly framing the bustling market shopfront (原画斜街彩楼欢门).
  placeBuilding('cailou','house',-46.35,-4.35,-.34,.75,.18);
  // Elevated 4-sloped pyramidal pavilion with left staircase right behind the twin tea sheds (原画商铺后高台小亭).
  placeBuilding('hill_pavilion','house',-39.6,-6.35,-.10,.88,.84);
  // Back-row tiled roofs & shops behind the 02-01 diagonal street (后排商铺).
  placeBuilding('street_shop','house',-43.2,-7.65,-.20,1.08,.56);
  placeBuilding('street_shop','house',-46.3,-8.15,-.18,1.08,.56);

  // A short return behind the gate closes the court without blocking the lane.
  placeBuilding('street_shop_tall','house',-49.48,-8.06,.15,1.18,.60);
  placeBuilding('tea_shed','inn',-54.56,-7.97,-1.30,1.18,.58);

  // Outdoor dining tables & benches under/in front of the riverside tavern & thatched tea shed (门口饭桌长凳).
  function diningTable(x,z,yaw,service){
    const table=placeBuilding('dining_table','bale',x,z,yaw,.32,.26);
    addStock(stock,service,table.getObjectByName('dtbl_set'),materials,{x:-.15,y:.302,z:.12,scale:.72});
    return table;
  }
  // From the new through street the tavern itself is beyond reading range.
  const tavernTables=[
    diningTable(-43.05,-.13,-.24,'wide_dish'),
    diningTable(-44.35,-.38,-.24,'wine_ewer'),
    diningTable(-45.65,-.63,-.24,'bamboo_tray'),
  ];
  diningTable(-39.32,-1.68,-.20,'tea_cup');
  diningTable(-40.50,-1.96,-.20,'eating_set');

  // Standing shop signboards (立式「王家纸马」木招牌), fortune-teller stall (算命卦摊), wheelbarrow (独轮车) & wine-jar stalls.
  placeBuilding('shop_sign','fence',-50.32,-5.92,-.28,.16,.14).userData.foldAnchor=shopC;
  placeBuilding('shop_sign','fence',-41.55,-2.92,-.28,.16,.14).userData.foldAnchor=shopA;
  placeBuilding('fortune_stall','bale',-47.75,-4.65,-.32,.34,.22);
  placeBuilding('wheelbarrow','bale',-43.95,-3.25,-.34,.32,.18);
  placeBuilding('market_stall','bale',-42.45,-3.18,-.34,.45,.20,'buns',1.1);
  placeBuilding('market_stall','bale',-45.25,-4.20,-.34,.45,.20);
  placeBuilding('market_stall','bale',-48.25,-5.24,-.32,.45,.20,'pottery_shelf');
  place('hitch',-48.48,-4.23,.04,1,{radius:.075});
  place('wine_vat',-46.25,-.54,.2,.92,{radius:.16});

  // Low stacks follow the landing, leaving the tallyman and runners visible.
  const grainA=placeBuilding('grain_pile','bale',-40.23,1.98,.36,.37,.4);
  const grainB=placeBuilding('grain_pile','bale',-41.29,2.22,1.61,.37,.4);
  if(stock){
    for(const [x,z,yaw,scale] of [[-40.95,1.42,-.31,1.05],[-40.58,1.32,.36,1.19],[-40.19,1.29,.8,.98]]){
      place('grain_sack',x,z,yaw,scale,{radius:.145*scale});
    }
  }else placeBuilding('grain_pile','bale',-40.66,1.17,1.46,.37,.4);
  const bossObj=foldActor(cloneAsset(gltfScene,'unloading_boss',materials),'patron');
  bossObj.position.set(-41.81,.012,1.47);
  bossObj.rotation.y=Math.PI+.44;
  path.addCircle(-41.81,1.47,.26);
  const greetObj=foldActor(cloneAsset(gltfScene,'greeting_pair',materials),'townsfolk');
  greetObj.position.set(-40.65,.012,.06);
  greetObj.rotation.y=.12;
  path.addCircle(-40.65,.06,.30);
  for(const [x,z,yaw] of [[-43.7,-6.4,.22],[-50.4,-6.3,.1],[-60.7,-4.9,.15]]){
    if(stock)place('wattle',x,z,yaw,1.35,{kind:'fence'});
    else if(sharedAssets && sharedAssets.getObjectByName('wattle')){
      placeCut(stage,sharedAssets,materials,'wattle',[x,z,yaw,.95]);
    }
  }

  // ---- 02-02 & 02-03: North-South Market Street (南北向斜街：东侧彩楼货栈、西侧水榭与错落茶棚铺面)
  placeBuilding('street_shop','house',-51.55,-5.25,-.24,1.08,.56);
  const cailou=placeBuilding('cailou','house',-54.1,-5.85,-1.25,.86,.30);
  placeBuilding('street_shop_tall','house',-52.6,-7.85,-1.25,1.18,.60);
  placeBuilding('umbrella','bale',-54.15,-3.55,-1.25,.32,.32,'market_parasol');
  const counter=placeBuilding('market_stall','bale',-54.31,-3.65,-1.25,.42,.20,'street_counter');
  if(stock){
    const top=counter.getObjectByName('street_counter');
    addStock(stock,'steelyard',top,materials,{x:-.11,y:.41,scale:.84});
    addStock(stock,'oil_jar',top,materials,{x:.24,y:.41,scale:.95});
  }

  // Axle centres step back along the diagonal street. Both horses face
  // the lower left, with the three sack carriers crossing in front.
  const carts=[[-56.65,-5.98,-2.59],[-56.79,-7.69,-2.32]];
  const wagons=carts.map(([x,z,yaw],i)=>{
    const wagon=placeBuilding('cargo_cart','bale',x,z,yaw,.53,.34,'slatted_wagon',.94);
    if(stock){
      const bed=wagon.getObjectByName('slatted_wagon');
      addStock(stock,i?'grain_bin':'travel_chest',bed,materials,{x:-.26,y:.4,scale:.94});
      addStock(stock,i?'wrapped_cargo':'grain_bin',bed,materials,{x:.21,y:.4,scale:1.02});
      if(i)addStock(stock,'grain_sack',bed,materials,{x:.22,y:.57,scale:.95});
    }
    return wagon;
  });

  // West side of the North-South street: staggered north-south rows from water_pavilion -> tea_shed -> open_shop -> tall shop!
  const pavilion=placeBuilding('water_pavilion','inn',-62.2,-1.94,-.18,.92,.44);
  placeBuilding('tea_shed','inn',-60.4,-4.25,1.28,1.18,.58,'tea_bay',1.4);
  placeBuilding('dining_table','bale',-59.05,-3.85,1.28,.34,.22);
  placeBuilding('dining_table','bale',-58.95,-4.85,1.28,.34,.22);
  const shopWest=placeBuilding('open_shop','house',-59.9,-6.85,1.28,1.35,.60);
  placeBuilding('street_shop_tall','house',-59.0,-8.85,1.24,1.18,.60);
  // Staggered north-south courtyard houses right behind water_pavilion, facing the river (compact, not stretched east-west!)
  placeBuilding('street_shop','house',-64.6,-4.85,.08,1.08,.56);
  placeBuilding('open_shop','house',-65.4,-7.35,.06,1.35,.60);
  placeBuilding('warehouse','house',-68.6,-7.55,.06,1.42,.68,'mat_warehouse',1.39);
  // Move the step below the paper plane so its high end meets the bank.
  place('stone_steps',-61.66,northBank(-61.66)+.13,-.18,1,{y:-.21,kind:'fence'});
  place('post_rail',-62.86,northBank(-62.86)-.11,-.21,1,{kind:'fence',box:[.48,.04]});
  place('water_porch',-51.62,northBank(-51.62)+.08,-.16,.88,{kind:'fence',box:[.56,.31]});
  const ladder=place('ladder',-69.39,-6.82,.06,1.25,{radius:.12});
  if(ladder)ladder.getObjectByName('ladder').rotation.x=-.1;
  place('yard_bamboo',-66.89,-7.47,.35,1.45);
  place('old_stump',-47.07,1.25,.12,.71,{radius:.1});
  // Gnarled riverside willows framing the curving tracker towpath (原画 02-03 纤道岸柳)
  for(const [name,x,z,sz,ang] of [
    ['old_willow',-64.4,-2.45,.92,-.25],
    ['willow',-67.4,-2.95,.88,.18],
  ])placeShared(name,x,z,sz,ang,.22);

  // Roadside resting benches placed strictly in open frontage clear of all walls!
  for(const [x,z,yaw] of [[-41.32,-2.65,-.20],[-50.3,-3.65,.12],[-58.97,-5.84,1.3],[-63.8,-4.35,.12]]){
    placeBuilding('road_bench','bale',x,z,yaw,.46,.18);
  }
  for(const [name,id,x,z,sz,ang] of [
    ['bale','wrapped_cargo',-46.25,-1.02,.85,.3],['bale','grain_sack',-53.4,-5.05,.9,.15],['bale','bedroll',-68.1,-6.25,.88,.1],
    ['pail','pitcher_stove',-40.8,-2.75,.95,.2],['pail','pail_staves',-45.95,-1.55,.95,.5],['pail','woven_basket',-52.8,-3.95,.95,1.1],
  ])place(id,x,z,ang,sz)||placeShared(name,x,z,sz,ang,0);

  // Song-style swaying wine flags / shop banners (彩布酒旗), synced to rise/fold with their host building.
  const flags=[];
  for(const [x,z,yaw,phase,host] of [
    [-42.62,-.69,-.20,0,riverTavern],
    [-53.8,-6.75,.08,1.3,cailou],
    [-55.5,-6.95,.10,2.7,cailou],
    [-61.6,-4.35,.12,4.1,shopWest],
  ]){
    const rig=cloneAsset(gltfScene,'wine_flag',materials);
    const obj=foldActor(rig,'bale',.025,.22);
    obj.position.set(x,.012,z);
    obj.rotation.y=yaw;
    obj.userData.foldAnchor=host;
    flags.push({obj,cloth:rig.getObjectByName('wine_flag_cloth_pivot'),phase});
  }

  // Subtle roadside wildflowers strictly on dry land (east seam, willow roots, tea shed rear, south bank).
  for(const [x,z,sz] of [
    [-35.9,1.25,.62],[-36.4,3.75,.68],[-37.2,2.45,.58],[-38.1,3.55,.66],
    [-39.0,-3.75,.60],[-40.6,-5.85,.64],[-46.76,.24,.62],[-50.26,.21,.58],
    [-65.4,-4.05,.62],[-66.2,-4.75,.58],[-68.2,-5.25,.60],
    [-64.5,8.75,.65],[-67.4,8.25,.68],[-69.4,7.95,.62],
  ])placeShared('flowers',x,z,sz,x*1.7,0);

  // ---- Reused Chapter 01 Trees, Willows, Reeds & Continuous North Margin Woodland --------------
  // Key landmark willows along the banks & market corners.
  for(const [kind,x,z,size,ang,r] of [
    ['old_willow',-36.16,5.04,1.36,.3,.28],
    ['old_willow',-37.51,3.87,1.25,-.5,.26],
    ['willow',-35.75,6.72,.95,-.4,.24],
    ['old_willow',-46.92,.55,1.12,-.4,.26],
    ['bank_tree',-50.29,.62,.95,.2,.24],
    ['old_willow',-65.8,-4.63,1.05,.25,.28],
    ['willow',-68.6,-5.85,.95,-.3,.24],
    // South bank landmark willows (no player collision needed across river).
    ['old_willow',-68.4,7.85,1.15,-.5,0],
    ['willow',-65.8,8.55,1.05,.3,0],
    ['bank_tree',-62.8,9.05,.95,.6,0],
  ])placeShared(kind,x,z,size,ang,r);

  // Continuous north-edge woodland band matching thinned Chapter 01 margin density.
  const rand=mulberry32(2061);
  for(let x=SEAM_X-.6;x>=WHARF_LEFT+.6;x-=1.45){
    const px=x+(rand()-.5)*.55;
    const pz=-(8.15+rand()*1.05);
    if(path.interiorClearance(px,pz)<.20)continue;
    const kind=rand()<.28?'flowers':'copse';
    const sz=.44+rand()*.36;
    const yaw=rand()*6.28;
    if(px<=-57.9 || px>=-55.65)placeShared(kind,px,pz,sz,yaw,0);
  }
  for(let x=SEAM_X-.8;x>=WHARF_LEFT+.8;x-=1.3){
    // Occasional taller accent tree in open pockets behind the shops.
    if(rand()<.28){
      const px=x+(rand()-.5)*.6;
      const pz=road(px)-2.4-rand()*3.8;
      // Keep the cart lane, its three porter tracks and the market stalls open.
      if((px> -41 || px< -62) && pz>-7.9 && path.interiorClearance(px,pz)>.36 && Math.abs(pz-road(px))>1.3){
        const kind=rand()<.45?'flowers':(rand()<.55?'bank_tree':'fan_tree');
        const sz=kind==='flowers'?.55+rand()*.25:.62+rand()*.26;
        placeShared(kind,px,pz,sz,rand()*6.28,kind==='flowers'?0:.14*sz);
      }
    }
    // Riverside reeds along the north bank waterline (reeds only; keep clear of buildings/pavilion!).
    if(x<-37 && rand()<.62){
      const px=x+(rand()-.5)*.5;
      const pz=northBank(px)-.22-rand()*.16;
      if(path.interiorClearance(px,pz)>.25)placeShared('reed',px,pz,.58+rand()*.28,rand()*6.28,0);
    }
  }
  // Seam-blending foliage right along x = -35.5 .. -37.5 south of the road so lower-left Chapter 01 blends smoothly.
  for(let z=4.2;z<=9.4;z+=1.05){
    const px=-35.8-rand()*1.1;
    if(dryLand(px,z)>.45){
      const kind=rand()<.5?'copse':(rand()<.5?'reed':'flowers');
      placeShared(kind,px,z,.82+rand()*.25,rand()*6.28,kind==='copse'?.16:0);
    }
  }

  function foldActor(rig,kind,flatHeight=.035,delay=0){
    const base=new T.Group();
    const leaf=new T.Group();
    leaf.userData={hinge:true,foldAngle:Math.PI/2,flatHeight,wobble:.21,delay};
    leaf.add(rig);
    base.add(leaf);
    root.add(base);
    stage.add(base,kind,false);
    return base;
  }

  // South bank waterfront shops, umbrella dining stall & courtyards (02-04 河对岸商铺与大伞摊桌).
  placeFoldable('street_shop','house',-69.2,8.65,-.18);
  placeFoldable('street_shop','house',-66.4,9.12,-.16);
  place('market_parasol',-68.2,7.45,-.18)||placeFoldable('umbrella','bale',-68.2,7.45,-.18);
  placeFoldable('dining_table','bale',-67.5,7.72,-.18);

  // ---- Dense Bian River Barge Fleet (hull-to-hull moored clusters, strictly inside water) ------
  const boats=[];
  function addBoat(assetName,x,z,yaw,phase,amp=.022,variant=null){
    const vessel=stock && variant;
    const rig=vessel ? new T.Group() : cloneAsset(gltfScene,assetName,materials);
    if(vessel){
      const {hull,scale,crew=[]}=vessel;
      const deck=addStock(stock,hull,rig,materials,{scale});
      // Extra boatmen use the chapter's jointed figures. Their feet start at
      // local Y=.22. Only replace secondary hulls without tow or mooring lines.
      for(const [i,[x,y,z]] of crew.entries()){
        const sailor=cloneAsset(gltfScene,'barge_dock_crew_'+i,materials);
        sailor.position.set(x*scale,y*scale-.22,z*scale);
        rig.add(sailor);
      }
      if(hull==='crossing_skiff')addStock(stock,'woven_basket',deck,materials,{x:-.05,y:.02,z:-.05,scale:.88});
      if(hull==='mat_barge')addStock(stock,'wooden_capstan',deck,materials,{x:1.18,y:.228,scale:.84});
    }
    const obj=foldActor(rig,'boat',.025);
    obj.position.set(x,.03,z);
    obj.rotation.y=yaw;
    const rec={obj,rig,x,z,yaw,phase,amp,name:assetName};
    boats.push(rec);
    return rec;
  }

  // 02-01 docked barges + gangplank
  addBoat('skiff_open',-37.29,6.62,-.74,2.95,.022,{hull:'crossing_skiff',scale:.82});
  const dockBoat1=addBoat('barge_dock',-42.65,4.45,.22,0,.006);
  addBoat('barge_dock',-39.52,5.64,.28,1.4,.022,{
    hull:'sculling_ferry',scale:1.14,crew:[[-.78,.18,-.11],[.29,.18,.1]],
  });
  // Step over the raked bow, clear of the gunwale. The shore end stays
  // fixed while the deck end follows the moored boat's small roll.
  const landing=new T.Vector3(-39.88,.023,2.65);
  const bow=new T.Vector3(1.68,.428,-.135),span=new T.Vector3();
  const plankRig=stock?new T.Group():cloneAsset(gltfScene,'gangplank',materials);
  const board=addStock(stock,'gangway',plankRig,materials,{yaw:Math.PI/2});
  if(board)board.scale.x=1.11;
  const plank=foldActor(plankRig,'bale',.02);
  plank.userData.foldAnchor=dockBoat1.obj;
  function alignGangway(){
    span.copy(bow).applyQuaternion(dockBoat1.obj.quaternion).add(dockBoat1.obj.position).sub(landing);
    const length=span.length();
    plank.position.copy(landing).addScaledVector(span,.5);
    plank.rotation.y=Math.atan2(-span.z,span.x);
    plank.rotation.z=Math.asin(span.y/length);
    if(board)board.scale.z=length/1.3;
    else plankRig.scale.x=length/1.64;
  }
  alignGangway();

  // 02-02 dense moored cargo barges (properly spaced so no hulls/rudders overlap) + tall-masted barge
  const cargoBoat=addBoat('barge_dock',-48.0,2.89,.16,.7);
  const cargoBoat2=addBoat('barge_dock',-51.9,2.34,.13,1.9);
  const cargoBoat3=addBoat('barge_dock',-55.62,1.58,.05,3.1);
  addBoat('barge_dock',-49.6,4.62,.25,4.0,.022,{
    hull:'towed_lighter',scale:1.12,crew:[[1.02,.219,.1],[.37,.219,-.1]],
  });
  addBoat('barge_dock',-53.4,3.87,.07,2.5,.022,{
    hull:'mat_barge',scale:.94,crew:[[-1.15,.83,.02],[1.19,.228,-.24]],
  });
  // Exact 3-boat triangle matching original scroll 02-03/02-04:
  // 1) Large moored cargo barge directly in front of water_pavilion, under the passing towline:
  addBoat('barge_dock',-63.2,0.34,.08,2.1);
  // 2) Tall-masted barge towed by the five trackers, tightly positioned so the towline is ~half as long & stays in one frame!
  const mastBoat=addBoat('barge_mast',-59.0,2.85,.10,1.1,.018);

  // Shore mooring posts + live short mooring ropes tying docked barges to the north bank!
  const moorings=[];
  const moorMat=new T.MeshBasicMaterial({color:0x5a4230,side:T.DoubleSide});
  for(const [boat,px] of [[dockBoat1,-42.16],[cargoBoat,-47.3],[cargoBoat2,-50.6],[cargoBoat3,-53.9]]){
    const pz=northBank(px)-.22;
    const postRig=cloneAsset(gltfScene,'mooring_post',materials);
    const postObj=foldActor(postRig,'fence',.02);
    postObj.position.set(px,.012,pz);
    path.addCircle(px,pz,.14);
    const postTie=postRig.getObjectByName('mooring_post_tie');
    const bowTie=boat.obj.getObjectByName('barge_dock_bow_tie');
    if(boat===dockBoat1)bowTie.position.set(1.23,.45,-.50);
    if(postTie && bowTie){
      const segs=6;
      const posArr=new Float32Array(segs*12*3);
      const geo=new T.BufferGeometry();
      geo.setAttribute('position',new T.BufferAttribute(posArr,3));
      const mesh=new T.Mesh(geo,moorMat);
      mesh.frustumCulled=false;
      root.add(mesh);
      moorings.push({boat,mesh,postTie,bowTie,segs,posArr,geo,pts:Array.from({length:segs+1},()=>new T.Vector3())});
    }
  }

  // 3) Mid-lower river sculling barge west & south of the pavilion barge (long oar trails into open water!)
  const scullBoat=addBoat('barge_scull',-67.2,3.65,.08,2.6,.026);
  addBoat('skiff_wharf',-64.8,6.95,-.22,.9,.028);
  addBoat('skiff_open',-68.6,5.85,-.18,2.2,.028,{hull:'crossing_skiff',scale:.94});
  addStock(stock,'rope_coil',scullBoat.rig,materials,{x:-.19,y:.99,scale:1.1});
  addStock(stock,'river_pole',scullBoat.rig,materials,{x:-.11,y:.922,z:-.17});
  const swallow=place('river_swallow',-60.6,5.4,.28,1.3,{kind:'boat'});
  const bird=swallow?.getObjectByName('river_swallow');

  const mastTop=mastBoat.obj.getObjectByName('barge_mast_mast_top');
  const oarPivot=scullBoat.obj.getObjectByName('barge_scull_oar_pivot');

  // ---- Reused Chapter 01 Animals: tethered donkey at 02-01 tea shed & draft mule at 02-02 cart -
  const beasts=[];
  if(sharedAssets && sharedAssets.getObjectByName('saddle_body')){
    const teaDonkey=donkey(sharedAssets,materials,'saddle',false);
    const donkeyBase=foldActor(teaDonkey.root,'donkey',.043);
    donkeyBase.position.set(-36.42,.012,-3.38);
    donkeyBase.rotation.y=-1.2;
    path.addCircle(-36.42,-3.38,.38);
    beasts.push({actor:teaDonkey,base:donkeyBase,phase:.4,clock:0});

    for(const [i,[x,z,yaw]] of carts.entries()){
      const reach=stock?1.24:.9;
      const cx=x+reach*Math.cos(yaw),cz=z-reach*Math.sin(yaw);
      if(stock){
        place('bridled_horse',cx,cz,yaw,1.08,{kind:'horse'}).userData.foldAnchor=wagons[i];
      }else{
        const horse=donkey(sharedAssets,materials,'loose',true);
        const base=foldActor(horse.root,'horse',.043);
        base.position.set(cx,.012,cz);
        base.userData.foldAnchor=wagons[i];
        base.rotation.y=Math.PI/2+yaw;
        beasts.push({actor:horse,base,phase:2.1,clock:0});
      }
      // Block the space between the shafts as well as the animal.
      const mid=(reach+.5+.45)/2;
      path.addBox(x+mid*Math.cos(yaw),z-mid*Math.sin(yaw),mid-.44,.21,yaw);
    }
    if(stock){
      place('draft_mule',-48.85,-4.18,-2.97,1.05,{kind:'horse',radius:.38});
    }else{
      // Led animal by the upper street.
      const ledHorse=donkey(sharedAssets,materials,'saddle',true);
      const ledBase=foldActor(ledHorse.root,'horse',.043);
      ledBase.position.set(-48.85,.012,-4.18);
      ledBase.rotation.y=-1.35;
      path.addCircle(-48.85,-4.18,.38);
      beasts.push({actor:ledHorse,base:ledBase,phase:3.7,clock:0});
    }
  }

  // ---- Seated Patrons, Diners & Fortune-Teller (aligned cleanly on benches, no table clipping!) -
  const seated=[];
  for(const [x,z,yaw,phase] of [
    // 02-01 fortune-teller beside the shops
    [-47.65,-4.82,-.20,1.6],
    // 02-01 eastern & western thatched tea sheds + front outdoor table benches (offset +0.36 along rotated bench normal)
    [-37.05,-3.22,.15,.9],
    [-37.55,-3.28,-.12,2.1],
    [-38.10,-3.34,.20,3.6],
    [-39.32,-2.88,-.2,1.1],
    [-39.72,-2.84,.1,2.3],
    [-40.12,-2.96,-.15,3.1],
    [-40.52,-2.91,.2,4.0],
    [-40.92,-3.04,-.25,5.2],
    [-39.32-.36*Math.sin(-.20),-1.68-.36*Math.cos(-.20),-.20,2.0],
    [-40.50-.36*Math.sin(-.20),-1.96-.36*Math.cos(-.20),-.20,3.7],
    // 02-01 riverside tavern interior & outdoor dining table benches (north-side -0.36 bench clears main road!)
    [-44.08,1.32,-.15,1.4],
    [-44.57,1.23,.1,2.8],
    [-45.06,1.14,-.2,3.5],
    [-45.55,1.04,.15,4.6],
    [-46.04,.94,-.1,5.7],
    [-43.05-.36*Math.sin(-.24),-.13-.36*Math.cos(-.24),-.24,0.8],
    [-44.35-.36*Math.sin(-.24),-.38-.36*Math.cos(-.24),-.24,2.2],
    [-45.65-.36*Math.sin(-.24),-.63-.36*Math.cos(-.24),-.24,4.4],
    // 02-02 & 02-03 tea shed & riverside shop patrons + 02-04 south-bank bench diners & river watcher
    [-58.8,-3.5,.2,.7],
    [-59.4,-3.55,-.15,2.4],
    [-63.8,-4.25,.15,1.9],
    [-67.5-.36*Math.sin(-.18),7.72-.36*Math.cos(-.18),-.18,1.2],
    [-67.5+.36*Math.sin(-.18),7.72+.36*Math.cos(-.18),Math.PI-.18,3.3],
    [-69.5,8.32,2.8,4.1],
    // Corner umbrella booth vendor at the east entrance of the North-South street
    [-53.95,-3.55,-1.25,2.2],
  ]){
    const rig=cloneAsset(gltfScene,'patron',materials);
    const obj=foldActor(rig,'patron');
    obj.position.set(x,.012,z);
    obj.rotation.y=yaw;
    path.addCircle(x,z,.20);
    seated.push({obj,yaw,phase});
  }

  // Standing bystander beside greeting pair, horse groom, fortune-stall customer (02-01) & south-bank willow chatters (02-04).
  for(const [x,z,yaw,phase] of [
    [-41.32,-.05,.45,1.2],
    [-47.65,-4.28,2.9,1.1],
    [-49.55,-4.02,-.3,2.5],
    [-66.5,7.85,.6,0.9],
    [-66.1,7.72,-2.2,2.4],
    [-65.75,7.92,-1.1,3.8],
  ]){
    const rig=cloneAsset(gltfScene,'townsfolk',materials);
    const obj=foldActor(rig,'townsfolk');
    obj.position.set(x,.012,z);
    obj.rotation.y=yaw;
    path.addCircle(x,z,.20);
    seated.push({obj,yaw,phase});
  }

  // ---- Moving Workers & Strolling Townsfolk (everyone on foot has a live walking loop!) --------
  const walkers=[];
  for(const [asset,x0,z0,x1,z1,speed,phase] of [
    // Porters unloading sacks along 02-01 gangplank/plaza (clear of grain piles & main road) & 02-02 warehouses
    ['porter',-42.37,2.19,-42.36,1.52,.32,0],
    ['porter',-42.07,1.02,-41.23,.7,.28,2.1],
    ['porter',-39.56,2.76,-39.4,1.55,.26,4.0],
    ['porter',-50.36,-.28,-50.43,-1.92,.26,1.7],
    ['porter',-56.17,-2.54,-57.56,-3.15,.28,1.03],
    ['porter',-56.92,-3.87,-58.02,-4.27,.25,1.97],
    ['porter',-56.42,-3.18,-57.90,-3.82,.24,1.39],
    ['peddler',-55.84,-7.44,-56.13,-8.94,.20,2.2],
    // Far-background farmer carrying shoulder pole along the northern field path behind the oxen & tea shed!
    ['peddler',-35.8,-7.25,-39.5,-7.45,.18,1.4],
    // Peddlers carrying shoulder poles along the 02-01 diagonal street centerline & 02-02 market
    ['peddler',-41.12,-2.13,-42.84,-2.67,.22,.8],
    ['peddler',-44.95,-3.32,-47.08,-3.97,.20,3.4],
    ['peddler',-51.23,-1.89,-53.81,-1.86,.20,1.32],
    // Strolling townsfolk along the river-mouth plaza, market lanes & stilt pavilion
    ['townsfolk',-38.52,.98,-40.13,.17,.20,.4],
    ['townsfolk',-39.21,-.95,-37.35,-1.58,.18,2.1],
    ['townsfolk',-43.72,-1.48,-46.57,-1.75,.19,1.5],
    ['townsfolk',-49.41,-2.12,-47.63,-2.09,.19,1.2],
    ['townsfolk',-58.37,-2.31,-59.42,-2.85,.17,3.8],
    ['townsfolk',-63.22,-2.66,-63.9,-2.58,.18,5.1],
    ['townsfolk',-66.6,-5.19,-68.01,-5.35,.17,.9],
  ]){
    const rig=cloneAsset(gltfScene,asset,materials);
    const obj=foldActor(rig,asset);
    path.addDynamicCircle(()=>obj.position,.20);
    walkers.push({
      asset,obj,x0,z0,x1,z1,speed,phase,walkTime:0,
      pole:rig.getObjectByName(asset+'_pole'),
      legL:rig.getObjectByName(`${asset}_leg_l`),
      legR:rig.getObjectByName(`${asset}_leg_r`),
      armL:rig.getObjectByName(`${asset}_arm_l`),
      armR:rig.getObjectByName(`${asset}_arm_r`),
    });
  }

  // ---- Trackers hauling ONE continuous towline through all 6 hooks to the mast top! ------------
  // Share one foldAnchor across all five trackers and mastBoat so the hauling crew, tall-masted barge,
  // and towline always rise and fold together as a single linked pop-up vignette.
  const haulAnchor={position:new T.Vector3(-64.2,0,-.4)};
  mastBoat.obj.userData.foldAnchor=haulAnchor;
  const trackers=[];
  // 02-03b: one trailing hauler, then a close group of four.
  const offsets=[0,1.14,1.78,2.43,3.1];
  const trackerCount=offsets.length;
  const trackerBaseX=-65.8;
  for(let i=0;i<trackerCount;i++){
    const rig=cloneAsset(gltfScene,'tracker',materials);
    const obj=foldActor(rig,'tracker');
    obj.userData.foldAnchor=haulAnchor;
    const tx=trackerBaseX-offsets[i];
    const tz=northBank(tx)-.82;
    obj.position.set(tx,.012,tz);
    path.addDynamicCircle(()=>obj.position,.20);
    trackers.push({
      obj,
      baseX:tx,
      phase:i*.65,
      heaveTime:0,
      legL:rig.getObjectByName('tracker_leg_l'),
      legR:rig.getObjectByName('tracker_leg_r'),
      hook:rig.getObjectByName('tracker_rope_hook'),
    });
  }

  // Build a real 3D ribbon towline (crossed vertical + horizontal strips) so it is clearly visible
  // at every zoom and threads cleanly through ALL five trackers from lead (-1) to rear (0) to mastTop!
  const spanSegs=16;
  const totalPts=trackerCount+spanSegs; // crew from lead to rear, then river span to mastTop
  const ropePoints=Array.from({length:totalPts},()=>new T.Vector3());
  const segCount=totalPts-1;
  // 2 crossed quads per segment = 4 triangles = 12 vertices per segment
  const ribbonPos=new Float32Array(segCount*12*3);
  const ropeGeo=new T.BufferGeometry();
  ropeGeo.setAttribute('position',new T.BufferAttribute(ribbonPos,3));
  const ropeMat=new T.MeshBasicMaterial({color:0x4b3527,side:T.DoubleSide});
  const rope=new T.Mesh(ropeGeo,ropeMat);
  rope.name='wharf-towline';
  rope.frustumCulled=false;
  root.add(rope);

  const pStart=new T.Vector3();
  const pEnd=new T.Vector3();
  const _dir=new T.Vector3(), _side=new T.Vector3(), _up=new T.Vector3(0,1,0);

  function writeQuad(base,a,b,off){
    const ax=a.x,ay=a.y,az=a.z, bx=b.x,by=b.y,bz=b.z;
    const ox=off.x,oy=off.y,oz=off.z;
    // tri 1: a-off, a+off, b+off; tri 2: a-off, b+off, b-off
    const v=[
      ax-ox,ay-oy,az-oz, ax+ox,ay+oy,az+oz, bx+ox,by+oy,bz+oz,
      ax-ox,ay-oy,az-oz, bx+ox,by+oy,bz+oz, bx-ox,by-oy,bz-oz,
    ];
    for(let k=0;k<18;k++)ribbonPos[base+k]=v[k];
  }

  function syncTowline(){
    root.updateMatrixWorld(true);
    // Thread through all five trackers from lead (last index, leftmost) -> rear (index 0, rightmost).
    for(let i=0;i<trackerCount;i++){
      const tr=trackers[trackerCount-1-i];
      tr.hook.getWorldPosition(ropePoints[i]);
    }
    pStart.copy(ropePoints[0]);
    const rearPos=ropePoints[trackerCount-1];
    mastTop.getWorldPosition(pEnd);
    const boatOpen=foldOpenness(mastBoat.obj);
    rope.visible=boatOpen>.02;
    const towSag=.26*boatOpen;
    for(let s=1;s<=spanSegs;s++){
      const t=s/spanSegs;
      const pt=ropePoints[trackerCount-1+s];
      pt.x=T.MathUtils.lerp(rearPos.x,pEnd.x,t);
      pt.z=T.MathUtils.lerp(rearPos.z,pEnd.z,t);
      pt.y=T.MathUtils.lerp(rearPos.y,pEnd.y,t)-towSag*Math.sin(Math.PI*t);
    }
    const halfW=.014;
    for(let i=0;i<segCount;i++){
      const a=ropePoints[i], b=ropePoints[i+1];
      _dir.subVectors(b,a).normalize();
      _side.crossVectors(_dir,_up).normalize().multiplyScalar(halfW);
      writeQuad(i*36,a,b,_side);
      const vOff=_dir.set(0,halfW,0);
      writeQuad(i*36+18,a,b,vOff);
    }
    ropeGeo.attributes.position.needsUpdate=true;

    // Sync short shore mooring ropes between mooring posts and rocking barge bows.
    const mA=new T.Vector3(), mB=new T.Vector3();
    for(const m of moorings){
      const mOpen=foldOpenness(m.boat.obj);
      m.mesh.visible=mOpen>.02;
      if(!m.mesh.visible)continue;
      m.postTie.getWorldPosition(mA);
      m.bowTie.getWorldPosition(mB);
      const moorSag=.08*mOpen;
      for(let s=0;s<=m.segs;s++){
        const t=s/m.segs;
        const pt=m.pts[s];
        pt.set(
          T.MathUtils.lerp(mA.x,mB.x,t),
          T.MathUtils.lerp(mA.y,mB.y,t)-moorSag*Math.sin(Math.PI*t),
          T.MathUtils.lerp(mA.z,mB.z,t)
        );
      }
      for(let s=0;s<m.segs;s++){
        const a=m.pts[s], b=m.pts[s+1];
        _dir.subVectors(b,a).normalize();
        _side.crossVectors(_dir,_up).normalize().multiplyScalar(.010);
        const v1=[
          a.x-_side.x,a.y-_side.y,a.z-_side.z, a.x+_side.x,a.y+_side.y,a.z+_side.z, b.x+_side.x,b.y+_side.y,b.z+_side.z,
          a.x-_side.x,a.y-_side.y,a.z-_side.z, b.x+_side.x,b.y+_side.y,b.z+_side.z, b.x-_side.x,b.y-_side.y,b.z-_side.z,
        ];
        const v2=[
          a.x,a.y-.01,a.z, a.x,a.y+.01,a.z, b.x,b.y+.01,b.z,
          a.x,a.y-.01,a.z, b.x,b.y+.01,b.z, b.x,b.y-.01,b.z,
        ];
        for(let k=0;k<18;k++){m.posArr[s*36+k]=v1[k];m.posArr[s*36+18+k]=v2[k];}
      }
      m.geo.attributes.position.needsUpdate=true;
    }
  }

  function update(dt,time,reader){
    for(const f of flags){
      if(f.cloth){
        const active=foldOpenness(f.obj);
        f.cloth.rotation.z=Math.sin(time*2.4+f.phase)*.16*active;
        f.cloth.rotation.y=Math.cos(time*1.8+f.phase)*.12*active;
      }
    }

    for(const b of boats){
      const active=foldOpenness(b.obj);
      b.obj.position.y=.03+Math.sin(time*1.3+b.phase)*.014*active;
      b.obj.rotation.z=Math.sin(time*1.1+b.phase)*b.amp*active;
      b.obj.rotation.x=Math.cos(time*.9+b.phase)*b.amp*.55*active;
    }

    alignGangway();

    if(bird){
      const t=time*.83*foldOpenness(swallow);
      bird.position.set(Math.sin(t)*1.6,.37+.17*Math.cos(2*t),.46*Math.sin(2*t));
      bird.rotation.y=Math.atan2(-.92*Math.cos(2*t),1.6*Math.cos(t));
      bird.rotation.x=.32*Math.sin(2*t);
    }
    if(oarPivot){
      const active=foldOpenness(scullBoat.obj);
      oarPivot.rotation.y=Math.sin(time*1.7)*.22*active;
      oarPivot.rotation.z=Math.cos(time*1.7)*.05*active;
    }

    for(const b of beasts){
      const active=foldOpenness(b.base);
      b.clock+=dt*active;
      if(active>0 || time===0)b.actor.pose(0,0,b.clock+b.phase);
    }

    for(const s of seated){
      const active=foldOpenness(s.obj);
      s.obj.rotation.y=s.yaw+Math.sin(time*1.1+s.phase)*.08*active;
      s.obj.rotation.x=Math.sin(time*1.6+s.phase)*.04*active;
    }

    for(const p of walkers){
      const active=foldOpenness(p.obj);
      if(!active && p.asleep)continue;
      p.asleep=!active;
      const dx=p.x1-p.x0,dz=p.z1-p.z0;
      const dir=Math.sign(Math.sin(p.walkTime*p.speed+p.phase))||1;
      const free=yieldToReader(p.obj.position,reader,dx*dir,dz*dir,.2);
      p.walkTime+=dt*active*free;
      const angle=p.walkTime*p.speed+p.phase;
      const cycle=.5-.5*Math.cos(angle);
      const x=T.MathUtils.lerp(p.x0,p.x1,cycle);
      const z=T.MathUtils.lerp(p.z0,p.z1,cycle);
      p.obj.position.set(x,.012,z);
      p.obj.rotation.y=Math.atan2(dz,-dx)+Math.PI*(1-turnAt(angle,p.speed));
      const step=distanceAt(angle,Math.hypot(dx,dz))*11.8+p.phase;
      const pace=T.MathUtils.smoothstep(Math.abs(Math.sin(angle)),.025,.69)*active*free;
      const sw=pace ? Math.sin(step)*.36*pace : 0;
      if(p.pole)rockLoad(p.pole,p.armR,step,pace);
      if(p.legL)p.legL.rotation.z=sw;
      if(p.legR)p.legR.rotation.z=-sw;
      const armMul=p.asset==='porter'?0:(p.asset==='peddler'?.15:.5);
      if(p.armL)p.armL.rotation.z=-sw*armMul;
      if(p.armR&&!p.pole)p.armR.rotation.z=sw*armMul;
    }

    for(const tr of trackers){
      const active=foldOpenness(tr.obj);
      tr.heaveTime+=dt*active;
      const heave=Math.sin(tr.heaveTime*.45)*.35;
      const tx=tr.baseX-heave;
      const tz=northBank(tx)-.82;
      tr.obj.position.set(tx,.012,tz);
      tr.obj.rotation.y=-Math.atan2(northBank(tx-.2)-northBank(tx+.2),.4);
      const stride=tr.heaveTime*.45;
      const sw=Math.sin(4.7*Math.sin(stride)+tr.phase)*.31*active*Math.abs(Math.cos(stride));
      if(tr.legL)tr.legL.rotation.z=sw;
      if(tr.legR)tr.legR.rotation.z=-sw;
    }

    syncTowline();
  }

  update(0,0);

  const points=[
    {id:'wharf-tea',objects:[teaShed,riverTavern,...tavernTables,grainA,grainB,dockBoat1.obj],anchors:[teaShed,riverTavern,...tavernTables,grainA]},
    {id:'wharf-barge',objects:[warehouse,cailou,cargoBoat.obj,mastBoat.obj],anchors:[warehouse,cargoBoat.obj]},
    {id:'wharf-tracker',objects:[pavilion,...trackers.map(t=>t.obj),rope],anchors:[pavilion,trackers[2].obj]},
    {id:'wharf-scull',objects:[scullBoat.obj],anchors:[scullBoat.obj]},
  ];

  return {
    root,
    boats,
    trackers,
    walkers,
    towline:{rope,points:ropePoints,getStart:()=>pStart.clone(),getEnd:()=>pEnd.clone(),mastTop,leadHook:trackers.at(-1).hook},
    points,
    update,
    boatsInWater:()=>boats.every(b=>dryLand(b.x,b.z)<0 && b.z>northBank(b.x)+.5 && (b.x>-62.5 || b.z<southBank(b.x)-.35)),
  };
}
