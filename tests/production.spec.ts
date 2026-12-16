import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("Composição sintética produz DDS auditável e Pack v2", async ({
  page,
  request,
}, info) => {
  test.setTimeout(90_000);
  const capability = await request.get("/api/production/capability");
  test.skip(
    !(await capability.json()).available,
    "Codificador opcional ausente",
  );
  await page.goto("/");
  await page.getByRole("navigation").getByText("Material Studio").click();
  const production = page.getByRole("region", { name: "Produção DDS local" });
  const generate = production.getByRole("button", { name: "Gerar DDS BC7" });
  await expect(generate).toBeDisabled();
  await production
    .getByRole("button", { name: "Ajustar à região 1019" })
    .click();
  await expect(page.getByText(/Região em pixels/)).toContainText("688 × 992");
  await expect(generate).toBeEnabled();
  const generated = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/production") && r.request().method() === "POST",
    { timeout: 75_000 },
  );
  await generate.click();
  const encoded = await generated;
  expect(encoded.ok(), await encoded.text()).toBe(true);
  await expect(
    production.getByText("Última exportação validada.", { exact: false }),
  ).toBeVisible({
    timeout: 10_000,
  });
  const select = production.getByLabel("Mip da última exportação");
  await expect(select.locator("option")).toHaveCount(10);
  const fetched = page.waitForResponse("**/api/production/*/mip/8");
  await select.selectOption("8");
  expect((await fetched).ok()).toBe(true);
  const bytes = page.waitForEvent("download");
  await production.getByText("Baixar DDS").click();
  const download = await bytes;
  expect(download.suggestedFilename()).toBe("MM-stamp.dds");
  const dds = await readFile(await download.path());
  expect(dds.length).toBe(1_398_244);
  expect(dds.subarray(0, 4).toString()).toBe("DDS ");
  expect(dds.readUInt32LE(28)).toBe(9);
  expect(dds.readUInt32LE(128)).toBe(99);
  const packaged = page.waitForEvent("download");
  await production.getByText("Baixar Pack v2").click();
  expect((await packaged).suggestedFilename()).toBe("MM-Pack-v2.zip");
  const viewer = page.locator(".garment-view");
  await expect(viewer.getByText(/Modelo sintético/)).toBeVisible();
  await viewer.getByText("Inspetor UV", { exact: true }).click();
  await viewer
    .getByLabel("Estampa em exibição")
    .selectOption({ label: "Comparar" });
  await expect(viewer.getByLabel("Mapa UV da peça")).toHaveAttribute(
    "width",
    "2048",
  );
  await expect(viewer.getByText(/1 ilha UV por continuidade/)).toBeVisible();
  await viewer.screenshot({ path: info.outputPath("dds-uv.png") });
  await production.screenshot({ path: info.outputPath("dds-desktop.png") });
  await page.setViewportSize({ width: 390, height: 844 });
  await production.scrollIntoViewIfNeeded();
  await expect(select).toHaveValue("8");
  const box = await production.boundingBox();
  expect(box?.width).toBeLessThanOrEqual(390);
  await production.screenshot({ path: info.outputPath("dds-mobile.png") });
});
