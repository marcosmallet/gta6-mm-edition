import { useEffect, useMemo, useRef, useState } from "react";
import { Box, Download, Grid2x2, RotateCcw } from "lucide-react";
import {
  LIMIT,
  readModel,
  decodeMaps,
  uvSummary,
  estimateCoverage,
  type Part,
} from "./garmentModel";
import { chart, demo, isolate, channels } from "./garmentDemo";
import { stage, wire } from "./garmentRender";
import "./garment.css";

type Area = [number, number, number, number];
type Props = { original: string; custom: string; area?: Area };
type Frames = { key: string[]; images: HTMLCanvasElement[] };
const initial = { zoom: 1, x: 0, y: 0 };
async function frame(
  url: string,
  channel: number,
  horizontal: boolean,
  vertical: boolean,
) {
  if (
    !url ||
    !(
      url.startsWith("data:image/png;base64,") ||
      new URL(url, location.href).origin === location.origin
    )
  )
    throw Error("Origem inválida.");
  const image = new Image();
  image.src = url;
  await image.decode();
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1024;
  const context = canvas.getContext("2d")!;
  context.translate(horizontal ? 1024 : 0, vertical ? 1024 : 0);
  context.scale(horizontal ? -1 : 1, vertical ? -1 : 1);
  context.drawImage(image, 0, 0, 1024, 1024);
  if (channel) {
    const data = context.getImageData(0, 0, 1024, 1024);
    isolate(data.data, channel);
    context.putImageData(data, 0, 0);
  }
  return canvas;
}

export default function GarmentPreview({ original, custom, area }: Props) {
  const [parts, setParts] = useState(demo);
  const [filename, setFilename] = useState("");
  const [part, setPart] = useState(0),
    [set, setUv] = useState(0);
  const [tab, setTab] = useState("3D");
  const [mode, setMode] = useState("Personalizada");
  const [channel, setChannel] = useState(0);
  const [flipX, setFlipX] = useState(false),
    [flipY, setFlipY] = useState(false);
  const [smooth, setSmooth] = useState(false),
    [fallback, setFallback] = useState(false);
  const [light, setLight] = useState(1.8),
    [bg, setBg] = useState("#272442");
  const [overlay, setOverlay] = useState(true);
  const [offset, setOffset] = useState(initial);
  const [cursor, setCursor] = useState("");
  const [frames, setFrames] = useState<Frames>();
  const [loading, setLoading] = useState(false);
  const [problem, setProblem] = useState("");
  const [imageError, setImageError] = useState(false);
  const viewer = useRef<HTMLDivElement>(null),
    uvCanvas = useRef<HTMLCanvasElement>(null);
  const engine = useRef<ReturnType<typeof stage> | null>(null);
  const drag = useRef<{ x: number; y: number } | null>(null);
  const embedded = parts[part].base?.image;
  const pattern = useMemo(
    () =>
      mode === "Calibragem"
        ? chart()
        : mode === "PNG do modelo"
          ? embedded?.toDataURL()
          : "",
    [mode, embedded],
  );
  const sources = useMemo(
    () =>
      mode === "Comparar"
        ? [original, custom]
        : [mode === "Original" ? original : pattern || custom],
    [original, custom, mode, pattern],
  );
  const mesh = parts[part];
  const summary = useMemo(
    () => uvSummary(mesh.mesh, mesh.sets[set]),
    [mesh, set],
  );
  const uv = tab === "UV" || fallback;
  const coverage = useMemo(
    () => (uv ? estimateCoverage(mesh.mesh, mesh.sets[set]) : null),
    [uv, mesh, set],
  );
  const grid = useMemo(
    () => (uv && overlay ? wire(mesh, set) : null),
    [mesh, set, uv, overlay],
  );
  const ready = frames?.key === sources && !imageError;
  useEffect(() => {
    let cancelled = false;
    setImageError(false);
    setFrames(undefined);
    Promise.all(sources.map((src) => frame(src, channel, flipX, flipY)))
      .then((images) => {
        if (!cancelled) setFrames({ key: sources, images });
      })
      .catch(() => {
        if (!cancelled) setImageError(true);
      });
    return () => {
      cancelled = true;
    };
  }, [sources, channel, flipX, flipY]);

  useEffect(() => {
    if (uv || !viewer.current) return;
    const canvas = document.createElement("canvas");
    canvas.setAttribute("aria-label", "Modelo 3D da peça");
    viewer.current.append(canvas);
    const lost = () => setFallback(true);
    canvas.addEventListener("webglcontextlost", lost);
    try {
      engine.current = stage(canvas, smooth);
    } catch {
      setFallback(true);
    }
    return () => {
      canvas.removeEventListener("webglcontextlost", lost);
      engine.current?.dispose();
      engine.current = null;
      canvas.remove();
    };
  }, [uv, smooth]);

  useEffect(() => {
    if (!ready) return;
    if (!uv) {
      engine.current?.update(
        parts,
        part,
        set,
        frames.images,
        bg,
        light,
        !filename,
      );
      return;
    }
    const c = uvCanvas.current!;
    c.width = 1024 * frames.images.length;
    c.height = 1024;
    const ctx = c.getContext("2d")!;
    frames.images.forEach((image, i) => {
      ctx.save();
      ctx.translate(i * 1024, 0);
      ctx.beginPath();
      ctx.rect(0, 0, 1024, 1024);
      ctx.clip();
      ctx.translate(512 + offset.x, 512 + offset.y);
      ctx.scale(offset.zoom, offset.zoom);
      ctx.translate(-512, -512);
      ctx.drawImage(image, 0, 0);
      if (grid) ctx.drawImage(grid.canvas, 0, 0);
      if (area) {
        ctx.strokeStyle = "#ff4a98";
        ctx.lineWidth = 4 / offset.zoom;
        ctx.setLineDash([10, 8]);
        const [l, t, r, b] = area;
        ctx.strokeRect(
          flipX ? 1024 - r : l,
          flipY ? 1024 - b : t,
          r - l,
          b - t,
        );
      }
      ctx.restore();
    });
  }, [
    frames,
    ready,
    uv,
    smooth,
    parts,
    part,
    set,
    filename,
    bg,
    light,
    offset,
    grid,
    area,
    flipX,
    flipY,
  ]);

  function select(next: Part[], name: string) {
    if (mode === "PNG do modelo") setMode("Personalizada");
    setOffset(initial);
    setPart(next.findIndex((p) => p.sets.length > 0));
    setUv(0);
    setParts(next);
    setFilename(name);
    setProblem("");
    engine.current?.pose(0);
  }
  async function load(file: File) {
    setLoading(true);
    try {
      if (file.size > LIMIT || !file.name.match(/\.(gltf|glb)$/i))
        throw Error("Escolha GLB ou glTF até 16 MiB.");
      const bytes = await file.arrayBuffer();
      select(await decodeMaps(readModel(bytes)), file.name);
    } catch (err) {
      setProblem(
        err instanceof Error && err.constructor === Error
          ? err.message
          : "Não foi possível ler o modelo. Confira a estrutura glTF 2.0.",
      );
    } finally {
      setLoading(false);
    }
  }
  function save() {
    engine.current?.draw();
    const canvas = viewer.current?.querySelector("canvas");
    if (!canvas) return;
    canvas.toBlob((blob) => {
      if (!blob) return;
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "mm-" + (uv ? "uv" : "3d") + ".png";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    });
  }
  return (
    <section className="garment-view">
      <div className="row">
        <h2>Caimento e mapa UV</h2>
        <div className="garment-tools">
          <button
            disabled={fallback}
            aria-pressed={!uv}
            onClick={() => setTab("3D")}
          >
            <Box size={16} /> Modelo 3D
          </button>
          <button aria-pressed={uv} onClick={() => setTab("UV")}>
            <Grid2x2 size={16} /> Inspetor UV
          </button>
        </div>
      </div>
      <p>
        <strong>
          {filename
            ? "Modelo importado · " + filename
            : "Modelo sintético · camiseta genérica"}
        </strong>{" "}
        · Simulação local. A geometria e o shader do jogo ainda não foram
        validados.
      </p>
      {fallback && (
        <p role="status">
          WebGL 2 indisponível. Continue a comparação no mapa 2D.
        </p>
      )}
      <div className="garment-layout">
        <div>
          <div className="garment-tools">
            <select
              aria-label="Estampa em exibição"
              value={mode}
              onChange={(e) => setMode(e.target.value)}
            >
              {["Original", "Personalizada", "Comparar", "Calibragem"].map(
                (m) => (
                  <option key={m}>{m}</option>
                ),
              )}
              {embedded && <option>PNG do modelo</option>}
            </select>
            <select
              aria-label="Canal da textura"
              value={channel}
              onChange={(e) => setChannel(+e.target.value)}
            >
              {channels.map((c, i) => (
                <option key={c} value={i}>
                  {c}
                </option>
              ))}
            </select>
            <button disabled={!ready} onClick={save}>
              <Download size={16} /> Salvar prévia PNG
            </button>
          </div>
          <div
            className={
              "garment-scene " +
              (uv ? "garment-uv" : "") +
              (sources.length === 2 ? " garment-double" : "")
            }
            ref={viewer}
          >
            {uv && (
              <canvas
                aria-label="Mapa UV da peça"
                ref={uvCanvas}
                onPointerDown={(e) => {
                  e.currentTarget.setPointerCapture(e.pointerId);
                  drag.current = { x: e.clientX, y: e.clientY };
                }}
                onLostPointerCapture={() => {
                  drag.current = null;
                }}
                onPointerMove={(e) => {
                  const rect = e.currentTarget.getBoundingClientRect(),
                    k = 1024 / rect.height;
                  if (drag.current) {
                    const dx = (e.clientX - drag.current.x) * k,
                      dy = (e.clientY - drag.current.y) * k;
                    drag.current = { x: e.clientX, y: e.clientY };
                    setOffset((o) => ({ ...o, x: o.x + dx, y: o.y + dy }));
                  }
                  const u =
                    ((((e.clientX - rect.left) * k) % 1024) - 512 - offset.x) /
                      offset.zoom /
                      1024 +
                    0.5;
                  const v =
                    ((e.clientY - rect.top) * k - 512 - offset.y) /
                      offset.zoom /
                      1024 +
                    0.5;
                  setCursor("U " + u.toFixed(3) + " · V " + v.toFixed(3));
                }}
              />
            )}
            {!ready && (
              <span className="garment-message" role="status">
                {imageError ? "Textura indisponível" : "Preparando textura…"}
              </span>
            )}
          </div>
          {sources.length === 2 && (
            <div className="garment-caption">
              <b>Original</b>
              <b>Personalizada</b>
            </div>
          )}
          <div className="garment-tools">
            {uv ? (
              <>
                <label>
                  Zoom UV{" "}
                  <input
                    type="range"
                    min=".25"
                    max="6"
                    step=".05"
                    value={offset.zoom}
                    onChange={(e) =>
                      setOffset({ ...offset, zoom: +e.target.value })
                    }
                  />
                </label>
                <button onClick={() => setOffset(initial)}>
                  <RotateCcw size={15} /> Centralizar
                </button>
                <output>{cursor}</output>
              </>
            ) : (
              ["Frente", "Lateral", "Costas"].map((label, i) => (
                <button
                  key={label}
                  onClick={() => engine.current?.pose((i * Math.PI) / 2)}
                >
                  {label}
                </button>
              ))
            )}
          </div>
          <small>
            {uv
              ? "Arraste para mover. " +
                (grid
                  ? grid.complete
                    ? "Ciano mais intenso pode indicar sobreposição. "
                    : "Preenchimento parcial devido à densidade da malha. "
                  : "") +
                (area ? "Rosa delimita a área da estampa." : "")
              : "Arraste para girar. Use a roda ou pinça para ampliar."}
          </small>
        </div>
        <div className="garment-controls">
          <label>
            Modelo autorizado
            <input
              type="file"
              accept=".glb,.gltf"
              disabled={loading}
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = "";
                if (file) void load(file);
              }}
            />
          </label>
          <small>
            GLB ou glTF com dados incorporados, até 16 MiB. Leitura local de
            triângulos em pose estática.
          </small>
          {problem && <div role="alert">{problem}</div>}
          {loading && <progress aria-label="Lendo modelo" />}
          {filename && (
            <button disabled={loading} onClick={() => select(demo(), "")}>
              Voltar à camiseta sintética
            </button>
          )}
          <label>
            Superfície da estampa
            <select
              value={part}
              onChange={(e) => {
                if (mode === "PNG do modelo") setMode("Personalizada");
                setPart(+e.target.value);
                setUv(0);
              }}
            >
              {parts.map(
                (p, i) =>
                  p.sets.length > 0 && (
                    <option key={i} value={i}>
                      {i + 1} · {p.name}
                    </option>
                  ),
              )}
            </select>
          </label>
          <label>
            Conjunto UV
            <select value={set} onChange={(e) => setUv(+e.target.value)}>
              {mesh.sets.map((_, i) => (
                <option key={i} value={i}>
                  TEXCOORD_{i}
                </option>
              ))}
            </select>
          </label>
          <div className="garment-tools">
            <label>
              <input
                type="checkbox"
                checked={flipX}
                onChange={() => setFlipX(!flipX)}
              />{" "}
              Inverter X
            </label>
            <label>
              <input
                type="checkbox"
                checked={flipY}
                onChange={() => setFlipY(!flipY)}
              />{" "}
              Inverter Y
            </label>
          </div>
          {uv ? (
            <>
              <label>
                <input
                  type="checkbox"
                  checked={overlay}
                  onChange={() => setOverlay(!overlay)}
                />{" "}
                Exibir malha UV
              </label>
              <small>
                {coverage
                  ? "Área UV estimada · " +
                    (100 * coverage.covered).toFixed(1) +
                    "% coberta · " +
                    (100 * coverage.overlap).toFixed(1) +
                    "% sobreposta (128 × 128)"
                  : "Estimativa suspensa por densidade da malha."}
              </small>
              <small>
                Triângulos por orientação UV
                <br /> + {summary.positive} · − {summary.negative} ·{" "}
                {summary.flat} degenerados
                <br />
                {summary.positive && summary.negative
                  ? "Orientações mistas. Verifique possíveis espelhamentos."
                  : ""}
                {summary.outside > 0 ? " Há coordenadas fora de 0–1." : ""}
              </small>
            </>
          ) : (
            <>
              <label>
                Luz principal{" "}
                <input
                  type="range"
                  min="0"
                  max="5"
                  step=".1"
                  value={light}
                  onChange={(e) => setLight(+e.target.value)}
                />
              </label>
              <label>
                Fundo{" "}
                <input
                  type="color"
                  value={bg}
                  onChange={(e) => setBg(e.target.value)}
                />
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={smooth}
                  onChange={() => setSmooth(!smooth)}
                />{" "}
                Suavizar contornos
              </label>
              <small>
                Material PBR · rugosidade {mesh.roughness.toFixed(2)} · metal{" "}
                {mesh.metalness.toFixed(2)}. A estampa substitui o mapa de cor
                na superfície selecionada.
              </small>
            </>
          )}
        </div>
      </div>
    </section>
  );
}
