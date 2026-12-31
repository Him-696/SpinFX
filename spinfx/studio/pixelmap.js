// A logical cell points to one physical LED. Only Save output commits the draft.
(() => {
  'use strict';
  const el = id => document.getElementById(id);
  const root = el('pixelEditor');
  if (!root) return;
  const field = el('segments');
  const button = (id, title) => '<button type="button" id="px' + id + '">' + title + '</button>';
  root.innerHTML = `
    <details id="pxPanel">
      <summary><span>Pixel map</span><small id="pxBadge"></small></summary>
      <p id="pxIntro">Match the picture to your wiring. Each cell is a spot in the effect. Its large number is the physical LED that lights up there.</p>
      <p id="pxWarning" hidden></p>
      <div class="pxBar">
        ${button('Undo','Undo')}${button('Redo','Redo')}${button('Clear','Use regular wiring')}
      </div>
      <div id="pxWork">
        <div id="pxVisual">
          <div class="pxMap"><canvas id="pxOverview" aria-label="Physical addresses across the whole layout"></canvas></div>
          <div class="pxBar pxNav">
            ${button('Prev','‹')}<span id="pxPage"></span>${button('Next','›')}
          </div>
          <div class="pxBar pxTools" role="group" aria-label="Pixel editing tool">
            <button type="button" data-pxtool="swap">Swap</button>
            <button type="button" data-pxtool="wire">Wire in order</button>
            <button type="button" data-pxtool="gap">Gap</button>
          </div>
          <div id="pxWiring" class="pxBar" hidden><label for="pxAddress">Next physical LED</label><input id="pxAddress" type="number" min="1" step="1" inputmode="numeric" value="1"></div>
          <p id="pxHow"></p>
          <div id="pxGrid" role="group" aria-label="Logical positions and physical LEDs"></div>
          <div class="pxBar pxJump"><label for="pxFind">Position</label><input type="number" id="pxFind" min="1" step="1" inputmode="numeric" value="1">${button('Go','Go')}</div>
          <div class="pxBar pxGen">
            ${button('Reverse','Reverse order')}${button('Snake','Snake rows')}${button('Columns','Wire by column')}
          </div>
        </div>
        <details id="pxText">
          <summary>Paste a map or import WLED JSON</summary>
          <p>Use LED numbers starting at 1, with a dash for each missing spot. For four positions try <code>3,2,-,1</code>.</p>
          <p>A WLED <code>ledmap.json</code> uses zero-based numbers and −1 for gaps. Importing <code>{"map":[2,1,-1,0]}</code> gives the same result. Use this map here only if WLED is not already applying it.</p>
          <textarea spellcheck="false" rows="4" id="pxPaste" aria-label="Pixel map text" placeholder="3,2,-,1 or WLED JSON"></textarea>
          <input hidden type="file" id="pxFile" accept=".json,application/json">
          <div class="pxBar">${button('Load','Open JSON')}${button('Show','Show current')}${button('Use','Use in draft')}</div>
        </details>
      </div>
      <div id="pxMsg" role="status" aria-live="polite"></div>
      <p class="pxFoot">Editing changes only this output draft. Choose <b>Save output</b> to apply it. The lights will stop until you start them again.</p>
    </details>`;
  const q = name => el('px' + name);
  const on = (id, callback) => q(id).addEventListener('click', callback);
  const tools = [...root.querySelectorAll('[data-pxtool]')];
  q('Prev').setAttribute('aria-label', 'Previous map section');
  q('Next').setAttribute('aria-label', 'Next map section');
  const history = new Map();
  let key = '', draft, values = [], valid = false;
  let n = 0, rows = 1, width = 0, first = 0, page = 0, tool = 'swap', selection = null;
  let cols = 0, across = 1, perPage = 1, vertical = 1, showing = 0;
  let writing = false, activeRead = 0;
  const sequential = () => Array.from({length:n}, (_,i) => i + 1);
  const integer = (v, max) => Number.isInteger(v) && v > 0 && v <= max;
  function message(text, error = false) {
    q('Msg').textContent = text;
    q('Msg').classList.toggle('pxError', error);
  }
  function parse(text, file = false) {
    const s = text.trim();
    if (!s || s.length > 131072) throw Error('Use a map smaller than 128 KB.');
    let items;
    if (s.startsWith('{') || file) {
      let data;
      try {data = JSON.parse(s);} catch {throw Error('Check the JSON braces, commas and numbers.');}
      if (!Array.isArray(data?.map)) throw Error('Choose a WLED JSON object with a map array.');
      if (data.width != null && data.width !== width || data.height != null && data.height !== rows)
        throw Error('The JSON layout must match ' + width + ' columns × ' + rows + ' rows.');
      items = data.map.map((v,i) => {
        if (!Number.isInteger(v) || v < -1 || v >= n)
          throw Error('WLED position ' + (i+1) + ' needs −1 or an address from 0 to ' + (n-1) + '.');
        return v + 1;
      });
    } else {
      if (s.startsWith('[')) throw Error('Put zero-based WLED values in a JSON object with a map key.');
      items = s.replace(/^map:/,'').split(',').map((token,i) => {
        const t = token.trim();
        if (t === '-') return 0;
        if (!/^[1-9][0-9]{0,3}$/.test(t) || +t > n)
          throw Error('Position ' + (i+1) + ' needs a dash or a number from 1 to ' + n + '.');
        return +t;
      });
    }
    if (items.length !== n) throw Error('This layout needs ' + n + ' positions. Found ' + items.length + '.');
    const assigned = new Set();
    for (const led of items) {
      if (!led) continue;
      if (assigned.has(led)) throw Error('LED ' + led + ' appears twice. Each address can be used once.');
      assigned.add(led);
    }
    if (!assigned.size) throw Error('Keep at least one connected LED.');
    return items;
  }
  const encode = a => 'map:' + a.map(v => v || '-').join(',');
  const hue = led => Math.round(248 - 214 * (led-1) / Math.max(1,n-1));
  const active = () => !root.hidden && n > 0 && q('Panel').open;
  function overview() {
    const canvas = q('Overview');
    const ctx = canvas.getContext('2d');
    const ratio = Math.min(2,window.devicePixelRatio || 1);
    const cw = canvas.clientWidth;
    if (!cw) return;
    const ch = rows === 1 ? 24 : Math.max(60, Math.min(134, cw*rows/width));
    canvas.style.height = ch + 'px';
    canvas.width = Math.round(cw*ratio);
    canvas.height = Math.round(ch*ratio);
    ctx.scale(ratio,ratio);
    const dx = cw/width, dy = ch/rows;
    for (let i = 0; i < n; ++i) {
      ctx.fillStyle = values[i] ? 'hsl(' + hue(values[i]) + ' 88% 72%)' : '#18181c';
      ctx.fillRect((i % width)*dx, Math.floor(i/width)*dy, Math.max(1,dx - (dx > 6)), Math.max(1,dy - (dy > 6)));
    }
    ctx.lineWidth = 2;
    ctx.strokeStyle = '#fff';
    if (perPage > 1) {
      const x = first % width, y = Math.floor(first/width);
      ctx.strokeRect(x*dx+1, y*dy+1, Math.max(2,Math.min(width-x,cols*(rows===1?vertical:1))*dx-2),
                     Math.max(2,Math.min(rows-y,vertical)*dy-2));
    }
    canvas.setAttribute('aria-label', width + ' by ' + rows + ' layout. ' + values.filter(Boolean).length + ' positions connected.');
  }
  function jump(i) {
    const cap = Math.max(3, Math.min(10,Math.floor((q('Grid').clientWidth + 4)/49)));
    cols = Math.min(cap,width);
    vertical = Math.min(6,rows === 1 ? Math.ceil(n/cols) : rows);
    across = rows === 1 ? 1 : Math.ceil(width/cols);
    perPage = rows === 1 ? Math.ceil(n/(cols*vertical)) : across*Math.ceil(rows/vertical);
    page = rows === 1 ? Math.floor(i/(cols*vertical)) :
      Math.floor(i/width/vertical)*across + Math.floor((i%width)/cols);
  }
  function paint() {
    if (!active() || !valid || q('Work').hidden) return;
    first = rows === 1 ? page*cols*vertical :
      Math.floor(page/across)*vertical*width + (page%across)*cols;
    q('Prev').disabled = !page;
    q('Next').disabled = page >= perPage - 1;
    q('Page').textContent = (rows === 1 ? n + ' LEDs' : width + ' × ' + rows) +
      ' · ' + (page+1) + ' of ' + perPage;
    q('Grid').style.setProperty('--px-cols', String(cols));
    const focus = q('Grid').contains(document.activeElement) ? document.activeElement.dataset.pos : '';
    const fragment = document.createDocumentFragment();
    showing = 0;
    for (let j = 0; j < vertical; j++) {
      for (let k = 0; k < cols; k++) {
        if (rows > 1 && first%width + k >= width) break;
        const i = first + j*(rows===1?cols:width) + k;
        if (i >= n) break;
        const b = document.createElement('button');
        const number = document.createElement('small');
        b.type = 'button';
        b.dataset.pos = String(i+1);
        b.style.gridColumn = String(k+1);
        b.setAttribute('aria-label', 'Position ' + (i+1) + ', ' + (values[i] ? 'LED ' + values[i] : 'gap'));
        b.setAttribute('aria-pressed',String(selection === i));
        if (!values[i]) b.classList.add('pxGap');
        else b.style.setProperty('--px-hue',String(hue(values[i])));
        number.textContent = '#' + (i+1);
        b.append(number, String(values[i] || '–'));
        fragment.append(b);
        ++showing;
      }
    }
    q('Grid').replaceChildren(fragment);
    if (focus) q('Grid').querySelector('[data-pos="' + focus + '"]')?.focus({preventScroll:true});
    overview();
  }
  function refresh() {
    root.hidden = el('protocol').value !== 'wled';
    if (root.hidden) {++activeRead; return;}
    n = Number(el('pixels').value);
    rows = Number(el('rows').value);
    const raw = field.value.trim();
    const k = [el('target')?.value || '',n,rows].join('/');
    if (key !== k) {
      ++activeRead;
      key = k;
      first = 0;
      selection = null;
      q('Address').value = q('Find').value = 1;
      q('Paste').value = '';
      message('');
    }
    if (!history.has(k)) {
      if (history.size >= 16) history.delete(history.keys().next().value);
      history.set(k,{undo:[],redo:[],raw});
    }
    draft = history.get(k);
    if (draft.raw !== raw) {
      draft.undo.length = draft.redo.length = 0;
      draft.raw = raw;
      selection = null;
    }
    const split = el('stripToggle')?.getAttribute('aria-expanded') === 'true';
    const wrong = !integer(n,4096) || !integer(rows,256) || n%rows !== 0;
    const warnings = [];
    valid = false;
    if (wrong) warnings.push('Enter a valid LED count and a row count that divides it evenly.');
    else if (split) warnings.push('Return to one effect under Strip effects to use a pixel map.');
    else {
      width = n/rows;
      q('Address').max = q('Find').max = n;
      if (raw && !raw.startsWith('map:')) warnings.push('Strip ranges are in use. Choose regular wiring to clear them before making a map.');
      else {
        try {
          values = raw ? parse(raw) : sequential();
          valid = true;
        } catch (e) {warnings.push(e.message + ' Clear the map or paste a replacement.');}
      }
      if (rows>1 && el('serpentine').checked)
        warnings.push('Reverse alternate rows runs before this map. Turn it off if your map already reverses rows.');
    }
    q('Work').hidden = !!(wrong || split || raw && !raw.startsWith('map:'));
    q('Visual').hidden = !valid;
    q('Snake').hidden = q('Columns').hidden = rows === 1;
    q('Snake').disabled = el('serpentine').checked;
    q('Warning').textContent = warnings.join(' ');
    q('Warning').hidden = !warnings.length;
    q('Badge').textContent = !raw ? 'Regular wiring' : !raw.startsWith('map:') ? 'Strip ranges' :
      valid ? values.filter(Boolean).length + ' / ' + n + ' mapped' : 'Check map';
    q('Undo').disabled = !draft.undo.length;
    q('Redo').disabled = !draft.redo.length;
    q('Clear').disabled = !raw;
    q('Show').disabled = !valid;
    if (valid && active()) {
      jump(Math.min(first,n-1));
      paint();
    }
  }
  function commit(raw, feedback, record = true) {
    selection = null;
    if (record && draft.raw !== raw) {
      draft.undo.push(draft.raw);
      if (draft.undo.length > 40) draft.undo.shift();
      draft.redo.length = 0;
    }
    ++activeRead;
    draft.raw = raw;
    field.value = raw;
    writing = true;
    try {field.dispatchEvent(new Event('input', {bubbles:true}));}
    finally {writing = false;}
    refresh();
    message(feedback);
  }
  function apply(a, feedback) {
    if (!a.some(Boolean)) return message('Keep at least one connected LED.',true);
    commit(encode(a),feedback);
  }
  function mode(name) {
    tool = name;
    selection = null;
    for (const b of tools) b.setAttribute('aria-pressed', String(b.dataset.pxtool === name));
    q('Wiring').hidden = name !== 'wire';
    q('How').textContent = {
      swap:'Tap two cells to exchange their LED numbers, even across pages.',
      gap:'Tap a missing spot to leave it dark. Tap a gap again to give it the first unused LED.',
      wire:'Tap cells in wiring order. If the next LED is already assigned, the two positions swap.'
    }[tool];
    message('');
    paint();
  }
  function edit(i) {
    if (!valid || !active() || q('Work').hidden || i >= n) return;
    const a = values.slice();
    if (tool === 'swap') {
      const j = selection;
      if (j === null) {
        selection = i;
        paint();
        return message('Position ' + (i+1) + ' selected. Choose another cell or tap it again to cancel.');
      }
      if (i === j) {selection = null; paint(); return message('');}
      [a[i],a[j]] = [a[j],a[i]];
    } else if (tool === 'gap') {
      if (a[i]) a[i] = 0;
      else {const used = new Set(a); a[i] = sequential().find(v => !used.has(v));}
    } else {
      const led = Number(q('Address').value);
      if (!integer(led,n)) return message('Enter an LED from 1 to ' + n + '.',true);
      const j = a.indexOf(led);
      if (j !== -1) a[j] = a[i];
      a[i] = led;
      q('Address').value = led === n ? 1 : led+1;
    }
    apply(a,'Position ' + (i+1) + (a[i] ? ' → LED ' + a[i] : ' is a gap') + ' · Draft');
  }
  for (const b of tools) b.addEventListener('click',() => mode(b.dataset.pxtool));
  q('Grid').addEventListener('click',e => {
    const b = e.target.closest('button[data-pos]');
    if (b) edit(Number(b.dataset.pos)-1);
  });
  on('Prev',() => {if (page>0) {page--;paint();}});
  on('Next',() => {if (page+1<perPage) {page++;paint();}});
  on('Go',() => {
    const pos = Number(q('Find').value);
    if (!integer(pos,n)) return message('Enter a position from 1 to ' + n + '.',true);
    jump(pos-1); paint();
    q('Grid').querySelector('[data-pos="'+pos+'"]')?.focus();
  });
  q('Find').addEventListener('keydown',e => {if (e.key==='Enter') {e.preventDefault();q('Go').click();}});
  on('Overview',e => {
    const rect = q('Overview').getBoundingClientRect();
    const col = Math.floor((e.clientX-rect.left)/rect.width*width);
    const row = Math.floor((e.clientY-rect.top)/rect.height*rows);
    jump(Math.max(0,Math.min(n-1,row*width+col)));paint();
  });
  on('Clear',() => commit('', 'Regular wiring · Draft'));
  for (const [id,from,to] of [['Undo','undo','redo'],['Redo','redo','undo']]) {
    on(id,() => {
      if (!draft[from].length) return;
      draft[to].push(draft.raw);
      commit(draft[from].pop(),id + ' · Draft',false);
    });
  }
  on('Reverse',() => apply(values.slice().reverse(),'Reversed · Draft'));
  on('Snake',() => apply(sequential().map(v => Math.floor((v-1)/width)%2 ?
    v + width-1 - 2*((v-1)%width) : v),'Alternating rows · Draft'));
  on('Columns',() => apply(sequential().map(v => ((v-1)%width)*rows + Math.floor((v-1)/width)+1),'Columns · Draft'));
  on('Show',() => {q('Paste').value = encode(values);q('Paste').select();});
  on('Use',() => {
    try {apply(parse(q('Paste').value),'Map added to the draft. Check the grid before saving.');}
    catch (e) {message(e.message,true);}
  });
  on('Load',() => q('File').click());
  q('File').addEventListener('change', async () => {
    const file = q('File').files?.[0];
    if (!file) return;
    const id = ++activeRead;
    q('File').value = '';
    if (file.size > 131072) return message('Choose a WLED JSON file up to 128 KB.',true);
    try {
      const text = await file.text();
      if (id !== activeRead || !active()) return;
      parse(text,true);
      q('Paste').value = text;
      message('File checked. Choose Use in draft to add this wiring.');
    } catch (e) {if (id === activeRead) message(e.message,true);}
  });
  for (const id of ['pixels','rows','serpentine','segments']) el(id).addEventListener('input',() => {
    if (!writing) refresh();
  });
  document.addEventListener('click',e => {
    if (e.target.closest('[data-protocol], #stripToggle')) queueMicrotask(refresh);
  });
  q('Panel').addEventListener('toggle',refresh);
  new ResizeObserver(() => {
    if (valid && active() && q('Grid').clientWidth) {jump(first);paint();}
  }).observe(q('Grid'));
  window.spinMapRefresh = refresh;
  mode('swap');
  refresh();
})();
