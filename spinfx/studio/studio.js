'use strict';
(() => {
  const $ = (id) => document.getElementById(id),
    all = (s) => Array.from(document.querySelectorAll(s));
  const node = (type, text, cls) => {
    const e = document.createElement(type);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
  const txt = (id, s) => {
    if ($(id).textContent !== String(s)) $(id).textContent = s;
  };
  const paintRange = window.spinRange;
  const clone = (x) => JSON.parse(JSON.stringify(x));
  const icons = {
    pen:'M4 16L16 4a2.8 2.8 0 0 1 4 4L8 20l-5 1zM14 6l4 4M12 20h9',
    spark:'M9 3l1.6 6.4L17 11l-6.4 1.6L9 19l-1.6-6.4L1 11l6.4-1.6ZM19 3v5m-2.5-2.5h5M19 15v6m-3-3h6',
    bluetooth: 'M6 6l12 12-6 4V2l6 4L6 18',
    openlink: 'M7 17 18 6M8 6h10v10',
    screen: 'M3 4h18v13H3z M8 21h8 M12 17v3',
    grid: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
    down: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
    up: 'M12 15V3m5 5-5-5-5 5M4 15v5h16v-5',
    expand: 'M3 9V3h6M15 3h6v6M3 15v6h6M15 21h6v-6',
    collapse: 'M9 3v6H3M21 9h-6V3M3 15h6v6M15 21v-6h6',
    more: 'M5 12a1 1 0 1 1 0 .1M12 12a1 1 0 1 1 0 .1M19 12a1 1 0 1 1 0 .1',
    swap: 'M3 8h18l-4-4M21 16H3l4 4',
    rotate: 'M20 11a8 8 0 1 0-2 7M20 4v7h-7',
    shuffle: 'M3 6h3c5 0 6 12 12 12h3m-3-3 3 3-3 3M3 18h3c2 0 3-2 4-3M14 9c1-2 2-3 4-3h3l-3-3m3 3-3 3',
    save: 'M5 4a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v17l-7-5-7 5z',
    layers: 'M2 8L12 3l10 5-10 5z M2 12l10 5 10-5M2 16l10 5 10-5',
    wave: 'M3 10v4M7 5v14M12 2v20M17 6v12M21 9v6',
    pulse: 'M2 12h4l4-9 4 18 4-9h4',
    lamp: 'M9 18h6M10 22h4M8 15c0-3-3-3-3-7a7 7 0 0 1 14 0c0 4-3 4-3 7Z',
    settings: 'M3 6h5m4 0h9M3 18h9m4 0h5M8 4h4v4H8zM12 16h4v4h-4z',
    power: 'M12 2v9M6.6 5.4a9 9 0 1 0 10.8 0',
    pause: 'M8 5v14M16 5v14',
    play: 'M7 4v16l13-8z',
    heart: 'M12 21 3 12C-3 4 7-1 12 6 17-1 27 4 21 12Z',
    search: 'M16 16l5 5M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0',
    undo: 'M3 10h12a6 6 0 0 1 0 12h-4M9 4l-6 6 6 6',
  };
  function icon(t) {
    return (
      '<svg viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
      icons[t] +
      '"/></svg>'
    );
  }
  all('[data-icon]').forEach((e) => (e.innerHTML = icon(e.dataset.icon)));
  const palettes = {
    'Blue Hour': ['#14135c', '#2952db', '#718dff', '#a2ddff', '#ffbf9e'],
    'Radio City': ['#420771', '#f94390', '#ff815f', '#fdbf34', '#fffba5'],
    'Mint Glass': ['#072349', '#087691', '#15e3c0', '#80ffd9', '#fbffcb'],
    'Hot Steel': ['#40131b', '#9d1e23', '#ff5533', '#ffd586', '#fffce3'],
    Blacklight: ['#25022e', '#5808c0', '#7148fd', '#ab83ff', '#ef52fc'],
    'Laser Lime': ['#103745', '#007d68', '#42b852', '#cfff39', '#ffffbc'],
    'Solar Wind': ['#26256d', '#1860db', '#008cf9', '#20eddd', '#fffdf4'],
    'Rose Quartz': ['#480f39', '#b73568', '#f46ca9', '#ffacbb', '#ffecd1'],
    Afterglow: ['#6352ff', '#bf60ff', '#ff719c', '#ffa070', '#ffeca9'],
    Glacier: ['#105dc9', '#36baff', '#86ffef', '#9c99ff', '#c653ef'],
    Citrus: ['#ec335c', '#ff648e', '#ff9156', '#ffe8ac', '#ff501f'],
    Ultraviolet: ['#2353ff', '#7649ff', '#bd5dff', '#f396ea', '#ffc589'],
    Lagoon: ['#00b987', '#23dfba', '#f9ea99', '#76bfff', '#1c65ef'],
    Electric: ['#fa4759', '#f241cb', '#ac78ff', '#3c85ff', '#65e5ff'],
    Linen: ['#fff1c9', '#fffbe5', '#fffafa', '#f9faff', '#daeaff'],
    Spectrum: ['#ff3152', '#ffcb27', '#45e96c', '#22bcff', '#a04eff'],
  };
  const paletteCollection = Object.fromEntries(Object.keys(palettes).map(k=>[k,'Studio']));
  for(const [group,tones] of Object.entries(window.spinColours)) for(const [key,stops] of Object.entries(tones)){
    palettes[key]=stops.split(' ').map(c=>'#'+c);
    paletteCollection[key]=group;
  }
  let paletteGroup='All';
  const profiles = {
    rgb: 'RGB',
    rgbw: 'RGBW · extract',
    white: 'White · equal RGB',
    w: 'White · W only',
    warm: 'Warm · R bias',
    neutral: 'Neutral · G bias',
    cool: 'Cool · B bias',
  };
  const helps = {
    rgb: 'Three-channel colour. Use this for most RGB strips and WLED panels.',
    rgbw: 'Four channels. Extracts the shared part of RGB into W. Requires RGBW support.',
    white:
      'Converts every colour to brightness and sends equal R, G and B. Useful for automatic white extraction.',
    w: 'Uses only the fourth channel of an RGBW strip. Requires an explicit W channel.',
  };
  let cfg,
    meta,
    draft,
    active,
    filter = 'LED strip',
    ws,
    held = matchMedia('(prefers-reduced-motion: reduce)').matches,
    screen = 'trail',
    history = [],
    last,
    selectPage = 'studio',
    noteId,
    stream,
    ctx,
    timer,
    changed = false,
    saving = false,
    latestInfo,
    receivedAt = 0,
    warning = false;
  let deep = false,
    compareSaved = false,
    section = '',
    deviceDraft,
    analysisDraft;
  let liveDeck, creator, mixer, strips, advancedBefore=null;
  const composed = o=>!!o?.composition?.layers?.length;
  const myKey = name=>'custom:'+name;
  function descriptor(o,title){
    if(!composed(o)) return meta.effects.find(e=>e.id===o.effect);
    const recipe=o.composition,name=title||recipe.name,parts=recipe.layers;
    const options=meta.composer.options;
    const describeSource=source=>{
      if(source==='all')return 'Studio mix';
      if(!source.startsWith('mix:'))return options.source[source];
      const mask=Number(source.slice(4));
      return mask===511?'All nine':mixNames.filter((_,i)=>mask & (1<<i)).join(' + ');
    };
    return {id:myKey(name),name,category:'Creator',layout:recipe.layout,user:o,
      description:parts.filter(l=>!l.mute).map(l=>describeSource(l.source)+' → '+options.kind[l.kind]).join(' · ')||'All layers muted'};
  }
  const personal=()=>Object.entries(cfg.presets).filter(([_,p])=>composed(p)).reverse().map(([n,p])=>descriptor(p,n));
  const artFor=e=>e.user ? window.spinLayerArt(e.user) : window.ART[e.id];
  function syncMixer(){
    if(mixer)mixer.sync(cfg,meta.effects,meta.tuning.detail_defaults,active);
  }
  function selectRoom(id){
    if(!cfg.outputs.some(o=>o.id===id))return;
    if(id!==active){
      $('target').value=id;
      $('target').dispatchEvent(new Event('change'));
      syncPick($('target'));
    }
    if(active===id)$('deviceEditor').scrollIntoView({block:'start'});
  }
  async function applyRoomMix(changes,revision){
    if(revision!==cfg.revision||warning)throw Error('The project changed. Reload before adjusting the mix.');
    const next=clone(cfg), updated=changes.find(c=>c.id===active);
    for(const c of changes){
      const dest=next.outputs.find(o=>o.id===c.id);
      if(!dest)throw Error('This output was removed. Reload the project.');
      for(const k of ['react_bands','gains','signal_gains','brightness','details','composition']){
        if(Object.hasOwn(c,k))dest[k]=clone(c[k]);
      }
    }
    for (const o of next.outputs) if (o.strips?.length) o.strips[0].bands = o.react_bands;
    const collisions=updated&&changed ? Object.keys(updated).filter(k=>k!=='id'
      && JSON.stringify(draft[k])!==JSON.stringify(chosen()[k]) && JSON.stringify(draft[k])!==JSON.stringify(updated[k])) : [];
    if(collisions?.length && !await promptPreset('Mix overlaps a Studio draft',
      'The saved output will use this mix. Keep your Studio draft separate? Applying it later can replace the new mix.','Keep draft and mix'))return false;
    const before=clone(chosen());
    await commit(next,'Output mix saved');
    strips.sync();
    if(updated){
      for(const k of Object.keys(updated)){
        if(k==='id'||collisions?.includes(k))continue;
        if(['composition','details'].includes(k) && (draft.effect!==before.effect || composed(draft)!==composed(before)))continue;
        draft[k]=clone(chosen()[k]);
      }
      advancedBefore=null;resetDisplay();editor();gallery();push();
    }
    return cfg;
  }
  function nativePanel() {
    const o=chosen(), panel=$('nativeMode');
    panel.hidden=o.protocol!=='wled' || ($('protocol').value!=='wled' && !o.native);
    const split=o.strips?.length || strips.active();
    const saved=!split && !!o.host && o.host===$('host').value.trim() && $('protocol').value==='wled';
    panel.classList.toggle('locked',o.native);
    txt('nativeStatus',o.native?'Reserved · direct output locked':'Audio bridge or Music Assistant');
    txt('nativeToggle',o.native?'Release reservation':'Reserve for WLED');
    $('nativeToggle').disabled=!o.native && !saved;
    txt('nativeHint',o.native?'SpinFX is holding back its frames for '+o.name+'. Other outputs can run normally.':
      split?'Use one effect in Strip effects and save the output before reserving it.':
      !saved?'Save the WLED address first, then return here.':'Use this when WLED will draw its own effects. For SpinFX Creator designs, leave direct output available.');
  }
  async function toggleNative(){
    if(saving || mixer.dirty()){note('Finish your current save or apply the mixer changes first.');return;}
    const o=chosen(), revision=cfg.revision;
    if(o.protocol!=='wled' || (!o.native && (!o.host || o.host!==$('host').value.trim() || $('protocol').value!=='wled')))return;
    if(!(await promptPreset(o.native?'Release '+o.name+'?':'Reserve '+o.name+' for WLED?',
      o.native?'Direct output will stay stopped until you start it. Leave the Music Assistant audio sync zone first.':
      'SpinFX will stop sending frames to this strip. WLED may return to its own scene after its realtime timeout. Choose the SpinFX bridge or an external sender after reserving.',
      o.native?'Release reservation':'Reserve for WLED')))return;
    if(active!==o.id || cfg.revision!==revision)throw Error('Controller changed. Check the selection and try again.');
    const next=clone(cfg), output=next.outputs.find(x=>x.id===o.id);
    output.enabled=false;output.native=!o.native;
    await commit(next,output.native?'Reserved for WLED · direct output stopped':'Reservation released · output stopped');
    if(draft.id===o.id){draft.native=output.native;draft.enabled=false;}
    syncMixer();nativePanel();strips.update();
  }
  function showProtocol(proto) {
    const ambient=proto==='govee';
    $('protocol').value=proto;nativePanel();strips.update();
    for(const b of all('[data-protocol]'))b.setAttribute('aria-pressed',String(proto===b.dataset.protocol));
    for(const key of ['check','discover','ddpHelp','wireHelp'])$(key).hidden=ambient;
    $('goveeHelp').hidden=!ambient;
    $('host').setAttribute('aria-label',ambient?'Govee address':'WLED address');
    txt('formatTitle',ambient?'Virtual canvas':'Layout & channels');
    txt('layoutNote',ambient?'Use RGB. These virtual pixels are combined into one colour for the lamp. Changing device settings stops this output.':'Use one row for a strip. For panels, enter the physical row count.');
    txt('pixelTitle',ambient?'Virtual LEDs':'Total LEDs');
    txt('rateTitle',ambient?'Render FPS':'Target FPS');
    renderDevice();
  }
  const resetKeys=['details','focus','motion','style','finish','sound','stops'];
  function bindNext(){
    strips=window.spinStrips({catalogue:meta.effects,chosen,effectName:o=>descriptor(o).name,picker:attachPick});
    $('stripToggle').addEventListener('click',nativePanel);
    click('stripEdit',()=>{setPage('lights');strips.focus();});
    mixer=window.spinMixer($('roomMixer'),{apply:applyRoomMix,edit:selectRoom});
    creator=window.spinCreator($('creator'),{
      keys:meta.preset_keys,spec:meta.composer,palettes,defaults:meta.default,notify:note,icon,confirm:promptPreset,
      target:()=>chosen(),current:()=>draft, library:()=>personal(),update:push,openAudio:()=>setPage('audio'),
      load:async p=>{
        validName(p.composition.name);
        if(changed && !(await promptPreset('Replace the Studio draft?','Your saved looks and the running lights stay as they are.','Open in Studio')))return false;
        setPage('studio');loadLook(p,p.composition.name);return true;
      },
      save:async p=>{
        const name=p.composition.name;validName(name);
        const existing=byTitle(name);
        if(existing!==undefined && !await promptPreset('Replace “'+existing+'”?','This updates the saved library copy. Change the name to keep both. Running outputs stay as they are.','Replace'))return false;
        const next=clone(cfg);
        if(existing!==undefined)delete next.presets[existing];
        next.presets[name]=presetCopy(p);
        await commit(next,'Saved to '+(p.composition.layout==='matrix'?'Matrix':'LED strip')+' and Presets');
        libraryKeyChanged(existing,name);
        syncHeart();
        listPresets();gallery();return true;
      }
    });
    window.spinInspector?.({spec:meta.composer,api,chosen,note,confirm:promptPreset,
      open:async (recipe,valid)=>{if(await creator.importZones(recipe,valid))setPage('creator');}});
    click('nativeToggle',toggleNative);
    $('host').addEventListener('input',nativePanel);
    $('openWorkshop').onclick=()=>setPage('creator');
    click('editBuild',async()=>{if(await creator.open(draft))setPage('creator');});
    $('listenInput').onclick=$('scopeUse').onclick=()=>setPage('audio');
    for(const b of all('[data-protocol]')) b.onclick=()=>{
      if(b.dataset.protocol===$('protocol').value)return;
      // Exploring a whole-light output must not change a strip's channel order.
      protocolLayouts[$('protocol').value] = {
        segments: $('segments').value,mode: $('mode').value, serpentine: $('serpentine').checked,
      };
      const layout = protocolLayouts[b.dataset.protocol] || meta.default;
      $('segments').value=layout.segments||'';
      $('mode').value = layout.mode;
      $('serpentine').checked = layout.serpentine;
      invalidateCheck();$('found').replaceChildren();showProtocol(b.dataset.protocol);
      modeHint();
      viewMap();
    };
    click('resetAdvanced',async()=>{
      if(!await promptPreset('Reset all advanced settings?',
        'Reset effect controls, after-effects, lit sections, gradient stops, colour processing, layout, trails, motion, sound and EQ in this draft. Keep Creator layers, band mix, five colours, brightness, hardware and saved presets.','Reset draft'))return;
      const previous={id:active,effect:effect().id,changed,values:{}};
      for(const k of resetKeys){previous.values[k]=clone(draft[k]);draft[k]=clone(meta.default[k]);}
      if(effect().roles && previous.values.details?.order)
        draft.details={...clone(customDefaults()),order:previous.values.details.order};
      advancedBefore=previous;
      $('advSearch').value='';resetDisplay();edit();editor();note('Advanced defaults loaded in the draft. Review before applying.');
    });
    click('restoreAdvanced',()=>{
      if(!advancedBefore||advancedBefore.id!==active||advancedBefore.effect!==effect().id)return;
      Object.assign(draft,advancedBefore.values);
      advancedBefore=null;changed=JSON.stringify(draft)!==JSON.stringify(chosen());
      resetDisplay();editor();push();note('Previous advanced settings restored');
    });
  }

  const customDefaults = () => meta.tuning.detail_defaults[draft.effect] || {};
  const advGroups = () => {
    const t = meta.tuning,
      result = [];
    const add = (id, name, items) => {
      if (items.length) result.push({ id, name, items });
    };
    const controls = composed(draft) ? [] : t.details[draft.effect] || [];
    add('details', effect().name, effect().roles ? controls.filter((field) => field.key !== 'order') : controls);
    {
      add('focus','Lit sections & glitter', t.focus);
      result.push({ id: 'stops', name: 'Gradient editor', items: [] });
      add(
        'finish',
        'Colour & balance',
        t.finish.filter((s) => !['Layout', 'Trails'].includes(s.group)),
      );
      add(
        'finish',
        'Layout & trails',
        t.finish.filter((s) => ['Layout', 'Trails'].includes(s.group)),
      );
      add('motion', 'Motion & modulation', t.motion);
      add('style', 'Lens & texture', t.style);
    }
    {
      add(
        'sound',
        'Sound & beats',
        t.sound.filter((s) => !['Fine EQ', 'Equaliser'].includes(s.group)),
      );
      add(
        'sound',
        'Equaliser',
        t.sound.filter((s) => s.group === 'Equaliser'),
      );
      add(
        'sound',
        '16-band EQ',
        t.sound.filter((s) => s.group === 'Fine EQ'),
      );
    }
    return result;
  };
  const fieldButton = (name, fn, cls) => {
    const b = node('button', name, cls);
    b.type = 'button';
    b.onclick = fn;
    return b;
  };
  // Keep form data in one place. Each trigger reads its own select, including
  // options rebuilt during a draft reset. Only an explicit pick fires change.
  const choices = new WeakMap();
  let picking = null;
  const sheet = $('choiceSheet'), choiceItems = $('choiceItems'), query = $('choiceFind');
  const pickNames = {target:'Output',geometry:'Preview layout',
    scheme:'Palette',order:'Sort effects', mode:'Channel profile'};
  const layoutNames = {auto:'Follow the effect',device:'Match the selected output',strip:'180 LEDs',
    panel:'32 × 16',square:'16 × 16',wide:'64 × 32',tall:'16 × 32'};
  const layoutTitles = {auto:'Auto',device:'Output layout',strip:'Linear strip',panel:'Landscape',
    square:'Square',wide:'Wide panel',tall:'Portrait'};
  function syncPick(el) {
    const trigger = choices.get(el);
    if (!trigger) return;
    const display = el.selectedOptions[0]?.textContent || 'Choose';
    trigger.querySelector('.pickText').textContent = display;
    trigger.setAttribute('aria-label', trigger.dataset.label + ' · ' + display);
    trigger.title = trigger.dataset.label + ' · ' + display;
    trigger.disabled = el.disabled || !el.options.length;
    if (el.id === 'scheme') trigger.querySelector('i').style.background = gradientFor(draft);
    if (el.id === 'target') {
      const single = el.options.length === 1;
      trigger.classList.toggle('onlyOutput',single);
      trigger.disabled ||= single;
    }
  }
  function attachPick(el) {
    if (choices.has(el)) return syncPick(el);
    const label = pickNames[el.id] || el.getAttribute('aria-label');
    const button = fieldButton(null, () => openPick(el), 'choiceTrigger');
    button.dataset.label = label;
    if (el.id) {
      button.id = 'choose-' + el.id;
      for (const lab of Array.from(el.labels)) if (lab.htmlFor) lab.htmlFor = button.id;
    }
    button.setAttribute('aria-haspopup','dialog');
    button.setAttribute('aria-controls','choiceSheet');
    button.setAttribute('aria-expanded','false');
    if (el.id === 'scheme') button.append(node('i'));
    button.append(node('span',null,'pickText'),node('span',null,'chevron'));
    choices.set(el,button);
    el.hidden = true;
    el.after(button);
    el.addEventListener('change', () => syncPick(el));
    syncPick(el);
  }
  function filterChoices() {
    const words = query.value.toLowerCase().trim().split(/\s+/);
    let count = 0;
    for (const btn of choiceItems.children) {
      btn.hidden = (!query.value.trim() && picking?.id==='scheme' && paletteGroup!=='All' &&
        btn.dataset.group!==paletteGroup) || !words.every(word => btn.dataset.search.includes(word));
      if (!btn.hidden) count++;
    }
    for(const b of $('paletteIndex').children) b.setAttribute('aria-pressed',String((query.value.trim()?'All':paletteGroup)===b.textContent));
    $('choiceEmpty').hidden = !!count;
    choiceItems.scrollTop = 0;
  }
  function endPick() {
    if (!picking) return;
    const old = choices.get(picking);
    picking = null;
    old.setAttribute('aria-expanded','false');
    document.body.classList.remove('choosing');
    if (sheet.open) sheet.close();
    choiceItems.replaceChildren();
    if (old.isConnected) old.focus({preventScroll:true});
  }
  function openPick(el) {
    if (picking || !el.isConnected) return;
    picking = el;
    const opener = choices.get(el);
    opener.setAttribute('aria-expanded','true');
    const palette = el.id === 'scheme';
    $('paletteIndex').hidden=!palette;
    $('paletteIndex').replaceChildren();
    if(palette){
      paletteGroup='All';
      for(const name of ['All','Studio','Nature','Cinema','Animation']){
        const b=fieldButton(name,()=>{query.value='';paletteGroup=name;filterChoices();});
        b.setAttribute('aria-pressed', String(name===paletteGroup));
        $('paletteIndex').append(b);
      }
    }
    sheet.dataset.kind = el.id || 'control';
    txt('choiceTitle',opener.dataset.label);
    txt('choiceContext', palette ? 'COLOUR' :
        el.id === 'geometry' ? 'PREVIEW ONLY' : el.id === 'target' || el.id === 'mode' || el.id.startsWith('stripEffect') ? 'OUTPUTS' : 'STUDIO');
    query.value = '';
    query.hidden = el.options.length < 7;
    query.placeholder = ({scheme:"Find a palette",geometry:"Find a layout"})[el.id] || "Search choices";
    $('choiceEmpty').hidden = true;
    choiceItems.replaceChildren();
    const dims = {strip:[32,3], panel:[28,14], square:[20,20], wide:[34,17], tall:[12,24]};
    for (const opt of el.options) {
      const active = opt.selected, value = opt.value;
      const text = opt.textContent;
      const btn = fieldButton(null, () => {
        const current = el.isConnected && el.contains(opt) && !opt.disabled && !el.disabled;
        endPick();
        if (!current) return;
        if (palette && value === 'Custom') { $('gradientJump').click();return; }
        if (el.value !== value) {
          el.value = value;
          el.dispatchEvent(new Event('change',{bubbles:true}));
          syncPick(el);
        }
      }, 'choiceOption');
      btn.setAttribute('aria-pressed',String(active));
      btn.disabled = opt.disabled;
      btn.dataset.value = value;
      const words = node('span',null,'choiceWords');
      words.append(node('strong', el.id === 'geometry' ? layoutTitles[value] : text));
      if (palette) {
        const strip = node('i',null,'paletteStrip');
        strip.style.background = palettes[value] ? 'linear-gradient(90deg,' + palettes[value].join(',') + ')' : gradientFor(draft);
        btn.append(strip);
        if (value === 'Custom') words.append(node('small','Edit gradient'));
      } else if (el.id === 'geometry') {
        const fig = node('span',null,'layoutFig');
        if (dims[value]) {
          const [w,h] = dims[value], frame = node('i');
          frame.style.width = w+'px';frame.style.height = h+'px';
          fig.append(frame);
        } else fig.innerHTML = icon(value === 'auto' ? 'layers' : 'screen');
        btn.append(fig);
        words.append(node('small',layoutNames[value]));
      } else if (el.id.startsWith('stripEffect')) {
        const effect = meta.effects.find(e=>e.id===value);
        if(effect?.description) words.append(node('small',effect.description));
      } else if (el.id === 'target') {
        const o = cfg.outputs.find(o => o.id === value);
        if (o) {
          const type = o.protocol === 'govee' ? 'Govee LAN · whole light' : o.pixels + ' LEDs · ' + profiles[o.mode];
          words.append(node('small', type + (o.enabled ? ' · Armed' : ' · Stopped') +
            ' · '+descriptor(o).name+(o.strips?.length?' · '+o.strips.length+' strips':'')));
        }
      }
      btn.append(words);
      const check = node('span',active ? '✓' : '','chosenMark');
      check.setAttribute('aria-hidden','true');
      btn.append(check);
      btn.dataset.group=palette ? paletteCollection[value]||'Studio':'';
      btn.dataset.search = [text,btn.dataset.group,...Array.from(words.children,n=>n.textContent)].join(' ').toLowerCase();
      choiceItems.append(btn);
    }
    document.body.classList.add('choosing');
    fitChoice();
    sheet.showModal();
    const active = choiceItems.querySelector('[aria-pressed=true]') || choiceItems.firstElementChild;
    active?.focus({preventScroll:true});
    choiceItems.scrollTop = active ? Math.max(0,active.offsetTop - (choiceItems.clientHeight - active.offsetHeight)/2) : 0;
  }
  function fitChoice() {
    if (!picking) return;
    const v = window.visualViewport;
    sheet.style.setProperty('--usableHeight', Math.max(165, (v?.height ?? innerHeight) - 10)+'px');
    sheet.style.setProperty('--ime', Math.max(0,innerHeight-(v ? v.height+v.offsetTop : innerHeight))+'px');
  }
  window.visualViewport?.addEventListener('resize',fitChoice);
  query.oninput = filterChoices;
  $('choiceClose').onclick = endPick;
  sheet.oncancel = e => {e.preventDefault();endPick();};
  sheet.onclick = e => {
    const r=sheet.getBoundingClientRect();
    if (e.target===sheet && (e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom)) endPick();
  };
  sheet.onkeydown = e => {
    e.stopPropagation();
    const visible = [...choiceItems.children].filter(b=>!b.hidden && !b.disabled);
    if (!visible.length) return;
    if (e.target === query) {
      if (e.key==='Enter' && visible.length===1) { e.preventDefault();visible[0].click(); }
      if (e.key==='ArrowDown') { e.preventDefault(); visible[0].focus(); }
      return;
    }
    const k = visible.indexOf(e.target);
    const cols = getComputedStyle(choiceItems).gridTemplateColumns.split(' ').length;
    const to = {ArrowDown:k+cols,ArrowUp:k-cols,ArrowRight:k+1,ArrowLeft:k-1,Home:0,End:visible.length-1}[e.key];
    if (to !== undefined) {
      e.preventDefault();
      const index = k<0 && e.key==='ArrowDown' ? 0 : to;
      visible[Math.min(visible.length-1,Math.max(0,index))].focus();
    } else if (!query.hidden && e.key.length===1 && /[a-z0-9]/i.test(e.key) && !e.ctrlKey && !e.metaKey && !e.altKey) {
      e.preventDefault();query.focus();query.value=e.key;filterChoices();
    }
  };
  let checkboxId = 0;
  function formControl(s, values, defaults, update) {
    const k = s.key,
      el = node('div', null, 'parameter'),
      line = node('div', null, 'row spread');
    const reset = fieldButton('↺', () => change(defaults[k]), 'tiny');
    reset.title = 'Reset ' + s.label;
    reset.setAttribute('aria-label', reset.title);
    const isToggle = !s.options && !('min' in s) && s.type !== 'color';
    const title = node(isToggle ? 'label' : 'span', s.label, 'fieldTitle');
    const input = node(s.options ? 'select' : 'input');
    input.setAttribute('aria-label', s.group + ' · ' + s.label);
    const control = node('div', null, 'row value');
    let num;
    function sync() {
      input.value = String(values[k]);
      if (s.options) syncPick(input);
      if (input.type === 'checkbox') input.checked = values[k];
      if (input.type === 'range') {
        paintRange(input);
        num.value = String(values[k]);
      }
      reset.disabled = values[k] === defaults[k];
      el.classList.toggle('altered', !reset.disabled);
    }
    function change(x) {
      if ((k === 'low_cut' && x >= values.high_cut) || (k === 'high_cut' && x <= values.low_cut)) {
        note('Keep the lowest frequency below the highest.');
        sync();
        return;
      }
      values[k] = x;
      sync();
      update();
    }
    if (s.options) {
      for (const [v, text] of Object.entries(s.options)) input.add(new Option(text, v));
      input.onchange = () => change(input.value);
      control.append(input);
      attachPick(input);
    } else if ('min' in s) {
      num = node('input');
      Object.assign(num, { type: 'number', min: s.min, max: s.max, step: s.step });
      num.setAttribute('aria-label', s.group + ' · ' + s.label + ' value');
      num.onchange = () => {
        if (!num.value || !Number.isFinite(+num.value)) {
          sync();
          return;
        }
        const nearest = s.min + Math.round((+num.value - s.min) / s.step) * s.step;
        change(Math.max(s.min, Math.min(s.max, +nearest.toFixed(5))));
      };
      num.onkeydown = (e) => {
        if (e.key === 'Enter') num.blur();
      };
      control.append(num, node('small', (s.unit || '').trim()));
      Object.assign(input, { type: 'range', min: s.min, max: s.max, step: s.step });
      input.oninput = () => change(+input.value);
    } else if (s.type === 'color') {
      input.type = 'color';
      input.oninput = () => change(input.value);
      control.append(input);
    } else {
      input.type = 'checkbox';
      input.id = 'toggle-' + ++checkboxId;
      title.htmlFor = input.id;
      input.onchange = () => change(input.checked);
      control.append(input);
    }
    control.append(reset);
    line.append(title, control);
    el.append(line);
    if (num) el.append(input);
    const hint = window.spinHint(s);
    if (hint) el.append(node('small', hint, 'hint'));
    sync();
    return el;
  }
  function displayFields(host, spec, data, base, onEdit, redraw) {
    for (const group of new Set(spec.map((x) => x.group))) {
      const subset = spec.filter((x) => x.group === group);
      const block = node('section', null, 'fieldset');
      const heading = node('div', null, 'row spread');
      const clear = fieldButton(
        'Reset',
        () => {
          for (const s of subset) data[s.key] = base[s.key];
          onEdit();
          redraw();
        },
        'clearGroup',
      );
      clear.setAttribute('aria-label', 'Reset ' + group);
      heading.append(node('strong', group), clear);
      block.append(heading);
      for (const item of subset) block.append(formControl(item, data, base, onEdit));
      host.append(block);
    }
  }
  function renderDevice() {
    const host = $('deviceSettings');
    host.replaceChildren();
    // Omit the WLED-only field from both drawing and the Playback reset.
    const schema = $('protocol').value === 'govee'
      ? meta.tuning.device.filter(s => s.key !== 'watch_latency')
      : meta.tuning.device;
    displayFields(host, schema, deviceDraft, meta.default.device, () => {}, renderDevice);
  }
  function renderAnalysis() {
    const host = $('analyserSettings');
    host.replaceChildren();
    displayFields(
      host,
      meta.tuning.analysis,
      analysisDraft,
      meta.tuning.analysis_defaults,
      () => {},
      renderAnalysis,
    );
  }
  function meters(f) {
    if (!deep) return;
    const bands = $('frequencyBars').children;
    f.spectrum.forEach((v, i) => {
      bands[i].style.height = Math.max(3, 100 * v) + '%';
    });
    const cells = $('gauges').children;
    f.tuned.forEach((v, i) => {
      cells[i].style.setProperty('--fill', 100 * v + '%');
      cells[i].lastElementChild.textContent = Math.round(v * 100) + '%';
    });
    txt('pitchRead', f.pitch ? Math.round(f.pitch) + ' Hz' : 'Live input');
  }
  function compare(saved) {
    compareSaved = saved;
    $('compareSaved').classList.toggle('on', saved);
    $('compareDraft').classList.toggle('on', !saved);
    $('compareSaved').setAttribute('aria-pressed', String(saved));
    $('compareDraft').setAttribute('aria-pressed', String(!saved));
    txt(
      'compareStatus',
      saved
        ? 'Saved · ' + descriptor(chosen()).name + ' · Editing returns to draft.'
        : 'Draft · ' + effect().name + ' · Only Apply look changes the saved effect.',
    );
    resetDisplay();
    push();
  }
  function advancedView(open) {setPage(open?'advanced':'studio');}
  const guidance={
    'Lit sections & glitter':'Stack after-effects, set each trigger and adjust the lit sections of the original look.',
    'Gradient editor':'Tap a colour to change it. Move a stop by editing its percentage along the gradient.',
    'Colour & balance':'Adjust how colours mix. Start with saturation if the strip looks washed out.',
    'Layout & trails':'For cleaner beats, shorten the trail. For softer edges, add a little horizontal blur.',
    'Motion & modulation':'Try Live colour on a gradient effect. Ratio follows the balance of lows and highs. Use a small blend to start.',
    'Lens & texture':'Bend the pattern, tint its shadows or leave repeating gaps between lights.',
    'Sound & beats':'Start with attack and release. A shorter attack catches sharper sounds. Release sets how fast light fades.',
    'Equaliser':'Change which frequencies move the lights. These controls leave the speakers alone.',
    '16-band EQ':'Make small changes to individual ranges. The left end covers low notes, the right end covers high notes.',
  };
  const groupInfo={
    'Lit sections & glitter':['spark','After-effects & masks'],
    'Gradient editor':['shuffle','Colour stops'],
    'Colour & balance':['layers','Hue & RGB trim'],
    'Layout & trails':['grid','Blur & repeats'],
    'Motion & modulation':['swap','Speed & signals'],
    'Lens & texture':['rotate','Distortion & gaps'],
    'Sound & beats':['pulse','Attack & release'],
    'Equaliser':['wave','Gain & crossovers'],
    '16-band EQ':['wave','Fine tuning']
  };
  function revealControls(subgroup){
    const block=subgroup && all('#pages .fieldset').find(el=>el.querySelector('strong')?.textContent===subgroup);
    const target=block||$('listIntro');
    target.tabIndex=-1;
    target.focus({preventScroll:true});
    if(block || matchMedia('(max-width:960px)').matches){
      target.scrollIntoView({block:'start',behavior:'instant'});
    }else if($('desk').getBoundingClientRect().top<0){
      $('desk').scrollIntoView({block:'start',behavior:'instant'});
    }
  }
  function chooseSection(name,subgroup){
    section=name;
    $('advSearch').value='';
    if(deep)renderAdvanced();
    else advancedView(true);
    revealControls(subgroup);
  }
  function headingFor(list,q){
    txt('tuneName',effect().name);
    txt('advCurrent',q?'Search results':section);
    txt('sectionTitle',q?'Search results':section===effect().name?'Effect controls':section);
    txt('sectionHelp',q?'Matching settings for '+effect().name+'. Clear the search to browse all controls.':guidance[section]||describeLook());
    const rail=$('groupRail');rail.replaceChildren();
    for(const g of list){
      const b=fieldButton('',()=>chooseSection(g.name));
      b.setAttribute('aria-pressed',String(!q&&g.name===section));
      b.setAttribute('aria-controls','pages');
      const [symbol,hint]=g.id==='details'?['settings','Effect controls']:groupInfo[g.name];
      const count=g.id==='stops'?(draft.stops.length||draft.palette.length):g.items.length;
      const label=node('span',null,'groupLabel');
      label.append(node('strong',g.name),node('span',hint));
      b.innerHTML=icon(symbol);
      b.append(label,node('small',count));
      rail.append(b);
    }
    $('focusRecipes').hidden=!!q||section!=='Lit sections & glitter';
    const yes=section===effect().name;
    $('sectionTitle').classList.toggle('specific',yes);
    txt('scopeSource','Input preview');
  }
  // Keep the latest 30 preview frames on a separate surface, at one pixel per LED.
  const traceStrip=document.createElement('canvas'), tracePen=traceStrip.getContext('2d');
  let traceRow=null;
  function scopeFrame(rgb, rows){
    if(document.hidden)return;
    const screen=$('scopeDisplay'), size=fit(screen);
    if(!size) return;
    const [pen,w,h]=size,cols=rgb.length/(3*rows);
    if(rows===1){
      if(!traceRow || traceStrip.width!==cols){
        traceStrip.width=cols;traceStrip.height=30;
        traceRow=tracePen.createImageData(cols,1);
      }
      const a=traceRow.data;
      for(let i=0;i<cols;i++){
        a[4*i]=rgb[i*3];a[4*i+1]=rgb[i*3+1];a[4*i+2]=rgb[i*3+2];a[4*i+3]=255;
      }
      tracePen.drawImage(traceStrip,0,1);tracePen.putImageData(traceRow,0,0);
      pen.save();
      pen.globalAlpha=.8;
      pen.drawImage(traceStrip,0,h*.42,w,h*.58);
      const fade=pen.createLinearGradient(0,h*.42,0,h);
      fade.addColorStop(0,'#05091000');fade.addColorStop(1,'#050910');
      pen.fillStyle=fade;pen.fillRect(0,h*.42,w,h*.58);
      pen.globalAlpha=1;pen.imageSmoothingEnabled=false;
      pen.drawImage(traceStrip,0,0,cols,1,0,h*.11,w,h*.20);
      pen.globalAlpha=.55;pen.filter='blur(5px)';
      pen.drawImage(traceStrip,0,0,cols,1,0,h*.11,w,h*.20);
      pen.restore();
      return;
    }
    traceRow=null;
    const width=Math.min(w/cols,(h-6)/rows),sx=(w-cols*width)/2,sy=(h-rows*width)/2;
    for(let i=0;i<cols*rows;i++){
      pen.fillStyle=colour(rgb,i);
      pen.fillRect(sx+(i%cols)*width,sy+Math.floor(i/cols)*width,Math.max(.7,width*.9),width*.93);
    }
  }
  function renderAdvanced() {
    if (!deep) return;
    const pages = $('pages'),
      groupList = advGroups(),
      picker = $('sectionPicker');
    const q = $('advSearch').value.trim().toLowerCase();
    pages.replaceChildren();
    picker.replaceChildren();
    if (!groupList.some((g) => g.name === section)) section = groupList[0].name;
    headingFor(groupList,q);
    for (const g of groupList) picker.add(new Option(g.name, g.name));
    picker.value = section;
    const normalise=text=>text.toLowerCase().replace(/[-_]+/g,' ');
    const terms=normalise(q).split(/\s+/);
    const matches=text=>{
      const words=normalise(text);
      return terms.every(term=>words.includes(term));
    };
    let results=0;
    for (const g of groupList) {
      if (!q && g.name !== section) continue;
      if (g.id === 'stops') {
        if (!q || matches('gradient editor positions swatches colours palette stops hex')){
          results++;
          gradientPage(pages);
        }
        continue;
      }
      const base = g.id === 'details' ? customDefaults() : meta.default[g.id];
      const data = g.id === 'details' && !Object.keys(draft.details).length ? clone(base) : draft[g.id];
      const items = !q ? g.items : g.items.filter(s=>{
        const alias=s.group==='Live colour'?'dynamic palettes':
          s.group.startsWith('Modulation ')?'musical modulation':'';
        return matches([g.name,groupInfo[g.name]?.[1],s.label,s.group,alias,
          window.spinHint(s),s.help,s.key,...Object.values(s.options||{})].join(' '));
      });
      results+=items.length;
      displayFields(pages, items, data, base, () => {
        if(g.id==='details') draft.details=data;
        edit();
      }, renderAdvanced);
    }
    $('advResults').hidden=!q;
    $('advMatches').disabled=!results;
    txt('advMatches',results?'View '+results+(results===1?' match':' matches')+' ↓':'No matches');
    if (!pages.childElementCount)
      pages.append(node('p', 'No matching controls for this effect. Try blur, beat or palette.'));
    pages.scrollTop = 0;
  }
  function sampleGradient(points, x) {
    const i = Math.max(
        1,
        points.findIndex((p) => p[0] >= x),
      ),
      [a, c] = points[i - 1],
      [b, d] = points[i];
    return (
      '#' +
      [1, 3, 5]
        .map((k) =>
          Math.round(
            (parseInt(c.slice(k, k + 2), 16) * (b - x)) / (b - a) +
              (parseInt(d.slice(k, k + 2), 16) * (x - a)) / (b - a),
          )
            .toString(16)
            .padStart(2, '0'),
        )
        .join('')
    );
  }
  const gradientPalette = (points) => [0, 25, 50, 75, 100].map((x) => sampleGradient(points, x));
  function gradientPage(pages) {
    const block = node('div', null, 'fieldset stops');
    const points = draft.stops.length ? clone(draft.stops) : draft.palette.map((c, i) => [25 * i, c]);
    const preview = node('div', null, 'ramp');
    function paint() {
      preview.style.background =
        'linear-gradient(90deg,' + points.map((p) => p[1] + ' ' + p[0] + '%').join(',') + ')';
    }
    const sample = (x) => sampleGradient(points, x);
    function update(rebuild = false) {
      draft.stops = clone(points);
      draft.palette = gradientPalette(points);
      colours();
      paint();
      edit();
      if (rebuild) renderAdvanced();
    }
    const head = node('div', null, 'row spread');
    head.append(
      node('strong', 'Gradient · ' + points.length + ' stops'),
      fieldButton(
        'Reset',
        () => {
          draft.palette = clone(chosen().palette);
          draft.stops = clone(chosen().stops);
          colours();
          edit();
          renderAdvanced();
        },
        'clearGroup',
      ),
    );
    block.append(
      head,
      preview,
      node(
        'small',
        'Place up to 24 colours. Effects with fixed colours sample the gradient at 0, 25, 50, 75 and 100%.',
      ),
    );
    const actions = node('div', null, 'row stopActions');
    const add = fieldButton('+ Add stop', () => {
      let gap = 0,
        index = 0;
      for (let i = 1; i < points.length; i++)
        if (points[i][0] - points[i - 1][0] > gap) {
          gap = points[i][0] - points[i - 1][0];
          index = i;
        }
      const pos = points[index - 1][0] + Math.floor(gap / 2);
      points.splice(index, 0, [pos, sample(pos)]);
      update(true);
    });
    add.disabled = points.length >= 24;
    actions.append(
      add,
      fieldButton('Reverse', () => {
        points.reverse().forEach((p) => (p[0] = 100 - p[0]));
        update(true);
      }),
      fieldButton('Space evenly', () => {
        points.forEach((p, i) => (p[0] = Math.round((i * 100) / (points.length - 1))));
        update(true);
      }),
    );
    block.append(actions);
    paint();
    points.forEach((p, i) => {
      const row = node('div', null, 'row stopRow'),
        picker = node('input'),
        hex = node('input'),
        pos = node('input');
      Object.assign(picker, { type: 'color', value: p[1] });
      Object.assign(hex, { value: p[1], maxLength: 7, spellcheck: false });
      Object.assign(pos, { type: 'number', min: 0, max: 100, value: p[0], step: 1 });
      [picker, hex, pos].forEach((el, k) =>
        el.setAttribute('aria-label', 'Stop ' + (i + 1) + ' ' + ['colour', 'hex', 'percent'][k]),
      );
      picker.oninput = () => {
        p[1] = hex.value = picker.value;
        update();
      };
      hex.onchange = () => {
        if (!/^#?[0-9a-f]{6}$/i.test(hex.value)) {
          hex.value = p[1];
          note('Use a six-digit hex colour.');
          return;
        }
        p[1] = hex.value = picker.value = '#' + hex.value.replace('#', '').toLowerCase();
        update();
      };
      const del = fieldButton(
        '×',
        () => {
          points.splice(i, 1);
          update(true);
        },
        'tiny',
      );
      del.setAttribute('aria-label', 'Remove stop ' + (i + 1));
      del.disabled = pos.disabled = !i || i === points.length - 1;
      pos.onchange = () => {
        p[0] = Math.min(points[i + 1][0] - 1, Math.max(points[i - 1][0] + 1, Math.round(+pos.value)));
        pos.value = p[0];
        update();
      };
      row.append(picker, hex, pos, node('small', '%'), del);
      block.append(row);
    });
    pages.append(block);
  }
  function setupAdvanced() {
    for (let i = 0; i < 16; i++) $('frequencyBars').append(node('b'));
    for (const name of ['Kick', 'Bass', 'Mids', 'Treble']) {
      const card = node('div');
      card.append(node('small', name), node('strong', '0%'));
      $('gauges').append(card);
    }
    $('sectionPicker').onchange = () => chooseSection($('sectionPicker').value);
    $('advSearch').oninput = renderAdvanced;
    $('advMatches').onclick=()=>revealControls();
    $('advClear').onclick=()=>{
      $('advSearch').value='';
      renderAdvanced();
      $('advSearch').focus();
    };
    $('advSearch').onkeydown=e=>{
      if(e.key==='Enter' && !e.isComposing && !$('advResults').hidden) $('advMatches').click();
      if(e.key==='Escape') $('advClear').click();
    };
    $('advBack').onclick=()=>{
      const current=$('groupRail').querySelector('[aria-pressed=true]')||$('advSearch');
      current.focus({preventScroll:true});
      $('advMenu').scrollIntoView({block:'start',behavior:'instant'});
    };
    $('advColour').onclick=()=>chooseSection('Motion & modulation','Live colour');
    $('advModulation').onclick=()=>chooseSection('Motion & modulation','Modulation 1');
    $('backToStudio').onclick=()=>setPage('studio');

    function showMonitor(show){
      if(!show && compareSaved)compare(false);
      $('monitorRack').hidden=!show;
      $('toggleScope').setAttribute('aria-expanded',String(show));
      txt('toggleScope',show?'Hide preview':'Show preview');
      traceRow=null;
    }
    try{showMonitor(localStorage.getItem('spinfx-hide-advanced-preview')!=='yes');}catch{}
    $('toggleScope').onclick=()=>{
      showMonitor($('monitorRack').hidden);
      try{localStorage.setItem('spinfx-hide-advanced-preview',$('monitorRack').hidden?'yes':'no');}catch{}
      push();
    };
    $('focusJump').onclick=()=>chooseSection('Lit sections & glitter');
    $('focusRecipes').append(node('span','Layer switches are independent. Lit width only masks the base effect.'));
    for(const [label,key,src] of window.spinLayers){
      const b=fieldButton(label,()=>{liveDeck.toggle(key,src);renderAdvanced();});
      b.dataset.layer=key;
      $('focusRecipes').append(b);
    }
    const full=fieldButton('Reset mask',()=>{for(const k of ['span','pieces','anchor','travel','floor','feather'])draft.focus[k]=meta.default.focus[k];edit();renderAdvanced()});
    $('focusRecipes').append(full);
    $('compareSaved').onclick = () => compare(true);
    $('compareDraft').onclick = () => compare(false);
  }

  let seq = 0,
    lastRows = 1,
    recent = [];
  try {
    const saved = JSON.parse(localStorage.getItem('spinfx-recent') || '[]');
    if (Array.isArray(saved)) recent = saved.slice(0, 30);
  } catch {}
  function remember(key) {
    recent = [key, ...recent.filter((x) => x !== key)].slice(0, 30);
    try {
      localStorage.setItem('spinfx-recent', JSON.stringify(recent));
    } catch {}
  }
  const isNew = e=>/^mix_(ray|zone)_/.test(e.id);
  // Search by what moves even if the effect's title is unfamiliar.
  const movement = {
    aftershock:'Ripples',slipstream:'Comets',keyhole:'Shutters',carbon:'Echoes',interlock:'Zipper',
    breakwater:'Surf',tug:'Spring',velodrome:'Race',seismo:'Trace',recoil:'Pistons',tape:'Pulses',
    braid:'Flow',shares:'Blocks',splice:'Cuts',fireflies:'Sparks',turnstile:'Cascade',
    magnets:'Poles',diffraction:'Fringes',orrery:'Eclipse',shards:'Fragments',locks:'Spill',
    accordion:'Folds',lighthouse:'Sweep',counterpoint:'Duet',tunnel:'Depth',wing:'Wake',
    register:'Stencils',ricochet:'Bounce',tuning:'Strings',bookmark:'Peaks',antenna:'Signals',
    train:'Carriages',resonance:'Nodes',sails:'Sails',glasshouse:'Glass',octopus:'Arms',
    road:'Road',lens:'Liquid',origami:'Folds',horizon:'Orbit',
    ray_crossfire:'Lasers',ray_pan:'Scatter',ray_gravity:'Orbits',ray_match:'Flame',ray_portal:'Portals',ray_volley:'Volley',ray_fountain:'Fountain',
    ray_wick:'Smoke',ray_arrows:'Arrows',ray_sonar:'Sonar',ray_shuttle:'Threads',ray_glider:'Glide',ray_frost:'Ice',ray_morse:'Signal',ray_tide:'Tide',ray_firework:'Bursts',
    zone_gold:'Glitter',zone_curtain:'Curtains',zone_cradle:'Pendulum',zone_paws:'Footsteps',zone_mallet:'Keys',zone_mouth:'Vowels',zone_pool:'Ripples',
    zone_meter:'Zones',zone_bond:'Bonds',zone_domino:'Cascade',zone_stack:'Stack',zone_loom:'Weave',zone_swing:'Swing',zone_film:'Film',zone_bloom:'Petals',zone_gear:'Gears'
  };
  const classicMoves = {
    'moon-transit':'Eclipse','neon-marquee':'Bulbs','crystal-fault':'Facets','coral-lab':'Growth',
    'velvet-curtain':'Drapes','thunderhead':'Lightning',kintsugi:'Cracks',spectrum:'Bands',energy:'Meters',
    wavelength:'Gradient',equalizer2d:'Bars','wled-132':'Peaks','wled-133':'Plasma','wled-135':'Cloud',
    'wled-136':'Noise','wled-139':'Columns','wled-143':'Flame','wled-144':'Pool','wled-156':'Twin peaks',
    'wled-157':'Swirl','wled-158':'Mirror','wled-165':'Ribbons',line_negative:'Chords',line_flipboard:'Flaps',
    line_ink:'Droplets',grid_harbour:'Skyline',grid_steps:'Pads',grid_plan:'Partitions'
  };
  const actionOf = e => e.roles ? movement[e.id.slice(4)]||'Rhythm' : classicMoves[e.id];

  const gradientFor = (o) =>
    'linear-gradient(90deg,' +
    (o.stops?.length ? o.stops.map(([n, c]) => c + ' ' + n + '%') : o.palette).join(',') +
    ')';
  function previewOutput() {
    const o = compareSaved ? chosen() : draft,
      e = descriptor(o);
    let layout = $('geometry').value;
    if (layout === 'auto') layout = !o.strips?.length && e.layout === 'matrix' && o.rows === 1 ? 'panel' : 'device';
    const dims = { panel: [32, 16], square: [16, 16], wide: [64, 32], tall: [16, 32], strip: [180, 1] }[layout];
    txt(
      'viewNote',
      dims
        ? dims[1] > 1
          ? 'Virtual 2D'
          : 'Virtual strip'
        : e.layout === 'matrix' && o.rows === 1
          ? 'Strip version'
          : '',
    );
    if (!dims) {
      if (!o.strips?.length) return o;
      txt('viewNote','All strips');
      const parts=o.strips.slice();
      parts[0]={...parts[0],bands:o.react_bands};
      return {...o,strips:parts};
    }
    return {
      ...o,
      strips: [],
      pixels: dims[0] * dims[1],
      rows: dims[1],
      serpentine: false,
      device: { ...o.device, segments: '', rotate: '0', vertical: false },
    };
  }
  function scalePoint(o, reverse, shift) {
    const list = o.stops?.length ? o.stops.map((p) => p[1]) : [...o.palette];
    if (reverse) list.reverse();
    if (shift) list.unshift(list.pop());
    if (!reverse && !shift) {
      const old = list.join();
      for (let i = list.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [list[i], list[j]] = [list[j], list[i]];
      }
      if (list.join() === old) list.unshift(list.pop());
    }
    if (o.stops?.length) {
      o.stops = o.stops.map(([v], i) => [reverse ? 100 - o.stops[o.stops.length - i - 1][0] : v, list[i]]);
      o.palette = gradientPalette(o.stops);
    } else o.palette = list;
    colours();
    edit();
  }
  function viewMap() {
    window.spinMapRefresh?.();
    const n = +$('pixels').value,
      rows = +$('rows').value,
      w = n / rows;
    const size = fit($('map'));
    if (!size) return;
    const [c, W, H] = size;
    if (
      !Number.isInteger(n) ||
      n < 1 ||
      n > 4096 ||
      !Number.isInteger(rows) ||
      rows < 1 ||
      rows > 256 ||
      n % rows
    ) {
      txt('mapLabel', 'Choose a row count that divides the LED count.');
      return;
    }
    const height = rows === 1 ? 12 : Math.min((H * 0.9) / rows, (W * 0.96) / w),
      width = rows === 1 ? (W * 0.96) / w : height;
    const flip = $('serpentine').checked;
    for (let y = 0; y < rows; y++)
      for (let x = 0; x < w; x++) {
        const u = (y * w + (flip && y % 2 ? w - 1 - x : x)) / Math.max(1, n - 1);
        // Wire position runs from the console yellow to coral in physical order.
        c.fillStyle = 'rgb(255,' + Math.round(218 - 110 * u) + ',' + Math.round(57 + 32 * u) + ')';
        c.fillRect(
          W / 2 + (x - w / 2) * width,
          H / 2 + (y - rows / 2) * height,
          Math.max(0.55, width * 0.84),
          Math.max(0.55, height * 0.85),
        );
      }
    txt(
      'mapLabel',
      $('segments').value.startsWith('map:')?'Custom pixel map · see below':rows === 1
        ? n + ' LEDs · Linear strip'
        : w + ' × ' + rows + ' · ' + (flip ? 'Alternating rows' : 'Straight rows'),
    );
  }
  function fullscreen(active) {
    document.body.classList.toggle('large', active);
    for (const el of all('header,.toolbar,.inspector,.library,#analysisView')) el.inert = active;
    const b = $('expand');
    b.setAttribute('aria-pressed', String(active));
    const title = active ? 'Exit expanded preview' : 'Expand preview';
    b.title = title;
    b.setAttribute('aria-label', title);
    b.innerHTML = icon(active ? 'collapse' : 'expand');
    if (history.length) draw($('hero'), history[0], lastRows, screen === 'trail');
  }
  function bindView() {
    click('gradientJump', () => chooseSection('Gradient editor'));
    click('invertPalette', () => scalePoint(draft, true, false));
    click('shiftPalette', () => scalePoint(draft, false, true));
    click('shufflePalette', () => scalePoint(draft, false, false));
    click('expand', () => fullscreen(!document.body.classList.contains('large')));
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && document.body.classList.contains('large')) fullscreen(false);
    });
    $('geometry').onchange = () => {
      resetDisplay();
      push();
    };
    for (const id of ['rows', 'pixels', 'serpentine']) $(id).addEventListener('input', viewMap);
    window.addEventListener('resize', () => {
      if (selectPage === 'lights') viewMap();
      else if (history.length && held) draw($('hero'), history[0], lastRows, screen === 'trail');
    });
    for (const label of ['Kick', 'Bass', 'Mids', 'Treble']) {
      const block = node('div');
      block.append(node('span', label), node('b', '0%'));
      $('levels').append(block);
    }
  }
  function ledSurface(c, w, h, rgb, rows) {
    const count = rgb.length / 3,
      cols = count / rows;
    const gain = Math.min(3.8, 1.08 / Math.max(0.14, (compareSaved ? chosen() : draft).brightness) ** 0.78);
    const ring = rows === 1 && screen === 'ring',
      available = h - Math.min(84, h * 0.37);
    const pitch = Math.min((w - 20) / cols, available / rows);
    const dx = rows === 1 ? (w * 0.92) / cols : pitch,
      dy = rows === 1 ? Math.min(24, h * 0.12) : pitch;
    const r = available * 0.48;
    c.save();
    for (let j = 0; j < count; j++) {
      const phi = (Math.PI * 2 * j) / count - Math.PI / 2;
      const x = w / 2 + (ring ? r * Math.cos(phi) : ((j % cols) + 0.5 - cols / 2) * dx);
      const y = h * 0.526 + (ring ? r * Math.sin(phi) : (Math.floor(j / cols) + 0.5 - rows / 2) * dy);
      const radius = ring
        ? Math.max(0.95, Math.min(8, ((r * Math.PI) / count) * 0.88))
        : Math.min(12, pitch * 0.43);
      c.fillStyle = rgb[3 * j] + rgb[3 * j + 1] + rgb[3 * j + 2] < 4 ? '#1d1d20' : colour(rgb, j, gain);
      if (ring || rows > 1) {
        c.beginPath();
        c.arc(x, y, Math.max(0.42, radius), 0, 6.2832);
        c.fill();
      } else c.fillRect(x - dx * 0.45, y - dy / 2, dx * 0.9, dy);
    }
    if (!ledSurface.buf) ledSurface.buf = document.createElement('canvas');
    const buf = ledSurface.buf;
    if (buf.width !== Math.ceil(w / 4) || buf.height !== Math.ceil(h / 4)) {
      buf.width = Math.ceil(w / 4);
      buf.height = Math.ceil(h / 4);
    }
    const b = buf.getContext('2d');
    b.clearRect(0, 0, buf.width, buf.height);
    b.drawImage(c.canvas, 0, 0, buf.width, buf.height);
    c.globalCompositeOperation = 'lighter';
    c.globalAlpha = 0.62;
    c.filter = 'blur(8px)';
    c.drawImage(buf, 0, 0, w, h);
    c.restore();
  }
  function promptPreset(title, hint, action, name = null) {
    const dialog = $('ask'),
      field = $('renameField');
    txt('askTitle', title);
    txt('askHelp', hint);
    txt('acceptChoice', action);
    $('acceptChoice').classList.toggle('danger', action === 'Delete');
    field.hidden = name === null;
    field.value = name ?? '';
    dialog.returnValue = '';
    $('dismiss').onclick = () => dialog.close('cancel');
    return new Promise((resolve) => {
      dialog.onclose = () =>
        resolve(dialog.returnValue === 'ok' ? (name === null ? true : field.value.trim()) : null);
      dialog.showModal();
      if (name !== null) {
        field.focus();
        field.select();
      } else $('dismiss').focus();
    });
  }
  function validName(name) {
    if (!name || [...name].length > 48 || ['constructor', '__proto__', 'prototype'].includes(name))
      throw Error('Choose a preset name between 1 and 48 characters.');
  }
  const byTitle = (name) => Object.keys(cfg.presets).find((k) => k.toLowerCase() === name.toLowerCase());
  const presetCopy = (p) => Object.fromEntries(meta.preset_keys.map((k) => [k, clone(p[k])]));
  function shortLayout(e) {
    return e.layout === 'matrix' ? '2D Matrix' : 'Strip';
  }
  function syncHeart() {
    const id = effect().id;
    const pressed = favourite.has(id);
    $('fav').classList.toggle('on', pressed);
    $('fav').setAttribute('aria-pressed', String(pressed));
    // A live copy can outlast its library entry. A heart must always be retrievable.
    const absent = composed(draft) && !composed(cfg.presets[draft.composition.name]);
    $('fav').disabled = absent;
    $('fav').title = absent ? 'Save this effect to the library first' : pressed ? 'Remove from Favourites' : 'Add to Favourites';
  }
  // Only run after the server accepts a library edit. Playback and drafts are independent copies.
  function libraryKeyChanged(oldTitle, newTitle) {
    if (oldTitle === undefined || oldTitle === newTitle) return;
    const oldKey = myKey(oldTitle);
    const nextKey = newTitle === undefined ? null : myKey(newTitle);
    if (favourite.delete(oldKey) && nextKey) favourite.add(nextKey);
    recent = [...new Set(recent.map(k => k === oldKey ? nextKey : k).filter(Boolean))];
    try {
      localStorage.setItem('spinfx-favourites',JSON.stringify([...favourite]));
      localStorage.setItem('spinfx-recent',JSON.stringify(recent));
    } catch {}
    syncHeart();
  }
  async function managePreset(title, mode) {
    const next = clone(cfg);
    const design = composed(next.presets[title]);
    let renamed;
    if (mode === 'Delete') {
      if (
        !(await promptPreset(
          'Delete preset?',
          '“' + title + '” will be removed from your presets. Your current output will stay the same.',
          mode,
        ))
      )
        return;
      delete next.presets[title];
    } else {
      const fresh = await promptPreset(
        mode + ' preset',
        'Choose a name for this look.',
        mode,
        mode === 'Rename' ? title : title.slice(0, 42) + ' copy',
      );
      if (fresh === null) return;
      validName(fresh);
      if (fresh === title && mode === 'Rename') return;
      if (byTitle(fresh) !== undefined && !(mode === 'Rename' && byTitle(fresh) === title))
        throw Error('There is already a preset with that name.');
      const copy = clone(next.presets[title]);
      if (mode === 'Rename') { delete next.presets[title]; renamed = fresh; }
      if(composed(copy))copy.composition.name=fresh;
      next.presets[fresh] = copy;
    }
    await commit(
      next,
      { Rename: 'Preset renamed', Duplicate: 'Preset duplicated', Delete: 'Preset removed' }[mode],
    );
    if (design && mode !== 'Duplicate') libraryKeyChanged(title, renamed);
    $('presetQuery').value = '';
    listPresets();gallery();
  }

  function loadLook(p, title) {
    const firstBands = draft.react_bands;
    Object.assign(draft, clone(p));
    if(draft.strips?.length)draft.react_bands=firstBands;
    advancedBefore=null;
    remember(effect().id);
    if(filter!=='Favourites'||!favourite.has(effect().id)){
      filter=effect().layout==='matrix'?'Matrix':'LED strip';
      filters();
    }
    $('search').value='';
    section = '';
    $('advSearch').value = '';
    editor();
    switchTab('style');
    resetDisplay();
    edit();
    gallery();
    document.querySelector('.inspector').scrollTop = 0;
    if (innerWidth <= 720) $('studio').scrollIntoView({ block: 'start' });
    note('Previewing ' + title + '. Apply look to use it.');
  }
  function setupStarters() {
    $('starterLibrary').open = !Object.keys(cfg.presets).length;
    for (const [title, p] of Object.entries(meta.starters)) {
      const e = descriptor(p,title);
      const btn = fieldButton('', () => loadLook(p, title), 'sample');
      const ramp = node('div', null, 'stripe');
      ramp.style.background = gradientFor(p);
      btn.append(node('strong', title), node('small', shortLayout(e)), ramp);
      btn.title = e.name + ' · ' + e.description;
      $('starterList').append(btn);
    }
  }
  function listPresets() {
    const list = $('presets');
    list.replaceChildren();
    const presets = Object.entries(cfg.presets);
    txt('capacity', presets.length + ' / 60');
    txt('brightnessValue', Math.round(100 * draft.brightness) + '%');
    $('presetFind').hidden = !presets.length;

    const search = $('presetQuery').value.trim().toLowerCase();
    for (const [title, p] of presets.reverse()) {
      const e = descriptor(p,title);
      if (!(title + ' ' + e.name + ' ' + shortLayout(e)).toLowerCase().includes(search)) continue;
      const row = node('div', null, 'presetItem'),
        go = node('button', null, 'grow'),
        info = node('div', null, 'grow'),
        thumb = node('img'),
        strip = node('div', null, 'stripe');
      thumb.alt = '';
      thumb.src = artFor(e);
      thumb.loading = 'lazy';
      info.append(
        node('strong', title),
        node(
          'small',
          e.name +
            ' · ' +
            shortLayout(e) +
            (p.brightness != null ? ' · ' + Math.round(p.brightness * 100) + '%' : ''),
        ),
      );
      go.append(thumb, info);
      go.setAttribute('aria-label', 'Load ' + title);
      go.title = 'Load ' + title + ' into the preview';
      strip.style.background = gradientFor(p);
      go.onclick = () => loadLook(p, title);
      const actions = node('div', null, 'row presetTools');
      const more = fieldButton(
        '',
        () => {
          actions.hidden = !actions.hidden;
          more.setAttribute('aria-expanded', String(!actions.hidden));
        },
        'icon more',
      );
      more.innerHTML = icon('more');
      more.setAttribute('aria-label', 'Manage ' + title);
      more.setAttribute('aria-expanded', 'false');
      actions.hidden = true;
      for (const mode of ['Rename', 'Duplicate', 'Delete']) {
        const b = fieldButton(
          mode,
          () => managePreset(title, mode).catch((e) => note(e.message)),
          mode === 'Delete' ? 'danger' : '',
        );
        b.setAttribute('aria-label', mode + ' ' + title);
        actions.append(b);
      }
      row.append(go, more, actions, strip);
      list.append(row);
    }
    if (!list.childElementCount)
      list.append(
        node('div', presets.length ? 'No matching presets.' : 'Save your first look above.', 'blankPreset'),
      );
  }
  function bindPresets() {
    const open = () => {
      if (deep) advancedView(false);
      switchTab('saved');
      $('presetQuery').value = '';
      listPresets();
      $('presetName').focus({ preventScroll: true });
      $('saveArea').scrollIntoView({ block: 'nearest' });
    };
    click('openSave', open);
    $('presetQuery').oninput = listPresets;
    $('presetName').onkeydown = (e) => {
      if (e.key === 'Enter' && !e.isComposing) {
        e.preventDefault();
        $('store').click();
      }
    };
    click('store', async () => {
      const title = $('presetName').value.trim();
      validName(title);
      const existing = Object.hasOwn(cfg.presets, title) ? title : byTitle(title);
      if (
        existing !== undefined &&
        !(await promptPreset(
          'Replace preset?',
          'Save this draft over “' + existing + '”? You can keep both by choosing another name.',
          'Replace',
        ))
      )
        return;
      const next = clone(cfg);
      if (existing !== undefined) delete next.presets[existing];
      const p = presetCopy(draft);
      if ($('withLight').checked) p.brightness = draft.brightness;
      if(composed(p))p.composition.name=title;
      next.presets[title] = p;
      await commit(next, 'Preset saved');
      libraryKeyChanged(existing, composed(p) ? title : undefined);
      syncHeart();
      $('presetName').value = '';
      $('presetQuery').value = '';
      listPresets();
      gallery();$('presets').scrollTop = 0;
    });
  }
  const favourite = new Set();
  try {
    JSON.parse(localStorage.getItem('spinfx-favourites') || '[]').forEach((k) => favourite.add(k));
  } catch {}
  function note(s) {
    clearTimeout(noteId);
    txt('notice', s);
    $('notice').hidden = false;
    noteId = setTimeout(() => ($('notice').hidden = true), 3600);
  }
  const click = (id, fn) =>
    ($(id).onclick = async (e) => {
      try {
        await fn(e);
      } catch (err) {
        note(err.message);
      }
    });
  function option(id, key, name) {
    $(id).add(new Option(name, key));
  }
  const chosen = () => cfg.outputs.find((x) => x.id === active);
  const effect = () => descriptor(draft);
  const kind = (e) => (e.category === 'WLED' ? 'WLED  /  ' + e.wled_id : e.category);
  function resetDisplay() {
    history = [];
    traceRow=null;
  }
  function setPage(page) {
    last = null;
    $('report').disabled = true;
    if (selectPage === 'lights' && page !== 'lights') invalidateCheck();
    const wasAdvanced=deep;
    selectPage = page;
    deep = page==='advanced';
    if(deep!==wasAdvanced){
      if(deep){
        $('actionDock').append($('applyRow'));
        $('openSave').hidden=false;
        $('analysisView').hidden=false;
        $('advSearch').value='';
        renderAdvanced();
      }else{
        $('studioActions').after($('applyRow'));
        $('openSave').hidden=!$('saved').hidden;
        colours();
      }
      compare(false);
    }
    all('#nav button').forEach((b) => {
      b.classList.toggle('on', b.dataset.page === page);
      if(b.dataset.page===page)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');
      $(b.dataset.page).hidden = b.dataset.page !== page;
    });
    if (page === 'signal') $('linkAlert').hidden = true;
    if(page==='creator')creator.enter();
    if(page==='lights')syncMixer();
    if(page==='studio')gallery();
    if(page==='advanced' && advancedBefore?.effect!==effect().id)advancedBefore=null;
    if (page === 'lights') {fillOutput();window.spinMapRefresh?.();}
    if(page==='live')liveDeck.enter();
    if (page === 'audio') fillAudio();
    if (meta.studio_ingress) watchRadio();
    push();
    window.scrollTo({ top: 0, behavior: 'instant' });
  }
  function topBar() {
    const o = chosen();
    strips.show(o);
    staleLink();
    $('target').replaceChildren();
    cfg.outputs.forEach((z) => option('target', z.id, z.name));
    $('target').value = active;
    syncPick($('target'));
    txt(
      'outputSummary',
      (o.rows > 1 ? o.pixels / o.rows + ' × ' + o.rows : o.pixels + ' LEDs') + ' · ' + profiles[o.mode],
    );
    if(o.protocol==='govee')txt('outputSummary','Govee LAN · whole light');
    txt('outSub', o.name + (o.protocol==='govee'?' · Govee LAN': ' · ' + o.pixels + ' LEDs · ' + o.fps + ' fps'));
    $('ambientOut').hidden=o.protocol!=='govee';
    $('enable').classList.toggle('on', o.enabled);
    $('enable').lastElementChild.textContent = o.native ? 'WLED native' : o.enabled ? 'Stop output' : 'Start output';
    txt('current', (o.native ? 'Reserved' : o.enabled ? 'Armed' : 'Saved') + ' · ' + descriptor(o).name);
  }
  function refresh(keepLook = false) {
    advancedBefore=null;
    const pending = keepLook && changed && draft?.id === active
      ? { ...presetCopy(draft), brightness: draft.brightness } : null;
    draft = Object.assign(clone(chosen()), pending);
    compareSaved = false;
    changed = !!pending;
    resetDisplay();
    topBar();
    editor();
    gallery();
    push();
  }
  async function api(path, data) {
    const res = await fetch(
      'api/' + path,
      data
        ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }
        : {},
    );
    if (!res.ok) {
      throw Error((await res.text()).slice(0, 180) || 'SpinFX could not complete that request.');
    }
    return res.json();
  }
  async function commit(next, success) {
    if (saving) throw Error('Save already in progress.');
    saving = true;
    $('target').disabled = true;syncPick($('target'));
    try {
      cfg = await api('save', next);
      if (!chosen()) active = cfg.outputs[0].id;
      topBar();
      note(success);
    } finally {
      saving = false;
      $('target').disabled = false;syncPick($('target'));
    }
  }
  let previewPalette;
  function push() {
    // Drop the previous colours from the trail. A paused preview accepts
    // just one frame of the new palette without starting playback.
    if (draft && (selectPage === 'studio' || deep)) {
      const o = compareSaved ? chosen() : draft;
      const m = o.motion;
      const signature = JSON.stringify([o.palette, o.stops, m.reactive_palette,
        m.palette_mix, m.palette_lock, m.palette_smooth_ms]);
      if (signature !== previewPalette) {
        previewPalette = signature;
        resetDisplay();
      }
    }
    if(deep && draft.focus) for(const b of $('focusRecipes').querySelectorAll('[data-layer]')){
      const match=draft.focus[b.dataset.layer]!=='off';
      b.setAttribute('aria-pressed',String(match));
    }
    liveDeck?.sync(changed);
    if (ws?.readyState === 1)
      ws.send(JSON.stringify({
        output: selectPage==='creator'?creator.preview():selectPage==='live'?chosen():previewOutput(), preview_id: ++seq,
        show: selectPage==='live'?liveDeck.spec():undefined,
        compact: (selectPage !== 'studio' && selectPage!=='live' && selectPage!=='creator' && (!deep || $('monitorRack').hidden)) || document.hidden,
      }));
    $('draftLabel').hidden = !changed || (selectPage !== 'studio' && !deep);
    $('restoreAdvanced').hidden=!advancedBefore;
    txt('dockNote',changed?'Draft changes · '+chosen().name:'Saved · '+chosen().name);
    txt('brightnessValue', Math.round(100 * draft.brightness) + '%');
    $('apply').disabled = !changed;
    $('undo').disabled = !changed;
  }
  function edit() {
    changed = true;
    if (compareSaved) {
      compare(false);
      return;
    }
    push();
  }
  function switchTab(name) {
    if (name === 'saved') listPresets();
    $('openSave').hidden = name === 'saved' && !deep;

    all('#editTabs button').forEach((b) => {
      b.classList.toggle('on', b.dataset.tab === name);
      b.setAttribute('aria-pressed', String(b.dataset.tab === name));
      $(b.dataset.tab).hidden = b.dataset.tab !== name;
    });
  }
  function toggleFavourite(k) {
    if (favourite.has(k)) favourite.delete(k);
    else favourite.add(k);
    try {
      localStorage.setItem('spinfx-favourites', JSON.stringify([...favourite]));
    } catch {}
    syncHeart();
    gallery();
  }
  function gallery() {
    const q = $('search').value.trim().toLowerCase();
    const list = [...personal(),...meta.effects].filter(
      (e) =>
        ((filter === 'Favourites' && favourite.has(e.id)) ||
          (filter === 'Matrix' && e.layout === 'matrix') ||
          (filter === 'LED strip' && e.layout !== 'matrix')) &&
        q
          .split(/\s+/)
          .every((word) => word==='new' && !e.user ? isNew(e) :
            [e.name, kind(e), actionOf(e), e.description, shortLayout(e), ...(e.roles || []), isNew(e) ? 'new multiband' : e.roles ? 'multiband':'']
              .join(' ')
              .toLowerCase()
              .includes(word),
          ),
    );
    const order = $('order').value;
    const rank = (e) => (recent.includes(e.id) ? recent.indexOf(e.id) : 1000);
    if (order === 'az') list.sort((a, b) => a.name.localeCompare(b.name));
    else if (order === 'recent') list.sort((a, b) => rank(a) - rank(b));
    else if (filter!=='Favourites') {
      const feature = [
        'mix_ray_crossfire','mix_zone_gold','mix_zone_mouth','mix_ray_portal','mix_zone_cradle',
        'mix_ray_firework','mix_zone_domino','mix_ray_morse','mix_ray_frost','mix_zone_paws',
        'mix_zone_swing','mix_ray_match','mix_zone_mallet','mix_ray_arrows','mix_ray_sonar',
        'mix_zone_stack','mix_ray_pan','mix_zone_pool','mix_ray_gravity','mix_zone_bond',
        'mix_ray_glider','mix_zone_curtain','mix_ray_shuttle','mix_zone_gear','mix_ray_volley',
        'mix_zone_loom','mix_ray_fountain','mix_zone_film','mix_ray_wick','mix_zone_meter','mix_ray_tide','mix_zone_bloom',
        'spectrum', 'energy', 'mix_slipstream', 'mix_aftershock', 'mix_horizon',
        'mix_shards', 'mix_fireflies', 'mix_train', 'mix_recoil', 'mix_lens',
        'mix_tape', 'mix_tug', 'mix_glasshouse', 'mix_antenna', 'mix_seismo',
        'wled-156', 'equalizer2d', 'line_flipboard',
        'grid_harbour', 'line_ink', 'grid_plan', 'line_negative',
        'grid_steps', 'wled-139',
      ];
      const score = (e) => (e.user ? -1 : feature.includes(e.id) ? feature.indexOf(e.id) : isNew(e) ? 101 : 200);
      list.sort((a, b) => score(a) - score(b));
    }
    txt('total', list.length);
    $('prev').disabled = $('next').disabled = list.length < 2;
    $('grid').replaceChildren();
    for (const e of list) {
      const tile = node('div', null, 'tile'),
        btn = node('button', null, 'card' + (e.id === effect().id ? ' selected' : ''));
      const art = node('img');
      art.src = artFor(e);
      art.alt = '';
      art.loading = 'lazy';
      btn.title = e.description;
      btn.setAttribute('aria-pressed', String(e.id === effect().id));
      btn.dataset.effect = e.id;
      const info = node('small', actionOf(e) || kind(e));
      const badge = node('b', shortLayout(e), e.layout === 'matrix' ? 'matrix' : 'linear');
      info.append(badge);
      btn.append(art, node('span', e.name), info);
      if(e.user)btn.dataset.edition='Yours';
      const heart = node('button', null, 'icon star' + (favourite.has(e.id) ? ' on' : ''));
      heart.innerHTML = icon('heart');
      heart.setAttribute('aria-label', 'Favourite ' + e.name);
      heart.setAttribute('aria-pressed',String(favourite.has(e.id)));
      heart.onclick = () => toggleFavourite(e.id);
      btn.onclick = () => {
        if(e.user){loadLook(e.user,e.name);return;}
        advancedBefore=null;
        if (draft.effect !== e.id || composed(draft)){
          draft.details={};section='';
        }
        draft.composition={};
        draft.effect = e.id;
        remember(e.id);
        resetDisplay();
        edit();
        editor();
        switchTab('style');
        all('.card').forEach((c) => {
          const sel = c.dataset.effect === e.id;
          c.classList.toggle('selected', sel);
          c.setAttribute('aria-pressed', String(sel));
        });
        if (innerWidth <= 720 || $('hero').getBoundingClientRect().top < 0)
          $('studio').scrollIntoView({ block: 'start', behavior: 'instant' });
      };
      tile.append(btn, heart);
      $('grid').append(tile);
    }
    if (!list.length)
      $('grid').append(
        node(
          'div',
          filter === 'Favourites'
            ? 'Use the heart on an effect to keep it here.'
            : 'No matches. Try another name or collection.',
          'empty',
        ),
      );
  }
  function range(parent, title, val, lo, hi, step, format, fn) {
    const l = node('label', null, 'slider'),
      r = node('span', null, 'row spread'),
      v = node('output'),
      i = node('input');
    i.type = 'range';
    i.min = lo;
    i.max = hi;
    i.step = step;
    i.value = val;
    i.setAttribute('aria-label', title);
    function sync() {
      v.textContent = format(+i.value);
      paintRange(i, v.textContent);
    }
    i.oninput = () => {
      fn(+i.value);
      sync();
      edit();
    };
    sync();
    r.append(node('span', title), v);
    l.append(r, i);
    $(parent).append(l);
  }
  function colours() {
    $('scheme').value =
      Object.keys(palettes).find((k) => palettes[k].join() == draft.palette.join()) || 'Custom';
    $('swatches').replaceChildren();
    $('gradientJump').textContent = draft.stops?.length
      ? draft.stops.length + ' gradient stops'
      : 'Edit gradient';
    if (draft.stops?.length) $('scheme').value = 'Custom';
    syncPick($('scheme'));
    if (draft.stops?.length) {
      const ramp = fieldButton('', () => $('gradientJump').click(), 'colourRamp');
      ramp.style.background = gradientFor(draft);
      ramp.setAttribute('aria-label', 'Edit gradient stops');
      $('swatches').append(ramp);
      return;
    }
    draft.palette.forEach((c, k) => {
      const pick = node('input');
      pick.type = 'color';
      pick.value = c;
      pick.setAttribute('aria-label', 'Colour ' + (k + 1));
      pick.oninput = () => {
        if (draft.stops?.length) {
          if (
            !confirm(
              'Switch to five evenly spaced colours? You can edit individual stops under Advanced instead.',
            )
          ) {
            pick.value = c;
            return;
          }
          draft.stops = [];
        }
        draft.palette[k] = pick.value;
        $('scheme').value = 'Custom';
        syncPick($('scheme'));
        edit();
      };
      $('swatches').append(pick);
    });
  }
  function special() {
    const container = $('sliders');
    function check(k, title) {
      const label = node('label', null, 'check extra'),
        box = node('input');
      box.type = 'checkbox';
      box.checked = draft[k];
      box.onchange = () => {
        draft[k] = box.checked;
        edit();
      };
      label.append(box, node('span', title));
      container.append(label);
    }
    switch (composed(draft)?'creator':draft.effect) {
      case 'equalizer2d':
        check('peaks', 'Peak markers');
        break;
      case 'energy':
        check('additive', 'Add overlapping colours');
        break;
    }
  }
  const bandNames = ['Kick', 'Bass', 'Mids', 'Treble'];
  const mixNames = [...bandNames, 'Beat', 'Downbeat', 'Transient', 'Spectrum', 'Loudness'];
  const mixRows = [];
  let beforeSolo = null;
  const musicSelected = () => draft.signal_gains.some((gain, i) => gain > 0 && (draft.react_bands & (16 << i)));
  const naturalOrder = 'kbmh';
  const orderOf = () => draft.details?.order || naturalOrder;
  const bandLabel = (key) => bandNames[naturalOrder.indexOf(key)];
  function describeLook() {
    const e = effect();
    if (!e.roles || orderOf() === naturalOrder) return e.description;
    return e.roles.map((role, i) => bandLabel(orderOf()[i]) + ' → ' + role).join(' · ');
  }
  function setRoles(order, message) {
    if (!effect().roles || order === orderOf()) return;
    if (!Object.keys(draft.details).length) draft.details = clone(customDefaults());
    draft.details.order = order;
    resetDisplay();
    txt('desc', describeLook());
    drawMix();
    txt('roleChange', message);
    edit();
  }
  function showRoles(e) {
    const root = $('roleRows');
    $('roleMap').hidden = !e.roles;
    if (!e.roles) {
      root.replaceChildren();
      delete root.dataset.forEffect;
      return;
    }
    if (root.dataset.forEffect !== e.id) {
      root.replaceChildren();
      root.dataset.forEffect = e.id;
      txt('roleChange', '');
      const header = node('div',null,'roleLine roleTitle');
      header.setAttribute('aria-hidden','true');
      header.append(node('span','Motion'));
      for (const c of naturalOrder) {
        const col = node('span',bandLabel(c));
        col.dataset.lane = c;
        header.append(col);
      }
      root.append(header);
      e.roles.forEach((name,i) => {
        const row = node('div',null,'roleLine roleBody');
        row.setAttribute('role','group');
        row.setAttribute('aria-label',name);
        row.append(node('span',name,'roleName'));
        for (const c of naturalOrder) {
          const slot = fieldButton('', () => {
            const order = [...orderOf()];
            order[i]=c;
            setRoles(order.join(''),bandLabel(c)+' controls '+name+'.');
          },'roleSlot');
          slot.dataset.lane = c;
          slot.setAttribute('aria-describedby','roleHint');
          slot.onkeydown = ev => {
            const j = naturalOrder.indexOf(c);
            const at = {ArrowLeft:[i,j-1],ArrowRight:[i,j+1],ArrowUp:[i-1,j],ArrowDown:[i+1,j]}[ev.key];
            if (!at) return;
            ev.stopPropagation();ev.preventDefault();
            const [r,col] = at;
            if(r>=0 && r<4 && col>=0 && col<4) root.children[r+1].children[col+1].focus();
          };
          row.append(slot);
        }
        root.append(row);
      });
    }
    const order=orderOf();
    $('restoreRoles').disabled = order === naturalOrder;
    const music = musicSelected();
    const muted = c => !music && (!(draft.react_bands & (1<<naturalOrder.indexOf(c))) || draft.gains[naturalOrder.indexOf(c)] === 0);
    for(const btn of $('routeAll').querySelectorAll('button')){
      const c=btn.dataset.lane;
      btn.setAttribute('aria-pressed', String(order===c.repeat(4)));
      btn.classList.toggle('unheard',muted(c));
    }
    const noSignal=[...order].every(muted);
    txt('roleHint', noSignal ? 'Every assigned band is muted. Enable a source or raise its gain above.' :
      music ? 'Music signals feed all four bands. Choose which band controls each row after mixing.' :
      'Pick one band per row, or set all four at once. A band can control several rows.');
    $('roleHint').classList.toggle('silent',noSignal);
    for (const el of root.querySelectorAll('[data-lane]')) el.classList.toggle('unheard',muted(el.dataset.lane));
    [...root.querySelectorAll('.roleBody')].forEach((row,i) => {
      const key=order[i];
      row.classList.toggle('roleOff',muted(key));
      row.firstChild.textContent=e.roles[i]+(muted(key)?' · off':'');
      for (const btn of row.querySelectorAll('button')) {
        const c=btn.dataset.lane;
        btn.setAttribute('aria-pressed',String(c===key));
        btn.setAttribute('aria-label',e.roles[i]+' · '+bandLabel(c)+(muted(c)?' (off)':''));
        btn.title = c===key ? bandLabel(c)+' controls '+e.roles[i] : 'Use '+bandLabel(c)+' for '+e.roles[i];
      }
    });
  }
  function drawMix() {
    showRoles(effect());
    const mask = draft.react_bands;
    const names = mixNames.filter((_, i) => mask & (1 << i));
    const single = effect().roles && new Set(orderOf()).size === 1 ? bandLabel(orderOf()[0]) : '';
    const summary = mask === 15 ? (single ? 'All rows · ' + single : '4 bands') :
      mask === 511 ? 'All 9' : names.join(' + ');
    txt('bandSummary', summary);
    txt('mixCount', names.length + '/9');
    for (const b of all('#bandSwitches .mixBar button')) {
      b.setAttribute('aria-pressed', String(mask === Number(b.dataset.mask)));
    }
    const independent=(draft.composition?.layers||[]).filter(l=>!l.mute && l.opacity && l.source.startsWith('mix:'));
    const layerMask=independent.reduce((mask,l)=>mask|Number(l.source.slice(4)),0);
    $('mixLayers').hidden=!layerMask;
    if(layerMask)txt('mixLayers',independent.length===1?
      'One Creator layer has its own inputs. Gains here still apply. Change its inputs in Creator → Sound.':
      independent.length+' Creator layers have their own inputs. Gains here still apply. Change inputs in Creator → Sound.');
    let audibleBands = 0;
    for (const {bit, key, index, button, input, output, label, solo} of mixRows) {
      const on = !!(mask & bit), gain = draft[key][index];
      button.setAttribute('aria-pressed', String(on));
      solo.setAttribute('aria-pressed', String(mask === bit));
      label.classList.toggle('mutedBand', !on && !(layerMask & bit));
      input.disabled = !on && !(layerMask & bit);
      if (+input.value !== gain) input.value = gain;
      output.textContent = gain.toFixed(2) + '×';
      paintRange(input, output.textContent);
      if (bit < 16 && on && gain > 0) audibleBands |= bit;
    }
    const detector = draft.sound.detector;
    const muted = !musicSelected() && !audibleBands;
    const conflict = !musicSelected() && ((detector === 'low' && !(audibleBands & 3)) ||
      (detector === 'high' && !(audibleBands & 8)));
    $('mixGuide').classList.toggle('caution', muted || conflict);
    txt('mixGuide', muted && layerMask ? 'Studio mix is muted. Independent Creator layers can still light up.' : muted ? 'The selected gains are zero. Raise a slider to see a response.' :
      conflict ? 'The beat detector uses a muted band. Choose Automatic under Advanced → Sound & beats.' :
      mask === 15 ? 'Tap a band to isolate it, or add music signals below. Solo lets you try one source on its own.' :
      'Tap names to combine sources. Tap Solo to try one, then tap Solo again to return to the mix.');
  }
  function updateMixMeters(f) {
    const music = f.music || {};
    for (const {button, sub, signal, index} of mixRows) {
      const raw = signal ? music[signal] : f.input?.[index];
      const level = Array.isArray(raw) ? Math.max(0, ...raw) : raw || 0;
      button.style.setProperty('--mixInput', Math.max(0, Math.min(1, level)));
      if (signal) {
        const src = (music.source?.[signal] || 'Waiting').replace('Estimated', 'Est.');
        if (sub.textContent !== src) sub.textContent = src;
      }
    }
    txt('mixTempo', music.bpm ? Math.round(music.bpm) + ' BPM' : '— BPM');
    txt('quickLevels', 'Mix peak · ' + Math.round(100 * Math.max(0, ...(f.tuned || []))) + '%');
  }
  function chooseMix(mask, restore = null) {
    beforeSolo = restore;
    if (mask === draft.react_bands) return;
    draft.react_bands = mask;
    drawMix();
    resetDisplay();
    edit();
  }
  function bindMix() {
    for (const b of all('#bandSwitches .mixBar button')) {
      b.onclick = () => chooseMix(Number(b.dataset.mask));
    }
    const ranges = ['28–100 Hz', '100–315 Hz', '315–2500 Hz', '2.5–16.5 kHz'];
    mixNames.forEach((name, i) => {
      const bit = 1 << i, signal = i >= 4 ? name.toLowerCase() : null;
      const key = signal ? 'signal_gains' : 'gains', index = signal ? i - 4 : i;
      const row = node('div', null, 'sourceRow');
      row.style.setProperty('--channel', signal ? 'var(--signal)' : 'var(--' + name.toLowerCase() + ')');
      const button = fieldButton(name, () => {
        const old = draft.react_bands;
        // Keep one-tap band isolation from the classic mix. A fifth source
        // joins the four directly. In a custom mix each tap flips one bit.
        chooseMix(old === 15 && !signal ? bit : (old ^ bit) || 15);
      }, 'sourceName');
      button.dataset.mask = bit;
      const meter = node('i');
      meter.setAttribute('aria-hidden', 'true');
      button.append(meter);
      const label = node('label'), meterText = node('span'), output = node('output');
      const sub = node('small', ranges[i] || 'Waiting');
      const input = node('input');
      Object.assign(input, {type: 'range', min: 0, max: 3, step: 0.01});
      input.setAttribute('aria-label', i === 0 ? 'Sub & kick' : name);
      input.oninput = () => {
        draft[key][index] = +input.value;
        drawMix();
        edit();
      };
      meterText.append(sub, output);
      label.append(meterText, input);
      const solo = fieldButton('Solo', () => {
        if (draft.react_bands === bit) chooseMix(beforeSolo || 15);
        else chooseMix(bit, beforeSolo || draft.react_bands);
      }, 'sourceSolo');
      solo.setAttribute('aria-label', 'Solo ' + name);
      row.append(button, label, solo);
      $(signal ? 'signalMixers' : 'mixers').append(row);
      mixRows.push({bit, key, index, button, input, output, label, solo, sub, signal});
    });
    updateMixMeters({});
    click('mixLive', () => setPage('live'));
    for(const c of naturalOrder){
      const b=fieldButton(bandLabel(c),()=>setRoles(c.repeat(4),bandLabel(c)+' controls all four rows.'));
      b.dataset.lane=c;
      b.setAttribute('aria-label','Set all rows to '+bandLabel(c));
      $('routeAll').append(b);
    }
    click('restoreRoles', () => setRoles(naturalOrder, 'Original roles restored.'));
    click('bandJump', () => {
      switchTab('mix');
      $('bandSwitches').querySelector('[aria-pressed=true]').focus({ preventScroll: true });
    });
  }
  function editor() {
    const e = effect();
    if (deep) {
      renderAdvanced();
      compare(false);
    }
    $('editBuild').hidden=!composed(draft);
    txt('family', (composed(draft)?'Creator':actionOf(e)||shortLayout(e)).toUpperCase());
    txt('layoutLabel', shortLayout(e));
    $('layoutLabel').classList.toggle('matrix', e.layout === 'matrix');
    txt('name', e.name);
    txt('desc', describeLook());
    syncHeart();
    $('sliders').replaceChildren();
    beforeSolo = null;
    colours();
    const labels = { brightness: 'Brightness', speed: 'Speed', intensity: 'Intensity' };
    for (const [k, name] of Object.entries(labels)) {
      range(
        'sliders',
        name,
        draft[k],
        0,
        1,
        0.01,
        (x) => Math.round(x * 100) + '%',
        (x) => (draft[k] = x),
      );
    }
    special();
    drawMix();
    for (const k of ['mirror', 'flip']) {
      $(k).checked = draft[k];
      $(k).onchange = () => {
        draft[k] = $(k).checked;
        edit();
      };
    }
    listPresets();
  }

  function raw(s) {
    return Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
  }
  function fit(canvas) {
    const r = canvas.getBoundingClientRect(),
      d = Math.min(2, window.devicePixelRatio || 1);
    if (!r.width) return null;
    const W = Math.round(r.width * d),
      H = Math.round(r.height * d);
    if (canvas.width !== W || canvas.height !== H) {
      canvas.width = W;
      canvas.height = H;
    }
    const c = canvas.getContext('2d');
    c.setTransform(d, 0, 0, d, 0, 0);
    c.clearRect(0, 0, r.width, r.height);
    return [c, r.width, r.height];
  }
  function colour(rgb, i, f = 1) {
    return (
      'rgb(' +
      Math.min(255, Math.round(rgb[3 * i] * f)) +
      ',' +
      Math.min(255, Math.round(rgb[3 * i + 1] * f)) +
      ',' +
      Math.min(255, Math.round(rgb[3 * i + 2] * f)) +
      ')'
    );
  }
  function draw(canvas, rgb, rows, trail = false) {
    const size = fit(canvas);
    if (!size) return;
    const [c, w, h] = size,
      n = rgb.length / 3;
    if (canvas === $('hero') && (rows > 1 || !trail)) {
      ledSurface(c, w, h, rgb, rows);
      return;
    }
    if (rows > 1 || !trail) {
      const cols = n / rows,
        sw = cols > 1 ? (w * 0.92) / cols : w * 0.88,
        sh = rows > 1 ? (h - 86) / rows : Math.min(36, h * 0.46),
        start = (w - cols * sw) / 2;
      const fw = rows > 1 ? Math.min(sw, sh) : sw;
      for (let i = 0; i < n; i++) {
        const x = ((i % cols) - cols / 2) * fw + w / 2,
          y = h * 0.51 + (Math.floor(i / cols) - rows / 2) * sh;
        c.fillStyle = colour(rgb, i);
        c.fillRect(x, y, Math.max(0.45, fw * 0.91), Math.max(0.45, sh * 0.89));
        if (rows === 1 && h > 65) {
          const g = c.createLinearGradient(x, y - sh * 1.4, x, y + 2.4 * sh);
          g.addColorStop(0, 'transparent');
          g.addColorStop(0.5, colour(rgb, i, 1.55));
          g.addColorStop(1, 'transparent');
          c.globalAlpha = 0.26;
          c.fillStyle = g;
          c.fillRect(x, y - sh * 1.4, fw, 3.8 * sh);
          c.globalAlpha = 1;
        }
      }
      return;
    }
    // A time surface built from successive frames. The lower edge is the newest strip.
    const m = history.length,
      steps = Math.min(n, 154),
      bottom = h * 0.79,
      depth = h * 0.48;
    // Rasterize the surface once per update. Avoid thousands of GPU gradient stops.
    const widthPx = Math.ceil(w),
      heightPx = Math.ceil(h);
    const graphic = c.createImageData(widthPx, heightPx),
      px = graphic.data;
    const gain = Math.min(
      5.4,
      1.75 / Math.max(0.1, compareSaved ? chosen().brightness : draft.brightness) ** 0.92,
    );
    const elev =
      (h * 0.188) / Math.pow(Math.max(0.17, compareSaved ? chosen().brightness : draft.brightness), 0.517);
    for (let j = m - 1; j >= 0; j--) {
      const row = history[j],
        z = j / Math.max(1, m - 1),
        yr = bottom - z * depth;
      const width = w * (0.85 - 0.26 * z),
        left = (w - width) * 0.5 + w * (z - 0.5) * 0.082;
      const scale = (row.length / 3 - 1) / width;
      const mult = gain * (j === 0 ? 1.35 : 1.16 - 0.72 * z);
      let prev = -1;
      for (let xx = 0; xx < width; xx++) {
        const v = xx * scale,
          i = Math.floor(v),
          a = v - i,
          ii = 3 * i,
          kk = Math.min(ii + 3, row.length - 3);
        const r = row[ii] * (1 - a) + row[kk] * a,
          g = row[ii + 1] * (1 - a) + row[kk + 1] * a,
          b = row[ii + 2] * (1 - a) + row[kk + 2] * a;
        const y =
          yr -
          elev * Math.pow(Math.max(r, g, b) / 255, 0.68) * (1 - z * 0.4) +
          Math.sin((xx / width - 0.45) * 3) * h * 0.04;
        if (prev < 0) prev = y;
        const thick = j === 0 ? 1.6 : 1,
          head = Math.min(prev, y),
          tail = Math.max(prev, y);
        const halo = j % 3 === 0 ? 5 : 0,
          xx0 = Math.round(xx + left);
        for (
          let k = Math.max(0, Math.floor(head - thick) - halo);
          k <= Math.min(heightPx - 1, Math.ceil(tail + thick) + halo);
          k++
        ) {
          const dist = Math.max(head - k, k - tail, 0),
            f = mult * (Math.max(0, thick - dist) + (halo ? 0.12 * (1 - dist / 6) : 0));
          if (f <= 0) continue;
          const idx = (k * widthPx + xx0) * 4;
          px[idx] += r * f;
          px[idx + 1] += g * f;
          px[idx + 2] += b * f;
          px[idx + 3] = Math.max(px[idx], px[idx + 1], px[idx + 2]) > 6 ? 255 : 0;
        }
        prev = y;
      }
    }
    if (!draw.buffer) draw.buffer = document.createElement('canvas');
    const buf = draw.buffer;
    if (buf.width !== widthPx || buf.height !== heightPx) {
      buf.width = widthPx;
      buf.height = heightPx;
    }
    buf.getContext('2d').putImageData(graphic, 0, 0);
    c.save();
    c.globalCompositeOperation = 'lighter';
    c.globalAlpha = 0.56;
    c.filter = 'blur(8px)';
    c.drawImage(buf, 0, 0, w, h);
    c.filter = 'none';
    c.globalAlpha = 1;
    c.drawImage(buf, 0, 0, w, h);
    c.restore();
    const a = c.createLinearGradient(w * 0.04, 0, w * 0.96, 0);
    for (let i = 0; i < n; i++)
      a.addColorStop(
        i / (n - 1 || 1),
        colour(
          rgb,
          i,
          Math.min(4.5, 1.3 / Math.max(0.16, compareSaved ? chosen().brightness : draft.brightness)),
        ),
      );
    c.fillStyle = a;
    c.globalAlpha = 0.85;
    c.shadowColor = 'transparent';
    c.shadowBlur = 8;
    const dots = Math.min(210, n);
    const gap = (w * 0.92) / dots;
    for (let x = 0; x < dots; x++)
      c.fillRect(w * 0.04 + x * gap, h * 0.845, gap * 0.82, Math.min(7, gap * 1.3));
    c.shadowBlur = 0;
    c.globalAlpha = 1;
  }
  function audition(rgb, rows, bands) {
    if (document.hidden || (held && history.length)) return;
    if (history[0] && (lastRows !== rows || history[0].length !== rgb.length)) history = [];
    lastRows = rows;
    all('#screens [data-view]').forEach((b) => (b.hidden = rows > 1));
    history.unshift(rgb);
    if (history.length > 48) history.pop();
    draw($('hero'), rgb, rows, screen === 'trail');
    txt(
      'shape',
      (rows > 1
        ? rgb.length / 3 / rows + ' × ' + rows + ' matrix'
        : ($('geometry').value === 'strip' ? 180 : draft.pixels) + ' LEDs') +
        '  ·  ' +
        (profiles[draft.mode]),
    );
    txt(
      'viewLabel',
      rows > 1 ? '2D Matrix' : screen === 'trail' ? 'Newest ↓' : screen === 'ring' ? 'Ring view' : 'Pixel view',
    );
    Array.from($('meter').children).forEach(
      (b, i) =>
        (b.style.height =
          3 + Math.max(0, Math.sin(i * 0.9 + 1.1) * 0.26 + 0.74) * (bands[Math.floor(i / 5)] || 0) * 24 + 'px'),
    );
  }
  function rows(id, entries) {
    const dest = $(id);
    dest.replaceChildren();
    for (const [label, value] of Object.entries(entries)) {
      const row = node('div', null, 'readout');
      row.append(node('span', label), node('b', value ?? '—'));
      dest.append(row);
    }
  }
  const linkStates = {
    stopped: ['Paused', 'Start this output and play music to measure the controller.'],
    off: ['Off', 'Latency checks are disabled for this output.'],
    local: ['Local test', 'Loopback outputs do not measure your network.'],
    idle: ['Waiting for music', 'Checks pause during silence, an output hold or an interruption.'],
    warming: ['Starting', 'Waiting for a few seconds of continuous playback.'],
    measuring: ['Measuring', 'Collecting an initial set of replies during playback.'],
    unknown: ['Inconclusive', 'Too few valid replies. The controller may ignore ping. No latency verdict.'],
    confirming: ['Checking again', 'One set of replies was slow. Collecting a second set before raising a warning.'],
    normal: ['No sustained delay', 'Recent replies stayed below the warning threshold overall. Individual delays can still occur.'],
    warning: ['Repeated delays', 'Replies were slow in two consecutive sets of 20 checks. If the lights stutter, try the steps below.'],
    waiting: ['Waiting', 'Waiting for current output data.'],
  };
  let linkTimer;
  function staleLink() {
    last = null;
    $('report').disabled = true;
    $('linkAlert').hidden = true;
    $('linkPanel').dataset.state = 'waiting';
    txt('linkBadge', 'Waiting');
    txt('linkContext', 'Waiting for current output data.');
    for (const id of ['linkMedian','linkP95','linkSlow','linkCount']) txt(id, '—');
    txt('linkSample', '');
  }
  function showLink(t, outputs, revision) {
    const L = t.latency || { state: 'waiting' };
    const [label, explanation] = linkStates[L.state] || linkStates.waiting;
    const delayed = outputs.filter(o => o.latency?.state === 'warning');
    const here = L.state === 'warning';
    $('linkPanel').hidden=chosen().protocol==='govee';
    const affected = delayed.map(o => cfg.outputs.find(d => d.id === o.id && d.host === o.host)?.name || o.host);
    const show = delayed.length && revision === cfg.revision && (selectPage !== 'signal' || !here);
    if (show) txt('linkMessage', 'Repeated controller delays · ' + affected.join(', '));
    $('linkAlert').hidden = !show;
    if (selectPage !== 'signal') return;
    $('linkPanel').dataset.state = L.state;
    txt('linkBadge', label);
    txt('linkContext', explanation);
    const ms = n => n == null ? '—' : n + ' ms';
    txt('linkMedian', ms(L.median_ms));
    txt('linkP95', L.replies >= 16 ? ms(L.p95_ms) : '—');
    txt('linkSlow', L.replies ? L.slow + ' / ' + L.replies : '—');
    txt('linkCount', L.attempts ? L.replies + ' / ' + L.attempts : '—');
    const next = L.size && L.state !== 'unknown'
      ? (L.attempts === L.size ? 'Last completed set shown · next set ' : 'Current set · ') +
        L.progress + ' of ' + L.size + ' checks. ' : '';
    txt('linkSample', next + 'Round trip from the SpinFX host. Warnings require two slow sets in a row.');
  }
  function incoming(f) {
    if(f.preview_issue){
      if(f.preview_id===seq)note(f.preview_issue);
      return;
    }
    if (f.error) {
      stopSharing();
      note(f.error);
      return;
    }
    if (f.preview_id !== seq) return;
    latestInfo = f;
    liveDeck?.read(f,selectPage,held);
    receivedAt = performance.now();
    if (!f.compact) {meters(f); if(deep) scopeFrame(raw(f.pixels),f.rows);}
    if (!$('mix').hidden && selectPage === 'studio' && !f.compact) {
      updateMixMeters(f);
      const header = $('roleRows').firstElementChild;
      if (header) f.tuned.forEach((x,i) => {
        header.children[i+1].style.setProperty('--bandLevel',Math.max(0,Math.min(100,Math.round(100*x)))+'%');
      });
    }
    if (f.revision > cfg.revision && !saving && !warning) {
      warning = true;
      $('outdated').hidden = false;
      $('syncTab').onclick = () => location.reload();
      note('Another controller changed this project. Reload to sync.');
    }
    const a = f.audio,
      t = f.outputs.find((o) => o.id === active) || {};
    const title =
      {
        idle: 'Waiting for sound',
        tab: 'Browser tab',
        microphone: 'Room microphone',
        udp: 'Local PCM',
        sendspin: 'Sendspin',
        toothspin: 'ToothSpin · lights only',
        bluetooth: 'ToothSpin · direct',
      }[a.source] || a.source;
    txt('audioState', title);
    if (selectPage === 'audio') {
      updateBluetooth(a);
      window.spinConnections?.update(f, cfg, active, radio, meta.studio_ingress);
      txt('beatStatus',a.timing?.mode || 'Music timing off');
      txt('inputRead', a.playing ? title : a.connected ? 'Sendspin ready' :
        a.toothspin?.connected ? 'Lights-only player ready' : 'Waiting for sound');
      [...$('levels').children].forEach((cell, i) => {
        const percent = Math.round(f.input[i] * 100) + '%';
        cell.style.setProperty('--fill', percent);
        cell.lastElementChild.textContent = percent;
      });
    }
    txt('audioError', a.error || '');
    if (t.error) txt('current', t.error);
    txt(
      'connect',
      t.error ? 'Output error' : a.playing ? title : a.connected ? 'Sendspin ready' : 'Engine online',
    );
    $('connect').classList.toggle('live', !t.error);
    const connected=a.playing||['tab','microphone','udp','sendspin','bluetooth','toothspin'].includes(a.source)&&f.input.some(x=>x>0);
    const quiet=!connected&&!f.input.some(x=>x>0);
    txt('monitorLabel',held?'Preview paused':quiet?'Input preview':title);
    $('awaiting').hidden=!quiet||held||f.compact;
    txt('track',quiet?'Waiting for sound':a.title||title);
    txt('artist',a.error || (quiet?(a.connected?'Sendspin connected · play music':'Choose an input in Audio'):a.artist||'Live audio analysis'));
    if(deep)txt('scopeSource',quiet?'Waiting for sound':title);
    if(selectPage==='creator' && !f.compact)creator.frame(raw(f.pixels),f.rows,f.tuned,quiet?'Waiting for sound':title,f.ambient,f.audio.timing,f);
    if(selectPage==='studio'&&f.ambient){
      const lit=f.ambient.some(c=>c>0);
      $('ambientOut').firstElementChild.style.background=lit?'rgb('+f.ambient.join(',')+')':'transparent';
      $('ambientOut').lastElementChild.textContent=lit?'Govee · whole-light preview':'Govee · hold last colour';
    }
    if (selectPage === 'studio' && !f.compact) audition(raw(f.pixels), f.rows, f.bands);
    clearTimeout(linkTimer);
    linkTimer = setTimeout(staleLink, 4500);
    showLink(t, f.outputs, f.revision);
    if (selectPage === 'signal') {
      const ago = (v) => (v == null ? '—' : v + ' s ago');
      const count = (n, at) => (n || 0) + (at == null ? '' : ' · ' + ago(at));
      const selected = a.source === 'toothspin' ? a.toothspin || a : a;
      const input = {
        Source: title,
        Sendspin: a.synced ? 'Synchronized' : a.connected ? 'Connected' : 'Disconnected',
        'Main group': a.group_name || '—',
        'Music timing': a.timing?.mode || 'Off',
        'Hits / beats / bar starts': [a.timing?.peaks, a.timing?.beats, a.timing?.bars].map(x=>x??0).join(' / '),
        'Late markers': a.timing?.late ?? 0,
        ...window.spinIntervals.update(a),
        'Main disconnects': count(a.disconnects, a.disconnect_age_s),
        'Main starts / ends / clears': [a.stream_starts, a.stream_ends, a.stream_clears]
          .map((v) => v ?? 0).join(' / '),
        'Main stream event': a.stream_event ? a.stream_event + ' · ' + ago(a.event_age_s) : '—',
        'Last input block': ago(selected.delivery_age_s),
        'Lights-only player': receiverState(a.toothspin, a.source)[0],
        'Lights-only blocks': a.toothspin?.blocks ?? 0,
        'Lights-only drops': a.toothspin?.drops ?? 0,
        'Lights-only disconnects': count(a.toothspin?.disconnects, a.toothspin?.disconnect_age_s),
        'Lights-only issue': a.toothspin?.error || 'None',
        Format: a.codec || '—',
        'Sample rate': a.sample_rate || '—',
        'Audio blocks': a.blocks,
        'Dropped blocks': a.drops,
        'Late blocks / queue drops': [selected.late_drops, selected.queue_drops].map(v => v ?? 0).join(' / '),
        'Peak playout lateness': selected.peak_playout_late_ms == null ? '—' : selected.peak_playout_late_ms + ' ms',
        'Decode errors': a.decode_errors,
        Microphone: a.mic_state,
        'UDP receiver': a.udp_listening ? 'Listening' : 'Off',
        'Input levels': f.input.map((x) => Math.round(x * 100)).join(' · '),
        Issue: a.error || 'None',
      };
      const output = {
        Controller: t.host || chosen().host || 'Unassigned',
        'Live effect': t.composition_name || meta.effects.find(e=>e.id===t.effect)?.name || descriptor(chosen()).name,
        Target: (t.target_fps ?? chosen().fps) + ' fps',
        Sending: (t.frames_per_second || 0) + ' fps',
        State: chosen().native ? 'Reserved for WLED' : t.error ? 'Output error' : t.send_state || '—',
        'Silence hold': (t.hold_ms ?? chosen().device.hold_ms) + ' ms',
        'Shortest gap': (t.min_gap_ms || 0) + ' ms',
        'Longest gap': (t.max_gap_ms || 0) + ' ms',
        'Total frames sent': t.sent_frames ?? 0,
        'Full-strip red frames': count(t.red_frames, t.last_red_s),
        'Gaps ≥ 100 ms': count(t.stalls, t.last_stall_s),
        'Last long gap': t.last_stall_ms == null ? '—' : t.last_stall_ms + ' ms',
        ...(t.protocol === 'wled' && t.last_stall_parts ? {
          'Before drawing': t.last_stall_parts.before_ms + ' ms',
          'Drawing the frame': t.last_stall_parts.render_ms + ' ms',
          'Handing off to UDP': t.last_stall_parts.dispatch_ms + ' ms',
          'Errors during gap': t.last_stall_parts.errors,
        } : {}),
        'Silence releases': count(t.releases, t.last_release_s),
        'Output errors': count(t.send_errors, t.last_error_s),
        'Repeated frames': (t.repeats || 0) + ' / ' + (t.frames || 0),
        'Last send': t.last_frame_age_s == null ? '—' : t.last_frame_age_s + ' s',
        Issue: t.error || 'None',
      };
      if(t.protocol==='govee'){
        output.Protocol='Govee LAN · UDP 4003';
        output.Target='Up to 5 changes/s';
        output.Sending=(t.frames_per_second||0)+' /s';
        output['Last RGB sent']=t.last_rgb?.join(' · ')||'None yet';
        output['Longest gap']='On change';
        for(const k of ['Repeated frames','Full-strip red frames','Gaps ≥ 100 ms','Shortest gap','Last long gap'])delete output[k];
      }
      if (!last || performance.now() - last.updated > 240) {
        txt('inputStat', title);
        txt('fpsStat', output.Sending);
        txt('gapStat', output['Longest gap']);
        txt('dropStat', String(a.drops ?? 0));
        rows('receive', input);
        rows('send', output);
        txt('timingHint', t.protocol === 'govee'
          ? 'Govee receives one colour for the whole lamp, up to five changes per second. The count shows commands sent. Check the lamp itself for confirmation.'
          : 'Frame rate, gaps and repeats cover five seconds. Totals cover this run. A long gap shows where time passed on the sender. The wait before drawing includes any retries. If sends stay steady while the lights freeze, check WLED and the connection. Ping cannot confirm frame arrival.');
        last = { input, output, controller_latency: t.latency || null,
          version: meta.version, updated: performance.now() };
        $('report').disabled = false;
      }
      if (f.tx) draw($('wire'), raw(f.tx), f.tx_rows||1);
      else fit($('wire'));
    }
  }
  function listen() {
    const url = new URL('api/monitor', location.href);
    url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(url);
    ws.onopen = push;
    ws.onmessage = (e) => incoming(JSON.parse(e.data));
    ws.onclose = () => {
      stopSharing();
      latestInfo = null;
      updateMixMeters({});
      staleLink();
      updateBluetooth(null);
      txt('connect', 'Reconnecting');
      $('connect').classList.remove('live');
      setTimeout(listen, 1800);
    };
  }
  function syncHold() {
    $('hold').innerHTML = icon(held ? 'play' : 'pause');
    $('hold').setAttribute('aria-label', held ? 'Resume preview' : 'Pause preview');
  }

  // Keep incomplete form values (including a temporarily blank number)
  // separate from committed settings and from the Studio look preview.
  const outputForms = new Map();
  let protocolLayouts = {};
  const outputFields = ['protocol','outName', 'host', 'pixels', 'rows', 'fps', 'mode', 'segments'];
  let outputFormId, audioLoaded = false, checkSerial = 0;
  function invalidateCheck() {
    window.spinInspectorReset?.();
    ++checkSerial;
    txt('checked', '');
  }
  function fillOutput() {
    syncMixer();
    $('add').disabled=cfg.outputs.length>=8;
    $('remove').disabled = cfg.outputs.length < 2;
    if (outputFormId === active) {
      strips.sync();nativePanel();viewMap();
      return;
    }
    invalidateCheck();
    if (outputFormId && cfg.outputs.some((o) => o.id === outputFormId)) {
      outputForms.set(outputFormId, {
        values: outputFields.map((k) => $(k).value),
        serpentine: $('serpentine').checked,
        strips: strips.draft(),
        layouts: protocolLayouts,
        device: clone(deviceDraft),
      });
    }
    outputFormId = active;
    const previous = outputForms.get(active);
    const o = chosen();
    protocolLayouts = previous?.layouts || {};
    deviceDraft = clone(previous?.device || o.device);
    $('segments').value = deviceDraft.segments;
    $('outName').value = o.name;
    for (const k of ['protocol','host', 'pixels', 'fps', 'mode', 'rows']) $(k).value = o[k];
    $('serpentine').checked = o.serpentine;
    if (previous) {
      outputFields.forEach((k, i) => ($(k).value = previous.values[i]));
      $('serpentine').checked = previous.serpentine;
    }
    strips.load(o,previous?.strips);
    $('found').replaceChildren();showProtocol($('protocol').value);
    syncPick($('mode'));
    modeHint();
    viewMap();
  }
  function modeHint() {
    syncPick($('mode'));
    if ($('protocol').value === 'govee') {
      txt('modeHelp', 'Use RGB for full colour. The channel profile shapes the virtual effect before SpinFX picks one colour for the whole lamp.');
      return;
    }
    txt(
      'modeHelp',
      helps[$('mode').value] ||
        'For custom three-white pixel wiring only. Verify the indicated physical channel at low brightness.',
    );
  }
  function fillAudio() {
    if (audioLoaded) {
      updateBluetooth(latestInfo?.audio);
      return;
    }
    audioLoaded = true;
    analysisDraft = clone(cfg.analysis);
    renderAnalysis();
    const a = cfg.audio;
    for (const [k, v] of Object.entries({
      player: 'name',
      server: 'server_url',
      offset: 'offset_ms',
      peer: 'udp_peer',
    }))
      $(k).value = a[v];
    $('sendspin').checked = a.sendspin;
    $('visualizer').checked = !!a.visualizer;
    $('udp').checked = a.udp;
    $('mic').checked = a.microphone;
    $('peerField').hidden = !a.udp;
    $('btOffset').value = a.toothspin_offset_ms;
    updateBluetooth(latestInfo?.audio);
  }

  function receiverState(link, source) {
    if (!cfg.audio.toothspin) return ['Off', 'off'];
    if (!link?.enabled) return ['Connecting', 'waiting'];
    if (link.playing && source === 'toothspin') return ['Receiving audio', 'ready'];
    if (link.playing) return ['In standby', 'waiting'];
    if (link.error) return ['Retrying', 'waiting'];
    if (link.synced) return ['Player ready', 'ready'];
    return link.connected ? ['Syncing', 'waiting'] : ['Connecting', 'waiting'];
  }
  function updateBluetooth(a) {
    const settings = cfg.audio, bt = a?.toothspin;
    const badge = (id, [label, state]) => {
      txt(id, label);
      if ($(id).dataset.status !== state) $(id).dataset.status = state;
    };
    txt('btMainName', settings.name);
    const group = settings.sendspin && a?.connected && a?.group_name && a.group_name !== settings.name
      ? a.group_name : '';
    txt('btGroupName', group);
    if ($('btTarget').hidden === !!group) $('btTarget').hidden = !group;
    badge('btGroupState', !settings.sendspin ? ['Main player off', 'off'] :
      a?.source === 'sendspin' ? ['Main player live', 'ready'] :
      a?.synced ? ['Main player ready', 'ready'] :
      a?.connected ? ['Syncing', 'waiting'] : ['Connecting', 'waiting']);
    badge('btState', receiverState(bt, a?.source));
    const on = settings.toothspin;
    if ($('btSwitch').getAttribute('aria-checked') !== String(on))
      $('btSwitch').setAttribute('aria-checked', String(on));
    if ($('btTrim').hidden === on) $('btTrim').hidden = !on;
    const issue = !a ? 'Waiting for the Studio connection.' :
      bt?.playing && a.source !== 'toothspin' ?
        (a.source === 'tab' ? 'The shared tab has priority.' : 'The main player has priority.') :
        bt?.error || '';
    txt('btIssue', issue);
    if ($('btIssue').hidden === !!issue) $('btIssue').hidden = !issue;
  }
  let radio, radioTimer, radioSerial = 0, radioBusy = false;
  function paintRadio(data, error = '') {
    const p = data?.pairing || {}, a = data?.audio || {}, on = !!data?.enabled;
    const pairing = p.remaining > 0, busy = radioBusy || !!data?.busy || !data;
    const alert = error || data?.error || p.error || a.error || '';
    const badge = (id, label, state) => {
      txt(id, label);
      $(id).dataset.status = state;
    };
    badge('btPowerState', !data ? 'Unavailable' : busy ? 'Updating' : !on ? 'Off' :
      !a.ready ? 'Check receiver' : pairing ? 'Pairing' : a.signal ? 'Receiving' : 'On',
      !on ? 'off' : a.ready && !pairing ? 'ready' : 'waiting');
    $('btPower').setAttribute('aria-checked', String(on));
    $('btPower').disabled = busy;
    $('btLive').hidden = !on;
    $('btRetry').hidden = !!a.ready && !alert;
    $('btRetry').disabled = busy || pairing;
    $('btPair').disabled = busy || (!a.ready && !pairing);
    txt('btPair', pairing ? 'Close pairing · ' + p.remaining + 's' : 'Pair a device');
    const name = p.alias ? '“' + p.alias + '”' : 'the Bluetooth receiver';
    txt('btSummary', !on ? 'Switch on to pair a device. The receiver stays active when you close Studio.' :
      pairing ? 'Choose ' + name + ' in Bluetooth settings. Check both screens for matching numbers.' :
      !a.ready ? 'Waiting for the Bluetooth audio service.' :
      a.signal ? (a.requested ? 'Sending music to Music Assistant. Include SpinFX in the destination group for synced lights.' :
        'Direct Bluetooth signal detected. Start output to light the LEDs.') :
      'Receiver ' + name + ' · ' + (a.device ? 'Waiting for music.' : 'Pair a device or reconnect a saved one.'));
    $('btPrompt').hidden = !p.prompt;
    txt('btSender', p.prompt?.name || '');
    txt('btCode', p.prompt?.code || '');
    $('btYes').disabled = $('btNo').disabled = busy || !p.prompt;
    $('btNotice').hidden = !alert;
    txt('btNotice', alert);
    $('btLink').hidden = !a.ready || a.link_open || (a.paired && !a.link_requested);
    $('btLink').disabled = busy;
    $('btPinBox').hidden = !a.pin;
    txt('btPin', a.pin || '');
    badge('btLinkState', a.link_requested ? 'Pairing requested' : a.link_open && !a.paired ? 'Waiting for Music Assistant' :
      a.streaming ? 'Streaming to Music Assistant' : a.connected && a.paired ? 'Music Assistant linked' :
      a.connected ? 'Link the live source' : 'Looking for Music Assistant',
      a.connected && a.paired ? 'ready' : 'waiting');
  }
  function watchRadio() {
    clearTimeout(radioTimer);
    if (selectPage !== 'audio' || !meta.studio_ingress || document.hidden) {
      radioSerial++;
      radio = null;
      paintRadio(null);
      return;
    }
    if (!radioBusy) refreshRadio();
  }
  async function refreshRadio(action) {
    if (radioBusy) return;
    const seq = ++radioSerial, body = action ? {action} : null;
    if (['approve', 'reject'].includes(action)) {
      const token = radio?.pairing?.prompt?.token;
      if (!token) return;
      body.token = token;
    }
    clearTimeout(radioTimer);
    if (action) {
      radioBusy = true;
      paintRadio(radio);
    }
    let err = '';
    try {
      const next = await api('bluetooth', body);
      if (seq === radioSerial) radio = next;
    } catch (e) {
      if (seq === radioSerial) {
        err = e.message;
        radio = null;
        if (action) note(e.message);
      }
    } finally {
      if (action) radioBusy = false;
      if (seq === radioSerial) {
        paintRadio(radio, err);
        radioTimer = setTimeout(watchRadio, radio?.pairing?.remaining || radio?.audio?.link_open ? 650 :
          radio?.enabled || !radio ? 1800 : 8000);
      } else if (action) watchRadio();
    }
  }
  function setupBluetooth() {
    const supported = meta.studio_ingress;
    $('btLinks').hidden = $('btReceiver').hidden = !supported;
    $('btDesktop').hidden = !!supported;
    if (supported) {
      document.addEventListener('visibilitychange', watchRadio);
      click('btPower', () => refreshRadio(radio?.enabled ? 'off' : 'on'));
      click('btPair', () => refreshRadio(radio?.pairing?.remaining ? 'close' : 'pair'));
      click('btRetry', () => refreshRadio('retry'));
      click('btLink', () => refreshRadio('link'));
      click('btYes', () => refreshRadio('approve'));
      click('btNo', () => refreshRadio('reject'));
    }
    async function saveReceiver(fields, message) {
      const next = clone(cfg);
      Object.assign(next.audio, fields);
      $('btSwitch').disabled = $('btSet').disabled = true;
      try {
        await commit(next, message);
        if ('toothspin_offset_ms' in fields && $('btOffset').valueAsNumber === fields.toothspin_offset_ms)
          $('btOffset').value = cfg.audio.toothspin_offset_ms;
      } finally {
        $('btSwitch').disabled = $('btSet').disabled = false;
        updateBluetooth(latestInfo?.audio);
      }
    }
    click('btSwitch', async () => {
      const enabled = !cfg.audio.toothspin;
      await saveReceiver({toothspin: enabled}, enabled ?
        'Lights-only player enabled. Select it in Music Assistant.' : 'Lights-only player off');
    });
    click('btSet', async () => {
      if (!validOffset('btOffset')) return;
      await saveReceiver({toothspin_offset_ms: $('btOffset').valueAsNumber}, 'Lights-only offset saved');
    });
  }
  function stopSharing() {
    if (timer) clearInterval(timer);
    timer = null;
    if (stream) {
      for (const tr of stream.getTracks()) tr.stop();
      stream = null;
      if (ws?.readyState === 1) ws.send(JSON.stringify({ bins: null }));
    }
    if (ctx) ctx.close().catch(() => {});
    ctx = null;
    txt('share', 'Share tab audio');
    txt('shareHint', '');
  }
  async function share() {
    if (stream) {
      stopSharing();
      return;
    }
    if (!navigator.mediaDevices?.getDisplayMedia)
      throw Error('Tab sharing needs a supported desktop browser on localhost or HTTPS.');
    if (ws?.readyState !== 1) throw Error('Wait for the engine to connect.');
    try {
      stream = await navigator.mediaDevices.getDisplayMedia({
        video: true,
        audio: true,
        selfBrowserSurface: 'exclude',
        systemAudio: 'exclude',
      });
      if (!stream.getAudioTracks().length) throw Error('Choose a tab with Share audio enabled.');
      if (
        stream.getVideoTracks()[0]?.getSettings().displaySurface &&
        stream.getVideoTracks()[0].getSettings().displaySurface !== 'browser'
      )
        throw Error('Select a single browser tab.');
      for (const track of stream.getTracks()) track.onended = stopSharing;
      ctx = new AudioContext();
      await ctx.resume();
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 2048;
      analyser.smoothingTimeConstant = 0.54;
      analyser.minDecibels = -84;
      analyser.maxDecibels = -18;
      const source = ctx.createMediaStreamSource(stream);
      source.connect(analyser);
      const freq = new Uint8Array(1024);
      const edges = [
        28, 65, 100, 145, 215, 315, 445, 635, 910, 1270, 1800, 2500, 3550, 4950, 6950, 9800, 16500,
      ].map((v) => Math.min(1023, Math.round((v * 2048) / ctx.sampleRate)));
      timer = setInterval(() => {
        if (ws?.readyState !== 1 || ws.bufferedAmount > 65536) return;
        analyser.getByteFrequencyData(freq);
        const bins = edges
          .slice(0, 16)
          .map((v, i) => Math.pow(Math.max(...freq.subarray(v, Math.max(v + 1, edges[i + 1]))) / 255, 1.85));
        ws.send(JSON.stringify({ bins }));
      }, 25);
      txt('share', 'Stop sharing');
      txt('shareHint', 'Only 16 audio levels are transmitted. Keep this window open.');
      resetDisplay();push();
    } catch (e) {
      stopSharing();
      throw e;
    }
  }
  function filters() {
    $('filters').replaceChildren();
    for (const f of ['LED strip','Matrix','Favourites']) {
      const b = node('button', f, filter === f ? 'on' : '');
      b.setAttribute('aria-pressed', String(filter === f));
      if(f==='LED strip') b.insertAdjacentHTML('afterbegin',icon('wave'));
      if (f === 'Matrix') {
        b.title = '2D matrix effects';
        b.insertAdjacentHTML('afterbegin', icon('grid'));
      }
      if (f === 'Favourites') b.insertAdjacentHTML('afterbegin', icon('heart'));
      b.onclick = () => {
        filter = f;
        filters();
        gallery();
      };
      $('filters').append(b);
    }
  }
  function stepBy(dir) {
    const choices = all('.card');
    let at = choices.findIndex((b) => b.dataset.effect === effect().id);
    if (choices.length) choices[at < 0 ? 0 : (at + dir + choices.length) % choices.length].click();
  }
  function validOffset(id) {
    const field = $(id);
    if (field.reportValidity() && Number.isInteger(field.valueAsNumber)) return true;
    note((id === 'offset' ? 'Visual' : 'Lights-only') + ' offset needs a whole number from −3000 to 3000 ms.');
    field.focus();
    return false;
  }
  function setup() {
    // Prepare a snapshot only on request. Never upload the live report or the config.
    window.spinFeedback?.(() => {
      const f = latestInfo;
      if (!f || f.preview_id !== seq || f.revision !== cfg.revision ||
          performance.now() - receivedAt > 4500) return null;
      const t = f.outputs.find(o => o.id === active);
      if (!t) return null;
      return {audio: f.audio, output: t};
    });
    setupBluetooth();
    setupAdvanced();
    bindMix();
    if (meta.migration) {
      const { paused, archived, copy } = meta.migration;
      txt('migrationMessage', (paused.length ? 'Stopped outputs using removed effects (' + paused.join(', ') +
        '). Review Spectrum or choose another effect before starting. ' : '') +
        (archived ? 'Archived presets using removed effects (' + archived + '). ' : '') +
        'Original project saved in app data as ' + copy + '.');
      $('migration').hidden = false;
      click('dismissMigration', () => { $('migration').hidden = true; });
    }
    click('prev', () => stepBy(-1));
    click('next', () => stepBy(1));
    document.addEventListener('keydown', (e) => {
      if (
        deep ||
        $('ask').open || picking ||
        selectPage !== 'studio' ||
        /INPUT|SELECT|TEXTAREA/.test(e.target.tagName) ||
        e.ctrlKey ||
        e.altKey ||
        e.metaKey
      )
        return;
      if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
        e.preventDefault();
        stepBy(e.key === 'ArrowRight' ? 1 : -1);
      }
      if (e.key === '/' && !document.body.classList.contains('large')) {
        e.preventDefault();
        $('search').focus();
      }
    });
    active = cfg.outputs[0].id;
    bindNext();
    liveDeck=window.spinLive({meta,recipe:async()=>{
      if(!await promptPreset('Try all five music signals?', 'This draft adds Glitter, Bass chase and Islands, sets Dynamic palettes to Spectrum at 76% and assigns Loudness to the first modulation slot. Choose Off in Dynamic palettes to keep the original colours. Your saved look stays unchanged until you apply.','Build preview'))return;
      Object.assign(draft.focus,{chase:'pulse',chase_mix:58,chase_dir:'alternate',islands:'downbeat',islands_mix:56,spark:'transient',scope:'all',glitter_mix:62});
      Object.assign(draft.motion,{reactive_palette:'spectrum',palette_mix:76,input1:'loudness',dest1:'amount',depth1:36});
      changed=true;
      setPage('studio');compare(false);editor();switchTab('style');edit();$('layerPanel').open=true;
      $('dynamicPanel').open=true;note('Five signals in the draft · Apply look when ready.');
    },config:()=>cfg,chosen,api,note,raw,page:setPage,
      draft:()=>draft,edit,attachPick,syncPick,preview:push,
      send:command=>{if(ws?.readyState===1)ws.send(JSON.stringify({...command,preview_id:seq}))}});
    window.spinCLI?.();
    for (const [v, k] of Object.entries(profiles)) option('mode', v, k);
    for (const name of [...Object.keys(palettes), 'Custom']) option('scheme', name, name);
    for (let n = 0; n < 20; n++) $('meter').append(node('b'));
    $('target').onchange = () => {
      if (changed && !confirm('Discard this draft and switch outputs?')) {
        $('target').value = active;syncPick($('target'));
        return;
      }
      active = $('target').value;
      refresh();
      setPage(selectPage);
    };
    $('scheme').onchange = () => {
      if (palettes[$('scheme').value]) {
        draft.stops = [];
        draft.palette = [...palettes[$('scheme').value]];
        colours();
        edit();
      }
    };
    $('search').oninput = gallery;
    $('order').onchange = gallery;
    $('mode').onchange = modeHint;
    $('udp').onchange = () => ($('peerField').hidden = !$('udp').checked);
    all('#nav button').forEach((b) => (b.onclick = () => setPage(b.dataset.page)));
    all('#editTabs button').forEach((b) => {
      b.setAttribute('aria-pressed',String(b.classList.contains('on')));
      b.onclick = () => switchTab(b.dataset.tab);
    });
    const syncView = () => all('#screens [data-view]').forEach(x => {
      x.classList.toggle('on',x.dataset.view === screen);
      x.setAttribute('aria-pressed',String(x.dataset.view === screen));
    });
    syncView();
    all('#screens [data-view]').forEach(
      (b) =>
        (b.onclick = () => {
          screen = b.dataset.view;
          txt('viewLabel', screen === 'trail' ? 'Newest ↓' : screen === 'ring' ? 'Ring view' : 'Pixel view');
          syncView();
          if (history.length) draw($('hero'), history[0], lastRows, screen === 'trail');
        }),
    );
    click('fav', () => toggleFavourite(effect().id));
    click('setup', () => setPage('lights'));
    click('hold', () => {
      held = !held;
      syncHold();
    });
    click('share', share);
    window.addEventListener('pagehide', stopSharing);
    click('unity', () => {
      draft.gains = [1, 1, 1, 1];
      draft.signal_gains = [1, 1, 1, 1, 1];
      draft.react_bands = 15;
      if (effect().roles && draft.details.order) draft.details.order = naturalOrder;
      editor();
      edit();
    });
    click('undo', () => refresh());
    click('apply', async () => {
      const next = clone(cfg),
        dest = next.outputs.find((x) => x.id === active);
      for (const k of meta.preset_keys) dest[k] = clone(draft[k]);
      dest.brightness = draft.brightness;
      if(dest.strips?.length)dest.strips[0].bands=dest.react_bands;
      if (compareSaved) {
        compare(false);
        note('Review the draft before applying it.');
        return;
      }
      const snapshot = JSON.stringify(draft);
      await commit(next, dest.enabled ? 'Look applied' : 'Saved. Output is still off.');
      advancedBefore=null;
      changed = JSON.stringify(draft) !== snapshot;
      push();
    });
    bindPresets();
    bindView();
    setupStarters();
    click('browse', () => {
      if (deep) advancedView(false);
      $('libraryTop').focus({ preventScroll: true });
      document.querySelector('.library').scrollIntoView({ block: 'start' });
    });
    click('enable', async () => {
      if(chosen().native){
        setPage('lights');$('nativeMode').open=true;
        $('nativeMode').scrollIntoView({block:'center'});$('nativeToggle').focus();return;
      }
      const next = clone(cfg),
        o = next.outputs.find((x) => x.id === active);
      if (!o.host) {
        setPage('lights');
        note('Save a local controller address in Outputs first.');
        return;
      }
      if (!o.enabled && changed) {
        setPage('studio');
        note('Apply or discard the preview before starting this output.');
        return;
      }
      o.enabled = !o.enabled;
      await commit(next, o.enabled ? 'Output enabled with saved look' : 'Output released');
      draft.enabled = o.enabled;
      if(selectPage==='lights')syncMixer();
      if (o.enabled) {
        resetDisplay();push();
      }
    });
    for (const field of ['host', 'pixels']) $(field).addEventListener('input', invalidateCheck);
    click('discover', async () => {
      const discoverId = ++checkSerial;
      txt('checked', 'Looking for local WLED devices…');
      $('found').replaceChildren();
      const list = (await api('discover', {})).hosts;
      if (discoverId !== checkSerial) return;
      txt(
        'checked',
        list.length ? 'Select a device, then check it.' : 'No devices found. Enter an IPv4 address manually.',
      );
      for (const ip of list) {
        const b = node('button', ip);
        b.onclick = () => {
          invalidateCheck();
          $('host').value = ip;
        };
        $('found').append(b);
      }
    });
    click('check', async () => {
      const ticket = ++checkSerial, id = active, host = $('host').value.trim(), count = $('pixels').value;
      const current = () => ticket === checkSerial && id === active && selectPage === 'lights' &&
        host === $('host').value.trim() && count === $('pixels').value;
      txt('checked', 'Checking WLED…');
      try {
        const d = await api('check', { host });
        if (!current()) return;
        txt(
          'checked',
          d.name +
            ' · ' +
            d.ver +
            ' · ' +
            d.pixels +
            ' LEDs · ' +
            d.ms +
            ' ms' +
            (d.wifi != null ? ' · Wi-Fi ' + d.wifi + '%' : '') +
            (d.receiver_fps != null ? ' · WLED ' + d.receiver_fps + ' fps' : '') +
            (d.live
              ? ' · ' + (d.protocol || 'Realtime') + ' active' + (d.sender ? ' from ' + d.sender : '')
              : ' · realtime idle'),
        );
        if (d.pixels > 0 && d.pixels <= 4096) $('pixels').value = d.pixels;
        viewMap();strips.update();
      } catch (e) {
        if (current()) txt('checked', e.message);
      }
    });
    click('saveOutput', async () => {
      const before=chosen();
      if(before.native && ($('protocol').value!=='wled' || before.host!==$('host').value.trim())){
        note('Release the WLED reservation before changing controller.');return;
      }
      if(mixer.dirty()){note('Apply or discard the mixer changes before saving a controller.');return;}
      invalidateCheck();
      const next = clone(cfg),
        o = next.outputs.find((x) => x.id === active);
      Object.assign(o, {
        device: { ...deviceDraft, segments: $('segments').value.trim() },
        protocol: $('protocol').value,
        name: $('outName').value.trim(),
        host: $('host').value.trim(),
        pixels: +$('pixels').value,
        fps: +$('fps').value,
        rows: +$('rows').value,
        mode: $('mode').value,
        serpentine: $('serpentine').checked,
        enabled: false,
      });
      const routes=strips.read();
      if (routes.length) {
        if(changed && draft.react_bands!==before.react_bands && draft.react_bands!==routes[0].bands){
          note('Apply or discard your Studio band changes before saving this split.');return;
        }
        o.strips = routes;
        o.react_bands = routes[0].bands;
      } else delete o.strips;
      // Keep playback only for edits that cannot affect the wiring or pixel limits.
      const safeEdit = item => {
        const {name, fps, enabled, device, ...fixed} = item;
        const {watch_latency, hold_ms, ...wiring} = device;
        return JSON.stringify([fixed, wiring]);
      };
      o.enabled = chosen().enabled && safeEdit(o) === safeEdit(chosen());
      await commit(next, o.enabled ? 'Output saved · still running' : 'Output saved and stopped');
      outputForms.delete(o.id);
      if(o.strips?.length && draft.id===o.id)draft.react_bands = o.react_bands;
      if(outputFormId===o.id)strips.load(chosen());
      refresh(true);
      setPage('studio');
    });
    click('add', async () => {
      if(mixer.dirty()){note('Apply or discard the mixer changes before adding a controller.');return;}
      if (changed && !confirm('Discard this effect draft and add an output?')) return;
      invalidateCheck();
      const next = clone(cfg),
        id = 'light-' + Math.random().toString(36).slice(2);
      next.outputs.push({ ...clone(meta.default), id, name: 'Output ' + (cfg.outputs.length + 1) });
      await commit(next, 'New output added');
      active = id;
      refresh();
      fillOutput();
      $('deviceEditor').scrollIntoView({block:'start'});
    });
    click('remove', async () => {
      if(mixer.dirty()){note('Apply or discard the mixer changes before removing a controller.');return;}
      if (cfg.outputs.length < 2 || !confirm('Remove ' + chosen().name + ' and release its controller?'))
        return;
      const next = clone(cfg);
      next.outputs = next.outputs.filter((x) => x.id !== active);
      invalidateCheck();
      const removed = active;
      await commit(next, 'Output removed');
      outputForms.delete(removed);
      active = cfg.outputs[0].id;
      refresh();
      fillOutput();
    });
    click('saveAudio', async () => {
      if (!validOffset('offset') || (cfg.audio.toothspin && !validOffset('btOffset'))) return;
      const next = clone(cfg);
      next.analysis = clone(analysisDraft);
      next.audio = {
        ...cfg.audio,
        name: $('player').value.trim(),
        server_url: $('server').value.trim(),
        offset_ms: $('offset').valueAsNumber,
        toothspin_offset_ms: cfg.audio.toothspin ? $('btOffset').valueAsNumber : cfg.audio.toothspin_offset_ms,
        sendspin: $('sendspin').checked,
        visualizer: $('visualizer').checked,
        udp: $('udp').checked,
        udp_peer: $('peer').value.trim(),
        microphone: $('mic').checked,
      };
      const peer = $('peer').value;
      await commit(next, 'Audio settings saved');
      if (!$('udp').checked && $('peer').value === peer) $('peer').value = cfg.audio.udp_peer;
      updateBluetooth(latestInfo?.audio);
    });
    document.addEventListener('visibilitychange', () => {
      { staleLink(); push(); }
    });
    click('linkFix', () => {
      const delayed = latestInfo?.outputs?.filter(o => o.latency?.state === 'warning') || [];
      if (!delayed.some(o => o.id === active) && delayed.length) {
        const target = delayed.find(o => cfg.outputs.some(d => d.id === o.id && d.host === o.host));
        if (!target) return;
        if (changed && !confirm('Discard this draft and view the delayed output?')) return;
        active = target.id;
        refresh();
      }
      setPage('signal');
      $('linkGuide').open = true;
      $('linkGuide').querySelector('summary').focus({preventScroll:true});
      $('linkPanel').scrollIntoView({block:'start'});
    });
    click('report', async () => {
      if (!last) throw Error('No diagnostics yet.');
      await navigator.clipboard.writeText(JSON.stringify(last, null, 2));
      note('Diagnostics copied');
    });
    syncHold();
    const initial = descriptor(chosen());
    if(initial?.layout==='matrix')filter='Matrix';
    filters();
    refresh();
    listen();
    for (const id of Object.keys(pickNames)) attachPick($(id));
  }
  (async () => {
    meta = await api('state');
    cfg = clone(meta.config);
    // Each split has one editable Studio band mix. Old projects have no strips.
    for(const o of cfg.outputs)if(o.strips?.length)o.react_bands=o.strips[0].bands;
    const keys = new Set([...meta.effects,...personal()].map(e => e.id));
    for (const key of favourite) if (!keys.has(key)) favourite.delete(key);
    recent = recent.filter(key => keys.has(key));
    try {
      localStorage.setItem('spinfx-favourites',JSON.stringify([...favourite]));
      localStorage.setItem('spinfx-recent',JSON.stringify(recent));
    } catch {}
    setup();
  })().catch((e) => note(e.message));
})();
