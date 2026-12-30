/* Only events announced and decoded at the receiver can be timed here. */
window.spinIntervals = (() => {
  const id = name => document.getElementById(name);
  const put = (name,value) => {if (id(name).textContent !== value) id(name).textContent=value;};
  const duration = v => Number.isFinite(v) && v >= 0 ? (v >= 1000 ? (v/1000).toFixed(2)+' s' : Math.round(v)+' ms') : '—';
  function update(audio) {
    const lights = audio.source === 'toothspin';
    const receiver = lights ? audio.toothspin : audio;
    const t = receiver?.stream_timing || {};
    const label = lights ? 'Lights-only player' : 'Main player';
    const start = duration(t.start_decode_ms), resume = duration(t.resume_ms);
    const ev = t.resume_event === 'Clear' ? 'Clear' : 'End';
    put('timedReceiver',label);
    put('startInterval',start);
    put('resumeInterval',resume);
    put('resumeEvent',resume==='—' ? 'After a gap' : 'After '+ev.toLowerCase());
    put('streamCounts', !t.resume_count && !t.start_decode_count
      ? 'Waiting for the first Sendspin stream event.'
      : 'Latest of '+(t.start_decode_count||0)+' starts and '+(t.resume_count||0)+' resumptions. Pauses and seeks can count too.');
    return {'Receiver measured':label, 'Start to first decoded block':start,
      'Resume after end or clear':resume==='—'?resume:ev+' · '+resume};
  }
  return {update};
})();
