// Short contextual tips for Studio. Key by group as well as field so, for
// example, Gate hold never picks up the controller's silence timeout.
(() => {
  'use strict';

  const tips = {
    'Lit sections': {
      span: 'Limit how much of each section can light up. Try 35% for small pools of light with dark gaps between them.',
      pieces: 'Divide the strip into equal sections. Try 4 with Lit width at 35% to give each section its own patch of light.',
      anchor: 'Set the starting position in each section. 0% starts at the left. At 100% there is no room to move right.',
      travel: 'Slide the light right as the sound rises. Try Mids with Position at 0% and Lit width at 35% to follow a vocal phrase.',
      feather: 'Fade the sides of each lit area. Use zero for sharp edges or raise it if the light looks too abrupt.',
      floor: 'Remove dim parts of the effect before adding glitter. Try 15% for deeper gaps or lower it if quiet notes vanish.',
    },
    'Hit glitter': {
      spark: 'Choose what makes sparks appear. Kick or bass listens for a new hit in either band. Keep the chosen bands on in Sound mix.',
      scatter: 'Set how many LEDs can sparkle on each hit. At 4% on 180 LEDs, up to seven new sparks can appear.',
      life: 'Choose how long sparks take to fade out. Shorten it for clear gaps between beats or increase it for a longer shimmer.',
      spark_colour: 'Match the first or last colour of your palette. Try Warm gold on a blue background to make the sparks stand out.',
      scope: 'Choose where sparks appear. For sparks in the gaps, first lower Lit width below 100% to create space.',
      trigger: 'Raise this if soft hits never produce sparks. Lower it if too many small changes trigger glitter.',
    },
    Input: {
      gain_db: 'Raise this if the lights barely move. Lower it if every note fills the strip. Speaker volume stays the same.',
      gate: 'Raise this until room noise stops triggering the lights. Lower it if quiet notes disappear. Zero switches the gate off.',
      hold_ms: 'Keep the gate open through short gaps in a phrase. Increase this if quiet words keep getting cut off.',
      delay_ms: 'If the lights move before the sound, add 20 ms at a time. This delay applies to this look after the Audio offset.',
    },
    Equaliser: {
      low_cut: 'Ignore frequencies below this point. Raise it gradually to remove rumble without losing the kick.',
      high_cut: 'Ignore frequencies above this point. Lower it to reduce hiss and very high cymbal sounds.',
      sub_db: 'Adjust the deepest notes below the Sub crossover. Lower this if a sustained low note keeps the strip bright.',
      bass_db: 'Adjust bass between the Sub and Bass crossovers. Try a small boost if the bass line gets lost.',
      mid_db: 'Adjust sounds between the Bass and Mid crossovers. A small boost can bring out vocals and guitars.',
      high_db: 'Adjust sounds above the Mid crossover. Lower this if cymbals cause too many flashes.',
      sub_split: 'Move the boundary between Sub and Bass. Raise it to give Sub more of the low notes. Equal gains give the same result.',
      bass_split: 'Move the boundary between Bass and Mid. Raise it to include higher notes in Bass. Equal gains give the same result.',
      mid_split: 'Move the boundary between Mid and Treble. Lower it to include more sounds in Treble. Equal gains give the same result.',
    },
    Dynamics: {
      attack_ms: 'Control how quickly the levels rise. Keep this near zero for sharp kicks or increase it to soften sudden flashes.',
      release_ms: 'Keep levels up briefly after a sound fades. Shorten this if fast notes seem to merge into one.',
      curve: 'Start at 1. Go below 1 to reveal quiet notes or above 1 to make the loudest beats stand out.',
      compress: 'Bring quiet sounds closer to loud ones. Reduce this if you want clearer gaps between beats.',
    },
    Beats: {
      detector: 'Try Kick and bass for drums or Treble for hi-hats. Keep that band on in Sound mix so the detector can hear it.',
      sensitivity: 'Raise this for missed beats. Lower it if a single beat produces several flashes or quieter sounds trigger the effect.',
      retrigger_ms: 'Ignore new hits for this long after each beat. Increase it for double flashes or shorten it for rapid drums.',
      decay_ms: 'Set how long a beat stays visible in effects that follow it. Shorten for crisp pulses or increase for a gentler fade.',
    },
    Layout: {
      grouping: 'Give neighbouring LEDs the same colour. Try 3 for chunky blocks or 1 for fine detail.',
      tiles: 'Repeat the full pattern across each row. Try 2 for matching halves or 1 for a beam that crosses the entire strip.',
      offset: 'Move the pattern along each row. At 50% it shifts half a row and wraps around the end.',
      drift: 'Move the whole pattern continuously. At 10% per second it travels the length of the strip in ten seconds.',
      shear: 'Slide the bottom row sideways relative to the top. Use this on a matrix to turn vertical lines into diagonals.',
    },
    Trails: {
      blur: 'Blend adjacent LEDs along each row. Keep it low to separate laser beams or raise it to soften their edges.',
      blur_y: 'Blend neighbouring rows on a matrix. Increase this to soften horizontal lines. It has no effect on a single row.',
      rise: 'Soften the start of each flash. At 50 ms a pixel reaches half its target in 50 ms. Use zero for an immediate response.',
      trail: 'Leave light behind moving shapes. Set 100 ms to halve the light every tenth of a second as it fades to black.',
    },
    Colour: {
      background: 'Pick the colour to use behind the effect. Raise Background level above zero to see it.',
      background_level: 'Set to zero to keep dark gaps between flashes. Raise it a little for a continuous glow behind the moving lights.',
      background_mode: 'Empty pixels colours only the gaps. Add brightens the whole image. Try Screen to keep detail in bright areas.',
      saturation: 'Start at 100% for the original colours. Lower it towards grey or raise it for more vivid colours.',
      hue: 'Change all the colours together without editing the palette. Try +120° to turn red into green.',
    },
    'Colour motion': {
      cycle: 'Change hue continuously. At 12° per second the original colours return after 30 seconds. Use zero to stop.',
      source: 'Choose what drives Audio hue and Audio drift. Try Beat envelope for pulses or Overall level for smoother changes.',
      audio_hue: 'Change colours as the selected sound gets louder. Try 30° for a small shift that returns as the sound fades.',
      audio_drift: 'Add movement when the selected sound gets louder. Use a negative value to slow down or reverse Continuous drift.',
      response: 'Set how closely Audio hue and Audio drift follow each note. Increase this if the movement feels twitchy.',
    },
    Balance: {
      gamma: 'Try just above 1 if the gaps look too bright. Below 1 reveals faint details, while 1 keeps the original brightness.',
      red: 'Lower this if whites look too red. At 100% SpinFX leaves the red channel unchanged.',
      green: 'Lower this if whites look too green. At 100% SpinFX leaves the green channel unchanged.',
      blue: 'Lower this if whites look too blue. At 100% SpinFX leaves the blue channel unchanged.',
    },
    Lens: {
      projection: 'Try Accordion for repeated folds or Kaleidoscope for a radial pattern on a panel. Original removes the folds and ripples.',
      facets: 'Choose how many folds, petals or ripples fit on the display. Use fewer on short strips so the shapes stay clear.',
      zoom: 'Zoom in on the centre above 100%. Zoom out below 100% to see reflected copies at the edges.',
      angle: 'Turn the picture on a matrix or slide it along a strip. Use Panel rotation in Outputs to correct the physical orientation.',
      lens_mix: 'Set how much of the reshaped picture you see. At zero you see the original, even with Audio zoom or Audio swing set.',
    },
    'Sound response': {
      source: 'Choose what drives Audio zoom, Audio swing and Audio split. Try Sub & kick for a pulse on each low hit.',
      smoothing: 'Increase this if the lens or tint changes too abruptly. Lower it to follow individual notes more closely.',
      pulse: 'Zoom in when the selected sound gets louder. Try a negative value to zoom out on each hit.',
      swing: 'Turn a matrix pattern or slide a strip pattern on each hit. Negative values reverse the direction.',
    },
    Duotone: {
      tint: 'Replace the original colours with two tints based on brightness. Try 100% while choosing tints, then blend to taste.',
      shadows: 'Choose the tint for dimmer details. Raise Duotone mix to see it. LEDs that are off stay dark.',
      lights: 'Choose the tint for the brightest parts. A contrasting colour helps the strongest hits stand out.',
      split: 'Choose how bright a pixel must be to move between tints. Raise it to reserve the highlight colour for peaks.',
      width: 'Narrow the blend for a sharp change between tints. Widen it for a smoother colour transition.',
      split_drive: 'Move the colour split with the Lens signal. Try a negative value to spread the highlight tint on each hit.',
    },
    'Pixel texture': {
      mask: 'Add repeating accents over the effect. Try Ribs for stripes or Dot grid on a matrix. Raise Texture depth to see them.',
      depth: 'Darken the spaces between accents. Zero removes the texture. Raise it for clearer gaps between dots or stripes.',
      pitch: 'Set the distance between accents in LEDs. Try 3 or 4 on a small matrix, then widen the spacing if it looks crowded.',
      weight: 'Narrow the stripes or dots below 100%. Raise it to make more of each accent visible.',
      phase: 'Slide the texture without moving the underlying effect. At 50% it moves half the distance between accents.',
    },
    Motion: {
      cycle_beats: 'Advance the palette after this many detected hits. Try 4 for a change every fourth beat. Zero stops this.',
      rate: 'Play the animation at its original speed at 1×. Try 0.5× for slower movement while sound analysis keeps its usual pace.',
      cycle: 'Set how long one Slow wave takes to rise and fall. This applies when a modulation source is set to Slow wave.',
      roll: 'Move through the gradient and back continuously. Use zero to hold it still or a negative value to reverse the first sweep.',
    },
    Analysis: {
      fft: 'Use fewer samples for faster reactions or more to distinguish low notes. At 48 kHz, 2,048 samples cover about 43 ms.',
      threshold: 'Ignore quiet input before automatic gain. Try 0.003 for room noise, then lower it if soft music disappears.',
      bank: 'Try Classic peak for sharp hits or Energy for smoother levels. Mel and Log change how frequencies are grouped.',
      resolution: 'Set the number of intermediate bands for Mel or Log. The lights still receive 16 bands. Classic peak and RMS ignore this.',
      isolation: 'Reduce nearby bands when one frequency stands out. Increase this if a single note lights too many neighbours.',
    },
    Pitch: {
      pitch_method: 'Enable Pitch as a modulation source. Fundamental estimate works best with a single clear note. Use All sound in Sound mix.',
      confidence: 'Raise this to ignore uncertain pitch readings. Lower it if a clear, steady note keeps dropping out.',
    },
    System: {
      master: 'Scale brightness across all outputs, including lights already running. Each controller still has its own ceiling.',
      monitor_fps: 'Lower this if your phone struggles to show the preview. The frame rate sent to your LEDs stays the same.',
      monitor_pixels: 'Reduce the detail sent to the strip preview on slow connections. The physical LEDs and matrix dimensions stay unchanged.',
    },
    Playback: {
      limit: 'Cap brightness for this controller across all presets. Keep WLED power limits enabled as well.',
      watch_latency: 'Check how quickly the controller replies during playback. Diagnostics shows the network round trip.',
      hold_ms: 'Try 10,000 ms if WLED takes over between songs. The strip can still go dark. Look delay and WLED timeout add extra time.',
      transition: 'Choose how one look changes into the next. Try Crossfade for a gentle blend and set Transition time above zero.',
      fade_ms: 'Set how long the change between looks takes. Try 500 ms for half a second or zero for an instant switch.',
    },
    Wiring: {
      rotate: 'Rotate the panel clockwise if the picture appears sideways. For a strip, use Reverse instead.',
      vertical: 'Swap the top and bottom rows if a panel appears upside down. A single row stays the same.',
      mapping: 'Span plays one effect across the ranges in order. Repeat fits a complete copy into each range. Unused LEDs stay dark.',
    },
  };

  // Typical sounds overlap. These suggestions identify a place to start
  // listening, without treating frequency bands as isolated instruments.
  const fineEQ = [
    'Try a small cut here if deep rumble keeps the kick lights on between hits.',
    'Try a small boost to bring out the low thump of a kick drum.',
    'Adjust the weight of a bass line here. Cut a little if low notes merge into one long glow.',
    'Try a boost if higher bass notes or low drums barely register.',
    'Reduce this if sustained low chords keep the bass lights too busy.',
    'Try a small boost to bring out the lower part of voices and guitars.',
    'Adjust the fuller sound of chords and voices. Lower this if sustained notes mask the rhythm.',
    'Try a small boost to pick up changes in a vocal or guitar phrase.',
    'Try a boost if the middle notes of a tune barely move the lights.',
    'Raise this a little to follow the brighter notes in a voice or lead instrument.',
    'Try a small boost to pick up sharper vocal sounds and guitar attacks.',
    'Raise this to emphasise the start of notes. Reduce it if sharp sounds trigger too often.',
    'Try a small boost here for the attack of a snare or a picked string.',
    'Lower this if sharp S sounds in vocals make the treble lights flash too often.',
    'Try a small boost for hi-hats. Cut it back if the treble lights barely switch off.',
    'Reduce this if very high hiss keeps triggering the lights. Boost slightly to follow cymbal tails.',
  ];
  const modulation = {
    input: 'Choose the sound that changes a setting, or Slow wave for a regular rise and fall. For Pitch, enable tracking under Audio.',
    dest: 'Choose what changes when the source gets louder. Try Beat as the source and Brightness here, then adjust Amount.',
    depth: 'Try +20% for a subtle change. Negative values reverse the response. Brightness stays within the output ceiling.',
  };
  const bandLabels = {
    punch: 'Accent strength',
    glide: 'Motion smoothing',
    relax: 'Settle time',
    order: 'Band roles',
  };
  const bandTips = {
    punch: 'Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes.',
    glide: 'Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely.',
    relax: 'Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits.',
    order: 'Assign a band to each movement in Sound mix. The same band can drive several movements.',
  };
  const effectTips = {
    Crossfire: {
      shape: 'Set the crossing time in milliseconds at normal speed. Try 250 for quick bursts or 500 to follow each beam.',
      texture: 'Scatter more points around the lasers. Use a low count if the sparks hide the beam tips.',
    },
    Stardust: {
      shape: 'Choose the number of grains. Fewer grains make larger sparks that are easier to follow on short strips.',
      texture: 'Send grains farther from the drifting pocket on a hit. Keep this low for a tight cluster of sparks.',
    },
    'Gravity Well': {
      shape: 'Increase the pull to bring the two streaks in faster. Reduce it to watch them speed up as they fall.',
      texture: 'Widen the dark gap at the centre. Lower it if you want the two streaks to almost touch.',
    },
    Matchstick: {
      shape: 'Choose how many match heads fit along the strip. Fewer give each flame more room.',
      texture: 'Keep the tips glowing for longer. Shorten this if you want darkness between strikes.',
    },
    Portals: {
      shape: 'Widen the space skipped by the pulse. A larger gap makes the jump easier to spot.',
      texture: 'Widen the bright rims at both gates. Lower it if the rings hide the travelling pulse.',
    },
    Volley: {
      shape: 'Vary the speed of the ball during each crossing. Use zero for a steady pace.',
      texture: 'Move the paddles farther in from the ends. Lower this for a longer path between the paddles.',
    },
    'Catherine Wheel': {
      shape: 'Keep the wheel turning after each hit. Reduce this if you want it to slow between beats.',
      texture: 'Set how far the bright tips can swing out. Shorter spokes keep them closer to the middle.',
    },
    'Candle Smoke': {
      shape: 'Carry the smoke farther along the strip. Lower it to keep the wisps near the flame.',
      texture: 'Split the smoke into more curls. Try two for large, easy-to-follow wisps.',
    },
    Archer: {
      shape: 'Extend the shaft behind the arrowhead. Choose a short length for a narrow flash.',
      texture: 'Move the target away from the bow. Increase this to use more of the strip for the flight.',
    },
    'Sonar Buoys': {
      shape: 'Increase the time the pulse takes to cross the strip. Lower this for a quick sweep on each hit.',
      texture: 'Fit more ripples behind the markers. Use fewer on a short strip to keep the shapes distinct.',
    },
    Loom: {
      shape: 'Set how many threads span the strip. Try a lower count to see how the light crosses each one.',
      texture: 'Extend the trail behind the moving light. Keep it short to show each pass separately.',
    },
    Glider: {
      shape: 'Move the two wing tips farther apart. Reduce the span if they disappear at the edges.',
      texture: 'Keep both wing tips glowing as they turn. Reduce this for shorter trails and clearer gaps.',
    },
    'Frost Trails': {
      shape: 'Fit more crystals along the strip. Use fewer for larger, more visible branches.',
      texture: 'Let the branches extend farther on a strong note. Lower it to leave more space between crystals.',
    },
    Telegraph: {
      shape: 'Move the four starting points farther apart. Raise this to separate notes arriving together.',
      texture: 'Move the marks along the strip faster. Turn this up if consecutive marks overlap.',
    },
    Undertow: {
      shape: 'Move the point where the wave breaks. A lower value lets the crest travel farther along the strip.',
      texture: 'Spread foam farther from the wave. Reduce this to keep the sparks close to the crest.',
    },
    Firework: {
      shape: 'Set where rockets usually burst. Try a value near 50 for bursts around the middle of the strip.',
      texture: 'Break each burst into more streaks. Use fewer to leave dark gaps between the streaks.',
    },
    'Gold Rush': {
      shape: 'Split the strip into shorter veins of light. Start with four to see the bass sections between sparks.',
      texture: 'Group sparks into larger flashes. Use 1 for fine glitter or raise this to see it from across the room.',
    },
    'Curtain Call': {
      shape: 'Add more narrow folds on either side. Use fewer to see the curtains part on a small strip.',
      texture: 'Widen the central light. Assign Mids to Spotlight in Sound mix to follow a vocal phrase.',
    },
    'Newton’s Cradle': {
      shape: 'Set how far the two outside weights can swing. Lower this to keep them close to the middle.',
      texture: 'Increase the mass to slow the swing. Reduce it to let the weights swing back sooner.',
    },
    'Paw Prints': {
      shape: 'Choose how many prints fit along the strip. Fewer give the toes more space.',
      texture: 'Move left and right prints farther apart. Increase it if the two steps look too similar.',
    },
    Marimba: {
      shape: 'Give each mallet more bars to play. Use fewer for wider bars on a short strip.',
      texture: 'Keep each struck bar glowing longer. Shorten this for quick, separate hits.',
    },
    'Lip Sync': {
      shape: 'Set how far the corners of the mouth can stretch. Lower it to keep the expression near the centre.',
      texture: 'Add finer highlights inside the mouth. Try a lower count to keep the gaps visible.',
    },
    'Rock Pools': {
      shape: 'Choose how the two pools share the strip. Set 50 for equal halves or raise it to widen the left pool.',
      texture: 'Fit more ripples in each pool. Use fewer to see individual waves travel through the water.',
    },
    'Four Corners': {
      shape: 'Leave more room between the four meters. Increase it if neighbouring bands look like one light.',
      texture: 'Keep each marker above its bar for longer. Lower this if the markers stay high between beats.',
    },
    Covalent: {
      shape: 'Set the distance between the two atoms at rest. Raise this for a longer dotted line between them.',
      texture: 'Add more orbiting points around each atom. Set 1 to follow a single pair.',
    },
    'Domino Run': {
      shape: 'Fit more pieces along the strip. A smaller number makes each falling piece larger and easier to follow.',
      texture: 'Take longer to complete the fall. Shorten this if a new beat arrives before the chain finishes.',
    },
    Skylift: {
      shape: 'Add more floors to each shaft. Choose fewer to make individual stops easier to see.',
      texture: 'Keep recently visited floors glowing longer. Turn this down to highlight the moving lift.',
    },
    Jacquard: {
      shape: 'Weave more threads into the strip. Lower this for wider threads and more space between them.',
      texture: 'Change how many threads form one repeat. Use a higher number for wider chevrons.',
    },
    Trapeze: {
      shape: 'Let the two swings reach farther inwards. Raise this until the performers meet near the centre.',
      texture: 'Increase the time it takes to swing out and back. Lower this to finish a swing between quick hits.',
    },
    'Silver Screen': {
      shape: 'Choose how many frames fit across the strip. Use fewer for larger frames.',
      texture: 'Widen the lit area within each frame. Lower this to leave a darker border around each one.',
    },
    'Seed Bank': {
      shape: 'Add more beds to grow smaller plants along the strip.',
      texture: 'Delay the flowers by 10 milliseconds per step. Try 15 for a short echo.',
    },
    Escapement: {
      shape: 'Add finer teeth around both wheels. Use fewer to see each step of the gears on a short strip.',
      texture: 'Change the tooth count on the smaller wheel. Try 10 for equal counts, then raise it for finer teeth.',
    },
    Aftershock: {
      shape: 'Set the number of smaller waves behind each hit. Try one or two for a clearer pulse.',
      texture: 'Control how far each wave can spread. Lower this to keep the action near the centre.',
    },
    Slipstream: {
      shape: 'Let the four comets travel farther. Lower this to keep their paths closer to the centre.',
      texture: 'Lengthen each tail. Reduce this if the tails join up and hide the gaps between comets.',
    },
    Keyhole: {
      shape: 'Set how wide the centre can open. Lower this to leave more dark space on both sides.',
      texture: 'Add smaller windows along the shutters. Use fewer if the pinholes are hard to see.',
    },
    'Carbon Copy': {
      shape: 'Set the delay between copies in milliseconds at normal speed. Increase it for a more obvious echo.',
      texture: 'Choose how many echoes share the right side. Start with one to see the delay clearly.',
    },
    Interlock: {
      shape: 'Set the number of pairs along the strip. Fewer pairs leave more room for each movement.',
      texture: 'Increase the reach of each tooth. Lower this if the two sides stay joined between beats.',
    },
    Breakwater: {
      shape: 'Fit more waves before the wall. Use fewer waves for broad, easy-to-follow movement.',
      texture: 'Send the spray farther over the wall. Keep this low to leave the far end dark.',
    },
    'Tug of War': {
      shape: 'Increase how far each side can pull the knot. Lower this if it keeps hitting the ends.',
      texture: 'Add more bright marks along the rope. Reduce the count to follow each one as the knot moves.',
    },
    Velodrome: {
      shape: 'Fold the course into more turns. Choose one for the simplest path on a short strip.',
      texture: 'Widen each rider and its glow. Keep this small to see the gap when one passes another.',
    },
    Seismograph: {
      shape: 'Choose how much recent sound to show, in milliseconds at normal speed. Try 1,000 for one second.',
      texture: 'Repeat the trace in alternating directions. Choose one to read it from end to end.',
    },
    Recoil: {
      shape: 'Raise this to make the pistons respond faster. Lower it for a slower push towards the centre.',
      texture: 'Stop the pistons bouncing sooner. Reduce this if you want to see a rebound after each impact.',
    },
    'Punch Tape': {
      shape: 'Set how many groups of four marks fit on the strip. Fewer groups give each note more space.',
      texture: 'Set the time between groups in milliseconds at normal speed. Shorten it to capture quicker changes.',
    },
    'Braided River': {
      shape: 'Add more bends where the two streams cross. Use fewer for longer, smoother curves.',
      texture: 'Choose how many fine ripples appear where the streams meet. Lower it if the detail looks crowded.',
    },
    'Equal Shares': {
      shape: 'Give the strongest band a larger share of the strip. Lower this to keep quieter bands visible.',
      texture: 'Soften the borders between colours. Use a low value for four clearly separated sections.',
    },
    'Match Cut': {
      shape: 'Choose how far back to compare sounds, in milliseconds at normal speed. Try 500 for half a second.',
      texture: 'Repeat the cut across the strip. Choose one to see a single boundary between past and present.',
    },
    Fireflies: {
      shape: 'Set the number of points that can glow. Use fewer for larger dark spaces between lights.',
      texture: 'Widen the glow around each light. Lower this for tiny, sharply defined sparks.',
    },
    Turnstile: {
      shape: 'Choose how many slats can open in sequence. Fewer slats make each turn easier to follow.',
      texture: 'Increase how far the hinges tip sideways. Lower this for more even openings.',
    },
    'Magnetic Field': {
      shape: 'Widen the glow around each pole. Try a smaller radius if the four pools keep merging.',
      texture: 'Raise this to keep neighbouring pools separate. Lower it to join them on softer notes.',
    },
    Diffraction: {
      shape: 'Fit more stripes along the strip. Lower this to widen the spaces between them.',
      texture: 'Change how closely the two sets of stripes line up. Increase it for more frequent crossings.',
    },
    Orrery: {
      shape: 'Spread the moons farther apart. Lower this to keep their paths closer to the sun.',
      texture: 'Enlarge the two dark circles. Reduce this if the moons hide most of the sun.',
    },
    Shatterline: {
      shape: 'Break the beam into more pieces. Use fewer for large, easy-to-follow fragments.',
      texture: 'Widen the dark gaps as the pieces move apart. Raise this if the beam looks solid.',
    },
    'Pressure Lock': {
      shape: 'Set how full a chamber must be before it spills. Lower this if light rarely reaches the next one.',
      texture: 'Increase how fast light spills into the next chamber. Lower this for a more gradual transfer.',
    },
    Accordion: {
      shape: 'Fit more folds between the ends. Use fewer to see the ridges move individually.',
      texture: 'Bring the ends closer together between hits. Raise this for a bigger change when the folds open.',
    },
    Lighthouse: {
      shape: 'Set the number of fixed guide lights. Use fewer to make the moving beam stand out.',
      texture: 'Keep the path of the beam visible as it moves. Shorten the glow for a sharper sweep.',
    },
    Counterpoint: {
      shape: 'Show recent notes on each side, in milliseconds at normal speed. Shorten this for faster music.',
      texture: 'Widen the middle section where the two sides overlap. Narrow it to separate the two phrases.',
    },
    'Tunnel Vision': {
      shape: 'Fit more rings along the tunnel. Try fewer if the far rings blend together.',
      texture: 'Move distant rings closer together. Lower this for more even spacing from front to back.',
    },
    'Wind Tunnel': {
      shape: 'Add more curls in the wake behind the wing. Use fewer for broad waves.',
      texture: 'Keep the moving trail visible for longer. Reduce this to leave more dark space behind the wing.',
    },
    'Out of Phase': {
      shape: 'Repeat the overlapping pattern along the strip. Start at one to see where the layers cancel.',
      texture: 'Let the layers slide farther apart as the bands change. Raise this for more movement at the edges.',
    },
    Ricochet: {
      shape: 'Choose how many lights follow the rebound. Keep the count low to follow individual bounces.',
      texture: 'Space the echoes in time, in milliseconds at normal speed. Increase the delay to separate them.',
    },
    'Tuning Fork': {
      shape: 'Add more bends to the higher vibration. Use a low number to see the points where the light stays still.',
      texture: 'Strengthen the second vibration. Lower this to make the main wave easier to follow.',
    },
    'Last Word': {
      shape: 'Set how slowly peak levels fade, in milliseconds at normal speed. Raise this to compare consecutive notes.',
      texture: 'Widen the four markers that hold recent peaks. Lower this if markers hide the underline.',
    },
    'Call Sign': {
      shape: 'Set how many milliseconds a pulse takes to cross the strip at normal speed. Lower this for faster travel.',
      texture: 'Make travelling pulses fade faster with distance. Lower this to see them meet in the middle.',
    },
    'Night Train': {
      shape: 'Fit more windows into each carriage. Use fewer on short strips so you can see each window pass.',
      texture: 'Widen the station light. Narrow it if the light hides the train when it passes.',
    },
    'Resonance Plate': {
      shape: 'Increase the number of lines where the panel appears still. Use fewer on small matrices.',
      texture: 'Set how different the two vibration patterns are. Raise this to reveal finer intersections.',
    },
    'Solar Sails': {
      shape: 'Curve the four sails around the middle. Lower this for straighter edges.',
      texture: 'Extend the sails towards the edges of the panel. Lower this to leave a dark border.',
    },
    Glasshouse: {
      shape: 'Let the four centres move farther. Lower this to keep the glass shapes steadier.',
      texture: 'Thicken the lines between the panes. Use a low value on small panels so the colours stay visible.',
    },
    Octopus: {
      shape: 'Choose how many arms extend from the centre. Try four on a small panel to leave room between them.',
      texture: 'Curl the arms more tightly. Use a low value to see each arm stretch towards the edge.',
    },
    Switchback: {
      shape: 'Add more turns to the road. Try one for an easier route to follow on a small panel.',
      texture: 'Place more pairs of markers along the road. Use fewer if the lights look like a continuous line.',
    },
    'Lava Lens': {
      shape: 'Enlarge the pools of colour as notes get louder. Lower this to keep the pools apart.',
      texture: 'Widen the bright outline where the pools meet. Lower it for a fine edge.',
    },
    Origami: {
      shape: 'Add more folds across the sheet. Use fewer to show larger areas of each colour.',
      texture: 'Let the two sets of folds cross at sharper angles. Lower this for a more regular grid.',
    },
    'Event Horizon': {
      shape: 'Twist the light around the centre. Raise this for more tightly wound curves.',
      texture: 'Split the halo into finer arcs. Keep the number low for clear, wide beams.',
    },
    Energy: {
      origin0: 'Choose where the kick and bass meter starts. Try Centre to send low beats outwards.',
      origin1: 'Choose where the midrange starts. Try the opposite end to Bass so the two meters meet in the middle.',
      origin2: 'Choose where high notes start. Try Both ends to bring bright accents in from the edges.',
      sensitivity: 'Control how far the three meters reach. Lower it if most notes fill the entire strip.',
      curve: 'Start at 1. Raise this so only strong beats fill the strip, or lower it to give quieter notes more room.',
      fall: 'Shorten the return to leave a dark gap before the next hit. Lengthen it for smoother movement.',
      edge: 'Set the width of the fade at each tip. A small value gives the meters a crisp edge.',
      dynamic: 'Make short meters dimmer and long ones brighter. Switch off for solid colour at every length.',
      blend: 'Choose how overlapping meters mix. Average keeps overlaps softer. Screen allows them to brighten.',
    },
    Spectrum: {
      rgb_mix: 'Rearrange the red, green and blue channels of this effect. RGB keeps the original colours.',
      raw: 'Set how strongly the first palette colour follows the current sound. Raise it for more immediate changes.',
      slow: 'Use the third colour for sustained sounds. Lower it if the gaps between beats are too bright.',
      hit: 'Use the fifth colour to mark sudden rises. Increase this to pick out drum hits against longer notes.',
      hold: 'Use the fifth colour for fading peaks. Set it to zero to remove this trail.',
      lag: 'Slow the changes in the third colour. Raise this to separate sustained notes from sudden hits.',
      tail: 'Keep recent peaks visible for longer. Increase Peak memory first so you can see the trail.',
    },
    Wavelength: {
      contrast: 'Raise this to dim quieter parts of the pattern and leave more dark space between peaks.',
      tail: 'Make levels change more gradually. Reduce this to separate rapid notes.',
      by_level: 'Let each frequency change colour as it gets louder. Switch off to keep colours tied to positions.',
    },
    Equalizer: {
      bands: 'Choose how many bars to draw. Zero fits the display. Above 16, extra bars use the levels of their neighbours.',
      summary: 'When several frequencies share a bar, use Peak for the strongest one or Average for a steadier level.',
      center: 'Grow each bar in both directions from the middle. Try it with Radial bars for a ring that expands both ways.',
      ring: 'Arrange the bars around a ring on a matrix. On a strip each bar folds back on itself.',
      power_gradient: 'Use By frequency to give each bar its own colour. By level changes a whole bar as its sound gets louder.',
      filter_ms: 'Smooth the bar levels before measuring peaks. Use zero for an immediate response or raise it to reduce jitter.',
      curve: 'Start at 1. Raise it to shorten quiet bars so the peaks stand out. Lower it if quiet notes are hard to see.',
      peak: 'Set the brightness of the small marker above each bar. Turn on Peak markers in Look to see it.',
      peak_color: 'Choose a colour that stands out against the bars. Turn on Peak markers in Look to see it.',
      peak_percent: 'Widen the marker as a percentage of the bar height. Use zero for a tip one pixel thick.',
      spin: 'Move the frequencies around the ring or across a flat display. Pick a Spin trigger to control the movement.',
      frequency_range: 'Choose what moves the bars when Spin spectrum is on. Try Beat to move them on drum hits.',
      spin_multiplier: 'Set the speed at full signal. Choose a negative value to rotate or scroll the other way.',
      spin_decay: 'Let the bars keep moving briefly after each hit. Shorten this to stop between beats.',
      drop: 'Raise this to bring the markers down faster. Lower it to hold the highest points in view.',
      order: 'Start with the highest sounds and finish with the lowest. Switch off to put bass first.',
    },
    'Glass Negative': {
      hold: 'Take a new snapshot every few hits. Try 4 to compare the current sound with the start of a four-beat phrase.',
      leak: 'Keep each captured sound in memory longer. Shorten this if the old pattern lasts into the next phrase.',
      shift: 'Move the stored pattern sideways before comparing it with the current one. Zero lines up matching frequencies.',
      gain: 'Increase this if small changes between the captured notes and the current sound are hard to see.',
      both: 'Show notes as they fade as well as when they grow louder. Switch off to highlight increases only.',
    },
    Flipboard: {
      cards: 'Choose how many flaps share the strip. Use fewer to make each movement clearer on short strips.',
      flip: 'Set the time for one turn at normal speed. Shorten it so flaps can respond again on the next hit.',
      sense: 'Raise this to catch softer notes. Lower it if the flaps rarely stop turning.',
      hinge: 'Brighten the moving edge of each flap. Set to zero to show only the faces.',
      stagger: 'Make neighbouring flaps turn in opposite directions. Switch off to make them move the same way.',
    },
    'Wet Ink': {
      dry: 'Control how long a mark stays visible. Shorten this if the strip fills up before the next phrase.',
      spread: 'Let marks spread to nearby LEDs as they fade. Lower this to keep individual notes separate.',
      tilt: 'Let low notes push the marks sideways. Use zero to keep marks where they first appeared.',
      tip: 'Widen each new mark. Reduce this to leave larger gaps between notes.',
      paper: 'Show dark marks on a light background. Keep this off if you want most of the strip dark.',
    },
    'Night Harbour': {
      blocks: 'Choose how many buildings fit across the skyline. Fewer buildings make each one easier to see on small panels.',
      sky: 'Raise the skyline as the music gets louder. Lower this if the towers keep touching the top of the panel.',
      water: 'Set how bright the reflection looks below the skyline. Use zero for dark water.',
      ripple: 'Let high notes break up the reflection. Use zero for straighter reflections.',
    },
    'Step Lights': {
      side: 'Try 4 for a grid of up to 16 pads. Smaller panels automatically fit fewer pads.',
      stride: 'Move this many places on each hit. Use 1 to visit each pad in turn.',
      tail: 'Leave a glow behind the active pad. Lower this to make the current step clearer.',
      round: 'Draw circles instead of squares. On a strip, round pads leave wider gaps.',
    },
    'Floor Plan': {
      depth: 'Each step splits the rooms in two. Use fewer divisions on smaller panels to keep each room visible.',
      swing: 'Give louder sounds more space by moving the walls. Use zero to keep the rooms the same size.',
      grout: 'Set how wide the seams are between rooms. Try a smaller value if the rooms are hard to see.',
      edge: 'Light the outlines and leave the centres dark. Switch off to fill the rooms instead.',
    },
  };

  window.spinHint = (s, group) => {
    const section = s.group || group;
    const key = s.key;
    if (section === 'Fine EQ' && /^eq\d+$/.test(key)) {
      const example = fineEQ[Number(key.slice(2))];
      if (example) return example + ' 0 dB leaves the wider EQ in place.';
    }
    if (/^Modulation [1-4]$/.test(section) && /^(input|dest|depth)[1-4]$/.test(key)) {
      return modulation[key.slice(0, -1)];
    }
    if (Object.hasOwn(tips, section) && Object.hasOwn(tips[section], key)) return tips[section][key];
    if (Object.hasOwn(effectTips, section) && Object.hasOwn(effectTips[section], key)) return effectTips[section][key];
    if (Object.hasOwn(bandTips, key) && bandLabels[key] === s.label) return bandTips[key];
    return s.help || s.hint || '';
  };
})();
