"use strict";
const el = (id) => document.getElementById(id);
const rate = 22050,
  seconds = 16;
const waves = new Map();
function compose(index) {
  if (waves.has(index)) return waves.get(index);
  const size = seconds * rate;
  const data = new ArrayBuffer(44 + size * 2),
    v = new DataView(data);
  const ascii = (i, s) =>
    [...s].forEach((c, k) => v.setUint8(i + k, c.charCodeAt(0)));
  const u16 = (i, n) => v.setUint16(i, n, true),
    u32 = (i, n) => v.setUint32(i, n, true);
  ascii(0, "RIFF");
  u32(4, data.byteLength - 8);
  ascii(8, "WAVEfmt ");
  u32(16, 16);
  u16(20, 1);
  u16(22, 1);
  u32(24, rate);
  u32(28, rate * 2);
  u16(32, 2);
  u16(34, 16);
  ascii(36, "data");
  u32(40, size * 2);
  const mix = new Float32Array(size);
  const tau = 2 * Math.PI;
  function note(start, len, key, vol, decay) {
    let freq = tau * 440 * 2 ** ((key + collection[index].shift - 69) / 12);
    for (
      let n = 0, at = Math.round(start * rate);
      n < len * rate && at + n < size;
      n++
    ) {
      const t = n / rate;
      const env =
        Math.min(1, t / 0.014, (len - t) / 0.07) * Math.exp(-t * decay);
      mix[at + n] +=
        vol *
        env *
        (Math.sin(freq * t) +
          0.21 * Math.sin(freq * 2.003 * t) +
          0.1 * Math.sin(freq * 3 * t));
    }
  }
  const keys = [
    [48, 52, 55, 59],
    [45, 48, 52, 55],
    [41, 45, 48, 52],
    [43, 47, 50, 55],
  ];
  const patterns = [
    [0, 2, 1, 3, 2, 1, 2, 3],
    [2, 1, 3, 1, 2, 0, 3, 2],
    [0, 1, 2, 1, 3, 2, 0, 1],
  ];
  for (let bar = 0; bar < 8; bar++) {
    const base = bar * 2,
      chord = keys[(bar + index) % 4];
    chord.forEach((k) => note(base, 2, k, 0.063, 0.36));
    for (let step = 0; step < 8; step++) {
      let at = base + step / 4;
      note(
        at,
        0.44,
        chord[patterns[index][step]] + (bar >= 4 && step === 6 ? 24 : 12),
        0.114,
        5,
      );
      if (step % 2 === 0) {
        note(at, 0.42, chord[0] - 12, 0.17, 1.2);
        for (let i = 0; i < rate * 0.21; i++) {
          const t = i / rate;
          mix[Math.round(at * rate) + i] +=
            0.26 *
            Math.sin(tau * (52 * t + 2.8 * (1 - Math.exp(-33 * t)))) *
            Math.exp(-20 * t);
        }
      } else note(at, 0.095, 97, 0.019, 27);
    }
  }
  for (let i = 0; i < size; i++)
    v.setInt16(
      44 + i * 2,
      Math.round(
        30500 * Math.tanh(mix[i]) * Math.min(1, i / 500, (size - 1 - i) / 8500),
      ),
      true,
    );
  waves.set(index, data);
  return data;
}

let index = 0,
  phone = false,
  screen = "lock",
  player,
  source,
  started = 0,
  position = 0,
  animation,
  requestId = 0;
function progress(value) {
  position = Math.min(seconds, Math.max(0, value));
  el("seek").value = String(position);
  el("time").textContent = "0:" + String(Math.floor(position)).padStart(2, "0");
}
function stop(reset = false) {
  requestId++;
  cancelAnimationFrame(animation);
  if (source) {
    progress(player.currentTime - started);
    source.onended = null;
    source.stop();
    source.disconnect();
    source = null;
  }
  if (reset) progress(0);
  el("play").textContent = "Ouvir";
}
async function play() {
  const current = ++requestId;
  try {
    player ??= new AudioContext();
    await player.resume();
    const buffer = await player.decodeAudioData(compose(index).slice(0));
    if (requestId !== current || phone) return;
    if (position >= seconds) progress(0);
    source = player.createBufferSource();
    source.buffer = buffer;
    source.connect(player.destination);
    started = player.currentTime - position;
    source.onended = () => {
      if (current === requestId) select((index + 1) % collection.length, true);
    };
    source.start(0, position);
    el("play").textContent = "Pausar";
    function tick() {
      if (current !== requestId) return;
      progress(player.currentTime - started);
      animation = requestAnimationFrame(tick);
    }
    tick();
  } catch {
    if (current === requestId) {
      stop();
      el("notice").textContent =
        "Áudio indisponível. Você ainda pode baixar o WAV.";
    }
  }
}
function view(mode) {
  screen = mode;
  el("clock").hidden = mode !== "lock";
  el("apps").hidden = mode !== "home";
  for (const id of ["lock", "home", "clean"])
    el(id).setAttribute("aria-pressed", String(id === mode));
}
function select(i, resume = false) {
  stop(true);
  index = i;
  const item = collection[index];
  el("title").textContent = phone ? "M&M Phone" : "M&M FM";
  el("kind").textContent = phone
    ? "PRÉVIA DO CELULAR"
    : "CAPA · 0" + (index + 1) + " / 03";
  el("eyebrow").textContent = phone
    ? "Fase 2 · Papel de parede"
    : "Fase 1 · Playlist de teste";
  el("desc").textContent = phone
    ? "Escolha a composição e confira o espaço para relógio e ícones. O PNG contém apenas a arte."
    : "Três vinhetas instrumentais originais. A próxima faixa toca automaticamente. Cada capa tem uma composição diferente.";
  el("png").textContent = phone ? "Baixar fundo PNG" : "Baixar capa PNG";
  el("notice").textContent = phone
    ? "Formatos ilustrativos. Não há conversão para TT62 nem suporte confirmado ao celular do jogo."
    : "Arte quadrada de 1024 px. A prévia menor representa o seletor de rádio. A compatibilidade no PS5 ainda precisa ser comprovada.";
  for (const id of ["sleeve", "transport", "samples", "wav"])
    el(id).hidden = phone;
  for (const id of ["frame", "screens", "formats"]) el(id).hidden = !phone;
  for (const id of ["phone", "fm"])
    el(id).setAttribute(
      "aria-pressed",
      String(id === (phone ? "phone" : "fm")),
    );
  [...el("list").children].forEach((b, j) => {
    b.setAttribute("aria-pressed", String(j === index));
    b.querySelector("small").textContent = phone
      ? [
          "Dupla · dourado e turquesa",
          "Solo · coral e âmbar",
          "Solo · violeta e azul",
        ][j]
      : collection[j].style;
    b.querySelector("em").textContent = phone ? "0" + (j + 1) : "0:16";
  });
  if (phone) {
    el("wall").height = Number(el("ratio").value);
    el("wall").width = el("wall").height === 1024 ? 512 : 1080;
    paint(el("wall"), index, true);
    el("wall").setAttribute("aria-label", "Papel de parede " + item.name);
    view(screen);
  } else {
    paint(el("cover"), index, false);
    el("cover").setAttribute("aria-label", "Capa " + item.name);
    reduceCover(el("cover"), el("small"));
    reduceCover(el("small"), el("tiny"));
    if (resume) play();
  }
}
function download(blob, name) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
collection.forEach((t, j) => {
  const button = document.createElement("button"),
    canvas = document.createElement("canvas");
  canvas.width = canvas.height = 160;
  paint(canvas, j, false);
  const label = document.createElement("span");
  label.textContent = t.name;
  label.append(document.createElement("small"));
  button.append(canvas, label, document.createElement("em"));
  button.onclick = () => select(j, !!source);
  el("list").append(button);
});
for (const icon of ["☎", "✉", "♫", "◎"]) {
  const s = document.createElement("span");
  s.textContent = icon;
  el("apps").append(s);
}
el("play").onclick = () => (source ? stop() : play());
el("back").onclick = () => select((index + 2) % 3, !!source);
el("next").onclick = () => select((index + 1) % 3, !!source);
el("seek").oninput = () => {
  const v = Number(el("seek").value),
    resume = !!source;
  stop();
  if (v >= seconds && resume)
    return select((index + 1) % collection.length, true);
  progress(v);
  if (resume) play();
};
el("ratio").onchange = () => select(index);
for (const id of ["lock", "home", "clean"]) el(id).onclick = () => view(id);
el("png").onclick = () => {
  const canvas = el(phone ? "wall" : "cover");
  const name = phone
    ? "mm-" + collection[index].slug + "-" + canvas.height + ".png"
    : "cover.png";
  canvas.toBlob((blob) => {
    if (blob) download(blob, name);
  }, "image/png");
};
el("wav").onclick = () =>
  download(
    new Blob([compose(index)], { type: "audio/wav" }),
    "mm-" + collection[index].slug + ".wav",
  );
function page() {
  phone = location.hash === "#phone";
  select(index);
}
el("fm").onclick = () => (location.hash = "fm");
el("phone").onclick = () => (location.hash = "phone");
window.addEventListener("hashchange", page);
window.addEventListener("pagehide", () => stop(true));
page();
