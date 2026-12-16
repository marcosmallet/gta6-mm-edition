import { useEffect, useState } from "react";
import {
  ArrowRight,
  Shirt,
  GitFork,
  Microscope,
  Download,
  Search,
} from "lucide-react";
import "./materials.css";

type Note = { kind: string; text: string; date: string };
type Item = {
  name: string;
  category: string | null;
  character: string | null;
  variant: string | null;
  item_hash: string;
  texture_hash: string;
  thumbnail: string | null;
  file: string | null;
  entry: number | null;
  format: string | null;
  garment: string | null;
  width: number | null;
  height: number | null;
  mips: number | null;
  confidence: string;
  source: string;
  material: Record<string, string | null>;
  references: string[];
  notes: Note[];
};
type Edge = {
  id: string;
  from: string;
  to: string | null;
  type: string;
  source: string;
  platform: string | null;
  version: string | null;
  confidence: string;
  evidence: string;
  date: string;
  notes: string;
};
type Props = {
  api: (path: string, body?: unknown) => Promise<any>;
  base: string;
  changeBase: (url: string) => void;
  go: (page: number) => void;
};
type Level = {
  level: number;
  size: number;
  coverage_128: number;
  partial_pixels: number;
  outside_changed?: boolean;
  difference?: {
    mae_rgba: number[];
    max_rgba: number[];
    psnr_rgb_db: number | null;
    ssim_global_black: number;
    ssim_global_white: number;
    mae_linear_premult_rgb: number[];
  };
};
const original = "/api/quality/original";
const white = "4215264C";
const navy = "34428AA7";
const path = "/api/materials";
const title = (i: Item) => [i.name, i.variant].filter(Boolean).join(" · ");

function Quality({ api }: Pick<Props, "api">) {
  const [report, set] = useState<{ levels: Level[]; reference: string }>();
  const [level, select] = useState(0);
  const [failed, fail] = useState(false);
  useEffect(() => {
    api("/api/quality")
      .then(set)
      .catch(() => fail(true));
  }, [api]);
  if (failed)
    return (
      <p>
        O Pack v1 auditado não está disponível neste workspace. A composição e
        os testes de orientação continuam disponíveis.
      </p>
    );
  if (!report) return <p role="status">Conferindo os nove níveis…</p>;
  const v = report.levels[level];
  return (
    <div>
      <p>
        M&M TEST 001 · DDS BC7 sRGB do pacote auditado. A composição aberta no
        editor tem exportação PNG separada.
      </p>
      <div className="ms-line">
        {report.levels.map((l) => (
          <button
            key={l.level}
            aria-pressed={level === l.level}
            onClick={() => select(l.level)}
          >
            Mip {l.level}
          </button>
        ))}
      </div>
      <div className="ms-mip">
        <img src={"/api/quality/mip/" + level} alt={"Mip " + level} />
        <div>
          <h3>
            {v.size} × {v.size} · {(v.coverage_128 * 100).toFixed(2)}% com alfa
            ≥ 128
          </h3>
          <p>
            {v.partial_pixels} pixels parcialmente transparentes. Referência{" "}
            {report.reference}
            {level > 0 ? " redimensionada com Lanczos" : ""}.
          </p>
          {v.difference && (
            <>
              <p>
                Erro médio RGBA · {v.difference.mae_rgba.join(" / ")}
                <br />
                Máximo · {v.difference.max_rgba.join(" / ")}
                <br />
                PSNR RGB ·{" "}
                {v.difference.psnr_rgb_db === null
                  ? "sem diferença"
                  : v.difference.psnr_rgb_db + " dB"}
                <br />
                SSIM global em preto / branco · {
                  v.difference.ssim_global_black
                }{" "}
                / {v.difference.ssim_global_white}
                <br />
                Erro RGB linear pré-multiplicado (0–1) ·{" "}
                {v.difference.mae_linear_premult_rgb.join(" / ")}
              </p>
              {v.outside_changed !== undefined && (
                <p>
                  {v.outside_changed
                    ? "Há diferenças externas ao retângulo."
                    : "Exterior da estampa preservado em relação ao PNG."}
                </p>
              )}
            </>
          )}
          <div className="ms-line">
            <a download="qualidade.json" href="/api/quality">
              Métricas JSON
            </a>
            <a href="/api/quality/pack">
              <Download size={15} />
              Pack v1 auditado
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}

function Graph({ api, texture }: { api: Props["api"]; texture: string }) {
  const [edges, set] = useState<Edge[]>([]);
  const [problem, fail] = useState(false);
  const [filter, search] = useState("");
  useEffect(() => {
    let live = true;
    api(path + "/graph?texture=" + texture)
      .then((d) => {
        if (live) set(d.edges);
      })
      .catch(() => {
        if (live) fail(true);
      });
    return () => {
      live = false;
    };
  }, [texture, api]);
  if (problem) return <p role="alert">Falha ao consultar o grafo.</p>;
  const shown = edges.filter((e) =>
    [e.from, e.type, e.to, e.confidence]
      .join(" ")
      .toLowerCase()
      .includes(filter.toLowerCase()),
  );
  return (
    <div>
      <div className="ms-line">
        <input
          placeholder="Filtrar vínculos"
          aria-label="Filtrar vínculos"
          value={filter}
          onChange={(e) => search(e.target.value)}
        />
        <span>
          {shown.length} de {edges.length} vínculos
        </span>
        <a download="grafo.json" href={path + "/graph?texture=" + texture}>
          Grafo JSON
        </a>
      </div>
      <div className="ms-scroll">
        {shown.map((e) => (
          <details key={e.id}>
            <summary>
              {e.from} → <b>{e.type}</b> → {e.to ?? "Desconhecido"}
            </summary>
            <p>
              {e.confidence} · {e.source} · {e.platform} {e.version} · {e.date}
              <br />
              {e.evidence} {e.notes}
              <br />
              {e.id}
            </p>
          </details>
        ))}
      </div>
    </div>
  );
}

function Compare({ a, b }: { a: Item; b: Item }) {
  const rows = (i: Item): Record<string, string | null> => ({
    ...i.material,
    Item: i.item_hash,
    "Nome interno": i.garment,
    Textura: i.texture_hash,
    Arquivo: i.file,
    Entrada: i.entry?.toString() ?? null,
    Formato: i.format,
    Dimensões: i.width && i.height ? i.width + " × " + i.height : null,
    Mipmaps: i.mips?.toString() ?? null,
  });
  const left = rows(a),
    right = rows(b);
  return (
    <>
      <p>
        Valores brutos. A cor final e a interpretação dos campos MaskTint,
        MaskFlags e Uv continuam em investigação.
      </p>
      <div className="ms-scroll">
        <table>
          <thead>
            <tr>
              <th>Campo</th>
              <th>{title(a)}</th>
              <th>{title(b)}</th>
            </tr>
          </thead>
          <tbody>
            {[...new Set([...Object.keys(left), ...Object.keys(right)])].map(
              (k) => (
                <tr key={k} className={left[k] !== right[k] ? "ms-diff" : ""}>
                  <th>{k}</th>
                  <td>{left[k] ?? "Desconhecido"}</td>
                  <td>{right[k] ?? "Desconhecido"}</td>
                </tr>
              ),
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}

export default function MaterialStudio({ api, base, changeBase, go }: Props) {
  const [items, update] = useState<Item[]>([]);
  const [selected, pick] = useState(white),
    [other, compare] = useState(navy);
  const [q, query] = useState(""),
    [who, person] = useState(""),
    [what, category] = useState("");
  const [view, show] = useState("");
  const [message, tell] = useState("");
  const [kind, mark] = useState("hypothesis"),
    [text, write] = useState("");
  const [busy, wait] = useState(false);
  useEffect(() => {
    api(path)
      .then((d) => update(d.items))
      .catch((e) => tell(e.message));
  }, [api]);
  const item = items.find((i) => i.item_hash === selected);
  const second = items.find((i) => i.item_hash === other);
  const visible = items.filter(
    (i) =>
      (!who || i.character === who) &&
      (!what || i.category === what) &&
      [
        title(i),
        i.garment,
        i.texture_hash,
        i.item_hash,
        i.entry,
        i.material.name,
        i.material.hash,
        i.material.MaskTextures,
        ...i.references,
      ]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
  async function run(fn: () => Promise<void>) {
    wait(true);
    tell("");
    try {
      await fn();
    } catch (e) {
      tell(e instanceof Error ? e.message : "Falha local.");
    } finally {
      wait(false);
    }
  }
  const filters = (
    field: "character" | "category",
    value: string,
    set: (v: string) => void,
    label: string,
  ) => (
    <select
      aria-label={label}
      value={value}
      onChange={(e) => set(e.target.value)}
    >
      <option value="">{label}</option>
      {[...new Set(items.map((i) => i[field]))].filter(Boolean).map((v) => (
        <option key={v}>{v}</option>
      ))}
    </select>
  );
  function choose(key: string) {
    if (key === other) compare(selected);
    pick(key);
    write("");
    tell("");
  }
  return (
    <section className="ms-panel">
      <div className="ms-line">
        <h2>
          <Shirt size={21} /> Guarda-roupa
        </h2>
        <span className="ms-badge">Simulação local · D</span>
        <button onClick={() => go(14)}>Compatibilidade PS5</button>
      </div>
      <div className="ms-line ms-filters">
        {filters("character", who, person, "Personagem")}
        {filters("category", what, category, "Categoria")}
        <label>
          <Search size={16} />
          <input
            type="search"
            placeholder="Nome, hash ou entrada"
            value={q}
            onChange={(e) => query(e.target.value)}
          />
        </label>
        <button onClick={() => show(view === "import" ? "" : "import")}>
          Importar catálogo
        </button>
      </div>
      {view === "import" && (
        <div>
          <p>
            JSON de origem autorizada, até 1 MiB. Os dados entram como não
            verificados. Consulte ASSET_RELATIONSHIPS em Documentação.
          </p>
          <input
            type="file"
            accept=".json"
            aria-label="Catálogo JSON"
            disabled={busy}
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.target.value = "";
              if (f)
                run(async () => {
                  if (f.size > 1048576) throw Error("Limite de 1 MiB.");
                  const r = await api(
                    path + "/import",
                    JSON.parse(await f.text()),
                  );
                  update(r.items);
                  query("");
                  person("");
                  category("");
                  tell("Catálogo importado localmente.");
                });
            }}
          />
        </div>
      )}
      <div className="ms-cards">
        {visible.map((i) => (
          <button
            key={i.item_hash}
            aria-pressed={selected === i.item_hash}
            onClick={() => choose(i.item_hash)}
            disabled={busy}
          >
            {i.thumbnail ? (
              <img alt="" loading="lazy" src={i.thumbnail} />
            ) : (
              <Shirt
                size={34}
                color={i.item_hash === navy ? "#788ae0" : "#dbcfee"}
              />
            )}
            <span>
              <small>{i.name}</small>
              <strong>{i.variant || i.item_hash}</strong>
              <small>
                {i.entry != null ? "#" + i.entry + " · " : ""}
                {i.references.length} ref.
              </small>
            </span>
          </button>
        ))}
      </div>
      {!visible.length && <p>Nenhuma peça encontrada.</p>}
      {message && <p role="status">{message}</p>}
      {item && (
        <>
          <div className="ms-focus">
            <div>
              <strong>{title(item)}</strong> · {item.character} ·{" "}
              {item.confidence}
              <p>
                {item.file} · #{item.entry} · {item.texture_hash} ·{" "}
                {item.format}
              </p>
              <small>
                {item.references.length > 1
                  ? "Compartilhada"
                  : "Referência no catálogo"}{" "}
                · {item.references.join(" / ")}
              </small>
            </div>
            {selected === white ? (
              <button
                className="primary"
                disabled={busy || base === original}
                onClick={() =>
                  run(async () => {
                    await api(original);
                    changeBase(original);
                  })
                }
              >
                Usar base 1019 <ArrowRight size={16} />
              </button>
            ) : (
              <span className="ms-badge">
                {selected === navy ? "Controle preservado" : "Somente inspeção"}
              </span>
            )}
          </div>
          <div className="ms-line">
            {[
              ["material", "Comparar materiais"],
              ["graph", "Grafo de recursos"],
              ["notes", "Caderno"],
              ["quality", "Qualidade do Pack"],
            ].map(([key, label]) => (
              <button
                key={key}
                aria-expanded={view === key}
                onClick={() => show(view === key ? "" : key)}
              >
                {key === "graph" ? (
                  <GitFork size={16} />
                ) : key === "material" ? (
                  <Microscope size={16} />
                ) : null}
                {label}
              </button>
            ))}
          </div>
          {view === "material" && second && (
            <div>
              <select
                aria-label="Comparar com"
                value={other}
                onChange={(e) => compare(e.target.value)}
              >
                {items
                  .filter((i) => i !== item)
                  .map((i) => (
                    <option key={i.item_hash} value={i.item_hash}>
                      {title(i)}
                    </option>
                  ))}
              </select>
              <Compare a={item} b={second} />
              <small>
                {item.source} · {second.source}
              </small>
            </div>
          )}
          {view === "graph" && (
            <Graph
              api={api}
              key={item.texture_hash}
              texture={item.texture_hash}
            />
          )}
          {view === "quality" && <Quality api={api} />}
          {view === "notes" && (
            <div>
              <div className="ms-line">
                <select
                  aria-label="Tipo de anotação"
                  value={kind}
                  onChange={(e) => mark(e.target.value)}
                >
                  <option value="hypothesis">Hipótese</option>
                  <option value="experiment">Experimento</option>
                </select>
                <input
                  value={text}
                  maxLength={1000}
                  disabled={busy}
                  placeholder="Anotação desta peça"
                  onChange={(e) => write(e.target.value)}
                />
                <button
                  disabled={!text.trim() || busy}
                  onClick={() =>
                    run(async () => {
                      update(
                        (
                          await api(path + "/notes", {
                            item_hash: selected,
                            text,
                            kind,
                          })
                        ).items,
                      );
                      write("");
                    })
                  }
                >
                  Registrar
                </button>
              </div>
              {item.notes.map((n, i) => (
                <p key={i}>
                  {n.date} ·{" "}
                  {n.kind === "hypothesis" ? "Hipótese" : "Experimento"} ·{" "}
                  {n.text}
                </p>
              ))}
            </div>
          )}
        </>
      )}
      <div className="ms-line">
        <small>
          Última base selecionada ·{" "}
          {base === original
            ? "Drip Drops branca 1019"
            : base
              ? "Base do catálogo"
              : "Base sintética"}
          . Selecionar uma peça acima apenas inspeciona seus dados.
        </small>
        {base && (
          <button onClick={() => changeBase("")}>Nova base sintética</button>
        )}
      </div>
    </section>
  );
}
