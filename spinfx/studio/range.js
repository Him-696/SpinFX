'use strict';
// Use the native control's clamped, stepped value on user AND programmatic edits.
// This also covers negative minima and fixed, one-LED Creator ranges.
window.spinRange = (input, text) => {
  const min = Number(input.min || 0), max = Number(input.max || 100);
  const pct = max > min ? 100 * (input.valueAsNumber - min) / (max - min) : 0;
  input.style.setProperty('--value', Math.max(0, Math.min(100, pct || 0)) + '%');
  if (text != null) input.setAttribute('aria-valuetext', text);
};
