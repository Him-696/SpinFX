'use strict';
(() => {
  const copy = x => JSON.parse(JSON.stringify(x));
  const band = {kick:'var(--kick)',bass:'var(--bass)',mids:'var(--mids)',treble:'var(--treble)',low:'var(--signal)',loudness:'#fa92c3',spectral:'var(--signal)',all:'var(--white)'};
  const slots = ['first','second','third','fourth','fifth'];
  const paths = {
    beam:'M3 13h22M10 9h16M18 5h7l5 4-5 4',
    bar:'M4 14v-2m5 2V9m5 5V6m5 8V3m5 11V8m5 6v-3',
    glitter:'M8 3v10m-5-5h10m6 3v5m-3-2h6m4-12v6m-3-3h6',
    pulse:'M1 14Q9 14 13 6T20 6Q24 14 31 14',
    bounce:'M1 15Q7-9 13 15Q18 1 23 15Q27 7 31 15',
    wave:'M1 9Q5-3 10 9T20 9T30 9',
    lasers:'M2 15 29 3M2 15 30 9M2 15 30 15',
    ripple:'M3 3Q-1 9 3 15M10 4Q6 9 10 14M22 4Q26 9 22 14M29 3Q33 9 29 15M15 9h2',
    comets:'M1 6h12m-7 7h14m-2-6h12',
    blocks:'M2 11h7v5H2zM12 7h7v5h-7zM22 2h7v5h-7z',
    sparks:'M5 13Q10 0 16 15Q19-4 26 9M16 15V2M21 14l7-3',
    curtain:'M1 15 7 3m2 12 6-12m2 12 6-12m2 12 6-12',
    rings:'M9 9a7 7 0 1 1 14 0A7 7 0 1 1 9 9M13 9a3 3 0 1 1 6 0 3 3 0 1 1-6 0',
    columns:'M4 3v8m6-5v9m6-12v8m6-4v8m6-12v8',
    orbit:'M3 14Q-1 7 15 4T28 8Q23 14 3 14M14 9h3',
    rain:'M5 2v7m6-2v7m6-11v4m6 3v6m5-14v4',
    radar:'M16 9 27 2M10 11a6 6 0 1 1 11 1M4 14Q-1 3 9 1M28 6q2 6-3 10'
  };
  const glyph = k => '<svg viewBox="0 0 32 18" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[k]+'"/></svg>';
  function colour(p,l,i){
    return l.colour==='fixed'?l.hex:p.palette[slots.indexOf(l.colour)]||p.palette[i%5];
  }
  // Static artwork identifies a recipe in the library. Never feed it into the monitor.
  const artCache = new Map();
  window.spinLayerArt = p => {
    const {layers}=p.composition;
    const id=JSON.stringify([layers,p.palette]);
    if(artCache.has(id))return artCache.get(id);
    const c=document.createElement('canvas'),ctx=c.getContext('2d');
    c.width=384;c.height=148;ctx.fillStyle='#070b12';ctx.fillRect(0,0,384,148);
    ctx.globalCompositeOperation='lighter';
    layers.forEach((l,i)=>{
      const y=15+(i+.5)*118/layers.length, a=15+l.start*3.54, b=15+l.end*3.54;
      ctx.strokeStyle=ctx.shadowColor=colour(p,l,i);
      ctx.shadowBlur=13;ctx.lineCap='round';ctx.lineWidth=3.5;ctx.globalAlpha=l.mute?.24:.95;
      const motif=new Path2D(paths[l.kind]);
      const w=Math.min(76,(b-a)/2), mid=a+(b-a)*(.27+((i*3)%5)*.115);
      ctx.beginPath();ctx.moveTo(a,y);ctx.lineTo(mid-w*.65,y);ctx.moveTo(mid+w*.65,y);ctx.lineTo(b,y);ctx.stroke();
      ctx.save();ctx.translate(mid-w*.5,y);ctx.scale(w/32,Math.min(2,6/layers.length));ctx.translate(0,-9);ctx.lineWidth=1.75;ctx.stroke(motif);ctx.restore();
    });
    if(artCache.size>=100)artCache.clear();
    artCache.set(id,c.toDataURL());return artCache.get(id);
  };

  window.spinCreator=(root,api)=>{
    const $=id=>root.querySelector('#'+id),{layer,templates,options,ranges}=api.spec;
    const extract=o=>Object.fromEntries(api.keys.map(k=>[k,copy(o[k])]));
    const act=(id,label,extra='')=>'<button data-op="'+id+'" '+extra+'>'+label+'</button>';
    const opts=(key,values,selected,cls='')=>'<div class="cr-grid '+cls+'">'+Object.entries(values).map(([v,t])=>
      '<button data-key="'+key+'" data-value="'+v+'" aria-pressed="'+(v===selected)+'">'+t+'</button>').join('')+'</div>';
    const parts=['Shape','Sound','Motion','Zone','Colour'];
    const gradient=colors=>'linear-gradient(90deg,'+colors.join(',')+')';
    const num=i=>String(i+1).padStart(2,'0');
    const clip=(x,a,b)=>Math.max(a,Math.min(x,b));
    let work,idx=0,solo=-1,tab='Shape',past=[],future=[],original='',editing=null,scheduled=false;
    const cueHints={
      hit:'A sudden rise starts the animation. A sustained note fires just once.',
      level:'Movement follows the current volume. Try this for voices and sustained notes.',
      beat:'Launch on a Sendspin beat or a locally detected pulse. Try Beat as an input for a beam that follows each pulse.',
      bar:'Use the first beat of a bar. With no markers, local timing estimates 4/4 after a steady pulse. Strict requires bar markers.',
      peak:'React to sharp sounds such as a snare or a handclap, even between beats.'
    };
    let lastTiming;
    function timingHint(){
      const target=$('crTiming');
      if(!target)return;
      const l=chosen(),type=l.trigger.split('_')[0],strict=l.trigger.endsWith('_strict');
      const ready=lastTiming?.available?.includes(type);
      let text=ready?'Receiving '+({bar:'bar starts',beat:'beats',peak:'transients'})[type]+'. The selected sound still has to reach Threshold.':
          (lastTiming?.enabled?'No '+({bar:'bar starts',beat:'beats',peak:'transients'})[type]+' on this input. ':'Sendspin music timing is off. ')+
          (strict?'This layer stays dark.':type==='bar'?'Waiting for a steady beat to estimate 4/4.':type==='beat'?'Using locally detected beats.':'Using locally detected transients.');
      if(target.textContent!==text)target.textContent=text;
    }
    const usable=name=>name.trim()&&!['__proto__','prototype','constructor'].includes(name.trim())&&!/[\p{C}\p{Z}]/u.test(name.replace(/ /g,''));
    const recipe=()=>work.composition, layers=()=>recipe().layers, chosen=()=>layers()[idx];
    const snapshot=()=>({p:copy(work),idx});
    const dirty=()=>original!==JSON.stringify(work);
    const sync=()=>{
      if(scheduled)return;
      scheduled=true;
      requestAnimationFrame(()=>{scheduled=false;if(!root.hidden)api.update()});
    };
    function ensure(){
      if(work)return;
      const o=api.current();
      reset(o.composition?.layers?extract(o):starter(templates[0]));
    }
    function starter(t){
      const p=extract(api.defaults);
      p.composition=copy(t);
      p.palette=t.layout==='matrix'?['#9968ff','#4065f3','#24e2ca','#ff7590','#fff4b9']:['#ff763e','#ffbd73','#46eac1','#608dff','#e7a2ff'];
      return p;
    }
    function reset(p){
      work=p;original=JSON.stringify(p);idx=0;past=[];future=[];solo=-1;tab='Shape';editing=null;
    }
    function permit(){
      return !dirty()||api.confirm('Replace this Creator draft?','Unsaved layer edits will be lost. Saved effects and running lights stay as they are.','Replace draft');
    }
    function remember(){
      past.push(snapshot());if(past.length>40)past.shift();future=[];
    }
    function travel(from,to){
      if(!from.length)return;
      to.push(snapshot());const state=from.pop();work=state.p;idx=state.idx;solo=-1;editing=null;paint();
    }
    function preview(){
      ensure();
      const o=api.target(),p=copy(work),panel=p.composition.layout==='matrix';
      p.composition.name=usable(p.composition.name)?p.composition.name.trim():'New effect';
      if(solo>=0)p.composition.layers.forEach((l,i)=>l.mute=i!==solo);
      return {...o,...p,host:'',enabled:false,strips:[],
        pixels:panel?(o.rows>1?o.pixels:512):(o.rows===1?o.pixels:180),rows:panel?(o.rows>1?o.rows:16):1,
        device:{...o.device,segments:'',rotate:'0',vertical:false},serpentine:false};
    }
    function build(){
      root.innerHTML='<div class="cr-head"><div><div class="cr-heading"><h1>Effect Creator</h1><button type="button" id="crGuideLink" data-op="guide" aria-controls="crGuide" aria-expanded="false">How to</button></div><p>Build in layers. Apply your design in Studio when you’re ready.</p></div>'+
        '<div class="cr-tools">'+act('browse',api.icon('layers')+'Designs')+act('undo',api.icon('undo'),'aria-label="Undo edit" title="Undo edit"')+act('redo',api.icon('undo'),'aria-label="Redo edit" title="Redo edit"')+'</div></div>'+
        '<div id="crShelf" hidden></div>'+
        '<div class="cr-work"><div class="cr-name"><input id="crName" maxlength="48" aria-label="Effect name" placeholder="Name your effect"><small id="crState"></small></div>'+
        '<div id="crLayout"></div>'+act('save',api.icon('save')+'Save effect','id="crSave"')+act('load','Open in Studio'+api.icon('openlink'),'id="crLoad"')+'</div>'+
        '<div class="cr-columns"><div class="cr-stack"><div id="crMonitor">'+
        '<div class="cr-line"><b class="cr-monitor-title">'+api.icon('wave')+'Input preview</b><small id="crSource">Waiting for sound</small></div>'+
        '<div class="cr-display"><canvas id="crPix" aria-label="Live audio preview"></canvas><div id="crQuiet"><span>Waiting for sound</span>'+act('audio','Audio settings'+api.icon('openlink'))+'</div></div>'+
        '<div id="crMeters" role="group" aria-label="Band levels">'+['kick','bass','mids','treble'].map(k=>'<div style="--tone:'+band[k]+'"><span>'+options.source[k]+'</span><b>0%</b><i><em></em></i></div>').join('')+'</div>'+
        '<p id="crLamp" hidden></p></div>'+
        '<div class="cr-panel"><div class="cr-line"><h2>Layers <small id="crCount"></small></h2>'+act('add','＋ Add layer')+'</div>'+
        '<div id="crLanes"></div><p id="crHelp"></p></div></div>'+
        '<div class="cr-panel" id="crInspector"><div id="crTitle"></div><div id="crTabs"></div><div id="crEditor"></div></div></div>';
      const pin=document.createElement('div');
      pin.id='crPin';pin.hidden=true;
      pin.innerHTML='<div><b id="crFocus"></b><small id="crRead"></small></div><canvas width="540" height="80" aria-hidden="true"></canvas>'+act('home','↑ Top');
      root.append(pin,document.getElementById('crGuideTemplate').content.cloneNode(true));
      const guide=$('crGuide');
      const summary=guide.querySelector('summary');
      guide.addEventListener('toggle',()=>{
        $('crGuideLink').setAttribute('aria-expanded',String(guide.open));
        if(guide.open && !root.hidden)summary.scrollIntoView({block:'start'});
      });
      const follow=()=>{
        pin.hidden=root.hidden||innerHeight<480||$('crMonitor').getBoundingClientRect().bottom>0;
      };
      window.addEventListener('scroll',follow,{passive:true});
      window.addEventListener('resize',follow);
      root.addEventListener('click',async e=>{
        const b=e.target.closest('button');
        if (!b) return;
        const keyboard=e.detail===0 && b===document.activeElement;
        try {
          await command(e);
          if (keyboard && !b.isConnected && !root.hidden && document.activeElement===document.body) {
            const keys=Object.keys(b.dataset);
            const replacement=keys.length && [...root.querySelectorAll('button')].find(el=>
              !el.disabled && keys.every(k=>el.dataset[k]===b.dataset[k]));
            if(replacement)replacement.focus({preventScroll:true});
          }
        }catch(err){api.notify(err.message)}
      });
      root.addEventListener('input',edit);
      root.addEventListener('change',e=>{editing=null;if(e.target.id!=='crName')paint()});
      $('crName').onblur=()=>{editing=null};
    }
    function shelf(){
      const box=$('crShelf');box.replaceChildren();
      const add=(text,items,key)=>{
        const head=document.createElement('h3');head.textContent=text;box.append(head);
        const row=document.createElement('div');row.className='cr-library';box.append(row);
        items.forEach((p,i)=>{
          const tile=document.createElement('button'),img=new Image(),t=document.createElement('span'),s=document.createElement('small');
          tile.dataset[key]=i;img.src=window.spinLayerArt(p);img.alt='';t.textContent=p.composition.name;s.textContent=(p.composition.layout==='strip'?'Strip':'Matrix')+' · '+p.composition.layers.length+' layers';
          tile.append(img,t,s);row.append(tile);
        });
      };
      box.innerHTML='<div class="cr-line">'+act('new','＋ Start from scratch')+act('close','Close')+'</div>';
      const saved=api.library();
      if(saved.length)add('Your effects',saved.map(x=>({...x.user,composition:{...x.user.composition,name:x.name}})),'saved');
      add('Starting points',templates.map(starter),'template');
    }
    function status(){
      root.querySelector('[data-op=undo]').disabled=!past.length;
      root.querySelector('[data-op=redo]').disabled=!future.length;
      $('crState').textContent=dirty()?'Edited':api.library().some(x=>x.name===recipe().name && JSON.stringify(extract(x.user))===original)?'Saved':'Draft';
      $('crSave').disabled=$('crLoad').disabled=!usable(recipe().name);
      if(!usable(recipe().name))$('crState').textContent='Rename';
    }
    function bounds(l){
      return l.pixel_zone ? [l.pixel_zone[1]*100/l.pixel_zone[0],l.pixel_zone[2]*100/l.pixel_zone[0]] : [l.start,l.end];
    }
    const inputs=['Kick','Bass','Mids','Treble','Beat','Downbeat','Transient','Spectrum','Loudness'];
    const tones=[band.kick,band.bass,band.mids,band.treble,'#ffcf57','#ffa570','#f89ca5','#87cafc','#ed9df6'];
    const named={kick:1,bass:2,mids:4,treble:8,low:3,loudness:256};
    const sourceMask=k=>k.startsWith('mix:')?Number(k.slice(4)):named[k]||0;
    const sourceNames=k=>inputs.filter((_,i)=>sourceMask(k)&(1<<i));
    const sourceText=k=>{
      if(k==='all')return 'Studio mix';
      if(!k.startsWith('mix:'))return options.source[k];
      const names=sourceNames(k);
      return names.length>2?(names.length===9?'All nine':names.length+' inputs'):names.join(' + ');
    };
    const tone=k=>band[k]||tones[Math.log2(sourceMask(k))]||'var(--signal)';
    function layerSound(k){
      const mask=sourceMask(k), own=k.startsWith('mix:');
      const gains=work.gains.concat(work.signal_gains), muted=inputs.filter((_,i)=>(mask&(1<<i))&&gains[i]===0);
      const name=sourceNames(k).join(' + ')||sourceText(k);
      const group=(first,end)=>'<div class="cr-grid cr-listen" style="--cols:'+(end-first)+'">'+
        inputs.slice(first,end).map((label,j)=>{
          const i=j+first,bit=1<<i;
          return '<button type="button" data-key="input" data-value="'+bit+'" style="--channel:'+tones[i]+'" aria-pressed="'+!!(mask&bit)+'">'+label+'<i aria-hidden="true"></i></button>';
        }).join('')+'</div>';
      return '<div class="cr-line"><h3>Layer inputs</h3><small id="crInputCount">'+(mask?sourceNames(k).length+' / 9':sourceText(k))+'</small></div>'+
        '<div role="group" aria-label="Layer inputs">'+group(0,4)+group(4,7)+group(7,9)+'</div>'+
        '<div class="cr-grid cr-shortcuts"><button data-key="input" data-value="511" aria-pressed="'+(mask===511)+'">All nine</button>'+
        '<button data-key="source" data-value="all" aria-pressed="'+(k==='all')+'">Studio mix</button>'+
        '<button data-key="source" data-value="spectral" aria-pressed="'+(k==='spectral')+'">Spectrum centre</button></div>'+
        '<p id="crSelection" aria-live="polite"><b>'+name+'</b> · '+(k==='spectral'?'Tracks the balance between low and high notes. Spectrum above follows energy across 16 bands.':
          k==='all'?'Follows Sound mix in Studio. Tap an input above for an independent mix.':
          own?'Tap to add or remove inputs. This layer uses its own selection and shares Studio gains.':
          'Follows the Studio mix. Tap another input to build a separate mix for this layer.')+'</p>'+
        (own&&muted.length?hint('Zero gain in Studio for '+muted.join(', ')+'. Raise the gain under Sound mix or reset the gains below.'):'');
    }
    function lanes(){
      const a=layers();
      $('crFocus').textContent=num(idx)+' · '+sourceText(chosen().source);
      $('crFocus').style.color=tone(chosen().source);
      $('crCount').textContent=a.length+' / 8';
      root.querySelector('[data-op=add]').disabled=a.length>=8;
      $('crLanes').innerHTML=a.map((l,i)=>{
        const [start,end]=bounds(l);
        const zone=(l.pixel_zone?'LED '+(l.pixel_zone[1]+1)+'–'+l.pixel_zone[2]:l.start+'–'+l.end+'%')+(recipe().layout==='matrix'?' × '+l.top+'–'+l.bottom+'%':'');
        return '<div class="cr-lane" style="--tone:'+tone(l.source)+'" data-active="'+(i===idx)+'" data-off="'+(solo>=0?solo!==i:l.mute)+'">'+
          '<button data-lane="'+i+'" aria-pressed="'+(idx===i)+'"><span>'+num(i)+'</span>'+glyph(l.kind)+
          '<div><div><b>'+options.kind[l.kind]+'</b><span class="cr-extent">'+zone+'</span><small>'+sourceText(l.source)+'</small></div>'+
          '<i class="cr-extent-track"><em style="left:'+start+'%;width:'+(end-start)+'%"></em></i></div></button>'+
          '<button data-mute="'+i+'" aria-label="Mute layer '+(i+1)+'" title="Mute layer '+(i+1)+'" aria-pressed="'+l.mute+'">M</button>'+
          '<button data-solo="'+i+'" aria-label="Solo layer '+(i+1)+' in preview" title="Solo in preview" aria-pressed="'+(solo===i)+'">S</button></div>';
      }).join('');
      $('crHelp').textContent=solo>=0?'Listening to layer '+(solo+1)+' only. Solo affects this preview. Saving keeps the full stack and its mute switches.':
       a.every(l=>l.mute||!l.opacity)?'All layers are muted or transparent. Unmute a layer or raise its opacity.':
       'M mutes a layer. S previews it alone. Each bar shows the layer’s zone.';
    }
    const title=t=>'<h3>'+t+'</h3>';
    const hint=t=>'<p class="cr-hint">'+t+'</p>';
    function slider(key,label){
      let [min,max,step,u]=ranges[key];const l=chosen();
      if(key==='start')max=l.end-1;
      if(key==='end')min=l.start+1;
      if(key==='top')max=l.bottom-1;
      if(key==='bottom')min=l.top+1;
      let value=l[key];
      if(l.pixel_zone && (key==='start'||key==='end')){
        const [count,first,stop]=l.pixel_zone;
        value=key==='start'?first+1:stop;
        min=key==='start'?1:first+1;
        max=key==='start'?stop:count;
        label=key==='start'?'First LED':'Last LED';
        u='';
      }
      return '<div class="cr-slide"><label for="cr-'+key+'">'+label+'</label>'+
        '<div><button aria-label="Decrease '+label+'" data-step="'+key+'" data-by="-1">−</button><output for="cr-'+key+'">'+value+u+'</output>'+
        '<button aria-label="Increase '+label+'" data-step="'+key+'" data-by="1">＋</button></div>'+
        '<input id="cr-'+key+'" type="range" data-field="'+key+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+value+'"></div>';
    }
    function zone(){
      const l=chosen();
      const [start,end]=bounds(l);
      return '<div class="cr-zone" data-panel="'+(recipe().layout==='matrix')+'"><i style="left:'+start+'%;width:'+(end-start)+'%;top:'+(recipe().layout==='matrix'?l.top:0)+'%;height:'+(recipe().layout==='matrix'?l.bottom-l.top:100)+'%"></i></div>';
    }
    const descriptions={
      beam:'A head of light travels across the zone with a fading trail.',
      bar:'A meter grows with the signal. Try bass with Follow level.',
      glitter:'Scattered points catch the light. Increase width for more sparkle.',
      pulse:'A soft glow swells as the sound gets louder.',
      bounce:'A ball loses height with every bounce.',
      wave:'Wave peaks draw together as the sound grows.',
      lasers:'Three beams pivot from the same point. The tips trace the strip.',
      ripple:'Twin fronts spread out from a point off centre.',
      comets:'Three heads race past each other at different speeds.',
      blocks:'The light hops between tiles. Increase width for larger steps.',
      sparks:'Five fragments fly out along different arcs.',
      curtain:'Slits open in sequence. Try Cut out over another layer.',
      rings:'Two circles expand or contract with the beat.',
      columns:'A skyline rises and falls with the selected band.',
      orbit:'A single light circles the centre of the panel.',
      rain:'Droplets fall at different speeds across the columns.',
      radar:'A sweeping line leaves a fading echo.'
    };
    function inspector(){
      const l=chosen(),panel=recipe().layout==='matrix';
      $('crInspector').style.setProperty('--tone',tone(l.source));
      $('crTitle').innerHTML='<div class="cr-line"><h2><small>'+num(idx)+'</small> '+options.kind[l.kind]+'</h2><b>'+sourceText(l.source)+'</b></div>'+
        '<div class="cr-tools">'+act('up','↑ Earlier','aria-label="Move layer earlier" '+(idx===0?'disabled':''))+
        act('down','↓ Later','aria-label="Move layer later" '+(idx===layers().length-1?'disabled':''))+
        act('copy','Duplicate',layers().length===8?'disabled':'')+act('remove','Remove',layers().length===1?'disabled':'')+'</div>';
      $('crTabs').innerHTML=opts('tab',Object.fromEntries(parts.map(t=>[t,t])),tab,'cr-tabs');
      const grid=(key,cls)=>opts(key,options[key],l[key],cls);
      let html='';
      if(tab==='Shape'){
        const arr=Object.entries(options.kind).map(([k,v])=>[k,glyph(k)+'<span>'+v.replace(' · 2D','')+'</span>']);
        html=hint(descriptions[l.kind])+opts('kind',Object.fromEntries(arr.slice(0,12)),l.kind,'cr-shapes')+
        title('Matrix · 2D')+opts('kind',Object.fromEntries(arr.slice(12)),l.kind,'cr-shapes')+
        (panel?'':hint('On strips these shapes use one row. Switch to Matrix above for the full shape.'));
      }else if(tab==='Sound'){
        const trigger=l.trigger.split('_')[0],strict=l.trigger.endsWith('_strict');
        const triggers=Object.fromEntries(Object.entries(options.trigger).filter(([k])=>!k.endsWith('_strict')));
        html=layerSound(l.source)+title('Trigger · when it fires')+opts('trigger',triggers,trigger,'cr-triggers')+
          hint(cueHints[trigger])+
          (['peak','beat','bar'].includes(trigger)?
            title('When timing is missing')+opts('missing',{hit:'Follow local hits',strict:'Stay dark'},strict?'strict':'hit','cr-two')+
            '<p class="cr-hint" id="crTiming"></p>'+act('audio','Audio settings'):'')+
          slider('sensitivity','Sensitivity')+slider('threshold','Threshold')+
          hint('Sensitivity boosts each input before the threshold. Lower the threshold if softer notes go missing.');
        if(work.gains.concat(work.signal_gains).some(x=>x!==1))html+=act('normal','Reset all nine gains');
      }else if(tab==='Motion'){
        html=title('Direction')+grid('direction')+
        slider('speed','Speed')+slider('width',l.kind==='glitter'?'Density':'Width')+slider('tail','Trail')+slider('repeat','Repeats')+
        hint('Repeats split this layer into smaller copies across its zone. Try two copies travelling from the centre out.');
      }else if(tab==='Zone'){
        html=title('Where it lights up')+'<div id="crMap">'+zone()+'</div>'+
        opts('range',{left:'Left half',middle:'Middle',right:'Right half',start:'First third',end:'Last third',whole:'Full width'},'')+
        slider('start','Start')+slider('end','End')+
        (panel?slider('top','Top')+slider('bottom','Bottom'):'')+hint(l.pixel_zone?'LED numbers refer to the original '+l.pixel_zone[0]+' LEDs. Other widths scale to fit. Choose a shortcut above to switch to percentages.':'Zones use percentages so they fit other controllers. They follow the logical layout before wiring and rotation.');
      }else{
        const picks=Object.fromEntries(slots.map((k,i)=>[k,'<i style="background:'+work.palette[i]+'"></i>'+options.colour[k]]));
        const palettes=Object.entries(api.palettes);
        html=title('Layer colour')+opts('colour',{palette:'<i style="background:'+gradient(work.palette)+'"></i>Gradient',...picks,fixed:'<i style="background:'+l.hex+'"></i>Fixed'},l.colour,'cr-swatches')+
          (l.colour==='fixed'?'<label class="cr-fixed">Fixed colour<input type="color" aria-label="Fixed colour" data-field="hex" value="'+l.hex+'"></label>':'')+
          title('Blend with earlier layers')+grid('blend')+
          hint(({add:'Sum the light from both layers.',max:'Keep the brighter value of each channel.',screen:'Lighten gently and keep more highlight detail.',over:'Cover earlier light wherever this shape appears.',cut:'Carve dark spaces in earlier layers. Place this after a bright layer.'})[l.blend])+
          slider('opacity','Opacity')+
          title('Shared palette')+'<div class="cr-strip">'+work.palette.map((c,i)=>'<input type="color" aria-label="Shared colour '+(i+1)+'" data-slot="'+i+'" value="'+c+'">').join('')+'</div>'+
          hint('These five colours feed every layer using a swatch or gradient. Editing them replaces any custom gradient stops.')+
          '<div class="cr-palettes">'+palettes.map(([name,v],i)=>'<button data-palette="'+i+'" aria-pressed="'+(work.palette.join()===v.join())+'"><i style="background:'+gradient(v)+'"></i>'+name+'</button>').join('')+'</div>';
      }
      $('crEditor').innerHTML=html;
      $('crEditor').querySelectorAll('input[type=range]').forEach(e=>window.spinRange(e));
      timingHint();
    }
    function paint(){
      $('crName').value=recipe().name;
      $('crLayout').innerHTML=opts('layout',{strip:'LED strip',matrix:'Matrix'},recipe().layout,'cr-two');
      $('crMonitor').dataset.layout=recipe().layout;
      $('crLamp').hidden=api.target().protocol!=='govee';
      $('crLamp').textContent='Govee combines this layout into one colour.';
      status();lanes();inspector();sync();
    }
    function edit(e){
      const el=e.target,{field,slot}=el.dataset;
      if(!field && slot==null && el.id!=='crName')return;
      if(el.type==='range')window.spinRange(el);
      if(editing!==el){remember();editing=el}
      if(el.id==='crName'){recipe().name=el.value;status();return}
      if(slot!=null){work.palette[+slot]=el.value;work.stops=[]}
      else if(field==='hex')chosen().hex=el.value;
      else if(chosen().pixel_zone && (field==='start'||field==='end')){
        const l=chosen(), z=l.pixel_zone;
        if(field==='start')z[1]=+el.value-1;else z[2]=+el.value;
        l.start=Math.floor(100*z[1]/z[0]); l.end=Math.ceil(100*z[2]/z[0]);
        el.parentNode.querySelector('output').textContent=el.value;
        if($('crMap'))$('crMap').innerHTML=zone();
      }else{
        chosen()[field]=+el.value;
        el.parentNode.querySelector('output').textContent=el.value+ranges[field][3];
        if($('crMap'))$('crMap').innerHTML=zone();
      }
      lanes();status();sync();
    }
    async function command(e){
      const b=e.target.closest('button');
      if(!b||b.disabled)return;
      const {op,key,value,template,saved,lane,mute,solo:s,step,by,palette}=b.dataset;
      const l=chosen(),items=layers();
      editing=null;
      if(op==='audio'){api.openAudio();return}
      if(op==='guide'){
        $('crGuide').open=true;
        const summary=$('crGuide').querySelector('summary');
        summary.focus({preventScroll:true});
        summary.scrollIntoView({block:'start'});
        return;
      }
      if(op==='editor'){
        $('crGuide').open=false;
        const selected=$('crTabs').querySelector('[aria-pressed="true"]');
        selected.focus({preventScroll:true});
        $('crInspector').scrollIntoView({block:'start'});
        return;
      }
      if(op==='home'){window.scrollTo({top:0,behavior:'instant'});return}
      if(op==='browse'||op==='close'){
        if($('crShelf').hidden)shelf();
        $('crShelf').hidden=!$('crShelf').hidden;return;
      }
      if(template!=null||saved!=null||op==='new'){
        if(!await permit())return;
        if(saved!=null){
          const entry=api.library()[+saved];if(!entry)throw Error('Reopen Designs to refresh your saved effects.');
          const p=extract(entry.user);p.composition.name=entry.name;reset(p);
        }else reset(starter(op==='new'?{name:'New effect',layout:recipe().layout,layers:[layer]}:templates[+template]));
        $('crShelf').hidden=true;paint();root.scrollIntoView({block:'start'});return;
      }
      if(op==='save'||op==='load'){
        const p=copy(work);p.composition.name=p.composition.name.trim();
        if(!p.composition.name)return;
        if(op==='load'){await api.load(p);return}
        b.disabled=true;
        const before=JSON.stringify(work);
        try{
          if(await api.save(p)){
            original=JSON.stringify(p);
            if(JSON.stringify(work)===before){work=p;$('crName').value=p.composition.name}
            if(!$('crShelf').hidden)shelf();
          }
        }finally{status()}
        return;
      }
      if(op==='undo')return travel(past,future);
      if(op==='redo')return travel(future,past);
      if(lane!=null){
        idx=+lane;lanes();inspector();
        if(innerWidth<820 && $('crTitle').getBoundingClientRect().bottom>innerHeight)
          $('crInspector').scrollIntoView({block:'start'});
        return;
      }
      if(s!=null){solo=solo===+s?-1:+s;lanes();sync();return}
      if(key==='tab'){tab=value;inspector();return}
      if(step){
        const el=$('cr-'+step);
        if(+by===1)el.stepUp();else el.stepDown();
        edit({target:el});editing=null;
        if($('crMap'))inspector();return;
      }
      if(key==='input' && l.source==='mix:'+value){
        if(+value!==511)api.notify('Keep one input selected, or tap M to mute this layer.');
        return;
      }
      remember();
      if(mute!=null){items[+mute].mute=!items[+mute].mute;solo=-1}
      else if(op==='normal'){work.gains=[1,1,1,1];work.signal_gains=[1,1,1,1,1]}
      else if(op==='up'||op==='down'){
        const next=idx+(op==='up'?-1:1);
        [items[idx],items[next]]=[items[next],items[idx]];
        idx=next;solo=-1;
      }else if(op==='add'||op==='copy'){
        if(items.length===8)return;
        const add=op==='copy'?copy(l):{...layer,source:['kick','bass','mids','treble'][items.length%4]};
        if(op==='copy')items.splice(++idx,0,add);
        else {items.push(add);idx=items.length-1;tab='Shape'}
        solo=-1;
      }else if(op==='remove'){
        items.splice(idx,1);idx=Math.min(idx,items.length-1);solo=-1;
      }else if(palette!=null){
        work.palette=copy(Object.values(api.palettes)[+palette]);work.stops=[];
      }else if(key==='range'){
        delete l.pixel_zone;
        [l.start,l.end]=({left:[0,50],middle:[25,75],right:[50,100],start:[0,33],end:[67,100],whole:[0,100]})[value];
      }else if(key==='layout')recipe().layout=value;
      else if(key==='input'){
        const next=+value===511?511:(sourceMask(l.source)^Number(value));
        l.source='mix:'+(next||Number(value));
      }
      else if(key==='missing')l.trigger=l.trigger.split('_')[0]+(value==='strict'?'_strict':'');
      else if(key==='trigger')l.trigger=value+(['peak','beat','bar'].includes(value)&&l.trigger.endsWith('_strict')?'_strict':'');
      else if(key in options)l[key]=value;
      const scroll=root.querySelector('.cr-palettes')?.scrollTop;
      paint();
      if(scroll&&root.querySelector('.cr-palettes'))root.querySelector('.cr-palettes').scrollTop=scroll;
      if(op==='add'&&innerWidth<820)$('crInspector').scrollIntoView({block:'nearest'});
    }
    function frame(bytes,rows,levels,label,ambient,timing,reading){
      if(tab==='Sound' && reading){
        const music=reading.music||{};
        const values=[...reading.input.slice(0,4),music.beat,music.downbeat,music.transient,
          Math.max(0,...(music.spectrum||[])),music.loudness];
        root.querySelectorAll('.cr-listen button').forEach((el,i)=>{
          el.style.setProperty('--meter',clip(values[i]||0,0,1));
        });
      }
      lastTiming=timing;
      timingHint();
      if(!work||!bytes.length)return;
      const canvas=$('crPix'),ctx=canvas.getContext('2d'),w=canvas.clientWidth*2,h=canvas.clientHeight*2;
      if(!w||!h)return;
      if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
      ctx.clearRect(0,0,w,h);
      const count=bytes.length/3,cols=count/rows;
      const dx=rows===1?w/cols:Math.min(w/cols,h/rows),dy=rows===1?Math.min(54,h*.46):dx;
      const x0=(w-cols*dx)*.5,y0=(h-rows*dy)*.5;
      const gap=dx>4?1.85:0;
      if(bytes.some(x=>x>0))for(let i=0;i<count;i++){
        ctx.fillStyle='rgb('+bytes[i*3]+','+bytes[i*3+1]+','+bytes[i*3+2]+')';
        ctx.fillRect(x0+i%cols*dx,y0+Math.floor(i/cols)*dy,dx-gap,dy-gap);
      }
      const quiet=label==='Waiting for sound';
      $('crSource').textContent=quiet?'No audio':label;
      $('crQuiet').hidden=!quiet;
      for (let i=0;i<4;i++){
        const meter=$('crMeters').children[i];
        const value=Math.round(clip(levels[i]*100,0,100))+'%';
        if(meter.children[1].textContent!==value){
          meter.children[1].textContent=value;
          meter.lastElementChild.firstElementChild.style.width=value;
        }
      }
      if(!$('crPin').hidden){
        $('crRead').textContent=quiet?'No audio':solo<0?'Input preview':'Solo '+num(solo);
        const pin=$('crPin').querySelector('canvas'),pen=pin.getContext('2d');
        pen.clearRect(0,0,pin.width,pin.height);
        if(rows===1)pen.drawImage(canvas,0,y0,w,dy,0,22,pin.width,36);
        else{
          const size=Math.min(pin.width,pin.height*cols/rows);
          pen.drawImage(canvas,x0,y0,dx*cols,dy*rows,(pin.width-size)/2,0,size,pin.height);
        }
      }
      if(ambient)$('crLamp').style.setProperty('--lamp','rgb('+ambient.join(',')+')');
    }
    build();
    return {
      enter(){ensure();$('crShelf').hidden=true;paint()},
      async importZones(incoming,valid){
        ensure();
        if(!await permit()||!valid())return false;
        remember();work=starter(incoming);idx=0;solo=-1;tab='Shape';editing=null;return true;
      },
      async open(o){if(!o.composition?.layers || (work&&!await permit()))return false;reset(extract(o));return true},
      preview,frame
    };
  };
})();

