/* The guide reads existing Studio frames. Opening it never starts a source,
 * changes a draft, contacts a companion app or starts an output. */
'use strict';
(() => {
  const root = document.getElementById('connections');
  if (!root) return;
  const paths = {
    spotify: 'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M6 9q6-2 12 1m-11 3q5-2 10 .7m-9 3q4-1.5 8 .5',
    tidal: 'M1 8l3.5-3.5L8 8l-3.5 3.5zM8.5 8 12 4.5 15.5 8 12 11.5zM16 8l3.5-3.5L23 8l-3.5 3.5zM8.5 15.5 12 12l3.5 3.5L12 19z',
    youtube: 'M5 5h14q3 0 3 3v8q0 3-3 3H5q-3 0-3-3V8q0-3 3-3zM10 9l5 3-5 3z',
    sonos: 'M8 3h8q3 0 3 3v12q0 3-3 3H8q-3 0-3-3V6q0-3 3-3zM9 8v8m3-10v12m3-10v8',
    shield: 'M2 4h20v14H2zM8 21h8M10 8l5 3-5 3z',
    phone: 'M5 5q0-3 3-3h8q3 0 3 3v14q0 3-3 3H8q-3 0-3-3zM10 18h4M8 9q4-4 8 0m-6 2q2-2 4 0m-2 2h.1',
    computer: 'M4 5h16v11H4zM4 16l-2 3h20l-2-3M11 16h2',
    mic: 'M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v4m-4 0h8',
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
  const sections = {
    in: [
      ['Apps & speakers', ['spotify', 'tidal', 'youtube', 'sonos']],
      ['Devices', ['phone', 'computer', 'shield', 'mic']],
      ['Audio inputs', ['group', 'bluetooth', 'android', 'air', 'tab', 'pcm']],
    ],
    out: [['Lights', ['strip', 'native', 'govee', 'hue']]],
  };
  // All copy below is static. Project and device names are inserted only as text.
  const guides = {
    spotify: {
      name: 'Spotify', title: 'Spotify playback', kind: 'Music Assistant · Speakers only',
      steps: [
        'SpinFX has no Spotify sign-in. Manage your library and Spotify Connect speaker playback separately in <b>Music Assistant</b>.',
        'Choose a speaker-only destination for Spotify playback. Signing in does not grant permission to sync recordings to lights.',
        'To test your lights, play music you have permission to visualise through a separate group that includes the SpinFX player.',
      ],
      tip: 'SpinFX cannot check a Spotify account or identify what a speaker is playing. Never enter a Spotify password or token in SpinFX.',
      jump: 'sendspin', action: 'Check player name',
    },
    tidal: {
      name: 'TIDAL', title: 'Play TIDAL through your group', kind: 'Music Assistant · TIDAL subscription',
      steps: [
        'Set up the <b>TIDAL</b> provider in Music Assistant. Keep sign-in details there.',
        'For music you have permission to visualise, choose a group containing your speakers and the SpinFX player.',
        'Start playback in Music Assistant and check the input meters. A phone can also send permitted audio to <b>ToothSpin</b> over Bluetooth.',
      ],
      tip: 'If you select a speaker directly in TIDAL Connect, the stream can bypass the group. Check the playback destination first.',
      jump: 'sendspin', action: 'Open Sendspin', doc: 'TIDAL provider', url: 'https://www.music-assistant.io/music-providers/tidal/',
      inputs: ['sendspin','toothspin','bluetooth'],
    },
    youtube: {
      name: 'YouTube', title: 'YouTube & YouTube Music', kind: 'Desktop tab or Music Assistant',
      steps: [
        'For a video you have permission to share, open it in another tab on a supported desktop browser.',
        'Select <b>Audio → Share tab audio</b>. Choose the video tab and include audio. SpinFX receives only frequency levels.',
        'For <b>YouTube Music Premium</b>, select your SpinFX group in Music Assistant if its YouTube Music provider is available.',
      ],
      tip: 'Provider support varies. Keep Google credentials out of SpinFX. Bluetooth and grouped speakers can make the sound lag behind video.',
      jump: 'share', action: 'Open browser audio', doc: 'YouTube Music provider', url: 'https://www.music-assistant.io/music-providers/youtube-music/',
      inputs: ['tab','sendspin'],
    },
    sonos: {
      name: 'Sonos', title: 'Connect a Sonos speaker', kind: 'Music Assistant · Model dependent',
      steps: [
        'Check whether Music Assistant offers a <b>Sendspin</b> or <b>AirPlay</b> bridge for your Sonos player.',
        'Group that bridged output with the SpinFX player. Select the group for playback and check the timing on your speaker.',
        'For a TV input or native Sonos playback, a room microphone near the speaker can follow the sound when other inputs are idle.',
      ],
      tip: 'A group created in the Sonos app does not forward audio to SpinFX. The available bridges depend on the speaker model and Music Assistant version.',
      jump: 'sendspin', action: 'Open Sendspin', doc: 'Sonos support', url: 'https://www.music-assistant.io/player-support/sonos/',
      inputs: ['sendspin','microphone'],
    },
    phone: {
      name: 'Phone', title: 'Phone or tablet', kind: 'ToothSpin · Bluetooth',
      steps: [
        'In the Home Assistant version of SpinFX, switch on <b>ToothSpin</b> and select <b>Pair a device</b>.',
        'Choose the displayed name in Bluetooth settings, confirm the matching numbers and select the receiver for media audio.',
        'For speakers, play through your Music Assistant group. For headphones and lights together, use dual Bluetooth output if available and route ToothSpin to the silent player.',
      ],
      tip: 'Direct Bluetooth drives the lights only. Timing may differ between Bluetooth outputs. See Android Wi-Fi or AirPlay above for wireless group playback.',
      jump: 'btTitle', action: 'Open ToothSpin', doc: 'ToothSpin project', url: 'https://github.com/eknoes/toothspin',
      inputs: ['bluetooth','toothspin','sendspin'],
    },
    computer: {
      name: 'PC / Mac', title: 'PC or Mac', kind: 'Browser, Bluetooth or local sender',
      steps: [
        'To keep sound on the computer, open a supported browser tab and choose <b>Audio → Share tab audio</b>.',
        'For group playback, choose your Music Assistant group. Alternatively select the <b>ToothSpin</b> receiver as a Bluetooth speaker.',
        'To mirror other permitted audio, use a separate sender and follow the <b>Local PCM</b> guide.',
      ],
      tip: 'A shared tab takes priority until sharing ends. Check which source is active before changing the settings for another input.',
      jump: 'share', action: 'Open browser audio', doc: 'Browser permissions', url: 'https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getDisplayMedia',
      inputs: ['tab','udp','bluetooth','toothspin','sendspin'],
    },
    shield: {
      name: 'Shield', title: 'NVIDIA Shield & Android TV', kind: 'Sendspin or Bluetooth',
      steps: [
        'For music, group a <b>Sendspin</b> player on your Shield with the SpinFX player in Music Assistant.',
        'For a local TV app, open <b>ToothSpin</b> and choose <b>Pair a device</b>. Select the receiver on the Shield if it appears.',
        'Confirm the media output, start playback and check the meters. HDMI playback alone sends no audio to SpinFX.',
      ],
      tip: 'Some TVs hide Bluetooth receivers. Bluetooth or multi-room buffering can delay sound behind video. Try a room microphone for a speaker playing independently.',
      jump: 'btTitle', action: 'Open ToothSpin', doc: 'Sendspin setup', url: 'https://www.music-assistant.io/player-support/sendspin/',
      inputs: ['sendspin','bluetooth','toothspin','microphone'],
    },
    mic: {
      name: 'Mic', title: 'Room microphone', kind: 'Local input · Lowest priority',
      steps: [
        'Place the microphone connected to the SpinFX host within earshot of your speakers.',
        'Choose <b>Audio → Allow room microphone</b> and save the audio settings. Sounds in the room, including conversations, can now affect your lights.',
        'Stop other input streams and play sound through the speakers. Check the meters in Audio.',
      ],
      tip: 'SpinFX analyses the sound without recording it. Clear the microphone setting and save when you no longer want to use it.',
      jump: 'mic', action: 'Show microphone setting',
    },
    group: {
      name: 'Music Assistant', title: 'Play to the whole group', kind: 'Built in · Sendspin',
      steps: [
        'Under <b>Audio → Sendspin</b>, switch on <b>Sendspin receiver</b>. Give the player a name you recognise. Save audio settings.',
        'In Music Assistant, open <b>Settings → Players</b>. Find the active player with that name and approve it if prompted. Put it in a sync group with compatible speakers.',
        'Select that group and play your own track. When the meters move, choose your lights in <b>Outputs</b> and press <b>Start output</b>.',
      ],
      tip: 'Sendspin carries audio over your network. A connected player can be silent. If you see two similar names, use the available one that matches the saved player in Audio. Playing to a speaker on its own skips the group.',
      jump: 'sendspin', action: 'Open Sendspin',
      doc: 'Sendspin setup', url: 'https://www.music-assistant.io/player-support/sendspin/',
    },
    bluetooth: {
      name: 'Bluetooth', title: 'Pair a device with ToothSpin', kind: 'Home Assistant app · Bluetooth Classic',
      steps: [
        'On the Home Assistant host, use a Bluetooth adapter that supports audio. In <b>Audio → ToothSpin</b>, switch on the receiver and choose <b>Pair a device</b>.',
        'Select the displayed receiver on your phone, tablet or PC. Confirm matching numbers, choose it for media audio and play a track.',
        'For lights alone, check the meters and start your output. For speakers too, choose your group in Music Assistant, then <b>Live sources → SpinFX Bluetooth</b>.',
      ],
      tip: 'Direct Bluetooth drives lights only. If you need speakers, include the main SpinFX player in their group. Approve the live source if asked. HDMI alone sends no sound to SpinFX. Some TVs hide Bluetooth receivers.',
      jump: 'btTitle', action: 'Open ToothSpin', doc: 'ToothSpin project', url: 'https://github.com/eknoes/toothspin',
    },
    android: {
      name: 'Android Wi-Fi', title: 'Send phone audio over Wi-Fi', kind: 'Android app + Music Assistant · Early access',
      steps: [
        'Make a Music Assistant group with your speakers and SpinFX. In <b>Settings → Music → Add a music source</b>, add <b>AriaCast Receiver</b>.',
        'Choose your group as the connected player. Connect the Android device to the same network and open the separate <b>AriaCast</b> app.',
        'In <b>Send</b>, choose audio from other apps, select the advertised group and approve capture. Play a local file you own.',
      ],
      tip: 'Some apps and Samsung devices block capture. Android may stop a background session. If the file plays but the meters stay flat, try Bluetooth. SpinFX can see the group feed but cannot identify the phone app.',
      jump: 'sendspin', action: 'Open Sendspin', doc: 'AriaCast Receiver', url: 'https://www.music-assistant.io/plugins/ariacast-receiver/',
    },
    air: {
      name: 'AirPlay', title: 'Choose your group in AirPlay', kind: 'Music Assistant add-on · Early access',
      steps: [
        'Connect the Apple device to the same network. In Music Assistant, make a group with your speakers and the main SpinFX player.',
        'In <b>Settings → Music → Add a music source</b>, choose <b>AirPlay Receiver</b>. Select the group under <b>Connected players</b>.',
        'On your iPhone, iPad or Mac, open AirPlay and select the advertised group. Play your own audio, then check the meters here.',
      ],
      tip: 'Allow about five seconds for play, pause or resume. Selecting a different speaker leaves SpinFX out. The status below reflects the group feed and cannot confirm the Apple device.',
      jump: 'sendspin', action: 'Open Sendspin', doc: 'AirPlay Receiver', url: 'https://www.music-assistant.io/plugins/airplay-receiver/',
    },
    tab: {
      name: 'Browser tab', title: 'Keep audio on the computer', kind: 'Built in · Supported desktop browsers',
      steps: [
        'Open a second browser tab with audio you have permission to share. Leave that tab playing.',
        'Choose <b>Audio → Share tab audio</b>. Select that tab and tick the option to include audio before you share.',
        'Check that the meters move, then start your light output. Select <b>Stop sharing</b> to return to your normal source.',
      ],
      tip: 'If the browser offers no audio option, try Studio directly on a desktop. A shared tab takes priority and sends frequency levels only. Keep Studio open. The browser may slow down background tabs.',
      jump: 'share', action: 'Open browser audio',
      doc: 'Browser permissions', url: 'https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getDisplayMedia',
    },
    pcm: {
      name: 'Local PCM', title: 'Send audio from a PC', kind: 'Built-in receiver · Separate sender required',
      steps: [
        'For a browser, try <b>Browser tab</b> first. For a Windows audio bridge, find the local IPv4 addresses of the PC and the computer running SpinFX.',
        'Enable <b>Local PCM</b> in Audio. Enter the <b>PC’s address</b> as sender and save. This accepts raw, uncompressed sound from that computer.',
        'Set the PC sender’s destination to the <b>SpinFX host</b>, UDP port <b>4972</b>. Send 48 kHz mono, signed 16-bit little-endian PCM, for example 960 bytes every 10 ms. Check the meters with higher-priority inputs idle.',
      ],
      tip: 'Use only a trusted private network. This feed is unencrypted and has no shared clock. A system capture may include calls and alerts. No Windows sender is bundled.',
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
      name: 'WLED native', title: 'Let WLED draw its own effect', kind: 'SpinFX audio bridge · Experimental',
      steps: [
        'In <b>Outputs</b>, save the controller address. Under <b>WLED native effects</b>, choose <b>Reserve for WLED</b> to stop direct frames.',
        'In a compatible WLED build, set <b>AudioReactive → Sync</b> to <b>Receive</b> on port <b>11988</b>. Pick a native audio effect and start at low brightness.',
        'Stop any other Audio Sync sender to this controller. Play audio into SpinFX and choose <b>Start audio bridge</b> in Outputs. Check the strip itself. WLED controls brightness and colour.',
      ],
      tip: 'Use only one sender. To use the Music Assistant plugin instead, stop the SpinFX bridge, match the zone port and join the WLED light player to a playing Sendspin group. For direct SpinFX effects, stop the sender, release the reservation in Outputs and start direct output.',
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
        'Add <b>Hue Lights Sync</b> in Music Assistant under <b>Settings → Plugins</b>. Select the bridge, press its link button and continue within 30 seconds.',
        'Use the group button in Music Assistant to join the Hue area to a playing Sendspin group. Check the lamps in the room.',
      ],
      tip: 'One area per bridge can stream at a time. This plugin runs its own effects alongside SpinFX. Creator layers cannot drive Hue lamps through this route. If the area is missing, reload the plugin after creating it.',
      jump: 'sendspin', action: 'Open Sendspin', doc: 'Hue Lights Sync', url: 'https://www.music-assistant.io/plugins/hue-entertainment/',
    },
  };

  // Each route describes one example path, never an inferred source.
  const routes = {
    spotify:['Spotify','Music Assistant','Speakers only'],
    tidal:['TIDAL','Music Assistant','Sendspin group'],
    youtube:['YouTube','Shared tab','SpinFX'],
    sonos:['Sendspin group','Compatible bridge','Sonos'],
    phone:['Phone','ToothSpin','SpinFX'],
    computer:['Computer','Shared tab','SpinFX'],
    shield:['Shield','ToothSpin','SpinFX'],
    mic:['Room sound','Host mic','SpinFX'],
    group:['Music Assistant','Sendspin group','SpinFX + speakers'],
    bluetooth:['Bluetooth device','ToothSpin','SpinFX'],
    android:['AriaCast','Music Assistant','Sendspin group'],
    air:['AirPlay','Music Assistant','Sendspin group'],
    tab:['Browser tab','Audio levels','SpinFX'],
    pcm:['Computer','UDP 4972','SpinFX'],
    strip:['SpinFX','DDP','WLED pixels'],
    native:['SpinFX','Audio Sync','WLED effect'],
    govee:['SpinFX','LAN','One colour'],
    hue:['Music Assistant','Hue Bridge','Hue area'],
  };
  const alternatives = {
    phone: ['android','air'], computer: ['pcm','bluetooth'], shield: ['group','mic'],
    youtube: ['tab'], sonos:['mic'], bluetooth:['group'], air:['bluetooth'], android:['bluetooth'],
    tidal:['bluetooth'], native:['strip'], strip:['native'],
  };
  root.innerHTML = `<details id="cxGuide" open>
    <summary>${icon('guide')}<span><b>Connection guide</b><small>Choose a route for steps and a live check</small></span>${icon('down')}</summary>
    <div class="cxWrap">
      <div class="cxRail">
        <div role="group" aria-label="Connection type" class="cxMode">
          <button type="button" data-cx-mode="in" aria-pressed="true">Audio in</button>
          <button type="button" data-cx-mode="out" aria-pressed="false">Lights</button>
        </div>
        <div id="cxChoices" role="group" aria-label="Connection guides"></div>
      </div>
      <div id="cxBody" aria-labelledby="cxTitle" role="region">
        <small id="cxKind"></small><h2 id="cxTitle" aria-live="polite" tabindex="-1"></h2>
        <ol id="cxFlow" aria-label="Example signal path"></ol>
        <ol id="cxSteps"></ol>
        <div class="cxCheck"><b id="cxHead"></b><span id="cxMessage"></span></div>
        <details id="cxTrouble"><summary>What should I check?</summary><p></p><div id="cxRelated"></div></details>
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
    $('cxFlow').innerHTML = routes[key].map((name,i)=>'<li>'+(i?icon('arrow'):'')+'<span>'+name+'</span></li>').join('');
    const similar = alternatives[key] || [];
    $('cxRelated').innerHTML = similar.map(k=>'<button type="button" data-cx-guide="'+k+'">Try '+guides[k].name+icon('arrow')+'</button>').join('');
    $('cxSteps').innerHTML = entry.steps.map(step => '<li>'+step+'</li>').join('');
    $('cxTrouble').open = false;
    $('cxTrouble').querySelector('p').textContent = entry.tip;
    $('cxJump').innerHTML = entry.action + icon('arrow');
    const doc = $('cxDoc');
    doc.hidden = !entry.url;
    if (entry.url) {
      doc.href = entry.url;
      doc.innerHTML = entry.doc + icon('link');
    } else {
      doc.removeAttribute('href');
      doc.replaceChildren();
    }
    paint();
  }
  function chooseMode(m) {
    mode = m;
    pressed('[data-cx-mode]','cxMode',mode);
    const choices = $('cxChoices');
    choices.replaceChildren();
    for (const [title, keys] of sections[m]) {
      const group = document.createElement('div');
      group.setAttribute('role','group');
      group.setAttribute('aria-label', title);
      group.className = keys.length === 6 ? 'cxInputs' : 'cxTiles';
      const heading = document.createElement('h3');
      heading.textContent = title;
      group.append(heading);
      for (const key of keys) {
        const button = document.createElement('button');
        button.type = 'button';
        button.dataset.cx = key;
        button.dataset.openRoute = key;
        button.setAttribute('aria-controls', 'cxBody');
        button.innerHTML = icon(key) + '<span>' + guides[key].name + '</span>';
        group.append(button);
      }
      choices.append(group);
    }
    showGuide(current[m]);
  }
  function jump(to, fromGuide=false) {
    if (to === 'lights' || to === 'signal') {
      const nav = document.querySelector('#nav button[data-page="'+to+'"]');
      nav.click();
      const native = $('nativeMode');
      if (fromGuide && to==='lights' && selected==='native' && native && !native.hidden) {
        native.open = true;
        const summary = native.querySelector('summary');
        summary?.focus({preventScroll:true});
        native.scrollIntoView({block:'center',behavior:'instant'});
      } else nav.focus({preventScroll:true});
      return;
    }
    if ($('audio').hidden) document.querySelector('#nav [data-page="audio"]').click();
    const target = $(to);
    if (!target) return;
    if (to === 'cxAnalysis') target.parentElement.open = true;
    if (!target.matches('button,summary,input')) target.tabIndex = -1;
    target.focus({preventScroll:true});
    target.scrollIntoView({block:'center',behavior:'instant'});
  }
  function openGuide(key) {
    if ($('connectors')?.hidden) document.querySelector('#nav [data-page="connectors"]').click();
    $('cxGuide').open = true;
    if (key && guides[key]) {
      const m = sections.out[0][1].includes(key) ? 'out' : 'in';
      current[m] = key;
      chooseMode(m);
    }
    const target = key ? $('cxTitle') : $('cxGuide').querySelector('summary');
    target.focus({preventScroll:true});
    target.scrollIntoView({block:'start',behavior:'instant'});
  }
  for (const page of [$('audio'), $('connectors')]) {
    if (!page) continue;
    page.querySelectorAll('[data-cx-icon]').forEach(el=>el.innerHTML=icon(el.dataset.cxIcon));
    page.addEventListener('click', event=>{
      const button=event.target.closest('button');
      if (!button) return;
      if (button.dataset.cxJump) jump(button.dataset.cxJump);
      if (button.hasAttribute('data-cx-guide')) openGuide(button.dataset.cxGuide);
    });

  }

  const inputNames = {sendspin:'Sendspin',toothspin:'the lights-only player',bluetooth:'direct Bluetooth',tab:'the browser tab',microphone:'the room microphone',udp:'local PCM'};
  function check() {
    if (!latest || performance.now()-stamp>4000) return ['Waiting for Studio','Open the guide with SpinFX connected for a live check.'];
    const {audio:a, settings, out, tx, ingress, bt, changed} = latest;
    if (changed) return ['Project changed','Refresh Studio before comparing the saved setup.'];
    if (selected === 'spotify') return ['Speakers only','SpinFX cannot check a Spotify account or Connect session.'];
    if (selected === 'mic') {
      if (!settings.microphone) return ['Microphone off','Enable the room microphone and save audio settings to use it.'];
      if (a.source === 'microphone') return ['Room microphone active','Check the input meters in Audio for sound in the room.'];
      return ['Microphone on standby','Check the input status and make sure all higher priority signals are idle.'];
    }
    if (guides[selected].inputs) {
      const name = inputNames[a.source];
      if (!name) return ['Waiting for audio','Start playback and check that the intended source appears in Audio.'];
      return [guides[selected].inputs.includes(a.source) ? 'Current input' : 'Another input active',
        'SpinFX is using '+name+'. It cannot identify the app or device playing the sound.'];
    }
    if (selected === 'hue') return ['Check Music Assistant','Use its group button to find the Hue light player. SpinFX cannot read Hue pairing or playback.'];
    if (selected === 'native') {
      if (out?.protocol !== 'wled') return ['Select a WLED output','Choose a saved WLED strip to see its reservation.'];
      if (out.native) return ['Reserved for WLED',out.name+' is protected from direct frames. Check the audio bridge or plugin and your native WLED effect.'];
      if (!out.host) return ['Address needed','Save the WLED address before reserving this controller.'];
      if (out.enabled) return ['SpinFX output is on','Reserve '+out.name+' before switching this controller to a native effect.'];
      return ['Output stopped','Reserve this controller to keep SpinFX off while WLED draws. SpinFX cannot see other senders.'];
    }
    if (selected === 'govee' || selected === 'strip') {
      const type = selected==='govee'?'govee':'wled';
      if (!out || out.protocol!==type) return ['Select a '+(type==='govee'?'Govee':'WLED')+' output','Choose the correct controller in the output selector to see its saved status.'];
      if (!out.host) return ['Address needed',out.name+' has no saved address. Open Outputs to add it.'];
      if (out.native) return ['Reserved for WLED','Stop the audio bridge or plugin, then release the reservation in Outputs to use direct frames.'];
      if (!out.enabled) return ['Output stopped',out.name+' is saved. Select Start output when ready.'];
      if (!tx || tx.error) return ['Check Diagnostics','No current sending status for '+out.name+'.'];
      return [tx.send_state || 'Waiting for data',out.name+' · '+(type==='govee'?'Whole-light colour':'DDP')+' · Check the light itself for confirmation.'];
    }
    if (selected === 'bluetooth') {
      if (!ingress) return ['Home Assistant required','Open the Home Assistant version of SpinFX to use its Bluetooth adapter.'];
      if (a.source==='bluetooth') return ['Receiving audio','Direct Bluetooth is driving the analyser.'];
      if (a.source==='toothspin') return ['Lights-only player active','Check your Bluetooth media output. The silent player can also receive other Music Assistant sources.'];
      if (!bt) return ['Check the receiver','Open ToothSpin for its live status, pairing and playback options.'];
      if (bt.error || bt.audio?.error || bt.pairing?.error) return ['Check ToothSpin','See Audio → ToothSpin for the issue.'];
      if (!bt.enabled) return ['Bluetooth off','Switch on the receiver when ready to pair.'];
      if (!bt.audio?.ready) return ['Receiver starting','Check the receiver panel if this takes more than a few seconds.'];
      if (bt.audio.signal && bt.audio.requested) return ['Bluetooth to Music Assistant','Select the group with your SpinFX player to bring the sound back to the lights.'];
      if (bt.audio.signal) return ['Bluetooth signal present','Another input may have priority. Check Live input in Audio.'];
      return ['Receiver ready','Select the receiver shown in Audio as your device’s media output and start a track.'];
    }
    if (selected==='tab') return a.source==='tab' ? ['Receiving levels','The shared tab is driving the analyser.'] : ['No shared tab signal','Use Share tab audio in Audio on a supported computer.'];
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
    if (!$('cxGuide').open || ($('connectors') || $('audio')).hidden) return;
    const [label,message] = check();
    put('cxHead',label);
    put('cxMessage',message);
  }
  root.addEventListener('click', event => {
    const button=event.target.closest('button');
    if (!button) return;
    if (button.dataset.cxMode) chooseMode(button.dataset.cxMode);
    if (button.dataset.cx) {
      showGuide(button.dataset.cx);
      // On a stacked layout a touch should reveal the selected instructions.
      if (event.detail && matchMedia('(max-width:765px)').matches) {
        const title = $('cxTitle').getBoundingClientRect();
        if (title.top > innerHeight * .53) $('cxBody').scrollIntoView({block:'start',behavior:'instant'});
      }
    }
    if (button.id==='cxJump') jump(guides[selected].jump, true);
    if (button.id==='cxDiag') jump('signal');
  });
  function toggleGuide(){
    clearInterval(expiry);
    if ($('cxGuide').open) {
      paint();
      expiry=setInterval(paint,1000);
    }
  }
  $('cxGuide').addEventListener('toggle',toggleGuide);
  chooseMode('in');
  toggleGuide();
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
