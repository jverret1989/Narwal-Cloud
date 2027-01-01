/* Narwal Cloud Card v0.23.20 — bundled or standalone HA Lovelace custom card. */
function narwalPartIcon(name, code, explicit, reported) {
  const generic = new Set(['mdi:tools','mdi:percent','mdi:wrench','mdi:wrench-outline']);
  const valid = x => typeof x === 'string' && /^mdi:[a-z0-9-]+$/.test(x) && !generic.has(x);
  if(valid(explicit))return explicit;
  if(valid(reported))return reported;
  const text = `${name||''} ${code||''}`.toLowerCase().replace(/[^a-z0-9]+/g,' ');
  for(const [re,icon] of [[/insert bin/,'mdi:delete-outline'],[/cleaning tray/,'mdi:tray'],[/dust\s*(bag|sack)|station bag/,'mdi:delete-outline'],[/filter/,'mdi:air-filter'],[/scraper|squeegee/,'mdi:format-paint'],[/brush cover|roller cover/,'mdi:rectangle-outline'],[/side brush/,'mdi:fan'],[/brush|roller/,'mdi:brush'],[/detergent|cleaning solution/,'mdi:bottle-tonic-outline'],[/crawler|mop|pad/,'mdi:layers-outline'],[/sensor|lidar|radar/,'mdi:radar'],[/caster|wheel/,'mdi:wheel']])if(re.test(text))return icon;
  return 'mdi:tools';
}
// Furniture enum values documented by cvette/narwal-ha (MIT; see THIRD_PARTY_NOTICES.md).
const NARWAL_FURNITURE_TYPES=Object.freeze({"1":["Single bed","single_bed"],"2":["Double bed","bed"],"3":["Crib","crib"],"4":["Square dining table","table"],"5":["Round dining table","round_table"],"6":["Square coffee table","coffee_table"],"7":["Round coffee table","round_coffee"],"8":["TV cabinet","cabinet"],"9":["Bedside table","cabinet"],"10":["Locker","cabinet"],"11":["Wardrobe","cabinet"],"12":["Shoe cabinet","cabinet"],"13":["Single-seat sofa","chair"],"14":["Multi-seat sofa","sofa"],"15":["L-shaped sofa","sofa_l"],"16":["Lounge sofa","chair"],"17":["Chair","chair"],"18":["Bar chair","stool"],"19":["Cat litter box","litter"],"20":["Pet feeding area","bowls"],"21":["Pet house","pet_house"],"22":["Washing machine","washer"],"23":["Refrigerator","fridge"],"24":["Floor air conditioner","appliance"],"25":["Floor fan","fan"],"26":["Potted plant","plant"],"27":["Floor mirror","mirror"],"28":["Toilet","toilet"],"29":["Piano","piano"],"30":["U-shaped sofa","sofa_u"],"31":["Desk","desk"],"32":["Grand piano","piano"],"33":["Washbasin","sink"],"34":["Stove","stove"],"74":["Wine cabinet","cabinet"],"75":["Cat house","pet_house"],"76":["Dog house","pet_house"],"77":["Round placeholder","round_generic"],"78":["Weighing scale","scale"]});
const narwalLabel=(options,value)=>options.find(([v])=>v===value)?.[1]??`Code ${value}`;
// Embedded, fictional sample map from the documentation; no entity or network required.
const NARWAL_PICKER_IMAGE='data:image/webp;base64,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';
const NARWAL_BUTTON_FIELDS=['refresh_entity','wash_entity','dry_entity','wash_and_dry_entity','empty_entity','settings_refresh_entity'];
class NarwalCloudCard extends HTMLElement {
  constructor() {
    super(); this.attachShadow({mode:'open'}); this._selected=new Set(); this._preferencesOpen=false;this._roomPreferences=null;
    this._zoneMode=false;this._zone=null;this._zoneDragging=false;this._mode='Vacuum and mop'; this._fan=2; this._humidity=2; this._passes=1;this._precision=null;this._smartClean=false;
    this._previewMap=null;this._layers={carpets:true,vision:true,names:true,restrictions:true,trail:true,positions:true};this._tab='clean'; this._busy=false; this._message=''; this._messageTimer=null; this._mapKey=''; this._signature=''; this._stateSignatures=new WeakMap();this._expandedSections=new Set();
  }
  setConfig(c) {
    if (!c || (c.entity && !/^vacuum\.[a-z0-9_]+$/.test(c.entity)) || (c.map_entity && !/^image\.[a-z0-9_]+$/.test(c.map_entity))) throw new Error('Select a cloud vacuum and optional floor map.');
    const optional=['refresh_entity','wash_entity','dry_entity','wash_and_dry_entity','empty_entity','settings_refresh_entity'];
    for(const k of optional) if(c[k] && !/^button\.[a-z0-9_]+$/.test(c[k])) throw new Error(`${k} must be a button entity.`);
    for(const k of ['charging_entity','battery_entity','drying_progress_entity','drying_remaining_entity','drying_elapsed_entity','drying_total_entity','freshness_entity']) if(c[k]&&!/^sensor\.[a-z0-9_]+$/.test(c[k])) throw new Error(`${k} must be a sensor.`);
    if(c.history_entity && !/^sensor\.[a-z0-9_]+$/.test(c.history_entity)) throw new Error('history_entity must be a sensor.');
    if(c.maintenance !== undefined && (!Array.isArray(c.maintenance)||c.maintenance.some(x=>!x||!/^sensor\.[a-z0-9_]+$/.test(x.entity||'')||(x.reset_entity&&!/^button\.[a-z0-9_]+$/.test(x.reset_entity))))) throw new Error('maintenance must be a list of sensor entries with optional reset buttons.');
    this._prefsMotion=null;this._deferredHassRender=false;this._prefMode=undefined;this._previewMap=null; this._tab='clean'; this._planDraft=null; this._planDraftId=null; this._planFocus=null; this._editingZonePlan=false; if(this._config?.entity!==c.entity)this._expandedSections.clear();this._config={...c};this._roomPreferences=null;this._zoneMode=false;this._zone=null;this._zoneDragging=false; this._restoreLayers();this._structSignature=null; this._selected.clear(); this._preferencesOpen=false; this._mapKey=''; this._signature=''; this._render();
  }
  _restoreLayers(){
    this._layers={carpets:true,vision:this._config.show_furniture!==false,names:true,restrictions:true,trail:true,positions:true};
    try{const data=JSON.parse(localStorage.getItem('narwal-cloud:layers:'+this._config.entity)||'null');if(data&&typeof data==='object')for(const k of Object.keys(this._layers))if(typeof data[k]==='boolean')this._layers[k]=data[k];}catch{}
  }
  _saveLayers(){try{localStorage.setItem('narwal-cloud:layers:'+this._config.entity,JSON.stringify(this._layers));}catch{}}
  _sameSignature(a,b){return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>x===b[i]);}
  _stateSignature(st,role){
    if(!st)return null;
    // HA state snapshots are immutable. Weak keys allow old snapshots to be collected.
    let cache=this._stateSignatures.get(st);if(!cache){cache={};this._stateSignatures.set(st,cache);}
    if(Object.prototype.hasOwnProperty.call(cache,role))return cache[role];
    let a=st.attributes;
    if(role==='vacuum'){a={...a};for(const k of ['battery_percentage','charging_status','cleaning_area','cleaning_elapsed','cleaning_progress','drying_progress','drying_remaining','drying_total','drying_elapsed'])delete a[k];}
    if(role==='map'&&a?.vector_map){a={...a};if(a.display_overlay)a.display_overlay={room:a.display_overlay.room,trajectory_source:a.display_overlay.trajectory_source,trajectory_recovered:a.display_overlay.trajectory_recovered};}
    return cache[role]=JSON.stringify([st.state,a]);
  }
  _structuralSignature(refs,h){
    return refs.map((id,i)=>i>=8&&i<=13?(h.states[id]?id:null):this._stateSignature(h.states[id],i===0?'vacuum':i===1?'map':'full'));
  }
  set hass(h) {
    this._hass=h; if(!this._config?.entity)return;
    const refs=['entity','map_entity','refresh_entity','wash_entity','dry_entity','wash_and_dry_entity','empty_entity','history_entity','charging_entity','battery_entity','drying_progress_entity','drying_remaining_entity','drying_elapsed_entity','drying_total_entity','freshness_entity','settings_refresh_entity'].map(k=>this._ref(k)).concat((this._config.maintenance||[]).flatMap(x=>[x.entity,this._resetRef(x)]));
    refs.push(...(h.states[this._config.entity]?.attributes?.settings_entities||[]).map(x=>x.entity));
    const sig=refs.map(id=>this._stateSignature(h.states[id],'full'));
    if(!this._sameSignature(sig,this._signature)){
      if(this._prefsMotion||this._layerMotion||this._zoneDragging){this._deferredHassRender=true;return;}
      if(this.shadowRoot.activeElement?.dataset?.planEdit)return;
      const delay=300-(performance.now()-(this._lastRenderAt??-Infinity));
      if(delay>0&&this.shadowRoot.querySelector('ha-card.shell')){
        if(!this._telemetryTimer)this._telemetryTimer=setTimeout(()=>{this._telemetryTimer=null;if(this.isConnected)this.hass=this._hass;},delay+5);
        return;
      }
      const structural=this._structuralSignature(refs,h);
      this._signature=sig;
      if(this._sameSignature(structural,this._structSignature)&&this._updateTelemetry()){this._lastRenderAt=performance.now();return;}
      this._structSignature=structural;this._render();
    }
  }
  getCardSize(){return 8;}
  static getStubConfig(){return {entity:''};}
  static getConfigElement(){return document.createElement('narwal-cloud-card-editor');}
  _el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=String(text);return e;}
  _buttonMap(){return this._hass?.states?.[this._config?.entity]?.attributes?.card_buttons||{};}
  _ref(key){return this._config?.[key]||(NARWAL_BUTTON_FIELDS.includes(key)?this._buttonMap()[key]:undefined);}
  _resetRef(part){
    const discovered=this._buttonMap().resets?.[part.entity];
    const attrs=this._hass?.states?.[part.entity]?.attributes;
    if(attrs?.local_filter_reset||attrs?.sensor_reminder)return discovered;
    return part.reset_entity||discovered;
  }
  _state(key){return this._hass?.states?.[this._ref(key)];}
  _buttonAvailable(s){return !!s&&s.state!=='unavailable';}
  _sensor(key){const s=this._state(key);return this._available(s)?s.state:null;}
  _number(v){return v===null||v===undefined||v===''||!Number.isFinite(Number(v))?null:Number(v);}
  _seconds(key){const s=this._state(key);if(!this._available(s))return null;const n=this._number(s.state);const unit=s.attributes.unit_of_measurement;return n===null?null:unit==='h'?n*3600:unit==='min'?n*60:unit==='s'?n:null;}
  _available(s){return !!s&&!['unavailable','unknown'].includes(s.state);}
  _button(text,cls,fn,disabled=false){const b=this._el('button',cls,text);b.type='button';b.disabled=disabled||this._busy;b.addEventListener('click',fn);return b;}
  _iconButton(icon,text,fn,disabled=false){const b=this._button('', 'action',fn,disabled);const i=this._el('ha-icon');i.setAttribute('icon',icon);b.append(i,this._el('span','',text));return b;}
  _mapTool(icon,label,fn,disabled){const b=this._button('','map-tool',fn,disabled);const i=this._el('ha-icon');i.setAttribute('icon',icon);b.append(i);b.title=label;b.setAttribute('aria-label',label);return b;}
  _clearMessage(){clearTimeout(this._messageTimer);this._messageTimer=null;this._message='';}
  _notice(text,timeout=0){this._clearMessage();this._message=text;if(timeout)this._messageTimer=setTimeout(()=>{this._clearMessage();this._render();},timeout);}
  disconnectedCallback(){if(this._messageTimer)this._clearMessage();clearTimeout(this._telemetryTimer);this._telemetryTimer=null;this._layerMotion?.cancel();this._layerMotion=null;this._prefsMotion?.animation?.cancel();this._prefsMotion=null;this._deferredHassRender=false;this._signature='';}
  _scrollSnapshot(){
    const found=new Set(), result=[];
    const add=e=>{if(e instanceof Element&&!found.has(e)){found.add(e);if(e.scrollTop||e.scrollLeft)result.push([e,e.scrollTop,e.scrollLeft]);}};
    let n=this;while(n){add(n);n=n.assignedSlot||n.parentNode||(n instanceof ShadowRoot?n.host:null);}
    add(document.scrollingElement);return result;
  }
  _restoreScroll(positions){for(const [e,top,left] of positions){if(!e.isConnected)continue;if(e.scrollTop!==top||e.scrollLeft!==left)e.scrollTo({top,left,behavior:'instant'});}}
  _flushDeferred(){if(!this._prefsMotion&&!this._layerMotion&&this._deferredHassRender){this._deferredHassRender=false;this._signature='';this.hass=this._hass;}}
  _toggleLayers(panel,header,body){
    const start=body.getBoundingClientRect().height;
    this._layerMotion?.cancel();this._layerMotion=null;
    const open=this._layerOpen=!this._layerOpen;
    panel.classList.toggle('is-open',open);header.setAttribute('aria-expanded',String(open));
    body.hidden=false;body.inert=true;body.style.height='';
    const target=open?body.getBoundingClientRect().height:0;
    const finish=()=>{body.style.height='';body.hidden=!open;body.inert=!open;this._layerMotion=null;this._flushDeferred();};
    if(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches||!body.animate||Math.abs(start-target)<1){finish();return;}
    const animation=body.animate([{height:`${start}px`,opacity:open?.45:1},{height:`${target}px`,opacity:open?1:.45}],{duration:260,easing:'cubic-bezier(.2,.75,.25,1)',fill:'both'});
    this._layerMotion=animation;animation.onfinish=()=>{if(this._layerMotion!==animation)return;animation.cancel();finish();};
  }
  _trialControls(clean,actions,a,id,mapId,rooms,names,block){
    const presets=[
      ['Vacuum then mop','mdi:swap-horizontal',3,1],
      ['Vacuum','mdi:broom',2,2],
      ['Mop','mdi:water-outline',2,1],
      ['Vacuum and mop','mdi:robot-vacuum-variant',3,1]
    ].filter(([mode])=>a.freo_z_ultra_trial_modes.includes(mode));
    if(!presets.length)return;
    if(a.freo_z_custom_rooms_supported===true && this._profile(a).name==='Freo Z Ultra'){
      this._zChoice(clean,!!this._customZ,on=>{
        if(on===!!this._customZ)return;
        this._customZ=on?this._zDefaults(rooms,this._trialMode,this._trialPrefs):null;
      });
      if(this._customZ){
        const {settings,summary}=this._zEditor(clean,rooms,names,this._customZ,true);
        const params={map_id:mapId,rooms,settings,experimental_confirmed:true};
        const smart=Object.values(settings).some(p=>p.smart);
        const confirmation=[smart?'Freo Mind · Community tested. The robot may adjust settings.':'Individual room controls · Community tested',...summary,'Stay nearby and stop if the room or mode is wrong. Start now?'].join('\n');
        actions.append(this._button('Start custom cleaning','start',()=>this._call('vacuum','send_command',id,{command:'freo_z_custom_rooms',params},confirmation),!!block||!rooms.length||rooms.length>16));
        return;
      }
    }
    const xUltra=this._profile(a).name==='Freo X Ultra';
    const selectedMode=this._trialMode??(xUltra?'Vacuum':'Vacuum then mop');
    const [mode,,defaultFan,defaultHumidity]=presets.find(([name])=>name===selectedMode)||presets[0];
    const tiles=this._el('div','mode-tiles');
    for(const [name,icon] of presets){
      const tile=this._button('','mode-tile'+(mode===name?' active':''),()=>{if(mode!==name){this._trialMode=name;this._trialPrefs={};}this._render();});
      const symbol=this._el('ha-icon');symbol.setAttribute('icon',icon);
      tile.append(this._el('strong','',name),symbol);
      tile.setAttribute('aria-pressed',String(name===mode));tiles.append(tile);
    }
    clean.append(tiles);
    const adjustable=a.freo_z_ultra_room_settings===true;
    const prefs=(this._trialPrefs ??= {});
    const fan=prefs.fan??defaultFan, humidity=prefs.humidity??defaultHumidity, passes=prefs.passes??1;
    const params={map_id:mapId,mode,experimental_confirmed:true};
    const summary=[];
    if(adjustable){
      params.rooms=rooms;params.passes=passes;
      if(mode!=='Mop'){
        params.fan=fan;
        clean.append(this._segments('Suction',this._options('fan'),fan,x=>prefs.fan=x));
        summary.push(narwalLabel(this._options('fan'),fan)+' suction');
      }
      if(mode!=='Vacuum'){
        params.humidity=humidity;
        clean.append(this._segments('Mopping Humidity',this._options('humidity'),humidity,x=>prefs.humidity=x));
        summary.push(narwalLabel(this._options('humidity'),humidity)+' mop');
      }
      clean.append(this._segments('Cleaning cycles',this._options('passes'),passes,x=>prefs.passes=x));
    }else{
      params.room_id=rooms[0];
      if(mode!=='Mop')summary.push(defaultFan===2?'Standard suction':'Turbo suction');
      if(mode!=='Vacuum')summary.push('Slightly dry mop');
    }
    const verifiedMode=!xUltra||['Vacuum','Vacuum and mop'].includes(mode);
    const preset=verifiedMode&&rooms.length===1&&passes===1&&fan===defaultFan&&humidity===defaultHumidity;
    const zUltra=this._profile(a).name==='Freo Z Ultra';
    const verifiedVacuum=zUltra&&mode==='Vacuum'&&(
      (rooms.length===2&&((fan===2&&passes===1)||(fan===3&&passes===2)))||
      (rooms.length===1&&((fan===4&&passes===1)||(fan===2&&passes===2))));
    const status=preset||verifiedVacuum?'Community tested':zUltra?'Custom settings':'Experimental';
    const settings=[status,mode,passes+'×',...summary].join(' · ');
    clean.append(this._el('small','plan-note',settings));
    const confirmation=names.join(' → ')+' — '+settings+'. The robot may start immediately. Stay nearby and stop it if the room or mode is wrong. Start now?';
    const label=rooms.length===1?'Start one room':'Start '+rooms.length+' rooms';
    actions.append(this._button(label,'start',()=>this._call('vacuum','send_command',id,{command:'freo_z_ultra_room_trial',params},confirmation),!!block));
  }
  _zChoice(parent,individual,change){
    parent.append(this._segments('Room settings',[[false,'Shared'],[true,'Individual · 3× & coverage']],individual,change));
    parent.append(this._el('small','plan-note',individual?
      'Fixed settings · Community tested. Choose Vacuum or Mop per room and test before scheduling.':
      'Choose Individual for up to 3 cycles and Standard or Intensive coverage.'));
  }
  _zDefaults(rooms,mode,prefs={}){
    const mop=mode==='Mop';
    return Object.fromEntries(rooms.map(r=>[r,{mode:mop?'Mop':'Vacuum',fan:prefs.fan??2,
      humidity:prefs.humidity??1,passes:prefs.passes??1,coverage:1}]));
  }
  _zEditor(clean,rooms,names,draft,manual=false){
    const specs=this._profile().custom_rooms;
    if(!rooms.length||rooms.length>16)clean.append(this._el('small','plan-warning','Select 1 to 16 rooms.'));

    const settings={}, summary=[];
    const coverage=specs?.coverage??[[1,'Standard'],[2,'Intensive']];
    rooms.forEach((rid,i)=>{
      const p=draft[rid]??={mode:'Vacuum',fan:2,humidity:2,passes:1,coverage:1};
      const level=p.mode==='Vacuum'?'fan':'humidity';
      p[level]??=2;
      const label=level==='fan'?'Suction':'Mopping Humidity';
      const title=(i+1)+'. '+names[i];
      clean.append(this._el('strong','',title));
      const modes=this._profile().freo_mind_modes;
      if((manual||this._profile().freo_mind_plans===true)&&Array.isArray(modes)&&modes.length){
        clean.append(this._segments('Control',[[false,'Fixed'],[true,'Freo Mind']],!!p.smart,on=>{
          if(on===!!p.smart)return;
          if(on)p.smartMode=p.mode;
          else{
            p.mode=p.smartMode??p.mode;
            if(!['Vacuum','Mop'].includes(p.mode))p.mode='Vacuum';
            p.passes??=1;p.coverage??=1;
          }
          p.smart=on;
        }));
        if(p.smart){
          const mode=p.smartMode??p.mode;
          clean.append(this._segments('Freo Mind mode',modes.map(m=>[m,m]),mode,x=>p.smartMode=x),
            this._el('small','plan-note','Freo Mind may adjust settings. Check the selected modes in the Narwal app.'));
          settings[rid]={mode,smart:true};
          summary.push([title,mode,'Freo Mind'].join(' · '));
          return;
        }
      }
      clean.append(this._segments('Mode',[['Vacuum','Vacuum'],['Mop','Mop']],p.mode,x=>p.mode=x),
        this._segments(label,this._options(level),p[level],x=>p[level]=x),
        this._segments('Cleaning cycles',specs?.passes??[[1,'1×'],[2,'2×'],[3,'3×']],p.passes,x=>p.passes=x),
        this._segments('Coverage',coverage,p.coverage,x=>p.coverage=x));
      settings[rid]={mode:p.mode,[level]:p[level],passes:p.passes,coverage:p.coverage};
      summary.push([title,p.mode,p.passes+'×',label+' '+narwalLabel(this._options(level),p[level]),narwalLabel(coverage,p.coverage)+' coverage'].join(' · '));
    });
    return {settings,summary};
  }
  async _call(domain,service,id,data={},confirmation=''){
    if(this._busy||!this._hass||!id)return;
    if(confirmation&&!window.confirm(confirmation))return;
    this._busy=true;this._notice('Sending…');this._render();
    try{await this._hass.callService(domain,service,{...data,entity_id:id});this._notice(data.command==='clear_paused_job'?'Paused job cleared. Robot is idle.':['save_plan','enable_plan','delete_plan'].includes(data.command)?'Cleaning plan updated.':'Request sent.',3500);return true;}
    catch(e){this._notice(`Request failed: ${e?.message||String(e)}`);return false;}
    finally{this._busy=false;this._render();}
  }
  _choose(id){if(this._zoneMode||this._busy||this._cleanLocked||['cleaning','paused','returning'].includes(this._state('entity')?.state)||this._state('entity')?.attributes?.active_job)return;const wasEmpty=!this._selected.size;if(this._selected.has(id))this._selected.delete(id);else {if(this._singleRoom)this._selected.clear();this._selected.add(id);}if(!this._selected.size)this._preferencesOpen=false;else if(wasEmpty)this._preferencesOpen=true;this._render();}
  _status(a,state,available){
    const fresh=available&&a.data_freshness!=='Cached'&&a.data_freshness!=='Unavailable';
    const raw=a.robot_activity||state; const station=a.station_activity||'';
    const activity=!fresh?'Status unavailable':state==='paused'||/^paused/i.test(raw)?'Paused':/drying|washing|emptying/i.test(station)?station:raw;
    const kind=!fresh?'idle':/^paused/i.test(activity)?'idle':/dry/i.test(activity)?'dry':/wash/i.test(activity)?'wash':/empty/i.test(activity)?'emptying':/return|parking|dock/i.test(activity)&&!/^docked$/i.test(activity)?'returning':state==='cleaning'?'cleaning':'idle';
    const box=this._el('div','activity '+kind); const orb=this._el('div','orb');
    const icon=this._el('ha-icon');icon.setAttribute('icon',({dry:'mdi:weather-windy',wash:'mdi:waves',emptying:'mdi:delete-outline',returning:'mdi:home-import-outline',cleaning:'mdi:robot-vacuum',idle:activity==='Paused'?'mdi:pause':'mdi:robot-vacuum'})[kind]);orb.append(icon);box.append(orb);
    const text=this._el('div','activity-copy');text.append(this._el('small','','CURRENT ACTIVITY'),this._el('strong','',activity));
    let progress=this._number(a.drying_progress)??this._number(this._sensor('drying_progress_entity'));
    let remaining=this._number(a.drying_remaining)??this._seconds('drying_remaining_entity');
    const total=this._number(a.drying_total)??this._seconds('drying_total_entity'), elapsed=this._number(a.drying_elapsed)??this._seconds('drying_elapsed_entity');
    if(total>0&&elapsed!==null&&elapsed>=0&&elapsed<=total){if(progress===null)progress=100*elapsed/total;if(remaining===null)remaining=total-elapsed;}
    if(kind==='dry'&&/mop/i.test(activity)){
      if(progress===0&&remaining===0&&!(total>0)){progress=null;remaining=null;}
      if(remaining===null)text.append(this._el('small','','Waiting for drying timer'));
      if(progress===null){const bar=this._el('div','progress indeterminate');bar.append(this._el('div'));text.append(bar);box.append(text);return box;}
      if(typeof remaining==='number'&&Number.isFinite(remaining)&&remaining>=0){const min=Math.ceil(remaining/60);text.append(this._el('small','',`${Math.floor(min/60)}h ${min%60}m remaining`));}
      if(typeof progress==='number'&&Number.isFinite(progress)&&progress>=0&&progress<=100){const bar=this._el('div','progress');const fill=this._el('div');fill.style.width=`${progress}%`;bar.append(fill);text.append(bar);box.append(text,this._el('strong','percent',`${Math.round(progress)}%`));return box;}
    } box.append(text);return box;
  }
  _segments(label,options,value,fn){const section=this._el('div','segment-section');section.append(this._el('small','',label));const row=this._el('div','segments');for(const [val,name] of options){const b=this._button(name,'segment'+(String(val)===String(value)?' active':''),()=>{fn(val);this._render();});b.setAttribute('aria-pressed',String(String(val)===String(value)));const key=({'Suction':'fan','Mopping Humidity':'humidity','Vacuum & Mop Cycle':'passes','Cleaning cycles':'passes','Coverage Precision':'precision'})[label];if(key){const ico=this._el('ha-icon');ico.setAttribute('icon',this._preferenceIcon(key,val));ico.setAttribute('aria-hidden','true');b.prepend(ico);b.classList.add('pref-segment');}row.append(b);}section.append(row);return section;}
  _svg(tag,attrs={},text){const e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));if(text!==undefined)e.textContent=String(text);return e;}
  _furniture(svg,object,xy,sw){
    if(!Array.isArray(object?.points)||object.points.length!==4)return;
    const pts=object.points.map(xy);if(!pts.every(Boolean))return;
    const [a,b,c,d]=pts;const ux=b[0]-a[0],uy=b[1]-a[1],vx=d[0]-a[0],vy=d[1]-a[1];
    const det=ux*vy-uy*vx;
    if(Math.abs(det)<.01||Math.hypot(c[0]-b[0]-vx,c[1]-b[1]-vy)>.1)return;
    const type=object.type_code; if(!Number.isSafeInteger(type))return;
    const [name,kind]=NARWAL_FURNITURE_TYPES[type]||['Unidentified furniture','generic'];
    // Robot map is Y-up; SVG is Y-down. Preserve the same four footprint corners,
    // but put the top of each original SVG on the matching native furniture edge.
    // Types 2, 14 and 28 were compared with the official app; related families
    // use the same convention provisionally. Other types keep the previous layout.
    let origin=a, right=b, down=d;
    if([1,2,3,13,14,15,16,30].includes(type)){
      // Headboard/backrest is on native negative X, not negative Y.
      [origin,right,down]=det<0?[a,d,b]:[d,a,c];
    }else if(type===28){
      // Toilet tank is on native positive X.
      [origin,right,down]=det<0?[c,b,d]:[b,c,a];
    }
    const g=this._svg('g',{class:'furniture-object',transform:`matrix(${(right[0]-origin[0])/100} ${(right[1]-origin[1])/100} ${(down[0]-origin[0])/100} ${(down[1]-origin[1])/100} ${origin[0]} ${origin[1]})`,'pointer-events':'none','data-type-code':type,'data-furniture-style':kind});
    g.append(this._svg('title',{},`${name} · Narwal type ${type}`));
    const rect=(x,y,w,h,fill='#f5f2ed',rx=5)=>g.append(this._svg('rect',{x,y,width:w,height:h,rx,fill,stroke:'#77766f','stroke-width':.75,'vector-effect':'non-scaling-stroke'}));
    const line=(x1,y1,x2,y2)=>g.append(this._svg('line',{x1,y1,x2,y2,stroke:'#77766f','stroke-width':.65,'vector-effect':'non-scaling-stroke'}));
    const ellipse=(cx,cy,rx,ry,fill='#f5f2ed')=>g.append(this._svg('ellipse',{cx,cy,rx,ry,fill,stroke:'#77766f','stroke-width':.75,'vector-effect':'non-scaling-stroke'}));
    const path=(d,fill='#e2dfd8')=>g.append(this._svg('path',{d,fill,stroke:'#77766f','stroke-width':.75,'stroke-linejoin':'round','vector-effect':'non-scaling-stroke'}));
    if(['sofa','sofa_l','sofa_u'].includes(kind)){
      rect(2,2,96,96,'#e2dfd8',7);rect(7,7,86,18,'#c8c4ba');rect(7,25,14,68,'#d2cec4');rect(79,25,14,68,'#d2cec4');
      rect(23,27,27,kind==='sofa_u'?65:52);rect(51,27,26,kind==='sofa_l'||kind==='sofa_u'?65:52);
    }else if(['bed','single_bed','crib'].includes(kind)){
      rect(3,3,94,94,'#e2dfd8');rect(8,8,84,12,'#c8c4ba');if(kind==='bed'){rect(12,23,35,22);rect(53,23,35,22);}else rect(22,23,56,22);rect(8,49,84,43,'#d5d1c7');if(kind==='crib')for(let y=28;y<95;y+=12){line(5,y,15,y);line(85,y,95,y);}
    }else if(kind==='table'||kind==='round_table'){
      for(const x of [25,75]){rect(x-11,2,22,23,'#d2cec4',3);rect(x-11,75,22,23,'#d2cec4',3);}if(kind==='table')rect(6,19,88,62);else ellipse(50,50,46,35);
    }else if(kind==='coffee_table')rect(4,4,92,92);else if(kind==='round_coffee'||kind==='round_generic')ellipse(50,50,47,47);
    else if(kind==='chair'){rect(6,6,88,88,'#e2dfd8');rect(10,10,80,19,'#c8c4ba');rect(18,34,64,51);}
    else if(kind==='stool'){ellipse(50,50,45,45,'#e2dfd8');ellipse(50,50,32,32);}
    else if(kind==='cabinet'||kind==='fridge'){rect(3,3,94,94,'#e2dfd8');rect(7,7,86,86);line(50,7,50,93);line(43,40,43,60);line(57,40,57,60);}
    else if(kind==='toilet'){rect(13,4,74,29,'#e2dfd8',5);ellipse(50,60,37,36);ellipse(50,60,26,25,'#dedbd4');rect(43,13,14,5,'#c8c4ba',2);}
    else if(kind==='sink'){rect(4,4,92,92);ellipse(50,56,34,30,'#dedbd4');ellipse(50,56,5,5,'#aaa79e');rect(44,8,12,17,'#c8c4ba',3);}
    else if(kind==='washer'){rect(3,3,94,94);ellipse(50,57,32,32,'#d5d1c7');rect(12,10,76,10,'#c8c4ba',2);}
    else if(kind==='stove'){rect(3,3,94,94);for(const x of [27,73])for(const y of [27,73])ellipse(x,y,17,17,'#c8c4ba');}
    else if(kind==='plant'){ellipse(50,50,42,42,'#d5d1c7');for(const [x,y] of [[30,30],[70,30],[30,70],[70,70],[50,50]])ellipse(x,y,19,19,'#a1b597');}
    else if(kind==='fan'){ellipse(50,50,45,45,'#e2dfd8');for(const [x,y] of [[50,25],[27,65],[73,65]])ellipse(x,y,13,20,'#c8c4ba');ellipse(50,50,9,9);}
    else if(kind==='bowls'){rect(3,12,94,76,'#e2dfd8');ellipse(27,50,20,32);ellipse(73,50,20,32);}
    else if(kind==='litter'){rect(3,3,94,94,'#e2dfd8');rect(12,12,76,76,'#d5d1c7');}
    else if(kind==='pet_house'){path('M3 38L50 3L97 38V97H3Z');rect(35,58,30,39,'#c8c4ba');}
    else if(kind==='piano'){rect(3,3,94,94,'#e2dfd8');rect(8,62,84,29);for(let x=16;x<90;x+=9)line(x,62,x,91);}
    else if(kind==='desk'){rect(3,3,94,94);rect(8,8,84,50,'#d5d1c7');rect(30,64,40,30,'#c8c4ba');}
    else if(kind==='scale'){rect(3,3,94,94);rect(35,12,30,16,'#c8c4ba',2);}
    else if(kind==='mirror'){rect(4,4,92,92,'#d5d1c7');rect(10,10,80,80,'#e1e9ec');line(15,70,70,15);}
    else if(kind==='appliance'){rect(3,3,94,94);for(let y=20;y<90;y+=12)line(15,y,85,y);}
    else{rect(3,3,94,94,'#e2dfd8');rect(8,8,84,84,'#f5f2ed',4);}
    svg.append(g);
  }
  _zoneRects(z=this._zone){return Array.isArray(z)?(Array.isArray(z[0])?z:[z]):[];}
  _setZoneRects(rects){this._zone=rects.length===0?null:rects.length===1?[...rects[0]]:rects.map(r=>[...r]);}
  _vector(ma,rooms,blocked,readonly=false,jobRooms=null,previewZone=null,historical=false,planSelection=null){
    const v=ma.vector_map,b=v?.view_box;if(v?.version!==1||!Array.isArray(b)||b.length!==4||!b.every(Number.isFinite)||b[2]<=0||b[3]<=0||b[2]>1500||b[3]>1500||!v.rooms)return null;
    const valid=d=>typeof d==='string'&&d.length<=140000&&/^[MLZ0-9 ]*$/.test(d);
    const paths=Object.values(v.rooms);if(paths.length>100||!paths.every(valid)||paths.reduce((n,p)=>n+p.length,0)>140000||!valid(v.unassigned||'')||!valid(v.obstacles||''))return null;
    const svg=this._svg('svg',{viewBox:b.join(' '),class:'vector-floor',role:'group','aria-label':'Interactive floor map'});const size=Math.min(b[2],b[3]),font=Math.max(2,size/27),sw=Math.max(.15,size/230),palette=['#b5def4','#d3c9f2','#d8cef2','#b7c7f4','#c7d9f6','#b9d8f4','#c9e5d4','#bac8f3','#d1eab4'];
    const draw=(d,attrs)=>this._svg('path',{d,'fill-rule':'evenodd',...attrs});
    if(v.unassigned)svg.append(draw(v.unassigned,{fill:'#dce0e9',stroke:'#acb4c5','stroke-width':sw*.6}));
    const selectedRooms=planSelection?.selected??jobRooms??(readonly?new Set():this._selected);const any=selectedRooms.size>0;const live=planSelection?null:ma.display_overlay;const zoneEditing=!planSelection&&this._zoneMode;const choose=planSelection?planSelection.choose:id=>this._choose(id);
    for(const [id,name] of rooms){const d=v.rooms[id];if(!d)continue;const selected=selectedRooms.has(id),restricted=blocked.has(id),active=!planSelection&&jobRooms!==null&&!this._state('entity')?.attributes?.active_job?.zones?.length&&String(live?.room??this._state('entity')?.attributes?.current_job_room??'')===id;const p=draw(d,{fill:restricted?'#f1c7c7':palette[(Number(id)-1)%palette.length],stroke:active?'#7651d6':selected?'#394d9d':'#6e7da0','stroke-width':active?sw*2.5:selected?sw*2:sw,opacity:any&&!selected&&!restricted&&!active?.42:1,class:'room-shape',tabindex:readonly||restricted||this._busy||zoneEditing?-1:0,role:readonly||zoneEditing?'img':'button','aria-label':restricted?`${name} (restricted)`:String(name),'aria-pressed':selected,'aria-disabled':readonly||restricted||this._busy||zoneEditing});p.append(this._svg('title',{},name+(restricted?' (restricted)':'')));if(!readonly&&!restricted&&!this._busy&&!zoneEditing){p.addEventListener('click',()=>choose(id));p.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();choose(id);}});}svg.append(p);}
    if(v.obstacles)svg.append(draw(v.obstacles,{fill:'#465d83',opacity:.10,'pointer-events':'none'}));
    const xy=p=>Array.isArray(p)&&p.length===2&&p.every(x=>typeof x==='number'&&Number.isFinite(x)&&x>=0&&x<=1)?[b[0]+p[0]*b[2],b[1]+p[1]*b[3]]:null;
    const drawOverlay=(points,attrs,title)=>{if(!Array.isArray(points)||points.length<3||points.length>5000)return;const pts=points.map(xy);if(!pts.every(Boolean))return;const poly=this._svg('polygon',{points:pts.map(p=>p.join(',')).join(' '),'pointer-events':'none',...attrs});poly.append(this._svg('title',{},title));svg.append(poly);};
    if(this._layers.carpets)for(const pts of (Array.isArray(v.carpets)?v.carpets:[]).slice(0,40))drawOverlay(pts,{fill:'#747a92','fill-opacity':.18,stroke:'#666e88','stroke-width':sw*.7,'stroke-dasharray':`${sw} ${sw}`} ,'Detected carpet');
    if(this._layers.vision)for(const o of (Array.isArray(v.vision_objects)?v.vision_objects:[]).slice(0,100))this._furniture(svg,o,xy,sw);
    if(this._layers.restrictions)for(const region of (Array.isArray(v.regions)?v.regions:[]).slice(0,100)){if(!Array.isArray(region))continue;const pts=region.slice(0,500).map(xy);if(pts.length>=3&&pts.every(Boolean))svg.append(this._svg('polygon',{points:pts.map(p=>p.join(',')).join(' '),fill:'#ed7777','fill-opacity':.23,stroke:'#c45b65','stroke-width':sw*.8,'stroke-dasharray':`${sw*2} ${sw*2}`,'pointer-events':'none'}));}
    if(this._layers.restrictions)for(const region of (Array.isArray(v.no_carpet)?v.no_carpet:[]).slice(0,100)){if(!Array.isArray(region))continue;const pts=region.slice(0,500).map(xy);if(pts.length>=3&&pts.every(Boolean)){const poly=this._svg('polygon',{points:pts.map(p=>p.join(',')).join(' '),fill:'#79b7db','fill-opacity':.15,stroke:'#4d95bf','stroke-width':sw*.8,'stroke-dasharray':`${sw*2} ${sw*2}`,'pointer-events':'none'});poly.append(this._svg('title',{},'No-carpet area (not detected carpet)'));svg.append(poly);}}
    if(this._layers.restrictions)for(const wall of (Array.isArray(v.walls)?v.walls:[]).slice(0,100)){if(!Array.isArray(wall)||wall.length!==2)continue;const [a,z]=wall.map(xy);if(a&&z)svg.append(this._svg('line',{x1:a[0],y1:a[1],x2:z[0],y2:z[1],stroke:'#c43d58','stroke-width':sw*2,'stroke-linecap':'round','pointer-events':'none'}));}
    if(!planSelection)this._drawTrail(svg,ma,xy,readonly&&jobRooms===null&&!historical,historical);
    if(planSelection||this._layers.names)for(const [id,name] of rooms){if(!v.rooms[id])continue;const pos=xy(ma.room_centers?.[id]);if(!pos)continue;const selected=selectedRooms.has(id);const text=(selected&&(!readonly||this._state('entity')?.attributes?.active_job)?`${[...selectedRooms].indexOf(id)+1}. `:'')+String(name);const words=text.split(/\s+/);const lines=[];let line='';for(const word of words){if(line&&line.length+word.length>15){lines.push(line);line=word;}else line+=(line?' ':'')+word;}if(line)lines.push(line);const label=this._svg('text',{x:pos[0],y:pos[1]-(lines.length-1)*font*.57,'text-anchor':'middle','dominant-baseline':'middle','font-size':font,'font-weight':selected?700:600,fill:selected?'#23366d':'#37496b',stroke:'#ffffff','stroke-opacity':.78,'stroke-width':font*.12,'paint-order':'stroke','pointer-events':'none'});lines.slice(0,3).forEach((l,i)=>label.append(this._svg('tspan',{x:pos[0],dy:i?font*1.15:0},l)));svg.append(label);}
    const dock=xy(ma.dock_position),robot=xy(live?.position??ma.robot_position),r=size/43;
    if(!planSelection&&this._layers.positions&&dock)svg.append(this._svg('rect',{x:dock[0]-r,y:dock[1]-r*.8,width:r*2,height:r*1.6,rx:r*.3,fill:'#3a4e77',stroke:'white','stroke-width':sw,'pointer-events':'none'}));
    if(!planSelection&&this._layers.positions&&robot)svg.append(this._svg('circle',{class:'live-robot-marker',cx:robot[0],cy:robot[1],r:r*.85,fill:'white',stroke:'#626fe8','stroke-width':sw*1.7,'pointer-events':'none'}));
    const grid=v.zone_grid;
    if(Array.isArray(grid)&&grid.length===5&&grid.every(Number.isSafeInteger)){
      const [left,bottom,w,h]=grid;
      const toSvg=(x,y)=>[x-left+.5,h-(y-bottom)-.5];
      const shape=(r)=>{const [x0,y0,x1,y1]=r;const a=toSvg(x0,y1),z=toSvg(x1,y0);return {x:a[0],y:a[1],width:z[0]-a[0],height:z[1]-a[1]};};
      const job=this._state('entity')?.attributes?.active_job;
      const active=readonly&&jobRooms!==null&&Number(job?.map_id)===Number(ma.map_id)&&Array.isArray(job?.zones)?job.zones:[];
      const rects=readonly?(previewZone?this._zoneRects(previewZone):active):(zoneEditing?this._zoneRects():[]);
      for(const [i,r] of rects.slice(0,20).entries()){
        if(!Array.isArray(r)||r.length!==4||!r.every(Number.isSafeInteger)||r[0]<left||r[2]>=left+w||r[1]<bottom||r[3]>=bottom+h||r[2]<=r[0]||r[3]<=r[1])continue;
        const a=shape(r);svg.append(this._svg('rect',{...a,class:'zone-outline',fill:'#7651d6','fill-opacity':.20,stroke:'#7651d6','stroke-width':sw*2,'stroke-dasharray':`${sw*3} ${sw*2}`,'pointer-events':readonly?'none':'all','data-zone-action':'move','data-zone-index':i,style:readonly?'':'cursor:move'}));
        if(!readonly&&zoneEditing&&!this._busy){for(const [corner,x,y] of [['nw',a.x,a.y],['ne',a.x+a.width,a.y],['sw',a.x,a.y+a.height],['se',a.x+a.width,a.y+a.height]]){const radius=Math.max(1.6,size/75);svg.append(this._svg('circle',{cx:x,cy:y,r:radius,class:'zone-handle',fill:'white',stroke:'#7651d6','stroke-width':sw*2,'data-zone-action':corner,'data-zone-index':i,style:`cursor:${corner}-resize`,'aria-label':`Resize ${corner} corner`}));}}
        svg.append(this._svg('text',{x:a.x+a.width/2,y:a.y+a.height/2,'text-anchor':'middle','dominant-baseline':'middle','font-size':font,'font-weight':700,fill:'#4d318d',stroke:'white','stroke-width':font*.12,'paint-order':'stroke','pointer-events':'none'},String(i+1)));
      }
      if(!readonly&&zoneEditing&&!this._busy){
        svg.style.touchAction='none';svg.style.cursor='crosshair';
        let start=null,ghost=null,original=null,action='draw',index=-1;
        const getPoint=e=>{try{const p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;const q=p.matrixTransform(svg.getScreenCTM().inverse());const x=left+Math.round(q.x-.5),y=bottom+h-1-Math.round(q.y-.5);return x>=left&&x<left+w&&y>=bottom&&y<bottom+h?[x,y]:null;}catch{return null;}};
        const bounds=(a,z)=>[Math.min(a[0],z[0]),Math.min(a[1],z[1]),Math.max(a[0],z[0]),Math.max(a[1],z[1])];
        const candidate=p=>{if(action==='draw'||!original)return bounds(start,p);const [x0,y0,x1,y1]=original;const dx=p[0]-start[0],dy=p[1]-start[1];if(action==='move')return [x0+dx,y0+dy,x1+dx,y1+dy];return [action.endsWith('w')?x0+dx:x0,action.startsWith('s')?y0+dy:y0,action.endsWith('e')?x1+dx:x1,action.startsWith('n')?y1+dy:y1];};
        const validRect=r=>r[0]>=left&&r[2]<left+w&&r[1]>=bottom&&r[3]+1<bottom+h&&r[2]-r[0]>=10&&r[3]-r[1]>=10&&r[2]-r[0]<=150&&r[3]-r[1]<=150&&!this._zoneRects().some((q,j)=>j!==index&&r[0]<=q[2]&&q[0]<=r[2]&&r[1]<=q[3]+1&&q[1]<=r[3]+1);
        svg.addEventListener('pointerdown',e=>{if(e.button!==0||!e.isPrimary||this._cleanLocked)return;const p=getPoint(e);if(!p)return;e.preventDefault();start=p;const existing=this._zoneRects();const idx=e.target.getAttribute('data-zone-index');index=idx===null?-1:Number(idx);original=index>=0&&existing[index]?[...existing[index]]:null;action=original?(e.target.getAttribute('data-zone-action')||'draw'):'draw';if(action==='draw'&&existing.length>=2){start=null;this._notice('Two-zone limit. Remove a zone before drawing another.');this._render();return;}this._zoneDragging=true;svg.setPointerCapture(e.pointerId);ghost=this._svg('rect',{...shape(candidate(p)),fill:'#7651d6','fill-opacity':.25,stroke:'#7651d6','stroke-width':sw*2,'pointer-events':'none'});svg.append(ghost);});
        svg.addEventListener('pointermove',e=>{if(!start||!e.isPrimary)return;const p=getPoint(e);if(p){const r=candidate(p);if(r[2]>=r[0]&&r[3]>=r[1])for(const [k,val] of Object.entries(shape(r)))ghost.setAttribute(k,val);ghost.setAttribute('stroke',validRect(r)?'#7651d6':'#c43b42');}});
        const finish=(e,cancel=false)=>{if(!start)return;const p=cancel?null:getPoint(e);if(p){const r=candidate(p);if(validRect(r)){const next=this._zoneRects().map(q=>[...q]);if(index>=0)next[index]=r;else next.push(r);this._setZoneRects(next);this._preferencesOpen=true;}else{this._notice('Keep zones separate and inside the map, between 10 and 150 grid cells on each side.');}}start=null;ghost?.remove();this._zoneDragging=false;this._signature='';this._render();this._flushDeferred();};
        svg.addEventListener('pointerup',e=>finish(e));svg.addEventListener('pointercancel',e=>finish(e,true));svg.addEventListener('lostpointercapture',e=>finish(e,true));
      }
    }
    return svg;
  }
  _drawTrail(svg,ma,xy,readonly=false,historical=false){
    const live=ma.display_overlay,v=ma.vector_map;
    const trail=Array.isArray(live?.trail)&&live.trail.length?live.trail:v.trail;
    if((historical||this._layers.trail)&&!readonly){
      const points=(Array.isArray(trail)?trail:[]).slice(live?.trajectory_source==='native'?-12000:-600);let previous=null,d='';const maxGap=12;
      for(const point of points){const q=xy(point);if(!q){previous=null;continue;}if(previous&&Math.hypot(q[0]-previous[0],q[1]-previous[1])<=maxGap){d+=`M${previous.map(x=>x.toFixed(3)).join(' ')}L${q.map(x=>x.toFixed(3)).join(' ')} `;}previous=q;}
      if(d){const attrs={d,fill:'none','stroke-linecap':'round','stroke-linejoin':'round','vector-effect':'non-scaling-stroke','pointer-events':'none'};svg.append(this._svg('path',{...attrs,class:'trail-shadow',stroke:'#6678a5','stroke-opacity':.52,'stroke-width':2.8}),this._svg('path',{...attrs,class:'trail-line',stroke:'#ffffff','stroke-opacity':.94,'stroke-width':1.35}));}
    }
  }
  _updateVectorOverlay(svg,ma){
    const b=ma.vector_map.view_box;if(!Array.isArray(b)||b.length!==4)return;
    const signature=JSON.stringify([ma.display_overlay,ma.robot_position]);
    if(svg.dataset.overlaySignature===signature)return;
    svg.dataset.overlaySignature=signature;
    const xy=p=>Array.isArray(p)&&p.length===2&&p.every(x=>typeof x==='number'&&Number.isFinite(x)&&x>=0&&x<=1)?[b[0]+p[0]*b[2],b[1]+p[1]*b[3]]:null;
    const next=this._svg('g');this._drawTrail(next,ma,xy);
    const old=[...svg.querySelectorAll('.trail-shadow,.trail-line')];
    // Trails sit above the furniture/restrictions but below room labels/markers.
    const labelOrMarker=[...svg.children].find(e=>e.tagName==='text'||e.tagName==='rect'||e.classList.contains('live-robot-marker'));
    for(const node of [...next.children])svg.insertBefore(node,old[0]||labelOrMarker||null);
    for(const node of old)node.remove();
    const robot=xy(ma.display_overlay?.position??ma.robot_position),size=Math.min(b[2],b[3]),r=size/43,sw=Math.max(.15,size/230);
    let marker=svg.querySelector('.live-robot-marker');
    if(this._layers.positions&&robot){if(!marker){marker=this._svg('circle',{class:'live-robot-marker',r:r*.85,fill:'white',stroke:'#626fe8','stroke-width':sw*1.7,'pointer-events':'none'});svg.append(marker);}marker.setAttribute('cx',robot[0]);marker.setAttribute('cy',robot[1]);}else marker?.remove();
  }
  _calendarDay(value){try{const d=new Date(value);if(!Number.isFinite(d.getTime()))return null;const parts=new Intl.DateTimeFormat('en-US',{timeZone:this._hass?.config?.time_zone||undefined,year:'numeric',month:'numeric',day:'numeric'}).formatToParts(d);const get=k=>Number(parts.find(x=>x.type===k)?.value);return new Date(Date.UTC(get('year'),get('month')-1,get('day')));}catch{return null;}}
  _historyRows(h){const attrs=h.attributes||{};const data=Array.isArray(attrs.chart_sessions)?attrs.chart_sessions.map(r=>({ended_at:r[0],started_at:r[1],area_m2:r[2],elapsed_seconds:r[3],partial:r[4]})):Array.isArray(attrs.recent_sessions)?attrs.recent_sessions:[];return data.filter(r=>r&&this._calendarDay(r.ended_at)).sort((a,b)=>new Date(a.ended_at)-new Date(b.ended_at));}
  _historyDay(r){return r.day?new Date(`${r.day}T00:00:00Z`):this._calendarDay(r.ended_at);}
  _historyPeriod(rows){const today=this._calendarDay(Date.now())||new Date();const p=this._historyRange||'week', offset=this._historyOffset||0;const day=86400000;let start,end,bins=[];const format=(d,opts)=>d.toLocaleDateString(undefined,{...opts,timeZone:'UTC'});
    if(p==='week'){start=new Date(today.getTime()-((today.getUTCDay()+6)%7)*day+offset*7*day);end=new Date(start.getTime()+7*day);for(let i=0;i<7;i++){const d=new Date(start.getTime()+i*day);bins.push({start:d,end:new Date(d.getTime()+day),label:format(d,{weekday:'short'})});}}
    else if(p==='month'){start=new Date(Date.UTC(today.getUTCFullYear(),today.getUTCMonth()+offset,1));end=new Date(Date.UTC(start.getUTCFullYear(),start.getUTCMonth()+1,1));for(let t=start.getTime(),i=1;t<end.getTime();t+=day,i++)bins.push({start:new Date(t),end:new Date(t+day),label:String(i)});}
    else{start=new Date(Date.UTC(today.getUTCFullYear()+offset,0,1));end=new Date(Date.UTC(start.getUTCFullYear()+1,0,1));for(let i=0;i<12;i++){const d=new Date(Date.UTC(start.getUTCFullYear(),i,1));bins.push({start:d,end:new Date(Date.UTC(start.getUTCFullYear(),i+1,1)),label:format(d,{month:'short'})});}}
    const inRange=rows.filter(r=>{const d=this._historyDay(r);return d>=start&&d<end;});for(const b of bins){const rr=inRange.filter(r=>{const d=this._historyDay(r);return d>=b.start&&d<b.end;});Object.assign(b,this._historyTotals(rr));}const title=p==='week'?`${format(start,{month:'short',day:'numeric'})} – ${format(new Date(end.getTime()-day),{month:'short',day:'numeric',year:'numeric'})}`:format(start,p==='month'?{month:'long',year:'numeric'}:{year:'numeric'});return {bins,rows:inRange,title,start,end,...this._historyTotals(inRange)};
  }
  _historyTotals(rows){const sum=k=>{const valid=rows.map(r=>this._number(r[k])).filter(n=>n!==null&&n>=0);return {value:valid.reduce((a,b)=>a+b,0),count:valid.length};};return {area:sum('area_m2'),duration:sum('elapsed_seconds'),count:rows.reduce((n,r)=>n+(r.count??1),0),partial:rows.filter(r=>r.partial).length};}
  _accordion(key,title,summary,content){
    const open=this._expandedSections.has(key), panel=this._el('section','compact-accordion'+(open?' is-open':''));
    const button=this._el('button','accordion-heading');button.type='button';button.dataset.accordionKey=key;
    const body=this._el('div','accordion-body'), clip=this._el('div','accordion-clip'), inner=this._el('div','accordion-inner');
    const bodyId='narwal-section-'+key;body.id=bodyId;button.setAttribute('aria-controls',bodyId);
    const copy=this._el('div','accordion-copy');copy.append(this._el('strong','',title));
    const count=this._el('small','accordion-summary',summary);const chevron=this._el('ha-icon','accordion-chevron');chevron.setAttribute('icon','mdi:chevron-down');chevron.setAttribute('aria-hidden','true');
    button.append(copy,count,chevron);button.setAttribute('aria-expanded',String(open));
    body.inert=!open;body.setAttribute('aria-hidden',String(!open));inner.append(...content.childNodes);clip.append(inner);body.append(clip);panel.append(button,body);
    button.addEventListener('click',()=>{
      const next=!this._expandedSections.has(key);if(next)this._expandedSections.add(key);else this._expandedSections.delete(key);
      panel.classList.toggle('is-open',next);button.setAttribute('aria-expanded',String(next));body.inert=!next;body.setAttribute('aria-hidden',String(!next));
    });return panel;
  }
  _history(){const panel=this._el('div','panel history-panel');panel.append(this._el('h2','','Cleaning history'));const h=this._state('history_entity');if(!this._available(h)){panel.append(this._el('div','empty','Enable local history and configure history_entity to display records.'));return panel;}
    const attrs=h.attributes||{}, native=!!(attrs.native_records_at||attrs.native_stats_at), records=attrs.native_records_at&&Array.isArray(attrs.native_records)?attrs.native_records:[], daily=Array.isArray(attrs.native_daily), rows=native?(daily?attrs.native_daily.map(r=>({day:r[0],area_m2:r[1],elapsed_seconds:r[2],count:r[3]})):records):this._historyRows(h), imperial=this._config.history_area_unit==='ft2'||(this._config.history_area_unit!=='m2'&&this._hass?.config?.unit_system?.length==='mi'),factor=imperial?10.7639104167:1,unit=imperial?'ft²':'m²';const num=n=>new Intl.NumberFormat(undefined,{maximumFractionDigits:1}).format(n);const area=t=>t.count?`${num(t.value*factor)} ${unit}`:'—';const duration=t=>t.count?`${num(t.value/3600)} h`:'—';
    panel.append(this._el('small','',native?'Narwal Cloud · native history':'Locally observed sessions · cloud history not yet available'));if(native){const updates=[attrs.native_records_at&&`Records: ${new Date(attrs.native_records_at).toLocaleString()}`,attrs.native_stats_at&&`Statistics: ${new Date(attrs.native_stats_at).toLocaleString()}`].filter(Boolean);panel.append(this._el('small','history-note',updates.join(' · ')));}if(attrs.native_records_error||attrs.native_stats_error)panel.append(this._el('small','history-note','Cloud history sync incomplete. Last successful data retained where available.'));const totals=this._historyTotals(rows);if(native&&attrs.native_totals){const t=attrs.native_totals;totals.area={value:t.area_m2,count:t.area_m2==null?0:1};totals.duration={value:t.duration_seconds,count:t.duration_seconds==null?0:1};totals.count=t.count??'—';}const overview=this._el('div','history-box');overview.append(this._el('small','',native?(attrs.native_totals?'CLOUD STATISTICS':'RETAINED CLOUD RECORDS'):'RETAINED HISTORY'));const stat=(a,d,c)=>{const g=this._el('div','history-stats');for(const [v,l] of [[a,'Area cleaned'],[d,'Cleaning time'],[c,'Sessions']]){const x=this._el('div');x.append(this._el('strong','',v),this._el('small','',l));g.append(x);}return g;};overview.append(stat(area(totals.area),duration(totals.duration),totals.count));panel.append(overview);
    const extras=[];if(attrs.room_pass_history&&Object.keys(attrs.room_pass_history).length){const box=this._el('div');box.append(this._el('small','history-note','Last observed full pass sequence ended; successful cleaning is not independently confirmed.'));for(const r of Object.values(attrs.room_pass_history)){const line=this._el('div','record');line.append(this._el('strong','',r.name),this._el('small','',r.at?new Date(r.at).toLocaleString():'Not observed yet'));box.append(line);}extras.push(this._accordion('room-activity','Room cleaning activity',`${Object.keys(attrs.room_pass_history).length} rooms`,box));}
    const archives=Array.isArray(attrs.observed_maps)?attrs.observed_maps:[];if(attrs.observed_maps_enabled){const section=this._el('div');section.append(this._el('small','history-note','Locally captured robot paths, not verified cleaned-area coverage. Up to three recent sessions.'));if(!archives.length)section.append(this._el('small','','Maps appear after an observed cleaning session with a verified native trajectory.'));else{const select=this._el('select','floor-selector');select.setAttribute('aria-label','Recent cleaning map');for(const [i,r] of archives.entries()){const option=this._el('option','',new Date(r.ended_at).toLocaleString());option.value=String(i);select.append(option);}const i=archives.findIndex(r=>r.ended_at===this._historyMapKey);const chosen=archives[i<0?archives.length-1:i];select.value=String(i<0?archives.length-1:i);select.addEventListener('change',()=>{this._historyMapKey=archives[Number(select.value)]?.ended_at;this._render();});section.append(select);const m=chosen.map;const svg=m&&this._vector(m,Object.entries(m.rooms||{}),new Set((m.excluded_room_ids||[]).map(String)),true,null,null,true);if(svg){svg.setAttribute('aria-label','Historical robot path');const frame=this._el('div','map');frame.append(svg);section.append(frame);}section.append(this._el('small','history-note',`${m?.map_name||'Saved floor'} · ${chosen.partial||m?.truncated?'Partial capture · ':''}Completion not verified`));}extras.push(this._accordion('recent-maps','Recent cleaning maps',`${archives.length} saved`,section));}else if(attrs.observed_maps_enabled===false){extras.push(this._el('small','history-note','Enable the integration’s local map cache to retain recent cleaning maps.'));}
    const detailRows=native?records:this._historyRows(h);if(detailRows.length){const last=detailRows.at(-1), latest=this._el('div');latest.append(this._el('small','history-date',new Date(last.ended_at).toLocaleString()));const a=this._historyTotals([last]);latest.append(stat(area(a.area),duration(a.duration),'1'),this._el('small','',native?this._nativeRecordNote(last):last.partial?'Partial record · completion not verified':'Completion not verified'));extras.unshift(this._accordion('latest-record',native?'Latest cloud record':'Last observed session',new Date(last.ended_at).toLocaleDateString(),latest));}
    const period=this._historyPeriod(rows), box=this._el('div','history-box');box.append(this._segments('Period',[['week','Week'],['month','Month'],['year','Year']],this._historyRange||'week',x=>{this._historyRange=x;this._historyOffset=0;}));const nav=this._el('div','history-nav');nav.append(this._button('‹','history-arrow',()=>{this._historyOffset=(this._historyOffset||0)-1;this._render();}),this._el('strong','',period.title),this._button('›','history-arrow',()=>{this._historyOffset=(this._historyOffset||0)+1;this._render();},(this._historyOffset||0)>=0));box.append(nav,stat(area(period.area),duration(period.duration),period.count));
    const legend=this._el('div','chart-legend');for(const [c,t] of [['area',`Area (${unit})`],['duration','Duration (h)']]){const x=this._el('span');x.append(this._el('i',c),this._el('span','',t));legend.append(x);}box.append(legend);
    const maxA=Math.max(1,...period.bins.map(b=>b.area.value*factor)),maxD=Math.max(1,...period.bins.map(b=>b.duration.value/3600));const svg=this._svg('svg',{viewBox:'0 0 360 168',class:'history-chart',role:'img','aria-label':'Area and duration grouped bar chart; separate scales'});const top=21,height=120,left=28,right=332,step=(right-left)/period.bins.length,bw=Math.min(11,step*.35);for(let i=0;i<=4;i++){const y=top+height*i/4;svg.append(this._svg('line',{x1:left,y1:y,x2:right,y2:y,stroke:'currentColor',opacity:.13,'stroke-dasharray':'3 3'}));}svg.append(this._svg('text',{x:left,y:12,'font-size':10,fill:'currentColor'},`${num(maxA)} ${unit}`),this._svg('text',{x:right,y:12,'font-size':10,fill:'currentColor','text-anchor':'end'},`${num(maxD)} h`));period.bins.forEach((b,i)=>{const x=left+step*(i+.5);for(const [n,t,max,f,color,dx] of [['Area',b.area,maxA,factor,'#626fe8',-bw-1],['Duration',b.duration,maxD,1/3600,'#66cdb6',1]]){if(!t.count)continue;const value=t.value*f, bh=value/max*height;const bar=this._svg('rect',{x:x+dx,y:top+height-bh,width:bw,height:bh,rx:Math.min(3,bw/2),fill:color});bar.append(this._svg('title',{},`${b.label}: ${n} ${num(value)} ${n==='Area'?unit:'h'}; ${b.count} session(s)`));svg.append(bar);}if(period.bins.length<=12||i%5===0||i===period.bins.length-1)svg.append(this._svg('text',{x,y:157,'text-anchor':'middle','font-size':9,fill:'currentColor',opacity:.72},b.label));});box.append(svg,this._el('small','',period.count?(native?`${daily?'Cloud daily summaries':'Retained cloud records'} · separate axes for area and time.`:`${period.partial} partial record(s). Area and duration use separate axes; missing observations are not zero.`):'No data returned for this period.'));panel.append(box);
    panel.append(...extras);const recordBox=this._el('div');const periodRecords=detailRows.filter(r=>{const d=this._historyDay(r);return d>=period.start&&d<period.end;});const recordWindow=this._el('div','history-record-window');recordWindow.dataset.period=`${period.start.toISOString()}:${period.end.toISOString()}`;recordWindow.setAttribute('role','region');recordWindow.setAttribute('aria-label','Scrollable task records');recordWindow.tabIndex=periodRecords.length>2?0:-1;for(const r of [...periodRecords].reverse()){const item=this._el('div','record');const t=this._historyTotals([r]);item.append(this._el('strong','',new Date(r.ended_at).toLocaleString()),this._el('small','',`${area(t.area)} · ${duration(t.duration)}${r.partial?' · Partial':''}`),this._el('small','',native?this._nativeRecordNote(r):'Completion not verified'));if(native&&r.rooms?.length)item.append(this._el('small','','Assigned rooms: '+r.rooms.join(' → ')));recordWindow.append(item);}if(periodRecords.length){recordBox.append(recordWindow);if(periodRecords.length>2)recordBox.append(this._el('small','history-scroll-hint',`${periodRecords.length} records · Scroll to view more`));}else recordBox.append(this._el('small','history-date','No detailed records available'));panel.append(this._accordion('task-records','Task records',`${periodRecords.length} records`,recordBox),this._el('small','history-note',native?`Charts use ${daily?'Narwal daily summaries (cloud calendar dates)':'retained detailed records (Home Assistant end dates)'}. ${records.length} detailed records cached; older detail may not be available. Cloud and local history are not added together.`:`Charts cover ${rows.length} retained records${Array.isArray(h.attributes.chart_sessions)?' (up to 100)':' (last 10; update integration for all retained records)'}. Calendar buckets use the Home Assistant time zone and session end date. Older or missed sessions are not included.`));return panel;}
  _nativeRecordNote(r){const mins=r.wall_seconds==null?null:Math.round(r.wall_seconds/60);return [mins==null?null:`Total elapsed ${mins} min`,r.error_code==null?null:`Error code ${r.error_code}`,r.record_status==null?null:`Record status ${r.record_status} (completion mapping unverified)`].filter(Boolean).join(" · ")||"Completion not verified";}
  _partImage(x,attrs) {
    const url=attrs.part_image_url;
    if(typeof url==='string' && url.length<=1024 && !url.includes('..') &&
       /^https:\/\/[a-z0-9.-]+\.(narwal|narwaltech)\.com\/[a-z0-9_./-]+\.(png|jpe?g|webp|avif)$/i.test(url)){
      const frame=this._el('span','part-image');
      const img=this._el('img','cloud-part');
      img.alt='';
      img.referrerPolicy='no-referrer';
      img.crossOrigin='anonymous';
      img.onerror=()=>frame.replaceWith(this._bundledPartImage(x,attrs));
      img.src=url;
      frame.append(img);
      return frame;
    }
    return this._bundledPartImage(x,attrs);
  }
  _bundledPartImage(x,attrs) {
    const icon=this._el('ha-icon');
    icon.setAttribute('icon',narwalPartIcon(x.name||attrs.friendly_name||x.entity,attrs.component_code,x.icon,attrs.part_icon));
    const name=[x.name,attrs.friendly_name,attrs.component_code].join(' ').toLowerCase().replace(/[^a-z0-9]+/g,' ');
    // Centers in the supplied 699 x 1556 reference sheets. Clip a 140 x 110 window.
    const match=[
      [/station (?:replaceable )?(?:cleaning )?filter/,'a',320],
      [/station (?:dust )?bag/,'a',524],
      [/dust ?bin filter/,'a',720],
      [/crawler mop/,'a',920],
      [/detergent/,'a',1120],
      [/brush cover/,'b',949],
      [/side brush/,'b',1141],
      [/floating brush|roller brush|main brush/,'b',754],
      [/\bsensors\b/,'b',1352],
    ].find(([pattern])=>pattern.test(name));
    if(!match)return icon;
    const [,sheet,y]=match;
    const frame=this._el('span','part-image');
    const img=this._el('img');
    img.alt='';
    img.style.top=(-(y-55)*0.4)+'px';
    img.onerror=()=>frame.replaceWith(icon);
    img.src='/narwal-cloud/parts-'+sheet+'.jpg';
    frame.append(img);
    return frame;
  }
  _maintenance(){
    const panel=this._el('div','panel');
    panel.append(this._el('h2','','Parts and consumables'));
    const a=this._state('entity')?.attributes||{};
    const z=this._profile(a).name==='Freo Z Ultra';
    const shown=new Set();
    for(const x of this._config.maintenance||[]){
      const state=this._hass.states[x.entity], attrs=state?.attributes||{};
      const name=(attrs.component_name||x.name||'').toLowerCase().trim();
      shown.add(name);
      const v=this._available(state)?this._number(attrs.remaining_percent??state.state):null;
      const row=this._el('div','part'), body=this._el('div','part-body');
      row.append(this._partImage(x,attrs));
      body.append(this._el('strong','',x.name||attrs.friendly_name||x.entity));
      if(v===null){
        body.append(this._el('small','','Unavailable'));
      }else{
        const pct=Math.max(0,Math.min(100,v));
        const hours=attrs.remaining_hours;
        const days=z&&name==='base station disinfection dust bag';
        const remaining=days?Math.ceil(hours/24)+' d':(z?Math.ceil(hours):Math.round(hours))+' h';
        const label=pct===0?'0% remaining · Maintenance due':
          (pct<1?'<1':Math.round(pct))+'% remaining'+(typeof hours==='number'?' · '+remaining:'');
        body.append(this._el('small','',label));
        const bar=this._el('div',pct===0?'progress due':pct<=20?'progress low':'progress');
        const fill=this._el('div');
        fill.style.width=pct+'%';
        bar.append(fill);
        body.append(bar);
        if(attrs.local_adjustment && Number.isFinite(attrs.cloud_remaining_percent))
          body.append(this._el('small','','Local reminder · Narwal cloud '+attrs.cloud_remaining_percent+'%'));
      }
      row.append(body);
      const appOnly=z&&['zero-tangling floating brush','main floating brush','main brush','roller brush','silver ion mop','replaceable insert bin'].includes(name);
      const reset=appOnly?null:this._resetRef(x);
      if(appOnly)body.append(this._el('small','','Reset in Narwal after replacement'));
      if(z&&reset&&name==='base station disinfection dust bag')
        body.append(this._el('small','','Experimental reset · Verify in Narwal'));
      if(reset){
        const local=attrs.local_filter_reset;
        const prompt=attrs.sensor_reminder?'Does the Narwal app show Sensors at 100%? Set only the Home Assistant reminder to 100% and track future usage from here.':
          local?'After cleaning the station filter, restart its reminder in Home Assistant only? The Narwal app counter will stay unchanged.':'Reset only after replacing the part. Continue?';
        row.append(this._button(local||attrs.sensor_reminder?'Reset in HA':'Reset','link',()=>this._call('button','press',reset,{},prompt),!this._buttonAvailable(this._hass.states[reset])));
      }
      panel.append(row);
    }
    if(z){
      const care=new Map((a.care_parts||[]).map(part=>[part.name,part]));
      for(const name of ['Dust Bin Filter','Cleaning Tray'])if(!care.has(name))care.set(name,{name});
      panel.append(this._el('h3','','Care guide'));
      for(const [name,part] of care){
        if(shown.has(name.toLowerCase()))continue;
        const row=this._el('div','part'),body=this._el('div','part-body');
        const note=name==='Dust Bin Filter'?'Clean regularly and let the filter dry completely before refitting.':
          name==='Cleaning Tray'?'Rinse the tray and cleaning base regularly.':'See the Narwal app for care instructions.';
        body.append(this._el('strong','',name),this._el('small','',note));
        row.append(this._partImage({name},part),body);panel.append(row);
      }
    }
    if(!this._config.maintenance?.length)panel.append(this._el('div','empty','Configure maintenance sensors to show parts and remaining life.'));
    return panel;
  }
  _dustAlerts(a){
    if(a.data_freshness!=='Fresh')return [];
    const messages=[];
    if(['Not installed','Abnormal'].includes(a.station_bag_status))
      messages.push('Station bag reported as '+a.station_bag_status.toLowerCase()+'. Check the fit of the dock dust bin and bag.');
    if(['Not installed','Abnormal'].includes(a.dust_box_state))
      messages.push('Dust box reported as '+a.dust_box_state.toLowerCase()+'. Check that the dust box is seated correctly.');
    if(a.reported_error_codes && !['None reported','Unidentified entries'].includes(a.reported_error_codes))
      messages.push('Robot or station error: '+a.reported_error_codes);
    return messages;
  }
  _optionRow(label,options,value,fn){const row=this._el('label','setting');row.append(this._el('span','',label));const s=this._el('select');s.disabled=this._busy;for(const [val,name] of options){const o=this._el('option','',name);o.value=String(val);o.selected=String(val)===String(value);s.append(o);}s.addEventListener('change',()=>{fn(s.value);this._render();});row.append(s);return row;}
  _robotSettings(items){
    const panel=this._el('section','panel');panel.append(this._el('h2','','Robot and dock settings'));
    panel.append(this._el('small','','Changes require the robot to be idle and docked. Values are read back from the robot.'));
    for(const group of ['Dock','Robot','Carpet']){
      const list=items.filter(x=>x.group===group);if(!list.length)continue;
      const section=this._el('div');
      for(const item of list){
        const id=item.entity,state=this._hass.states[id];if(!state)continue;
        const domain=id.split('.')[0],attrs=state.attributes||{},enabled=attrs.write_ready===true&&!this._busy;
        const row=this._el('div','advanced-setting');const icon=this._el('ha-icon');icon.setAttribute('icon',item.icon||'mdi:cog');
        const text=this._el('div','advanced-copy');text.append(this._el('strong','',item.name),this._el('small','',this._available(state)?(domain==='number'?state.state+'%':state.state):'Not reported / unavailable'));
        row.append(icon,text);
        if(domain==='switch'){
          if(state.state==='on'||state.state==='off'){
            const b=this._button('', 'advanced-toggle'+(state.state==='on'?' on':''),()=>this._call('switch',state.state==='on'?'turn_off':'turn_on',id),!enabled);
            b.setAttribute('role','switch');b.setAttribute('aria-checked',String(state.state==='on'));b.setAttribute('aria-label',item.name);b.append(this._el('span'));row.append(b);
          }else{
            const controls=this._el('div','unknown-switch');for(const val of ['on','off'])controls.append(this._button(val==='on'?'On':'Off','segment',()=>this._call('switch','turn_'+val,id),!enabled));row.append(controls);
          }
        }else if(domain==='select'){
          const select=this._el('select');select.disabled=!enabled;select.setAttribute('aria-label',item.name);
          if(!this._available(state)){const o=this._el('option','','Not reported');o.value='';o.disabled=true;select.append(o);}
          for(const val of attrs.options||[]){const o=this._el('option','',val);o.value=val;select.append(o);}
          select.value=this._available(state)?state.state:'';select.onchange=()=>{if(select.value)this._call('select','select_option',id,{option:select.value});};row.append(select);
        }else if(domain==='number'){
          const input=this._el('input');input.type='number';input.min=String(attrs.min??0);input.max=String(attrs.max??100);input.step=String(attrs.step??1);input.value=this._available(state)?state.state:'';input.disabled=!enabled;input.setAttribute('aria-label',item.name);
          const apply=this._button('Set','segment',()=>{if(input.value!==''&&input.checkValidity())this._call('number','set_value',id,{value:Number(input.value)});},!enabled);const wrap=this._el('div','number-setting');wrap.append(input,apply);row.append(wrap);
        }
        section.append(row);
      }panel.append(this._accordion('settings-'+group,group+' settings',`${list.length} options`,section));
    }
    if(!items.length)panel.append(this._el('small','','Waiting for the first configuration response.'));
    if(this._ref('settings_refresh_entity'))panel.append(this._iconButton('mdi:refresh','Refresh settings',()=>this._call('button','press',this._ref('settings_refresh_entity')),!this._buttonAvailable(this._state('settings_refresh_entity'))));
    return panel;
  }
  _profile(a=this._state('entity')?.attributes||{}){return a.model_profile?.cleaning_preferences||{};}
  _options(key){const options=this._profile()[key];return Array.isArray(options)?options:[];}
  _suctionOptions(value){const options=this._options('fan');return this._profile().legacy_fan_codes?.includes(Number(value))?[...options,[Number(value),`Saved legacy level ${value}`]]:options;}
  _cycles(three){return this._options('passes').filter(([v])=>three||v<=2);}
  _zoneModes(a){
    const profile=this._profile(a);
    if(!profile.zone||a.capabilities?.multi_zone_clean===false)return [];
    return this._cleanModes(a).filter(mode=>(profile.zone_modes||['Vacuum and mop']).includes(mode));
  }
  _cleanModes(a){const reported=a.model_profile?.room_cleaning_modes;const allowed=this._profile(a).modes||[];return Array.isArray(reported)?allowed.filter(x=>reported.includes(x)):[];}
  _about(a){const panel=this._el('section','panel');panel.append(this._el('h2','','About Narwal – Cloud'));for(const [k,v] of [['Integration version',a.integration_version],['Card version','0.23.20'],['Product ID',a.model_profile?.product_id],['Compatibility profile',this._profile(a).name],['Profile status',this._profile(a).status]]){const row=this._el('div','dock-row');row.append(this._el('span','',k),this._el('strong','',v||'Unavailable'));panel.append(row);}return panel;}

  _roomPrefsFor(ids, existing, defaults){
    return Object.fromEntries(ids.map(r=>[String(r),{...defaults,...(existing?.[String(r)]||{}),precision:existing?.[String(r)]?existing[String(r)].precision??1:defaults.precision??1}]));
  }
  _preferenceIcon(key,value){
    const n=Number(value);if(key==='fan')return ['mdi:fan-off','mdi:fan-speed-1','mdi:fan-speed-2','mdi:fan-speed-3','mdi:fan-plus'][n]||'mdi:fan';
    if(key==='humidity')return ({1:'mdi:water-outline',2:'mdi:water',3:'mdi:water-plus'})[n]||'mdi:water-outline';
    if(key==='passes')return ({1:'mdi:numeric-1-circle-outline',2:'mdi:numeric-2-circle-outline',3:'mdi:numeric-3-circle-outline'})[n]||'mdi:repeat';
    if(key==='precision')return n===2?'mdi:format-line-spacing':n===1?'mdi:vector-polyline':'mdi:tune-variant';
    if(key==='mode')return ({'Vacuum and mop':'mdi:robot-vacuum-variant','Vacuum then mop':'mdi:swap-horizontal','Vacuum':'mdi:broom','Mop':'mdi:water-outline'})[value]||'mdi:robot-vacuum';
    return key==='busy_retry_minutes'?'mdi:timer-refresh-outline':'mdi:calendar-clock';
  }
  _iconSelect(select,key){const wrap=this._el('div','pref-select');const icon=this._el('ha-icon');icon.setAttribute('aria-hidden','true');const sync=()=>icon.setAttribute('icon',this._preferenceIcon(key,select.value));sync();select.addEventListener('change',sync);wrap.append(icon,select);return wrap;}
  _preferenceOptions(select,key,choices,value){
    // Preserve an old level 5 without offering it as a new Flow 2 choice.
    for(const [v,name] of choices){const option=this._el('option','',name);option.value=String(v);if(key==='fan'&&this._profile().legacy_fan_codes?.includes(Number(v)))option.disabled=true;select.append(option);}
    select.value=String(value??'');if(key==='fan')select.addEventListener('change',()=>{for(const v of this._profile().legacy_fan_codes||[])if(select.value!==String(v))select.querySelector(`option[value="${v}"]`)?.remove();});
  }
  _individualEditor(ids,names,prefs){
    const box=this._el('div','individual-room-editor');
    box.append(this._el('small','plan-note','Shared vacuum-and-mop mode · individual settings (beta). Test manually before scheduling.'));
    for(const [i,r] of ids.entries()){
      const row=this._el('div','individual-room');row.append(this._el('strong','',`${i+1}. ${names[String(r)]||`Room ${r}`}`));
      const fields=this._el('div','individual-fields');
      for(const [k,label,opts] of [['fan','Suction',this._suctionOptions(prefs[String(r)].fan)],['humidity','Mopping Humidity',this._options('humidity')],['passes','Vacuum & Mop Cycle',this._cycles(true)],['precision','Coverage Precision',this._options('precision')]]){
        if(!opts.length)continue;const wrap=this._el('label','individual-field');wrap.append(this._el('small','',label));const select=this._el('select');select.dataset.planEdit='true';select.setAttribute('aria-label',`${names[String(r)]||`Room ${r}`} ${label}`);
        this._preferenceOptions(select,k,opts,prefs[String(r)][k]);select.addEventListener('change',()=>{prefs[String(r)][k]=Number(select.value);});wrap.append(this._iconSelect(select,k));fields.append(wrap);
      }row.append(fields);if(Number(prefs[String(r)].fan)===5)row.append(this._el('small','plan-note','Saved legacy suction code 5 is retained until you choose one of the four current levels.'));box.append(row);
    }return box;
  }
  _planRoomPicker(d,rooms,ma,mapState,blocked,canEdit){
    const root=this._el('div','plan-room-picker');const selected=new Set(d.rooms.map(String));
    const toggle=id=>{if(this._planDraft!==d||!canEdit||this._busy||!rooms.some(([r])=>r===String(id)))return;const n=Number(id);d.rooms=d.rooms.includes(n)?d.rooms.filter(x=>x!==n):[...d.rooms,n];this._render();};
    root.append(this._el('small','plan-note','Tap rooms on the map in cleaning order. Tap again to remove.'));
    const frame=this._el('div','map plan-map');const matching=this._available(mapState)&&Number(ma.map_id)===d.map_id;
    const all=Object.entries({...Object.fromEntries(rooms),...(ma.rooms||{})}).filter(([r])=>rooms.some(([id])=>id===r)||blocked.has(r));
    const vector=matching?this._vector(ma,all,blocked,!canEdit,null,null,false,{selected,choose:toggle}):null;
    let visible=new Set();
    if(vector){vector.setAttribute('aria-label','Select rooms for cleaning plan');frame.append(vector);visible=new Set(all.filter(([r])=>ma.vector_map.rooms[r]).map(([r])=>r));}
    else if(matching&&typeof ma.entity_picture==='string'&&ma.entity_picture.startsWith('/')&&!ma.entity_picture.startsWith('//')){
      const wrap=this._el('div','map-image');const img=this._el('img');img.src=ma.entity_picture+(ma.entity_picture.includes('?')?'&':'?')+'map_version='+encodeURIComponent(mapState.state);img.alt='Narwal floor map for cleaning plan';img.draggable=false;wrap.append(img);
      for(const [r,name] of rooms){const pos=ma.room_centers?.[r];if(!Array.isArray(pos)||pos.length!==2||!pos.every(n=>typeof n==='number'&&n>=0&&n<=1))continue;visible.add(r);const picked=selected.has(r);const button=this._button(picked?String(d.rooms.indexOf(Number(r))+1):'+','pin'+(picked?' picked':''),()=>toggle(r),!canEdit);button.style.left=`${pos[0]*100}%`;button.style.top=`${pos[1]*100}%`;button.title=name;button.setAttribute('aria-label',`Select ${name}`);button.setAttribute('aria-pressed',String(picked));wrap.append(button);}frame.append(wrap);
    }
    if(frame.childElementCount)root.append(frame);
    const missing=rooms.filter(([r])=>!visible.has(r));if(missing.length){root.append(this._el('small','plan-note',visible.size?'Rooms without map geometry:':'Map unavailable; select rooms below or refresh the floor map.'));const fallback=this._el('div','chips');for(const [r,name] of missing){const i=d.rooms.indexOf(Number(r));fallback.append(this._button(`${i>=0?`${i+1}. `:''}${name}`,'chip'+(i>=0?' selected':''),()=>toggle(r),!canEdit));}root.append(fallback);}
    const bar=this._el('div','mapbar room-selection');const copy=this._el('div','room-copy');const names=Object.fromEntries(rooms);copy.append(this._el('strong','',`${d.rooms.length} room${d.rooms.length===1?'':'s'} selected`),this._el('small','room-summary',d.rooms.length?d.rooms.map(r=>names[r]||`Room ${r} (unavailable)`).join(' → '):'No rooms selected'));bar.append(copy,this._button('All rooms','link',()=>{d.rooms=[...new Set([...d.rooms.filter(r=>rooms.some(([id])=>Number(id)===r)),...rooms.map(([r])=>Number(r))])];this._render();},!canEdit||!rooms.length),this._button('Clear','link',()=>{d.rooms=[];this._render();},!canEdit||!d.rooms.length));root.append(bar);
    if(d.rooms.some(r=>!rooms.some(([id])=>Number(id)===r)))root.append(this._button('Clear unavailable rooms','action',()=>{d.rooms=d.rooms.filter(r=>rooms.some(([id])=>Number(id)===r));this._render();},!canEdit));return root;
  }
  _customSmart(p){return this._profile().smart_clean===true&&!p.zone&&p.mode==='Vacuum and mop'&&(!!p.room_preferences||p.precision!=null||Number(p.passes)===3);}
  _plans(a, available, idle){
    const panel=this._el('section','panel plans'); const id=this._config.entity;
    const plans=Array.isArray(a.local_plans)?a.local_plans:[];
    const dayNames=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
    const mid=Number(a.map_id), roomMap=a.rooms||{}, blocked=new Set((a.excluded_room_ids||[]).map(String));
    const mapState=this._state('map_entity');if(Number(mapState?.attributes?.map_id)===mid)for(const r of mapState.attributes.excluded_room_ids||[])blocked.add(String(r));const rooms=Object.entries(roomMap).filter(([r])=>Number.isSafeInteger(Number(r))&&Number(r)>0&&!blocked.has(r));
    const validMap=Number.isSafeInteger(mid)&&mid>0&&rooms.length>0;
    const ma=this._state('map_entity')?.attributes||{},grid=ma.vector_map?.zone_grid;
    const validZone=p=>p.map_id===mid&&Number(ma.map_id)===mid&&Array.isArray(grid)&&JSON.stringify(grid)===JSON.stringify(p.zone_grid);
    const roomPlans=this._profile(a).room_plans===true;
    const supportedPlans=roomPlans||this._profile(a).configured_cleaning===true;
    const zoneEnabled=!roomPlans&&validMap&&Number(ma.map_id)===mid&&Array.isArray(grid)&&grid.length===5&&grid.every(Number.isSafeInteger)&&grid[4]>0&&a.capabilities?.multi_zone_clean!==false&&this._zoneModes(a).length>0;
    const canManage=available&&!a.local_plans_error;const canEdit=canManage&&supportedPlans;const modes=this._cleanModes(a);
    const send=(command,params,confirmation='')=>this._call('vacuum','send_command',id,{command,params},confirmation);
    panel.append(this._el('h2','','Cleaning plans'),this._el('small','plan-note','Saved in Home Assistant · schedules use local time.'));
    if(!supportedPlans)panel.append(this._el('div','message','Configured cleaning is not verified for this model. Existing plans can be paused or deleted, but cannot run.'));
    if(a.local_plans_error)panel.append(this._el('div','message',a.local_plans_error));
    const planName=p=>p.zone?(p.map_id===mid?`Saved ${this._zoneRects(p.zone).length} rectangular zone(s)`:'Saved zones · different map'):p.map_id===mid?p.rooms.map(r=>roomMap[r]||`Room ${r}`).join(' → '):`Map ${p.map_id} · ${p.rooms.length} room(s)`;
    const labels={attempting:'Attempt recorded; outcome not yet confirmed',acknowledged:'Start acknowledged',failed_or_unconfirmed:'Failed or unconfirmed — check robot',skipped_overlap:'Skipped: overlapping schedule',skipped_busy:'Skipped: robot or controls busy',waiting_busy:'Waiting for robot to become available',expired_busy:'Skipped: busy retry window expired',waiting_connection:'Waiting for connection',expired_connection:'Skipped: connection unavailable or recovery expired',cancelled_pending:'Pending occurrence cancelled by plan change'};
    let editorHost=null;
    for(const p of plans){
      const editing=!!this._planDraft&&this._planDraftId===p.id;
      const section=this._el('div','settings plan-entry'+(p.time?(p.enabled?' is-scheduled':' is-paused'):' is-shortcut')+(editing?' is-editing':''));section.dataset.planId=String(p.id);if(editing)editorHost=section;const heading=this._el('div','plan-heading');
      const freoMind=Object.values(p.custom_settings||{}).some(pref=>pref.smart);
      const copy=this._el('div','plan-copy');copy.append(this._el('strong','',p.name),this._el('small','',planName(p)),this._el('small','',freoMind?'Individual · Freo Mind (experimental plan)':p.custom_settings?'Individual · Community tested':p.room_preferences?`${p.mode} · Individual room preferences`:`${p.mode} · ${p.passes}×${p.mode==='Mop'?'':' · Suction '+narwalLabel(this._suctionOptions(p.fan),p.fan)}${p.mode==='Vacuum'?'':' · Humidity '+narwalLabel(this._options('humidity'),p.humidity)}${p.precision!=null?` · ${narwalLabel(this._options('precision'),p.precision)} precision`:""}`));
      heading.append(copy);const status=this._el('span','plan-status'+(p.time&&p.enabled?' active':''),p.time?(p.enabled?'Scheduled':'Paused'):'Shortcut');heading.append(status);section.append(heading);const details=this._el('div','plan-detail-content');
      if(p.time){const timing=this._el('div','plan-time');const clock=this._el('ha-icon');clock.setAttribute('icon','mdi:calendar-clock');clock.setAttribute('aria-hidden','true');timing.append(clock,this._el('span','',`${p.time} · ${p.days.map(d=>dayNames[d]).join(', ')}`));section.append(timing);details.append(this._el('small','plan-note',`${p.allow_mop_drying?'May interrupt mop drying':'Wait for drying to finish'} · Busy retry: ${p.busy_retry_minutes||0} min · Missed recovery: ${p.missed_recovery_minutes||0} min`));}
      else details.append(this._el('small','plan-note','Manual shortcut'));
      const valid=p.zone?validZone(p):p.map_id===mid&&p.rooms.every(r=>rooms.some(([x])=>Number(x)===r));
      if(!valid)section.append(this._el('small','plan-warning','Map geometry or room selection changed or unavailable. Review before running.'));if(p.zone&&!p.zone_schedule_confirmed)section.append(this._el('small','plan-warning','Test manually before enabling a weekly schedule.'));
      let outcome='';if(p.last_result){const d=new Date(p.last_result.at);outcome=labels[p.last_result.status]||'Unknown result';details.append(this._el('small','plan-note',`${labels[p.last_result.status]||'Unknown result'} · ${Number.isNaN(d.getTime())?'':d.toLocaleString()}`));}
      if(p.last_execution){const x=p.last_execution;const notes={acknowledged:'Start acknowledged',assignment_observed:'Robot assignment matched',ended_unverified:'Observed task end',matching_cloud_record:'Matching cloud record',interruption_requested:'Interruption requested',assignment_unconfirmed:'Assignment not confirmed',assignment_mismatch:'Robot assignment differed',ended_unconfirmed:'Task end not correlated',tracking_lost_connection:'Tracking lost after disconnect',tracking_lost_after_restart:'Tracking lost after restart',cloud_record_unmatched:'Cloud record not matched',cloud_record_ambiguous:'Cloud record ambiguous',tracking_expired:'Tracking expired',tracking_superseded:'Tracking superseded'};outcome=notes[x.status]||'Unknown';details.append(this._el('small','plan-note',`Last acknowledged execution: ${notes[x.status]||'Unknown'}${x.error_code!=null?' · Error code '+x.error_code:''} · ${new Date(x.at).toLocaleString()} · Success not verified`));}
      if(p.last_execution||p.last_result){const newerResult=p.last_result&&(!p.last_execution||Date.parse(p.last_result.at)>Date.parse(p.last_execution.at));const summary=newerResult?(labels[p.last_result.status]||'Unknown result'):outcome;section.append(this._el('small','plan-outcome',`${summary}${p.last_execution?' · Success not verified':''}`));}
      if(p.custom_settings)for(const room of p.rooms){
        const pref=p.custom_settings[room],level=pref.mode==='Mop'?'humidity':'fan';
        const details=pref.smart?['Freo Mind']:[narwalLabel(this._options(level),pref[level]),pref.passes+'×',pref.coverage===2?'Intensive':'Standard'];
        copy.append(this._el('small','',[p.map_id===mid?roomMap[room]||room:room,pref.mode,...details].join(' · ')));
      }
      if(this._customSmart(p))details.append(this._el('small','plan-note',`AI Smart Cleaning: ${p.smart_clean===true?'On':'Off'} · experimental command`));
      if(p.time)details.append(this._el('small','plan-note','Recovery only retries jobs known not to have been sent.'));
      const actions=this._el('div','plan-actions saved-plan-actions'+(p.time?' four-actions':' three-actions'));actions.append(this._iconButton('mdi:play','Run',()=>send('run_plan',{id:p.id},`Start ${p.name} now?${p.zone?' Experimental zone · '+p.mode+'. Supervise the first run.':freoMind?' Experimental Freo Mind plan. Supervise the first run.':p.custom_settings?' Check the room order and supervise the first run.':(p.room_preferences||p.precision!=null||p.passes===3)?' Experimental room preferences; supervise the first job.':''}${a.station_activity==='Drying mop'||a.robot_activity==='Drying mop'?" This may interrupt mop drying.":""}`),!canEdit||!idle||!valid||editing),this._iconButton('mdi:pencil-outline','Edit',()=>{if(editing){this._planFocus={id:p.id,editor:true};this._render();return;}if(this._planDraft&&!window.confirm('Discard the current unsaved plan edits?'))return;const {id:pid,last_result,last_execution,last_slot,pending_slot,schedule_since,...data}=p;this._planDraft={precision:null,allow_mop_drying:false,busy_retry_minutes:0,missed_recovery_minutes:0,...JSON.parse(JSON.stringify(data))};this._planDraftId=pid;this._editingZonePlan=false;this._planFocus={id:pid,editor:true};this._render();},!canEdit));
      if(p.time)actions.append(this._iconButton(p.enabled?'mdi:pause':'mdi:calendar-check',p.enabled?'Pause':'Enable',()=>send('enable_plan',{id:p.id,enabled:!p.enabled},p.enabled?'':`Enable ${p.name} to clean automatically on the selected days and time?${freoMind?' Confirm you tested this experimental Freo Mind plan manually.':p.custom_settings?' Test this plan manually before enabling.':(p.room_preferences||p.precision!=null||p.passes===3)?' Experimental room preferences; test manually before enabling.':''}`),!canManage||editing||(!p.enabled&&(!canEdit||!valid||(p.zone&&!p.zone_schedule_confirmed)))));
      actions.append(this._iconButton('mdi:delete-outline','Delete',()=>send('delete_plan',{id:p.id},`Delete ${p.name}?`),!canManage||editing));for(const b of actions.children){const label=b.textContent;b.setAttribute('aria-label',label);b.title=label;b.classList.add('plan-action-'+label.toLowerCase());if(label==='Edit'){b.setAttribute('aria-expanded',String(editing));if(editing)b.setAttribute('aria-label','Edit '+p.name+' (expanded)');}}section.append(actions,this._accordion('plan-details-'+p.id,'Details','',details));panel.append(section);
    }
    if(!plans.length)panel.append(this._el('div','message','No saved shortcuts or schedules yet.'));
    if(!supportedPlans)return panel;
    if(roomPlans)panel.append(this._el('small','plan-note',(a.freo_z_custom_plans_supported?'Community tested · ':'')+'Run a shortcut manually before scheduling. Room plans wait for dock cycles to finish or skip the run according to your retry settings.'));
    if(!this._planDraft){panel.append(this._button('+ New cleaning plan','start',()=>{this._planDraft={name:'',map_id:mid,rooms:[],mode:roomPlans?'Vacuum':modes.includes(this._mode)?this._mode:modes[0]||'Vacuum',fan:this._fan,humidity:this._humidity,passes:this._passes,precision:this._precision,smart_clean:false,days:[],time:null,enabled:false,allow_mop_drying:!roomPlans,busy_retry_minutes:0,missed_recovery_minutes:0};this._planDraftId=null;this._editingZonePlan=false;this._render();},!canEdit||!validMap||plans.length>=20));return panel;}
    if(this._planDraftId!=null&&!editorHost){panel.append(this._el('div','message','The plan being edited is no longer in the saved list.'),this._button('Discard draft','action',()=>{this._planDraft=null;this._planDraftId=null;this._editingZonePlan=false;this._render();}));return panel;}
    const d=this._planDraft, form=this._el('div','settings plan-form'+(editorHost?' inline-plan-form':''));const formTitle=this._el('strong','plan-form-title',editorHost?'Edit cleaning plan':'New cleaning plan');formTitle.tabIndex=-1;form.append(formTitle);
    const field=(label,input)=>{const row=this._el('label','plan-field');row.append(this._el('span','',label),input);form.append(row);return input;};
    const input=this._el('input');input.type='text';input.maxLength=60;input.placeholder='e.g. Nightly clean';input.value=d.name;input.dataset.planEdit='true';input.addEventListener('input',()=>{d.name=input.value;});field('Plan name',input);
    if(d.zone){
      form.append(this._el('small','plan-note',validZone(d)?'Saved rectangle(s) on the current floor.':'Map changed or unavailable. Redraw the rectangle before running.'));
      if(validZone(d)){const map=this._vector(ma,Object.entries(ma.rooms||{}),new Set((ma.excluded_room_ids||[]).map(String)),true,null,d.zone);if(map){const frame=this._el('div','map');frame.append(map);form.append(frame);}}
      form.append(this._button('Edit rectangle on map','action',()=>{this._editingZonePlan=true;this._zoneMode=true;this._zone=validZone(d)?[...d.zone]:null;this._selected.clear();this._mode=d.mode;this._fan=d.fan;this._humidity=d.humidity;this._passes=d.passes;this._preferencesOpen=!!this._zone;this._tab='clean';this._render();},!zoneEnabled||this._cleanLocked));
    }else{
    if(d.map_id!==mid){form.append(this._el('small','plan-note','This plan uses a different map. Select rooms on the current map to update it.'),this._button('Use current map','action',()=>{d.map_id=mid;d.rooms=[];d.room_preferences=null;if(d.custom_settings)d.custom_settings={};this._render();},!validMap));}
    if(d.map_id===mid)form.append(this._planRoomPicker(d,rooms,ma,this._state('map_entity'),new Set([...blocked,...(ma.excluded_room_ids||[]).map(String)]),canEdit));
    }
    const option=(label,choices,key)=>{const s=this._el('select');s.dataset.planEdit='true';this._preferenceOptions(s,key,choices,d[key]);s.addEventListener('change',()=>{d[key]=key==='precision'?(s.value===''?null:Number(s.value)):typeof d[key]==='number'?Number(s.value):s.value;if(key==='mode'){if(d.zone){d.zone_schedule_confirmed=false;d.enabled=false;}if(d.mode!=='Vacuum and mop'){d.precision=null;d.passes=Math.min(2,d.passes);d.smart_clean=false;}this._render();}else if(key==='precision'||key==='passes'){if(!this._customSmart(d))d.smart_clean=false;this._render();}});if(key==='mode'&&d.room_preferences)s.disabled=true;field(label,this._iconSelect(s,key));if(key==='fan'&&Number(d.fan)===5)form.append(this._el('small','plan-note','Saved legacy suction code 5 is retained until you choose a current level.'));};
    let individual=null;
    if(a.freo_z_custom_plans_supported===true&&this._profile(a).custom_rooms&&!d.zone){
      this._zChoice(form,!!d.custom_settings,on=>{
        if(on===!!d.custom_settings)return;
        d.custom_settings=on?this._zDefaults(d.rooms,d.mode,d):null;
        d.enabled=false;
        if(d.mode==='Custom')d.mode='Vacuum';
      });
    }
    if(d.custom_settings){
      individual=this._zEditor(form,d.rooms,d.rooms.map(r=>roomMap[r]||'Room '+r),d.custom_settings);
      if(Object.values(individual.settings).some(pref=>pref.smart))
        form.append(this._el('small','plan-warning','Experimental Freo Mind plan · Test manually before enabling a schedule.'));
    }else{
      const choices=d.zone?this._zoneModes(a):modes;
      if(d.zone)form.append(this._el('small','plan-note','Experimental zone cleaning · Test the selected mode before scheduling.'));
      option('Cleaning mode',[...new Set([...choices,d.mode])].map(x=>[x,choices.includes(x)?x:x+' (not currently detected)']),'mode');
    if(d.room_preferences||a.individual_room_preferences_enabled===true&&d.mode==='Vacuum and mop'&&d.rooms.length){
      form.append(this._segments('Room preferences',[['uniform','Uniform'],['individual','Individual rooms']],d.room_preferences?'individual':'uniform',x=>{d.room_preferences=x==='individual'?this._roomPrefsFor(d.rooms,d.room_preferences,{fan:d.fan,humidity:d.humidity,passes:d.passes,precision:d.precision}):null;}));
    }
    if(d.room_preferences){d.room_preferences=this._roomPrefsFor(d.rooms,d.room_preferences,{fan:d.fan,humidity:d.humidity,passes:d.passes,precision:d.precision});form.append(this._individualEditor(d.rooms,roomMap,d.room_preferences));}
    else{if(d.mode!=='Mop')option('Suction',this._suctionOptions(d.fan),'fan');if(d.mode!=='Vacuum')option('Mopping Humidity',this._options('humidity'),'humidity');option(d.mode==='Vacuum and mop'?'Vacuum & Mop Cycle':'Cleaning cycles',this._cycles(!d.zone&&d.mode==='Vacuum and mop'&&a.individual_room_preferences_enabled===true),'passes');if(!d.zone&&d.mode==='Vacuum and mop'&&this._options('precision').length&&(a.individual_room_preferences_enabled===true||d.precision!=null)){option('Coverage Precision',[['','Robot default'],...this._options('precision')],'precision');form.append(this._el('small','plan-note','Coverage precision and 3× are experimental; run manually before enabling a schedule.'));}}
    
    }
    const check=(label,value,change)=>{const row=this._el('label','plan-check');const c=this._el('input');c.type='checkbox';c.checked=!!value;c.dataset.planEdit='true';c.addEventListener('change',()=>change(c.checked));row.append(c,this._el('span','',label));form.append(row);};
    if(this._customSmart(d)){check('AI Smart Cleaning (Freo Mind)',d.smart_clean===true,on=>{d.smart_clean=on;});form.append(this._el('small','plan-note','Experimental Flow 2 mapping. Off requests fixed room preferences; supervise the first run.'));}
    if(d.zone)check('I have manually verified the selected zone and cleaning mode',d.zone_schedule_confirmed,on=>{d.zone_schedule_confirmed=on;if(!on)d.enabled=false;this._render();});
    check('Add weekly schedule',d.time!==null,on=>{d.time=on?'20:00':null;d.days=on?[0,1,2,3,4,5,6]:[];d.enabled=false;this._render();});
    if(d.time!==null){const t=this._el('input');t.type='time';t.value=d.time;t.dataset.planEdit='true';t.addEventListener('input',()=>{d.time=t.value;});field('Local time',t);const days=this._el('div','chips');dayNames.forEach((name,i)=>days.append(this._button(name,'chip'+(d.days.includes(i)?' selected':''),()=>{d.days=d.days.includes(i)?d.days.filter(x=>x!==i):[...d.days,i];this._render();})));form.append(days);if(!d.zone||d.zone_schedule_confirmed){check('Enable schedule',d.enabled,on=>{d.enabled=on;});form.append(this._el('small','plan-note','Run this plan automatically on the selected days and time.'));}else form.append(this._el('small','plan-note','Manual verification required before automatic cleaning.'));if(!roomPlans)check('Allow cleaning during mop drying',d.allow_mop_drying,on=>{d.allow_mop_drying=on;});const windows=[[0,'Skip'],[15,'15 minutes'],[30,'30 minutes'],[60,'60 minutes']];option('Retry if robot is busy',windows,'busy_retry_minutes');option('Recover missed schedule',windows,'missed_recovery_minutes');form.append(this._el('small','plan-note','Windows are measured from the scheduled time. Commands with an unknown outcome are never retried.'));}
    const actions=this._el('div','plan-actions');actions.append(this._button('Save plan','start',async()=>{
      if(individual&&d.rooms.length>16){this._notice('Choose up to 16 rooms.');return;}
      if(!d.name.trim()||(!d.zone&&(!d.rooms.length||d.map_id!==mid||d.rooms.some(r=>!rooms.some(([id])=>Number(id)===r))))||(d.zone&&d.enabled&&!d.zone_schedule_confirmed)||(d.time!==null&&(!/^\d{2}:\d{2}$/.test(d.time)||!d.days.length))){this._notice('Enter a name, select a room or zone and complete the schedule.');this._render();return;}
      const params={plan:JSON.parse(JSON.stringify({...d,precision:d.room_preferences||d.zone||d.mode!=='Vacuum and mop'?null:d.precision??null,smart_clean:this._customSmart(d)?d.smart_clean===true:undefined}))};
      if(individual)Object.assign(params.plan,{custom_settings:individual.settings,mode:'Custom',fan:2,humidity:2,passes:1,precision:null,allow_mop_drying:false});
      if(this._planDraftId)params.id=this._planDraftId;
      const ok=await send('save_plan',params,d.enabled?`Save and enable this automatic weekly schedule?${individual?' Review the room order and test manually before enabling.\n'+individual.summary.join('\n'):(d.room_preferences||d.precision!=null||d.passes===3)?' Experimental room preferences; test manually before enabling.':''}`:'');if(ok){this._planFocus=this._planDraftId!=null?{id:this._planDraftId,editor:false}:null;this._planDraft=null;this._planDraftId=null;this._editingZonePlan=false;this._render();}
    },!canEdit),this._button('Cancel','action',()=>{this._planFocus=this._planDraftId!=null?{id:this._planDraftId,editor:false}:null;this._planDraft=null;this._planDraftId=null;this._editingZonePlan=false;this._render();}));form.append(actions);(editorHost||panel).append(form);return panel;
  }
  _header(a,available){
    const header=this._el('div','header');const left=this._el('div');left.append(this._el('div','brand','NARWAL  /  CLOUD'),this._el('div','name',this._config.name||'Narwal Cloud'));
    const battery=this._el('div','battery');const bat=this._number(a.battery_percentage)??this._number(this._sensor('battery_entity'));const cs=a.charging_status??this._sensor('charging_entity');const fresh=available&&a.data_freshness!=='Cached'&&a.data_freshness!=='Unavailable';const charging=fresh&&String(cs).toLowerCase()==='charging';const full=fresh&&String(cs).toLowerCase()==='full';const bi=this._el('ha-icon','batteryIcon'+(charging?' charging':''));const level=bat===null?null:Math.max(0,Math.min(100,Math.round(bat/10)*10));bi.setAttribute('icon',level===null?'mdi:battery-unknown':charging?(level===0?'mdi:battery-charging-outline':level===100?'mdi:battery-charging-100':`mdi:battery-charging-${level}`):level===100?'mdi:battery':level===0?'mdi:battery-outline':`mdi:battery-${level}`);if(bat!==null&&bat<=20&&!charging)bi.classList.add('low');const bc=this._el('div','battery-copy');bc.append(this._el('strong','',bat===null?'—':`${Math.round(bat)}%`),this._el('small','',!fresh?'Last reported':charging?'Charging':full?'Fully charged':cs==='Discharging'?'Discharging':cs==='Not charging'?'Not charging':cs&&cs!=='Unspecified'?cs:'Charge status unknown'));battery.append(bi,bc);header.append(left,battery);return header;
  }
  _showMetrics(v){return this._available(v)&&['cleaning','paused'].includes(v.state)&&!['Cached','Unavailable'].includes(v.attributes?.data_freshness);}
  _metrics(a){
    const held=new Set(a.last_known_cleaning_fields||[]);
    const label=(name,key)=>held.has(key)?name+' · Last known':name;
    const metrics=this._el('div','metrics');for(const [n,val] of [[label('Area','cleaning_area'),a.cleaning_area==null?'—':`${Number(a.cleaning_area).toFixed(1)} m²`],[label('Time','cleaning_elapsed'),a.cleaning_elapsed==null?'—':`${Math.round(Number(a.cleaning_elapsed)/60)} min`],[label('Progress','cleaning_progress'),a.cleaning_progress==null?'—':`${Math.round(Number(a.cleaning_progress))}%`]]){const box=this._el('div');box.append(this._el('small','',n),this._el('strong','',val));metrics.append(box);}return metrics;
  }
  _updateStatus(current,next){
    if(!current||!next)return false;
    if(current.className!==next.className||current.querySelector('.orb ha-icon')?.getAttribute('icon')!==next.querySelector('.orb ha-icon')?.getAttribute('icon')){current.replaceWith(next);return true;}
    const oldCopy=current.querySelector('.activity-copy'),newCopy=next.querySelector('.activity-copy');
    if(oldCopy&&newCopy&&!oldCopy.isEqualNode(newCopy))oldCopy.replaceWith(newCopy);
    const oldPercent=current.querySelector('.percent'),newPercent=next.querySelector('.percent');
    if(oldPercent&&newPercent){if(oldPercent.textContent!==newPercent.textContent)oldPercent.textContent=newPercent.textContent;}
    else if(oldPercent)oldPercent.remove();else if(newPercent)current.append(newPercent);
    return true;
  }
  _updateTelemetry(){
    const root=this.shadowRoot.querySelector('ha-card.shell'),v=this._state('entity'),a=v?.attributes||{};
    if(!root)return false;
    const header=root.querySelector(':scope > .header'),status=root.querySelector(':scope > .activity'),metrics=root.querySelector('.clean-page > .metrics');
    const clean=root.querySelector('.clean-page');if(!header||!status||!clean)return false;
    const available=this._available(v),newHeader=this._header(a,available),showMetrics=this._showMetrics(v);
    if(!header.isEqualNode(newHeader))header.replaceWith(newHeader);
    this._updateStatus(status,this._status(a,v?.state||'unavailable',available));
    if(showMetrics){const newMetrics=this._metrics(a);if(!metrics)clean.prepend(newMetrics);else if(!metrics.isEqualNode(newMetrics))metrics.replaceWith(newMetrics);}else metrics?.remove();
    if(!this._previewMap){const svg=root.querySelector('.clean-page .vector-floor'),ma=this._state('map_entity')?.attributes;if(svg&&ma?.vector_map)this._updateVectorOverlay(svg,ma);}
    return true;
  }
  _renderUnconfigured(){
    // The same empty stub is used by the picker and the new-card editor.
    // Never create synthetic HA entities or wire actions to the sample image.
    const style=this._el('style');
    style.textContent=':host{display:block} .picker-preview{box-sizing:border-box;padding:12px;display:grid;justify-items:center;gap:9px;color:var(--primary-text-color,#252525);text-align:center} .picker-preview img{display:block;width:100%;max-width:200px;max-height:300px;height:auto;object-fit:contain;border:1px solid var(--divider-color,#dedee6);border-radius:12px;box-sizing:border-box} .picker-preview small{font-size:12px;line-height:1.35;color:var(--secondary-text-color,#666)} .picker-preview strong{font-size:14px}';
    const c=this._el('ha-card','picker-preview');
    const img=this._el('img');img.src=NARWAL_PICKER_IMAGE;img.alt='Example Narwal Cloud dashboard with a fictional floor map, battery status and navigation tabs';img.width=380;img.height=588;img.decoding='async';img.draggable=false;
    c.append(img,this._el('strong','','Narwal Cloud Card'),this._el('small','','Sample preview · Select your Narwal Cloud vacuum in the card editor.'));
    this.shadowRoot.replaceChildren(style,c);
  }
  _render(){
    if(!this._config)return;
    if(!this._config.entity){this._renderUnconfigured();return;}
    if(!this._hass)return;
    this._lastRenderAt=performance.now();
    const scrollPositions=this._scrollSnapshot();
    const focusedAccordion=this.shadowRoot.activeElement?.dataset?.accordionKey;
    const focusedNav=this.shadowRoot.activeElement?.dataset?.navKey;
    const previousNavScroll=this.shadowRoot.querySelector('.navigation')?.scrollLeft||0;
    const oldRecords=this.shadowRoot.querySelector('.history-record-window');
    const recordScroll=oldRecords?{period:oldRecords.dataset.period,top:oldRecords.scrollTop}:null;
    this._layerMotion?.cancel();this._layerMotion=null;
    const oldSlot=this.shadowRoot.querySelector('.preferences-slot');
    const oldMotion=this._prefsMotion;
    const oldHeight=oldSlot&&!oldSlot.closest('[hidden]')?oldSlot.getBoundingClientRect().height:null;
    oldMotion?.animation?.cancel();
    const oldBodyVisible=!!oldSlot?.querySelector('.preferences-body:not([hidden])');
    const v=this._state('entity'), m=this._state('map_entity'), a=v?.attributes||{}, ma=m?.attributes||{};
    const configured=this._profile(a).configured_cleaning===true;
    const xPlus=!configured&&a.freo_x_plus_trial_enabled===true;
    const trial=xPlus||(!configured&&a.freo_z_ultra_trial_enabled===true&&Array.isArray(a.freo_z_ultra_trial_modes)&&a.freo_z_ultra_trial_modes.length>0);
    const selectable=configured||trial;
    this._singleRoom=xPlus||(trial&&a.freo_z_ultra_room_settings!==true);
    const flags=a.capabilities||{}, mapEnabled=a.maps_enabled!==false&&!!this._config.map_entity;
    const modes=this._cleanModes(a);if(a.data_freshness==='Fresh'&&modes.length&&!modes.includes(this._mode))this._mode=modes[0];
    const rooms=mapEnabled&&ma.rooms&&typeof ma.rooms==='object'?Object.entries(ma.rooms).filter(([id])=>Number.isSafeInteger(Number(id))&&Number(id)>0):[];
    const blocked=new Set((Array.isArray(ma.excluded_room_ids)?ma.excluded_room_ids:[]).map(String));
    const eligible=rooms.filter(([id])=>!blocked.has(id));
    const key=JSON.stringify([this._config.entity,trial,this._singleRoom,ma.map_id,eligible.map(([id])=>id).sort()]);
    const zoneKey=JSON.stringify([ma.map_id,ma.vector_map?.zone_grid]);if(zoneKey!==this._zoneKey){this._zone=null;this._zoneKey=zoneKey;}
    if(key!==this._mapKey){this._customZ=null;this._trialMode=undefined;this._trialPrefs={};this._roomPreferences=null;this._selected.clear();this._preferencesOpen=false;this._mapKey=key;}
    const state=v?.state||'unavailable', available=this._available(v), idle=available&&['idle','docked'].includes(state)&&a.robot_activity==='Idle';
    const paused=available&&state==='paused', cleaning=available&&state==='cleaning';
    const fresh=available&&!['Cached','Unavailable'].includes(a.data_freshness);
    const job=fresh&&a.active_job&&Number(a.active_job.map_id)===Number(ma.map_id)?a.active_job:null;
    const running=fresh&&(cleaning||paused||state==='returning'||!!a.active_job);
    this._cleanLocked=running||!selectable;
    if(running||!selectable){this._customZ=null;this._roomPreferences=null;this._zone=null;this._zoneMode=false;this._selected.clear();this._preferencesOpen=false;if(running)this._previewMap=null;}
    const reportedRoom=String(Number(a.map_id)===Number(ma.map_id)?ma.display_overlay?.room??a.current_job_room??'':'');
    const jobRooms=running?new Set((job&&Array.isArray(job.rooms)?job.rooms.map(String):cleaning||paused?[reportedRoom]:[]).filter(id=>rooms.some(([r])=>r===id))):null;
    const pauseAllowed=fresh&&cleaning&&(a.can_pause_cleaning??true);
    const resumeAllowed=fresh&&paused&&(a.can_resume_cleaning??true);
    const stopAllowed=fresh&&(Object.prototype.hasOwnProperty.call(a,'can_stop_cleaning')?a.can_stop_cleaning:cleaning||paused);
    const validMap=this._available(m)&&Number.isSafeInteger(Number(ma.map_id))&&Number(ma.map_id)>0&&Number(a.map_id)===Number(ma.map_id);
    const drying=available&&(a.station_activity==='Drying mop'||a.robot_activity==='Drying mop');
    const startBlock=!available||['Cached','Unavailable'].includes(a.data_freshness)?'Waiting for fresh robot status.':!validMap?'Refresh the floor map; its ID must match the selected vacuum.':xPlus?a.freo_x_plus_start_block:trial?a.freo_z_ultra_start_block:Object.prototype.hasOwnProperty.call(a,'clean_start_block_reason')?a.clean_start_block_reason:(!idle?`Cleaning is unavailable while the robot is ${a.station_activity&&/drying|washing|emptying/i.test(a.station_activity)?a.station_activity.toLowerCase():String(a.robot_activity||state).toLowerCase()}. Wait until it is idle and docked.`:!['Docked','Charging contact'].includes(a.station_contact)?'The robot must be docked before starting.':null);
    const card=this._el('ha-card','shell');
    card.append(this._header(a,available),this._status(a,state,available));
    if(available)for(const message of this._dustAlerts(a)){
      const alert=this._el('div','connection-notice fault');
      alert.setAttribute('role','alert');
      const icon=this._el('ha-icon');
      icon.setAttribute('icon','mdi:alert-circle-outline');
      alert.append(icon,this._el('span','',message));
      card.append(alert);
    }
    if(!fresh){const freshness=a.data_freshness??this._sensor('freshness_entity');const notice=this._el('div','connection-notice');const icon=this._el('ha-icon');icon.setAttribute('icon','mdi:cloud-alert-outline');const label=freshness==='Cached'?'Reconnecting or waiting for the robot · last reported readings only':'Waiting for fresh robot status';notice.append(icon,this._el('span','',label+' · robot commands disabled'));notice.setAttribute('role','status');card.append(notice);}
    const clean=this._el('section','clean-page');card.append(clean);
    if(this._showMetrics(v))clean.append(this._metrics(a));
    const observed=job?.reported_settings;
    if(job?.source==='robot_current_task'&&observed?.task_type===5&&Array.isArray(observed.in_room_order)){
      const count=observed.in_room_order.filter(r=>r.smart===1).length;
      if(count)clean.append(this._el('small','plan-note','Freo Mind reported · '+count+' of '+observed.in_room_order.length+' rooms'));
    }
    const toolbar=this._el('div','mapbar');toolbar.append(this._el('strong','','Floor map'));
    if(mapEnabled){const tools=this._el('div','map-tools');if(ma.auto_refresh)tools.append(this._el('span','auto-map-label','Auto refresh'));if(this._ref('refresh_entity'))tools.append(this._mapTool('mdi:refresh','Refresh current map',()=>this._call('button','press',this._ref('refresh_entity')),running||!this._buttonAvailable(this._state('refresh_entity'))));if(flags.multi_map!==false)tools.append(this._mapTool('mdi:layers-search-outline','Refresh saved floors',()=>this._call('vacuum','send_command',this._config.entity,{command:'refresh_saved_maps'}),!available||running));toolbar.append(tools);}clean.append(toolbar);
    const saved=Array.isArray(ma.saved_maps)?ma.saved_maps.filter(x=>Number.isSafeInteger(x?.map_id)&&x.map_id>0):[];
    const preview=saved.find(x=>x.map_id===this._previewMap&&x.map_id!==Number(ma.map_id));
    if(!preview)this._previewMap=null;
    if(mapEnabled){
      const bar=this._el('div','mapbar');
      if(saved.some(x=>x.map_id!==Number(ma.map_id))){const select=this._el('select','floor-selector');select.setAttribute('aria-label','View floor map');select.disabled=running;for(const [value,label] of [['',`${ma.map_name||'Current map'} (current)`],...saved.filter(x=>x.map_id!==Number(ma.map_id)).map(x=>[String(x.map_id),`${x.name||'Saved map'} (preview)`])]){const o=this._el('option','',label);o.value=value;select.append(o);}select.value=preview?String(preview.map_id):'';select.addEventListener('change',()=>{this._previewMap=select.value?Number(select.value):null;this._zone=null;this._zoneMode=false;this._selected.clear();this._preferencesOpen=false;this._render();});bar.append(select);}
      else if(ma.map_name)bar.append(this._el('small','',ma.map_name));
      if(bar.childElementCount)clean.append(bar);if(ma.saved_maps_error)clean.append(this._el('small','stamp',ma.saved_maps_error));
      if(preview)clean.append(this._el('small','stamp','Saved floor preview only — switch the active map in the Narwal app before cleaning.'));
    }
    const gridReady=Array.isArray(ma.vector_map?.zone_grid)&&ma.vector_map.zone_grid.length===5&&ma.vector_map.zone_grid.every(Number.isSafeInteger)&&ma.vector_map.zone_grid[4]>0;
    const zoneUnavailableReason=preview?'Switch to the current floor to select a zone.':flags.multi_zone_clean===false?'The robot reports zone cleaning is unsupported.':!gridReady?'Zone map geometry is unavailable. Refresh the current map.':!this._zoneModes(a).length?'Waiting for supported zone modes.':null;
    const zoneAvailable=configured&&this._profile(a).zone===true&&mapEnabled&&!zoneUnavailableReason;
    if(!zoneAvailable){this._zoneMode=false;this._zone=null;}
    if(configured&&mapEnabled&&(!running||drying)){
      const selector=this._el('div','clean-target-selector');selector.setAttribute('role','group');selector.setAttribute('aria-label','Cleaning area type');
      const target=(name,icon,selected,fn,disabled)=>{const btn=this._button('','clean-target'+(selected?' selected':''),fn,disabled);btn.setAttribute('aria-pressed',String(selected));const glyph=this._el('ha-icon');glyph.setAttribute('icon',icon);const check=this._el('ha-icon','target-check');check.setAttribute('icon','mdi:check-circle');btn.append(glyph,this._el('span','',name),check);return btn;};
      selector.append(target('Rooms','mdi:floor-plan',!this._zoneMode,()=>{if(this._zoneMode){this._zoneMode=false;this._zone=null;this._preferencesOpen=false;this._render();}},running),target('Zones','mdi:vector-rectangle',this._zoneMode,()=>{if(!this._zoneMode){this._zoneMode=true;this._roomPreferences=null;this._selected.clear();if(!this._zoneModes(a).includes(this._mode))this._mode=this._zoneModes(a)[0];this._passes=Math.min(2,this._passes);this._preferencesOpen=!!this._zone;this._render();}},!zoneAvailable||running));clean.append(selector);
      if(running)clean.append(this._el('small','stamp','A cleaning job is still active or acknowledged. Zone editing will unlock when it ends.'));
      else if(zoneUnavailableReason)clean.append(this._el('small','stamp',zoneUnavailableReason));
      else if(this._zoneMode)clean.append(this._el('small','stamp','Draw up to two separate zones, each inside one room. Drag inside to move; drag a corner to resize.'));
      if(drying&&!running&&zoneAvailable)clean.append(this._el('small','stamp',startBlock||'Mop drying is active. Starting a clean may interrupt drying.'));
    }
    const map=this._el('div','map');const pic=ma.entity_picture;
    const shown=preview||ma;const vector=preview?this._vector(preview,Object.entries(preview.rooms||{}),new Set(),true):this._available(m)?this._vector(ma,rooms,blocked,running||!selectable,jobRooms):null;
    if(mapEnabled&&vector){
      const layerBar=this._el('div','layer-options'+(this._layerOpen?' is-open':''));
      const layerIcon=this._el('ha-icon');layerIcon.setAttribute('icon','mdi:layers-outline');
      const layerChevron=this._el('ha-icon','layer-chevron');layerChevron.setAttribute('icon','mdi:chevron-down');
      const body=this._el('div','layer-body');body.hidden=!this._layerOpen;body.inert=!this._layerOpen;
      const summary=this._button('','layer-heading',()=>this._toggleLayers(layerBar,summary,body));summary.setAttribute('aria-expanded',String(!!this._layerOpen));summary.setAttribute('aria-label','Map layers');
      summary.append(layerIcon,this._el('strong','','Map layers'),this._el('span','layer-count',`${Object.values(this._layers).filter(Boolean).length} on`),layerChevron);layerBar.append(summary);
      const choices=this._el('div','layer-grid');
      for(const [k,label] of [['names','Room names'],['carpets','Carpets'],['vision','Furniture'],['restrictions','Restrictions'],['trail','Cleaning trail'],['positions','Robot & dock']]){if(preview&&['restrictions','trail','positions'].includes(k))continue;const btn=this._button('','layer-choice'+(this._layers[k]?' selected':''),()=>{this._layerOpen=true;this._layers[k]=!this._layers[k];this._saveLayers();this._render();});const mark=this._el('ha-icon');mark.setAttribute('icon',this._layers[k]?'mdi:check-circle':'mdi:circle-outline');btn.append(mark,this._el('span','',label));btn.setAttribute('aria-label',label);btn.setAttribute('aria-pressed',String(this._layers[k]));choices.append(btn);}body.append(choices);layerBar.append(body);clean.append(layerBar);
    }
    if(vector){map.append(vector);}
    else if(preview){map.append(this._el('div','empty','Preview geometry is not supported for this saved map.'));}
    else if(this._available(m)&&typeof pic==='string'&&pic.startsWith('/')&&!pic.startsWith('//')){
      const wrap=this._el('div','map-image');const img=this._el('img');img.src=pic+(pic.includes('?')?'&':'?')+'map_version='+encodeURIComponent(m.state);img.alt='Narwal floor map';img.draggable=false;wrap.append(img);
      for(const [id,name] of rooms){const pos=ma.room_centers?.[id];if(!Array.isArray(pos)||pos.length!==2||!pos.every(n=>typeof n==='number'&&n>=0&&n<=1))continue;
        const selected=running?jobRooms.has(id):this._selected.has(id);if(running&&!selected)continue;const b=this._button(selected?String([...(running?jobRooms:this._selected)].indexOf(id)+1):'+','pin'+(selected?' picked':'')+(blocked.has(id)?' restricted':''),()=>this._choose(id),blocked.has(id)||running||!selectable);b.style.left=`${pos[0]*100}%`;b.style.top=`${pos[1]*100}%`;b.title=String(name);b.setAttribute('aria-label',`Select ${name}`);b.setAttribute('aria-pressed',String(selected));wrap.append(b);}
      map.append(wrap);
    }else{map.append(this._el('div','empty','No floor map yet. Press Refresh or use the integration’s Refresh floor map button.'));}
    clean.append(map);
    const stamp=this._el('div','stamp',ma.cached_map?'Saved map • refresh for current positions':m?.state&&!['unknown','unavailable'].includes(m.state)?`Map updated ${new Date(m.state).toLocaleString()}`:'Map not loaded');clean.append(stamp);if(ma.display_overlay)clean.append(this._el('small','stamp',ma.display_overlay.trajectory_source==='native'?(a.last_known_room||a.last_known_cleaning_fields?.length?'Native cleaning trajectory · last known':ma.display_overlay.trajectory_recovered?'Native cleaning trajectory · recovered from robot map':'Native cleaning trajectory · live updates'):'Live position samples · not exact cleaning trajectory'));if(ma.map_error)clean.append(this._el('div','message',ma.map_error));
    const roomHead=this._el('div','mapbar room-selection');
    const selectedNames=[...(running?jobRooms:this._selected)].map(id=>ma.rooms?.[id]||`Room ${id}`);
    const roomCopy=this._el('div','room-copy');
    roomCopy.append(this._el('strong','',running&&job?.zones?.length?`Cleaning ${job.zones.length} zone(s)`:this._zoneMode?this._zone?`${this._zoneRects().length} zone(s) selected`:'No zone selected':running?(job?.state==='acknowledged'?'Cleaning requested':job?'Cleaning job':paused?'Paused cleaning':'Cleaning in progress'):`${this._selected.size} room${this._selected.size===1?'':'s'} selected`));
    roomCopy.append(this._el('small','room-summary',running&&job?.zones?.length?'Native rectangular cleaning assignment':this._zoneMode?(this._zone?'Drag inside to move, corners to resize, or outside to add a second zone.':'Drag on the map to select a rectangle.'):running?(selectedNames.length?(job?.source==='robot_current_task'?'Assigned rooms: ':job?'Requested rooms: ':'Reported current room: ')+selectedNames.join(' → '):'Full job room list unavailable'):(selectedNames.length?selectedNames.join(' → '):this._singleRoom?'Choose one room for a supervised, single-pass clean.':'Tap rooms on the map to select in cleaning order.')));
    roomHead.append(roomCopy);
    if(running&&jobRooms?.size&&!job?.zones?.length){const progress=this._el('div','room-job-list');const current=String(a.current_job_room??ma.display_overlay?.room??'');for(const rid of jobRooms){const row=this._el('div','room-job-row'+(String(rid)===current?' current':''));const ico=this._el('ha-icon');ico.setAttribute('icon',String(rid)===current?'mdi:robot-vacuum':'mdi:circle-outline');const p=job?.pass_timeline?.[rid];const note=p&&Number.isInteger(p.total)&&Number.isInteger(p.ended)&&Number.isInteger(p.started)?(p.ended===p.total?`${p.ended}/${p.total} passes ended`:String(rid)===current&&p.started?`Pass ${p.started}/${p.total} · ${p.ended} ended`:p.started?`${p.ended}/${p.total} passes ended`:`${p.total} pass${p.total===1?'':'es'} assigned`):(String(rid)===current?(a.last_known_room?'Last known room':'Current room'):'Assigned');row.append(ico,this._el('span','',ma.rooms?.[rid]||a.rooms?.[rid]||`Room ${rid}`),this._el('small','',note));progress.append(row);}roomCopy.append(progress);}
    if(!running&&this._zoneMode){roomHead.append(this._button('Clear','link',()=>{this._zone=null;this._preferencesOpen=false;this._render();},!this._zone));}
    else if(!running&&trial&&!this._singleRoom){
      roomHead.append(this._button('Clear','link',()=>{this._customZ=null;this._selected.clear();this._render();},!this._selected.size));
    }
    else if(!running&&!trial){roomHead.append(this._button('All rooms','link',()=>{if(!this._selected.size)this._preferencesOpen=true;this._selected=new Set(eligible.map(([id])=>id));this._render();},!eligible.length),this._button('Clear','link',()=>{this._customZ=null;this._selected.clear();this._preferencesOpen=false;this._render();},!this._selected.size));}
    if(mapEnabled&&!preview&&(selectable||running))clean.append(roomHead);
    if(trial&&mapEnabled&&!preview&&!running){
      const chips=this._el('div','chips');
      for(const [rid,name] of rooms){
        const selected=this._selected.has(rid);
        const chip=this._button(String(name)+(blocked.has(rid)?' (restricted)':''),'chip'+(selected?' selected':''),()=>this._choose(rid),blocked.has(rid));
        chip.setAttribute('aria-pressed',String(selected));chips.append(chip);
      }
      clean.append(chips);
    }
    if(a.freo_x_ultra_rooms_enabled===true||a.freo_z_ultra_areas_enabled===true)clean.append(this._el('small','plan-note',a.freo_z_ultra_areas_enabled?'Community tested · Assist vacuums mapped areas. For mopping, set up the separate Narwal blueprint.':'Map vacuum segments to areas in the vacuum entity settings. Home Assistant area requests vacuum once. Use clean_rooms for explicit mopping.'));
    else if(xPlus)clean.append(this._el('small','plan-note','Experimental Freo X Plus · Select one room for one supervised vacuum pass.'));
    else if(!selectable&&this._profile(a).name==='Freo X Plus')clean.append(this._el('small','plan-note','Enable the experimental Freo X Plus single-room vacuum trial in integration options.'));
    else if(!selectable&&this._profile(a).room_plans)clean.append(this._el('small','plan-note','Enable dashboard room cleaning in the integration options to select rooms here.'));
    else if(!selectable)clean.append(this._el('small','plan-note','Start new jobs in the Narwal app. Home Assistant can resume a paused job. Room and zone starts, cleaning preferences and plans still need verification for this model.'));
    if(!running&&this._zoneMode&&this._zone){const tools=this._el('div','chips');this._zoneRects().forEach((r,i)=>tools.append(this._button(`Remove zone ${i+1}`,'chip',()=>{this._setZoneRects(this._zoneRects().filter((_,j)=>i!==j));if(!this._zone)this._preferencesOpen=false;this._render();})));if(this._zoneRects().length===2)tools.append(this._button('Swap order','chip',()=>{this._setZoneRects([...this._zoneRects()].reverse());this._render();}));clean.append(tools);}

    if(!mapEnabled){toolbar.hidden=true;map.hidden=true;stamp.hidden=true;}if(preview)stamp.textContent='Read-only saved map';
    const settings=this._el('div','settings compact-preferences');
    const prefHead=this._button('','preferences-header',()=>{this._preferencesOpen=!this._preferencesOpen;this._render();});prefHead.setAttribute('aria-expanded',String(this._preferencesOpen));prefHead.setAttribute('aria-label','Cleaning preferences');
    const prefCopy=this._el('div','preferences-copy');prefCopy.append(this._el('strong','','Cleaning preferences'));
    const prefSummary=[this._mode];if(this._roomPreferences)prefSummary.push('Individual room preferences');else{if(this._mode!=='Mop')prefSummary.push(narwalLabel(this._suctionOptions(this._fan),this._fan)+' suction');if(this._mode!=='Vacuum')prefSummary.push(narwalLabel(this._options('humidity'),this._humidity)+' mop');prefSummary.push(`${this._passes}×`);if(!this._zoneMode&&this._mode==='Vacuum and mop'&&this._precision!=null)prefSummary.push(narwalLabel(this._options('precision'),this._precision)+' precision');}prefCopy.append(this._el('small','',prefSummary.join(' · ')));const chevron=this._el('ha-icon');chevron.setAttribute('icon',this._preferencesOpen?'mdi:chevron-up':'mdi:chevron-down');prefHead.append(prefCopy,chevron);settings.append(prefHead);
    const prefBody=this._el('div','preferences-body');prefBody.hidden=!this._preferencesOpen;
    const tiles=this._el('div','mode-tiles');for(const [name,ico] of [['Vacuum and mop','mdi:robot-vacuum-variant'],['Vacuum then mop','mdi:swap-horizontal'],['Vacuum','mdi:broom'],['Mop','mdi:water-outline']].filter(([name])=>(this._zoneMode?this._zoneModes(a):modes).includes(name))){const b=this._button('', 'mode-tile'+(this._mode===name?' active':''),()=>{this._mode=name;if(name!=='Vacuum and mop'){this._passes=Math.min(2,this._passes);this._precision=null;}this._render();},!!this._roomPreferences&&name!=='Vacuum and mop');const i=this._el('ha-icon');i.setAttribute('icon',ico);b.append(this._el('strong','',name),i);b.setAttribute('aria-pressed',String(this._mode===name));tiles.append(b);}prefBody.append(tiles);
    if(this._zoneMode||!this._selected.size||this._mode!=='Vacuum and mop')this._roomPreferences=null;if(this._zoneMode||this._mode!=='Vacuum and mop'){this._passes=Math.min(2,this._passes);this._precision=null;}
    if(!this._zoneMode&&this._selected.size&&this._mode==='Vacuum and mop'&&(a.individual_room_preferences_enabled===true||this._roomPreferences))prefBody.append(this._segments('Room preferences',[['uniform','Uniform'],['individual','Individual rooms']],this._roomPreferences?'individual':'uniform',x=>{this._roomPreferences=x==='individual'?this._roomPrefsFor([...this._selected],this._roomPreferences,{fan:this._fan,humidity:this._humidity,passes:this._passes,precision:this._precision}):null;}));
    if(this._roomPreferences){this._roomPreferences=this._roomPrefsFor([...this._selected],this._roomPreferences,{fan:this._fan,humidity:this._humidity,passes:this._passes,precision:this._precision});prefBody.append(this._individualEditor([...this._selected],Object.fromEntries(rooms),this._roomPreferences));}
    else{if(this._mode!=='Mop')prefBody.append(this._segments('Suction',this._options('fan'),this._fan,x=>this._fan=Number(x)));
    if(this._mode!=='Vacuum')prefBody.append(this._segments('Mopping Humidity',this._options('humidity'),this._humidity,x=>this._humidity=Number(x)));
    prefBody.append(this._segments(this._mode==='Vacuum and mop'?'Vacuum & Mop Cycle':'Cleaning cycles',this._cycles(!this._zoneMode&&this._mode==='Vacuum and mop'&&a.individual_room_preferences_enabled===true),this._passes,x=>this._passes=Number(x)));if(!this._zoneMode&&this._mode==='Vacuum and mop'&&a.individual_room_preferences_enabled===true&&this._options('precision').length)prefBody.append(this._segments('Coverage Precision',[[null,'Robot default'],...this._options('precision')],this._precision,x=>this._precision=x),this._el('small','plan-note','Coverage precision and 3× are experimental; test manually first.'));}if(this._customSmart({zone:this._zoneMode,mode:this._mode,room_preferences:this._roomPreferences,precision:this._precision,passes:this._passes})){prefBody.append(this._segments('AI Smart Cleaning (Freo Mind)',[[false,'Off'],[true,'On']],this._smartClean,x=>{this._smartClean=x;}),this._el('small','plan-note','Experimental Flow 2 mapping. Off requests fixed preferences; supervise the first run.'));}else this._smartClean=false;settings.append(prefBody);const prefVisible=configured&&mapEnabled&&!preview&&(this._zoneMode?!!this._zone:!!this._selected.size)&&!running;settings.hidden=!prefVisible;const prefSlot=this._el('div','preferences-slot');prefSlot.append(settings);clean.append(prefSlot);
    const actions=this._el('div','primary');const id=this._config.entity;
    if(!running&&zoneAvailable&&this._zoneMode&&this._zone)actions.append(this._button('Start zone','start',()=>this._call('vacuum','send_command',id,{command:'clean_zone',params:{zone:[...this._zone],grid:[...ma.vector_map.zone_grid],map_id:Number(ma.map_id),mode:this._mode,...(this._mode==='Mop'?{}:{fan:this._fan}),...(this._mode==='Vacuum'?{}:{humidity:this._humidity}),passes:this._passes,experimental_confirmed:true}},`Experimental zone · ${prefSummary.join(' · ')}. Supervise the first run. Start the selected rectangle(s)?${drying?' This may interrupt mop drying.':''}`),!!startBlock));
    if(!running&&zoneAvailable&&this._zoneMode&&this._zone&&a.local_plans_enabled===true&&!a.local_plans_error){
      const edit=this._editingZonePlan&&this._planDraft?.zone;
      actions.append(this._button(edit?'Apply rectangle to plan':'Save zone as plan','action',()=>{
        const area={zone:[...this._zone],zone_grid:[...ma.vector_map.zone_grid],map_id:Number(ma.map_id),
          mode:this._mode,fan:this._fan,humidity:this._humidity,passes:Math.min(2,this._passes)};
        if(edit){const d=this._planDraft;const changed=JSON.stringify([d.zone,d.zone_grid,d.map_id,d.mode])!==JSON.stringify([area.zone,area.zone_grid,area.map_id,area.mode]);Object.assign(d,area);if(changed){d.zone_schedule_confirmed=false;d.enabled=false;}}
        else{this._planDraft={name:'',...area,rooms:[],precision:null,days:[],time:null,enabled:false,allow_mop_drying:true,busy_retry_minutes:0,missed_recovery_minutes:0,zone_schedule_confirmed:false};this._planDraftId=null;}
        this._editingZonePlan=false;this._tab='plans';if(edit&&this._planDraftId!=null)this._planFocus={id:this._planDraftId,editor:true};this._render();
      },!available||(!edit&&(a.local_plans||[]).length>=20)));
    }
    if(trial&&!running&&mapEnabled&&!preview&&this._selected.size){
      if(xPlus){
        const params={map_id:Number(ma.map_id),room_id:Number([...this._selected][0]),experimental_confirmed:true};
        const prompt='Experimental Freo X Plus trial. Vacuum '+selectedNames[0]+' once? Stay nearby and stop the robot if the room or mode is wrong.';
        actions.append(this._button('Vacuum one room','start',()=>this._call('vacuum','send_command',id,{command:'freo_x_plus_vacuum_trial',params},prompt),!!startBlock||this._selected.size!==1));
      }else this._trialControls(clean,actions,a,id,Number(ma.map_id),[...this._selected].map(Number),selectedNames,startBlock);
    }
    if(configured&&!running&&!this._zoneMode&&mapEnabled&&!preview&&this._selected.size)actions.append(this._button('Start selected rooms','start',()=>{const chosen=[...this._selected].map(Number);this._call('vacuum','send_command',id,{command:'clean_rooms',params:{rooms:chosen,map_id:Number(ma.map_id),mode:this._mode,fan:this._fan,humidity:this._humidity,passes:this._passes,...(!this._roomPreferences&&this._precision!=null?{precision:this._precision}:{}),...(this._customSmart({mode:this._mode,room_preferences:this._roomPreferences,precision:this._precision,passes:this._passes})?{smart_clean:this._smartClean===true}:{}),...(this._roomPreferences?{room_preferences:this._roomPrefsFor(chosen,this._roomPreferences,{fan:this._fan,humidity:this._humidity,passes:this._passes,precision:this._precision})}:{})}},`Start ${this._mode.toLowerCase()} in ${chosen.length} selected room(s)?${(this._roomPreferences||this._precision!=null||this._passes===3)?' Experimental room preferences; supervise the first job.':''}${drying?" This may interrupt mop drying.":""}`);},!!startBlock||!this._selected.size));
    if(!running)actions.append(this._iconButton('mdi:home-import-outline','Dock',()=>this._call('vacuum','return_to_base',id),!available||!['cleaning','paused','returning','idle'].includes(state)||state==='docked'));if(actions.childElementCount)clean.append(actions);if(mapEnabled&&!preview&&(this._zoneMode?!!this._zone:!!this._selected.size)&&!running){if(startBlock)clean.append(this._el('div','selection-hint',startBlock));else if(drying)clean.append(this._el('div','selection-hint','Mop drying is active. Starting a clean may interrupt drying.'));}
    const secondary=this._el('div','secondary');
    const pausedDock=paused&&fresh&&['Docked','Charging contact'].includes(a.station_contact);
    const clearPaused=pausedDock&&stopAllowed&&a.can_clear_paused_job===true;
    const stopDock=!pausedDock&&a.stop_and_dock_supported===true;
    const stop=this._iconButton('mdi:stop',stopDock?'Stop & dock':'Stop',()=>stopDock?this._call('vacuum','send_command',id,{command:'stop_and_dock'},'End the cleaning task and return to the dock?'):this._call('vacuum','stop',id,{},'Stop the current cleaning task?'),!stopAllowed);
    if(stopDock)stop.title='End cleaning and return to the dock';
    if(running)stop.classList.add('active-stop');
    if(running&&(cleaning||paused)){const toggle=this._iconButton(paused?'mdi:play':'mdi:pause',paused?'Resume':'Pause',()=>paused?(a.maps_enabled!==false?this._call('vacuum','send_command',id,{command:'resume_cleaning'}):this._call('vacuum','start',id)):this._call('vacuum','pause',id),paused?!resumeAllowed:!pauseAllowed);toggle.classList.add('active-toggle');secondary.append(toggle);}
    if(clearPaused){
      const clear=this._iconButton('mdi:stop-circle-outline','Clear paused job',()=>this._call(
        'vacuum','send_command',id,{command:'clear_paused_job'},
        'End the paused cleaning job? You won’t be able to resume it. No new cleaning will start.'
      ));
      clear.classList.add('active-stop');secondary.append(clear);
    }else if(running||stopAllowed)secondary.append(stop);
    if(!running)secondary.append(this._iconButton('mdi:map-marker-radius','Locate',()=>this._call('vacuum','locate',id),!available));
    clean.append(secondary);
    if(pausedDock)clean.append(this._el('div','selection-hint',clearPaused?
      'The robot is docked with a paused job. Resume it to continue, or clear it and wait for Idle before starting a new clean.':
      'A paused job is blocking new starts at the dock. Check the job in the Narwal app before starting a new clean.'));
    else if(running)clean.append(this._el('small','stamp',stopAllowed?'Room selection and cleaning preferences locked while job is active.':'Waiting for robot status that permits stopping.'));
    const stations=[['wash_entity','mdi:waves','Wash mop'],['dry_entity','mdi:weather-windy','Dry mop'],['wash_and_dry_entity','mdi:water-sync','Wash & dry'],['empty_entity','mdi:delete-outline','Empty dustbin']].filter(([k])=>a.station_controls_enabled!==false&&this._ref(k)&&!(k==='dry_entity'&&flags.single_dry_mop===false));
    const dock=this._el('section','panel');dock.append(this._el('h2','','Base station'));for(const [label,val] of [['Station activity',available?a.station_activity:null],['Station contact',available?a.station_contact:null],['Clean water tank',available?a.clean_water_tank:null],['Dirty water tank',available?a.dirty_water_tank:null],
      ['Station bag',fresh?a.station_bag_status:null],['Dust box',fresh?a.dust_box_state:null]]){if(a.model_profile&&['Clean water tank','Dirty water tank'].includes(label)&&!a.model_profile.observed_status_fields?.includes(label==='Clean water tank'?'clean_water_tank_code':'dirty_water_tank_code'))continue;const item=this._el('div','dock-row');item.append(this._el('span','',label),this._el('strong','',val||'—'));dock.append(item);}const g=this._el('div','station-grid');for(const [k,icon,label] of stations)g.append(this._iconButton(icon,label,()=>this._call('button','press',this._ref(k),{},`${label}?`),!idle||!['Docked','Charging contact'].includes(a.station_contact)||!this._buttonAvailable(this._state(k))));dock.append(g);if(!stations.length)dock.append(this._el('small','','No enabled station controls detected.'));
    const showDock=stations.length>0||!!(a.station_bag_status||a.dust_box_state||a.station_contact||a.station_activity||a.clean_water_tank||a.dirty_water_tank);
    const showHistory=!!this._config.history_entity;
    const showParts=(this._config.maintenance||[]).length>0;
    const settingsItems=Array.isArray(a.settings_entities)?a.settings_entities:[];const showSettings=a.settings_enabled===true||!!a.model_profile;const showPlans=a.local_plans_enabled===true;
    if((this._tab==='dock'&&!showDock)||(this._tab==='history'&&!showHistory)||(this._tab==='maintenance'&&!showParts)||(this._tab==='settings'&&!showSettings)||(this._tab==='plans'&&!showPlans))this._tab='clean';
    if(this._tab!=='clean'){clean.hidden=true;card.append(this._tab==='dock'?dock:this._tab==='history'?this._history():this._tab==='settings'?(()=>{const p=this._robotSettings(settingsItems);p.append(this._about(a));return p;})():this._tab==='plans'?this._plans(a,available,available&&!['Cached','Unavailable'].includes(a.data_freshness)&&(Object.prototype.hasOwnProperty.call(a,'clean_start_block_reason')?!a.clean_start_block_reason:idle)):this._maintenance());}
    const nav=this._el('div','navigation');nav.setAttribute('role','group');nav.setAttribute('aria-label','Narwal dashboard navigation');for(const [key,label,icon] of [['clean','Clean','mdi:robot-vacuum'],['dock','Dock','mdi:home-outline'],['maintenance','Parts','mdi:tools'],['history','History','mdi:history'],['settings','Settings','mdi:cog-outline'],['plans','Plans','mdi:calendar-clock']].filter(([key])=>key==='clean'||(key==='dock'&&showDock)||(key==='maintenance'&&showParts)||(key==='history'&&showHistory)||(key==='settings'&&showSettings)||(key==='plans'&&showPlans))){const b=this._button('', 'nav'+(this._tab===key?' active':''),()=>{this._tab=key;this._render();});const i=this._el('ha-icon');i.setAttribute('icon',icon);i.setAttribute('aria-hidden','true');b.append(i,this._el('span','',label));b.dataset.navKey=key;b.title=label;b.setAttribute('aria-label',label);b.setAttribute('aria-pressed',String(this._tab===key));nav.append(b);}nav.style.setProperty('--nav-count',nav.childElementCount);card.insertBefore(nav,clean);
    if(this._message){const msg=this._el('div','message request-notice');msg.setAttribute('role','status');msg.append(this._el('span','',this._message));if(!this._busy){const close=this._button('×','notice-close',()=>{this._clearMessage();this._render();});close.setAttribute('aria-label','Dismiss message');msg.append(close);}card.append(msg);}
    const style=this._el('style');style.textContent=`:host{display:block;--accent:#7651d6}ha-card.shell{padding:18px;overflow:hidden;color:var(--primary-text-color);background:var(--ha-card-background,var(--card-background-color,#fff));border-radius:22px;font-family:var(--primary-font-family,inherit)}.header,.mapbar,.primary,.secondary,.setting{display:flex;align-items:center;gap:10px}.header{justify-content:space-between}.brand{color:var(--accent);font-size:12px;font-weight:900;letter-spacing:3px}.name{font-size:23px;font-weight:700;margin:5px 0}.status,.stamp,small{color:var(--secondary-text-color);font-size:12px}.battery{display:flex;align-items:center;gap:6px;font-size:17px}.batteryIcon{color:#49a86c}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;text-align:center;background:var(--secondary-background-color,#f4f4f7);border-radius:14px;padding:12px;margin:17px 0}.metrics strong{display:block;font-size:17px;margin-top:5px}.mapbar{margin:12px 0}.mapbar strong{flex:1}.map{background:#f6f7fa;border-radius:18px;overflow:hidden;text-align:center;min-height:100px}.map-image{display:block;position:relative;width:100%;margin:auto;line-height:0}.map-image img{width:100%;height:auto;display:block}.pin{position:absolute;transform:translate(-50%,8px);border:1px solid #7651d6;background:#fff;color:#7651d6;border-radius:50%;width:25px;height:25px;padding:0;font-size:16px;font-weight:700;box-shadow:0 1px 5px #0003}.pin.picked{background:#7651d6;color:white}.pin.restricted{display:none}.stamp{margin-top:7px}.empty{padding:35px 16px;color:#555;line-height:1.5}.chips{display:flex;flex-wrap:wrap;gap:7px}.chip,.action,.link{border:0;border-radius:12px;background:var(--secondary-background-color,#f1f1f5);color:var(--primary-text-color);padding:10px 12px;font:inherit;cursor:pointer}.chip.selected{background:#7651d6;color:white}.link{color:var(--accent);background:none;padding:5px;font-size:12px}.action{display:flex;align-items:center;justify-content:center;gap:5px;font-size:12px;min-height:40px}.action ha-icon{--mdc-icon-size:19px}.settings{margin-top:16px;padding:14px;background:var(--secondary-background-color,#f3f3f6);border-radius:16px}.setting{justify-content:space-between;margin-top:12px;font-size:14px}.setting select{max-width:60%;padding:7px;border:1px solid var(--divider-color,#ddd);border-radius:8px;background:var(--card-background-color,#fff);color:var(--primary-text-color);font:inherit}.primary{margin-top:16px}.start{flex:1;background:#7651d6;color:white;border:none;border-radius:30px;padding:15px;font:inherit;font-weight:700;cursor:pointer}.primary .action{border-radius:25px}.secondary{justify-content:center;margin-top:10px}.secondary .action{flex:1}.station-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:10px}.message{padding:10px;margin-top:12px;font-size:13px;border-radius:10px;background:var(--secondary-background-color,#f1f1f5);overflow-wrap:anywhere}button:disabled{opacity:.45;cursor:not-allowed}button:focus-visible,select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}`;
    style.textContent+=`
:host{--accent:#626fe8;--accent-soft:color-mix(in srgb,var(--accent) 14%,var(--card-background-color,#fff));--surface:var(--secondary-background-color,#f3f4f8)}ha-card.shell{padding:16px;border-radius:26px;background:var(--ha-card-background,var(--card-background-color,#fff));box-sizing:border-box}.header{gap:12px;margin-bottom:14px}.name{font-size:clamp(19px,5vw,26px);letter-spacing:-.6px;line-height:1.12;overflow-wrap:anywhere}.brand{letter-spacing:2px;font-size:10px}.battery{background:var(--surface);border-radius:18px;padding:10px 12px;white-space:nowrap}.activity{display:flex;align-items:center;gap:12px;background:var(--surface);border-radius:20px;padding:12px;position:relative;overflow:hidden}.activity-copy{flex:1;min-width:0}.activity-copy strong{display:block;font-size:16px;margin:3px 0}.activity-copy small{display:block;font-size:10px;letter-spacing:.5px}.activity-copy small+small{margin-top:4px}.orb{height:50px;width:50px;flex:0 0 50px;border-radius:50%;display:grid;place-items:center;background:var(--accent-soft);color:var(--accent);position:relative}.orb ha-icon{--mdc-icon-size:27px}.activity:not(.idle) .orb{background:linear-gradient(145deg,#33438a,#626fe8 70%,#a5d6fa);color:white;box-shadow:0 0 0 3px #626fe824}.dry .orb:before,.wash .orb:before,.emptying .orb:before,.returning .orb:before,.cleaning .orb:before{content:'';position:absolute;inset:-4px;border:2px solid #8eafff;border-radius:50%;animation:halo 2.4s ease-out infinite;pointer-events:none}.dry .orb ha-icon{animation:breeze 1.8s ease-in-out infinite}.wash .orb ha-icon{animation:swirl 3s linear infinite}.cleaning .orb ha-icon,.returning .orb ha-icon{animation:breeze 2s ease-in-out infinite}.emptying .orb ha-icon{animation:empty 1.2s ease-in-out infinite}@keyframes halo{0%{transform:scale(.9);opacity:1}100%{transform:scale(1.22);opacity:0}}@keyframes breeze{0%,100%{transform:translateX(-3px);opacity:.7}50%{transform:translateX(3px);opacity:1}}@keyframes swirl{to{transform:rotate(360deg)}}@keyframes empty{50%{transform:translateY(-3px)}}@media(prefers-reduced-motion:reduce){.orb,.orb:before,.orb ha-icon{animation:none!important}}.percent{color:var(--accent);font-size:19px}.progress{height:6px;background:var(--accent-soft);border-radius:10px;overflow:hidden;margin-top:9px}.progress>div{height:100%;background:linear-gradient(90deg,#626fe8,#83a4f8);border-radius:10px;transition:width .25s}.metrics{background:transparent;border:1px solid var(--divider-color,#e6e7ef);border-radius:20px;margin:14px 0;padding:14px 7px}.metrics>div+div{border-left:1px solid var(--divider-color,#e6e7ef)}.metrics strong{font-size:clamp(13px,3.5vw,19px)}.mapbar{margin:15px 0 9px}.map{border-radius:23px;background:#f6f7fa;border:1px solid #e9eaf2}.pin{border:1.5px solid var(--accent);color:var(--accent);height:27px;width:27px;transform:translate(-50%,8px);font-size:14px}.pin.picked{background:#344283;border-color:white;box-shadow:0 0 0 2px #344283}.stamp{font-size:10px;letter-spacing:.2px}.chips{gap:7px}.chip{border-radius:999px;padding:9px 12px;background:var(--surface);font-size:12px;border:1px solid transparent}.chip.selected{background:var(--accent-soft);color:var(--accent);border-color:var(--accent);font-weight:700}.link{background:var(--accent-soft);border-radius:999px;padding:7px 10px;color:var(--accent);white-space:nowrap}.settings{border-radius:22px;padding:14px;background:var(--surface);margin-top:16px}.mode-tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:12px}.mode-tile{position:relative;display:flex;flex-direction:column;align-items:flex-start;justify-content:space-between;text-align:left;min-height:76px;border:1px solid transparent;border-radius:17px;padding:12px;background:var(--card-background-color,#fff);color:var(--primary-text-color);font:inherit;cursor:pointer;overflow:hidden}.mode-tile strong{font-size:13px;z-index:1}.mode-tile ha-icon{align-self:flex-end;opacity:.65;--mdc-icon-size:29px}.mode-tile.active{background:linear-gradient(145deg,#7784f3,#5c69e5);color:#fff;box-shadow:0 3px 8px #626fe82b}.segment-section{margin-top:14px}.segment-section>small{display:block;font-size:12px;margin-bottom:6px;font-weight:600}.segments{display:flex;flex-wrap:wrap;gap:3px;border-radius:12px;padding:4px;background:var(--card-background-color,#fff)}.segment{min-width:40px;flex:1;border:0;border-radius:9px;padding:9px 5px;background:transparent;color:var(--secondary-text-color);font:inherit;font-size:12px;cursor:pointer}.segment.active{background:var(--accent-soft);color:var(--accent);font-weight:700}.start{background:linear-gradient(115deg,#7887f4,#5d6be6);box-shadow:0 4px 14px #626fe829;min-height:50px}.action{background:var(--surface);border-radius:16px;min-height:43px}.secondary .action{border-radius:22px}.panel{padding:15px 2px 4px}.panel h2{font-size:21px;letter-spacing:-.5px;margin:8px 0 15px}.dock-row,.record,.part{border-bottom:1px solid var(--divider-color,#e5e7eb);padding:15px 4px;display:flex;gap:10px;align-items:center}.dock-row{justify-content:space-between}.dock-row strong{font-size:13px;text-align:right;color:var(--secondary-text-color)}.record{display:flex;flex-direction:column;align-items:flex-start;gap:5px}.record strong{font-size:15px}.history-total{padding:18px;border-radius:20px;background:var(--accent-soft);margin:14px 0}.history-total strong{display:block;font-size:34px;color:var(--accent)}.part>ha-icon{color:var(--accent);--mdc-icon-size:30px}.part-body{flex:1;min-width:0}.part-body strong,.part-body small{display:block}.part-body small{margin-top:5px}.navigation{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin-top:18px;border-top:1px solid var(--divider-color,#e5e7eb);padding-top:9px;gap:4px}.nav{background:none;border:0;color:var(--secondary-text-color);border-radius:14px;display:flex;flex-direction:column;align-items:center;gap:5px;padding:9px 4px;cursor:pointer;font:inherit;font-size:11px}.nav.active{background:var(--accent-soft);color:var(--accent);font-weight:700}.nav ha-icon{--mdc-icon-size:23px}.clean-page[hidden]{display:none!important}`;
    style.textContent+=`
:host{--surface:color-mix(in srgb,var(--card-background-color,#fff) 94%,#8492c9);--accent:#626fe8} .activity{background:linear-gradient(115deg,var(--accent-soft),var(--surface));border:1px solid color-mix(in srgb,var(--accent) 14%,transparent);padding:14px 12px;gap:12px}.activity.idle{background:var(--surface)}.activity-copy strong{font-size:17px}.activity-copy small{letter-spacing:.25px}.activity-copy .progress{margin-top:10px;height:7px}.indeterminate>div{width:35%;animation:waiting 1.8s ease-in-out infinite}@keyframes waiting{0%{transform:translateX(-100%)}100%{transform:translateX(300%)}}.battery{gap:8px;border:1px solid color-mix(in srgb,var(--accent) 12%,transparent);padding:8px 10px}.batteryIcon{--mdc-icon-size:26px;color:#4ca776}.batteryIcon.low{color:#d97706}.batteryIcon.charging{color:#299f69;animation:chargeglow 2.4s ease-in-out infinite}.battery-copy strong,.battery-copy small{display:block}.battery-copy strong{font-size:16px}.battery-copy small{font-size:10px;line-height:1.2;margin-top:3px}@keyframes chargeglow{50%{opacity:.5}}.map{background:#f6f7fa;border-radius:20px}.pin{width:21px;height:21px;font-size:12px;transform:translate(-50%,6px);box-shadow:0 1px 4px #34428322}.pin.picked{width:23px;height:23px}.mapbar .action{background:var(--accent-soft);color:var(--accent);border-radius:999px}.metrics{margin:12px 0;padding:12px 5px}.brand{letter-spacing:2px}.mode-tile{min-height:83px}.chip{padding:8px 11px}.navigation{position:relative}.nav.active{background:var(--accent-soft)}@media(prefers-reduced-motion:reduce){.indeterminate>div,.batteryIcon.charging{animation:none!important}}`;
    style.textContent+=` .clean-target-selector{display:grid;grid-template-columns:1fr 1fr;gap:6px;background:var(--surface);padding:5px;border:1px solid var(--divider-color,#d8dbe5);border-radius:17px;margin:6px 0 10px}.clean-target{display:flex;align-items:center;justify-content:center;gap:7px;min-height:44px;border:1px solid transparent;border-radius:12px;background:transparent;color:var(--primary-text-color);font:inherit;font-weight:600;cursor:pointer;min-width:0;padding:7px 6px}.clean-target.selected{background:#545fd6;color:#fff;box-shadow:0 2px 6px #3339a344;font-weight:700}.clean-target ha-icon{--mdc-icon-size:20px}.clean-target .target-check{--mdc-icon-size:17px;visibility:hidden}.clean-target.selected .target-check{visibility:visible}.clean-target:disabled{opacity:.45;cursor:not-allowed;box-shadow:none}.clean-target:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.room-job-list{display:grid;gap:4px;margin-top:4px}.room-job-row{display:flex;align-items:center;gap:7px;font-size:12px;padding:6px 8px;border-radius:8px;background:var(--surface)}.room-job-row.current{background:var(--accent-soft);color:var(--accent);font-weight:700}.room-job-row ha-icon{--mdc-icon-size:16px}.room-job-row span{flex:1}.room-job-row small{font-size:11px}`;
    style.textContent+=` .room-selection{align-items:flex-start}.room-copy{flex:1;min-width:0;display:grid;gap:5px}.room-summary{line-height:1.45;overflow-wrap:anywhere}.history-record-window{position:relative;max-height:230px;overflow-y:auto;overscroll-behavior-y:contain;scrollbar-gutter:stable;padding-right:5px;box-sizing:border-box}.history-record-window:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:5px}.history-scroll-hint{display:block;margin:8px 0 0}.history-record-window .record:last-child{border-bottom:0}.history-record-window .record:not(:last-child){border-bottom:1px solid var(--divider-color,#e5e7eb)}.active-toggle{background:var(--accent-soft);color:var(--accent);font-weight:700;min-height:46px;border-radius:24px}.active-stop{background:#b83e4b;color:white;font-weight:700;min-height:46px;border-radius:24px}.room-shape[aria-disabled="true"]{cursor:default} .floor-selector{max-width:65%;min-width:0;border:1px solid var(--divider-color,#ccc);border-radius:12px;padding:7px;color:var(--primary-text-color);background:var(--surface)}.layer-options{margin:4px 0 8px;font-size:12px}.layer-options summary{cursor:pointer;color:var(--secondary-text-color);padding:5px}.vector-floor{display:block;width:100%;height:auto;max-height:560px;overflow:visible}.map:has(.vector-floor){padding:8px;box-sizing:border-box}.room-shape{cursor:pointer;transition:opacity .15s,stroke-width .15s}.room-shape[aria-disabled="true"]{cursor:not-allowed}.room-shape:focus-visible{outline:none;stroke:#303e91;stroke-width:1.5}.history-box{border-radius:20px;border:1px solid var(--divider-color,#e5e7eb);padding:14px;margin:12px 0;background:var(--card-background-color,#fff)}.history-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;margin:14px 0}.history-stats>div{min-width:0;padding:0 7px}.history-stats>div+div{border-left:1px solid var(--divider-color,#e5e7eb)}.history-stats strong,.history-stats small{display:block}.history-stats strong{font-size:clamp(14px,4vw,21px);letter-spacing:-.3px;overflow-wrap:anywhere}.history-stats small{font-size:11px;margin-top:4px}.history-nav{display:flex;align-items:center;justify-content:space-between;gap:6px;margin:14px 0}.history-arrow{border:0;background:var(--surface);color:var(--primary-text-color);border-radius:12px;padding:6px 13px;font-size:23px;cursor:pointer}.history-arrow:disabled{opacity:.35;cursor:default}.history-nav strong{font-size:13px;text-align:center}.chart-legend{display:flex;justify-content:center;gap:14px;margin:12px 0 3px;font-size:11px}.chart-legend>span{display:flex;gap:5px;align-items:center}.chart-legend i{width:9px;height:9px;display:inline-block;border-radius:3px;background:#626fe8}.chart-legend i.duration{background:#66cdb6}.history-chart{width:100%;height:auto;color:var(--secondary-text-color,#666);display:block}.history-date{display:block;margin-top:8px}.history-note{display:block;line-height:1.45;margin:10px 4px}.history-box .record:last-child{border:0}`;
    style.textContent+=' [hidden]{display:none!important} .request-notice{display:flex;align-items:center;justify-content:space-between;gap:8px}.notice-close{border:0;background:transparent;color:inherit;font-size:20px;cursor:pointer;padding:2px 7px}';
    style.textContent+=`.individual-room-editor{display:grid;gap:8px;margin-top:12px}.individual-room{border:1px solid var(--divider-color);border-radius:12px;padding:10px;display:grid;gap:8px}.individual-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}.individual-field{display:grid;gap:4px;min-width:0}.individual-field select{width:100%;min-width:0;border:1px solid var(--divider-color);border-radius:8px;background:var(--card-background-color);color:var(--primary-text-color);padding:6px 3px;font:inherit;font-size:12px}.individual-field small{font-size:10px}`;
    style.textContent+=`.compact-preferences{padding:10px 12px;margin-top:12px}.preferences-header{display:flex;align-items:center;gap:10px;justify-content:space-between;width:100%;text-align:left;background:transparent;border:0;padding:3px 0;color:var(--primary-text-color);font:inherit;cursor:pointer}.preferences-copy{flex:1;min-width:0;display:grid;gap:4px}.preferences-copy small{line-height:1.4;font-size:11px;color:var(--secondary-text-color)}.preferences-header ha-icon{color:var(--accent);flex:none}.preferences-body .mode-tile{min-height:60px;padding:9px 10px}.preferences-body .segment-section{margin-top:10px}.preferences-body .mode-tiles{margin-top:9px}.selection-hint{color:var(--secondary-text-color);font-size:12px;line-height:1.4;margin:10px 2px 0}.preferences-header:disabled{cursor:default;opacity:.7}`;
    style.textContent+=`.advanced-setting{display:flex;align-items:center;gap:10px;padding:12px 0;border-bottom:1px solid var(--divider-color,#ddd)}.advanced-setting:last-child{border-bottom:0}.advanced-setting>ha-icon{color:var(--accent);flex:none}.advanced-copy{min-width:0;flex:1;display:grid;gap:4px}.advanced-copy strong{font-size:13px}.advanced-setting select,.advanced-setting input{max-width:45%;min-width:0;padding:8px;border:1px solid var(--divider-color,#ddd);background:var(--card-background-color,#fff);color:var(--primary-text-color);border-radius:9px;font:inherit}.advanced-toggle{border:0;border-radius:18px;background:var(--disabled-color,#aaa);width:42px;height:24px;flex:none;cursor:pointer;padding:3px;text-align:left}.advanced-toggle.on{background:var(--accent)}.advanced-toggle span{display:block;width:18px;height:18px;border-radius:50%;background:white;transition:transform .15s}.advanced-toggle.on span{transform:translateX(18px)}.unknown-switch,.number-setting{display:flex;gap:4px;align-items:center;justify-content:flex-end}.number-setting input{max-width:65px;width:65px}.number-setting .segment{padding:7px}.advanced-setting select:disabled,.advanced-setting input:disabled{opacity:.55}`;
    style.textContent+=`.plan-heading{display:flex;align-items:flex-start;gap:8px}.plan-copy{flex:1;min-width:0;display:grid;gap:6px;overflow-wrap:anywhere}.plan-status{font-size:11px;border-radius:12px;padding:5px 8px;background:var(--card-background-color,#fff);white-space:nowrap}.plan-status.active{color:var(--accent)}.plan-time{font-size:15px;font-weight:600;margin-top:12px}.plan-note{display:block;line-height:1.5;margin-top:8px}.plan-actions{display:flex;flex-wrap:wrap;gap:7px;margin-top:12px}.plans>.start{margin-top:14px;width:100%}.plan-field{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:11px 0}.plan-field input,.plan-field select{box-sizing:border-box;width:55%;min-width:0;padding:8px;border:1px solid var(--divider-color,#ddd);background:var(--card-background-color,#fff);color:var(--primary-text-color);border-radius:8px;font:inherit}.plan-check{display:flex;align-items:center;gap:9px;margin:12px 0}.plan-check input{accent-color:var(--accent);width:18px;height:18px}.plan-form .chips{margin-top:8px}.plan-form .start{padding:10px 15px}.plan-form .chip{padding:7px 10px}`;
    style.textContent+=`.map-tools{display:flex;align-items:center;gap:6px}.auto-map-label{font-size:10px;color:var(--secondary-text-color);white-space:nowrap}.map-tool{width:36px;height:36px;display:grid;place-items:center;padding:0;background:var(--surface);color:var(--accent);border:1px solid color-mix(in srgb,var(--accent) 15%,transparent);border-radius:12px;cursor:pointer}.map-tool ha-icon{--mdc-icon-size:19px}.map-tool:disabled{opacity:.4;cursor:default}.layer-options{border:1px solid var(--divider-color,#e6e7ed);background:var(--surface);border-radius:14px;margin:8px 0 10px;overflow:hidden}.layer-options .layer-heading{width:100%;border:0;background:transparent;font:inherit;cursor:pointer;text-align:left;display:flex;align-items:center;gap:8px;padding:11px 12px;color:var(--primary-text-color);list-style:none}.layer-heading::-webkit-details-marker{display:none}.layer-heading ha-icon{--mdc-icon-size:18px;color:var(--accent)}.layer-count{margin-left:auto;font-size:11px;color:var(--secondary-text-color)}.layer-chevron{transition:transform .2s}.layer-options.is-open .layer-chevron{transform:rotate(180deg)}.layer-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;padding:0 10px 10px}.layer-choice{display:flex;align-items:center;text-align:left;gap:7px;min-height:36px;padding:8px;border:1px solid var(--divider-color,#e6e7ed);border-radius:10px;background:var(--card-background-color,#fff);color:var(--secondary-text-color);font:inherit;cursor:pointer}.layer-choice.selected{background:var(--accent-soft);color:var(--accent);border-color:color-mix(in srgb,var(--accent) 25%,transparent)}.layer-choice ha-icon{--mdc-icon-size:16px;flex:none}.layer-choice span{overflow-wrap:anywhere}.layer-choice:disabled{opacity:.5}@media(prefers-reduced-motion:reduce){.layer-chevron{transition:none}}`;
    style.textContent+=`.preferences-slot{display:flow-root;min-height:0}.preferences-slot[aria-hidden="true"]{pointer-events:none}`;
    style.textContent+=`.layer-body{overflow:hidden;display:flow-root}.layer-body[hidden]{display:none!important}.layer-heading:disabled{cursor:default;opacity:.7}`;
    style.textContent+=`
      .part-image{position:relative;overflow:hidden;flex:0 0 56px;height:44px;border-radius:9px;background:white}
      .part-image img{position:absolute;left:-16px;width:279.6px;height:auto;max-width:none;pointer-events:none}
      .part-image img.cloud-part{inset:0;width:100%;height:100%;object-fit:contain}
      .part-body{overflow-wrap:anywhere}
      .part .progress.low{background:rgba(249,115,22,.18)}
      .part .progress.low>div{background:#f97316;min-width:2px}
      .part .progress.due{background:#dc2626}
      .shell .connection-notice.fault{border-color:var(--error-color,#dc2626);color:var(--primary-text-color)}
      .shell .connection-notice.fault ha-icon{color:var(--error-color,#dc2626)}
    `;
    style.textContent+=` :host{container-type:inline-size}.connection-notice{display:flex;align-items:center;gap:8px;margin-top:8px;padding:10px 12px;background:var(--surface);border:1px solid var(--divider-color);border-radius:12px;color:var(--secondary-text-color);font-size:12px;line-height:1.4}.connection-notice ha-icon{flex:none;--mdc-icon-size:18px;color:var(--warning-color,#b7791f)}.nav{min-height:48px;min-width:0}.map-tool{min-width:44px;min-height:44px}.nav:focus-visible,button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.header>div:first-child{min-width:0}.battery{flex-shrink:0}.metrics>div{min-width:0;overflow-wrap:anywhere}@container (max-width:360px){ha-card.shell{padding:12px}.header{gap:6px}.battery{padding:8px}.map-tools{flex-wrap:wrap;justify-content:flex-end}.auto-map-label{display:none}.individual-fields{grid-template-columns:1fr}.plan-actions .action{min-height:44px}.primary,.secondary{flex-wrap:wrap}}@media (prefers-reduced-motion:reduce){.orb,.orb *,.progress *,.batteryIcon{animation:none!important;transition:none!important}}`;
    style.textContent+=`  .navigation{box-sizing:border-box;display:grid;grid-template-columns:repeat(var(--nav-count),minmax(44px,1fr));grid-template-rows:auto;gap:2px;margin:10px 0 12px;padding:3px;border:1px solid var(--divider-color,#e5e7eb);border-radius:16px;background:var(--surface);overflow-x:auto;overscroll-behavior-x:contain;scrollbar-width:thin;align-items:stretch}.nav{box-sizing:border-box;min-width:44px;min-height:44px;padding:4px 1px;gap:3px;justify-content:center;align-items:center;border:0;border-radius:12px;background:transparent;color:var(--secondary-text-color);font-weight:500;line-height:1.1;white-space:nowrap;transition:background-color .18s ease,color .18s ease,box-shadow .18s ease}.nav span{font-size:10px;line-height:1.2;white-space:nowrap}.nav ha-icon{--mdc-icon-size:19px;flex:none}.nav.active{background:var(--card-background-color,#fff);color:var(--accent);font-weight:700;box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--accent) 22%,transparent),0 1px 2px #0000000b}.nav:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}.nav:disabled{opacity:.55;cursor:default}@media(hover:hover){.nav:not(.active):not(:disabled):hover{background:var(--accent-soft);color:var(--primary-text-color)}}@container(min-width:580px){.nav{flex-direction:row;gap:6px;padding:6px 5px}.nav span{font-size:12px}.nav ha-icon{--mdc-icon-size:20px}}@media(prefers-reduced-motion:reduce){.nav{transition:none!important}}.header{margin-bottom:10px}.activity{padding:10px 12px;gap:10px}.metrics{margin:10px 0;padding:9px}.metrics strong{margin-top:3px}.history-box{padding:11px;margin:8px 0;border-radius:15px}.history-stats{margin:10px 0}.history-nav{margin:9px 0}.history-note{margin:7px 2px}.compact-accordion{border:1px solid var(--divider-color,#e5e7eb);border-radius:14px;margin:7px 0;background:var(--card-background-color,#fff);overflow:hidden}.accordion-heading{display:flex;align-items:center;gap:8px;width:100%;min-height:44px;padding:10px 12px;border:0;background:transparent;color:var(--primary-text-color);font:inherit;text-align:left;cursor:pointer}.accordion-heading:focus-visible{outline-offset:-3px}.accordion-copy{flex:1;min-width:0;overflow-wrap:anywhere}.accordion-copy strong{font-size:13px}.accordion-summary{flex:none;max-width:40%;text-align:right;font-size:11px;overflow-wrap:anywhere}.accordion-chevron{flex:none;--mdc-icon-size:18px;color:var(--accent);transition:transform .24s ease}.compact-accordion.is-open .accordion-chevron{transform:rotate(180deg)}.accordion-body{display:grid;grid-template-rows:0fr;opacity:0;visibility:hidden;transition:grid-template-rows .25s cubic-bezier(.2,.75,.25,1),opacity .2s ease,visibility 0s linear .25s}.compact-accordion.is-open .accordion-body{grid-template-rows:1fr;opacity:1;visibility:visible;transition-delay:0s}.accordion-clip{min-height:0;overflow:hidden}.accordion-inner{padding:0 12px 12px;display:flow-root}.accordion-inner .floor-selector{max-width:100%;width:100%;margin:4px 0 8px}.accordion-inner .history-record-window{max-height:230px}.accordion-inner .advanced-setting:last-child{border-bottom:0}@media(prefers-reduced-motion:reduce){.accordion-body,.accordion-chevron{transition:none!important}}`;
    style.textContent+=`.plan-room-picker{margin:10px 0 12px;min-width:0}.plan-map{margin-top:8px}.plan-map .vector-floor{max-height:320px}.plan-map .room-shape[role=button]{cursor:pointer}.plan-map .room-shape[aria-pressed=true]{filter:saturate(1.15)}.plan-map .room-shape:focus-visible{outline:none;stroke:#626fe8;stroke-width:2}.plan-room-picker .room-selection{margin-top:8px}.pref-select{display:flex;align-items:center;gap:5px;min-width:0;border:1px solid var(--divider-color,#ddd);border-radius:9px;background:var(--card-background-color,#fff);padding:0 5px;color:var(--secondary-text-color)}.pref-select>ha-icon{--mdc-icon-size:17px;flex:none;color:var(--accent);pointer-events:none}.plan-field>.pref-select{box-sizing:border-box;width:55%;flex:none}.individual-field>.pref-select{width:auto}.plan-field .pref-select select,.individual-field .pref-select select{border:0;width:100%;flex:1;min-width:0;background:transparent;padding:8px 2px;color:var(--primary-text-color);font-size:12px}.pref-select select:focus-visible{outline:2px solid var(--accent);outline-offset:-1px;border-radius:6px}.pref-segment{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;white-space:normal;min-width:0;overflow-wrap:anywhere}.pref-segment ha-icon{--mdc-icon-size:18px;flex:none;pointer-events:none}.pref-segment.active ha-icon{color:var(--accent)}@container(max-width:360px){.plan-field>.pref-select{width:58%}.pref-select{gap:3px;padding:0 4px}.pref-select>ha-icon{--mdc-icon-size:15px}.pref-segment ha-icon{--mdc-icon-size:16px}}`;
    style.textContent+=`
.plan-entry.settings{box-sizing:border-box;margin:10px 0;padding:12px 12px 7px;background:var(--card-background-color,#fff);border:1px solid color-mix(in srgb,var(--primary-text-color,#222) 16%,transparent);border-inline-start:3px solid var(--divider-color,#c9cbd3);border-radius:16px;box-shadow:0 2px 6px #0000000b;min-width:0}.plan-entry.is-scheduled{border-inline-start-color:var(--accent)}.plan-entry.is-paused{border-inline-start-color:var(--secondary-text-color,#888)}.plan-entry .plan-heading{gap:8px;align-items:flex-start}.plan-entry .plan-copy{gap:3px}.plan-entry .plan-copy>strong{font-size:15px;line-height:1.3}.plan-entry .plan-copy>small{font-size:12px;line-height:1.35}.plan-entry .plan-status{background:var(--surface);color:var(--secondary-text-color);font-weight:600;font-size:10px;padding:4px 7px;border:1px solid var(--divider-color,#ddd)}.plan-entry .plan-status.active{background:var(--accent-soft);color:var(--accent);border-color:color-mix(in srgb,var(--accent) 20%,transparent)}.plan-entry .plan-time{display:flex;gap:6px;align-items:center;margin:8px 0 0;font-size:13px;line-height:1.35}.plan-entry .plan-time ha-icon{--mdc-icon-size:17px;color:var(--accent);flex:none}.plan-entry .plan-outcome,.plan-entry .plan-warning{display:block;font-size:11px;line-height:1.4;margin:5px 0 0;overflow-wrap:anywhere}.plan-entry .plan-warning{color:var(--primary-text-color);font-weight:600}.saved-plan-actions{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;margin:10px 0 0}.saved-plan-actions.three-actions{grid-template-columns:repeat(3,minmax(0,1fr))}.saved-plan-actions .action{box-sizing:border-box;min-width:0;width:100%;min-height:44px;display:flex;flex-direction:column;gap:3px;padding:5px 1px;border-radius:10px;border:1px solid var(--divider-color,#ddd);background:var(--surface);color:var(--primary-text-color);font-size:11px;line-height:1.1;white-space:nowrap;transition:background .18s,color .18s}.saved-plan-actions .action ha-icon{--mdc-icon-size:17px;flex:none;pointer-events:none}.saved-plan-actions .plan-action-run{color:var(--accent);background:var(--accent-soft);border-color:color-mix(in srgb,var(--accent) 24%,transparent);font-weight:700}.saved-plan-actions .plan-action-delete{color:var(--error-color,#b83e4b);background:color-mix(in srgb,var(--error-color,#b83e4b) 7%,var(--card-background-color,#fff));border-color:color-mix(in srgb,var(--error-color,#b83e4b) 20%,transparent)}.saved-plan-actions .action:focus-visible{outline-offset:-2px}.plan-entry>.compact-accordion{margin:6px 0 0;background:transparent;border:0;border-radius:0;border-top:1px solid var(--divider-color,#ddd)}.plan-entry .accordion-heading{padding:4px 0;min-height:36px;gap:5px;color:var(--secondary-text-color)}.plan-entry .accordion-copy strong{font-size:11px;font-weight:500}.plan-entry .accordion-summary:empty{display:none}.plan-entry .accordion-inner{padding:0 0 5px}.plan-detail-content,.plan-entry .accordion-inner{overflow-wrap:anywhere}.plan-entry .accordion-inner .plan-note{margin-top:5px;font-size:11px;line-height:1.4}.plans>h2+.plan-note{font-size:12px;line-height:1.35;margin:4px 0 10px}@container(min-width:480px){.saved-plan-actions .action{flex-direction:row;gap:5px;font-size:12px}}@media(hover:hover){.saved-plan-actions .action:not(:disabled):hover{background:var(--accent-soft)}.saved-plan-actions .plan-action-delete:not(:disabled):hover{background:color-mix(in srgb,var(--error-color,#b83e4b) 14%,var(--card-background-color,#fff))}}@media(prefers-reduced-motion:reduce){.saved-plan-actions .action{transition:none}}
`;
    style.textContent+=`.plan-entry.is-editing{border-color:color-mix(in srgb,var(--accent) 45%,var(--divider-color,#ddd));border-inline-start-color:var(--accent)}.saved-plan-actions .plan-action-edit[aria-expanded="true"]{color:var(--accent);background:var(--accent-soft);border-color:color-mix(in srgb,var(--accent) 30%,transparent)}.plan-entry>.inline-plan-form{box-sizing:border-box;margin:4px 0 5px;padding:12px 8px 8px;background:var(--surface);border:1px solid var(--divider-color,#ddd);border-radius:12px;min-width:0}.inline-plan-form .plan-form-title{display:block;color:var(--accent);scroll-margin-block:12px}.inline-plan-form .plan-actions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.inline-plan-form .plan-actions>button{min-height:44px;min-width:0}.inline-plan-form .plan-field{flex-wrap:wrap}.inline-plan-form .plan-field>span{min-width:0;overflow-wrap:anywhere}.inline-plan-form .plan-field>input,.inline-plan-form .plan-field>.pref-select{max-width:100%}`;
    // Keep the same outer card element mounted through telemetry updates. Replacing
    // the entire root can invalidate Home Assistant's scroll anchor and focus.
    const existing=this.shadowRoot.querySelector('ha-card.shell');
    const existingStyle=this.shadowRoot.querySelector('style');
    if(existing&&existingStyle){
      const previousMin=existing.style.minHeight, previousSizing=existing.style.boxSizing;
      existing.style.boxSizing='border-box';existing.style.minHeight=`${existing.getBoundingClientRect().height}px`;
      if(existingStyle.textContent!==style.textContent)existingStyle.textContent=style.textContent;
      // Keep the animated status attached to the document. Moving even the
      // same node through replaceChildren restarts CSS animations in browsers.
      const currentStatus=existing.querySelector(':scope > .activity');
      const nextStatus=card.querySelector(':scope > .activity');
      const currentHeader=existing.querySelector(':scope > .header');
      const nextHeader=card.querySelector(':scope > .header');
      if(currentStatus&&nextStatus&&currentHeader&&nextHeader&&
         currentStatus.className===nextStatus.className&&
         currentStatus.querySelector('.orb ha-icon')?.getAttribute('icon')===nextStatus.querySelector('.orb ha-icon')?.getAttribute('icon')){
        if(!currentHeader.isEqualNode(nextHeader))currentHeader.replaceWith(nextHeader);
        this._updateStatus(currentStatus,nextStatus);
        while(currentStatus.nextSibling)currentStatus.nextSibling.remove();
        while(nextStatus.nextSibling)existing.append(nextStatus.nextSibling);
      }else existing.replaceChildren(...card.childNodes);
      existing.style.minHeight=previousMin;existing.style.boxSizing=previousSizing;
    }else this.shadowRoot.replaceChildren(style,card);
    const targetMode=!prefVisible?'hidden':this._preferencesOpen?'open':'collapsed';
    const previousMode=this._prefMode;this._prefMode=targetMode;
    this._prefsMotion=null;
    const reduced=window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    const targetHeight=prefSlot.getBoundingClientRect().height;
    const continuing=oldMotion&&oldMotion.mode===targetMode;
    if(this._tab==='clean'&&!reduced&&oldHeight!==null&&prefSlot.animate&&Math.abs(targetHeight-oldHeight)>1&&(previousMode!==targetMode||continuing)){
      const duration=continuing?Math.max(0,oldMotion.end-performance.now()):260;
      if(duration>0){
        // Keep outgoing controls visible while clipped, but never interactive.
        if(targetHeight<oldHeight){settings.hidden=false;if(oldBodyVisible)prefBody.hidden=false;}
        if(!prefVisible){settings.inert=true;prefSlot.setAttribute('aria-hidden','true');}
        if(!this._preferencesOpen)prefBody.inert=true;
        prefSlot.style.overflow='hidden';
        const motion={mode:targetMode,end:performance.now()+duration};this._prefsMotion=motion;
        prefSlot.style.height=`${oldHeight}px`;void prefSlot.offsetHeight;
        const animation=prefSlot.animate([{height:`${oldHeight}px`},{height:`${targetHeight}px`}],{duration,easing:'cubic-bezier(.2,.75,.25,1)',fill:'both'});
        motion.animation=animation;animation.onfinish=()=>{if(this._prefsMotion!==motion)return;settings.hidden=!prefVisible;prefBody.hidden=!this._preferencesOpen;settings.inert=false;prefBody.inert=false;prefSlot.removeAttribute('aria-hidden');prefSlot.style.overflow='';prefSlot.style.height='';animation.cancel();this._prefsMotion=null;this._flushDeferred();};
      }
    }
    const recordWindow=this.shadowRoot.querySelector('.history-record-window');
    if(recordWindow){
      const rows=recordWindow.children;
      if(rows.length>2)recordWindow.style.maxHeight=`${rows[1].offsetTop+rows[1].offsetHeight}px`;else recordWindow.style.maxHeight='none';
      if(recordScroll?.period===recordWindow.dataset.period)recordWindow.scrollTop=recordScroll.top;
    }
    if(focusedAccordion){const next=[...this.shadowRoot.querySelectorAll('.accordion-heading')].find(b=>b.dataset.accordionKey===focusedAccordion);next?.focus({preventScroll:true});}
    const currentNav=this.shadowRoot.querySelector('.navigation');
    if(currentNav){currentNav.scrollLeft=previousNavScroll;if(focusedNav)[...currentNav.children].find(b=>b.dataset.navKey===focusedNav)?.focus({preventScroll:true});}
    this._restoreScroll(scrollPositions);
    if(this._tab==='plans'&&this._planFocus){
      const focus=this._planFocus;this._planFocus=null;
      const entry=[...this.shadowRoot.querySelectorAll('.plan-entry')].find(e=>e.dataset.planId===String(focus.id));
      const target=entry?.querySelector(focus.editor?'.plan-form-title':'.plan-action-edit');
      if(target){target.focus({preventScroll:true});target.scrollIntoView({block:'nearest',inline:'nearest',behavior:'instant'});}
    }
    this._flushDeferred();
  }
}

const NARWAL_FIELDS={settings_refresh_entity:':station:refresh_settings',map_entity:':map:image',refresh_entity:':station:refresh_map',wash_entity:':station:wash_mop',dry_entity:':station:dry_mop',wash_and_dry_entity:':station:wash_and_dry_mop',empty_entity:':station:empty_dustbin',history_entity:':history:observed_sessions',charging_entity:':live:charging_status',battery_entity:':live:battery_percentage',drying_progress_entity:':live:drying_progress',drying_remaining_entity:':live:drying_remaining',drying_elapsed_entity:':live:drying_elapsed',drying_total_entity:':live:drying_total',freshness_entity:':live:data_freshness'};
function narwalDiscover(registry,entity,states={}){
  const v=registry.find(r=>r.entity_id===entity&&r.platform==='narwal_maintenance'&&r.device_id&&!r.disabled_by&&r.unique_id?.endsWith(':cloud_vacuum'));
  if(!v)return null;
  const prefix=v.unique_id.slice(0,-':cloud_vacuum'.length);
  const peers=registry.filter(r=>r.device_id===v.device_id&&r.platform==='narwal_maintenance'&&!r.disabled_by&&r.unique_id?.startsWith(prefix+':'));
  const result={entity};
  for(const [key,suffix] of Object.entries(NARWAL_FIELDS)){const e=peers.find(r=>r.unique_id===prefix+suffix);if(e&&!NARWAL_BUTTON_FIELDS.includes(key))result[key]=e.entity_id;}
  result.maintenance=peers.filter(r=>r.entity_id.startsWith('sensor.')&&r.unique_id.endsWith(':remaining_percent')).map(r=>{const code=r.unique_id.slice(prefix.length+1,-':remaining_percent'.length);const name=(r.original_name||states[r.entity_id]?.attributes?.friendly_name||r.name||r.entity_id).replace(/ remaining life$/i,'');return {entity:r.entity_id,name,icon:narwalPartIcon(name,code,r.icon,states[r.entity_id]?.attributes?.part_icon)};});
  return result;
}
class NarwalCloudCardEditor extends HTMLElement{
  constructor(){super();this.attachShadow({mode:'open'});this._registry=null;this._loading=false;this._error='';this._config={};}
  setConfig(c){this._config={...c};this._render();}
  set hass(h){this._hass=h;if(!this._registry&&!this._loading&&!this._error)this._load();}
  async _load(){this._loading=true;this._render();try{const result=await this._hass.callWS({type:'config/entity_registry/list'});if(!Array.isArray(result))throw new Error('Unexpected registry response');this._registry=result;}catch(e){this._error='Entity registry could not be read. Use YAML mode to configure manually, or retry with an administrator account.';}finally{this._loading=false;this._render();}}
  _el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
  _emit(config){this._config=config;this.dispatchEvent(new CustomEvent('config-changed',{detail:{config},bubbles:true,composed:true}));this._render();}
  _legacyButtonCount(){return NARWAL_BUTTON_FIELDS.filter(k=>Object.prototype.hasOwnProperty.call(this._config,k)).length+(Array.isArray(this._config.maintenance)?this._config.maintenance.filter(p=>p&&Object.prototype.hasOwnProperty.call(p,'reset_entity')).length:0);}
  _migrateButtons(){const count=this._legacyButtonCount();if(!count)return;const next={...this._config};for(const key of NARWAL_BUTTON_FIELDS)delete next[key];if(Array.isArray(next.maintenance))next.maintenance=next.maintenance.map(({reset_entity,...part})=>part);this._migrationNote=`Removed ${count} saved action button reference(s). Click Save in Home Assistant to persist this change.`;this._emit(next);}
  _apply(id){const found=narwalDiscover(this._registry||[],id,this._hass?.states);if(!found)return;const next={...this._config};for(const k of Object.keys(NARWAL_FIELDS))delete next[k];delete next.maintenance;if(!next.name||next.entity!==id)next.name=this._hass?.states?.[id]?.attributes?.friendly_name?.replace(/ Maintenance Cloud vacuum$/i,'').replace(/ Cloud vacuum$/i,'')||'Narwal Cloud';this._emit({...next,...found});}
  _furnitureEditor(panel){
    if(!this._config.map_entity)return;
    const section=this._el('div',undefined,'summary');section.append(this._el('label','Furniture display'));
    const enabled=this._el('select');for(const [val,label] of [['on','Show by default'],['off','Hide by default']]){const o=this._el('option',label);o.value=val;enabled.append(o);}enabled.value=this._config.show_furniture===false?'off':'on';enabled.onchange=()=>{const next={...this._config,show_furniture:enabled.value==='on'};delete next.furniture_types;this._emit(next);};section.append(enabled,this._el('small','Furniture type and geometry are read automatically from the robot map. Unsupported types use a neutral footprint. No manual assignments are needed.'));
    panel.append(section);
  }
  _render(){const root=this.shadowRoot;if(!root)return;const panel=this._el('div',undefined,'editor');const style=this._el('style',`:host{display:block}.editor{padding:12px 0;display:grid;gap:12px;color:var(--primary-text-color)}label{font-weight:600;display:block}select,input{box-sizing:border-box;width:100%;padding:12px;border:1px solid var(--divider-color,#aaa);border-radius:12px;background:var(--card-background-color,#fff);color:var(--primary-text-color);font:inherit}small{color:var(--secondary-text-color);line-height:1.5}.summary{background:var(--secondary-background-color,#f4f5fa);padding:12px;border-radius:14px;display:grid;gap:7px}.summary div{display:flex;justify-content:space-between;gap:10px;align-items:baseline}.summary span{font-size:12px;color:var(--secondary-text-color);overflow-wrap:anywhere;text-align:right}.summary strong{font-size:12px;min-width:35%}button{border:0;border-radius:12px;background:#626fe8;color:#fff;padding:12px;font:inherit;cursor:pointer}`);panel.append(this._el('label','Narwal Cloud vacuum'));if(this._migrationNote)panel.append(this._el('small',this._migrationNote));const legacyCount=this._legacyButtonCount();if(legacyCount){panel.append(this._el('small',`${legacyCount} saved action button reference(s). These can trigger Watchman warnings for unpressed buttons.`));const migrate=this._el('button','Remove saved action button references');migrate.type='button';migrate.onclick=()=>this._migrateButtons();panel.append(migrate,this._el('small','Uses automatic action button discovery instead. Removes all saved button overrides, including custom ones. Save the card after clicking.'));}if(this._loading)panel.append(this._el('small','Discovering devices and related entities…'));if(this._error){panel.append(this._el('small',this._error));const retry=this._el('button','Retry discovery');retry.onclick=()=>{this._error='';this._load();};panel.append(retry);}if(this._registry){const select=this._el('select');const placeholder=this._el('option','Choose your cloud vacuum');placeholder.value='';select.append(placeholder);const choices=this._registry.filter(r=>r.platform==='narwal_maintenance'&&r.entity_id.startsWith('vacuum.')&&r.device_id&&!r.disabled_by&&r.unique_id?.endsWith(':cloud_vacuum'));for(const r of choices){const option=this._el('option',this._hass?.states?.[r.entity_id]?.attributes?.friendly_name||r.name||r.entity_id);option.value=r.entity_id;select.append(option);}select.value=this._config.entity||'';select.onchange=()=>{if(select.value)this._apply(select.value);};panel.append(select);if(!choices.length)panel.append(this._el('small','No Narwal Cloud vacuum found. In Settings → Devices & services → Narwal – Cloud → Configure, enable live MQTT status and experimental vacuum controls. Save, then reopen this editor. For maps, also enable map and room cleaning.'));if(this._config.entity&&choices.some(x=>x.entity_id===this._config.entity)){const name=this._el('input');name.value=this._config.name||'Narwal Cloud';name.placeholder='Card title';name.onchange=()=>this._emit({...this._config,name:name.value});panel.append(this._el('label','Card title'),name);const reload=this._el('button','Auto-fill all related entities');reload.onclick=()=>this._apply(this._config.entity);panel.append(reload);const summary=this._el('div',undefined,'summary');for(const [key,label] of [['map_entity','Floor map'],['refresh_entity','Map refresh'],['charging_entity','Charging status'],['drying_progress_entity','Drying progress'],['drying_remaining_entity','Drying remaining'],['wash_entity','Wash mop'],['dry_entity','Dry mop'],['wash_and_dry_entity','Wash and dry'],['empty_entity','Empty dustbin'],['history_entity','History'],['settings_refresh_entity','Settings refresh']]){const row=this._el('div');row.append(this._el('strong',label),this._el('span',this._config[key]||(NARWAL_BUTTON_FIELDS.includes(key)?'Automatic (if enabled)':'Not configured')));summary.append(row);}summary.append(this._el('small',`${this._config.maintenance?.length||0} maintenance components configured. Optional features must be enabled in the integration first.`));panel.append(summary);}}this._furnitureEditor(panel);panel.append(this._el('small','Action buttons are discovered at runtime. For each older card, click Remove saved action button references, then Save. Other cards and automations are not modified. Use the code editor for intentional overrides.'));root.replaceChildren(style,panel);}
}
if(!customElements.get('narwal-cloud-card-editor'))customElements.define('narwal-cloud-card-editor',NarwalCloudCardEditor);

if(!customElements.get('narwal-cloud-card'))customElements.define('narwal-cloud-card',NarwalCloudCard);
window.customCards=window.customCards||[];
if(!window.customCards.some(x=>x.type==='narwal-cloud-card'))window.customCards.push({type:'narwal-cloud-card',name:'Narwal Cloud Card',description:'Map, room selection and controls for Narwal - Cloud.',preview:true,documentationURL:'https://github.com/jverret1989/Narwal-Cloud'});
