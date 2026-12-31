/* Desktop helper only. No discovery, command execution, storage or pairing data. */
'use strict';
window.spinCLI = function spinCLI() {
  const root = document.getElementById('cliPanel');
  if (!root || root.querySelector('.cliSteps')) return;
  root.innerHTML = `
    <style>
      #cliPanel{container-type:inline-size;min-width:0;color:var(--label);overflow-wrap:anywhere}
      #cliPanel .cliSteps{display:grid;gap:16px;min-width:0}
      #cliPanel .cliSteps>*{min-width:0}
      #cliPanel h2,#cliPanel h3,#cliPanel p{margin:0}
      #cliPanel h2{color:var(--white);font:700 24px/1.12 var(--display);text-transform:uppercase;letter-spacing:.02em}
      #cliPanel h3{font:700 16px/1.35 Studio,sans-serif;color:var(--white)}
      #cliPanel p,#cliPanel li{color:var(--label);font-size:14px;line-height:1.5;max-width:79ch}
      #cliPanel p{margin-top:6px}
      #cliPanel .cliSection{position:relative;padding:14px 0 0 35px;border-top:1px solid var(--rule)}
      #cliPanel .cliNo{position:absolute;left:0;top:13px;font:700 20px/1.2 var(--display);color:var(--signal)}
      #cliPanel .cliLine{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:8px;background:var(--black);border:1px solid var(--rule);border-radius:6px;padding:6px 6px 6px 12px}
      #cliPanel code{font:13px/1.5 ui-monospace,monospace;color:var(--white);user-select:all;white-space:pre-wrap;overflow-wrap:anywhere}
      #cliPanel button{justify-content:center;min-height:42px;padding:8px 13px;font-size:14px;flex-shrink:0}
      #cliPanel .cliInstall{display:flex;align-items:center;gap:4px;margin-top:10px}
      #cliPanel button[aria-pressed=true]{color:var(--signal);border-color:var(--signal-line);background:var(--signal-bed)}
      #cliPanel .cliFields{display:grid;grid-template-columns:minmax(7em,1fr) minmax(13em,2fr) auto;gap:10px;align-items:end;margin-top:10px}
      #cliPanel .cliFields label{font:700 13px/1.4 Studio,sans-serif;display:grid;gap:5px;min-width:0;color:var(--white)}
      #cliPanel .cliFields input[type=text]{border:1px solid var(--stroke);border-radius:6px;background:var(--carbon);font:400 16px/1.4 Studio,sans-serif;min-height:44px;width:100%;padding:7px 10px}
      #cliPanel .cliFields input[aria-invalid=true]{border-color:var(--kick)}
      #cliPanel .cliFields .cliMono{display:flex;align-items:center;min-height:44px;cursor:pointer}
      #cliPanel .cliMono input{width:18px;height:18px}
      #cliPanel .cliHint{font-size:13px;color:var(--muted)}
      #cliPanel .cliLine code.cliIdle{color:var(--muted);font:400 14px/1.45 Studio,sans-serif;user-select:auto}
      #cliPanel .cliNote{color:var(--signal);font-size:13px}
      #cliPanel .cliNote:empty{display:none}
      #cliPanel summary{cursor:pointer;min-height:44px;padding:11px 0;font-weight:700;color:var(--white)}
      #cliPanel ul{margin:0;padding-left:19px}
      #cliPanel li+li{margin-top:8px}
      @container (max-width:510px){#cliPanel .cliFields{grid-template-columns:minmax(0,1fr) auto}#cliPanel .cliAddress{grid-row:2;grid-column:1 / -1}#cliPanel .cliSection{padding-left:0}#cliPanel h3{padding-left:32px}}
      @container (max-width:330px){#cliPanel .cliLine{display:grid;grid-template-columns:minmax(0,1fr);padding:10px}#cliPanel .cliLine button{width:100%}}
    </style>
    <div class="cliSteps">
      <div><h2>Sendspin Python CLI</h2>
        <p>Bring a turntable, USB interface or loopback input into Music Assistant. Run these commands on the computer with the input. SpinFX only prepares the commands.</p>
      </div>
      <div class="cliSection">
        <span class="cliNo" aria-hidden="true">01</span>
        <h3>Install on the computer</h3>
        <div class="cliInstall" role="group" aria-label="Python installer">
          <button type="button" data-tool="uv" aria-pressed="true">uv</button>
          <button type="button" data-tool="pip" aria-pressed="false">pip</button>
        </div>
        <p class="cliHint" data-help></p>
        <div class="cliLine"><code data-install></code><button type="button" data-copy aria-label="Copy install command">Copy</button></div>
      </div>
      <div class="cliSection">
        <span class="cliNo" aria-hidden="true">02</span>
        <h3>Find the audio input</h3>
        <p>Run this in the same terminal. Find the number beside the input you want to share. Desktop sound requires a loopback or monitor device in this list.</p>
        <div class="cliLine"><code>sendspin audio-devices inputs</code><button type="button" data-copy aria-label="Copy input list command">Copy</button></div>
      </div>
      <div class="cliSection">
        <span class="cliNo" aria-hidden="true">03</span>
        <h3>Send this input</h3>
        <div class="cliFields">
          <label>Input number<input type="text" inputmode="numeric" autocomplete="off" data-device placeholder="e.g. 2" aria-describedby="cliResult"></label>
          <label class="cliAddress">Music Assistant LAN IP · optional<input type="text" inputmode="decimal" autocomplete="off" spellcheck="false" data-ip placeholder="Automatic discovery" aria-describedby="cliResult"></label>
          <label class="cliMono"><input type="checkbox" data-mono>Mono input</label>
        </div>
        <div class="cliLine"><code id="cliResult"></code><button type="button" data-copy disabled aria-label="Copy source command">Copy</button></div>
        <p class="cliHint">Check the input first. A microphone can pick up conversations and stays open while the command runs. Press Ctrl+C in the terminal to stop.</p>
      </div>
      <div class="cliSection">
        <span class="cliNo" aria-hidden="true">04</span>
        <h3>Pair in Music Assistant</h3>
        <p>In <b>Settings → Players</b>, choose <b>SpinFX line in</b> and start setup. Enter the pairing code from your terminal in Music Assistant. Leave automatic playback off for the first test.</p>
        <p>Choose the speaker group containing your SpinFX player, then <b>Live sources → SpinFX line in</b>. Play something through the input and check the SpinFX meters.</p>
        <details><summary>No signal or missing input?</summary>
          <ul>
            <li>Use Music Assistant 2.11 or newer. If the computer is missing, check both devices are on the same LAN. Try the Music Assistant computer’s private IPv4 address above and rerun the source command.</li>
            <li>If the device list is empty, check the operating system’s input permission. Try Mono input for a single-channel device. Keep the terminal open.</li>
            <li><code>sendspin source</code> captures an input. <code>sendspin daemon</code> makes the computer a playback device. For the built-in terminal visualiser, run <code>sendspin</code> and press <b>V</b> during playback.</li>
            <li>If the source command is missing, update the desktop tool using <code data-upgrade></code>.</li>
          </ul>
        </details>
      </div>
      <div class="cliNote" role="status" aria-live="polite"></div>
    </div>`;

  const get = s => root.querySelector(s);
  const device = get('[data-device]'), address = get('[data-ip]'), mono = get('[data-mono]');
  const result = get('#cliResult'), notice = get('.cliNote');
  function installer(tool) {
    for (const b of root.querySelectorAll('[data-tool]'))
      b.setAttribute('aria-pressed', String(b.dataset.tool === tool));
    const uv = tool === 'uv';
    get('[data-help]').textContent = uv ? 'Use this if you already have uv. Skip installation if Sendspin is up to date.' :
      'Use pip in an active Python 3.12 or newer virtual environment. Keep it active for the next steps.';
    get('[data-install]').nextElementSibling.textContent = 'Copy';
    get('[data-install]').textContent = uv ? 'uv tool install sendspin' : 'pip install sendspin';
    get('[data-upgrade]').textContent = uv ? 'uv tool upgrade sendspin' : 'pip install --upgrade sendspin';
    notice.textContent = '';
  }
  function lan(value) {
    const parts = value.split('.');
    if (parts.length !== 4 || parts.some(p => !/^(0|[1-9]\d{0,2})$/.test(p) || +p > 255)) return false;
    const [a,b,,d] = parts.map(Number);
    return d > 0 && d < 255 && (a === 10 || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168));
  }
  function compose() {
    const n = device.value.trim(), ip = address.value.trim();
    const ok = /^(0|[1-9]\d{0,3})$/.test(n), found = !ip || lan(ip);
    device.setAttribute('aria-invalid', String(!!n && !ok));
    address.setAttribute('aria-invalid', String(!found));
    const valid = ok && found;
    result.nextElementSibling.textContent = 'Copy';
    result.nextElementSibling.disabled = !valid;
    result.classList.toggle('cliIdle', !valid);
    result.textContent = !found ? 'Enter a private IPv4 address only, or leave the field blank.' :
      !ok ? 'Enter the input number from step 2.' :
      'sendspin source --name "SpinFX line in" --audio-device ' + Number(n) + ' --codec flac' +
        (mono.checked ? ' --channels 1' : '') + (ip ? ' --url ws://' + ip + ':8927/sendspin' : '');
    notice.textContent = '';
  }
  for (const field of [device,address,mono]) field.addEventListener('input', compose);
  for (const b of root.querySelectorAll('[data-tool]')) b.addEventListener('click', () => installer(b.dataset.tool));
  for (const b of root.querySelectorAll('[data-copy]')) {
    let feedback;
    b.addEventListener('click', async () => {
      if (b.disabled) return;
      const code = b.previousElementSibling;
      const command = code.textContent;
      clearTimeout(feedback);
      try {
        await navigator.clipboard.writeText(command);
        if (command !== code.textContent) return;
        b.textContent = 'Copied';
        notice.textContent = 'Copied to the clipboard. Run it on the computer with the audio input.';
      } catch {
        if (command !== code.textContent) return;
        const selection = window.getSelection();
        const range = document.createRange();
        range.selectNodeContents(code);
        selection.removeAllRanges();
        selection.addRange(range);
        b.textContent = 'Selected';
        notice.textContent = 'Clipboard unavailable. Copy the selected command manually.';
      }
      feedback = setTimeout(() => { b.textContent = 'Copy'; }, 2300);
    });
  }
  installer('uv');
  compose();
};
