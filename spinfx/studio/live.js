'use strict';
window.spinLayers=[
 ['Glitter','spark','kick','glitter_mix','Scatter sparks on each new hit.'],
 ['Bass chase','chase','bass','chase_mix','Launch one travelling beam per hit.'],
 ['Voice trail','trail','mid','trail_mix','Draw a fading ribbon that follows the sound.'],
 ['Islands','islands','low','islands_mix','Step through separate pools of light.'],
 ['Full-width pulse','wash','pulse','wash_mix','Flash the entire strip on each hit.']
];
window.spinLive=({meta,recipe,config,chosen,api,note,raw,page,draft,edit,attachPick,syncPick,preview,send,confirm:confirmLayers})=>{
 const $=id=>document.getElementById(id), all=q=>Array.from(document.querySelectorAll(q));
 const put=(id,s)=>{const e=$(id);if(e.textContent!==s)e.textContent=s};
 const btn=(t,fn)=>{const b=document.createElement('button');b.textContent=t;b.onclick=fn;return b};
 const el=(type,text)=>{let e=document.createElement(type);e.textContent=text;return e};
 const bind=(id,f)=>$(id).onclick=async()=>{try{await f()}catch(e){note(e.message)}};
 // Layers belong to the look. Keep each field bound to the current draft so
 // changing outputs or loading a preset never edits an earlier selection.
 const chips=[],layerDefaults=meta.default.focus;
 const memory=new Map();
 const recall=k=>chosen().id+'-'+k;
 const layerArt={
   spark:'M8 2l1.6 5.4L15 9l-5.4 1.6L8 16l-1.6-5.4L1 9l5.4-1.6z M18 11v10m-5-5h10M19 3v4m-2-2h4M5 19v2',
   chase:'M2 16h13l5-4-5-4H8M5 12h10m-13 0h.1',
   trail:'M2 15q3-14 5 0t5-4q2-15 5 0t5-2',
   islands:'M2 16h4v3H2zM10 9h4v10h-4zM18 5h4v14h-4z',
   wash:'M1 12h5l3-7 5 14 3-7h6M2 6v12M22 6v12'
 };
 const keyArt=k=>{
   const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
   svg.setAttribute('viewBox','0 0 24 24');
   svg.setAttribute('aria-hidden','true');
   const line=document.createElementNS(svg.namespaceURI,'path');
   line.setAttribute('d',layerArt[k]);svg.append(line);
   return svg;
 };
 function toggle(k,src){
   const f=draft().focus;
   if(f[k]==='off'){
     f[k]=memory.get(recall(k))||src;
     // Legacy presets keep their full-strength glitter. Start a fresh layer
     // lower to leave some headroom for the other four layers.
     if(k==='spark'&&f.glitter_mix===100&&!memory.has(recall(k)))f.glitter_mix=68;
   }else{memory.set(recall(k),f[k]);f[k]='off'}
   edit();
 }
 const box=(type,cls,text='')=>{const node=el(type,text);node.className=cls;return node};
 function triggerPicker(field,label,name,id){
   const group=box('div','fxChoice'),s=el('select',''),caption=el('label',label);
   caption.htmlFor=s.id=id;
   s.setAttribute('aria-label',name);
   for(const [key,text] of Object.entries(field.options))if(key!=='off')s.add(new Option(key==='spectral'?'Spectrum centre':text,key));
   s.onchange=()=>{draft().focus[field.key]=s.value;edit()};
   group.append(caption,s);attachPick(s);
   return {group,s};
 }
 function detailControl(field,name,owner){
   const {key,label,min,max,step,unit}=field;
   const id='layer-'+key,description=el('small',window.spinHint(field));
   description.id=id+'-hint';
   const control=box('div','fxDetailField');
   const title=name+' · '+label;
   if(field.options){
     const {group,s}=triggerPicker(field,label,title,id);
     group.querySelector('button').setAttribute('aria-describedby',description.id);
     control.append(group,description);owner.append(control);
     return (f,active)=>{s.disabled=!active;s.value=f[key];syncPick(s)};
   }
   const head=box('div','fxDetailHead'),caption=el('label',label),r=el('input',''),n=el('input','');
   const value=box('div','fxDetailValue');
   caption.htmlFor=id;
   Object.assign(r,{type:'range',id,min,max,step});
   Object.assign(n,{type:'number',min,max,step,inputMode:'numeric'});
   r.setAttribute('aria-label',title);n.setAttribute('aria-label',title+' value');
   for(const input of [r,n])input.setAttribute('aria-describedby',description.id);
   const suffix=(unit||'').trim();
   const update=(f,active)=>{
     r.disabled=n.disabled=!active;
     r.value=n.value=f[key];
     window.spinRange(r,r.value+(suffix==='ms'?' ':'')+suffix);
   };
   r.oninput=()=>{draft().focus[key]=+r.value;edit()};
   n.onchange=()=>{
     if(!Number.isFinite(n.valueAsNumber)){n.value=draft().focus[key];return}
     r.value=n.value;
     n.value=r.value;
     if(draft().focus[key]!==+r.value)r.oninput();
   };
   n.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();n.blur()}};
   value.append(n,el('span',suffix));head.append(caption,value);
   control.append(head,r,description);owner.append(control);
   return update;
 }
 for(const [name,k,src,mix,hint] of window.spinLayers){
   const schema=meta.tuning.focus;
   const source=schema.find(f=>f.key===k);
   const settings=schema.filter(f=>f.group===source.group&&f.key!==k&&f.key!==mix);
   const row=box('article','fxLayer'),header=box('div','fxLayerHead');
   row.dataset.layerId=k;row.setAttribute('aria-label',name);
   const b=btn('',()=>toggle(k,src)),state=box('span','fxState');
   b.dataset.fx=k;b.className='fxPower';
   b.setAttribute('aria-label',name);
   b.append(state,box('span','fxTrack'));
   header.append(keyArt(k),el('strong',name),b);
   const info=el('small',hint);info.id='help-'+k;
   b.setAttribute('aria-describedby',info.id);
   const tools=box('div','fxTools');tools.id='fx-tools-'+k;
   b.setAttribute('aria-controls',tools.id);
   const main=box('div','fxParameters');
   const {s,group}=triggerPicker(source,'Trigger',name+' trigger','fx-trigger-'+k);
   const adjust=box('div','layerBlend'),r=el('input',''),v=el('output',''),label=el('label','Blend');
   Object.assign(r,{type:'range',min:0,max:100,id:'blend-'+k});
   r.setAttribute('aria-label',name+' blend');
   r.setAttribute('aria-describedby',info.id);
   r.oninput=()=>{draft().focus[mix]=+r.value;edit()};
   label.htmlFor=r.id;v.setAttribute('for',r.id);
   adjust.append(label,v,r);main.append(group,adjust);
   const detail=box('div','fxDetails'),footer=box('div','fxLayerFoot');
   const heading={spark:'Spark settings',chase:'Beam settings',trail:'Trail timing',islands:'Island count',wash:'Pulse timing'}[k];
   const expand=btn(heading,()=>{
     detail.hidden=!detail.hidden;
     expand.setAttribute('aria-expanded',String(!detail.hidden));
   });
   expand.className='fxExpand';expand.append(box('span','chevron'));
   detail.id='fx-detail-'+k;detail.hidden=true;
   expand.setAttribute('aria-controls',detail.id);expand.setAttribute('aria-expanded','false');
   const stateSync=settings.map(f=>detailControl(f,name,detail));
   const activity=box('span','fxActivity','Activity'),level=box('span','layerMeter');
   level.setAttribute('aria-hidden','true');activity.append(level);footer.append(expand,activity);
   const defaults=Object.fromEntries(settings.map(f=>[f.key,layerDefaults[f.key]]));
   defaults[k]=src;defaults[mix]=k==='spark'?68:layerDefaults[mix];
   const reset=btn('Reset '+name,()=>{
     Object.assign(draft().focus,defaults);
     memory.delete(recall(k));edit();
   });
   reset.className='fxReset';
   reset.setAttribute('aria-label','Reset '+name+' settings and keep it on');
   detail.append(reset);tools.append(main,footer,detail);
   row.append(header,info,tools);$('quickLayers').append(row);
   chips.push({k,src,mix,b,r,v,s,row,hint,level,info,state,tools,stateSync,defaults,reset});
 }
 bind('resetLayers',async()=>{
   const target=draft();
   if(!await confirmLayers('Reset all after-effects?', 'Turn off all five layers and restore their settings in this draft. Your main effect and lit sections stay as they are.', 'Reset after-effects'))return;
   if(draft()!==target)return;
   for(const {k,defaults} of chips){
     for(const key of Object.keys(defaults))target.focus[key]=layerDefaults[key];
     memory.delete(recall(k));
   }
   edit();$('layerPanel').querySelector('summary').focus({preventScroll:true});
   note('After-effects reset in the draft.');
 });
 const colourKeys = meta.tuning.motion.filter(s=>s.group==='Live colour').map(s=>s.key);
 bind('dynReset',()=>{
   const m=draft().motion;
   for (const key of colourKeys) m[key]=meta.default.motion[key];
   edit();
   $('dynamicPanel').querySelector('summary').focus({preventScroll:true});
   note('Dynamic palette reset. Your base colours are unchanged.');
 });
 const paletteModes={off:['Off','Use the original palette.'],ratio:['Ratio','Balance low notes against mids and treble.'],dominant:['Dominant','Track the strongest frequency band, from low to high.'],spectrum:['Spectrum','Let all 16 frequency bands reshape your gradient.'],hue:['Bass','Shift colour with bass strength.']};
 for(const [val,[title]] of Object.entries(paletteModes)){
   const b=btn(title,()=>{draft().motion.reactive_palette=val;edit()});b.dataset.palette=val;$('dynamicModes').append(b)
 }
 for(const [id,key] of [['dynBlend','palette_mix'],['dynGlide','palette_smooth_ms'],['dynLock','palette_lock']]){
   $(id).oninput=()=>{draft().motion[key]=id==='dynLock'?$(id).checked:+$(id).value;edit()}
 }
 let layerHelp='', layerDraft='', layersEnabled=false;
 function describeLayers(held=false,quiet=false){
   const status=held?'Preview paused. Resume to see activity.':
     quiet?'Waiting for sound. Play to see layer activity.':layerHelp;
   put('layerNote',(layersEnabled?status:layerHelp)+layerDraft);
 }
 function sync(changed){
   if(!draft())return;
   let n=0,muted=0,dirty=false;
   const values=draft().focus;
   for(const {k,src,mix,b,r,v,s,row,hint,info,level,state,tools,stateSync,defaults,reset} of chips){
     const active=values[k]!=='off',noGaps=k==='spark'&&values.scope==='gaps'&&values.span===100;
     const silent=active&&(!values[mix]||noGaps);
     if(silent)muted++;else if(active)n++;
     dirty ||= Object.keys(defaults).some(key=>values[key]!==layerDefaults[key]);
     row.classList.toggle('mutedLayer',silent);
     put(info.id,!active?hint:!values[mix]?'Muted at 0%. Raise Blend to see this layer.':
       noGaps?'Muted. Choose Whole strip in Spark settings, or reduce Lit width in Advanced to create gaps.':hint);
     level.style.setProperty('--level','0');
     row.classList.toggle('enabled',active);
     b.setAttribute('aria-pressed',String(active));
     if(state.textContent!==(active?'On':'Off'))state.textContent=active?'On':'Off';
     tools.hidden=!active;
     s.disabled=!active;s.value=active?values[k]:memory.get(recall(k))||src;syncPick(s);
     r.disabled=!active;r.value=values[mix];v.textContent=r.value+'%';window.spinRange(r,v.textContent);
     for(const syncField of stateSync)syncField(values,active);
     reset.disabled=!active||Object.keys(defaults).every(key=>values[key]===defaults[key]);
   }
   $('resetLayers').disabled=!dirty;
   put('layerCount',muted?(n?n+' on · ':'')+muted+' muted':n?n+' on':'Off');
   const location=draft().strips?.length?' on the first strip':'';
   layersEnabled=n>0;
   layerHelp=n?'Bars show activity before blending'+location+'.':
     muted?'Check the muted layers below.':'Turn on a layer or stack all five.';
   layerDraft=changed?' Use Apply look to send changes.':'';
   describeLayers();
   let m=draft().motion;
   for(const b of $('dynamicModes').children)b.setAttribute('aria-pressed',String(b.dataset.palette===m.reactive_palette));
   const [name,hint]=paletteModes[m.reactive_palette]||paletteModes.off;
   const enabled=m.reactive_palette!=='off',dynamic=enabled&&m.palette_mix>0;
   const o=draft(),warnings=[];
   if(!['rgb','rgbw'].includes(o.mode))warnings.push('This output uses a white-only profile.');
   if(o.style.tint===100)warnings.push('Duotone replaces the base effect colours.');
   if(o.finish.saturation===0)warnings.push('Saturation is zero. The base effect is greyscale.');
   if(o.composition?.layers?.some(l=>l.colour==='fixed'&&!l.mute&&l.opacity))warnings.push('Fixed-colour layers keep their own colours.');
   if(dynamic&&!m.palette_lock)warnings.push(name+' can replace up to '+m.palette_mix+'% of your palette. Select Keep my colours to stay within it.');
   $('paletteNotice').hidden=!warnings.length;
   put('paletteNotice',warnings.join(' '));
   $('dynReset').disabled=!colourKeys.some(key=>m[key]!==meta.default.motion[key]);
   put('dynLockState',m.palette_lock?'On':'Off');
   $('dynLockState').classList.toggle('active',m.palette_lock);
   $('dynControls').hidden=!enabled;
   $('dynView').hidden=!dynamic;
   $('dynRamp').style.background='';
   put('dynamicState',enabled&&!dynamic?name+' · 0%':name);
   put('dynHelp',!enabled?'The selected palette stays in use. Choose a mode to let sound change it.':
     !dynamic?'Raise Colour blend to make the palette react.':
     hint+(m.palette_lock?' Colours move along your gradient.':' Select Off to use the original palette.'));
   $('dynBlend').value=m.palette_mix;$('dynGlide').value=m.palette_smooth_ms;$('dynLock').checked=m.palette_lock;
   window.spinRange($('dynBlend'),m.palette_mix+'%');
   window.spinRange($('dynGlide'),m.palette_smooth_ms+' ms');
   put('blendValue',m.palette_mix+'%');put('glideValue',m.palette_smooth_ms+' ms');
 }
 bind('fiveSignal',recipe);
 const signals=['beat','downbeat','transient','loudness','spectrum'];
 const meters=signals.map((id,i)=>{
   let wrap=el('div',''),title=el('b',id[0].toUpperCase()+id.slice(1)),value=el('strong','—'),source=el('small','Waiting'),g=el('div','');
   let bars=Array.from({length:i===4?16:1},()=>el('i',''));g.append(...bars);
   wrap.append(title,value,g,source);$('musicMeters').append(wrap);
   return {id,bars,value,source,light:all('#goMusic i')[i]}
 });
 function music(f){
   let data=f.music||{};
   for(const {id,bars,value,source,light} of meters){
     let v=data[id]||0;
     source.textContent=data.source?.[id]||'Waiting';
     value.textContent=id==='spectrum'?'16 bands':id==='loudness'?Math.round(v*100)+'%':String(data.counts?.[id]||0);
     bars.forEach((bar,i)=>bar.style.setProperty('--v',Array.isArray(v)?v[i]:v));
     if(light)light.style.opacity=.22+(Array.isArray(v)?Math.max(...v):v)*.78
   }
   put('liveBpm',data.bpm?Math.round(data.bpm)+' BPM':'— BPM');
   put('quickBpm',data.bpm?Math.round(data.bpm)+' BPM':'Beat');
   const a=f.audio;
   put('liveSource',a.source==='idle'?'Waiting for sound':(a.source==='sendspin'?'Sendspin':a.source==='tab'?'Browser tab':a.source)+' · '+(data.bpm?'Tempo confidence '+Math.round(100*data.confidence)+'%':'Finding tempo'));
   put('cxLive',a.synced?'Synchronized':a.connected?'Connecting':'Idle');
   put('cxPlayer',config().audio.name+' · '+(a.group_name&&a.group_name!==config().audio.name?a.group_name:'Check the group in Music Assistant')+' · '+(config().audio.visualizer?'Music timing requested':'Local music analysis'));
 }
 const jump=(id,where,open=false)=>{page(where);const t=$(id);if(open)t.open=true;t.scrollIntoView({block:'center'})};
 for(const k of ['goLive','goMusic','cxOpenLive','showLink'])bind(k,()=>{
   page('live');
   if(k==='goLive'||k==='showLink') window.spinWorkspace?.('booth');
 });
 for(const k of ['goTiming','cxTiming'])bind(k,()=>{jump('visualizer','audio');$('visualizer').focus({preventScroll:true})});
 for(const [k,t] of [['connectMap','pixelEditor'],['connectBridge','nativeMode'],['connectCheck','wiPanel']])bind(k,()=>{
   if(chosen().protocol!=='wled'){page('lights');note('Choose a WLED output first.');return}
   jump(t,'lights',true);if(t==='pixelEditor'){const d=$(t).querySelector('details');if(d)d.open=true}
 });
 let bridge,bridgeBusy=false;
 bind('sendNative',async()=>{
   if(bridgeBusy||bridge?.id!==chosen().id)return;
   bridgeBusy=true;
   try{
     const r=await fetch('api/outputs/'+chosen().id+'/audio-sync',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({active:!bridge.active,revision:config().revision})});
     if(!r.ok)throw Error((await r.text()).slice(0,145));
     const result=await r.json();note(result.active?'Audio bridge started':'Audio bridge stopped')
   }finally{bridgeBusy=false}
 });
 function native(tx){
   let a=tx.audio_sync;
   bridge=a?{...a,id:tx.id}:null;
   const match=$('host').value.trim()===chosen().host;
   $('sendNative').disabled=bridgeBusy||!a||(!a.active&&(!chosen().native||!match));
   put('sendNative',a?.active?'Stop audio bridge':'Start audio bridge');
   put('bridgeState',a?.active?[a.state,a.source,a.packets+' packets',a.error].filter(Boolean).join(' · '):'Off · UDP 11988 · One receiver')
 }
 let queue=[],mode='manual',choices,owner='',running=false,busy=false,queued=null;
 const library=()=>new Map([['current','Current saved look'],...Object.keys(config().presets).map(k=>['user:'+k,k]),...Object.keys(meta.starters).map(k=>['starter:'+k,k+' · Starter'])]);
 const number=(id,lo,hi)=>Math.max(lo,Math.min(hi,Math.round(+$(id).value||0)));
 const spec=()=>({mode,queue:mode==='manual'?queue.slice(0,2):queue.slice(),count:number('cueCount',1,256),fade:number('cueFade',0,5000),
  mix:+$('positionAB').value,colour:$('cueColour').value,intensity:+$('cueLevel').value,adaptive:$('adaptiveRate').checked});
 const listKey=()=>'spinfx.live.v1.'+chosen().id;
 function loadSet(s){
   if(!s||!Array.isArray(s.queue)||s.queue.length<2||s.queue.length>12||s.queue.some(k=>!choices.has(k)))return false;
   if(!['manual','auto','beats','bars','seconds'].includes(s.mode)||!['own','keep','ratio','dominant','spectrum'].includes(s.colour))return false;
   queue=s.queue.slice();mode=s.mode;
   $('cueCount').value=s.count;$('cueFade').value=s.fade;$('positionAB').value=s.mix;$('cueColour').value=s.colour;
   $('cueLevel').value=s.intensity;$('adaptiveRate').checked=!!s.adaptive;
   if(!['manual','auto'].includes(mode))$('cueUnit').value=mode;
   return true
 }
 function getSaved(){try{return JSON.parse(localStorage.getItem(listKey())||'[]').filter(s=>typeof s?.name==='string').slice(0,20)}catch{return []}}
 function saved(){
   const block=$('savedSets');block.replaceChildren();
   let sets=getSaved();
   if(!sets.length){block.append(el('small','Save set keeps the deck choices on this browser. It won’t start a show.'));return}
   block.append(el('small','Saved on this browser'));
   sets.forEach(({name,show},i)=>{
     const b=btn(name,()=>{if(loadSet(show)){layout();preview()}else note('A preset is missing. Choose a new look.')});
     const x=btn('×',()=>{if(!confirm('Remove “'+name+'” from this browser?'))return;sets.splice(i,1);localStorage.setItem(listKey(),JSON.stringify(sets));saved()});
     x.setAttribute('aria-label','Remove set '+name);const row=el('div','');row.append(b,x);block.append(row)
   })
 }
 bind('saveSet',()=>{
   let name=prompt('Name this lighting set')?.trim();if(!name)return;
   if(name.length>48)throw Error('Use up to 48 characters.');
   const sets=getSaved(),match=sets.findIndex(s=>s.name===name);
   if(match>=0){if(!confirm('Replace this saved set?'))return;sets.splice(match,1)}
   if(sets.length>=20)throw Error('Remove a set first. This browser holds up to 20.');
   sets.unshift({name,show:spec()});localStorage.setItem(listKey(),JSON.stringify(sets));saved()
 });
 function levelReadout(){
   const level=$('cueLevel');
   put('levelTxt',level.value+'%');
   window.spinRange(level,level.value+'%');
 }
 function crossfadeReadout(){
   const fader=$('positionAB');
   window.spinRange(fader,(100-fader.value)+'% A, '+fader.value+'% B');
 }
 function layout(){
   const manual=mode==='manual',auto=mode==='auto';
   $('abFader').hidden=!manual;$('djOptions').hidden=manual;
   $('cueUnit').parentElement.hidden=auto;put('countText',auto?'Min beats':'Length');
   put('modeInfo',manual?'Blend two animated designs. Slide towards the look you want.':auto?'After the minimum beats, change on a downbeat or energy shift. After eight more beats, take the next beat.':'Play saved looks in order. The clock pauses through silence. Missing cues hold the current look.');
   levelReadout();crossfadeReadout();
   for(const b of all('[data-clock]'))b.setAttribute('aria-pressed',String(b.dataset.clock===(manual||auto?mode:'beats')));
   const rows=$('lvRows');rows.replaceChildren();
   spec().queue.forEach((key,i)=>{
     const row=el('div',''),n=manual?'AB'[i]:String(i+1).padStart(2,'0');
     row.append(el('b',n));const s=el('select','');s.setAttribute('aria-label','Look '+n);
     for(const [id,title] of choices)s.add(new Option(title,id));
     s.value=key;s.onchange=()=>{queue[i]=s.value;preview()};
     row.append(s);rows.append(row);attachPick(s);
     if(!manual){
       const up=btn('↑',()=>{[queue[i-1],queue[i]]=[queue[i],queue[i-1]];layout();preview()});
       up.disabled=!i;up.setAttribute('aria-label','Move look '+n+' earlier');
       const del=btn('×',()=>{queue.splice(i,1);layout();preview()});del.disabled=queue.length<3;del.setAttribute('aria-label','Remove look '+n);
       row.append(up,del);
     }
   });
   $('addCue').disabled=queue.length>=12;
   put('lvNote',chosen().strips?.length?'Mixer controls the first strip. Other strips keep their saved look.':'Uses saved designs and the output’s brightness. Save your Studio draft if you want it here.');
   lock()
 }
 function enter(){
   choices=library();let id=chosen().id;
   if(owner!==id||!queue.length||queue.some(k=>!choices.has(k))){
     owner=id;running=false;mode='manual';queue=['current','starter:Soft focus'];$('positionAB').value=0;
     $('cueLevel').value=100;$('cueColour').value='own';$('adaptiveRate').checked=false
   }
   put('lvName',chosen().name);saved();layout()
 }
 function lock(){
   const o=chosen();
   for(const e of all('#mixModes button,#lvRows button,#lvRules input,#lvRules select,#djOptions input,#djOptions select,#savedSets button,#addCue')){
     if(running||busy){if(!e.disabled){e.disabled=true;e.dataset.frozen='1'}}
     else if(e.dataset.frozen){e.disabled=false;delete e.dataset.frozen}
   }
   $('startSet').hidden=running;$('stopSet').hidden=!running;
   $('startSet').disabled=busy||!o.enabled||o.protocol!=='wled'||o.native;
   $('stopSet').disabled=busy;
   put('lvState',running?'Live on '+o.name+'. End show restores the saved look. The show keeps running if you close this tab.':
      o.native||o.protocol!=='wled'?'Preview only. Live mixing needs WLED direct mode.':o.enabled?'Preview only. Run on output to take control.':'Preview only. Start output first to run a show.');
 }
 for(const b of all('[data-clock]'))b.onclick=()=>{mode=b.dataset.clock==='beats'?$('cueUnit').value:b.dataset.clock;layout();preview()};
 $('cueUnit').onchange=()=>{mode=$('cueUnit').value;layout();preview()};
 for(const id of ['cueCount','cueFade','cueColour','cueLevel','adaptiveRate'])$(id).onchange=()=>{
   if(id==='cueCount')$('cueCount').value=spec().count;
   if(id==='cueFade')$('cueFade').value=spec().fade;
   preview()
 };
 $('cueLevel').oninput=levelReadout;
 bind('addCue',()=>{if(queue.length<12){queue.push([...choices.keys()].find(k=>!queue.includes(k))||'current');layout();preview()}});
 const perform=(action,opts={},id=chosen().id)=>api('performance/'+id,{action,revision:config().revision,...opts});
 async function control(action){
   const id=chosen().id;busy=true;lock();
   try{let res=await perform(action,action==='start'?{show:spec()}:{},id);
     if(id===chosen().id){running=res.active;note(running?'Live show started':'Saved look restored');preview()}
   }finally{busy=false;lock()}
 }
 bind('startSet',()=>control('start'));bind('stopSet',()=>control('stop'));bind('quickStop',()=>control('stop'));
 bind('nextCue',async()=>{if(running)await perform('next');else send({next:true})});
 let pending=false,loadedSpec=null;
 async function fade(){
   crossfadeReadout();const mix=+$('positionAB').value;send({fade:mix});
   if(!running)return;
   queued={id:chosen().id,mix};
   if(pending)return;
   pending=true;
   try{while(queued){const item=queued;queued=null;
     if(item.id===chosen().id&&running)await perform('fade',{mix:item.mix},item.id)
   }}catch(e){note(e.message)}finally{pending=false}
 }
 $('positionAB').oninput=fade;bind('soloA',()=>{$('positionAB').value=0;return fade()});bind('soloB',()=>{$('positionAB').value=100;return fade()});
 function paint(bytes,rows){
   const c=$('liveStrip'),ctx=c.getContext('2d'),n=bytes.length/3;
   ctx.clearRect(0,0,c.width,c.height);if(!n)return;
   const h=c.height/rows,w=c.width*rows/n;
   for(let i=0;i<n;i++){
     const k=i*3;ctx.fillStyle='rgb('+bytes[k]+','+bytes[k+1]+','+bytes[k+2]+')';
     ctx.fillRect(Math.floor((i%(n/rows))*w),Math.floor(i*rows/n)*h,Math.ceil(w),Math.ceil(h))
   }
 }
 function read(f,where,held){
   if(where==='studio'&&!f.compact&&!$('style').hidden){
     if($('dynamicPanel').open&&f.preview_palette&&!$('dynView').hidden&&(!held||!$('dynRamp').style.background)){
       const colours=f.preview_palette.map(c=>'rgb('+c.join(',')+')');
       $('dynRamp').style.background='linear-gradient(90deg,'+colours.join(',')+')';
     }
     if($('layerPanel').open){
       describeLayers(held,!f.audio.playing&&!f.input.some(x=>x>0));
       for(const {k,level,r} of chips){
         if(r.disabled)continue;
         const peak=f.layer_levels?.[k]||0;
         level.style.setProperty('--level',held?'0':String(Math.sqrt(peak)));
       }
     }
   }
   const o=chosen(),tx=f.outputs.find(x=>x.id===o.id)||{},active=tx.performance;
   if(where==='live'||where==='studio'||where==='connectors')music(f);
   if(where==='lights')native(tx);
   $('showBanner').hidden=!active||where==='live';
   if(active)put('showStatus','Show running · '+o.name);
   if(where!=='live')return;
   if(!busy){
     const ended=running&&!active;
     running=!!active;
     const signature=running?JSON.stringify([o.id,{...active.spec,mix:0}]):null;
     if(signature!==loadedSpec){
       loadedSpec=signature;
       if(running&&active.spec&&loadSet(active.spec))layout();
     }
     if(active?.mode==='manual'&&!pending&&!queued&&!$('positionAB').matches(':active')){
       if(+$('positionAB').value!==active.spec.mix){$('positionAB').value=active.spec.mix;crossfadeReadout()}
     }
     if(ended)preview()
   }
   lock();
   const s=active||f.performance;
   if(!s){
     paint([],1);put('lvPreviewTitle','Input preview');put('lvPos','—');
     put('lvCue','Choose available looks for the preview.');return
   }
   put('lvPreviewTitle',active?'Live output':'Input preview');
   const pix=active?f.tx:f.pixels;
   paint(pix?raw(pix):[],active?(f.tx_rows||1):f.rows);
   put('lvPos',s.mode==='manual'?(100-s.position)+'% A  /  '+s.position+'% B':String(s.index+1)+' / '+(active?.spec?.queue?.length||queue.length));
   put('lvCue',!f.music?.loudness&&!f.input.some(x=>x>.01)?'Waiting for sound':s.mode==='manual'?'A / B · '+(active?'Live':'Preview only'):s.reason+' · '+s.units+' '+(s.mode==='auto'?'beats':s.mode)+(s.adaptive?' · Adaptive rate':''));
   [...$('lvRows').children].forEach((r,i)=>r.classList.toggle('nowCue',s.mode!=='manual'&&i===s.index));
 }
 return {enter,spec,read,toggle,sync}
};
