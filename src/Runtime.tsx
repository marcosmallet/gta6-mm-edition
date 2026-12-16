import { useEffect, useState } from "react";
import {
  ArrowUpRight,
  CheckCircle2,
  Download,
  LockKeyhole,
  Play,
  LoaderCircle,
  ShieldCheck,
} from "lucide-react";
import "./runtime.css";

interface Evidence {
  id: string;
  project: string;
  url: string;
  version: string;
  commit: string;
  license: string;
  target_game_version: string;
  firmware: string;
  evidence_level: string;
  feature: string;
  limitations: string;
  checked_at: string;
}
interface GarmentEvidence {
  id: string;
  level: string;
  source: string;
  version: string;
  platform: string;
  artifact: string;
  sha256: string | null;
  method: string;
  result: string;
  limitation: string;
  date: string;
  test: string;
}
interface Provider {
  id: string;
  name: string;
  status: string;
  supported: boolean;
  confidence: string;
  reasons: string[];
  blocking_conditions: string[];
  evidence_refs: string[];
  checks: {
    key: string;
    label: string;
    status: "verified" | "missing" | "incompatible" | "unknown";
    detail: string;
  }[];
}
interface Mip {
  width: number;
  height: number;
  sha256: string;
}
interface ResourceCheck {
  source: "openrage" | "synthetic";
  entry_index: number;
  preserved_index: number;
  mips: (Mip & { bytes: number })[];
  unchanged: number;
  rollback_verified: boolean;
  replacement_sha256: string;
}
interface Report {
  context: {
    title_id: string;
    game_version: string;
    observed_version?: string | null;
    firmware: string;
    install_type: string;
    storage_type: string;
    shadowmount: string;
  };
  providers: Provider[];
  registry: Evidence[];
  garment_evidence?: GarmentEvidence[];
  ready: boolean;
  reason?: string;
  pack?: {
    sha256: string;
    size: number;
    audit: {
      total: number;
      unchanged: number;
      viewer_0_6_0: boolean;
      texture: {
        sha256: string;
        alpha: {
          bounds: number[];
          transparent: number;
          opaque: number;
          partial: number;
        };
        mips: Mip[];
      };
    };
  };
}
const labels = {
  verified: "Verificado",
  missing: "Ausente",
  incompatible: "Incompatível",
  unknown: "Sem confirmação",
};
const providerStatus: Record<string, string> = {
  Supported: "Compatível",
  Blocked: "Bloqueado",
  Experimental: "Experimental",
  Unknown: "Sem confirmação",
};
function Criteria({
  provider,
  restored,
}: {
  provider: Provider;
  restored: boolean;
}) {
  if (!provider.checks?.length)
    return <p>Este diagnóstico não informou critérios detalhados.</p>;
  return (
    <div className="rtCriteria">
      <h3>Critérios de compatibilidade</h3>
      <dl>
        {provider.checks.map(({ key, label, status, detail }) => {
          if (restored && key === "rollback") {
            status = "verified";
            detail =
              "O leitor voltou à textura original e o SHA-256 do arquivo no HD permaneceu igual.";
          }
          return (
            <div key={key}>
              <dt>
                {label}{" "}
                <span className={"rtState " + status}>{labels[status]}</span>
              </dt>
              <dd>{detail}</dd>
            </div>
          );
        })}
      </dl>
    </div>
  );
}
function agrees(check: ResourceCheck | undefined, pack: Report["pack"]) {
  if (
    !pack ||
    !check ||
    !["openrage", "synthetic"].includes(check.source) ||
    check.entry_index !== 1019 ||
    check.preserved_index !== 674 ||
    check.rollback_verified !== true ||
    check.unchanged !== pack.audit.unchanged ||
    check.replacement_sha256 !== pack.audit.texture.sha256 ||
    !Array.isArray(check.mips) ||
    check.mips.length !== 9 ||
    pack.audit.texture.mips.length !== 9
  )
    return false;
  return check.mips.every((m, i) => {
    const expected = pack.audit.texture.mips[i];
    // Cada bloco BC7 de 4 × 4 pixels ocupa 16 bytes. Os nove níveis são múltiplos de quatro.
    return (
      m?.width === 1024 >> i &&
      m.height === m.width &&
      m.width === expected.width &&
      m.height === expected.height &&
      /^[a-f0-9]{64}$/.test(m.sha256) &&
      m.sha256 === expected.sha256 &&
      m.bytes === m.width * m.height
    );
  });
}
function LocalResult({ check }: { check: ResourceCheck }) {
  return (
    <div className="rtResult">
      <div className="rtPass">
        <CheckCircle2 size={18} /> Simulação concluída no PC
      </div>
      <p>
        {check.source === "openrage"
          ? "Leitura com OpenRage"
          : "Ensaio com dados sintéticos"}{" "}
        · {check.mips.length} níveis verificados na entrada {check.entry_index}.
        Entrada {check.preserved_index} preservada.
      </p>
      <p>
        Retorno ao original confirmado no PC. A pasta temporária foi removida e
        o SHA-256 da origem foi conferido. O teste não valida a aparência no
        PS5.
      </p>
      <details>
        <summary>Tamanhos e hashes dos níveis</summary>
        <small>SHA-256 do DDS de teste</small>
        <code>{check.replacement_sha256}</code>
        <ol>
          {check.mips.map(({ width, height, bytes, sha256 }) => (
            <li key={width}>
              {width} × {height} · {bytes.toLocaleString("pt-BR")} bytes
              <code>{sha256}</code>
            </li>
          ))}
        </ol>
      </details>
    </div>
  );
}
function Proof({ entry }: { entry: Evidence }) {
  return (
    <a
      href={entry.url}
      target="_blank"
      rel="noopener noreferrer"
      referrerPolicy="no-referrer"
    >
      {entry.project}
      <ArrowUpRight size={14} />
    </a>
  );
}
function Registry({
  entries,
  garments,
}: {
  entries: Evidence[];
  garments: GarmentEvidence[];
}) {
  const [watch, setWatch] = useState<{
    checked_at: string;
    changes: unknown[];
    errors: string[];
  }>();
  useEffect(() => {
    fetch("/api/runtime/observations/json")
      .then((r) => (r.ok ? r.json() : null))
      .then((w) => {
        if (
          typeof w?.checked_at === "string" &&
          Array.isArray(w.changes) &&
          Array.isArray(w.errors)
        )
          setWatch(w);
      })
      .catch(() => {});
  }, []);
  return (
    <section className="registry">
      <h2>Registro de evidências</h2>
      {garments.length > 0 && (
        <details>
          <summary>Validação local de vestuário e DDS</summary>
          {garments.map((item) => (
            <article key={item.id}>
              <h3>
                {item.level} · {item.source}
              </h3>
              <p>{item.result}</p>
              <p>{item.limitation}</p>
              <small>
                {item.platform} · {item.version} · {item.date}
              </small>
              <small>{item.artifact}</small>
              {item.sha256 && (
                <code style={{ overflowWrap: "anywhere" }}>{item.sha256}</code>
              )}
              <p>{item.method}</p>
              <small>{item.test}</small>
            </article>
          ))}
        </details>
      )}
      <details>
        <summary>Monitor público opcional · nível F</summary>
        {watch ? (
          <>
            <p>
              Última coleta · {watch.checked_at} · {watch.changes.length}{" "}
              registros novos ou alterados · {watch.errors.length} consultas
              incompletas.
            </p>
            <a href="/api/runtime/observations/json">Relatório JSON</a>{" "}
            <a href="/api/runtime/observations/md">Resumo Markdown</a>
          </>
        ) : (
          <p>
            Sem relatório local. Consulte o guia MATERIAL_STUDIO em Documentação
            para executar uma consulta manual ao GitHub.
          </p>
        )}
      </details>
      <p>
        A indicação B se refere à interface do jogo. As fontes consultadas não
        demonstram a camiseta na versão alvo.
      </p>
      <details>
        <summary>Como ler os níveis A–F</summary>
        <p>
          A · Roupa na versão alvo em PS5 físico. B · Outro recurso visual no
          PS5. C · Código para PS5 sem demonstração da textura. D · Evidência em
          outro ambiente. E · Hipótese. F · Informação sem verificação.
        </p>
      </details>
      <div className="rtScroll" tabIndex={0}>
        <table>
          <thead>
            <tr>
              {[
                "Projeto e fonte",
                "Versão e commit",
                "Jogo · firmware",
                "Nível",
                "Função e limite",
                "Consulta",
              ].map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {entries.map((e) => (
              <tr key={e.id}>
                <td>
                  <Proof entry={e} />
                  <small>{e.license}</small>
                </td>
                <td>
                  {e.version}
                  <code title={e.commit}>{e.commit.slice(0, 10)}</code>
                </td>
                <td>
                  {e.target_game_version}
                  <small>FW {e.firmware}</small>
                </td>
                <td>
                  <b className="rtGrade">{e.evidence_level}</b>
                </td>
                <td>
                  {e.feature}
                  <small>{e.limitations}</small>
                </td>
                <td>{e.checked_at.split("-").reverse().join("/")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
export default function Runtime({
  registry,
  open,
}: {
  registry: boolean;
  open: (page: number) => void;
}) {
  const [report, set] = useState<Report>();
  const [id, choose] = useState("simulator");
  const [error, warn] = useState("");
  const [busy, spin] = useState(false);
  const [verified, done] = useState<ResourceCheck>();
  useEffect(() => {
    fetch("/api/runtime")
      .then(async (r) => {
        if (!r.ok) throw Error();
        set(await r.json());
      })
      .catch(() => warn("Não foi possível conferir o ambiente local."));
  }, []);
  if (!report)
    return <p role="status">{error || "Conferindo o pacote local…"}</p>;
  const { providers, context: c, pack, registry: entries } = report;
  const provider = providers.find((p) => p.id === id)!;
  const local = id === "simulator";
  const audited = pack?.audit;
  const stats = audited?.texture.alpha;
  async function run() {
    spin(true);
    done(undefined);
    warn("");
    try {
      const result = await fetch("/api/runtime/simulate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider: id }),
      });
      const data = await result.json();
      if (
        !result.ok ||
        data.provider !== "simulator" ||
        data.pack !== pack?.sha256 ||
        data.rollback?.final_verification_status !== "verified" ||
        !agrees(data.resource_check, pack)
      )
        throw Error(data.detail || "Resultado local não confirmado.");
      done(data.resource_check);
    } catch (e) {
      warn(e instanceof Error ? e.message : "Falha na simulação.");
    } finally {
      spin(false);
    }
  }
  if (registry)
    return (
      <Registry entries={entries} garments={report.garment_evidence ?? []} />
    );
  return (
    <div className="rt">
      <section>
        <div className="row">
          <h2>Ambiente alvo</h2>
          <span className="grow" />
          <span className="rtTag">
            <LockKeyhole size={14} /> PS5 sem integração ativa
          </span>
          <a
            className="rtDownload"
            href="/api/runtime/diagnostic.json"
            download
          >
            <Download size={15} /> Baixar diagnóstico local (JSON)
          </a>
        </div>
        <div className="rtMeta">
          {[
            ["Title ID", c.title_id],
            ["Jogo configurado", c.game_version],
            ["Versão no registro local", c.observed_version || "Sem registro"],
            ["Firmware informado", c.firmware],
            [
              "Instalação",
              (c.install_type === "pkg"
                ? "PKG"
                : c.install_type === "unknown"
                  ? "Sem registro"
                  : c.install_type) +
                " · " +
                c.storage_type,
            ],
            [
              "ShadowMount+",
              c.shadowmount === "unknown" ? "Sem registro" : c.shadowmount,
            ],
          ].map(([k, v]) => (
            <div key={k}>
              <small>{k}</small>
              <strong>{v}</strong>
            </div>
          ))}
        </div>
      </section>
      <div className="rtGrid">
        <section>
          <h2>Compatibilidade por provedor</h2>
          <div className="rtOptions">
            {providers.map((p) => (
              <button
                disabled={busy}
                key={p.id}
                aria-pressed={id === p.id}
                onClick={() => {
                  choose(p.id);
                  warn("");
                  done(undefined);
                }}
              >
                {p.name}
              </button>
            ))}
          </div>
          <div className="rtStatus">
            <b className={provider.supported ? "rtYes" : "rtNo"}>
              {providerStatus[provider.status] || provider.status}
            </b>{" "}
            · Evidência {provider.confidence}
            {id === "leonidaid" ? " para interface" : ""}
          </div>
          {provider.reasons.concat(provider.blocking_conditions).map((s) => (
            <p key={s}>{s}</p>
          ))}
          {local && report.reason && <p>{report.reason}</p>}
          {local && (
            <>
              <div className="rtLocal">
                <button
                  className="primary"
                  onClick={run}
                  disabled={busy || !provider.supported || !report.ready}
                >
                  {busy ? <LoaderCircle size={16} /> : <Play size={16} />} Run
                  Simulator
                </button>
                <strong>Simulação somente no PC</strong>
              </div>
              <p>
                O teste lê o SHA-256 do arquivo no HD antes e depois da
                simulação. Pode levar alguns minutos.
              </p>
              <div role="status" aria-live="polite">
                {busy
                  ? "Verificando o HD e simulando a troca local…"
                  : error || (verified && <LocalResult check={verified} />)}
              </div>
            </>
          )}
          <Criteria
            provider={provider}
            restored={local && verified?.rollback_verified === true}
          />
          <div className="rtLinks">
            {entries
              .filter((e) => provider.evidence_refs.includes(e.id))
              .map((e) => (
                <Proof key={e.id} entry={e} />
              ))}
            <button onClick={() => open(15)}>Ver evidências</button>
            {local && (
              <a
                href="/lab/index.html"
                target="_blank"
                rel="noopener noreferrer"
              >
                Laboratório de estampas <ArrowUpRight size={14} />
              </a>
            )}
          </div>
        </section>
        <section>
          <h2>
            <ShieldCheck size={18} /> M&amp;M Pack v1
          </h2>
          {pack && audited && stats ? (
            <>
              <div className="rtArt">
                <img alt="M&M TEST 001 em degradê" src="/api/runtime/preview" />
                <div>
                  <strong>Drip Drops · branca</strong>
                  <p>
                    Entrada 1019 · 1024 × 1024
                    <br />
                    BC7 sRGB · {audited.texture.mips.length} níveis
                  </p>
                </div>
              </div>
              <p>
                Auditoria do pacote ·{" "}
                {audited.unchanged.toLocaleString("pt-BR")} de{" "}
                {audited.total.toLocaleString("pt-BR")} DDS idênticos.
                Azul-marinho preservada.
              </p>
              <p>
                {audited.viewer_0_6_0
                  ? "OpenRage e TTPF Viewer concordam nas duas entradas."
                  : "Segunda leitura pendente."}
              </p>
              <small>SHA-256 do ZIP local</small>
              <code>{pack.sha256}</code>
              <details>
                <summary>Alfa e integridade do DDS</summary>
                <p>
                  {stats.transparent} transparentes · {stats.partial} parciais ·{" "}
                  {stats.opaque} opacos
                </p>
                <p>Limites visíveis · {stats.bounds.join(", ")}</p>
                <code>{audited.texture.sha256}</code>
              </details>
            </>
          ) : (
            <p>{report.reason}</p>
          )}
        </section>
      </div>
    </div>
  );
}
