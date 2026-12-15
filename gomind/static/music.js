// Background music composed in the browser with the Web Audio API: no music files and no
// copyright to worry about. Every track uses the Chinese pentatonic scale (宫商角徵羽).

const MUSIC_KEY = "gomind.music";
const PENTATONIC = [0, 2, 4, 7, 9]; // semitones above the root: gong, shang, jue, zhi, yu
const TRACKS = {
  guqin: { name: "Guqin by the stream" },
  flute: { name: "Bamboo flute" },
  rain: { name: "Night rain" },
};

let audio = null; // {context, master, reverb}
let musicTimer = null;
let rainSource = null;
const pluckCache = new Map();

function musicSettings() {
  try {
    return { on: false, track: "guqin", volume: 0.5, ...JSON.parse(localStorage.getItem(MUSIC_KEY)) };
  } catch (error) {
    return { on: false, track: "guqin", volume: 0.5 };
  }
}

function saveMusicSettings(settings) {
  try {
    localStorage.setItem(MUSIC_KEY, JSON.stringify(settings));
  } catch (error) {
    // Without storage the music still plays; it just won't be remembered.
  }
}

function setUpAudio() {
  if (audio) return audio;
  const context = new AudioContext();
  const master = context.createGain();
  // A small hall: an impulse of fading noise gives a soft echo.
  const reverb = context.createConvolver();
  const length = context.sampleRate * 2.5;
  const impulse = context.createBuffer(2, length, context.sampleRate);
  for (let channel = 0; channel < 2; channel++) {
    const data = impulse.getChannelData(channel);
    for (let i = 0; i < length; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / length) ** 3;
  }
  reverb.buffer = impulse;
  const wet = context.createGain();
  wet.gain.value = 0.35;
  reverb.connect(wet).connect(master);
  master.connect(context.destination);
  audio = { context, master, reverb };
  return audio;
}

function frequency(step, octave, root = 146.83) {
  // A note of the pentatonic scale; root is D3.
  const index = ((step % 5) + 5) % 5;
  const shift = Math.floor(step / 5);
  return root * 2 ** ((PENTATONIC[index] + 12 * (octave + shift)) / 12);
}

function connectVoice(node, level = 1) {
  const gain = audio.context.createGain();
  gain.gain.value = level;
  node.connect(gain);
  gain.connect(audio.master);
  gain.connect(audio.reverb);
  return gain;
}

// A plucked string (Karplus–Strong): a burst of noise that rings at the note's pitch.
function pluckBuffer(hertz) {
  const key = Math.round(hertz);
  if (pluckCache.has(key)) return pluckCache.get(key);
  const { context } = audio;
  const length = Math.floor(context.sampleRate * 3);
  const buffer = context.createBuffer(1, length, context.sampleRate);
  const data = buffer.getChannelData(0);
  const period = Math.round(context.sampleRate / hertz);
  for (let i = 0; i < period; i++) data[i] = (Math.random() * 2 - 1) * 0.5;
  // Start one sample after the first period: data[-1] does not exist and would make every value NaN (silence).
  for (let i = period + 1; i < length; i++) data[i] = 0.4993 * (data[i - period] + data[i - period - 1]);
  pluckCache.set(key, buffer);
  return buffer;
}

function playPluck(hertz, when, level = 0.6) {
  const source = audio.context.createBufferSource();
  source.buffer = pluckBuffer(hertz);
  const filter = audio.context.createBiquadFilter();
  filter.type = "lowpass";
  filter.frequency.value = 2400;
  source.connect(filter);
  connectVoice(filter, level);
  source.start(when);
}

function playFlute(hertz, when, duration) {
  const { context } = audio;
  const tone = context.createOscillator();
  tone.type = "triangle";
  tone.frequency.value = hertz;
  const vibrato = context.createOscillator();
  vibrato.frequency.value = 5;
  const depth = context.createGain();
  depth.gain.value = hertz * 0.006;
  vibrato.connect(depth).connect(tone.frequency);
  const envelope = context.createGain();
  envelope.gain.setValueAtTime(0, when);
  envelope.gain.linearRampToValueAtTime(0.18, when + 0.25);
  envelope.gain.setValueAtTime(0.18, when + duration - 0.3);
  envelope.gain.linearRampToValueAtTime(0, when + duration);
  tone.connect(envelope);
  connectVoice(envelope);
  for (const node of [tone, vibrato]) {
    node.start(when);
    node.stop(when + duration + 0.1);
  }
}

function playBell(hertz, when) {
  const { context } = audio;
  for (const [ratio, level] of [[1, 0.12], [2.76, 0.05], [5.4, 0.025]]) {
    const tone = context.createOscillator();
    tone.type = "sine";
    tone.frequency.value = hertz * ratio;
    const envelope = context.createGain();
    envelope.gain.setValueAtTime(level, when);
    envelope.gain.exponentialRampToValueAtTime(0.0001, when + 4);
    tone.connect(envelope);
    connectVoice(envelope);
    tone.start(when);
    tone.stop(when + 4.1);
  }
}

function startRain() {
  const { context } = audio;
  const length = context.sampleRate * 4;
  const buffer = context.createBuffer(1, length, context.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < length; i++) data[i] = Math.random() * 2 - 1;
  rainSource = context.createBufferSource();
  rainSource.buffer = buffer;
  rainSource.loop = true;
  // Soft, muffled rain: only the low part of the noise, very quiet, slowly getting louder and softer.
  const filter = context.createBiquadFilter();
  filter.type = "lowpass";
  filter.frequency.value = 700;
  const level = connectVoice(filter, 0.012);
  const swell = context.createOscillator();
  swell.frequency.value = 0.07;
  const swellDepth = context.createGain();
  swellDepth.gain.value = 0.005;
  swell.connect(swellDepth).connect(level.gain);
  rainSource.connect(filter);
  rainSource.start();
  swell.start();
}

// Melodies wander step by step along the scale, with pauses between phrases.
let melodyStep = 5;
let phraseLeft = 0;

function nextStep(range) {
  melodyStep += [-2, -1, -1, 0, 1, 1, 2][Math.floor(Math.random() * 7)];
  melodyStep = Math.max(range[0], Math.min(range[1], melodyStep));
  return melodyStep;
}

function scheduleMusic(track) {
  const now = audio.context.currentTime + 0.1;
  let wait;
  if (phraseLeft <= 0) {
    phraseLeft = 4 + Math.floor(Math.random() * 5);
    wait = 1.5 + Math.random() * 2; // a breath between phrases
  } else {
    phraseLeft -= 1;
    if (track === "guqin") {
      const step = nextStep([0, 12]);
      playPluck(frequency(step, 0), now);
      if (Math.random() < 0.2) playPluck(frequency(step - 5, 0), now + 0.02, 0.35); // the same note an octave lower
      wait = [0.5, 0.75, 1, 1.5][Math.floor(Math.random() * 4)];
    } else if (track === "flute") {
      const duration = [0.8, 1.2, 1.6, 2.4][Math.floor(Math.random() * 4)];
      playFlute(frequency(nextStep([5, 14]), 0), now, duration);
      if (Math.random() < 0.15) playPluck(frequency(0, -1), now, 0.3); // a low note underneath
      wait = duration;
    } else {
      playBell(frequency(nextStep([3, 10]), 0), now);
      wait = 1.8 + Math.random() * 2.2;
    }
  }
  musicTimer = setTimeout(() => scheduleMusic(track), wait * 1000);
}

function stopMusic() {
  clearTimeout(musicTimer);
  musicTimer = null;
  if (rainSource) {
    rainSource.stop();
    rainSource = null;
  }
  if (audio) audio.master.gain.setTargetAtTime(0, audio.context.currentTime, 0.3);
}

function startMusic() {
  const settings = musicSettings();
  stopMusic();
  if (!settings.on) return;
  setUpAudio();
  audio.context.resume();
  audio.master.gain.cancelScheduledValues(audio.context.currentTime);
  audio.master.gain.setTargetAtTime(settings.volume * 0.8, audio.context.currentTime, 0.3);
  phraseLeft = 0;
  if (settings.track === "rain") startRain();
  scheduleMusic(settings.track);
}

function setMusicVolume(volume) {
  if (audio && musicTimer) audio.master.gain.setTargetAtTime(volume * 0.8, audio.context.currentTime, 0.1);
}
