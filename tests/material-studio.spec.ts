import { test, expect } from "@playwright/test";

test("Área 1019 simulada, persistência do recorte e prévia de mip isolada", async ({
  page,
}) => {
  await page.goto("/");
  const png = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 1024;
    return canvas.toDataURL().split(",")[1];
  });
  await page.route("**/api/quality/**", (route) =>
    route.fulfill({
      contentType: "image/png",
      body: Buffer.from(png, "base64"),
    }),
  );
  await page.getByRole("navigation").getByText("Material Studio").click();
  await page.getByText("Usar base 1019").click();
  const box = page.getByText(/Região em pixels/);
  await expect(box).toContainText("X 168 · Y 16 · 688 × 992");
  const select = page.getByLabel("Textura personalizada na prévia");
  const request = page.waitForResponse("**/api/quality/mip/4");
  await select.selectOption("4");
  expect((await request).ok()).toBe(true);
  await page.getByText("Salvar projeto").click();
  await expect(page.getByText("Projeto salvo no workspace.")).toBeVisible();
  await page.getByText("Nova base sintética").click();
  await expect(box).toContainText("1024 × 1024");
  await page.getByText("Reabrir", { exact: true }).click();
  await expect(box).toContainText("X 168 · Y 16 · 688 × 992");
  await expect(select).toHaveValue("-1");
});

test("Guarda-roupa, metadados locais, filtro e notas persistentes", async ({
  page,
}, info) => {
  const external: string[] = [];
  page.on("request", (req) => {
    if (
      /^https?:/.test(req.url()) &&
      !req.url().startsWith("http://127.0.0.1:18765/")
    )
      external.push(req.url());
  });
  const open = async () => {
    await page.goto("/");
    await page.getByRole("navigation").getByText("Material Studio").click();
  };
  await open();
  const studio = page.locator(".ms-panel");
  await expect(studio.locator(".ms-cards button")).toHaveCount(3);
  await expect(page.locator(".garment-view")).toBeVisible();
  await expect(page.getByText("Salvar prévia PNG")).toBeEnabled();
  await page.screenshot({ path: info.outputPath("material-studio.png") });
  await page
    .locator(".garment-view")
    .screenshot({ path: info.outputPath("preview.png") });
  await studio.getByText("Comparar materiais").click();
  const flags = studio.locator("tr").filter({ hasText: "MaskFlags" });
  await expect(flags).toContainText("0xF2");
  await expect(flags).toContainText("0xC0");
  await studio.getByPlaceholder("Nome, hash ou entrada").fill("8f380686");
  await studio.locator(".ms-cards button").click();
  await expect(studio.locator(".ms-focus")).toContainText("82394761");
  await studio.getByText("Grafo de recursos").click();
  await studio.getByLabel("Filtrar vínculos").fill("mipmap");
  await expect(studio.locator("details")).toHaveCount(9);
  await studio.getByText("Caderno").click();
  await studio
    .getByPlaceholder("Anotação desta peça")
    .fill("Comparar marcadores laterais");
  await studio.getByText("Registrar").click();
  await expect(studio.getByText(/Hipótese · Comparar/)).toBeVisible();
  await open();
  await studio.getByText("Contorno branco").first().click();
  await studio.getByText("Caderno").click();
  await expect(studio.getByText(/Hipótese · Comparar/)).toBeVisible();
  expect(external).toEqual([]);
});

test("Ajustes de cor reversíveis e catálogo sintético sem alterar a base", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("navigation").getByText("Material Studio").click();
  const editor = page.locator(".mm-editor");
  await editor.getByText("Cor da estampa").click();
  const control = editor.getByRole("slider", { name: "Brilho" });
  const capture = () =>
    editor
      .locator(".mm-check canvas")
      .evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await expect(page.getByText("Salvar prévia PNG")).toBeEnabled();
  const before = await capture();
  await control.fill("45");
  await expect.poll(async () => (await capture()) !== before).toBe(true);
  await editor.getByText("Desfazer").click();
  await expect(control).toHaveValue("100");
  await expect.poll(async () => (await capture()) === before).toBe(true);
  await editor.getByText("Refazer").click();
  await expect(control).toHaveValue("45");
  await page.getByText("Importar catálogo").click();
  await page.getByLabel("Catálogo JSON").setInputFiles({
    name: "local.json",
    mimeType: "application/json",
    buffer: Buffer.from(
      JSON.stringify({
        source: "Laboratório",
        items: [
          {
            name: "Ensaio 02",
            item_hash: "B0B00011",
            texture_hash: "9AD9A9CD2697B2E7",
          },
        ],
      }),
    ),
  });
  await expect(page.locator(".ms-cards").getByText("Ensaio 02")).toBeVisible();
  await expect(page.locator(".ms-focus")).toContainText("B0B00011");
  await expect(control).toHaveValue("45");
});
