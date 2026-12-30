import { useEffect, useState } from "react";

export type ProductionInput = {
  original: string;
  modified: string;
  art: string;
  artwork: "editor-layer" | "source-image";
  area: number[];
};

type Report = {
  level: number;
  width: number;
  byte_length: number;
  difference: { max_rgba: number[]; ssim_global_white: number };
};

type Props = {
  canGenerate: boolean;
  canAlign: boolean;
  aligned: boolean;
  align: () => void;
  capture: () => ProductionInput;
  preview: (mip: string, base?: string) => void;
  activeMip: string;
};

export default function DdsProduction({
  canGenerate,
  canAlign,
  aligned,
  align,
  capture,
  preview,
  activeMip,
}: Props) {
  const [capability, setCapability] = useState<{
    available: boolean;
    message?: string;
  }>();
  const [filter, setFilter] = useState("box");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [url, setUrl] = useState("");
  const [authenticBase, setAuthenticBase] = useState(false);
  const [levels, setLevels] = useState<Report[]>([]);
  const level =
    url && activeMip.startsWith(url + "/mip/")
      ? Number(activeMip.split("/").at(-1))
      : -1;
  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/production/capability", { signal: controller.signal })
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(setCapability)
      .catch(() => {
        if (!controller.signal.aborted)
          setCapability({
            available: false,
            message: "Não foi possível consultar o codificador DDS.",
          });
      });
    return () => controller.abort();
  }, []);

  async function generate() {
    setBusy(true);
    setError("");
    try {
      const result = await fetch("/api/production", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...capture(), mip_filter: filter }),
      });
      const data = await result.json();
      if (!result.ok)
        throw Error(
          typeof data.detail === "string"
            ? data.detail
            : "Composição recusada.",
        );
      const path = "/api/production/" + data.id;
      const report = await fetch(path + "/quality");
      if (!report.ok) throw Error("Relatório DDS indisponível.");
      setLevels(await report.json());
      setUrl(path);
      setAuthenticBase(data.manifest.base_provenance === "authenticated-1019");
      preview(path + "/mip/0", path + "/base");
    } catch (failure) {
      setError(
        failure instanceof Error ? failure.message : "Falha na codificação.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="mm-dds" aria-label="Produção DDS local">
      <h3>Produção DDS local</h3>
      <p>
        BC7 sRGB · 1024 × 1024 · 9 mipmaps. Exportação para validação no PC.
      </p>
      {capability?.message && <p role="status">{capability.message}</p>}
      {!aligned && canAlign && (
        <button type="button" onClick={align}>
          Ajustar à região 1019
        </button>
      )}
      <div className="row">
        <label>
          Filtro de mipmaps{" "}
          <select
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            disabled={busy}
          >
            <option value="box">Box (padrão)</option>
            <option value="bilinear">Bilinear</option>
            <option value="bicubic">Bicubic</option>
            <option value="lanczos">Lanczos</option>
          </select>
        </label>
        <button
          type="button"
          disabled={!capability?.available || !canGenerate || busy}
          onClick={generate}
        >
          {busy ? "Codificando em CPU…" : "Gerar DDS BC7"}
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {url && (
        <>
          <p role="status">Última exportação validada. DXGI 99 e 9 níveis.</p>
          <p>
            {authenticBase
              ? "Pixels da base 1019 autenticados."
              : "Base local sem autenticação como a entrada 1019."}
          </p>
          <div className="row">
            <a href={url + "/dds"}>Baixar DDS</a>
            <a href={url + "/zip"}>Baixar Pack v2</a>
            <a href={url + "/quality"}>Baixar métricas JSON</a>
          </div>
          <label>
            Mip da última exportação{" "}
            <select
              value={level}
              onChange={(event) => {
                const n = Number(event.target.value);
                preview(n < 0 ? "" : url + "/mip/" + n, url + "/base");
              }}
            >
              <option value={-1}>Composição atual</option>
              {levels.map((mip) => (
                <option key={mip.level} value={mip.level}>
                  Mip {mip.level} · {mip.width} × {mip.width}
                </option>
              ))}
            </select>
          </label>
          {levels[level] && (
            <p>
              {levels[level].byte_length.toLocaleString("pt-BR")} bytes BC7 ·
              erro máximo de alfa {levels[level].difference.max_rgba[3]} · SSIM
              em fundo branco{" "}
              {levels[level].difference.ssim_global_white.toFixed(5)}
            </p>
          )}
        </>
      )}
    </section>
  );
}
