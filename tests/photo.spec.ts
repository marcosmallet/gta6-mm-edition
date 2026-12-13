import { expect, test } from "@playwright/test";
test("seletor protegido e JPEG sintético em perfil temporário", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await page.getByRole("navigation").getByText("Editor de estampas").click();
  await expect(page.locator(".mm-photo")).toHaveCount(0);
  const cfg = await (await request.get("/api/config")).json();
  try {
    await request.put("/api/config", { data: { ...cfg, approved: true } });
    await page.reload();
    await page.getByRole("navigation").getByText("Editor de estampas").click();
    const jpeg = await page.evaluate(() => {
      const c = document.createElement("canvas");
      const ctx = c.getContext("2d")!;
      ctx.fillStyle = "#ff0088";
      ctx.fillRect(0, 0, 300, 150);
      return c.toDataURL("image/jpeg").split(",")[1];
    });
    await page
      .locator(".mm-photo input")
      .setInputFiles({
        name: "sintetica.jpg",
        mimeType: "image/jpeg",
        buffer: Buffer.from(jpeg, "base64"),
      });
    await expect(page.getByText("Recorte da foto")).toBeVisible();
    await page.getByText("Exportar PNG").click();
    await expect(page.getByText("PNG validado", { exact: true })).toBeVisible();
  } finally {
    await request.put("/api/config", { data: cfg });
  }
});
