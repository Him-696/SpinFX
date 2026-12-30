/* The guide reads existing Studio frames. Opening it never starts a source,
 * changes a draft, contacts a companion app or starts an output. */
'use strict';
(() => {
  const root = document.getElementById('connections');
  if (!root) return;
  const paths = {
    group: 'M2 9v6h5l6 5V4L7 9H2zm14 0q3 3 0 6m3-9q6 6 0 12',
    bluetooth: 'M5 6l13 12-6 4V2l6 4L5 18',
    android: 'M7 2h10q2 0 2 2v16q0 2-2 2H7q-2 0-2-2V4q0-2 2-2zm3 17h4M9 5h6',
    air: 'M5 17H3V4h18v13h-2M6 21l6-8 6 8z',
    tab: 'M3 4h18v16H3zM3 9h18M6 6.5h.2M9 6.5h.2M7 14v2m3-4v6m4-5v4m3-3v2',
    pcm: 'M3 3h18v13H3zM8 21h8m-4-5v5M7 9h2l2-3 2 6 2-3h2',
    strip: 'M2 9h20v6H2zM7 9v6m5-6v6m5-6v6',
    native: 'M3 16V8m4-3v14m5-7v5m5-14v14m4-7v4',
    govee: 'M8 17q0-2-2-4a7 7 0 1 1 12 0q-2 2-2 4H8zm1 3h6m-5 2h4',
    hue: 'M2 5h8v8H2zM14 5h8v8h-8zM6 13v5h12v-5m-6 5v3',
    guide: 'M3 4h5a4 4 0 0 1 4 4v13a4 4 0 0 0-4-4H3zM21 4h-5a4 4 0 0 0-4 4v13a4 4 0 0 1 4-4h5z',
    link: 'M5 19 19 5M6 5h13v13',
    arrow: 'M5 12h14m-6-6 6 6-6 6',
    down: 'm5 9 7 7 7-7',
  };
  const icon = key => '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[key]+'"/></svg>';
  const sources = ['group','bluetooth','android','air','tab','pcm'];
  const lights = ['strip','native','govee','hue'];
  // All copy below is static. Project and device names are inserted only as text.
  const guides = {
    group: {
      name: 'Music Assistant', title: 'Play to the whole group', kind: 'Built in · Sendspin',
      steps: [
        'Under <b>Input routing</b>, switch on <b>Sendspin receiver</b>. Give the player a name you recognise. Save audio settings.',
        'In Music Assistant, open <b>Settings → Players</b>. Find the active player with that name and approve it if prompted. Put it in a sync group with compatible speakers.',
        'Select that group and play your own track. When the meters move, choose your lights in <b>Outputs</b> and press <b>Start output</b>.',
      ],
      tip: 'Sendspin carries audio over your network. A connected player can be silent. If you see two similar names, use the available one that matches the saved player below. Playing to a speaker on its own skips the group.',
      jump: 'sendspin', action: 'Show input routing',
      doc: 'Sendspin setup', url: 'https://www.music-assistant.io/player-support/sendspin/',
    },
    bluetooth: {
      name: 'Bluetooth', title: 'Pair a device with ToothSpin', kind: 'Home Assistant app · Bluetooth Classic',
      steps: [
        'On the Home Assistant host, use a Bluetooth adapter that supports audio. In <b>ToothSpin</b> below, switch on the receiver and choose <b>Pair a device</b>.',
        'Select the displayed receiver on your phone, tablet or PC. Confirm matching numbers, choose it for media audio and play a track.',
        'For lights alone, check the meters and start your output. For speakers too, choose your group in Music Assistant, then <b>Live sources → SpinFX Bluetooth</b>.',
      ],
      tip: 'Direct Bluetooth drives lights only. If you need speakers, include the main SpinFX player in their group. Approve the live source if asked. HDMI alone sends no sound to SpinFX. Some TVs hide Bluetooth receivers.',
      jump: 'btTitle', action: 'Show ToothSpin', doc: 'ToothSpin project', url: 'https://github.com/eknoes/toothspin',
    },
    android: {
      name: 'Android Wi-Fi', title: 'Send phone audio over Wi-Fi', kind: 'Android app + Music Assistant · Early access',
      steps: [
        'Make a Music Assistant group with your speakers and SpinFX. In <b>Settings → Music → Add a music source</b>, add <b>AriaCast Receiver</b>.',
        'Choose your group as the connected player. Connect the Android device to the same network and open the separate <b>AriaCast</b> app.',
        'In <b>Send</b>, choose audio from other apps, select the advertised group and approve capture. Play a local file you own.',
      ],
      tip: 'Some apps and Samsung devices block capture. Android may stop a background session. If the file plays but the meters stay flat, try Bluetooth. SpinFX can see the group feed but cannot identify the phone app.',
      jump: 'sendspin', action: 'Show input routing', doc: 'AriaCast Receiver', url: 'https://www.music-assistant.io/plugins/ariacast-receiver/',
    },
    air: {
      name: 'iPhone & Mac', title: 'Choose your group in AirPlay', kind: 'Music Assistant add-on · Early access',
      steps: [
        'Connect the Apple device to the same network. In Music Assistant, make a group with your speakers and the main SpinFX player.',
        'In <b>Settings → Music → Add a music source</b>, choose <b>AirPlay Receiver</b>. Select the group under <b>Connected players</b>.',
        'On your iPhone, iPad or Mac, open AirPlay and select the advertised group. Play your own audio, then check the meters here.',
      ],
      tip: 'Allow about five seconds for play, pause or resume. Selecting a different speaker leaves SpinFX out. The status below reflects the group feed and cannot confirm the Apple device.',
      jump: 'sendspin', action: 'Show input routing', doc: 'AirPlay Receiver', url: 'https://www.music-assistant.io/plugins/airplay-receiver/',
    },
    tab: {
      name: 'Browser tab', title: 'Keep audio on the computer', kind: 'Built in · Supported desktop browsers',
      steps: [
        'Open a second browser tab with audio you have permission to share. Leave that tab playing.',
        'Choose <b>Share tab audio</b> below. Select that tab and tick the option to include audio before you share.',
        'Check that the meters move, then start your light output. Select <b>Stop sharing</b> to return to your normal source.',
      ],
      tip: 'If the browser offers no audio option, try Studio directly on a desktop. A shared tab takes priority and sends frequency levels only. Keep Studio open. The browser may slow down background tabs.',
      jump: 'share', action: 'Show sharing controls',
      doc: 'Browser permissions', url: 'https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getDisplayMedia',
    },
    pcm: {
      name: 'PC audio', title: 'Send audio from a PC', kind: 'Built-in receiver · Separate sender required',
      steps: [
        'For a browser, try <b>Browser tab</b> first. For a Windows audio bridge, find the local IPv4 addresses of the PC and the computer running SpinFX.',
        'Enable <b>Local PCM</b> below. Enter the <b>PC’s address</b> as sender and save. This accepts raw, uncompressed sound from that computer.',
        'Set the PC sender’s destination to the <b>SpinFX host</b>, UDP port <b>4972</b>. Use 48 kHz mono, signed 16-bit little-endian audio. Check the meters with higher-priority inputs idle.',
      ],
      tip: 'Use only a trusted private network. This feed is unencrypted and has no shared clock. A system capture may include calls and alerts. The FFmpeg example in Connections.md sends one test file. No Windows sender is bundled.',
      jump: 'udp', action: 'Show local PCM', doc: 'FFmpeg UDP guide', url: 'https://ffmpeg.org/ffmpeg-protocols.html#udp',
    },
    strip: {
      name: 'WLED direct', title: 'Let SpinFX draw each LED', kind: 'Built in · Direct pixels over DDP',
      steps: [
        'Under <b>Outputs</b>, select your controller or add one. Choose <b>WLED · DDP</b>, find the device or enter its local address and press <b>Check</b>.',
        'Confirm the LED count, rows and colour channels. Save the output. Keep WLED’s power limits in place.',
        'Play your source, select a look in <b>Studio</b> and apply it. Start at low brightness, then choose <b>Start output</b>.',
      ],
      tip: 'Use one sender for this strip. If the preview moves but the strip stays dark, check WLED’s realtime settings. Sending means SpinFX has sent data. It cannot confirm the light received it.',
      jump: 'lights', action: 'Open Outputs', doc: 'WLED realtime settings', url: 'https://kno.wled.ge/features/settings/',
    },
    native: {
      name: 'WLED native', title: 'Let WLED draw its own effect', kind: 'Music Assistant plugin · Experimental',
      steps: [
        'In <b>Outputs → WLED native effects</b>, choose <b>Reserve for WLED</b> to stop direct output. Add <b>WLED Audio Sync</b> in Music Assistant under <b>Settings → Plugins</b>.',
        'In WLED, open <b>Config → Usermods → AudioReactive → Sync</b>. Choose <b>Receive</b> and match the plugin’s zone port. Pick a sound-reactive WLED effect.',
        'In Music Assistant, use the group button to join the WLED light player to a playing Sendspin group. Keep SpinFX direct output off for this strip.',
      ],
      tip: 'One sender per zone port. WLED runs the effect, so check the strip itself. To return to Creator designs, leave the audio sync zone and choose Release reservation in Outputs. Then start direct output.',
      jump: 'lights', action: 'Open Outputs', doc: 'WLED Audio Sync', url: 'https://www.music-assistant.io/plugins/wled-audio-sync/',
    },
    govee: {
      name: 'Govee LAN', title: 'Match one lamp to the strip', kind: 'Built in · Experimental whole-light colour',
      steps: [
        'Switch on a compatible RGB light. In Govee Home look for <b>LAN Control</b>, turn it on and choose a comfortable brightness.',
        'In <b>Outputs</b>, add an output, choose <b>Govee · LAN</b>, enter the lamp’s local IPv4 address and save.',
        'Choose a look in Studio. Play audio and start this output. Check the lamp itself. One colour covers the entire light.',
      ],
      tip: 'If LAN Control is missing, check model and firmware support. SpinFX sends up to five colours per second and gets no delivery receipt. Stop can leave the last colour on. Use Govee Home to turn it off.',
      jump: 'lights', action: 'Open Outputs', doc: 'Govee LAN guide', url: 'https://app-h5.govee.com/user-manual/wlan-guide',
    },
    hue: {
      name: 'Philips Hue', title: 'Add a Hue area to the music', kind: 'Music Assistant plugin · Experimental',
      steps: [
        'For a compatible Hue Bridge, set up an <b>Entertainment Area</b> in the Philips Hue app. Close any other Hue Sync session.',
        'In Music Assistant, open <b>Settings → Plugins</b> and add <b>Hue Lights Sync</b>. Choose your bridge and follow the physical link button prompt.',
        'Use the group button in Music Assistant to join the Hue area to a playing Sendspin group. Check the lamps in the room.',
      ],
      tip: 'This plugin runs its own effects alongside SpinFX. Creator layers cannot drive Hue lamps through this route. If the area is missing, reload the plugin after creating it.',
      jump: 'sendspin', action: 'Show input routing', doc: 'Hue Lights Sync', url: 'https://www.music-assistant.io/plugins/hue-entertainment/',
    },
  };

  root.innerHTML = `<details id="cxGuide">
    <summary>${icon('guide')}<span><b>Connection guide</b><small>Choose a source or light and check the signal</small></span>${icon('down')}</summary>
    <div class="cxWrap">
      <div class="cxRail">
        <div role="group" aria-label="Connection type" class="cxMode">
          <button type="button" data-cx-mode="in" aria-pressed="true">Audio in</button>
          <button type="button" data-cx-mode="out" aria-pressed="false">Lights</button>
        </div>
        <div id="cxChoices" role="group" aria-label="Connection guides"></div>
        <button type="button" id="cxApps">Other apps ${icon('arrow')}</button>
      </div>
      <div id="cxBody" aria-labelledby="cxTitle" role="region">
        <small id="cxKind"></small><h2 id="cxTitle"></h2>
        <ol id="cxSteps"></ol>
        <div class="cxCheck"><b id="cxHead"></b><span id="cxMessage"></span></div>
        <details id="cxTrouble"><summary>What should I check?</summary><p></p></details>
        <div id="cxActions">
          <button type="button" id="cxJump"></button>
          <button type="button" id="cxDiag">Diagnostics ${icon('arrow')}</button>
          <a id="cxDoc" target="_blank" rel="noopener noreferrer"></a>
        </div>
      </div>
    </div>
  </details>`;
  const $ = id => document.getElementById(id);
  let selected = 'group', mode = 'in', latest = null, stamp = -Infinity, expiry;
  const put = (id, text) => { if ($(id).textContent !== text) $(id).textContent = text; };
  const pressed = (query,key,value) => root.querySelectorAll(query).forEach(b => b.setAttribute('aria-pressed', String(b.dataset[key]===value)));
  const current = {in:'group', out:'strip'};
  function showGuide(key) {
    const entry = guides[key];
    selected = current[mode] = key;
    pressed('[data-cx]', 'cx', key);
    put('cxKind',entry.kind);
    put('cxTitle',entry.title);
    $('cxSteps').innerHTML = entry.steps.map(step => '<li>'+step+'</li>').join('');
    $('cxTrouble').open = false;
    $('cxTrouble').querySelector('p').textContent = entry.tip;
    $('cxJump').innerHTML = entry.action + icon('arrow');
    $('cxDoc').href = entry.url;
    $('cxDoc').innerHTML = entry.doc + icon('link');
    paint();
  }
  function chooseMode(m) {
    mode = m;
    pressed('[data-cx-mode]','cxMode',mode);
    $('cxChoices').innerHTML = (m === 'in' ? sources : lights).map(key =>
      '<button type="button" data-cx="'+key+'" aria-controls="cxBody">'+icon(key)+'<span>'+guides[key].name+'</span></button>').join('');
    showGuide(current[m]);
  }
  function jump(to) {
    if (to === 'lights' || to === 'signal') {
      const nav = document.querySelector('#nav button[data-page="'+to+'"]');
      nav.click();
      const native = $('nativeMode');
      if (to==='lights' && selected==='native' && native && !native.hidden) {
        native.open = true;
        const summary = native.querySelector('summary');
        summary?.focus({preventScroll:true});
        native.scrollIntoView({block:'center',behavior:'instant'});
      } else nav.focus({preventScroll:true});
      return;
    }
    const target = to === 'apps' ? document.querySelector('#routes summary') : $(to);
    if (!target) return;
    if (!target.matches('button,summary,input')) target.tabIndex = -1;
    target.focus({preventScroll:true});
    target.scrollIntoView({block:'center',behavior:'instant'});
  }

  const inputNames = {sendspin:'Sendspin',toothspin:'the lights-only player',bluetooth:'direct Bluetooth',tab:'the browser tab',microphone:'the room microphone',udp:'local PCM'};
  function check() {
    if (!latest || performance.now()-stamp>4000) return ['Waiting for Studio','Open the guide with SpinFX connected for a live check.'];
    const {audio:a, settings, out, tx, ingress, bt, changed} = latest;
    if (changed) return ['Project changed','Refresh Studio before comparing the saved setup.'];
    if (selected === 'hue') return ['Check Music Assistant','Use its group button to find the Hue light player. SpinFX cannot read Hue pairing or playback.'];
    if (selected === 'native') {
      if (out?.protocol !== 'wled') return ['Select a WLED output','Choose a saved WLED strip to see its reservation.'];
      if (out.native) return ['Reserved for WLED',out.name+' is protected from SpinFX output. Check the plugin and effect in Music Assistant and WLED.'];
      if (!out.host) return ['Address needed','Save the WLED address before reserving this controller.'];
      if (out.enabled) return ['SpinFX output is on','Reserve '+out.name+' before switching this controller to a native effect.'];
      return ['Output stopped','Reserve this controller to keep SpinFX off while WLED draws. SpinFX cannot see other senders.'];
    }
    if (selected === 'govee' || selected === 'strip') {
      const type = selected==='govee'?'govee':'wled';
      if (!out || out.protocol!==type) return ['Select a '+(type==='govee'?'Govee':'WLED')+' output','Choose the correct controller in the output selector to see its saved status.'];
      if (!out.host) return ['Address needed',out.name+' has no saved address. Open Outputs to add it.'];
      if (out.native) return ['Reserved for WLED','Leave the WLED audio sync zone and release the reservation in Outputs before starting SpinFX.'];
      if (!out.enabled) return ['Output stopped',out.name+' is saved. Select Start output when ready.'];
      if (!tx || tx.error) return ['Check Diagnostics','No current sending status for '+out.name+'.'];
      return [tx.send_state || 'Waiting for data',out.name+' · '+(type==='govee'?'Whole-light colour':'DDP')+' · Check the light itself for confirmation.'];
    }
    if (selected === 'bluetooth') {
      if (!ingress) return ['Home Assistant required','Open the Home Assistant version of SpinFX to use its Bluetooth adapter.'];
      if (!bt) return ['Checking ToothSpin','See the Bluetooth receiver panel below for its latest status.'];
      if (bt.error || bt.audio?.error || bt.pairing?.error) return ['Check ToothSpin','See the receiver panel below for the issue.'];
      if (!bt.enabled) return ['Bluetooth off','Switch on the receiver when ready to pair.'];
      if (!bt.audio?.ready) return ['Receiver starting','Check the receiver panel if this takes more than a few seconds.'];
      if (bt.audio.signal && bt.audio.requested) return ['Bluetooth to Music Assistant','Select the group with your SpinFX player to bring the sound back to the lights.'];
      if (a.source==='bluetooth') return ['Receiving audio','Direct Bluetooth is driving the analyser.'];
      if (a.source==='toothspin') return ['Lights-only player active','Check your Bluetooth media output. The silent player can also receive other Music Assistant sources.'];
      if (bt.audio.signal) return ['Bluetooth signal present','Another input may have priority. Check Live input above.'];
      return ['Receiver ready','Select the receiver shown below as your device’s media output and start a track.'];
    }
    if (selected==='tab') return a.source==='tab' ? ['Receiving levels','The shared tab is driving the analyser.'] : ['No shared tab signal','Use Share tab audio below on a supported computer.'];
    if (selected==='pcm') {
      if (!settings.udp) return ['Local PCM off','Enable it and save the sender address before testing.'];
      if (!a.udp_listening) return ['Receiver unavailable','Check Audio or Diagnostics for an input error.'];
      return a.source==='udp' ? ['Receiving local PCM','The PC feed is driving the analyser.'] : ['Listening on port 4972','Waiting for the saved sender. Check whether another input is active.'];
    }
    if (!settings.sendspin) return ['Sendspin off','Enable the main receiver and save your audio settings.'];
    if (!a.connected) return ['Waiting for Music Assistant','Check the saved server and approve the player if prompted.'];
    if (!a.synced) return ['Matching clocks','Wait for Sendspin to synchronise before measuring timing.'];
    const signal = a.source==='sendspin' ? 'Receiving Sendspin audio' : 'Connected to Sendspin';
    const route = a.source!=='sendspin' && inputNames[a.source] ? 'The analyser is using '+inputNames[a.source]+'.' :
      'Player · '+settings.name+(a.group_name && a.group_name !== settings.name ? '   /   Group · '+a.group_name : '  /  Check group membership in Music Assistant.');
    return [signal,route];
  }
  function paint() {
    if (!$('cxGuide').open || $('audio').hidden) return;
    const [label,message] = check();
    put('cxHead',label);
    put('cxMessage',message);
  }
  root.addEventListener('click', event => {
    const button=event.target.closest('button');
    if (!button) return;
    if (button.dataset.cxMode) chooseMode(button.dataset.cxMode);
    if (button.dataset.cx) showGuide(button.dataset.cx);
    if (button.id==='cxJump') jump(guides[selected].jump);
    if (button.id==='cxApps') jump('apps');
    if (button.id==='cxDiag') jump('signal');
  });
  $('cxGuide').addEventListener('toggle',()=>{
    clearInterval(expiry);
    if ($('cxGuide').open) {
      paint();
      expiry=setInterval(paint,1000);
    }
  });
  chooseMode('in');
  window.spinConnections = {
    update(frame, config, id, radio, ingress) {
      const now=performance.now();
      if (now-stamp<200) return;
      stamp=now;
      latest = {audio:frame.audio, settings:config.audio, out:config.outputs.find(o=>o.id===id),
        tx:frame.outputs.find(o=>o.id===id), bt:radio, ingress, changed:frame.revision!==config.revision};
      paint();
    },
  };
})();
