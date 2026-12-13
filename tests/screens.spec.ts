import { test, expect } from "@playwright/test";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
test("painel, navegação e visualização móvel", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Ambiente local")).toBeVisible();
  await page.screenshot({ path: "docs/screens/painel.png", fullPage: true });
  for (const name of [
    "Editor de estampas",
    "Prévia",
    "Camiseta Vice City",
    "Diagnósticos",
    "Configuração",
    "Backups",
    "Documentação",
    "Indexação",
    "Explorador",
    "Galeria de texturas",
    "Pesquisa inteligente",
    "Exportação",
    "Conexão PS5",
  ]) {
    await page.getByRole("navigation").getByText(name, { exact: true }).click();
    await expect(page.locator("h1")).toHaveText(name);
    if (["Editor de estampas", "Prévia"].includes(name))
      await page.screenshot({
        path:
          "docs/screens/" + (name === "Prévia" ? "previa" : "editor") + ".png",
        fullPage: true,
      });
  }
  await page.getByText("Visão geral").click();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBe(390);
  await page.screenshot({ path: "docs/screens/mobile.png", fullPage: true });
});
test("origem sintética, busca e edição", async ({ page, request }) => {
  const dir = mkdtempSync(join(tmpdir(), "mm-fixture-"));
  await page.goto("/");
  const png = await page.evaluate(() => {
    const c = document.createElement("canvas");
    c.width = c.height = 512;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, 512, 512);
    ctx.fillStyle = "purple";
    ctx.font = "bold 65px Arial";
    ctx.fillText("M&M TEST", 65, 250);
    return c.toDataURL().split(",")[1];
  });
  writeFileSync(
    join(dir, "vice_outline_sintetica.png"),
    Buffer.from(png, "base64"),
  );
  const cfg = await (await request.get("/api/config")).json();
  await page.getByText("Configuração", { exact: true }).click();
  await page.getByLabel("Pasta do jogo ou imagens soltas").fill(dir);
  await page.getByText("Verificar e salvar").click();
  await expect(page.getByRole("status")).toContainText("Configuração salva");
  await page.getByRole("navigation").getByText("Indexação").click();
  await page.getByText("Iniciar ou retomar").click();
  await expect
    .poll(
      async () =>
        (await (await request.get("/api/catalog/status")).json()).images,
    )
    .toBe(1);
  await page.getByText("Galeria de texturas").click();
  await page.getByPlaceholder("Pesquisar nome ou hash").fill("outline");
  await page.locator(".thumb").click();
  await page.getByText("Editar", { exact: true }).click();
  await expect(page.getByText(/Base do catálogo/)).toBeVisible();
  await request.put("/api/config", { data: cfg });
});
