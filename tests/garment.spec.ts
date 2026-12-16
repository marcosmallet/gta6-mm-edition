import { test, expect } from "@playwright/test";
import { createHash } from "node:crypto";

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

test("Sem WebGL, inspeciona GLB local e rejeita referência externa", async ({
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
    new Float32Array([
      0,
      0,
      0,
      1,
      0,
      0,
      0,
      1,
      0, // Posição
      0,
      0,
      1,
      0,
      0,
      1, // TEXCOORD_0
      0,
      0,
      0,
      1,
      1,
      0, // TEXCOORD_1 com orientação inversa
    ]).buffer,
  );
  function model(uri?: string) {
    return {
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
        {
          bufferView: 0,
          componentType: 5126,
          count: 3,
          type: "VEC2",
          byteOffset: 60,
        },
      ],
      meshes: [
        {
          primitives: [
            {
              attributes: { POSITION: 0, TEXCOORD_0: 1, TEXCOORD_1: 2 },
              material: 0,
            },
            { attributes: { POSITION: 0 }, material: 1 },
          ],
        },
      ],
      materials: [{ name: "Tecido de teste" }, { name: "Forro de teste" }],
      nodes: [{ mesh: 0 }],
      scenes: [{ nodes: [0] }],
    };
  }
  const json = Buffer.from(JSON.stringify(model()));
  const jsonLength = Math.ceil(json.length / 4) * 4;
  const glb = Buffer.alloc(28 + jsonLength + data.length);
  glb.writeUInt32LE(0x46546c67, 0);
  glb.writeUInt32LE(2, 4);
  glb.writeUInt32LE(glb.length, 8);
  glb.writeUInt32LE(jsonLength, 12);
  glb.writeUInt32LE(0x4e4f534a, 16);
  glb.fill(0x20, 20, 20 + jsonLength);
  json.copy(glb, 20);
  glb.writeUInt32LE(data.length, 20 + jsonLength);
  glb.writeUInt32LE(0x004e4942, 24 + jsonLength);
  data.copy(glb, 28 + jsonLength);

  const picker = panel.locator("input[type=file]");
  await picker.setInputFiles({
    name: "triangulos.glb",
    mimeType: "model/gltf-binary",
    buffer: glb,
  });
  await expect(
    panel.getByText(/Modelo importado · triangulos.glb/),
  ).toBeVisible();
  await panel.getByText("Identificação do arquivo local").click();
  const inventory = panel.locator("details");
  await expect(inventory).toContainText("2 primitivas · 1 sem UV");
  await expect(inventory).toContainText("Vértices somados por primitiva 6");
  await expect(inventory).toContainText("Triângulos 2");
  await expect(inventory).toContainText(
    "SHA-256 " + createHash("sha256").update(glb).digest("hex"),
  );
  const surfaces = inventory.getByRole("listitem");
  await expect(surfaces.first()).toContainText("Tecido de teste");
  await expect(surfaces.first()).toContainText("TEXCOORD_0, TEXCOORD_1");
  await expect(surfaces.last()).toContainText("Sem UV para aplicar estampa");
  await panel.getByLabel("Conjunto UV").selectOption({ label: "TEXCOORD_1" });
  await expect(panel.getByText(/− 1 · 0 degenerados/)).toBeVisible();
  await expect(
    panel.getByText("1 ilha UV por continuidade de arestas"),
  ).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBe(390);
  await picker.setInputFiles({
    name: "referencia-externa.gltf",
    mimeType: "model/gltf+json",
    buffer: Buffer.from(
      JSON.stringify(model("https://example.invalid/mesh.bin")),
    ),
  });
  await expect(panel.getByRole("alert")).toContainText("Links externos");
  await panel.getByText("Voltar à camiseta sintética").click();
  await expect(panel.getByText(/Modelo sintético/)).toBeVisible();
});
