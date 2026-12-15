// Stone sounds, made in the browser like the music: a wooden "tak" when a stone lands, and a soft rattle
// when it captures, like captured stones dropped into the bowl lid. No sound files, so no licence to check.
// Every board is drawn by drawBoard, which calls noticeBoardChange, so every way of playing gets the sound.

const STONE_SOUNDS_KEY = "gomind.stoneSounds";
const NEXT_STONE_DELAY_MS = 260; // when one drawing shows two new stones (a move and its answer), the second clicks after this
const RATTLE_DELAY_MS = 90;

let stoneAudio = null;
const boardsSeen = new Map(); // container id → the grid it showed last

function stoneSoundsOn() {
  try {
    return localStorage.getItem(STONE_SOUNDS_KEY) !== "off";
  } catch (error) {
    return true;
  }
}

function setStoneSoundsOn(on) {
  try {
    localStorage.setItem(STONE_SOUNDS_KEY, on ? "on" : "off");
  } catch (error) {
    // Without storage the choice lasts until the page is reloaded.
  }
}

// Compare a board with what it showed last time. One or two new stones (a move, or a move and its answer)
// make sounds; anything bigger is a new position (a new problem, a loaded game) and stays silent.
function noticeBoardChange(containerId, grid) {
  const before = boardsSeen.get(containerId);
  boardsSeen.set(containerId, grid.map((row) => [...row]));
  if (!before || before.length !== grid.length) return;
  const added = [];
  let removed = 0;
  for (let y = 0; y < grid.length; y++) {
    for (let x = 0; x < grid.length; x++) {
      if (before[y][x] === grid[y][x]) continue;
      if (before[y][x] === ".") added.push(grid[y][x]);
      else if (grid[y][x] === ".") removed += 1;
      else return; // a stone changed colour: not a move
    }
  }
  if (added.length === 0 || added.length > 2 || (added.length === 2 && added[0] === added[1])) return;
  added.forEach((color, index) => setTimeout(() => stoneSound("place"), index * NEXT_STONE_DELAY_MS));
  if (removed > 0) setTimeout(() => stoneSound("capture"), (added.length - 1) * NEXT_STONE_DELAY_MS + RATTLE_DELAY_MS);
}

function stoneSound(kind) {
  if (!stoneSoundsOn()) return;
  const context = stoneAudioContext();
  if (!context) return;
  const now = context.currentTime;
  if (kind === "place") {
    woodTap(context, now, 1);
  } else {
    // Five to seven small stones landing on each other, each one quieter and higher.
    const count = 5 + Math.floor(Math.random() * 3);
    let time = now;
    for (let index = 0; index < count; index++) {
      time += 0.03 + Math.random() * 0.06;
      stoneTick(context, time, 1.2 * (1 - index / (count + 2)));
    }
  }
}

function stoneAudioContext() {
  if (!window.AudioContext) return null;
  if (!stoneAudio) {
    const context = new AudioContext();
    const length = Math.floor(context.sampleRate * 0.25);
    const noise = context.createBuffer(1, length, context.sampleRate);
    const data = noise.getChannelData(0);
    for (let i = 0; i < length; i++) data[i] = Math.random() * 2 - 1;
    stoneAudio = { context, noise };
  }
  if (stoneAudio.context.state === "suspended") stoneAudio.context.resume();
  return stoneAudio.context;
}

// A stone on a wooden board: a sharp click of noise through a woody resonance, over a short low knock.
function woodTap(context, time, loudness) {
  const click = context.createBufferSource();
  click.buffer = stoneAudio.noise;
  const body = context.createBiquadFilter();
  body.type = "bandpass";
  body.frequency.value = 1700;
  body.Q.value = 6;
  const clickGain = context.createGain();
  clickGain.gain.setValueAtTime(0.9 * loudness, time);
  clickGain.gain.exponentialRampToValueAtTime(0.001, time + 0.05);
  click.connect(body).connect(clickGain).connect(context.destination);
  click.start(time);
  click.stop(time + 0.06);

  const knock = context.createOscillator();
  knock.type = "sine";
  knock.frequency.setValueAtTime(240, time);
  knock.frequency.exponentialRampToValueAtTime(140, time + 0.08);
  const knockGain = context.createGain();
  knockGain.gain.setValueAtTime(0.35 * loudness, time);
  knockGain.gain.exponentialRampToValueAtTime(0.001, time + 0.09);
  knock.connect(knockGain).connect(context.destination);
  knock.start(time);
  knock.stop(time + 0.1);
}

// One small stone hitting another: a bright, very short click.
function stoneTick(context, time, loudness) {
  const tick = context.createBufferSource();
  tick.buffer = stoneAudio.noise;
  const ring = context.createBiquadFilter();
  ring.type = "bandpass";
  ring.frequency.value = 3200 + Math.random() * 1600;
  ring.Q.value = 9;
  const gain = context.createGain();
  gain.gain.setValueAtTime(loudness, time);
  gain.gain.exponentialRampToValueAtTime(0.001, time + 0.03);
  tick.connect(ring).connect(gain).connect(context.destination);
  tick.start(time);
  tick.stop(time + 0.04);
}
