/* One explicit snapshot per request. Never post anything to a controller. */
'use strict';
window.spinInspector = ({spec, api, chosen, note, confirm, open}) => {
  const $ = id => document.getElementById(id);
  const add = (parent,tag,cls='',copy='') => {
    const el=document.createElement(tag);
    el.className=cls; el.textContent=copy; parent.append(el);
    return el;
  };
  const panel=document.createElement('details');
  panel.id='wiPanel';
  $('checked').after(panel);
  add(panel,'summary','','WLED inspector');
  add(panel,'p','','Read the current segments and check what can block live colours. No lights or settings change.');
  const read=add(panel,'button','wiRead','Inspect controller');
  read.id='wiRead';read.type='button';
  const result=add(panel,'p','wiResult');result.setAttribute('role','status');
  const body=add(panel,'div','wiBody');
  let version=0;
  function reset(){
    version++;result.textContent='';body.replaceChildren();read.disabled=false;read.textContent='Inspect controller';
  }
  window.spinInspectorReset=reset;
  const visibility=()=>{
    const hide=$('protocol').value!=='wled';
    if(hide||$('lights').hidden){reset();panel.open=false}
    panel.hidden=hide;
  };
  new MutationObserver(visibility).observe($('check'),{attributes:true,attributeFilter:['hidden']});
  new MutationObserver(visibility).observe($('lights'),{attributes:true,attributeFilter:['hidden']});
  panel.addEventListener('toggle',()=>{if(!panel.open)reset()});
  visibility();
  for(const id of ['segments','rows'])$(id).addEventListener('input',reset);
  for(const id of ['discover','check','nativeToggle'])$(id).addEventListener('click',reset);
  const wiring=()=>[chosen()?.id,$('protocol').value,$('host').value.trim(),
    $('pixels').value,$('rows').value,$('segments').value.trim()].join('|');

  read.onclick=async()=>{
    reset();
    const host=$('host').value.trim();
    if(!host){result.textContent='Enter the WLED address or choose one using Find.';return}
    const ticket=version, before=wiring();
    const current=()=>ticket===version && !$('lights').hidden && panel.open &&
       $('protocol').value==='wled' && before===wiring();
    read.disabled=true;result.textContent='Reading WLED…';
    try{
      const snapshot=await api('wled-inspect',{host});
      if(!current()||snapshot.host!==host){if(ticket===version)reset();return}
      show(snapshot,current);
      read.textContent='Refresh snapshot';
    }catch(error){
      if(current()){result.textContent=error.message;manual()}
      else if(ticket===version)reset();
    }finally{if(ticket===version)read.disabled=false}
  };

  function matching(data){
    const o=chosen();
    if(!o || o.protocol!=='wled'||o.host!==data.host || o.pixels!==data.pixels ||
      +$('pixels').value!==data.pixels)return 'Save the matching WLED address and LED count on this output, then inspect again.';
    if(o.rows!==1||+$('rows').value!==1)return 'Use one row for a straight strip. Matrix imports need manual mapping.';
    if(o.device.segments.trim()||$('segments').value.trim())return 'Strip ranges remap LEDs. Only a full, unmapped output can import these positions.';
    return '';
  }
  function manual(data){
    const guide=add(body,'details','wiGuide');
    add(guide,'summary','','What to check in WLED');
    add(guide,'p','','These settings need a manual check. In WLED, open Config → Sync Interfaces and find Realtime.');
    const point=(title,copy)=>{const p=add(guide,'p');add(p,'b','',title+' ');p.append(copy)};
    point('No effect?', 'Check Receive UDP realtime. Live override can keep a local WLED scene in front of SpinFX.');
    point('Wrong LEDs?', 'For a full strip, check that Use main segment only is off and Realtime LED offset is zero. Respect LED Maps can rearrange incoming pixels. Map the strip in one place.');
    point('Too bright or too dark?', 'Check Force max brightness and the WLED master brightness. Keep power limits in place. If dim fades vanish, check whether both SpinFX and WLED apply gamma correction.');
    const held=chosen()?.device?.hold_ms;
    point('Colours between songs?', (!data||matching(data)?'SpinFX keeps sending through its silence hold.':'SpinFX has a '+(held/1000)+' s silence hold on this output.')+
      ' WLED’s timeout controls when its scene returns after packets stop. A timeout of 65,000 ms keeps live data indefinitely.');
    if(data)point('Slow response?', 'The time above measures one web request. Use Diagnostics during music for the longer controller test.');
  }
  function show(data,current){
    const {pixels,segments}=data;
    result.textContent=[data.name,data.version,pixels+' LEDs',data.ms+' ms'].filter(Boolean).join(' · ');
    const live=data.active==null?'Realtime status unavailable':data.active?
       (data.protocol||'Realtime')+' active'+(data.sender?' from '+data.sender:''):'Realtime idle';
    const lor=['Override off','Override for this stream','Persistent override'][data.override] || 'Override unknown';
    add(body,'p','wiLive',live+' · '+lor);
    if(data.active)add(body,'p','wiWarn','Check that this stream is yours before using SpinFX. Two senders on one strip can cause flicker.');
    if(data.powered===false)add(body,'p','wiWarn','WLED reports off. Check power and brightness if you cannot see light.');
    if(chosen()?.native)add(body,'p','wiWarn','Reserved for WLED. You can design here. To send SpinFX frames, leave the audio sync zone and release the reservation first.');
    const metrics=[];
    if(data.brightness!=null)metrics.push('WLED brightness '+Math.round(data.brightness*100/255)+'%');
    if(data.power_ma>0)metrics.push('Estimated '+data.power_ma+' mA');
    if(data.limit_ma!=null)metrics.push('Limiter '+data.limit_ma+' mA');
    if(metrics.length)add(body,'p','wiFacts',metrics.join(' · '));
    manual(data);
    add(body,'h3','','WLED segments');
    add(body,'p','','Numbers here start at LED 1. Pick up to eight separate sections. Change their sounds and shapes in Creator.');
    const rail=add(body,'div','wiRail');rail.setAttribute('aria-hidden','true');
    const list=add(body,'div','wiList');list.setAttribute('role','group');list.setAttribute('aria-label','WLED segments');
    const lock=data.reason||matching(data);
    const rows=segments.map(s=>{
      const row=add(list,'label','wiZone');
      const box=add(row,'input');box.type='checkbox';box.value=s.id;
      box.disabled=!!lock||!!s.problem;
      const desc=add(row,'span');
      add(desc,'b','',(s.label || 'Segment '+s.id)+(s.main?' · Main':''));
      add(desc,'small','','LEDs '+(s.start+1)+'–'+s.stop);
      const sound=add(row,'strong');
      if(s.problem)add(desc,'small','wiWarn',s.problem);
      const bar=add(rail,'i');bar.style.left=(s.start/pixels*100)+'%';bar.style.width=((s.stop-s.start)/pixels*100)+'%';
      box.addEventListener('change',update);
      return {s,row,box,sound,bar};
    });
    const reason=add(body,'p','wiReason');reason.setAttribute('role','status');
    const action=add(body,'button','primary','Create from segments');
    action.type='button';action.id='wiCreate';
    const bands=['kick','bass','mids','treble'];
    const picked=()=>rows.filter(x=>x.box.checked && !x.box.disabled);
    const warning=selected=>{
      if(lock)return lock;
      if(!rows.some(x=>!x.box.disabled))return 'No straight, active segments to import. You can draw zones manually in Creator.';
      if(!selected.length)return 'Select at least one segment.';
      if(selected.length>8)return 'Choose no more than eight segments.';
      if(selected.some((x,i)=>i>0&&selected[i-1].s.stop>x.s.start))return 'These ranges overlap. Deselect one of the overlapping segments.';
      return matching(data);
    };
    function update(){
      const selected=picked();
      for(const entry of rows){
        const i=selected.indexOf(entry),band=bands[i%4],tone=i<0?'var(--highlight)':'var(--'+band+')';
        entry.sound.textContent=i<0?'':spec.options.source[band];
        entry.row.style.setProperty('--tone',tone);entry.bar.style.background=tone;
        entry.bar.style.zIndex=i<0?'0':'1';
        entry.row.dataset.chosen=i>=0?'yes':'no';
      }
      const msg=warning(selected);
      action.disabled=!!msg;reason.classList.toggle('wiWarn',!!msg&&!!(lock||selected.length));
      reason.textContent=msg||(selected.length+' of 8 layers · Other LEDs will be dark when you apply this design.');
    }
    update();
    action.onclick=async()=>{
      const selected=picked();
      if(!current()||warning(selected)){note('Inspect the controller again before copying its segments.');return}
      const valid=()=>current()&&!warning(selected);
      try{
        if(!await confirm('Open a new Creator draft?',
          'Continue only for a straight strip using the full output, no LED map and zero realtime offset. The draft copies the selected positions. Saving and applying are separate steps.',
          'Open draft'))return;
        if(!valid()){note('The output changed. Inspect it again.');return}
        const layers=selected.map(({s},i)=>{
          const j=i%4;
          return {...spec.layer,source:bands[j],kind:['beam','bar','lasers','glitter'][j],
            trigger:j===1||j===2?'level':'hit',colour:['first','fourth','fifth','second'][j],
            direction:i%2?'reverse':'forward',start:Math.floor(100*s.start/pixels),
            end:Math.ceil(100*s.stop/pixels),pixel_zone:[pixels,s.start,s.stop]};
        });
        await open({name:'WLED zones',layout:'strip',layers},valid);
      }catch(error){note(error.message)}
    };
  }
};
