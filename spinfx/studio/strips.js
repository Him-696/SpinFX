// The editor owns a local routing draft. Only Save output can change the wiring.
window.spinStrips = function ({catalogue, chosen, effectName, picker}) {
  const el = id => document.getElementById(id);
  const panel = el('stripPanel'), rail = el('stripRail'), list = el('stripRows');
  const toggle = el('stripToggle'), add = el('stripAdd'), even = el('stripEven');
  const status = el('stripStatus'), hint = el('stripHint');
  const effects = catalogue.filter(e => e.layout === 'strip').sort((a,b) => a.name.localeCompare(b.name));
  const colours = ['#ffda39','#ff8967','#a7acff','#63c5ff','#ff9bda','#ffba6d','#cfafff','#80ddff'];
  const pixels = () => Number(el('pixels').value);
  const length = r => Math.abs(r.end-r.start)+1;
  const copy = rows => rows.map(row => ({...row}));
  const validCount = n => Number.isInteger(n) && n >= 2 && n <= 4096;
  let rows = [], parked = [], owner;
  function node(parent, tag, cls, value) {
    const x = document.createElement(tag);
    if (cls) x.className = cls;
    if (value != null) x.textContent = value;
    parent.append(x);
    return x;
  }
  function button(parent, cls, text, label, action) {
    const b = node(parent,'button',cls,text);
    b.type = 'button';
    b.setAttribute('aria-label',label);
    b.onclick = action;
    return b;
  }
  function available() {
    if (chosen().native) return 'Release the WLED reservation to use strip effects.';
    if (el('protocol').value !== 'wled') return 'Choose WLED. Govee LAN sends a single colour to the whole light.';
    if (Number(el('rows').value) !== 1) return 'Set Rows to 1 to use strip effects.';
    if (el('segments').value.trim()) return 'Clear Strip ranges in Advanced output settings before using strip effects.';
    if (!validCount(pixels())) return 'Enter a total of 2 to 4096 LEDs.';
    return '';
  }
  function problem() {
    const n = pixels();
    for (let i=0; i<rows.length; ++i) {
      const {start,end} = rows[i];
      if (![start,end].every(x=>Number.isInteger(x) && x>=1 && x<=n))
        return 'Strip '+(i+1)+' needs whole LED numbers from 1 to '+n+'.';
      for (let j=0; j<i; ++j) {
        const other = rows[j];
        if (Math.min(start,end) <= Math.max(other.start,other.end) &&
            Math.max(start,end) >= Math.min(other.start,other.end))
          return 'Strips '+(j+1)+' and '+(i+1)+' overlap. Give each LED one effect.';
      }
    }
    return '';
  }
  function update() {
    const reason = available(), active = !!rows.length;
    toggle.disabled = !active && !!reason;
    toggle.textContent = active ? 'Use one effect' : parked.length ? 'Restore split' : 'Split into strips';
    toggle.setAttribute('aria-expanded', String(active));
    el('stripWorkspace').hidden = !active;
    el('stripInfo').textContent = active ?
      'Strip 1 follows Studio. Choose an effect and inputs here for each extra strip. All strips share the palette, brightness and gains.' :
      reason || (parked.length ? 'Save output to remove this split. Restore it before saving to keep your strip settings.' :
      'Give 2–8 runs of LEDs their own effects and sound mixes on one WLED controller.');
    if (!active) return;
    const n = pixels(), issue = reason || problem();
    const used = rows.reduce((sum,r)=>sum+length(r),0);
    status.textContent = issue || (used+' of '+n+' LEDs assigned'+(n > used ? ' · '+(n-used)+' dark' : ''));
    status.classList.toggle('rangeError',!!issue);
    even.disabled = !!reason || rows.length>n;
    add.disabled = !!issue || rows.length >= Math.min(8,n);
    rail.replaceChildren();
    for (const [i,r] of rows.entries()) {
      const row = list.children[i];
      for (const field of row.querySelectorAll('input')) field.max = n;
      const valid = [r.start,r.end].every(x=>Number.isInteger(x) && x>=1 && x<=n);
      row.querySelector('.stripCount').textContent = valid ? length(r)+(length(r)===1?' LED':' LEDs') : 'Check range';
      if (!valid || !validCount(n)) continue;
      const block = node(rail,'span','', (i+1)+(r.start>r.end?' ←':' →'));
      block.style.left = 100*(Math.min(r.start,r.end)-1)/n+'%';
      block.style.width = 100*length(r)/n+'%';
      block.style.backgroundColor = colours[i];
    }
  }
  function divide() {
    const n = pixels();
    rows.forEach((r,i)=>{
      const first = 1+Math.floor(n*i/rows.length), last = Math.floor(n*(i+1)/rows.length);
      [r.start,r.end] = r.start>r.end ? [last,first] : [first,last];
    });
    render();
  }
  function newStrip() {
    const defaults=['studio','mix_aftershock','line_ink','energy','moon-transit','neon-marquee','spectrum','crystal-fault'];
    const effect = defaults[rows.length];
    return {start:1,end:1,bands:15,effect:effects.some(e=>e.id===effect)?effect:effects[0].id};
  }
  function append() {
    // Fill the largest unused interval first. Keep existing custom endpoints
    // whenever possible. With full coverage, split the longest run in two.
    const n = pixels(), free = [];
    let cursor = 1;
    for (const [lo,hi] of rows.map(r=>[Math.min(r.start,r.end),Math.max(r.start,r.end)]).sort((a,b)=>a[0]-b[0])) {
      if (cursor<lo) free.push([cursor,lo-1]);
      cursor = hi+1;
    }
    if (cursor<=n) free.push([cursor,n]);
    const r = newStrip();
    if (free.length) {
      [r.start,r.end] = free.sort(([a,b],[c,d])=>(d-c)-(b-a))[0];
    } else {
      const longest = rows.reduce((best,r)=>length(r)>=length(best)?r:best);
      const step = Math.sign(longest.end-longest.start);
      r.start = longest.start + Math.ceil(length(longest)/2)*step;
      r.end = longest.end;
      longest.end = r.start-step;
    }
    rows.push(r);
    render();
    list.lastElementChild.querySelector('input').focus();
  }
  function render() {
    list.replaceChildren();
    rows.forEach((r,i)=>{
      const num = i+1, title = 'Strip '+num;
      const card = node(list,'div','stripCard');
      card.style.setProperty('--run',colours[i]);
      card.setAttribute('role','group');
      card.setAttribute('aria-label',title);
      const head = node(card,'div','stripHead');
      node(head,'strong','',title);
      node(head,'span','stripCount');
      if (i && rows.length>2) button(head,'stripRemove','Remove','Remove strip '+num,()=>{
        rows.splice(i,1);
        render();
        add.focus();
      });
      const bounds = node(card,'div','stripBounds');
      for (const key of ['start','end']) {
        const label = node(bounds,'label','',key==='start'?'Start LED':'End LED');
        const input = node(label,'input');
        input.type='number'; input.inputMode='numeric'; input.min=1; input.required=true;
        input.setAttribute('aria-label',title+' '+key);
        input.value = r[key] || '';
        input.oninput = ()=>{r[key]=Number(input.value);update();};
      }
      button(bounds,'stripReverse','Reverse','Reverse strip '+num,()=>{
        [r.start,r.end]=[r.end,r.start];
        render();
        list.children[i].querySelector('.stripReverse').focus();
      });
      if (!i) {
        const saved = chosen();
        card.classList.add('stripMainCard');
        const summary = node(card,'div','stripPrimary');
        node(summary,'small','','Saved Studio look');
        node(summary,'strong','',effectName(saved));
        node(summary,'small','','Selected inputs');
        node(summary,'span','stripSources',window.spinMixer.bandNames(saved.react_bands));
        button(summary,'stripMixJump','Edit in Studio ↗','Edit in Studio · Strip 1 sound mix',()=>window.spinMixJump());
        return;
      }
      const select = node(card,'select');
      select.id = 'stripEffect'+num;
      select.setAttribute('aria-label',title+' effect');
      for (const effect of effects) select.add(new Option(effect.name,effect.id));
      select.value = r.effect;
      select.onchange = ()=>{r.effect=select.value;};
      picker(select);
      const bank = node(card,'div','stripBank');
      const sync = window.spinMixer.sourceBank(bank, title, () => r.bands, mask => {
        r.bands = mask;
        sync();
      });
      sync();
    });
    update();
  }
  toggle.onclick = ()=>{
    if (rows.length) {parked=rows;rows=[];render();}
    else if (parked.length) {rows=parked;parked=[];render();}
    else {
      rows = [{start:1,end:1,effect:'studio'}];
      rows.push(newStrip());
      divide();
    }
  };
  add.onclick=append;
  even.onclick=divide;
  for (const id of ['pixels','rows','segments']) el(id).addEventListener('input',update);
  function sync() {
    if (owner!==chosen().id) return;
    render();
  }
  return {
    sync,update,
    show(o) {
      const first = o.strips?.[0];
      hint.hidden = !first;
      if (first) hint.querySelector('span').textContent = 'Editing strip 1 of '+o.strips.length+
        ' · LEDs '+first.start+' → '+first.end+' · Shared palette, brightness and gains';
    },
    load(o, prior) {
      owner=o.id;
      rows=copy(prior?.rows ?? o.strips ?? []);
      parked=copy(prior?.parked || []);
      // Only the geometry belongs to this draft. Strip 1 always follows
      // the saved Studio inputs, even when reopening a parked split.
      if (rows.length) delete rows[0].bands;
      if (parked.length) delete parked[0].bands;
      sync();
    },
    draft:()=>({rows:copy(rows),parked:copy(parked)}),
    active:()=>!!rows.length,
    read() {
      const issue = rows.length && (available() || problem());
      if (issue) {
        update();
        status.focus();
        status.scrollIntoView({block:'center'});
        throw Error(issue);
      }
      const routes = copy(rows);
      if (routes.length) routes[0].bands = chosen().react_bands;
      return routes;
    },
    focus() {
      panel.scrollIntoView({block:'start'});
      toggle.focus({preventScroll:true});
    },
  };
};
