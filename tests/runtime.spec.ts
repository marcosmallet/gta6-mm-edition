import { expect, test } from "@playwright/test";
import { createHash } from "node:crypto";
test("provedores PS5 experimentais e registro acessível em tela móvel", async ({
  page,
}) => {
  const contacts: string[] = [];
  page.on("request", (req) => {
    if (
      !req.url().startsWith("http://127.0.0.1:18765/") &&
      !req.url().startsWith("data:")
    )
      contacts.push(req.url());
  });
  await page.goto("/");
  await page.getByRole("navigation").getByText("Runtime Compatibility").click();
  await expect(
    page.getByRole("button", { name: "Run Simulator" }),
  ).toBeDisabled();
  await expect(page.getByText("Simulação somente no PC")).toBeVisible();
  await expect(
    page.getByRole("link", { name: /Baixar diagnóstico local/ }),
  ).toHaveAttribute("href", "/api/runtime/diagnostic.json");
  for (const provider of [
    "LeonidaID",
    "ShadowMount+ NSFS",
    "ScriptHook VI PS5",
  ]) {
    await page.getByRole("button", { name: provider, exact: true }).click();
    await expect(page.locator(".rtCriteria dt").first()).toBeVisible();
    await expect(page.getByText("Run Simulator")).toHaveCount(0);
    await expect(
      page.getByRole("button", { name: /deploy|ativar|instalar/i }),
    ).toHaveCount(0);
  }
  await expect(page.locator(".rtStatus")).toContainText("Experimental");
  await expect(
    page.getByRole("link", { name: "ScriptHook VI PS5" }),
  ).toHaveAttribute("href", /github\.com\/modpapi\/scripthook-vi-ps5/);
  await page.setViewportSize({ width: 390, height: 844 });
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBe(390);
  await page.getByText("Ver evidências").click();
  await expect(page.getByRole("table")).toBeVisible();
  await expect(
    page.getByRole("link", { name: "ShadowMount+" }),
  ).toHaveAttribute("href", /issues\/239$/);
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBe(390);
  expect(contacts).toEqual([]);
});

test("simulação no PC confere os nove níveis e recusa um hash divergente", async ({
  page,
}) => {
  const digest = (value: Buffer | string) =>
    createHash("sha256").update(value).digest("hex");
  const pack = digest("pacote sintético");
  const dds = digest("DDS sintético");
  const mips = Array.from({ length: 9 }, (_, i) => {
    const width = 1024 >> i;
    const bytes = width * width;
    return {
      width,
      height: width,
      bytes,
      sha256: digest(Buffer.alloc(bytes, i)),
    };
  });
  // Apenas o transporte HTTP é simulado. Nenhum arquivo do jogo é aberto.
  await page.route("**/api/runtime", async (route) => {
    const response = await route.fetch();
    const info = await response.json();
    const audit = {
      total: 1716,
      unchanged: 1715,
      viewer_0_6_0: false,
      texture: {
        sha256: dds,
        mips,
        alpha: {
          bounds: [0, 0, 1024, 1024],
          transparent: 0,
          partial: 0,
          opaque: 1024 * 1024,
        },
      },
    };
    const providers = info.providers.map((p: { id: string }) =>
      p.id === "simulator"
        ? {
            ...p,
            supported: true,
            status: "Supported",
            blocking_conditions: [],
          }
        : p,
    );
    await route.fulfill({
      json: {
        ...info,
        providers,
        ready: true,
        pack: { sha256: pack, size: 0, audit },
        reason: null,
      },
    });
  });
  await page.route("**/api/runtime/preview", (route) =>
    route.fulfill({
      contentType: "image/svg+xml",
      body: '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"/>',
    }),
  );
  let calls = 0;
  await page.route("**/api/runtime/simulate", async (route) => {
    expect(route.request().method()).toBe("POST");
    expect(route.request().postDataJSON()).toEqual({ provider: "simulator" });
    calls++;
    const levels = structuredClone(mips);
    if (calls === 2) levels[8].sha256 = digest("divergência");
    await route.fulfill({
      json: {
        provider: "simulator",
        pack,
        rollback: { final_verification_status: "verified" },
        resource_check: {
          source: "synthetic",
          entry_index: 1019,
          preserved_index: 674,
          mips: levels,
          unchanged: 1715,
          rollback_verified: true,
          replacement_sha256: dds,
        },
      },
    });
  });
  await page.goto("/");
  await page.getByRole("navigation").getByText("Runtime Compatibility").click();
  const run = page.getByRole("button", { name: "Run Simulator" });
  await run.click();
  await expect(page.getByText("Simulação concluída no PC")).toBeVisible();
  await expect(page.locator(".rtResult")).toContainText(
    "9 níveis verificados na entrada 1019. Entrada 674 preservada.",
  );
  await page.getByText("Tamanhos e hashes dos níveis").click();
  await expect(page.locator(".rtResult li")).toHaveCount(9);
  await expect(page.locator(".rtResult li").last()).toContainText(
    mips[8].sha256,
  );
  await page.setViewportSize({ width: 390, height: 844 });
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBe(390);
  await run.click();
  await expect(page.getByText("Resultado local não confirmado.")).toBeVisible();
  await expect(page.locator(".rtResult")).toHaveCount(0);
  expect(calls).toBe(2);
});
