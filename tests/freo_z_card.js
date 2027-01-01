// Run with node tests/freo_z_card.js. Exercise the bundled card without a browser or a robot.
const assert = require('node:assert/strict');
class Element {
  constructor(){this.children=[];this.dataset={};this.style={setProperty(){}};this.classList={add(){},toggle(){},remove(){}};}
  attachShadow(){this.shadowRoot=new Element();}
  insertBefore(node,ref){this.children.splice(this.children.indexOf(ref),0,node);}
  getBoundingClientRect(){return {height:0};}
  append(...nodes){for(const node of nodes)if(typeof node==='object')node.parent=this;this.children.push(...nodes);}
  prepend(...nodes){this.children.unshift(...nodes);}
  get childNodes(){return this.children;}
  get childElementCount(){return this.children.length;}
  replaceChildren(...nodes){this.children=nodes;}
  addEventListener(event,fn){this[event]=fn;}
  setAttribute(k,v){this[k]=v;}
  querySelector(){return null;}
  querySelectorAll(){return [];}
  find(label){if(this.hidden)return;return this.textContent===label?this:this.children.map(n=>n.find?.(label)).find(Boolean);}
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
a.freo_z_ultra_room_settings=true;
a.model_profile={cleaning_preferences:{
  fan:[[1,'Noise Reduction'],[2,'Standard'],[3,'Turbo'],[4,'Max']],
  humidity:[[1,'Slightly dry'],[2,'Standard'],[3,'High']],
  passes:[[1,'1×'],[2,'2×']]
}};
card._render();
find('Kitchen').click();find('Hall').click();
assert.deepEqual([...card._selected],['2','1']);
find('Max').click();find('High').click();find('2×').click();
find('Start 2 rooms').click();
assert.deepEqual(calls.at(-1)[3].params,{map_id:1,rooms:[2,1],mode:'Vacuum then mop',
  fan:4,humidity:3,passes:2,experimental_confirmed:true});
assert(calls.at(-1)[4].includes('Kitchen → Hall'));
assert(calls.at(-1)[4].includes('Experimental'));
find('Clear').click();assert.equal(card._selected.size,0);
find('Hall').click();
for(const mode of ['Mop','Vacuum','Vacuum and mop']){
  find(mode).parent.click();
  find('Start one room').click();
  const params=calls.at(-1)[3].params;
  assert.equal(params.mode,mode);
  assert.equal(params.passes,1);
  assert.equal(params.fan,mode==='Mop'?undefined:mode==='Vacuum'?2:3);
  assert.equal(params.humidity,mode==='Vacuum'?undefined:1);
  assert.equal('fan' in params,mode!=='Mop');
  assert.equal('humidity' in params,mode!=='Vacuum');
}
a.freo_z_ultra_start_block='Wait for drying';card._render();
assert(find('Start one room').disabled);
a.freo_z_ultra_trial_enabled=false;card._render();
assert(!find('Start one room'));
assert.equal(card._selected.size,0);
a.model_profile.cleaning_preferences.name='Freo Z Ultra';
a.model_profile.cleaning_preferences.room_plans=true;
a.model_profile.cleaning_preferences.custom_rooms={passes:[[1,'1×'],[2,'2×'],[3,'3×']],coverage:[[1,'Standard'],[2,'Intensive']]};
a.model_profile.cleaning_preferences.modes=a.model_profile.room_cleaning_modes=a.freo_z_ultra_trial_modes;
a.rooms={1:'Hall',2:'Kitchen'};
a.local_plans_enabled=true;
a.freo_z_custom_plans_supported=true;
a.model_profile.cleaning_preferences.freo_mind_modes=['Vacuum','Mop','Vacuum and mop','Vacuum then mop'];
card._tab='plans';card._render();
a.local_plans=['Vacuum','Mop'].map((mode,i)=>({id:String(i),name:mode,map_id:1,rooms:[1],mode,passes:2,fan:3,humidity:2}));
card._render();
assert(find('Vacuum · 2× · Suction Turbo'));
assert(find('Mop · 2× · Humidity Standard'));
a.local_plans=[];
card._render();
assert(!find('+ New cleaning plan').disabled);
find('+ New cleaning plan').click();
assert.equal(card._planDraft.mode,'Vacuum');
assert.equal(card._planDraft.allow_mop_drying,false);
assert.equal(card._planDraft.enabled,false);
card._planDraft.name='Test';
find('Kitchen').click();
find('Individual · 3× & coverage').click();
assert(!find('Freo Mind'));
find('Turbo').click();find('3×').click();find('Intensive').click();
find('Hall').click();
find('Save plan').click();
const saved=calls.at(-1)[3].params.plan;
assert.equal(saved.mode,'Custom');
assert.deepEqual(saved.rooms,[2,1]);
assert.deepEqual(saved.custom_settings,{2:{mode:'Vacuum',fan:3,passes:3,coverage:2},1:{mode:'Vacuum',fan:2,passes:1,coverage:1}});
card._planDraft=null;
a.local_plans=[{...saved,id:'test'}];card._render();
assert(find('Kitchen · Vacuum · Turbo · 3× · Intensive'));
assert(find('Individual · Community tested'));
find('Run').parent.click();
assert(!calls.at(-1)[4].includes('Experimental'));
assert(calls.at(-1)[4].includes('supervise'));
a.model_profile.cleaning_preferences.freo_mind_plans=true;
card._planDraft=structuredClone(saved);card._planDraftId='test';card._render();
find('Freo Mind').click();find('Vacuum then mop').click();find('Save plan').click();
const mixed=calls.at(-1)[3].params.plan;
assert.deepEqual(mixed.custom_settings[2],{mode:'Vacuum then mop',smart:true});
assert.deepEqual(mixed.custom_settings[1],saved.custom_settings[1]);
card._planDraft=null;card._planDraftId=null;a.local_plans=[{...mixed,id:'test'}];card._render();
assert(find('Kitchen · Vacuum then mop · Freo Mind'));
card._planDraft=structuredClone(mixed);card._planDraftId='test';card._render();
find('Save plan').click();
assert.deepEqual(calls.at(-1)[3].params.plan.custom_settings,mixed.custom_settings);
card._planDraftId=null;
a.local_plans=[];
card._planDraft=null;card._tab='clean';a.local_plans_enabled=false;
a.freo_z_custom_rooms_supported=true;
a.freo_z_ultra_areas_enabled=true;
a.freo_z_ultra_start_block=null;
a.freo_z_ultra_trial_enabled=true;
card._render();
find('Kitchen').click();find('Hall').click();
find('Individual · 3× & coverage').click();
find('Mop').click();find('High').click();find('3×').click();find('Intensive').click();
find('Start custom cleaning').click();
assert(calls.at(-1)[4].includes('Community tested'));
assert(!calls.at(-1)[4].includes('Experimental'));
assert.deepEqual(calls.at(-1)[3],{command:'freo_z_custom_rooms',params:{map_id:1,rooms:[2,1],
  settings:{2:{mode:'Mop',humidity:3,passes:3,coverage:2},1:{mode:'Vacuum',fan:2,passes:1,coverage:1}},
  experimental_confirmed:true}});
assert(find('Community tested · Assist vacuums mapped areas. For mopping, set up the separate Narwal blueprint.'));
find('Freo Mind').click();
find('Vacuum then mop').click();
find('Start custom cleaning').click();
assert.deepEqual(calls.at(-1)[3].params.settings[2],{mode:'Vacuum then mop',smart:true});
assert(calls.at(-1)[4].includes('Freo Mind · Community tested'));
find('Fixed').click();
find('Start custom cleaning').click();
assert.equal(calls.at(-1)[3].params.settings[2].smart,undefined);
find('Clear').click();
card._config.maintenance=[{entity:'sensor.bag',name:'Base station disinfection dust bag'}];
card._hass.states['sensor.bag']={state:'62',attributes:{remaining_hours:1790}};
a.care_parts=[{name:'Caster'},{name:'Cleaning Tray'}];
const care=card._maintenance();
for(const text of ['62% remaining · 75 d','Dust Bin Filter','Cleaning Tray','Caster'])assert(care.find(text),text);
assert(!care.find('Reset'));
card._config.maintenance=[{entity:'sensor.brush',name:'Zero-tangling floating brush',reset:'button.old'}];
card._hass.states['sensor.brush']={state:'99',attributes:{remaining_hours:296}};
const brush=card._maintenance();
assert(brush.find('Reset in Narwal after replacement'));
assert(!brush.find('Reset'));
delete card._config.maintenance;
delete a.care_parts;
delete a.model_profile.cleaning_preferences.freo_mind_modes;
delete a.freo_z_custom_rooms_supported;
delete a.freo_z_ultra_areas_enabled;
delete a.freo_z_custom_plans_supported;
delete a.model_profile.cleaning_preferences.custom_rooms;
delete a.model_profile.cleaning_preferences.room_plans;
a.model_profile.cleaning_preferences.name='Freo X Ultra';
a.freo_x_ultra_rooms_enabled=true;
a.freo_z_ultra_start_block=null;
a.freo_z_ultra_trial_enabled=true;
card._render();
find('Hall').click();
find('Start one room').click();
assert.equal(calls.at(-1)[3].params.mode,'Vacuum');
assert(calls.at(-1)[4].includes('Community tested'));
for(const mode of ['Mop','Vacuum then mop','Vacuum and mop']){
  find(mode).parent.click();
  find('Start one room').click();
  assert.equal(calls.at(-1)[3].params.mode,mode);
  assert(calls.at(-1)[4].includes(mode==='Vacuum and mop'?'Community tested':'Experimental'));
}
card._hass.states['vacuum.test'].state='paused';
Object.assign(a,{station_contact:'Docked',can_stop_cleaning:true,can_clear_paused_job:true,
  stop_and_dock_supported:true,robot_activity:'Paused (Vacuum and mop)'});
card._render();
assert(find('Resume'));
assert(!find('Stop & dock'));
find('Clear paused job').parent.click();
assert.deepEqual(calls.at(-1).slice(0,4),['vacuum','send_command','vacuum.test',{command:'clear_paused_job'}]);
assert(calls.at(-1)[4].includes('resume'));
a.station_contact='Not docked';card._render();
assert(!find('Clear paused job'));
assert(find('Stop & dock'));
a.station_contact='Charging contact';card._render();
assert(find('Clear paused job'));
a.data_freshness='Cached';card._render();
assert(!find('Clear paused job'));
card._hass.states['vacuum.test'].state='cleaning';
Object.assign(a,{data_freshness:'Fresh',robot_activity:'Vacuum and mop',active_job:{map_id:1,rooms:[2]},
  current_job_room:2,last_known_room:true,cleaning_progress:46,cleaning_elapsed:865,cleaning_area:11,
  last_known_cleaning_fields:['cleaning_area','cleaning_elapsed','cleaning_progress']});
card._render();
for(const label of ['Area · Last known','Time · Last known','Progress · Last known','Last known room','46%'])assert(find(label),label);
a.active_job.source='robot_current_task';
a.active_job.reported_settings={task_type:5,in_room_order:[{smart:1}]};
card._render();
assert(find('Freo Mind reported · 1 of 1 rooms'));
a.last_known_room=false;a.last_known_cleaning_fields=['cleaning_area'];card._render();
assert(find('Current room')&&find('Area · Last known')&&find('Progress'));
assert(!find('Time · Last known'));
card._hass.states['vacuum.test']={state:'docked',attributes:{
  robot_activity:'Idle',station_contact:'Docked',data_freshness:'Fresh',map_id:1,
  model_profile:{cleaning_preferences:{name:'Freo X Plus'}},freo_x_plus_trial_enabled:true,
  freo_x_plus_start_block:null,clean_start_block_reason:'General starts unavailable'}};
card._render();
find('Hall').click();find('Kitchen').click();
assert.deepEqual([...card._selected],['2']);
assert(!find('All rooms')&&!find('Mop')&&!find('Start selected rooms'));
find('Vacuum one room').click();
assert.deepEqual(calls.at(-1)[3],{command:'freo_x_plus_vacuum_trial',
  params:{map_id:1,room_id:2,experimental_confirmed:true}});
assert(calls.at(-1)[4].includes('Kitchen'));
card._hass.states['vacuum.test'].attributes.freo_x_plus_start_block='Busy';
card._render();
assert(find('Vacuum one room').disabled);
const modes=['Vacuum','Mop','Vacuum then mop','Vacuum and mop'];
card._hass.states['vacuum.test']={state:'docked',attributes:{
  robot_activity:'Idle',station_contact:'Docked',data_freshness:'Fresh',map_id:1,
  local_plans_enabled:true,maps_enabled:true,clean_start_block_reason:null,
  model_profile:{room_cleaning_modes:modes,cleaning_preferences:{name:'Flow 2',
    configured_cleaning:true,zone:true,zone_modes:modes,modes,fan:[[2,'Standard']],
    humidity:[[2,'Standard']],passes:[[1,'1×'],[2,'2×'],[3,'3×']]}}}};
card._hass.states['image.map'].attributes.vector_map={zone_grid:[0,0,48,32,1]};
card._vector=()=>null;card._render();find('Zones').parent.click();
card._zone=[2,2,14,14];card._preferencesOpen=true;card._render();
for(const mode of modes){
  find(mode).parent.click();find('Start zone').click();
  const {command,params}=calls.at(-1)[3];
  assert.equal(command,'clean_zone');assert.equal(params.mode,mode);
  assert.equal('fan' in params,mode!=='Mop');
  assert.equal('humidity' in params,mode!=='Vacuum');
  assert(!find('3×'));
}
find('Mop').parent.click();find('Save zone as plan').click();
assert.equal(card._planDraft.mode,'Mop');
console.log('Freo X Plus, X Ultra, Z Ultra and Flow 2 card checks passed');
