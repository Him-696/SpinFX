/* Local notes. Never pass draft text, live state or a referring URL to GitHub. */
(() => {
  'use strict';
  const by = id => document.getElementById('feedback' + id);
  const dialog = by(''), note = by('Note'), include = by('Include');
  const status = by('Status'), copy = by('Copy'), manual = by('Manual');
  const version = document.querySelector('.brand small').textContent.trim();
  const topics = [
    {file:'01-bug.yml', name:'Report a bug', timing:true,
      label:'What went wrong?', prompt:'What were you doing, what did you expect and what happened instead?'},
    {file:'02-effect.yml', name:'Request an effect',
      label:'How should the light move?', prompt:'Describe the strip or matrix, where the light starts and what kick, bass, mids or treble should do.'},
    {file:'03-feature.yml', name:'Suggest a feature',
      label:'What would make SpinFX easier to use?', prompt:'Tell us about your setup and the task you want to do. How would you like it to work?'},
    {file:'04-feedback.yml', name:'Beta feedback', timing:true,
      label:'How did it feel to use SpinFX?', prompt:'What worked well, what was confusing and what would you change first?'},
    {file:'05-support.yml', name:'Get help', timing:true,
      label:'Where are you stuck?', prompt:'What are you trying to set up? Tell us which step you reached and what you have already tried.'},
  ];
  const drafts = new Map();
  let selected = topics[3], capture, summary = '', edit = 0;
  window.spinFeedback = fn => { capture = fn; };

  // Construct a new report only from explicit numeric fields and known categories.
  // Never redact a full report after the fact. It can include names, IPs and errors.
  function format(data) {
    const a = data.audio || {}, t = data.output || {};
    const sources = new Map([
      ['idle','Waiting for sound'], ['sendspin','Sendspin'], ['tab','Browser tab'],
      ['microphone','Microphone'], ['udp','PCM'], ['bluetooth','Bluetooth'],
      ['toothspin','ToothSpin lights only'],
    ]);
    const rows = ['Input · ' + (sources.get(a.source) || 'Unavailable')];
    const metric = (name, value, unit = '') => {
      if (Number.isFinite(value) && value >= 0) rows.push(name + ' · ' + value + unit);
    };
    if (a.source === 'sendspin' || a.source === 'toothspin') {
      const rx = a.source === 'toothspin' ? a.toothspin || {} : a;
      metric('Audio blocks',rx.blocks);
      metric('Dropped blocks',rx.drops);
      metric('Late blocks',rx.late_drops);
      metric('Queue drops',rx.queue_drops);
      metric('Peak playout lateness',rx.peak_playout_late_ms,' ms');
      metric('Decode errors',rx.decode_errors);
      metric('Disconnects',rx.disconnects);
      metric('Start to decode',rx.stream_timing?.start_decode_ms,' ms');
      metric('After a gap',rx.stream_timing?.resume_ms,' ms');
    }
    const states = ['Stopped','Released after silence','Waiting for audio','Holding colour',
      'Send overdue','Sending black','Sending colour'];
    if (t.protocol === 'govee') {
      rows.push('Output · Govee LAN');
      metric('Commands',t.frames_per_second,' /s');
    } else if (t.protocol === 'wled') {
      rows.push('Output · WLED');
      metric('Target',t.target_fps,' fps');
      metric('Sending',t.frames_per_second,' fps');
      metric('Longest recent gap',t.max_gap_ms,' ms');
      metric('Gaps ≥ 100 ms',t.stalls);
      metric('Last long gap',t.last_stall_ms,' ms');
      metric('Before drawing',t.last_stall_parts?.before_ms,' ms');
      metric('Drawing the frame',t.last_stall_parts?.render_ms,' ms');
      metric('Handing off to UDP',t.last_stall_parts?.dispatch_ms,' ms');
      metric('Errors during gap',t.last_stall_parts?.errors);
      metric('Red frames',t.red_frames);
      metric('Repeated frames',t.repeats);
      const l = t.latency || {};
      if (['warning','normal','measuring','confirming','unknown','off','warming','stopped','idle'].includes(l.state)) {
        rows.push('Controller check · ' + l.state);
      }
      if (l.replies > 0) metric('Ping median',l.median_ms,' ms');
      if (l.replies >= 16) metric('Ping 95th percentile',l.p95_ms,' ms');
    }
    if (states.includes(t.send_state)) rows.push('State · ' + t.send_state);
    metric('Silence hold',t.hold_ms,' ms');
    metric('Releases',t.releases);
    metric('Output errors',t.send_errors);
    return rows.join('\n');
  }

  function changed() {
    ++edit;
    by('Fallback').value = '';
    manual.hidden = true;
    status.textContent = '';
    copy.disabled = !(note.value.trim() || summary);
    copy.textContent = !note.value.trim() && summary ? 'Copy summary' : 'Copy notes';
    by('Clear').disabled = !note.value && !summary;
  }
  function resetSnapshot() {
    summary = '';
    include.checked = false;
    by('Data').textContent = '';
    by('Snapshot').hidden = true;
    changed();
  }
  function choose(topic) {
    selected = topic;
    for (const item of topics) item.button.setAttribute('aria-pressed', String(item === topic));
    by('Prompt').textContent = topic.label;
    note.placeholder = topic.prompt;
    note.value = drafts.get(topic) || '';
    by('Timing').hidden = !topic.timing;
    by('Link').href = 'https://github.com/Him-696/SpinFX/issues/new?template=' + topic.file;
    resetSnapshot();
  }
  for (const topic of topics) {
    const button = topic.button = document.createElement('button');
    button.type = 'button';
    button.textContent = topic.name;
    button.onclick = () => { if (selected !== topic) choose(topic); };
    by('Topics').append(button);
  }
  function open(topic) {
    choose(topic);
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  by('Open').onclick = () => open(selected);
  by('Bug').onclick = () => open(topics[0]);
  by('Close').onclick = () => dialog.close();
  dialog.onclose = () => {
    note.value = '';
    resetSnapshot();
  };
  // Leave the browser's native dialog Escape and focus handling intact.
  dialog.addEventListener('keydown', e => e.stopPropagation());
  note.oninput = () => { drafts.set(selected,note.value); changed(); };
  by('Clear').onclick = () => {
    drafts.delete(selected);
    note.value = '';
    resetSnapshot();
    note.focus();
  };
  function takeReading() {
    const reading = capture?.();
    if (!reading) {
      resetSnapshot();
      include.focus();
      status.textContent = 'Waiting for fresh diagnostics. Try again once the engine is online.';
      return;
    }
    summary = format(reading);
    by('Data').textContent = summary;
    by('Snapshot').hidden = false;
    changed();
  }
  include.onchange = () => include.checked ? takeReading() : resetSnapshot();
  by('Refresh').onclick = takeReading;
  copy.onclick = async () => {
    const header = /^\d+\.\d+\.\d+(?:-beta\.\d+)?$/.test(version) ? 'SpinFX ' + version : 'SpinFX';
    const value = [note.value.trim(), header, summary].filter(Boolean).join('\n\n');
    const request = ++edit;
    try {
      await navigator.clipboard.writeText(value);
      if (request !== edit) return;
      manual.hidden = true;
      status.textContent = 'Copied. Paste into Your notes on GitHub, then review before posting.';
    } catch {
      if (request !== edit) return;
      manual.hidden = false;
      by('Fallback').value = value;
      by('Fallback').focus();
      by('Fallback').select();
      status.textContent = 'Automatic copying is unavailable. The draft is selected above.';
    }
  };
})();
