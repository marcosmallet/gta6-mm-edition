export function inspectProfile(
  input: unknown,
  expected = "01.002.002",
): string {
  if (!input || typeof input !== "object" || Array.isArray(input))
    return "Selecione um único registro de jogo.";
  const data = input as Record<string, unknown>;
  const ids = [data.title_id, data.titleId].filter((v) => v !== undefined);
  if (!ids.length || ids.some((x) => x !== "PPSA38500"))
    return "Não foi possível confirmar o título PPSA38500.";
  const normalize = (v: unknown) =>
    typeof v === "string" ? v.replace(/^1\./, "01.") : "";
  const versions = [data.version, data.contentVersion].filter(
    (v) => v !== undefined,
  );
  if (
    !versions.length ||
    versions.some(
      (x) =>
        normalize(x) !== normalize(expected) ||
        !/^01\.002\.00[12]$/.test(normalize(x)),
    )
  )
    return (
      "Versão ausente ou divergente do perfil " +
      expected +
      ". Confira a atualização ativa."
    );
  const type =
    data.installed_pkg === true || data.source_type === "pkg"
      ? "Pacote instalado"
      : data.source_type === "folder"
        ? "Pasta"
        : data.source_type === "image"
          ? "Imagem"
          : "Origem não identificada";
  const extra =
    typeof data.hasBackport === "boolean"
      ? data.hasBackport
        ? "Há um backport registrado. Verifique possíveis conflitos."
        : "Sem backport listado."
      : typeof data.backport_path !== "string"
        ? "Backport desconhecido."
        : data.backport_path.trim()
          ? "Há um backport registrado. Verifique possíveis conflitos."
          : "Sem backport listado.";
  return (
    "PPSA38500 · " +
    normalize(expected) +
    " · " +
    type +
    ". " +
    extra +
    " O registro não confirma a versão em execução."
  );
}
