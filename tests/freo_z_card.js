// Run with node tests/freo_z_card.js. Exercise the bundled card without a browser or a robot.
const assert = require('node:assert/strict');
class Element {
  constructor(){this.children=[];this.dataset={};this.style={setProperty(){}};this.classList={add(){},toggle(){},remove(){}};}
  attachShadow(){this.shadowRoot=new Element();}
  insertBefore(node,ref){this.children.splice(this.children.indexOf(ref),0,node);}
  getBoundingClientRect(){return {height:0};}
  append(...nodes){this.children.push(...nodes);}
  get childElementCount(){return this.children.length;}
  replaceChildren(...nodes){this.children=nodes;}
  addEventListener(event,fn){this[event]=fn;}
  setAttribute(k,v){this[k]=v;}
  querySelector(){return null;}
  querySelectorAll(){return [];}
  find(label){return this.textContent===label?this:this.children.map(n=>n.find?.(label)).find(Boolean);}
}
global.Element=Element;
global.HTMLElement=Element;
global.document={createElement:()=>new Element()};
global.customElements={get(key){return this[key];},define(key,cls){this[key]=cls;}};
global.window={matchMedia:()=>({matches:true})};
global.requestAnimationFrame=()=>{};
require('../frontend_assets/narwal-cloud-card.js');
const card=new (customElements.get('narwal-cloud-card'))();
const a={data_freshness:'Fresh',map_id:1,robot_activity:'Idle',station_contact:'Docked',
  freo_z_ultra_trial_enabled:true,freo_z_ultra_trial_modes:['Vacuum then mop','Vacuum','Mop','Vacuum and mop'],
  freo_z_ultra_start_block:null,clean_start_block_reason:'General starts unavailable'};
card._scrollSnapshot=()=>[];
card._restoreScroll=()=>{};
card._config={entity:'vacuum.test',map_entity:'image.map'};
card._hass={states:{'vacuum.test':{state:'docked',attributes:a},
  'image.map':{state:'2026-12-01',attributes:{map_id:1,rooms:{1:'Hall',2:'Kitchen',3:'Office'},excluded_room_ids:[3]}}}};
const find=label=>card.shadowRoot.find(label);
card._render();
assert(!find('All rooms'));
assert(find('Office (restricted)').disabled);
find('Hall').click();
find('Kitchen').click();
assert.deepEqual([...card._selected],['2']);
assert(!find('Start selected rooms'));
const calls=[];
card._call=(...args)=>calls.push(args);
for(const mode of a.freo_z_ultra_trial_modes){
  card._trialMode=mode;card._render();
  const start=find('Start one room');
  assert(!start.disabled);start.click();
  assert.deepEqual(calls.at(-1).slice(0,4),['vacuum','send_command','vacuum.test',
    {command:'freo_z_ultra_room_trial',params:{map_id:1,room_id:2,mode,experimental_confirmed:true}}]);
  assert(calls.at(-1)[4].includes('Kitchen'));
}
a.freo_z_ultra_start_block='Wait for drying';card._render();
assert(find('Start one room').disabled);
a.freo_z_ultra_trial_enabled=false;card._render();
assert(!find('Start one room'));
assert.equal(card._selected.size,0);
console.log('Freo Z Ultra card checks passed');
