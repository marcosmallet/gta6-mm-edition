import * as T from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import type { Part } from "./garmentModel";

export function stage(canvas: HTMLCanvasElement, smooth: boolean) {
  const context = canvas.getContext("webgl2", {
    antialias: smooth,
    powerPreference: "low-power",
  });
  if (!context) throw new Error("WebGL 2 indisponível");
  const renderer = new T.WebGLRenderer({ canvas, context, antialias: smooth });
  const camera = new T.PerspectiveCamera(37, 1, 0.01, 100);
  camera.position.set(0, 0, 4.4);
  const controls = new OrbitControls(camera, canvas);
  controls.minDistance = 1.5;
  controls.maxDistance = 12;
  const scene = new T.Scene();
  const sky = new T.HemisphereLight("#fff6f6", "#c3c9ff", 1.6);
  const light = new T.DirectionalLight("#fff8f1", 1.8);
  light.position.set(3, 4, 3);
  const back = new T.DirectionalLight("#e3d7ff", 1.3);
  back.position.set(-3, 0, -3);
  scene.add(sky, light, back);
  const surfaces: T.Mesh<T.BufferGeometry, T.MeshStandardMaterial>[] = [];
  let selected = 0,
    maps: T.CanvasTexture[] = [];
  const originals: T.CanvasTexture[] = [];
  function texture(image?: HTMLCanvasElement, srgb = false) {
    if (!image) return null;
    const cached = originals.find(
      (map) =>
        map.image === image && (map.colorSpace === T.SRGBColorSpace) === srgb,
    );
    if (cached) return cached;
    const map = new T.CanvasTexture(image);
    map.flipY = false;
    map.wrapS = map.wrapT = T.RepeatWrapping;
    if (srgb) map.colorSpace = T.SRGBColorSpace;
    originals.push(map);
    return map;
  }
  const baseMaps: (T.CanvasTexture | null)[] = [];
  function draw() {
    const count = maps.length;
    if (!count) return;
    const w = canvas.clientWidth,
      h = canvas.clientHeight;
    if (!w || !h) return;
    const scale = Math.min(1, 1200 / w, 750 / h);
    const width = Math.floor((w * scale) / count),
      height = Math.floor(h * scale);
    if (canvas.width !== width * count || canvas.height !== height)
      renderer.setSize(width * count, height, false);
    camera.aspect = width / height;
    camera.fov = T.MathUtils.radToDeg(
      2 *
        Math.atan(Math.tan((37 * Math.PI) / 360) / Math.min(1, camera.aspect)),
    );
    camera.updateProjectionMatrix();
    renderer.setScissorTest(true);
    maps.forEach((map, i) => {
      renderer.setViewport(i * width, 0, width, height);
      renderer.setScissor(i * width, 0, width, height);
      surfaces[selected].material.map = map;
      renderer.render(scene, camera);
    });
  }
  const observer = new ResizeObserver(draw);
  observer.observe(canvas);
  controls.addEventListener("change", draw);
  function clear() {
    originals.forEach((map) => map.dispose());
    originals.length = baseMaps.length = 0;
    for (const surface of surfaces) {
      surface.material.dispose();
      surface.geometry.dispose();
      scene.remove(surface);
    }
    surfaces.length = 0;
    maps.forEach((map) => map.dispose());
    maps = [];
  }
  return {
    draw,
    update(
      parts: Part[],
      index: number,
      set: number,
      images: HTMLCanvasElement[],
      color: string,
      intensity: number,
      synthetic: boolean,
    ) {
      selected = index;
      light.intensity = intensity;
      renderer.setClearColor(color);
      if (surfaces[0]?.geometry !== parts[0].mesh) {
        clear();
        for (const p of parts) {
          const packed = texture(p.orm?.image);
          const base = texture(p.base?.image, true);
          baseMaps.push(base);
          const material = new T.MeshStandardMaterial({
            side: T.DoubleSide,
            color: p.color,
            roughness: p.roughness,
            metalness: p.metalness,
            opacity: p.opacity,
            transparent: p.opacity < 1,
            map: base,
            normalMap: texture(p.normal?.image),
            metalnessMap: packed,
            roughnessMap: packed,
            alphaTest: p.cutoff ?? 0,
          });
          const mesh = new T.Mesh(p.mesh, material);
          surfaces.push(mesh);
          scene.add(mesh);
        }
      }
      for (const [i, surface] of surfaces.entries()) {
        const mat = surface.material;
        const active = i === index;
        if (active) surface.geometry.setAttribute("uv1", parts[i].sets[set]);
        if ((mat.map?.channel === 1) !== active) mat.needsUpdate = true;
        mat.transparent = active || mat.opacity < 1;
        mat.depthWrite = !mat.transparent;
        mat.polygonOffset = active && synthetic;
        mat.polygonOffsetFactor = -2;
        mat.polygonOffsetUnits = -3;
        if (!active) mat.map = baseMaps[i];
      }
      if (
        images.length !== maps.length ||
        images.some((image, i) => maps[i].image !== image)
      ) {
        maps.forEach((m) => m.dispose());
        maps = images.map((image) => {
          const map = new T.CanvasTexture(image);
          map.channel = 1;
          map.colorSpace = T.SRGBColorSpace;
          map.flipY = false;
          map.wrapS = map.wrapT = T.RepeatWrapping;
          return map;
        });
      }
      draw();
    },
    pose(angle: number) {
      controls.target.set(0, 0, 0);
      camera.position.set(Math.sin(angle) * 4.4, 0, Math.cos(angle) * 4.4);
      controls.update();
      draw();
    },
    dispose() {
      controls.dispose();
      observer.disconnect();
      clear();
      renderer.dispose();
      renderer.forceContextLoss();
    },
  };
}

export function wire(part: Part, set: number) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1024;
  const ctx = canvas.getContext("2d")!;
  const index = part.mesh.index,
    uv = part.sets[set];
  const count = index?.count ?? uv.count;
  // Accumulate translucent fills so overlapping triangles stand out.
  ctx.fillStyle = "rgba(40,205,232,.16)";
  ctx.strokeStyle = "rgba(62,231,255,.85)";
  ctx.lineWidth = 1.5;
  const lines = new Path2D();
  let fillBudget = 16 * 1024 * 1024;
  let complete = true;
  for (let i = 0; i < count; i += 3) {
    ctx.beginPath();
    let left = 1024,
      right = 0,
      top = 1024,
      bottom = 0;
    for (let j = i; j < i + 3; j++) {
      const k = index ? index.getX(j) : j;
      const x = uv.getX(k) * 1024,
        y = uv.getY(k) * 1024;
      left = Math.min(left, x);
      right = Math.max(right, x);
      top = Math.min(top, y);
      bottom = Math.max(bottom, y);
      if (i === j) {
        ctx.moveTo(x, y);
        lines.moveTo(x, y);
      } else {
        ctx.lineTo(x, y);
        lines.lineTo(x, y);
      }
    }
    ctx.closePath();
    lines.closePath();
    const box = (right - left) * (bottom - top);
    if (box < fillBudget) {
      ctx.fill();
      fillBudget -= box;
    } else complete = false;
  }
  ctx.stroke(lines);
  return { canvas, complete };
}
