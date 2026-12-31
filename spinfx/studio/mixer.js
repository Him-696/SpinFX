// Output routing stays local until one explicit save. No audio, transport or network calls.
(() => {
  'use strict';
  const labels = ['Kick', 'Bass', 'Mids', 'Treble', 'Beat', 'Downbeat', 'Transient', 'Spectrum', 'Loudness'];
  const sources = ['kick', 'bass', 'mids', 'treble'];
  const sourceMask = { kick: 1, bass: 2, mids: 4, treble: 8, low: 3, all: 15, spectral: 15, loudness: 15 };
  const channels = 'kbmh';
  const unity = labels.map(() => 1);
  const editable = ['react_bands', 'gains', 'signal_gains', 'brightness', 'details', 'composition'];
  const copy = x => JSON.parse(JSON.stringify(x));
  const equal = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const pct = value => Math.round(value * 100) + '%';
  const indices = mask => labels.map((_, i) => i).filter(i => mask & (1 << i));
  const bands = mask => indices(mask).map(i => labels[i]).join(' + ');
  const plural = (n, word) => n + ' ' + word + (n === 1 ? '' : 's');
  const allGains = o => o.gains.concat(o.signal_gains || unity.slice(4));
  function setGains(o, values) {
    o.gains = values.slice(0, 4);
    o.signal_gains = values.slice(4);
  }
  const audible = (o, mask = o.react_bands) => allGains(o).reduce(
    (bits, gain, i) => gain ? bits | (1 << i) : bits, 0
  ) & mask;

  // Mute covers every strip and independent Creator mix, including sources
  // that are absent from the Studio mix for strip 1.
  const activeLayer = layer => !layer.mute && layer.opacity !== 0;
  const layerMix = layer => layer.source.startsWith('mix:') ? Number(layer.source.slice(4)) : 0;
  const independent = o => (o.composition?.layers || []).filter(activeLayer)
    .reduce((bits, layer) => bits | layerMix(layer), 0);
  const allSelections = o => (o.strips || []).slice(1)
    .reduce((bits, part) => bits | part.bands, o.react_bands | independent(o));
  const anyAudible = o => !!audible(o, allSelections(o));
  function element(tag, parent, className, text) {
    const e = document.createElement(tag);
    if (className) e.className = className;
    if (text != null) e.textContent = text;
    if (parent) parent.append(e);
    return e;
  }
  function button(parent, cls, text, click) {
    const b = element('button', parent, cls, text);
    b.type = 'button';
    b.onclick = click;
    return b;
  }
  // Output mixer and split-strip cards share the same selection behaviour.
  // Solo is a one-shot edit of the draft, never a change to the audio source.
  function sourceBank(parent, name, read, write) {
    parent.setAttribute('role', 'group');
    parent.setAttribute('aria-label', name + ' sound mix');
    const entries = [];
    function add(label, key, cls) {
      const shortcut = key === 15 || key === 511;
      const b = button(parent, cls, label, () => {
        const before = read();
        const isolate = solo.getAttribute('aria-pressed') === 'true';
        arm(false);
        const next = shortcut || isolate
          ? key : (before ^ key) || before;
        if (next !== before) write(next);
      });
      b.setAttribute('aria-label', name + ' ' + label);
      if (parent.classList.contains('mxBank')) b.dataset.mask = key;
      entries.push({key, b, shortcut});
    }
    labels.forEach((label, i) => add(label, 1 << i, 'mxSwitch mxBand' + i +
      (i < 4 ? ' mxFrequency' : i < 7 ? ' mxPulse' : ' mxLevel')));
    add('Bands only', 15, 'mxShortcut');
    add('All 9', 511, 'mxShortcut');
    const solo = button(parent, 'mxShortcut mxSolo', 'Solo', () => arm(solo.getAttribute('aria-pressed') !== 'true'));
    solo.setAttribute('aria-label', name + ' Solo');
    solo.title = 'Tap Solo, then tap the one source to keep. Tap Solo again to cancel.';
    function arm(active) {
      solo.setAttribute('aria-pressed', String(active));
      solo.textContent = active ? 'Pick one…' : 'Solo';
    }
    arm(false);
    return (heard = read()) => {
      const mask = read();
      for (const {key, b, shortcut} of entries) {
        const selected = shortcut ? mask === key : !!(mask & key);
        b.setAttribute('aria-pressed', String(selected));
        b.classList.toggle('mxSilent', selected && !shortcut && !(heard & key));
      }
    };
  }
  function glyph(parent, d) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg'), path = document.createElementNS(ns, 'path');
    svg.setAttribute('viewBox', '0 0 20 20');
    svg.setAttribute('aria-hidden', 'true');
    path.setAttribute('d', d);
    svg.append(path);
    parent.prepend(svg);
  }
  function slider(parent, name, label, max, set) {
    const line = element('label', parent, 'mxFader');
    element('span', line, '', label);
    const field = element('input', line), readout = element('b', line);
    field.type = 'range';
    field.min = 0;
    field.max = max;
    field.step = 1;
    field.setAttribute('aria-label', name + ' · ' + label);
    field.oninput = () => set(field.valueAsNumber / 100);
    return value => {
      field.value = Math.round(value * 100);
      window.spinRange(field, pct(value));
      readout.textContent = pct(value);
    };
  }
  function split(n) {
    if (n === 2) return [3, 12];
    if (n === 3) return [3, 4, 8];
    return Array.from({length: n}, (_, i) => 1 << (i % 4));
  }
  function patch(base, draft) {
    const result = { id: draft.id };
    for (const key of editable) if (!equal(base[key], draft[key])) result[key] = copy(draft[key]);
    return Object.keys(result).length > 1 ? result : null;
  }
  // Letter codes use post-mix lanes. Numbered inputs are isolated sources,
  // so neither a different music signal nor a batch remap can replace them.
  function routing(o, effect, mask, defaults) {
    const custom = o.composition?.layers?.length;
    if (!custom && !effect?.roles) return null;
    const order = o.details?.order || channels;
    if (!custom && /[1-9]/.test(order)) {
      const direct = [...order].reduce((bits, c) =>
        /[1-9]/.test(c) ? bits | (1 << (Number(c) - 1)) : bits, 0);
      const missing = direct & ~mask;
      if (!missing) return null;
      return {
        text: 'Muted movement inputs · ' + bands(missing) +
          '. Check the source switches and gains, or open Advanced → Movement inputs.',
        warn: true,
      };
    }
    if (!mask) return null;
    const followsStudio = layer => activeLayer(layer) && !layerMix(layer);
    const slots = custom
      ? o.composition.layers.filter(followsStudio).map(l => sourceMask[l.source])
      : [...order].map(c => 1 << channels.indexOf(c));
    if (!slots.length && independent(o)) return null;
    if (!slots.length) return {
      text: o.composition.layers.every(l => l.mute) ? 'All layers are muted. Enable a layer in Creator.' :
        'No visible layers. Check opacity and mute in Creator.',
      warn: true,
    };
    // Music signals feed the effect’s four post-mix lanes.
    if (mask & ~15) return null;
    const quiet = slots.filter(m => !(m & mask)).length;
    const used = slots.reduce((m, bit) => m | bit, 0);
    const missed = mask & ~used;
    if (!quiet && !missed) return null;
    const what = custom ? 'layer' : 'movement';
    const text = quiet === slots.length ? 'No active ' + what + ' uses ' + bands(mask) + '.'
      : quiet ? quiet + ' of ' + slots.length + ' ' + what + 's have no input.'
      : 'Unused by the ' + what + 's · ' + bands(missed);
    const allowed = indices(mask);
    const follow = () => {
      if (custom) {
        // One layer can follow the entire selected mix. With enough layers give
        // each band a distinct part, in the order shown in the editor.
        let i = 0;
        for (const layer of o.composition.layers) if (followsStudio(layer)) {
          layer.source = slots.length < allowed.length ? 'all' : sources[allowed[i++ % allowed.length]];
        }
      } else {
        if (!Object.keys(o.details).length) o.details = copy(defaults[o.effect]);
        o.details.order = slots.map((_, i) => channels[allowed[i % allowed.length]]).join('');
      }
    };
    return {
      text, warn: quiet > 0,
      follow: custom || o.details?.order || defaults?.[o.effect] ? follow : null,
    };
  }

  window.spinMixer = function spinMixer(root, {apply, edit}) {
    root.replaceChildren();
    root.setAttribute('role', 'region');
    root.setAttribute('aria-label', 'Output mixer');
    const header = element('div', root, 'mxHeader');
    const intro = element('div', header);
    const title = element('h2', intro, '', 'Output mixer');
    glyph(title, 'M2 10h3m3 0h4m3 0h3M4 5v10m6-13v16m6-12v8');
    element('p', intro, '', 'Tap a source to add or remove it. Keep at least one selected. To use just one, tap Solo and pick a source.');
    const plans = element('div', header, 'mxPlans');
    const rows = element('div', root, 'mxRows');
    const footer = element('div', root, 'mxFooter');
    const status = element('span', footer, 'mxStatus');
    status.setAttribute('role', 'status');
    const actions = element('div', footer, 'mxActions');
    const discardBtn = button(actions, 'mxDiscard', 'Discard', discard);
    const applyBtn = button(actions, 'mxApply primary', 'Apply mix', save);
    let original = [], draft = [], revision, effects = new Map(), defaults, selected;
    let pending = false, message = '', failure = false;
    const expanded = new Set(), priorGains = new Map(), conflicts = new Set();
    let views = [], choices = [];
    const changes = () => draft.map((o, i) => patch(original[i], o)).filter(Boolean);
    const dirty = () => changes().length > 0;
    function update() {
      const patches = changes();
      const disabled = !patches.length || pending;
      const count = patches.filter(p => original.find(o => o.id === p.id).enabled).length;
      let summary = '';
      if (patches.length) {
        const kinds = [];
        for (const [key, label] of [['react_bands','sources'], ['gains','band gains'], ['signal_gains','signal gains'], ['brightness','brightness'], ['details','movement inputs'], ['composition','layers']]) {
          if (patches.some(p => key in p)) kinds.push(label);
        }
        summary = plural(patches.length, 'output') + ' changed · ' + kinds.join(', ') + (count ? ' · ' + count + ' enabled' : '');
      }
      if (conflicts.size) summary = 'A saved mix changed. Review the marked output before applying.';
      const announcement = pending ? 'Saving mix…' : message || summary;
      if (status.textContent !== announcement) status.textContent = announcement;
      status.classList.toggle('mxProblem', failure || conflicts.size > 0);
      footer.hidden = !patches.length && !message && !pending;
      actions.hidden = !patches.length && !pending;
      discardBtn.disabled = disabled;
      applyBtn.disabled = disabled || !!conflicts.size;
      plans.inert = rows.inert = pending;
      for (const {b, masks} of choices) {
        b.setAttribute('aria-pressed', String(draft.every((o, i) => o.react_bands === masks[i])));
      }
    }
    function resetMessage() {
      message = '';
      failure = false;
    }
    function discard() {
      if (pending) return;
      conflicts.clear();
      draft = copy(original);
      resetMessage();
      paint();
    }
    async function save() {
      if (pending || !dirty() || conflicts.size) return;
      pending = true;
      resetMessage();
      update();
      try {
        const result = await apply(changes(), revision);
        if (result) {
          original = copy(result.outputs);
          draft = copy(original);
          conflicts.clear();
          revision = result.revision;
          message = 'Mix saved · output switches unchanged';
          paint();
        }
      } catch (err) {
        failure = true;
        message = err.message || 'Could not save this mix. Try again.';
      } finally {
        pending = false;
        update();
      }
    }
    function buildPlans() {
      plans.replaceChildren();
      choices = [];
      const n = draft.length;
      plans.hidden = n === 1;
      if (plans.hidden) return;
      const masks = split(n);
      function plan(name, values) {
        const b = button(plans, 'mxPlan', name, () => {
          resetMessage();
          draft.forEach((o, i) => {
            o.react_bands = values[i];
            views[i].refresh();
          });
          update();
        });
        b.title = values.map((m, i) => draft[i].name + ' · ' + bands(m)).join('\n');
        // A miniature routing diagram, one colour row per destination.
        const chart = element('span', null, 'mxChart');
        chart.setAttribute('aria-hidden', 'true');
        for (const m of values.slice(0, 4)) {
          for (let i = 0; i < 4; i++) element('i', chart, m & (1 << i) ? 'mxBand' + i : '');
        }
        b.prepend(chart);
        choices.push({b, masks: values});
      }
      plan('Bands only', draft.map(() => 15));
      plan('Split bands', masks);
      plan('Reverse split', [...masks].reverse());
    }
    function addRow(o, i) {
      const base = original[i], effect = effects.get(o.effect);
      const row = element('div', rows, 'mxRow');
      row.dataset.output = o.id;
      row.setAttribute('role', 'group');
      row.setAttribute('aria-label', o.name);
      const id = button(row, 'mxIdentity', null, () => edit(o.id));
      id.setAttribute('aria-label', 'Edit output ' + o.name);
      id.title = 'Edit output · ' + (o.host || 'Set up address');
      const index = element('span', id, 'mxIndex', String(i + 1).padStart(2, '0'));
      const identity = element('span', id, 'mxName');
      element('b', identity, '', o.name);
      const caption = element('span', identity, 'mxCaption');
      const state = element('span', caption, 'mxState', o.native ? 'Native' : o.enabled ? 'Enabled' : 'Stopped');
      state.classList.toggle('mxOn', o.enabled);
      const kind = o.protocol === 'govee' ? 'Govee' : 'WLED';
      const name = o.composition?.name || effect?.name || o.effect;
      id.setAttribute('aria-describedby', 'mx-caption-' + o.id);
      caption.id = 'mx-caption-' + o.id;
      const label = element('span', caption, 'mxEffect', kind + (o.strips?.length?' · Strip 1 of '+o.strips.length:'') + ' · ' + name);
      label.title = name;
      if (!o.host) element('span', identity, 'mxProblem', 'Set up address ↘');
      const bank = element('div', row, 'mxBank');
      function change() {
        resetMessage();
        if (!patch(base, o)) conflicts.delete(o.id);
        refresh();
        update();
      }
      const updateBank = sourceBank(bank, o.name, () => o.react_bands, mask => {
        o.react_bands = mask;
        change();
      });
      const light = slider(row, o.name, 'Brightness', 100, v => {
        o.brightness = v;
        change();
      });
      const tools = element('div', row, 'mxTools');
      const mute = button(tools, 'mxMute', 'Mute', () => {
        if (anyAudible(o)) {
          priorGains.set(o.id, allGains(o));
          setGains(o, unity.map(() => 0));
        } else {
          if (!allGains(o).some(Boolean)) setGains(o, priorGains.get(o.id) || unity);
          if (!anyAudible(o)) {
            const values = allGains(o);
            for (const lane of indices(allSelections(o))) values[lane] = 1;
            setGains(o, values);
          }
        }
        change();
      });
      const levels = button(tools, 'mxExpand', 'Gains', () => {
        if (expanded.has(o.id)) expanded.delete(o.id);
        else expanded.add(o.id);
        refresh();
      });
      glyph(levels, 'M3 6h4m4 0h6M3 14h7m4 0h3M7 4h4v4H7zM10 12h4v4h-4z');
      const adjust = element('div', row, 'mxAdjust');
      adjust.id = 'mx-levels-' + o.id;
      levels.setAttribute('aria-controls', adjust.id);
      const gains = labels.map((band, j) => {
        const fader = slider(adjust, o.name, band + ' gain', 300, v => {
          const values = allGains(o);
          values[j] = v;
          setGains(o, values);
          change();
        });
        adjust.lastChild.classList.add('mxBand' + j);
        return fader;
      });
      button(adjust, 'mxReset', 'Reset gains', () => { setGains(o, unity); change(); });
      const notice = element('div', row, 'mxNotice');
      const info = element('span', notice);
      info.id = 'mx-note-' + o.id;
      row.setAttribute('aria-describedby', info.id);
      let route;
      const follow = button(notice, 'mxFollow', 'Follow bands', () => {
        if (conflicts.has(o.id) || !route?.follow) return;
        route.follow();
        change();
        if (follow.hidden) levels.focus({preventScroll:true});
      });
      follow.title = 'Reassign movements across selected bands with gain above zero';
      const revert = button(notice, 'mxRevert', 'Undo routing', () => {
        if (conflicts.has(o.id)) {
          Object.assign(o, copy(base));
          conflicts.delete(o.id);
        } else {
          for (const key of ['details','composition']) if (key in base) o[key] = copy(base[key]);
        }
        change();
        levels.focus({preventScroll:true});
      });
      function refresh() {
        const mask = audible(o), active = expanded.has(o.id);
        const touched = !!patch(base, o);
        const rerouted = !equal(o.details, base.details) || !equal(o.composition, base.composition);
        const conflict = conflicts.has(o.id);
        row.classList.toggle('mxChanged', touched);
        index.title = touched ? 'Unsaved changes' : '';
        updateBank(mask);
        light(o.brightness);
        adjust.hidden = !active;
        levels.setAttribute('aria-expanded', String(active));
        allGains(o).forEach((value, k) => gains[k](value));
        const live = anyAudible(o);
        mute.textContent = live ? 'Mute' : 'Unmute';
        mute.classList.toggle('mxOff', !live);
        mute.title = live ? 'Set all nine light response gains to zero' :
          priorGains.has(o.id) ? 'Restore previous gains in this tab' : 'Restore light response at 100% gain';
        route = routing(o, effect, mask, defaults);
        const notes = [];
        if (o.native) notes.push('WLED controls the lights. This mix and brightness apply only in direct mode.');
        if(o.strips?.length) notes.push('Sources and movement inputs affect strip 1. Gains and brightness affect all '+o.strips.length+' strips.');
        if (!mask && audible(o, independent(o))) notes.push('Studio mix muted. Layers with their own inputs can still light up.');
        else if (!mask && live) notes.push('Strip 1 has zero gain. Other strips can still respond.');
        else if (!mask) notes.push(o.protocol === 'govee' ? 'Response muted. The lamp can keep its last colour.' :
          'Response muted. Background light may remain.');
        else {
          const silent = o.react_bands & ~mask;
          if (silent) notes.push('Zero gain · ' + bands(silent) + '.');
          const detector = o.sound?.detector;
          if (!(mask & ~15) && ((detector === 'low' && !(mask & 3)) || (detector === 'high' && !(mask & 8)))) {
            notes.push('Beat detector has no input. Try Automatic in Sound & beats.');
          }
        }
        if (route) notes.push(route.text);
        if (o.brightness === 0) notes.push(o.protocol === 'govee' ? 'At zero the lamp keeps its last colour.' :
          'Brightness is zero.');
        else if (100 * o.brightness > o.device?.limit + 0.001) notes.push('Output ceiling · ' + o.device.limit + '%.');
        if (rerouted && !route) notes.push(o.composition?.layers?.length ? 'Layer sources changed.' : 'Movement inputs changed.');
        info.textContent = conflict ? 'The saved mix changed. Use the saved version for this output to continue.' : notes.join(' ');
        info.classList.toggle('mxProblem', conflict || !mask || !!route?.warn || !o.brightness);
        follow.hidden = conflict || !route?.follow;
        revert.hidden = !conflict && !rerouted;
        revert.textContent = conflict ? 'Use saved' : 'Undo routing';
        notice.hidden = !info.textContent;
      }
      refresh();
      return { row, refresh };
    }
    function paint() {
      buildPlans();
      rows.replaceChildren();
      views = draft.map(addRow);
      highlight();
      update();
    }
    function highlight() {
      for (const {row} of views) {
        row.querySelector('.mxIdentity').setAttribute('aria-current', String(row.dataset.output === selected));
      }
    }
    function sync(cfg, catalogue, detailDefaults, activeId) {
      if (!cfg?.outputs?.length) return;
      selected = activeId ?? document.getElementById('target')?.value;
      revision = cfg.revision;
      effects = new Map(catalogue.map(e => [e.id, e]));
      defaults = detailDefaults;
      if (equal(cfg.outputs, original)) {
        highlight();
        return;
      }
      resetMessage();
      // Rebase edits when other pages save. Guard against overwriting a concurrent
      // mix or applying a movement assignment to a different effect or address.
      const next = copy(cfg.outputs);
      draft = next.map((o, index) => {
        const i = original.findIndex(prev => prev.id === o.id);
        if (i === -1) return o;
        const old = original[i], changeset = patch(old, draft[i]);
        if (!changeset) return o;
        if (old.host !== o.host || old.effect !== o.effect || old.protocol !== o.protocol) conflicts.add(o.id);
        for (const key of editable) if (key in changeset && !equal(o[key], changeset[key])) {
          if (!equal(o[key], old[key])) conflicts.add(o.id);
          if ((key !== 'details' && key !== 'composition') || old.effect === o.effect) o[key] = changeset[key];
        }
        if (!patch(cfg.outputs[index], o)) conflicts.delete(o.id);
        return o;
      });
      for (const cache of [expanded, priorGains, conflicts]) {
        for (const id of cache.keys()) if (!next.some(o => o.id === id)) cache.delete(id);
      }
      original = copy(cfg.outputs);
      paint();
    }
    return {sync, discard, dirty};
  };
  window.spinMixer.sourceBank = sourceBank;
  window.spinMixer.bandNames = bands;
})();
