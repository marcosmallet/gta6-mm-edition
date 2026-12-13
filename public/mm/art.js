"use strict";
const collection = [
  {
    name: "Duas estrelas",
    slug: "dupla",
    style: "Synth pop",
    sky: ["#291658", "#be366f", "#ff9165", "#ffdb82"],
    deep: "#1a103e",
    light: "#63f9ec",
    hot: "#ffe779",
    shift: 0,
  },
  {
    name: "Sol de verão",
    slug: "sol",
    style: "Pop tropical",
    sky: ["#5e1248", "#f04979", "#ff9256", "#ffe58b"],
    deep: "#42113c",
    light: "#ffe98b",
    hot: "#ff89ba",
    shift: 5,
  },
  {
    name: "Mar de neon",
    slug: "mar",
    style: "Eletrônica",
    sky: ["#090e44", "#4432a1", "#0789aa", "#64f2df"],
    deep: "#0b1541",
    light: "#65ffdc",
    hot: "#ff86d8",
    shift: 7,
  },
];

function paint(canvas, index, phone) {
  const c = canvas.getContext("2d"),
    t = collection[index],
    h = (1024 * canvas.height) / canvas.width;
  const horizon = h * (phone ? 0.64 : 0.69);
  let seed = 413 + index;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  c.setTransform(canvas.width / 1024, 0, 0, canvas.width / 1024, 0, 0);
  const box = (x, y, w, d, color) => {
    c.fillStyle = color;
    c.fillRect(x, y, w, d);
  };
  const disc = (x, y, r, color) => {
    c.fillStyle = color;
    c.beginPath();
    c.arc(x, y, r, 0, Math.PI * 2);
    c.fill();
  };
  function fade(y, y2, colors) {
    const g = c.createLinearGradient(0, y, 0, y2);
    colors.forEach((v, i) => g.addColorStop(i / (colors.length - 1), v));
    return g;
  }
  function text(label, y, size, color, weight = 900) {
    c.fillStyle = color;
    c.font = weight + " " + size + "px Arial, sans-serif";
    c.textAlign = "center";
    c.fillText(label, 512, y, 925);
  }
  box(0, 0, 1024, h, fade(0, horizon, t.sky));
  for (let i = 0; i < 125; i++)
    disc(rand() * 1024, rand() * horizon * 0.77, rand() * 2.4, "#fff7d9a6");
  for (let i = 0; i < 15; i++) {
    const x = rand() * 1200 - 100,
      y = horizon - 40 - rand() * 214;
    box(x, y, rand() * 230, 2 + rand() * 8, "#fff5d844");
  }
  const center = horizon - 191;
  function sun(x, r, color) {
    c.save();
    c.shadowColor = color;
    c.shadowBlur = 24;
    disc(x, center, r, color);
    c.restore();
    for (let i = 0; i < 5; i++) {
      const y = r * (0.15 + 0.16 * i),
        half = Math.sqrt(r * r - y * y);
      box(x - half, center + y, 2 * half, 3 + i * 1.55, t.deep + "52");
    }
  }
  if (!index) {
    sun(355, 141, t.hot);
    sun(669, 141, t.light);
  } else {
    sun(512, 192, index === 1 ? t.light : t.hot);
    disc(754, center - 147, 30, index === 1 ? t.hot : t.light);
  }
  for (let layer = 0; layer < 2; layer++) {
    for (let x = -15; x < 1030;) {
      const w = 21 + rand() * 57,
        b = 24 + rand() * (Math.abs(512 - x) * 0.4 + 40);
      box(x, horizon - b, w, b + 1, layer ? t.deep : t.deep + "88");
      if (rand() > 0.75) box(x + w * 0.5, horizon - b - 27, 3, 28, t.deep);
      for (let j = 12; j < b; j += 14)
        for (let k = 6; k < w - 7; k += 12)
          if (rand() > 0.65) box(x + k, horizon - b + j, 5, 3, t.hot + "c4");
      x += w + rand() * 6;
    }
  }
  box(
    0,
    horizon,
    1024,
    h - horizon,
    fade(horizon, h, [t.light, t.sky[1], t.deep, t.deep]),
  );
  for (let j = 0; j < 410; j++) {
    const y = rand(),
      x = rand() * 1024;
    box(
      x,
      horizon + y * (h - horizon),
      rand() * 94 + 6,
      1 + rand() * 5,
      (rand() > 0.6 ? t.hot : t.deep) + "68",
    );
  }
  function palm(x, y, s, side) {
    c.save();
    c.translate(x, y);
    c.scale(side * s, s);
    c.fillStyle = t.deep;
    c.beginPath();
    c.moveTo(-12, 440);
    c.quadraticCurveTo(77, 215, 17, 0);
    c.lineTo(0, 0);
    c.quadraticCurveTo(41, 226, -56, 440);
    c.fill();
    for (let i = 0; i < 11; i++) {
      c.save();
      c.rotate(-3.55 + i * 0.382);
      const l = 134 + rand() * 99;
      c.beginPath();
      c.moveTo(0, 0);
      c.quadraticCurveTo(l * 0.48, -58, l, 36);
      for (let k = 18; k > 0; k--) {
        const a = k / 19,
          b = 36 * a * a - 56 * a * (1 - a);
        c.lineTo(l * a, b + Math.sin(a * Math.PI) * 35);
        c.lineTo(l * a - 1, b);
      }
      c.fill();
      c.restore();
    }
    c.restore();
  }
  palm(75, horizon - 306, 1.1, 1);
  palm(935, horizon - 234, 0.85, -1);
  if (phone) {
    palm(39, horizon + 115, 1.85, 1);
    palm(1005, horizon + 210, 1.4, -1);
  }
  if (!phone) {
    text("M&M", 217, 225, "#fff8ee");
    text("F   M", 302, 82, t.light);
    box(275, 268, 104, 6, t.light);
    box(645, 268, 104, 6, t.light);
    box(0, 855, 1024, 169, t.deep);
    text("TEST 001", 951, 85, "#fff8ee");
    text(
      "0" + (index + 1) + "   /   " + t.name.toUpperCase(),
      997,
      28,
      t.light,
      700,
    );
  } else {
    text("M&M", center - 285, 157, "#fff9ec");
    text("T E S T   0 0 1", center - 223, 40, t.light);
  }
}
function reduceCover(src, dest) {
  const ctx = dest.getContext("2d"),
    n = dest.width;
  const size = Math.min(src.width, src.height);
  const pix = src
    .getContext("2d")
    .getImageData(
      Math.floor((src.width - size) / 2),
      Math.floor((src.height - size) / 2),
      size,
      size,
    ).data;
  const result = ctx.createImageData(n, n);
  for (let y = 0; y < n; y++)
    for (let x = 0; x < n; x++) {
      const a = Math.floor((x * size) / n),
        b = Math.floor((y * size) / n);
      const right = Math.max(a + 1, Math.floor(((x + 1) * size) / n)),
        bottom = Math.max(b + 1, Math.floor(((y + 1) * size) / n));
      const sums = [0, 0, 0, 0];
      for (let j = b; j < bottom; j++)
        for (let i = a; i < right; i++)
          for (let k = 0; k < 4; k++) sums[k] += pix[(j * size + i) * 4 + k];
      for (let k = 0; k < 4; k++)
        result.data[(y * n + x) * 4 + k] = Math.floor(
          sums[k] / ((right - a) * (bottom - b)),
        );
    }
  ctx.putImageData(result, 0, 0);
}
