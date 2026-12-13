import { expect, it } from "vitest";
import { inspectProfile } from "./inspectProfile";

const item = {
  title_id: "PPSA38500",
  version: "01.002.002",
  source_type: "folder",
  backport_path: "/private",
};
it("distingue registro individual de versão ativa e omite caminhos", () => {
  expect(inspectProfile(item)).toContain("Pasta. Há um backport");
  expect(inspectProfile(item)).not.toContain("/private");
  expect(
    inspectProfile({ titleId: item.title_id, contentVersion: item.version }),
  ).toContain("Origem não identificada");
});
it("recusa identificação incompleta ou conflitante", () => {
  expect(inspectProfile({ ...item, titleId: "X" })).toContain(
    "Não foi possível",
  );
  expect(inspectProfile({ ...item, contentVersion: "" })).toContain(
    "divergente",
  );
  expect(inspectProfile([item])).toContain("único");
  expect(
    inspectProfile({ title_id: item.title_id, base_version: item.version }),
  ).toContain("ausente");
});
it("reconhece o pacote e mantém revisões distintas", () => {
  const data = {
    title_id: item.title_id,
    version: "1.002.002",
    source_type: "pkg",
    hasBackport: false,
  };
  expect(inspectProfile(data)).toContain(
    "Pacote instalado. Sem backport listado.",
  );
  expect(inspectProfile(data, "01.002.001")).toContain("divergente");
  expect(
    inspectProfile({ ...data, version: "1.002.001" }, "01.002.001"),
  ).toContain("Pacote instalado");
});
