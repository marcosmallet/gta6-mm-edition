import { Radio, Smartphone, Boxes } from "lucide-react";
import MaterialStudio from "./MaterialStudio";
import Runtime from "./Runtime";
import { inspectProfile } from "./inspectProfile";
import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  Settings2,
  FolderOpen,
  Database,
  Images,
  ScanSearch,
  Shirt as Tee,
  Brush,
  Eye,
  PackageOpen,
  Gamepad2,
  History,
  Activity,
  BookOpen,
  Layers3,
  ArrowRight,
  HardDrive,
  Check,
  Menu,
  Star,
  Download,
  ShieldCheck,
  ChevronRight,
  LockKeyhole,
  Expand,
  X,
} from "lucide-react";
import "./style.css";
import Editor, { Shirt } from "./Editor";

const pages = [
  "Visão geral",
  "Configuração",
  "Explorador",
  "Indexação",
  "Galeria de texturas",
  "Pesquisa inteligente",
  "Camiseta Vice City",
  "Editor de estampas",
  "Prévia",
  "Exportação",
  "Conexão PS5",
  "Backups",
  "Diagnósticos",
  "Documentação",
  "Runtime Compatibility",
  "Evidence Registry",
  "Material Studio",
];
const icons = [
  LayoutDashboard,
  Settings2,
  FolderOpen,
  Database,
  Images,
  ScanSearch,
  Tee,
  Brush,
  Eye,
  PackageOpen,
  Gamepad2,
  History,
  Activity,
  BookOpen,
  Layers3,
  ShieldCheck,
  Boxes,
];
const groups: Record<number, string> = {
  0: "Espaço de trabalho",
  2: "Recursos",
  7: "Personalização",
  10: "Sistema",
  14: "Validação",
};
const labels: Record<string, string> = {
  source: "Pasta do jogo ou imagens soltas",
  workspace: "Workspace local ou externo",
  exe: "Executável PS5 autorizado (opcional)",
  cli: "OpenRage CLI",
  title: "Title ID",
  version: "Versão",
  platform: "Plataforma",
  ip: "IP privado do PS5 (opcional)",
  port: "Porta FTP",
};
type Data = Record<string, any>;
const cat = "/api/catalog";
async function api(
  path: string,
  body?: any,
  method = body === undefined ? "GET" : "POST",
) {
  const form = body instanceof FormData;
  const res = await fetch(path, {
    method,
    headers: form ? {} : { "Content-Type": "application/json" },
    body: form ? body : JSON.stringify(body),
  });
  if (!res.ok) {
    const d = await res.json().catch(() => ({}));
    throw Error(
      typeof d.detail === "string"
        ? d.detail
        : "Operação recusada. Confira os dados.",
    );
  }
  return res.headers.get("content-type")?.includes("json")
    ? res.json()
    : res.blob();
}
const gib = (n: number) =>
  n ? (n / 2 ** 30).toFixed(1).replace(".", ",") + " GB" : "—";
function Sunset() {
  return (
    <svg
      className="sunset"
      viewBox="0 0 820 380"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor="#231745" />
          <stop offset=".52" stopColor="#88437e" />
          <stop offset=".72" stopColor="#f07c95" />
          <stop offset="1" stopColor="#311c59" />
        </linearGradient>
        <linearGradient id="sun" x2="0" y2="1">
          <stop stopColor="#fff1b0" />
          <stop offset="1" stopColor="#ff5a93" />
        </linearGradient>
        <pattern
          id="lights"
          width="13"
          height="17"
          patternUnits="userSpaceOnUse"
        >
          <rect width="4" height="6" fill="#ffc5db" opacity=".26" />
        </pattern>
        <g id="palm" fill="#130e2c">
          <path d="M-10 310Q35 94 0 0Q45 77 14 310Z" />
          {[-160, -125, -90, -50, -20, 20, 55, 100, 140].map((a, i) => (
            <path
              key={a}
              transform={
                "rotate(" + a + ") scale(" + (i % 2 ? 0.8 : 1.15) + ")"
              }
              d="M0 0Q60 -48 114 21L80 5L79 12L59 0L60 7L40 -4L40 1Q22 -6 0 4"
            />
          ))}
        </g>
      </defs>
      <rect width="820" height="380" fill="url(#sky)" />
      <circle cx="410" cy="190" r="117" fill="url(#sun)" />
      {Array.from({ length: 8 }, (_, i) => (
        <rect
          key={i}
          x="290"
          y={152 + i * 15}
          width="240"
          height={i + 1}
          fill="#9c4979"
          opacity=".65"
        />
      ))}
      {[0, 1].map((j) => (
        <g key={j} opacity={j ? 1 : 0.48}>
          {Array.from({ length: 32 }, (_, i) => {
            const h = 27 + ((i * 53 + j * 49) % 97) * (j ? 0.76 : 1);
            return (
              <g
                key={i}
                transform={
                  "translate(" + i * 27 + "," + (290 - h - j * 6) + ")"
                }
              >
                <rect
                  width="29"
                  height={h + 8}
                  fill={j ? "#291944" : "#572859"}
                />
                <rect x="6" y="-9" width="16" height="9" fill="#39214b" />
                <rect width="24" height={h} fill="url(#lights)" />
              </g>
            );
          })}
        </g>
      ))}
      <rect y="290" width="820" height="90" fill="#291a48" />
      {Array.from({ length: 36 }, (_, i) => (
        <path
          key={i}
          stroke="#f28cb0"
          opacity=".28"
          d={
            "M" +
            ((i * 103) % 800) +
            " " +
            (291 + ((i * 17) % 78)) +
            "h" +
            (25 + ((i * 5) % 135))
          }
        />
      ))}
      <use href="#palm" transform="translate(75 80) rotate(9)" />
      <use href="#palm" transform="translate(758 125) scale(-.9 .9)" />
      <use href="#palm" transform="translate(805 32) scale(-1.3 1.3)" />
    </svg>
  );
}
function TransferStatus() {
  const [state, setState] = useState<Data>({});
  useEffect(() => {
    let active = true;
    const update = () =>
      api("/api/transfer")
        .then((r) => {
          if (active) setState(r);
        })
        .catch(() => {});
    update();
    const timer = setInterval(update, 10000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);
  if (!state.total) return null;
  const gb = (n: number) =>
    (n / 1e9).toLocaleString("pt-BR", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
  return (
    <section style={{ marginBottom: 20 }}>
      <div className="row">
        <h2>PS5 → HD externo</h2>
        <b>
          {gb(state.done)} de {gb(state.total)} GB
        </b>
      </div>
      <progress
        style={{ width: "100%", accentColor: "var(--pink)", margin: "14px 0" }}
        value={state.done}
        max={state.total}
      />
      <div className="row">
        <small>
          {state.count} de {state.files} arquivos verificados{" "}
          {state.partial && " · " + state.partial}
        </small>
        <small>
          {state.textures.toLocaleString("pt-BR")} texturas indexadas ·{" "}
          {state.names.toLocaleString("pt-BR")} com nome
        </small>
      </div>
    </section>
  );
}
function App() {
  const [page, setPage] = useState(0),
    [menu, toggle] = useState(false),
    [c, C] = useState<Data>({}),
    [saved, Save] = useState<Data>({}),
    [d, D] = useState<Data>({}),
    [s, S] = useState<Data>({}),
    [msg, M] = useState(""),
    [base, B] = useState(""),
    [rep, R] = useState<Data>({}),
    [docs, Docs] = useState<Data>({}),
    [doc, Doc] = useState("QUICK_START"),
    [result, Result] = useState("");
  const refresh = () => {
    api("/api/diagnostics").then(D).catch(err);
    api(cat + "/status")
      .then(S)
      .catch(err);
  };
  function err(e: Error) {
    M(e.message);
  }
  useEffect(() => {
    api("/api/config")
      .then((v) => {
        C(v);
        Save(v);
      })
      .catch(err);
    refresh();
    api("/api/docs").then(Docs).catch(err);
  }, []);
  useEffect(() => {
    if (s.running) {
      const t = setTimeout(refresh, 1000);
      return () => clearTimeout(t);
    }
  }, [s]);
  useEffect(() => {
    const nav = document.querySelector("nav");
    const target = nav?.querySelector("button.active");
    if (nav && target) {
      const edge =
        target.getBoundingClientRect().bottom -
        nav.getBoundingClientRect().bottom;
      if (edge > 0) nav.scrollTop += edge + 8;
    }
  }, [page]);
  function go(i: number) {
    if (i === 9 && latest)
      api("/api/report/" + latest)
        .then(R)
        .catch(err);
    C(saved);
    setPage(i);
    toggle(false);
    M("");
    Result("");
    window.scrollTo(0, 0);
    refresh();
  }
  async function action(path: string, body: any = {}, method = "POST") {
    try {
      const r = await api(path, body, method);
      refresh();
      M(r.message || "Operação concluída.");
      return r;
    } catch (e) {
      err(e as Error);
    }
  }
  const edit = (url: string) => {
    B(url);
    go(7);
  };
  const next = !c.source ? 1 : !s.total ? 3 : !s.confirmed ? 6 : 7;
  const list = [
    ["Arquivos indexados", s.total, FolderOpen],
    ["Imagens soltas", s.images, Images],
    ["Projetos salvos", d.project ? 1 : 0, Layers3],
    ["Espaço livre", gib(d.free), HardDrive],
  ] as const;
  const latest = rep.id || d.reports?.[0];
  return (
    <div className="app">
      <aside className={menu ? "open" : ""}>
        <div className="brand">
          <span>
            <Layers3 size={26} />
          </span>
          <div>
            M&M<small>Texture Studio</small>
          </div>
        </div>
        <nav>
          {pages.map((label, i) => {
            const Icon = icons[i];
            return (
              <div key={i}>
                {groups[i] && <h6>{groups[i]}</h6>}
                {i === 7 && (
                  <>
                    <a
                      className="tribute"
                      href="/mm/index.html#fm"
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      <Radio size={17} />
                      M&amp;M FM
                    </a>
                    <a
                      className="tribute"
                      href="/mm/index.html#phone"
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      <Smartphone size={17} />
                      M&amp;M Phone
                    </a>
                  </>
                )}
                <button
                  className={page === i ? "active" : ""}
                  onClick={() => go(i)}
                >
                  <Icon size={17} />
                  {label}
                </button>
              </div>
            );
          })}
        </nav>
        <div className="local">
          <LockKeyhole size={15} /> Processamento local
        </div>
      </aside>
      <main>
        <header>
          <button className="mobile" onClick={() => toggle(!menu)}>
            <Menu />
          </button>
          <strong>
            GTA VI <em>•</em> M&M Edition
          </strong>
          <span className="grow" />
          <small className="online">● &nbsp; Localhost</small>
          <button onClick={() => go(10)}>
            <Gamepad2 size={18} /> PS5
          </button>
        </header>
        <article>
          <div className="row heading">
            <h1>{pages[page]}</h1>
            {page === 0 && (
              <button className="primary" onClick={() => go(next)}>
                {
                  [
                    "",
                    "Configurar origem",
                    "",
                    "Iniciar indexação",
                    "",
                    "",
                    "Investigar camiseta",
                    "Abrir editor",
                  ][next]
                }
                <ArrowRight size={17} />
              </button>
            )}
          </div>
          {(page === 0 || page === 3 || page === 6) && <TransferStatus />}
          {msg && (
            <div role="status" className="notice">
              {msg}
              <button onClick={() => M("")}>
                <X size={16} />
              </button>
            </div>
          )}
          {page === 0 && (
            <>
              <div className="metrics">
                {list.map(([label, value, Icon], i) => (
                  <section key={label}>
                    <i className={"tone" + i}>
                      <Icon />
                    </i>
                    <div>
                      <small>{label}</small>
                      <b>{value ?? "—"}</b>
                    </div>
                  </section>
                ))}
              </div>
              <div className="dash">
                <section className="feature">
                  <div className="row">
                    <div>
                      <label>PROJETO 001</label>
                      <h2>Camiseta Vice City</h2>
                    </div>
                    <span className="chip">Simulação 2D</span>
                  </div>
                  <div className="stage">
                    <Sunset />
                    <div>
                      <Shirt original />
                      <strong>Base sintética</strong>
                    </div>
                    <div>
                      <Shirt />
                      <strong>Personalizada</strong>
                    </div>
                  </div>
                  <div className="row">
                    <small>Estampa de teste · M&amp;M TEST 001</small>
                    <button onClick={() => edit("")}>
                      <Brush size={16} />
                      Abrir editor
                    </button>
                  </div>
                </section>
                <section>
                  <h2>Etapas do projeto</h2>
                  <p>Validação da camiseta no modo história</p>
                  {[
                    "Localizar recurso",
                    "Extrair textura",
                    "Editar estampa",
                    "Validar PNG",
                    "Homologar no PS5",
                  ].map((name, i) => {
                    const done = [
                      s.confirmed,
                      false,
                      d.project,
                      latest,
                      c.approved,
                    ][i];
                    return (
                      <button
                        className="step"
                        key={i}
                        onClick={() => go([6, 2, 7, 9, 10][i])}
                      >
                        <i className={done ? "done" : ""}>
                          {done ? <Check size={16} /> : i + 1}
                        </i>
                        <div>
                          {name}
                          <small>
                            {done
                              ? [
                                  "Seleção manual",
                                  "",
                                  "Projeto salvo",
                                  "Exportação local",
                                  "Relato manual",
                                ][i]
                              : [
                                  "Em investigação",
                                  "Pendente",
                                  "Teste disponível",
                                  "Pendente",
                                  "Sem confirmação",
                                ][i]}
                          </small>
                        </div>
                        <ChevronRight size={16} />
                      </button>
                    );
                  })}
                </section>
              </div>
              <section className="environment">
                <h2>Ambiente local</h2>
                <div className="row">
                  {[
                    ["OpenRage", d.cli],
                    ["Perfil informado", c.platform + " · " + c.title],
                    ["Versão informada", c.version],
                    ["Origem", c.source || "Não configurada"],
                  ].map(([k, v]) => (
                    <div key={k}>
                      <small>{k}</small>
                      {v}
                    </div>
                  ))}
                </div>
              </section>
            </>
          )}
          {page === 1 && (
            <section>
              <h2>Arquivos e armazenamento</h2>
              <p>
                Use uma pasta dedicada fora do OneDrive. Backups ficam dentro do
                workspace. Perfil informado, sem detecção automática do jogo.
              </p>
              <div className="fields">
                {Object.entries(labels).map(([k, v]) => (
                  <label key={k}>
                    {v}
                    <input
                      value={c[k] ?? ""}
                      onChange={(e) => C({ ...c, [k]: e.target.value })}
                    />
                  </label>
                ))}
              </div>
              <button
                className="primary"
                onClick={async () => {
                  const updated = await action("/api/config", c, "PUT");
                  if (updated) {
                    C(updated);
                    Save(updated);
                    B("");
                    R({});
                    M(
                      "Configuração salva. Abra Indexação para ler os arquivos.",
                    );
                  }
                }}
              >
                Verificar e salvar
              </button>
            </section>
          )}
          {[2, 4, 5, 6].includes(page) && (
            <Gallery
              key={page}
              {...{ page, s, edit, refresh, err, go, latest }}
            />
          )}
          {page === 3 && (
            <section>
              <h2>Inventário incremental</h2>
              <p>{c.source || "Configure uma pasta primeiro."}</p>
              <p>
                {s.message} · {s.scanned} examinados · {s.changed} atualizados ·{" "}
                {s.errors} erros
              </p>
              {s.running && <progress />}
              <div className="row">
                <button
                  className="primary"
                  disabled={!c.source}
                  onClick={() =>
                    action(cat + (s.running ? "/cancel" : "/scan"))
                  }
                >
                  {s.running ? "Cancelar" : "Iniciar ou retomar"}
                </button>
                <button onClick={() => go(c.source ? 2 : 1)}>
                  {c.source ? "Ver explorador" : "Configurar origem"}
                </button>
                <button
                  onClick={() => action(cat + "/cache", undefined, "DELETE")}
                >
                  Limpar miniaturas
                </button>
              </div>
              <p>
                Leitura serial. Sem cópia do jogo. Os pacotes são inspecionados
                individualmente no Explorador.
              </p>
            </section>
          )}
          {page === 16 && (
            <MaterialStudio api={api} base={base} changeBase={B} go={go} />
          )}
          <div hidden={page !== 7 && page !== 8 && page !== 16}>
            {saved.workspace && (
              <Editor
                key={saved.workspace}
                studio={page === 16}
                white={base === "/api/quality/original"}
                openStudio={() => go(16)}
                base={base}
                approved={!!c.approved}
                preview={page === 8}
                onExport={async (original, modified, area) => {
                  const r = await action("/api/export", {
                    original,
                    modified,
                    area,
                    base,
                  });
                  if (r) {
                    R(r);
                    go(9);
                  }
                }}
              />
            )}
          </div>
          {page === 9 && (
            <section>
              <h2>{latest ? "PNG validado" : "Nenhuma exportação"}</h2>
              <p>
                Intermediário local. A validação compara a base do canvas e a
                imagem reaberta. Não comprova compatibilidade com o jogo.
              </p>
              <div className="row">
                <button onClick={() => go(7)}>Editar estampa</button>
                {latest && (
                  <>
                    <a href={"/api/png/" + latest}>
                      <Download size={16} />
                      Baixar PNG
                    </a>
                    <a href={"/api/package/" + latest}>Pacote de alterações</a>
                    {rep.ttpf && (
                      <button
                        onClick={() =>
                          action("/api/rage", {
                            ...rep.ttpf,
                            action: "replace",
                            export: latest,
                          })
                        }
                      >
                        Gerar cópia TTPF experimental
                      </button>
                    )}
                    <button
                      onClick={async () => {
                        const r = await action("/api/simulate/" + latest);
                        if (r) Result(JSON.stringify(r, null, 2));
                      }}
                    >
                      Simular transferência
                    </button>
                  </>
                )}
              </div>
              <pre>{result || JSON.stringify(rep, null, 2)}</pre>
              {d.reports?.map((id: string) => (
                <button
                  key={id}
                  onClick={() =>
                    api("/api/report/" + id)
                      .then((r) => {
                        R(r);
                        Result("");
                      })
                      .catch(err)
                  }
                >
                  Relatório · {id}
                </button>
              ))}
            </section>
          )}
          {page === 10 && (
            <section>
              <h2>PS5 · modo história offline</h2>
              <ConsoleCheck
                key={saved.version}
                version={saved.version}
                report={d.console}
              />
              <p>
                Sem carregador nativo validado. Este teste só lê a saudação FTP
                do endereço configurado. Não envia arquivos.
              </p>
              <div className="row">
                <button onClick={() => go(1)}>Configurar endereço</button>
                <button disabled={!c.ip} onClick={() => action("/api/ftp")}>
                  Testar FTP · {c.ip || "sem IP"}
                </button>
              </div>
              <p>
                <label>
                  <input
                    type="checkbox"
                    checked={!!c.approved}
                    onChange={async (e) => {
                      const v = { ...c, approved: e.target.checked };
                      if (await action("/api/config", v, "PUT")) {
                        C(v);
                        Save(v);
                      }
                    }}
                  />{" "}
                  Confirmo que vi M&amp;M TEST 001 na camiseta dentro do jogo no
                  PS5 e conferi a restauração da peça original. Liberar fotos
                  privadas.
                </label>
              </p>
              <small>
                Declaração manual. A ferramenta não verifica o console.
              </small>
            </section>
          )}
          {page === 11 && (
            <section>
              <h2>Versões do projeto</h2>
              <p>
                O projeto atual é preservado antes de cada restauração. Depois,
                use Reabrir no editor.
              </p>
              <button onClick={() => action("/api/backup")}>
                Criar backup
              </button>
              {d.backups?.map((n: string) => (
                <p key={n}>
                  <button onClick={() => action("/api/restore/" + n)}>
                    Restaurar ·{" "}
                    {new Date(+n.split("-")[1] / 1e6).toLocaleString()} ·{" "}
                    {n.slice(-8)}
                  </button>
                </p>
              ))}
            </section>
          )}
          {page === 12 && (
            <section>
              <h2>
                <ShieldCheck /> Diagnóstico local
              </h2>
              <pre>
                {JSON.stringify({ ambiente: d, indexação: s }, null, 2)}
              </pre>
              <button onClick={refresh}>Atualizar</button>
            </section>
          )}
          {(page === 14 || page === 15) && (
            <Runtime registry={page === 15} open={go} />
          )}
          {page === 13 && (
            <section>
              <select value={doc} onChange={(e) => Doc(e.target.value)}>
                {Object.keys(docs).map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
              <pre>{docs[doc]}</pre>
            </section>
          )}
        </article>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

function ConsoleCheck({ version, report }: { version: string; report?: Data }) {
  const [restore, setRestore] = useState<Data>();
  const [message, setMessage] = useState("");
  useEffect(() => {
    api("/api/rage/probe?color=true")
      .then((data) => setRestore(data.localRestore))
      .catch(() => setRestore(undefined));
  }, []);
  return (
    <>
      {report && (
        <div>
          <h3>Consulta de {report.checked.split("-").reverse().join("/")}</h3>
          <p>
            ShadowMount+ {report.manager} · {inspectProfile(report, version)}
          </p>
          {report.installed_pkg && report.manager === "1.7beta12" && (
            <p>
              <strong>Redirecionamento desaconselhado.</strong> O relato 239 do
              ShadowMount+ registra falha com um RPF original neste título em
              pacote instalado. O carregamento de TTPF continua sem validação.
            </p>
          )}
        </div>
      )}
      {restore && (
        <p>
          <strong>Restauração verificada no HD</strong> · {restore.blocks}{" "}
          blocos recuperados em arquivo temporário. O SHA-256 coincidiu com o
          original. O teste no PS5 segue pendente.
        </p>
      )}
      <details>
        <summary>Conferir versão por arquivo local</summary>
        <p>
          Escolha o param.json do jogo ou um registro individual do
          ShadowMount+. O navegador lê o JSON sem guardar ou enviar o arquivo. A
          conferência não autoriza instalação.
        </p>
        <label>
          Metadados do jogo
          <input
            type="file"
            accept=".json"
            onChange={async (event) => {
              const input = event.currentTarget;
              const file = input.files?.[0];
              if (!file) return;
              input.disabled = true;
              try {
                if (file.size > 1048576) throw new Error();
                setMessage(
                  inspectProfile(JSON.parse(await file.text()), version),
                );
              } catch {
                setMessage("Use um JSON válido de até 1 MiB.");
              } finally {
                input.disabled = false;
                input.value = "";
              }
            }}
          />
        </label>
        <p aria-live="polite">{message}</p>
      </details>
    </>
  );
}

function ProbeComparison({ color = false }: { color?: boolean }) {
  const [probe, setProbe] = useState<Data>({});
  useEffect(() => {
    api("/api/rage/probe?color=" + color)
      .then(setProbe)
      .catch(() => setProbe({}));
  }, [color]);
  if (!probe.hash) return null;
  if (color)
    return (
      <section>
        <h2>Drip Drops Mascot branca · teste de cores no HD</h2>
        <p>
          Entrada {probe.entry} de decorations_3_3.ttpf · {probe.hash} ·{" "}
          {probe.size} · {probe.format}
        </p>
        <div
          style={{
            display: "flex",
            gap: 16,
            flexWrap: "wrap",
            justifyContent: "center",
          }}
        >
          <figure style={{ margin: 0, maxWidth: "100%" }}>
            <img
              width="260"
              style={{ maxWidth: "100%" }}
              src="/api/rage/candidates/3/1019"
              alt="Estampa original da Drip Drops Mascot"
            />
            <figcaption>Original · miniatura local</figcaption>
          </figure>
          <figure style={{ margin: 0, maxWidth: "100%" }}>
            <img
              width="267"
              style={{ maxWidth: "100%" }}
              src="/api/rage/probe/comparison?color=true"
              alt="M&M TEST 001 com degradê e cinco cores"
            />
            <figcaption>Cópia reaberta · recorte sobre branco</figcaption>
          </figure>
        </div>
        <p>
          Uma peça na tabela analisada usa essa estampa. Nas cinco amostras de
          cor, a diferença máxima por canal foi de {probe.maxSampleError} em
          255. A aparência no PS5 ainda precisa de validação.
        </p>
        {probe.audit && (
          <p>
            <strong>Comparação das {probe.audit.total} texturas no HD</strong> ·{" "}
            {probe.audit.unchanged} exportações DDS idênticas, incluindo a
            azul-marinho (674). Somente a estampa branca (1019) mudou, nas{" "}
            {probe.audit.levels} resoluções. O jogo no PS5 ainda não foi
            testado.
          </p>
        )}
        <small>Relatório local · {probe.report}</small>
      </section>
    );
  return (
    <section>
      <h2>Contorno em duas linhas · ensaio local</h2>
      <p>
        Entrada {probe.entry} de decorations_2_3.ttpf · {probe.hash} ·{" "}
        {probe.size} · {probe.format}
      </p>
      <img
        style={{
          display: "block",
          width: "100%",
          maxWidth: 860,
          margin: "auto",
        }}
        src="/api/rage/probe/comparison"
        alt="Estampa de contorno e teste M&M reextraído do pacote experimental."
      />
      <p>
        A captura da Camiseta Vice City Contorno Branco ($36, 9 de 12) coincide
        com o desenho da entrada 912. O verde pode representar uma máscara. Oito
        chaves compartilham a estampa, incluindo as versões branca e aqua. O
        teste acima foi feito no HD, sem carregamento no PS5.
      </p>
      <small>Relatório local · {probe.report}</small>
    </section>
  );
}

function CandidateBrowser({ edit, err }: Data) {
  const [query, Q] = useState(""),
    [group, G] = useState("-1"),
    [page, P] = useState(1),
    [data, D] = useState<Data>({}),
    [tick, T] = useState(0),
    [busy, B] = useState(false);
  useEffect(() => {
    let active = true;
    const t = setTimeout(
      () =>
        api(
          "/api/rage/candidates?" +
            new URLSearchParams({ q: query, group, page: String(page) }),
        )
          .then((r) => {
            if (active) D(r);
          })
          .catch(err),
      200,
    );
    return () => {
      active = false;
      clearTimeout(t);
    };
  }, [query, group, page, tick]);
  if (!data.total && !query && group === "-1") return null;
  return (
    <section>
      <h2>Estampas de personagens · {data.total} candidatas</h2>
      <p>
        A hipótese visual fica em primeiro lugar. Recortes sRGB e BC7 com
        transparência. As cores podem representar máscaras. A pontuação favorece
        duas linhas e pistas de texto do OCR local. Abra a entrada para conferir
        a textura completa.
      </p>
      <div className="row">
        <input
          className="grow"
          placeholder="VICE, CITY, índice ou hash"
          value={query}
          onChange={(e) => {
            Q(e.target.value);
            P(1);
          }}
        />
        <select
          value={group}
          onChange={(e) => {
            G(e.target.value);
            P(1);
          }}
        >
          <option value="-1">Todos os pacotes</option>
          {[0, 1, 2, 3].map((n) => (
            <option key={n} value={n}>
              decorations_{n}_3
            </option>
          ))}
        </select>
        <button onClick={() => T(tick + 1)}>Atualizar</button>
      </div>
      <div className="gallery">
        {data.items?.map((i: Data) => (
          <div className="asset" key={i.pack + "-" + i.index}>
            <button
              disabled={busy}
              className="thumb"
              onClick={() => {
                B(true);
                api("/api/rage", {
                  origin: "data/ttdb/peds/decorations_" + i.pack + "_3.ttpf",
                  action: "png",
                  index: i.index,
                })
                  .then((r) => edit(r.url))
                  .catch(err)
                  .finally(() => B(false));
              }}
            >
              <img
                loading="lazy"
                alt={"Editar entrada " + i.index}
                src={"/api/rage/candidates/" + i.pack + "/" + i.index}
              />
            </button>
            <b>
              decorations_{i.pack}_3 · #{i.index}
            </b>
            <small>
              {i.hash} · {i.score} pts
            </small>
            {i.reviewed ? (
              <p style={{ color: "var(--pink)" }}>{i.label}</p>
            ) : (
              <small title={i.label}>
                {i.label || "Sem texto reconhecido"}
              </small>
            )}
          </div>
        ))}
      </div>
      <div className="row">
        <button disabled={page === 1} onClick={() => P(page - 1)}>
          Anterior
        </button>
        Página {page} de {Math.max(1, Math.ceil(data.total / 24))}
        <button disabled={page * 24 >= data.total} onClick={() => P(page + 1)}>
          Próxima
        </button>
      </div>
    </section>
  );
}
function Gallery({ page, s, edit, refresh, err, go, latest }: Data) {
  const [filters, F] = useState<Data>({ page: 1, rank: page >= 5 }),
    [rows, Rows] = useState<Data>({}),
    [zoom, Z] = useState<Data>(),
    [channel, Ch] = useState(""),
    [scale, Scale] = useState(1),
    [sel, Sel] = useState<number[]>([]),
    [tick, T] = useState(0);
  const [hits, Hits] = useState<Data[]>([]),
    [query, Q] = useState(""),
    [pack, P] = useState<Data>(),
    [out, O] = useState<Data>({}),
    [busy, Busy] = useState(false);
  useEffect(() => {
    let active = true;
    const t = setTimeout(() => {
      if (s.total)
        api(cat + "/search?" + new URLSearchParams(filters))
          .then((r) => {
            if (active) Rows(r);
          })
          .catch(err);
    }, 180);
    return () => {
      active = false;
      clearTimeout(t);
    };
  }, [filters, s.total, tick]);
  function change(p: Data) {
    F({ ...filters, page: 1, ...p });
    Sel([]);
  }
  async function update(path: string, body: any = {}, method = "POST") {
    try {
      await api(cat + path, body, method);
      refresh();
      T(tick + 1);
    } catch (e) {
      err(e);
    }
  }
  async function zip(ids: number[]) {
    try {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(await api(cat + "/export", ids));
      a.download = "texturas.zip";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 30000);
    } catch (e) {
      err(e);
    }
  }
  async function inspect(action: string, extra: Data = {}) {
    Busy(true);
    O({});
    try {
      const r = await api("/api/rage", {
        ...pack,
        action,
        export: latest || "",
        ...extra,
      });
      O(r);
      if (r.url) edit(r.url);
    } catch (e) {
      err(e);
    } finally {
      Busy(false);
    }
  }
  function select(origin: string) {
    P({ origin, inner: "", index: 0, page: 1, q: "" });
    O({});
    window.scrollTo(0, 0);
  }
  if (!s.total)
    return (
      <section>
        <h2>Catálogo vazio</h2>
        <p>
          Configure uma origem e execute a indexação para pesquisar recursos.
        </p>
        <button className="primary" onClick={() => go(1)}>
          Configurar origem
        </button>{" "}
        <button onClick={() => go(3)}>Indexação</button>
      </section>
    );
  return (
    <>
      {page >= 5 && (
        <section>
          <h2>
            {page === 6
              ? "Investigação · Contorno Branco"
              : "Similaridade visual"}
          </h2>
          <p>
            Jason · $36 · variante visual 9 de 12. Compare com a azul. A
            pontuação combina pistas, sem confirmar identidade ou material.
          </p>
          <div className="row">
            <label>
              Referência recortada{" "}
              <input
                type="file"
                accept="image/png,image/jpeg"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) {
                    const b = new FormData();
                    b.append("file", f);
                    update("/reference", b);
                  }
                }}
              />
            </label>
            {s.reference && (
              <button onClick={() => update("/reference", null, "DELETE")}>
                Remover referência
              </button>
            )}
            <small>
              {s.confirmed
                ? "Seleção manual #" + s.confirmed
                : "Sem candidato confirmado"}
            </small>
          </div>
        </section>
      )}
      {page === 6 && <ProbeComparison color />}
      {page === 6 && <ProbeComparison />}
      {page === 6 && <CandidateBrowser edit={edit} err={err} />}
      {page >= 5 && (
        <section>
          <h2>Entradas RPF9 e TTPF já consultadas</h2>
          <p>
            Pesquise nomes, hashes e tipos nos níveis abertos pelo Explorador.
            Até 100 correspondências por busca. Reabra o pacote para atualizar
            os dados.
          </p>
          <div className="row">
            <input
              className="grow"
              placeholder="Ex.: wardrobe"
              value={query}
              onChange={(e) => Q(e.target.value)}
            />
            <button
              onClick={() =>
                api("/api/rage/search?q=" + encodeURIComponent(query))
                  .then((items: Data[]) => {
                    Hits(items);
                    if (!items.length)
                      err(new Error("Nenhuma entrada nos índices já abertos."));
                  })
                  .catch(err)
              }
            >
              Pesquisar nos índices
            </button>
          </div>
          {hits.map((h, i) => (
            <div className="row entry" key={i}>
              <span>
                {h.origin} · {h.inner} · {h.item.name} · {h.item.hash} ·{" "}
                {h.item.kind}
              </span>
              <button
                onClick={() => {
                  P({
                    origin: h.origin,
                    inner: h.inner,
                    q: h.item.hash,
                    index: h.item.index,
                    page: 1,
                  });
                  O({});
                }}
              >
                Selecionar pacote
              </button>
            </div>
          ))}
        </section>
      )}
      {pack && (
        <section>
          <div className="row">
            <h2>OpenRage · {pack.origin}</h2>
            <button onClick={() => P(undefined)}>Fechar</button>
          </div>
          <div className="row">
            {/\.rpf9?$/i.test(pack.origin) ? (
              <>
                <input
                  placeholder="Arquivo interno opcional"
                  value={pack.inner}
                  onChange={(e) => P({ ...pack, inner: e.target.value })}
                />
                <input
                  placeholder="Nome, hash ou tipo"
                  value={pack.q}
                  onChange={(e) => P({ ...pack, q: e.target.value })}
                />
                <button
                  disabled={busy}
                  onClick={() => {
                    P({ ...pack, page: 1 });
                    inspect("list", { page: 1 });
                  }}
                >
                  Listar RPF9
                </button>
                <button
                  disabled={busy || !!pack.inner}
                  onClick={() => inspect("wardrobe")}
                >
                  Consultar kits de roupa
                </button>
              </>
            ) : (
              <>
                <input
                  aria-label="Filtro TTPF"
                  value={pack.q}
                  placeholder="Nome, hash, BC7 ou 512x512"
                  onChange={(e) => P({ ...pack, q: e.target.value })}
                />
                <button
                  disabled={busy}
                  onClick={() => {
                    P({ ...pack, page: 1 });
                    inspect("info", { page: 1 });
                  }}
                >
                  Inspecionar TTPF
                </button>
                <label>
                  Índice{" "}
                  <input
                    type="number"
                    min="0"
                    value={pack.index}
                    onChange={(e) => P({ ...pack, index: +e.target.value })}
                  />
                </label>
                <button disabled={busy} onClick={() => inspect("png")}>
                  Editar entrada 2D
                </button>
                <button
                  disabled={busy || !latest}
                  onClick={() => inspect("replace")}
                >
                  Gerar cópia TTPF experimental com PNG selecionado
                </button>
              </>
            )}
          </div>
          <p>
            Leitura TTPF até 3 GiB. Escrita experimental até 256 MiB. Reserva
            mínima de 576 MiB. Extração individual até 64 MiB.{" "}
            {busy ? "Processando…" : ""}
          </p>
          {out.message && <pre>{out.message}</pre>}
          {out.files?.map((f: string) => (
            <button key={f} onClick={() => select(f)}>
              Inspecionar · {f}
            </button>
          ))}
          {out.items && (
            <div className="row">
              {out.total} entradas{" "}
              <button
                disabled={pack.page <= 1}
                onClick={() => {
                  P({ ...pack, page: pack.page - 1 });
                  inspect(/\.ttpf$/i.test(pack.origin) ? "info" : "list", {
                    page: pack.page - 1,
                  });
                }}
              >
                Anterior
              </button>
              <button
                disabled={pack.page * 50 >= out.total}
                onClick={() => {
                  P({ ...pack, page: pack.page + 1 });
                  inspect(/\.ttpf$/i.test(pack.origin) ? "info" : "list", {
                    page: pack.page + 1,
                  });
                }}
              >
                Próxima
              </button>
            </div>
          )}
          {out.items?.map((i: Data) => (
            <div className="row entry" key={i.index}>
              <span>
                #{i.index} {i.name} · {i.kind} · {i.hash} ·{" "}
                {i.ttpf ? i.resolution + " · " + i.read : i.stored + " B"}
              </span>
              {i.ttpf ? (
                <button
                  disabled={busy}
                  onClick={() => inspect("png", { index: i.index })}
                >
                  Abrir no editor
                </button>
              ) : (
                <>
                  <button
                    onClick={() => {
                      P({
                        ...pack,
                        inner: [pack.inner, i.hash].filter(Boolean).join("/"),
                      });
                      O({});
                    }}
                  >
                    Aninhar
                  </button>
                  <button
                    disabled={busy || i.cipher}
                    onClick={() => inspect("extract", { index: i.index })}
                  >
                    Extrair
                  </button>
                </>
              )}
            </div>
          ))}
        </section>
      )}
      <section>
        <div className="filters">
          <input
            placeholder="Pesquisar nome ou hash"
            onChange={(e) => change({ q: e.target.value })}
          />
          <select onChange={(e) => change({ kind: e.target.value })}>
            <option value="">Todos os tipos</option>
            {[
              "imagem",
              "textura",
              "modelo",
              "metadados",
              "arquivo",
              "outro",
            ].map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
          {Object.entries({
            origin: "Origem",
            resolution: "1024x1024",
            hash: "Hash",
            platform: "Plataforma",
          }).map(([k, v]) => (
            <input
              key={k}
              placeholder={v}
              onChange={(e) => change({ [k]: e.target.value })}
            />
          ))}
        </div>
        <div className="row">
          <small>{rows.total ?? 0} recursos</small>
          <label>
            <input
              type="checkbox"
              onChange={(e) => change({ favorite: e.target.checked })}
            />{" "}
            Favoritos
          </label>
          <label>
            <input
              type="checkbox"
              checked={filters.rank}
              onChange={(e) => change({ rank: e.target.checked })}
            />{" "}
            Relevância
          </label>
          <button disabled={!sel.length} onClick={() => zip(sel)}>
            Exportar ZIP ({sel.length})
          </button>
        </div>
        <div className={page === 2 ? "table" : "gallery"}>
          {rows.items?.map((r: Data) => (
            <div className="asset" key={r.id}>
              {r.preview ? (
                <button
                  className="thumb"
                  onClick={() => {
                    Z(r);
                    Scale(1);
                    Ch("");
                  }}
                >
                  <img loading="lazy" src={cat + "/thumb/" + r.id} />
                </button>
              ) : (
                <Layers3 />
              )}
              <div className="grow">
                <b title={r.origin}>{r.name}</b>
                <small>
                  {r.kind} ·{" "}
                  {r.width ? r.width + " × " + r.height : r.size + " B"}{" "}
                  {filters.rank ? " · " + r.score + " pts" : ""}
                </small>
                <small title={r.hash}>{r.error || r.origin}</small>
              </div>
              <div className="row">
                {!!r.preview && (
                  <input
                    type="checkbox"
                    checked={sel.includes(r.id)}
                    onChange={(e) =>
                      Sel(
                        e.target.checked
                          ? [...sel, r.id]
                          : sel.filter((x) => x !== r.id),
                      )
                    }
                  />
                )}
                <button onClick={() => update("/favorite/" + r.id)}>
                  <Star size={15} fill={r.favorite ? "gold" : "none"} />
                </button>
                {/\.(rpf9?|ttpf)$/i.test(r.name) && (
                  <button onClick={() => select(r.origin)}>OpenRage</button>
                )}
                {!!r.preview && (
                  <button onClick={() => update("/confirm/" + r.id)}>
                    {s.confirmed === r.id ? "Desmarcar" : "Selecionar"}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
        <div className="row">
          <button
            disabled={filters.page === 1}
            onClick={() => change({ page: filters.page - 1 })}
          >
            Anterior
          </button>
          Página {filters.page}
          <button
            disabled={filters.page * 24 >= rows.total}
            onClick={() => change({ page: filters.page + 1 })}
          >
            Próxima
          </button>
        </div>
      </section>
      {zoom && (
        <div className="viewer">
          <div className="row">
            <b>{zoom.name}</b>
            {["", "R", "G", "B", "A"].map((x) => (
              <button key={x} onClick={() => Ch(x)}>
                {x || "RGBA"}
              </button>
            ))}
            <input
              type="range"
              min=".1"
              max="5"
              step=".1"
              value={scale}
              onChange={(e) => Scale(+e.target.value)}
            />
            <button
              onClick={(e) =>
                e.currentTarget.parentElement!.parentElement!.requestFullscreen()
              }
            >
              <Expand />
            </button>
            <button onClick={() => zip([zoom.id])}>ZIP</button>
            <button onClick={() => edit(cat + "/image/" + zoom.id)}>
              Editar
            </button>
            <button onClick={() => Z(undefined)}>Fechar</button>
          </div>
          <p>
            {zoom.format} · {zoom.width} × {zoom.height} · Mips{" "}
            {zoom.mipmaps ?? "—"} · {zoom.hash}
          </p>
          <div className="viewport">
            <img
              style={{ width: zoom.width * scale }}
              src={cat + "/image/" + zoom.id + "?channel=" + channel}
            />
          </div>
        </div>
      )}
    </>
  );
}
