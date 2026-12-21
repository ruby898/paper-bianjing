import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {loadStock,placeStock} from '../../paper/actors/stock.js';
import {carriedSedan} from '../../paper/actors/sedan.js';
import {plantCutPaperTree} from '../../paper/actors/trees.js';
import {foldOpenness} from '../01-countryside/stage.js';
import {addArticulatedWalker,addPosedTownsfolk} from '../04-riverside-market/motion.js';
import {STREET_LEFT,STREET_SEAM_X,createStreetPath} from './terrain.js';
import {cityStreetLandscape} from './landscape.js';
import {attachSigns} from './signs.js';

export const STREET_STOCK=['home','table','market','transport','animals','flora','buildings','road'];

export async function mountCityStreet(context) {
  const [glb,stock]=await Promise.all([
    new GLTFLoader().loadAsync('./scenes/06-city-street/street.glb'),
    context.stock ?? loadStock(STREET_STOCK),
  ]);
  const path=createStreetPath();
  const street=buildStreet({...context,gltfScene:glb.scene,path,stock});
  cityStreetLandscape(context.scene,context.materials);
  return {left:STREET_LEFT,right:STREET_SEAM_X,path,...street};
}

// Half extents at street level, then the centre's offset towards the storefront.
// Eaves and parasol rims cast shadows without blocking the adjoining footpath.
const footprints={
  sunyang_hall:[2.29,1.54,.41], sunyang_wing:[1.29,1.17,.15],
  wang_lodging:[1.87,1.16,.05], wang_post:[.25,.16],
  silk_shop:[1.23,1.075,.14], yang_shop:[1.15,1.21,.24], liu_incense:[1.49,1.55,.4],
  pawn_canopy:[1.15,1.32,.59], jie_board:[.55,.25,0,-.02],
  li_stall:[.61,.355,0,-.1], held_donkey:[.52,.38,0,.14], courtyard_roof:[1.39,.99],
  zhao_clinic:[1.51,1.51,.35], four_mouth_well:[.79,.66], west_residence:[1.21,.83,.08],
  barrel_cart:[1.39,.52,.12], alley_rider:[.59,.17,.03], board_porter:[.69,.16],
  four_horse_cart:[1.59,.704], street_wheelbarrow:[.62,.28,0,-.155],
  street_storyteller:[.15,.15], straw_rider:[.55,.18,0,.053],
  basket_hawker:[.55,.16,-.072], trinket_vendor:[.22,.15,0,-.08],
  street_kitchen:[.61,.28], umbrella_stall:[.49,.32,.07], old_elm:[.21,.21],
};

const quarter=Math.PI/2;

export function buildStreet({gltfScene,stock,sharedAssets,townsfolkAssets,treeAssets,vehiclesAssets,
  materials,stage,scenery,path}) {
  const root=new T.Group();
  root.name='city-street';
  scenery.add(root);
  const actors=[],points=[];
  const context={stage,materials,path,sharedAssets,townsfolkAssets,scenery:root};

  function place(id,x,z,yaw=0,scale=1,kind='house'){
    const obj=gltfScene.getObjectByName(id).clone();
    obj.traverse(n=>{
      if(!n.isMesh)return;
      n.material=materials.paper({vary:false});
      n.castShadow=n.receiveShadow=true;
    });
    attachSigns(obj);
    obj.position.set(x,.012,z);
    obj.rotation.y=yaw;
    obj.scale.setScalar(scale);
    root.add(obj);
    stage.add(obj,kind,false);
    const [w,d,front=0,along=0]=footprints[id];
    const u=Math.cos(yaw),v=Math.sin(yaw);
    path.addBox(x+(v*front+u*along)*scale,z+(u*front-v*along)*scale,w*scale,d*scale,yaw);
    return obj;
  }
  function prop(id,x,z,yaw,scale,w,d,kind='bale'){
    return placeStock(stock,id,{stage,materials,path,x,z,yaw,scale,box:[w,d],kind});
  }
  function tree(name,x,z,scale,yaw){
    path.addCircle(x,z,.19*scale);
    return plantCutPaperTree(stage,treeAssets,materials,name,x,z,scale,yaw);
  }
  function stand(role,x,z,yaw,scale=.98,radius=.166){
    const person=addPosedTownsfolk({...context,role,x,z,yaw,scale,radius,phase:actors.length*2.4});
    actors.push(person);
    return person.obj;
  }
  function walk(role,x0,z0,x1,z1,speed,phase){
    const person=addArticulatedWalker({...context,role,x0,z0,x1,z1,speed,phase,radius:.175});
    actors.push(person);
    return person.obj;
  }
  function note(id,objects,...locations){
    const anchors=locations.map(([x,z])=>({position:new T.Vector3(x,.012,z)}));
    points.push({id:'street-'+id,objects,anchors});
  }

  // 06-01. A pair of dark chairs below the projecting festival arch.
  const hall=place('sunyang_hall',-160.08,-3.95,0,1,'inn');
  function litter(x,z,phase){
    const chair=carriedSedan({vehiclesAssets,townsfolkAssets,materials},phase);
    chair.root.position.set(x,.012,z);
    root.add(chair.root);
    stage.add(chair.root,'bale',false);
    path.addBox(x,z,1.11,.35);
    actors.push({update:(_,t)=>chair.pose(t,foldOpenness(chair.root))});
    return chair.root;
  }
  const chairs=[litter(-159.14,1.93,1.74),litter(-161.62,2.16,0)];
  stand('official_red',-162.95,1.81,-1.48);
  stand('gift_bearer',-158,2.55,-1.27);
  stand('waiter_apron',-158.68,-1.76,-.54);
  stand('merchant_cap',-159.08,-1.22,2.54);
  stand('woman_lotus',-161.39,-1.14,1.95);
  stand('child_pinwheel',-160.94,-1.04,-2.18,.88,.126);
  stand('tea_server',-160.5,-1.62,-.26);
  const horse=place('alley_rider',-158.47,-.57,Math.PI,1,'horse');
  walk('scholar_white',-159.6,-.25,-162.93,-.26,.56,.23);
  note('sunyang',[hall,...chairs,horse],[-160.1,-.51],[-161.6,1.32]);

  // 06-02. Visitors gather at the west kitchen. The inn occupies the near bank of the street.
  const wing=place('sunyang_wing',-164.14,-3.36);
  const inn=place('wang_lodging',-164.04,7.53,-.03,.91);
  const li=place('li_stall',-165.66,2.48,-.05,1,'bale');
  const guide=li.localToWorld(new T.Vector3(-1.02,0,.746));
  path.addCircle(guide.x,guide.z,.17);
  stand('citizen_ochre',-165.11,3.09,-2.36);
  stand('woman_ochre',-165.71,3.16,2.88);
  stand('merchant_cap',-164.75,2.63,-1.48);
  const yang=place('yang_shop',-165.31,-6.61,-1.06);
  const silk=place('silk_shop',-170.33,-6.76,1.08);
  const food=place('street_kitchen',-163.2,-1.41,.04,1,'bale');
  prop('market_parasol',-162.28,-1.75,.1,.87,.07,.07);
  prop('buns',-162.32,-1.39,.08,.83,.28,.25);
  prop('grain_bin',-161.96,-1.8,.1,.85,.197,.19);
  prop('jar_stand',-157.92,-1.85,.1,.93,.41,.16);
  prop('sealed_wine',-157.74,-1.49,.23,1,.15,.15);
  stand('laborer_short',-157.77,-1.13,-1.11);
  stand('citizen_ochre',-161.86,-.64,2.92);
  stand('woman_parasol',-159.64,-1.18,-2.07);
  stand('cook_ladle',-163.35,-1.91,.3);
  stand('child_drum',-162.67,-.83,3,.91,.14);
  stand('citizen_sage',-163.12,-.78,2.95);
  // The listeners face the storyteller, with the shorter children in front.
  // Leave a gap in the arc to see the speaker's hand from the main road.
  const teller=place('street_storyteller',-164.79,-1.62,-.1,1.08,'townsfolk');
  const audience=[];
  for(const [role,x,z,size=1] of [
    ['monk_robe',-165.56,-1.55],['child_girl',-165.23,-1.26,.89],
    ['elder_cane',-165.89,-1.21],['citizen_ochre',-165.61,-.91],
    ['taoist_robe',-166.17,-.88],['woman_teal',-165.97,-.51],
    ['child_boy',-165.25,-.73,.9],['scholar_white',-165.59,-.38],
    ['citizen_indigo',-165.14,-.36],['child_pinwheel',-164.79,-.93,.91],
    ['merchant_cap',-164.52,-.4],['woman_ochre',-164.17,-.7],
    ['child_boy',-164.33,-1.21,.86],['shop_clerk',-163.95,-1.4],
    ['scholar_blue',-163.82,-.94],['laborer_short',-163.49,-.58],
    ['elder_robe',-163.86,-.36],
  ]){
    const listener=stand(role,x,z,Math.atan2(teller.position.x-x,teller.position.z-z),size,size<1 ? .12 : .152);
    listener.userData.foldAnchor=teller;
    listener.userData.listenerIndex=audience.length;
    audience.push(listener);
  }
  walk('flower_seller',-163.67,1.68,-166.54,1.53,.37,1.8);

  // Keep the four abreast on the east half of the lane. The barrow faces
  // the other way, leaving the crossing centreline clear between them.
  const freight=place('four_horse_cart',-166.73,-3.48,-1.63,.92,'bale');
  const barrow=place('street_wheelbarrow',-168.66,-1.38,1.23,.94,'bale');
  const northHorse=place('alley_rider',-166.89,-1.04,-1.91,.96,'horse');
  const wagon=placeStock(stock,'covered_wagon',{stage,materials,x:-166.93,z:-7.35,yaw:-quarter,scale:.86});
  path.addBox(-166.93,-6.94,.33,.83);
  const mule=prop('draft_mule',-166.93,-6.42,-quarter,.95,.45,.13);
  mule.userData.foldAnchor=wagon;
  stand('peddler_hat',-166.39,-5.48,-1.48);
  stand('citizen_indigo',-168.53,-7.65,.82);
  stand('tea_server',-168.54,-8.21,.35);
  stand('citizen_cream',-168.83,-3.65,1.76);
  stand('merchant_hat',-168.92,-4.12,1.23);
  walk('woman_lotus',-168.33,-6.98,-168.34,-2.53,.48,.8);
  note('wing',[wing,inn,li,food,yang,silk,northHorse,freight,barrow,teller,...audience],
    [-164.77,.09],[-165.19,.1],[-164.74,2.04],[-167.8,-3.28],[-167.76,-5.86]);

  // 06-03. Leave the centre of the north–south lane clear to both ends.
  const scent=place('liu_incense',-170.85,-3.85);
  // The guesthouse sign stands outside its west corner, across the lane from 解.
  const sign=place('wang_post',-167.14,4.36,-.09);
  inn.userData.foldAnchor=sign;
  const barrels=place('barrel_cart',-169.95,3.92,.53,1,'bale');
  stand('laborer_short',-170.82,3.48,1.62);
  stand('laborer_short',-169.71,2.88,.96);
  const returningRider=place('alley_rider',-168.68,1.73,1.78,.96,'horse');
  stand('merchant_hat',-169.36,1.87,1.74);
  stand('child_boy',-169.41,2.28,2.87,.89,.126);
  stand('scholar_white',-166.89,2.24,-.92);
  stand('woman_teal',-166.7,2.61,-1.94);
  stand('citizen_sage',-167.19,2.91,1.15);
  stand('child_girl',-167.12,2.54,.07,.86,.12);
  stand('scholar_blue',-168.46,2.76,1.91);
  stand('elder_robe',-168.39,4.11,.48);
  stand('merchant_cap',-168.71,4.51,2.81);
  walk('gift_bearer',-166.95,5.23,-166.95,7.34,.42,1.4);
  stand('laborer_short',-169.12,-.46,1.23);
  stand('laborer_short',-168.58,-.29,-1.44);
  stand('fan_stroller',-169.57,-1.07,-.42);
  stand('monk_robe',-170.89,-.83,.92);
  stand('elder_robe',-170.36,-.61,-2.21);
  stand('woman_ochre',-171.6,-1.21,2.72);
  stand('shop_clerk',-169.8,-1.65,1.17);
  stand('merchant_cap',-166.38,-1.57,-.8);
  stand('citizen_sage',-166.49,-.56,2.34);
  stand('child_drum',-166.49,-1.09,1.04,.94,.125);
  stand('taoist_whisk',-170.67,2.16,.88);
  stand('monk_robe',-170.17,2.33,-1.81);
  stand('scribe_scroll',-165.74,3.87,-1.85);
  prop('travel_chest',-166.28,3.95,.14,1,.28,.16);
  walk('citizen_cream',-166.66,-.01,-165.77,.036,.33,2.4);
  walk('scholar_blue',-169.39,1.31,-171.04,1.34,.45,1.73);
  note('crossing',[scent,sign,barrels,returningRider],[-169.6,-.11],[-167.72,2.22],[-167.62,4.31],[-171.62,4.16]);

  // 06-04. The opening between well and stands continues into a small back lane.
  const well=place('four_mouth_well',-175.66,-1.76,-.1,1,'bale');
  stand('citizen_cream',-176.63,-2.16,.86);
  stand('woman_ochre',-175.95,-2.71,.32);
  prop('woven_basket',-175.51,-2.69,.25,1,.14,.14);
  prop('peddler',-174.66,-2.91,-1.57,1,.48,.15);
  stand('citizen_sage',-175.03,-3.05,1.12);
  const stalls=[[-172.55,-1.49,.19],[-173.28,-2.72,.39],[-173.91,-1.31,-.1]]
    .map(([x,z,yaw])=>place('umbrella_stall',x,z,yaw,.93,'bale'));
  const pawn=place('pawn_canopy',-174.47,4.62,.76);
  const board=place('jie_board',-174.18,7.21,.12,1,'bale');
  const donkey=place('held_donkey',-172.51,6.65,1.03,1,'donkey');
  const lots=prop('lot_stand',-171.94,4.74,.22,1,.39,.15);
  for(const item of [board,donkey,lots])item.userData.foldAnchor=pawn;
  stand('merchant_cap',-172.65,-.75,2.96);
  stand('child_boy',-173.33,-.73,2.67,.9,.131);
  stand('woman_teal',-173.96,-.57,3.05);
  stand('elder_cane',-174.83,-.74,-2.22);
  stand('peddler_hat',-176.65,-1.17,1.31);
  prop('peddler',-173.61,2.86,.12,1,.47,.15);
  stand('citizen_ochre',-174.38,2.93,1.95);
  stand('child_girl',-174.2,2.52,1.49,.91,.126);
  prop('pail_staves',-175.45,-.88,.03,.94,.11,.11);
  prop('pail_staves',-176.12,-.86,-.19,1,.12,.12);
  // The peddler's rack and the panniers sit in separate lanes from passing walkers.
  const hawker=place('trinket_vendor',-174.74,1.92,-.16,1,'peddler');
  stand('child_boy',-174.38,1.87,-1.43,.87,.12);
  stand('woman_lotus',-174.03,2.06,-1.93);
  const rider=place('straw_rider',-176.13,1.32,-.13,.99,'horse');
  stand('citizen_cream',-175.82,1.82,-2.52);
  stand('merchant_cap',-176.97,1.37,1.53);
  const panniers=place('basket_hawker',-172.35,1.35,Math.PI-.12,.97,'porter');
  const secondPanniers=place('basket_hawker',-171.73,-.16,.08,.92,'porter');
  stand('fan_stroller',-172.69,2.02,1.16);
  stand('citizen_sage',-175.38,1.94,-.11);
  stand('merchant_hat',-177.29,1.65,1.89);
  stand('citizen_indigo',-173.36,1.83,-1.61);
  walk('merchant_hat',-175.78,-.18,-173.92,-.17,.49,1.1);
  walk('child_girl',-178.01,1.04,-179.5,.98,.51,1.4);
  stand('fan_stroller',-175.52,2.3,.76);
  stand('citizen_ochre',-174.91,2.44,-1.88);
  prop('carrying_box',-175.18,2.76,.15,1,.14,.11);
  stand('monk_robe',-175.48,3.35,.73);
  // Customers cluster on the open side of the shed, leaving the carts room to turn.
  for(const [role,x,z,yaw] of [
    ['citizen_sage',-173.31,6.56,2.96],['merchant_hat',-173.02,6.11,-2.34],
    ['woman_teal',-172.34,5.49,-1.55],
    ['elder_robe',-171.8,4.36,.24],['scholar_white',-171.8,5.13,-2.96],
    ['merchant_hat',-171.35,5.21,-1.82],
    ['woman_ochre',-172.65,3.89,-.82],['merchant_cap',-173.12,3.72,.16],
    ['scholar_blue',-171.83,3.94,-1.14],['citizen_cream',-172.98,3.24,2.84],
    ['peddler_hat',-172.52,3.28,-1.39],['citizen_indigo',-171.81,2.98,1.5],
    ['elder_cane',-171.37,2.91,-1.12],
  ])stand(role,x,z,yaw).userData.foldAnchor=pawn;
  stand('child_boy',-172.75,5.94,-2.36,.9,.12).userData.foldAnchor=pawn;
  walk('laborer_short',-171.38,5.68,-171.44,7.62,.36,.35);
  // Two parasols beyond the barrel wheels, on the near side of the picture.
  prop('market_parasol',-169.35,5.79,.03,.93,.075,.075);
  prop('wine_table',-169.36,6.32,0,1,.29,.43);
  stand('shop_clerk',-169.69,5.66,.35);
  stand('elder_robe',-168.86,6.09,-1.38);
  stand('merchant_cap',-169.96,6.27,1.42);
  stand('child_girl',-170.05,6.7,1.92,.9,.128);
  stand('citizen_indigo',-169.34,6.98,2.84);
  prop('market_parasol',-168.71,6.99,.14,.91,.075,.075);
  prop('cutlery',-168.72,6.64,-.04,1,.34,.16);
  stand('shop_clerk',-168.43,7.04,-2.8);
  walk('citizen_indigo',-173.21,1.12,-175.25,1.16,.44,1.6);
  note('well',[well,...stalls,pawn,board,donkey,lots,hawker,rider,panniers,secondPanniers],[-174.18,7.86],[-171.34,4.27],[-175.66,-.48],[-173.63,.04],[-174.73,3.52],[-176.13,.59],[-172.23,.44]);

  // 06-05/06. The clinic and private gate are the last two street fronts.
  const clinic=place('zhao_clinic',-178.09,-3.67);
  const boards=place('board_porter',-178.49,1.73,Math.PI,1,'bale');
  stand('merchant_hat',-177.31,-.94,-2.83);
  stand('woman_lotus',-178.64,-1.18,2.73);
  stand('child_girl',-178.22,-1.11,-2.47,.92,.13);
  stand('lamp_bearer',-179.41,-1.38,.21);
  walk('woman_ochre',-176.79,-.34,-179.23,-.44,.38,.9);
  note('clinic',[clinic,boards],[-178.06,-.36]);
  const gate=place('west_residence',-180.97,-3.22);
  const willow=tree('song_willow',-181.84,-1.32,.83,-1.23);
  const elm=place('old_elm',-179.94,-1.69,1.29,.74,'bank_tree');
  stand('gift_bearer',-179.87,-.54,-1.4);
  prop('carrying_box',-180.12,-.42,.07,.94,.13,.09);
  stand('elder_robe',-180.93,-1.56,.83);
  stand('child_boy',-180.35,-1.04,-2.51,.85,.13);
  walk('citizen_sage',-179.72,1.19,-181.56,1.31,.34,2.65);
  note('gate',[gate,willow,elm],[-180.98,-.23]);

  // Roofs and courtyards frame the main street without filling in the crossroads.
  for(const row of [
    [-159.44,-7.58,.12,1.09],[-162.69,-7.29,.1,.87],[-173.89,-6.78,-.19,.98],
    [-177.93,-7.41,.08,1.08],[-181,-6.63,.05,.73],[-159.38,5.62,.27,1.02],
    [-177.43,5.38,-.25,.86],
    [-176.64,7.89,.26,.72],[-160.67,8.34,.04,.68],
  ])place('courtyard_roof',...row);
  place('old_elm',-174.75,-3.93,-.62,1.15,'bank_tree');
  place('old_elm',-161.99,5.39,.95,.89,'bank_tree');
  // West of the last tiled courtyard the foreground breaks into trees.
  place('old_elm',-166.58,8.71,-.48,.87,'bank_tree');
  place('old_elm',-180.58,4.62,.46,1.18,'bank_tree');
  place('old_elm',-179.38,7.52,-.45,1.07,'bank_tree');
  for(const row of [
    ['song_pine',-181.37,7.32,.94,.49],['song_shrub',-181.38,5.42,1.12,-.75],
    ['song_broadleaf',-179.28,5.78,.85,-.54],['song_shrub',-178.58,7.18,1.1,.63],
    ['song_broadleaf',-162.12,-5.51,1.04,-.35],['song_shrub',-165.57,-3.35,.68,.48],
    ['song_willow',-172.92,-4.48,1.03,.37],['song_broadleaf',-176.32,-5.19,1.12,.02],
    ['song_pine',-179.97,-7.72,.96,-.25],['song_broadleaf',-157.86,5.06,.87,.54],
    ['song_shrub',-161.87,4.97,.92,.9],['song_shrub',-166.06,8.06,.96,.09],
    ['song_shrub',-174.99,8.28,.92,-.27],['song_shrub',-175.94,4.01,.92,.71],
    ['song_willow',-179.95,3.48,.8,.6],['song_shrub',-181.45,2.61,.91,.22],
  ])tree(...row);
  prop('yard_bamboo',-180.47,-4.66,-.22,1,.21,.21);
  prop('garden_gate',-177.62,3.38,.1,1,.68,.22,'house');
  prop('wattle',-176.3,3.4,-.12,1,.59,.1);
  prop('yard_bamboo',-178.63,3.61,.04,1.22,.18,.18);
  prop('stone_steps',-180.97,-2.37,0,.72,.32,.19);
  prop('bedroll',-164.21,3.32,0,1,.17,.14);
  prop('woven_basket',-164.71,3.5,.18,1.13,.14,.14);
  prop('sealed_wine',-159.15,3.67,-.1,1,.14,.14);
  prop('wine_vat',-159.54,3.86,0,1,.2,.2);
  prop('post_rail',-159.09,4.22,-.04,1.26,.62,.06);
  stand('citizen_cream',-158.64,3.47,-1.3);
  walk('child_boy',-161.73,3.34,-159.99,3.22,.62,1.6);
  prop('rest_seat',-162.47,4.19,-.16,1,.41,.18);
  prop('wattle',-179.17,3.24,.21,1.1,.47,.06);
  prop('piles',-176.31,2.62,-.12,1.31,.59,.11);
  stand('laborer_short',-176.88,2.22,1.08);
  stand('citizen_sage',-177.49,2.67,1.98);
  stand('woman_teal',-179.3,2.82,-1.7);
  prop('courtyard_bird',-179.87,2.56,.66,1,.09,.05);
  prop('courtyard_bird',-180.13,2.35,2.12,1,.09,.05);
  return {root,points,update(dt,time,playerPos){
    for(const actor of actors)actor.update(dt,time,playerPos);
  }};
}
