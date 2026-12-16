import { test, expect } from "@playwright/test";

test("Modelo 3D ou 2D disponível e comparação UV exportável", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByRole("navigation")
    .getByText("Material Studio", { exact: true })
    .click();
  const panel = page.locator(".garment-view").first();
  await expect(panel.getByText(/Modelo sintético/)).toBeVisible();
  await panel
    .getByLabel("Estampa em exibição")
    .selectOption({ label: "Calibragem" });
  await expect(panel.getByText("Salvar prévia PNG")).toBeEnabled();
  if (await panel.getByText("Modelo 3D", { exact: true }).isEnabled()) {
    await expect(panel.locator("canvas").first()).toBeVisible();
    await panel.getByText("Lateral", { exact: true }).click();
    await panel.getByText("Frente", { exact: true }).click();
    const save = page.waitForEvent("download");
    await panel.getByText("Salvar prévia PNG").click();
    expect((await save).suggestedFilename()).toBe("mm-3d.png");
  }
  await panel.getByText("Inspetor UV", { exact: true }).click();
  await panel
    .getByLabel("Estampa em exibição")
    .selectOption({ label: "Comparar" });
  await panel.getByLabel("Canal da textura").selectOption({ label: "A" });
  await expect(panel.getByText("Salvar prévia PNG")).toBeEnabled();
  await expect(panel.getByLabel("Mapa UV da peça")).toHaveAttribute(
    "width",
    "2048",
  );
  await panel.getByLabel("Zoom UV").fill("1.5");
  await panel.getByLabel("Inverter X").check();
  const save = page.waitForEvent("download");
  await panel.getByText("Salvar prévia PNG").click();
  expect((await save).suggestedFilename()).toBe("mm-uv.png");
});

test("Sem WebGL, inspeciona glTF local e rejeita referência externa", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const get = HTMLCanvasElement.prototype.getContext;
    Object.defineProperty(HTMLCanvasElement.prototype, "getContext", {
      value: function (...args: unknown[]) {
        return args[0] === "webgl2" ? null : Reflect.apply(get, this, args);
      },
    });
  });
  await page.goto("/");
  await page
    .getByRole("navigation")
    .getByText("Material Studio", { exact: true })
    .click();
  const panel = page.locator(".garment-view").first();
  await expect(panel.getByText(/WebGL 2 indisponível/)).toBeVisible();
  const data = Buffer.from(
    new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1]).buffer,
  );
  function file(uri: string) {
    const json = {
      asset: { version: "2.0" },
      buffers: [{ uri, byteLength: data.length }],
      bufferViews: [{ buffer: 0, byteLength: data.length }],
      accessors: [
        { bufferView: 0, componentType: 5126, count: 3, type: "VEC3" },
        {
          bufferView: 0,
          componentType: 5126,
          count: 3,
          type: "VEC2",
          byteOffset: 36,
        },
      ],
      meshes: [
        { primitives: [{ attributes: { POSITION: 0, TEXCOORD_0: 1 } }] },
      ],
      nodes: [{ mesh: 0 }],
      scenes: [{ nodes: [0] }],
    };
    return {
      name: "triangulo.gltf",
      mimeType: "model/gltf+json",
      buffer: Buffer.from(JSON.stringify(json)),
    };
  }
  const picker = panel.locator("input[type=file]");
  await picker.setInputFiles(
    file("data:application/octet-stream;base64," + data.toString("base64")),
  );
  await expect(
    panel.getByText(/Modelo importado · triangulo.gltf/),
  ).toBeVisible();
  await picker.setInputFiles(file("https://example.invalid/mesh.bin"));
  await expect(panel.getByRole("alert")).toContainText("Links externos");
  await panel.getByText("Voltar à camiseta sintética").click();
  await expect(panel.getByText(/Modelo sintético/)).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBe(390);
});
