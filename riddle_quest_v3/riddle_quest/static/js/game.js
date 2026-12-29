// All sounds are generated with the Web Audio API, so there are no audio files.
const prefs = { muted: false, musicOn: true, music: 0.4, fxOn: true, fx: 0.6 };
try { Object.assign(prefs, JSON.parse(localStorage.getItem("audio"))); } catch (e) {}

// Each world: soft chords (Hz) and how long each chord lasts (ms).
const C = [262, 330, 392], F = [175, 220, 262], G = [196, 247, 294];
const Am = [220, 262, 330], Dm = [147, 175, 220], Em = [165, 196, 247];
const THEMES = {
  home:     { chords: [C, Am, F, G], beat: 4000 },
  jungle:   { chords: [C, F, C, G], beat: 3200 },
  ocean:    { chords: [F, C, Dm, Am], beat: 4500, noise: true },
  castle:   { chords: [Am, Dm, Am, Em], beat: 4500 },
  space:    { chords: [C, Em, F, Am], beat: 5000 },
  library:  { chords: [F, Am, Dm, C], beat: 4000 },
  guardian: { chords: [Dm, Am, G, Am], beat: 3000 },
};
// Effects: a short list of notes played one after another.
const EFFECTS = {
  click: [600], correct: [523, 659, 784], wrong: [330, 262], hint: [880, 1175],
  unlock: [392, 523, 659, 1047], badge: [784, 988, 1319],
  victory: [523, 659, 784, 1047, 784, 1047, 1319],
};
let audio, musicGain, fxGain, timer, waves, playing;

function applyVolume() {
  if (!audio) return;
  musicGain.gain.value = !prefs.muted && prefs.musicOn ? prefs.music : 0;
  fxGain.gain.value = !prefs.muted && prefs.fxOn ? prefs.fx : 0;
}
function savePrefs() {
  try { localStorage.setItem("audio", JSON.stringify(prefs)); } catch (e) {}
  applyVolume();
}
function tone(freq, start, length, wave, out, level, attack = 0.02) {
  const osc = audio.createOscillator(), gain = audio.createGain();
  const t = audio.currentTime + start;
  osc.type = wave;
  osc.frequency.value = freq;
  gain.gain.setValueAtTime(0.001, t);
  gain.gain.exponentialRampToValueAtTime(level, t + attack);
  gain.gain.exponentialRampToValueAtTime(0.001, t + length);
  osc.connect(gain).connect(out);
  osc.start(t);
  osc.stop(t + length);
}
function effect(name, delay = 0) {
  if (!audio) return;
  EFFECTS[name].forEach((f, i) => tone(f, delay + i * 0.11, 0.18, "sine", fxGain, 0.2));
}
function startMusic() {
  const name = document.body.classList[0];
  if (!audio || name === playing) return;
  playing = name;
  clearInterval(timer);
  if (waves) { waves.stop(); waves = null; }
  const theme = THEMES[name] || THEMES.home;
  let step = 0;
  const playChord = () => {
    if (audio.state !== "running") return;
    const chord = theme.chords[step++ % theme.chords.length];
    const length = theme.beat / 1000 + 1;
    chord.forEach(f => tone(f, 0, length, "sine", musicGain, 0.07, 1.2));
    // one gentle bell note on top
    tone(chord[step % 3] * 2, 1, 1.8, "sine", musicGain, 0.035, 0.1);
  };
  playChord();
  timer = setInterval(playChord, theme.beat);
  if (theme.noise) {  // soft underwater rumble
    const buffer = audio.createBuffer(1, audio.sampleRate * 2, audio.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    const filter = audio.createBiquadFilter();
    filter.frequency.value = 300;
    waves = audio.createBufferSource();
    waves.buffer = buffer;
    waves.loop = true;
    waves.connect(filter).connect(musicGain);
    waves.start();
  }
}
// Browsers only allow sound after the player clicks or types.
function unlockAudio() {
  if (!audio) {
    audio = new AudioContext();
    musicGain = audio.createGain();
    fxGain = audio.createGain();
    musicGain.connect(audio.destination);
    fxGain.connect(audio.destination);
    applyVolume();
  }
  audio.resume();
  startMusic();
}
document.addEventListener("pointerdown", unlockAudio);
document.addEventListener("keydown", unlockAudio);

function confetti() {
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches ||
    document.body.classList.contains("still");
  if (calm || !document.querySelector("[data-confetti]")) return;
  const colours = ["#ffd56a", "#b58cff", "#3fc8ff", "#ff8aa0", "#6dffb0"];
  for (let i = 0; i < 70; i++) {
    const bit = document.createElement("span");
    bit.className = "confetti";
    bit.style.left = Math.random() * 100 + "vw";
    bit.style.background = colours[i % colours.length];
    bit.style.animationDelay = Math.random() * 1.5 + "s";
    bit.addEventListener("animationend", () => bit.remove());
    document.body.append(bit);
  }
}

// Runs every time a page is shown.
function setup(hint) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "mute";
  const label = () => button.textContent = prefs.muted ? "🔇 Unmute" : "🔊 Mute";
  button.onclick = () => { prefs.muted = !prefs.muted; savePrefs(); label(); };
  label();
  document.querySelector("nav").append(button);

  document.querySelectorAll("[data-audio]").forEach(input => {
    const key = input.dataset.audio;
    const prop = input.type === "checkbox" ? "checked" : "value";
    input[prop] = prefs[key];
    input.oninput = () => {
      prefs[key] = input.type === "checkbox" ? input.checked : Number(input.value);
      savePrefs();
    };
  });
  confetti();
  startMusic();

  // One main effect at a time; an achievement follows it.
  if (document.querySelector(".portal[data-confetti]")) effect("victory");
  else if (document.querySelector(".stage")) effect("unlock");
  else if (document.querySelector(".msg.good")) effect("correct");
  else if (document.querySelector(".msg.bad")) effect("wrong");
  else if (hint) effect("hint");
  if (document.querySelector(".msg.badge")) effect("badge", 0.9);
}

// Swap pages without reloading, so the music and sounds keep working.
let busy = false;
async function visit(url, options) {
  if (busy) return;
  busy = true;
  try {
    const response = await fetch(url, options);
    const page = new DOMParser().parseFromString(await response.text(), "text/html");
    document.body.className = page.body.className;
    document.body.innerHTML = page.body.innerHTML;
    history.pushState(null, "", response.url);
    scrollTo(0, 0);
    setup(url.includes("use_hint"));
    document.querySelector("[autofocus]")?.focus();
  } catch (e) {
    location.reload();
  }
  busy = false;
}
document.addEventListener("click", event => {
  const item = event.target.closest("a, button");
  if (!item) return;
  effect("click");
  if (item.tagName === "A" && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
    event.preventDefault();
    visit(item.href);
  }
});
document.addEventListener("submit", event => {
  event.preventDefault();
  const form = event.target, button = event.submitter;
  const url = button?.getAttribute("formaction") || form.getAttribute("action") || location.href;
  const data = new FormData(form);
  if (button?.name) data.append(button.name, button.value);
  visit(url, { method: "POST", body: new URLSearchParams(data) });
});
// Parallax: the scenery moves a little with the mouse.
document.addEventListener("pointermove", event => {
  if (document.body.classList.contains("still")) return;
  const shift = (event.clientX / innerWidth - 0.5) * -24;
  document.body.style.setProperty("--shift", shift + "px");
});
addEventListener("popstate", () => location.reload());
setup();
