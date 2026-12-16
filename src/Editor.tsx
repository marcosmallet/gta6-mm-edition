import { lazy, Suspense, useEffect, useId, useRef, useState } from "react";
import {
  Download,
  Save,
  RotateCcw,
  Upload,
  ImagePlus,
  Scan,
  Shirt as ShirtIcon,
} from "lucide-react";
import DdsProduction, { type ProductionInput } from "./DdsProduction";
import "./editor.css";

/** Ilustração própria, sem geometria ou materiais do jogo. */
export function Shirt({
  art,
  original = false,
}: {
  art?: string;
  original?: boolean;
}) {
  const id = useId().replace(/:/g, "");
  const fill = (part: string) => "url(#" + id + part + ")";
  return (
    <svg
      viewBox="0 0 420 382"
      role="img"
      aria-label="Simulação 2D de camiseta"
      className="mm-shirt"
    >
      <defs>
        <linearGradient id={id + "cotton"}>
          {[
            "#9597ae",
            "#e5e6f2",
            "#b4b5c6",
            "#edeef7",
            "#fff",
            "#f6f6fc",
            "#dadae8",
            "#b2b3c2",
            "#e8e9f7",
            "#a7a8b9",
          ].map((c, i) => (
            <stop
              key={i}
              offset={
                [
                  "0%",
                  "12%",
                  "19%",
                  "26%",
                  "43%",
                  "65%",
                  "77%",
                  "82%",
                  "89%",
                  "100%",
                ][i]
              }
              stopColor={c}
            />
          ))}
        </linearGradient>
        <linearGradient id={id + "fold"} x2="0.4" y2="1">
          <stop stopColor="#676983" stopOpacity=".6" />
          <stop offset="1" stopColor="#a7aaba" stopOpacity="0" />
        </linearGradient>
        <linearGradient id={id + "ink"} x1="0" y1="0" x2="1" y2="1">
          <stop stopColor="#f92695" />
          <stop offset=".55" stopColor="#8336ed" />
          <stop offset="1" stopColor="#078eef" />
        </linearGradient>
      </defs>
      <path
        fill={fill("cotton")}
        d="M165 19 Q210 29 255 19 L319 45 Q334 49 343 67 L391 147 Q365 171 334 179 L315 145 Q310 205 319 278 L324 350 Q302 361 210 362 Q118 361 96 350 L101 278 Q110 205 105 145 L86 179 Q55 171 29 147 L77 67 Q86 49 101 45 Z"
      />
      <path fill="#9ea1b6" d="M165 19 Q210 29 255 19 C249 74 171 74 165 19Z" />
      <path
        fill="none"
        stroke="#dedfea"
        strokeWidth="9"
        d="M165 20 C173 76 247 76 255 20"
      />
      <path
        fill="none"
        stroke="#85879a"
        strokeOpacity=".45"
        d="M160 21 C168 80 252 80 260 21 M96 342 Q210 366 324 342"
      />
      {[false, true].map((mirror) => (
        <g
          key={String(mirror)}
          transform={mirror ? "translate(420 0) scale(-1 1)" : ""}
        >
          <path
            fill={fill("fold")}
            d="M105 146 Q100 119 114 82 L112 136 L135 163 L111 152 L141 242 L108 195 Z M105 142 L72 160 L105 129Z M103 283 L142 218 L101 317 Z"
          />
          <path
            fill="white"
            opacity=".36"
            d="M113 138 L135 116 L111 149 Z M107 268 L159 185 L111 247 Z M118 308 L145 341 L122 332 Z"
          />
          <path
            fill="none"
            stroke="#72758b"
            strokeOpacity=".42"
            d="M94 48 Q120 82 105 145 M34 139 Q60 162 90 171 M108 46 L160 24"
          />
        </g>
      ))}
      {art ? (
        <image
          style={{ mixBlendMode: "multiply" }}
          href={art}
          x="136"
          y="91"
          width="148"
          height="148"
        />
      ) : (
        !original && (
          <g textAnchor="middle" fontFamily="Arial,sans-serif" fontWeight="900">
            <rect
              x="147"
              y="106"
              width="126"
              height="95"
              rx="8"
              fill={fill("ink")}
            />
            <text x="210" y="151" fontSize="43" letterSpacing="-3" fill="white">
              M&amp;M
            </text>
            <text
              x="210"
              y="181"
              fontSize="19"
              letterSpacing="2"
              fill="#ddff59"
            >
              TEST 001
            </text>
          </g>
        )
      )}
    </svg>
  );
}

const GarmentPreview = lazy(() => import("./GarmentPreview"));
type Area = { x: number; y: number; w: number; h: number };
const printArea = { x: 16.40625, y: 1.5625, w: 67.1875, h: 96.875 };
const colors = { brightness: 100, contrast: 100, saturation: 100 };
type Props = {
  studio?: boolean;
  white?: boolean;
  openStudio?: () => void;
  preview: boolean;
  base: string;
  approved: boolean;
  onExport: (original: string, modified: string, area: Area) => void;
};
const defaults = {
  ...colors,
  x: 0,
  y: 0,
  w: 100,
  h: 100,
  scale: 90,
  stretch: 100,
  turn: 0,
  opacity: 100,
  dx: 0,
  dy: 0,
  cropX: 0,
  cropY: 0,
  remove: 0,
  text: "",
  font: 8,
  ink: "#711cab",
  paper: "#ffffff",
  replace: false,
  alpha: true,
  ornament: "",
  template: "M&M TEST 001",
};
type Options = typeof defaults;
const templates = [
  "M&M TEST 001",
  "Foto das gêmeas",
  "Foto da primeira irmã",
  "Foto da segunda irmã",
  "Foto das duas com texto",
];
function canvas(width: number, height: number) {
  const el = document.createElement("canvas");
  el.width = width;
  el.height = height;
  return el;
}
function png(img: HTMLCanvasElement) {
  return img.toDataURL("image/png");
}
async function decode(src: string, photo = false) {
  const img = new Image();
  img.src = src;
  await img.decode();
  const w = img.naturalWidth,
    h = img.naturalHeight;
  if (
    !w ||
    !h ||
    w * h > (photo ? 32000000 : 4194304) ||
    Math.max(w, h) > 12000
  )
    throw Error("A base aceita até 4 MP e a foto até 32 MP.");
  const scale = photo ? Math.min(1, 1800 / Math.max(w, h)) : 1;
  const out = canvas(
    Math.max(1, Math.round(w * scale)),
    Math.max(1, Math.round(h * scale)),
  );
  out.getContext("2d")!.drawImage(img, 0, 0, out.width, out.height);
  return out;
}
export function bounds(base: { width: number; height: number }, p: Area): Area {
  if (!(
    p.x >= 0 &&
    p.x < 100 &&
    p.y >= 0 &&
    p.y < 100 &&
    p.w > 0 &&
    p.w <= 100 &&
    p.h > 0 &&
    p.h <= 100
  ))
    throw Error("Região inválida.");
  const x = Math.floor((base.width * p.x) / 100);
  const y = Math.floor((base.height * p.y) / 100);
  return {
    x,
    y,
    w: Math.min(
      base.width - x,
      Math.max(1, Math.round((base.width * p.w) / 100)),
    ),
    h: Math.min(
      base.height - y,
      Math.max(1, Math.round((base.height * p.h) / 100)),
    ),
  };
}
export function restoreAlpha(
  original: Uint8ClampedArray,
  changed: Uint8ClampedArray,
) {
  if (original.length !== changed.length || original.length % 4)
    throw Error("Canais RGBA incompatíveis.");
  for (let i = 3; i < changed.length; i += 4) changed[i] = original[i];
}
function draw(
  base: HTMLCanvasElement,
  out: HTMLCanvasElement,
  p: Options,
  photo: HTMLCanvasElement | null,
  clearPrint = false,
) {
  const { x, y, w, h } = bounds(base, p);
  out.width = base.width;
  out.height = base.height;
  const c = out.getContext("2d", { willReadFrequently: true })!;
  c.drawImage(base, 0, 0);
  c.save();
  c.beginPath();
  c.rect(x, y, w, h);
  c.clip();
  if (
    clearPrint &&
    (p.template === templates[0] || photo || p.text || p.ornament)
  )
    c.clearRect(x, y, w, h);
  if (p.replace) {
    c.fillStyle = p.paper;
    c.fillRect(x, y, w, h);
  }
  c.translate(x + w * (0.5 + p.dx / 100), y + h * (0.5 + p.dy / 100));
  c.rotate((Math.PI * p.turn) / 180);
  c.scale((p.scale * p.stretch) / 10000, p.scale / 100);
  c.globalAlpha = p.opacity / 100;
  if (p.brightness !== 100 || p.contrast !== 100 || p.saturation !== 100)
    c.filter = `brightness(${p.brightness}%) contrast(${p.contrast}%) saturate(${p.saturation}%)`;
  const s = Math.min(w, h);
  if (p.template === templates[0]) {
    const g = c.createLinearGradient(-s / 2, -s / 2, s / 2, s / 2);
    g.addColorStop(0, "#f92695");
    g.addColorStop(0.55, "#8336ed");
    g.addColorStop(1, "#078eef");
    c.fillStyle = g;
    c.beginPath();
    c.roundRect(-s * 0.47, -s * 0.35, s * 0.94, s * 0.7, s * 0.06);
    c.fill();
    c.textAlign = "center";
    c.fillStyle = "white";
    c.font = "900 " + s * 0.315 + "px Arial";
    c.fillText("M&M", 0, -s * 0.015);
    c.font = "900 " + s * 0.15 + "px Arial";
    c.fillStyle = "#ddff59";
    c.fillText("TEST 001", 0, s * 0.21);
  } else if (photo) {
    const ax = (photo.width * p.cropX) / 200,
      ay = (photo.height * p.cropY) / 200;
    const iw = photo.width - 2 * ax,
      ih = photo.height - 2 * ay;
    const factor = Math.min(w / iw, (h * (p.text ? 0.7 : 1)) / ih);
    c.drawImage(
      photo,
      ax,
      ay,
      iw,
      ih,
      (-iw * factor) / 2,
      (-ih * factor) / 2 - (p.text ? h * 0.14 : 0),
      iw * factor,
      ih * factor,
    );
  }
  c.textAlign = "center";
  c.fillStyle = p.ink;
  c.font = "bold " + (s * p.font) / 100 + "px Arial";
  p.text
    .split("\n")
    .forEach((line, i) =>
      c.fillText(line, 0, s * (0.33 + (i * p.font) / 90), w * 0.98),
    );
  c.fillText(p.ornament, 0, -s * 0.375);
  c.restore();
  if (p.alpha) {
    const orig = base.getContext("2d")!.getImageData(x, y, w, h);
    const changed = c.getImageData(x, y, w, h);
    restoreAlpha(orig.data, changed.data);
    c.putImageData(changed, x, y);
  }
}
function keyColor(photo: HTMLCanvasElement, threshold: number) {
  if (!threshold) return photo;
  const copy = canvas(photo.width, photo.height);
  const c = copy.getContext("2d")!;
  c.drawImage(photo, 0, 0);
  const img = c.getImageData(0, 0, copy.width, copy.height),
    d = img.data;
  for (let i = 0; i < d.length; i += 4)
    if (
      Math.abs(d[i] - d[0]) +
        Math.abs(d[i + 1] - d[1]) +
        Math.abs(d[i + 2] - d[2]) <=
      threshold
    )
      d[i + 3] = 0;
  c.putImageData(img, 0, 0);
  return copy;
}

export default function Editor({
  preview,
  base,
  approved,
  onExport,
  studio,
  white: useWhiteBase,
  openStudio,
}: Props) {
  const [p, set] = useState(defaults);
  const [past, remember] = useState<Options[]>([]);
  const [future, redo] = useState<Options[]>([]);
  function resetHistory() {
    remember([]);
    redo([]);
  }
  const [source, setSource] = useState<HTMLCanvasElement | null>(null);
  const [photo, setPhoto] = useState<HTMLCanvasElement | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, tell] = useState("");
  const [synthetic, mark] = useState(!base);
  const [white, lockArea] = useState(!!useWhiteBase);
  const [packLevel, selectPack] = useState(-1);
  const [ddsPreview, setDdsPreview] = useState(["", ""]);
  useEffect(() => {
    if (!studio) setDdsPreview(["", ""]);
  }, [studio]);
  const out = useRef<HTMLCanvasElement>(null);
  const [pair, compare] = useState(["", ""]);
  const [show, setShow] = useState(true);
  useEffect(() => {
    let active = true;
    setSource(null);
    compare(["", ""]);
    resetHistory();
    lockArea(!!useWhiteBase);
    selectPack(-1);
    setDdsPreview(["", ""]);
    set(useWhiteBase ? { ...defaults, ...printArea, alpha: false } : defaults);
    setPhoto(null);
    tell("");
    mark(!base);
    if (base)
      decode(base)
        .then((img) => {
          if (active) setSource(img);
        })
        .catch((e) => {
          if (active) tell("Erro na base. " + e.message);
        });
    else {
      const img = canvas(1024, 1024),
        c = img.getContext("2d")!;
      c.fillStyle = "#ffffff";
      c.fillRect(0, 0, 1024, 1024);
      setSource(img);
    }
    return () => {
      active = false;
    };
  }, [base, useWhiteBase]);
  useEffect(() => {
    if (!source || !out.current) return;
    draw(
      source,
      out.current,
      p,
      photo && approved ? keyColor(photo, p.remove) : null,
      white,
    );
    if (preview) compare([png(source), png(out.current)]);
    else if (studio) {
      const timer = setTimeout(() => {
        if (out.current) compare([png(source), png(out.current)]);
      }, 120);
      return () => clearTimeout(timer);
    } else compare(["", ""]);
  }, [source, p, photo, preview, approved, studio, white]);
  const edit = (values: Partial<Options>) => {
    remember((prev) => [...prev.slice(-39), p]);
    redo([]);
    set({ ...p, ...values });
    tell("");
  };
  async function run(action: () => Promise<void>) {
    setBusy(true);
    tell("");
    try {
      await action();
    } catch (e) {
      tell(e instanceof Error ? e.message : "Falha local.");
    } finally {
      setBusy(false);
    }
  }
  async function project(save: boolean) {
    const res = await fetch(
      "/api/project",
      save
        ? {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              p,
              synthetic,
              white,
              src: png(source!),
              photo: approved && photo ? png(photo) : null,
            }),
          }
        : {},
    );
    if (!res.ok)
      throw Error("Falha no projeto. Verifique o espaço e o limite de 40 MB.");
    if (save) return tell("Projeto salvo no workspace.");
    const doc = await res.json();
    if (!doc) throw Error("Ainda não há projeto salvo.");
    if (doc.photo && !approved)
      throw Error("A foto exige confirmação do teste no console.");
    if (doc.p) doc.p = { ...colors, ...doc.p };
    if (
      ![doc.src, doc.photo || doc.src].every(
        (v) => typeof v === "string" && v.startsWith("data:image/png;base64,"),
      ) ||
      !doc.p ||
      Object.entries(defaults).some(([k, v]) => typeof doc.p[k] !== typeof v)
    )
      throw Error("Projeto inválido.");
    const img = await decode(doc.src);
    if (doc.white === true) {
      if (img.width !== 1024 || img.height !== 1024)
        throw Error("Dimensões incompatíveis com a área 1019.");
      Object.assign(doc.p, printArea);
    }
    lockArea(doc.white === true);
    selectPack(-1);
    bounds(img, doc.p);
    const ph = doc.photo ? await decode(doc.photo, true) : null;
    resetHistory();
    setSource(img);
    mark(doc.synthetic);
    setPhoto(ph);
    set(doc.p);
    tell("Projeto reaberto com a base salva.");
  }
  const slider = (
    k: keyof Options,
    label: string,
    min = 0,
    max = 100,
    suffix = "%",
  ) => (
    <label className="mm-slider">
      {label}
      <output>
        {p[k]}
        {suffix}
      </output>
      <input
        type="range"
        aria-label={label}
        min={min}
        max={max}
        value={Number(p[k])}
        onChange={(e) => edit({ [k]: +e.target.value })}
      />
    </label>
  );
  const area = source && bounds(source, p);
  const ddsCanvas = source?.width === 1024 && source.height === 1024;
  const ddsAligned = !!(
    area &&
    area.x >= 168 &&
    area.y >= 16 &&
    area.x + area.w <= 856 &&
    area.y + area.h <= 1008
  );
  function captureDds(): ProductionInput {
    if (!source || !area || !ddsCanvas || !ddsAligned)
      throw Error("Ajuste a composição à região 1019.");
    const image = canvas(1024, 1024);
    const input = approved && p.template !== templates[0] ? photo : null;
    draw(source, image, p, input ? keyColor(input, p.remove) : null, white);
    let art: HTMLCanvasElement;
    if (input) {
      const scale = Math.min(1, 1024 / Math.max(input.width, input.height));
      art = canvas(
        Math.max(1, Math.round(input.width * scale)),
        Math.max(1, Math.round(input.height * scale)),
      );
      art.getContext("2d")!.drawImage(input, 0, 0, art.width, art.height);
    } else {
      art = canvas(1024, 1024);
      draw(
        canvas(1024, 1024),
        art,
        { ...p, alpha: false, replace: false },
        null,
      );
    }
    return {
      original: png(source),
      modified: png(image),
      art: png(art),
      artwork: input ? "source-image" : "editor-layer",
      area: [area.x, area.y, area.x + area.w, area.y + area.h],
    };
  }
  const exportNow = () => {
    if (source && area && out.current)
      onExport(png(source), png(out.current), area);
  };
  const valid =
    source &&
    !busy &&
    (p.template === templates[0] || !!p.text || (approved && photo));
  return (
    <div className="mm-editor">
      {studio && white && (
        <label>
          Textura personalizada na prévia{" "}
          <select
            value={packLevel}
            onChange={(e) => {
              setDdsPreview(["", ""]);
              selectPack(Number(e.target.value));
            }}
          >
            <option value={-1}>Composição atual</option>
            {Array.from({ length: 9 }, (_, i) => (
              <option key={i} value={i}>
                Pack v1 auditado · Mip {i} · {1024 >> i} px
              </option>
            ))}
          </select>
          {packLevel >= 0 && (
            <small>
              {" "}
              A exportação PNG continua usando a composição do editor.
            </small>
          )}
        </label>
      )}
      {studio && source && area && pair[0] && (
        <Suspense fallback={<p>Preparando visualizador local…</p>}>
          <GarmentPreview
            original={ddsPreview[1] || pair[0]}
            custom={
              ddsPreview[0] ||
              (white && packLevel >= 0
                ? "/api/quality/mip/" + packLevel
                : pair[1])
            }
            area={
              ddsPreview[0]
                ? [168, 16, 856, 1008]
                : [
                    (area.x * 1024) / source.width,
                    (area.y * 1024) / source.height,
                    ((area.x + area.w) * 1024) / source.width,
                    ((area.y + area.h) * 1024) / source.height,
                  ]
            }
          />
        </Suspense>
      )}
      {studio && <h2>Composição do editor</h2>}
      <div className="mm-actions">
        <span>
          <ShirtIcon size={17} />
          {white
            ? "Área 1019"
            : synthetic
              ? "Base sintética"
              : "Base do catálogo"}{" "}
          · PNG RGBA {source && source.width + " × " + source.height}
        </span>
        {!studio && <button onClick={openStudio}>Ver em 3D e UV</button>}
        {!preview && (
          <>
            <button
              disabled={busy || !past.length}
              onClick={() => {
                redo([p, ...future]);
                set(past[past.length - 1]);
                remember(past.slice(0, -1));
              }}
            >
              Desfazer
            </button>
            <button
              disabled={busy || !future.length}
              onClick={() => {
                remember([...past, p]);
                set(future[0]);
                redo(future.slice(1));
              }}
            >
              Refazer
            </button>
          </>
        )}
        <button disabled={busy} onClick={() => run(() => project(false))}>
          <Upload size={16} />
          Reabrir
        </button>
        <button
          disabled={!source || busy}
          onClick={() => run(() => project(true))}
          title="Substitui o último projeto salvo"
        >
          <Save size={16} />
          Salvar projeto
        </button>
        <button className="primary" disabled={!valid} onClick={exportNow}>
          <Download size={16} />
          Exportar PNG
        </button>
      </div>
      {message && <p role="status">{message}</p>}
      {studio && (
        <DdsProduction
          canGenerate={!!valid && ddsCanvas && ddsAligned}
          canAlign={ddsCanvas}
          aligned={ddsAligned}
          align={() => edit(printArea)}
          capture={captureDds}
          activeMip={ddsPreview[0]}
          preview={(mip, original) => {
            selectPack(-1);
            setDdsPreview([mip, mip ? (original ?? "") : ""]);
          }}
        />
      )}
      <div className={preview ? "mm-preview" : "mm-work"}>
        {preview &&
          pair.map((art, i) => (
            <div className="mm-stage" key={i}>
              <strong>{i ? "Personalizada" : "Original"} · simulação 2D</strong>
              <Shirt art={art} original={!i} />
            </div>
          ))}
        {preview && (
          <div className="mm-stage">
            <strong>Textura original</strong>
            <div className="mm-check">
              <img alt="Original" src={pair[0] || undefined} />
            </div>
          </div>
        )}
        <div className="mm-stage">
          <div className="mm-actions">
            <strong>{preview ? "Textura modificada" : "Área de edição"}</strong>
            <button onClick={() => setShow(!show)}>
              <Scan size={16} />
              {show ? "Ocultar área" : "Mostrar área"}
            </button>
          </div>
          {source && area && (
            <div className="mm-check">
              <canvas ref={out} />
              {show && (
                <div
                  className="mm-border"
                  style={{
                    left: p.x + "%",
                    top: p.y + "%",
                    width: (area.w / source.width) * 100 + "%",
                    height: (area.h / source.height) * 100 + "%",
                  }}
                />
              )}
            </div>
          )}
          {area && (
            <small>
              Região em pixels · X {area.x} · Y {area.y} · {area.w} × {area.h}
            </small>
          )}
          {!preview && (
            <button
              onClick={() => {
                resetHistory();
                set({
                  ...defaults,
                  ...(white ? printArea : {}),
                  template: templates[1],
                });
                setPhoto(null);
                tell("Base restaurada, sem estampa.");
              }}
            >
              <RotateCcw size={16} />
              Restaurar original
            </button>
          )}
        </div>
        {!preview && (
          <div className="mm-controls">
            <label>
              Modelo
              <select
                value={p.template}
                onChange={(e) =>
                  edit({
                    template: e.target.value,
                    text:
                      e.target.value === templates[4]
                        ? "Nossa família\nPapai ama vocês!"
                        : "",
                  })
                }
              >
                {templates.map((t) => (
                  <option key={t}>{t}</option>
                ))}
              </select>
            </label>
            {approved ? (
              <label className="mm-photo">
                <ImagePlus size={17} />
                Foto PNG ou JPEG
                <input
                  disabled={busy}
                  type="file"
                  accept="image/png,image/jpeg"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    e.target.value = "";
                    run(async () => {
                      if (
                        file.size > 12 * 1024 * 1024 ||
                        !["image/png", "image/jpeg"].includes(file.type)
                      )
                        throw Error("Use PNG ou JPEG de até 12 MB.");
                      const url = URL.createObjectURL(file);
                      try {
                        const sig = new Uint8Array(
                          await file.slice(0, 8).arrayBuffer(),
                        );
                        if (
                          file.type === "image/png"
                            ? sig.join(",") !== "137,80,78,71,13,10,26,10"
                            : sig[0] !== 255 || sig[1] !== 216 || sig[2] !== 255
                        )
                          throw Error("Assinatura da imagem inválida.");
                        setPhoto(await decode(url, true));
                        resetHistory();
                        set({
                          ...p,
                          template:
                            p.template === templates[0]
                              ? templates[1]
                              : p.template,
                        });
                      } finally {
                        URL.revokeObjectURL(url);
                      }
                    });
                  }}
                />
              </label>
            ) : (
              <small>
                Importação de fotos liberada após confirmar o teste no PS5.
              </small>
            )}
            <details open>
              <summary>Região da estampa</summary>
              {white ? (
                <p>Entrada 1019 · região fixa de 688 × 992 px.</p>
              ) : (
                <div className="mm-fields">
                  {slider("x", "Esquerda", 0, 99)}
                  {slider("y", "Topo", 0, 99)}
                  {slider("w", "Largura", 1)}
                  {slider("h", "Altura", 1)}
                </div>
              )}
              <label>
                <input
                  type="checkbox"
                  checked={p.replace}
                  onChange={(e) => edit({ replace: e.target.checked })}
                />{" "}
                Cobrir estampa anterior
              </label>
              {p.replace && (
                <label>
                  Cor de cobertura{" "}
                  <input
                    type="color"
                    value={p.paper}
                    onChange={(e) => edit({ paper: e.target.value })}
                  />
                </label>
              )}
              <label>
                <input
                  type="checkbox"
                  checked={p.alpha}
                  onChange={(e) => edit({ alpha: e.target.checked })}
                />{" "}
                Preservar alfa original
              </label>
            </details>
            <details open>
              <summary>Posição e escala</summary>
              <div className="mm-fields">
                {slider("scale", "Escala", 1, 250)}
                {slider("turn", "Rotação", -180, 180, "°")}
                {slider("dx", "Horizontal", -100)}
                {slider("dy", "Vertical", -100)}
                {slider("stretch", "Proporção", 20, 200)}
                {slider("opacity", "Opacidade")}
              </div>
            </details>
            <details>
              <summary>Cor da estampa</summary>
              {slider("brightness", "Brilho", 0, 200)}
              {slider("contrast", "Contraste", 0, 200)}
              {slider("saturation", "Saturação", 0, 200)}
              <button onClick={() => edit(colors)}>Repor cores</button>
            </details>
            {photo && approved && (
              <details open>
                <summary>Recorte da foto</summary>
                {slider("cropX", "Laterais", 0, 95)}
                {slider("cropY", "Topo e base", 0, 95)}
                {slider("remove", "Remover cor do canto", 0, 250, "")}
              </details>
            )}
            <details>
              <summary>Texto e decoração</summary>
              <textarea
                aria-label="Texto personalizado"
                maxLength={180}
                rows={3}
                value={p.text}
                onChange={(e) => edit({ text: e.target.value })}
              />
              {slider("font", "Tamanho", 2, 30)}
              <label>
                Cor{" "}
                <input
                  type="color"
                  value={p.ink}
                  onChange={(e) => edit({ ink: e.target.value })}
                />
              </label>
              <select
                aria-label="Decoração"
                value={p.ornament}
                onChange={(e) => edit({ ornament: e.target.value })}
              >
                <option value="">Sem decoração</option>
                <option>♥</option>
                <option>★ ★ ★</option>
                <option>✦ M&amp;M ✦</option>
              </select>
            </details>
          </div>
        )}
      </div>
      {preview && (
        <p>
          A textura inteira foi projetada sobre o peito. A simulação não
          reproduz o mapeamento UV nem o tecido do jogo.
        </p>
      )}
    </div>
  );
}
