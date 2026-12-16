import * as T from "three";
import type { Part } from "./garmentModel";

function surface(
  w: number,
  h: number,
  point: (u: number, v: number) => number[],
) {
  const mesh = new T.PlaneGeometry(1, 1, w, h);
  const pos = mesh.getAttribute("position");
  const uv = mesh.getAttribute("uv");
  for (let j = 0; j <= h; j++)
    for (let i = 0; i <= w; i++) {
      const u = i / w,
        v = j / h,
        k = j * (w + 1) + i;
      const [x, y, z] = point(u, v);
      pos.setXYZ(k, x, y, z);
      uv.setXY(k, u, v);
    }
  mesh.computeVertexNormals();
  return mesh;
}

// Curved torso and two tapering tubes. The print follows the same surface
// samples as the torso to avoid intersections at the sides.
export function demo(): Part[] {
  const parts: Part[] = [];
  function add(
    name: string,
    mesh: T.BufferGeometry,
    color: string,
    print = false,
  ) {
    parts.push({
      name,
      mesh,
      sets: print ? [mesh.getAttribute("uv") as T.BufferAttribute] : [],
      color: new T.Color(color),
      roughness: 0.92,
      metalness: 0,
      opacity: 1,
    });
  }
  const fabric = "#efedf5";
  const torso = (u: number, v: number) => {
    const a = (u - 0.5) * Math.PI * 2;
    const x = Math.sin(a),
      z = Math.cos(a);
    const neckline = Math.max(0, 1 - (x / 0.4) ** 2) ** 0.58;
    const chest = 0.72 + 0.055 * Math.cos(v * 5) + 0.065 * v;
    const folds =
      (0.009 * Math.cos(a * 21 + v * 2) + 0.014 * Math.sin(a * 13 - v * 5)) *
      (0.3 + v);
    return [
      (chest + folds) * x,
      1.08 -
        2.22 * v -
        (0.21 * Math.abs(x) ** 1.8 + neckline * (0.18 + 0.095 * z)) *
          (1 - v) ** 5 +
        0.018 * Math.sin(a * 7) * v ** 7,
      (0.3 + 0.04 * Math.sin(v * 7) + folds) * z,
    ];
  };
  add(
    "Painel frontal",
    surface(20, 26, (u, v) => torso((38 + u * 20) / 96, (16 + v * 26) / 64)),
    fabric,
    true,
  );
  add("Corpo", surface(96, 64, torso), fabric);
  for (const side of [-1, 1]) {
    const tube = (u: number, v: number) => {
      const a = 2 * Math.PI * u,
        r = 0.305 - 0.065 * v;
      return [
        side * (0.61 + 0.6 * v + Math.cos(a) * r * 0.66),
        0.655 - v * 0.54 + Math.cos(a) * r * 0.76,
        Math.sin(a) * r,
      ];
    };
    add("Manga", surface(48, 20, tube), fabric);
    add(
      "Acabamento",
      surface(48, 2, (u, v) => tube(u, 1 + v * 0.052)),
      "#dad7e1",
    );
  }
  add(
    "Gola",
    surface(14, 4, (u, v) => {
      const [x, y, z] = torso((41 + u * 14) / 96, (v * 4) / 64);
      return [x * 1.007, y + 0.003, z * 1.018];
    }),
    "#d2d0dc",
  );
  return parts;
}

export const channels = ["RGBA", "R", "G", "B", "A"] as const;
export function isolate(pixels: Uint8ClampedArray, channel: number) {
  if (channel === 0) return;
  for (let i = 0; i < pixels.length; i += 4) {
    pixels[i] = pixels[i + 1] = pixels[i + 2] = pixels[i + channel - 1];
    pixels[i + 3] = 255;
  }
}

export function chart() {
  const c = document.createElement("canvas");
  c.width = c.height = 1024;
  const x = c.getContext("2d")!;
  const spectrum = x.createLinearGradient(0, 0, 1024, 0);
  ["#f04", "#ff0", "#0f8", "#0ef", "#50f"].forEach((color, i) =>
    spectrum.addColorStop(i / 4, color),
  );
  x.fillStyle = spectrum;
  x.fillRect(0, 0, 1024, 1024);
  x.fillStyle = "#160e32";
  x.fillRect(16, 16, 992, 992);
  x.fillStyle = spectrum;
  x.fillRect(32, 690, 960, 95);
  x.font = "bold 123px Arial";
  x.textAlign = "center";
  x.fillStyle = "white";
  x.fillText("M&M TEST 001", 512, 490, 930);
  x.font = "bold 46px Arial";
  x.fillText("↑ TOPO", 512, 90);
  x.fillText("E • 01", 110, 90);
  x.fillText("02 • D", 913, 90);
  ["#f00", "#0f0", "#00f", "#000", "#fff"].forEach((color, i) => {
    x.fillStyle = color;
    x.fillRect(32 + 192 * i, 140, 192, 215);
  });
  for (let i = 0; i < 60; i++)
    for (let j = 0; j < 6; j++) {
      x.fillStyle = (i + j) % 2 ? "#fff" : "#000";
      x.fillRect(32 + i * 16, 535 + j * 16, 16, 16);
    }
  for (let i = 0; i < 960; i += 4) {
    x.fillStyle = "white";
    x.fillRect(32 + i, 641, 2, 32);
  }
  x.clearRect(32, 800, 960, 190);
  const fade = x.createLinearGradient(32, 0, 992, 0);
  fade.addColorStop(0, "#fff0");
  fade.addColorStop(1, "#fff");
  x.fillStyle = fade;
  x.fillRect(32, 800, 960, 190);
  return c.toDataURL();
}
