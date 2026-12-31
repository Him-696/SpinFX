/* Local, keyboard-accessible shortcuts. Moving around a project must never
 * change the draft, start a show or put a fragment into the HA ingress URL. */
(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const icons = {
    live: 'M5 3v6m0 4v8M12 3v11m0 4v3M19 3v3m0 4v11M3 9h4v4H3zM10 14h4v4h-4zM17 6h4v4h-4z',
    connectors: 'M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l2-2',
    signal: 'M2 12h5l3-8 4 16 3-8h5',
    view: 'M3 4h18v13H3zM8 21h8M12 17v3',
    show: 'M6 4v16l14-8z',
    device: 'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M2 9h3m-3 6h3M19 9h3m-3 6h3M9 19v3m6-3v3',
    grid: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
    strip: 'M3 6h18v12H3zM7 11v2m5-2v2m5-2v2',
    time: 'M3 12a9 9 0 1 1 18 0 9 9 0 1 1-18 0M12 7v5l4 2',
    track: 'M9 18V5l11-2v13M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0M20 16a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
    audio: 'M3 9v6m4-9v12m5-16v20m5-16v12m4-9v6'
  };
  // The original navigation used the same waveform for Live and Audio.
  for (const name of ['live', 'connectors']) {
    document.querySelector('#nav [data-page="'+name+'"] svg path')?.setAttribute('d', icons[name]);
  }

  const places = new Map();
  function jump(key) {
    const el = places.get(key);
    if (!el || !el.getClientRects().length) return;
    el.focus({preventScroll:true});
    el.scrollIntoView({block:'start',behavior:'instant'});
  }
  function index(id, title, entries) {
    const parent = byId(id);
    if (!parent) return;
    const row = document.createElement('div');
    row.className = 'sectionJumps';
    row.setAttribute('role','navigation');
    row.setAttribute('aria-label', title + ' sections');
    for (const [key, label, icon, target, hint] of entries) {
      if (!target) continue;
      if (!target.id) target.id = 'jump-' + key;
      places.set(key, target);
      target.classList.add('sectionDestination');
      target.tabIndex = -1;
      if (!target.hasAttribute('aria-label') && !target.hasAttribute('aria-labelledby')) {
        target.setAttribute('aria-label', hint);
        if (target.tagName === 'DIV') target.setAttribute('role', 'group');
      }
      const b = document.createElement('button');
      b.type = 'button';
      b.dataset.jump = key;
      b.setAttribute('aria-controls', target.id);
      b.setAttribute('aria-label', label + ' · Jump to ' + hint);
      b.title = 'Jump to ' + hint;
      b.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[icon]+'"/></svg>';
      b.append(label);
      b.addEventListener('click', () => jump(key));
      row.append(b);
      // Some controls, such as WLED latency, disappear for other protocols.
      const reflect = () => { if (b.hidden !== target.hidden) b.hidden = target.hidden; };
      reflect();
      new MutationObserver(reflect).observe(target,{attributes:true,attributeFilter:['hidden']});
    }
    parent.firstElementChild.after(row);
  }
  index('live','Live mixer',[
    ['signals','Signals','audio',byId('musicMeters')?.closest('article'),'music signals'],
    ['preview','Preview','view',byId('liveStrip')?.closest('article'),'live preview'],
    ['booth','Mixer','live',byId('booth'),'crossfade, DJ and playlist'],
    ['sets','Shows','show',byId('lvRules'),'show controls and saved sets']
  ]);
  index('lights','Outputs',[
    ['mixer','Mixer','live',byId('roomMixer'),'output mixer'],
    ['controller','Controller','device',byId('deviceEditor'),'controller settings'],
    ['layout','Layout','grid',byId('formatTitle')?.closest('.sheet'),'layout and channels'],
    ['strips','Strips','strip',byId('stripPanel'),'strip effects']
  ]);
  index('signal','Diagnostics',[
    ['latency','Latency','signal',byId('linkPanel'),'controller latency'],
    ['streams','Tracks','track',byId('streamPanel'),'stream changes'],
    ['receive','Audio','audio',byId('receive')?.closest('.sheet'),'input details'],
    ['send','Timing','time',byId('send')?.closest('.sheet'),'output timing']
  ]);
  window.spinWorkspace = jump;
})();
