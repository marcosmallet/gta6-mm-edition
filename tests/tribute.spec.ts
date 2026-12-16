import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test.use({ launchOptions: { args: ["--mute-audio"] } });
test("FM alterna as vinhetas, reduz a capa e exporta o áudio local", async ({
  page,
}) => {
  const external: string[] = [];
  page.on("request", (r) => {
    if (!r.url().includes("/mm/")) external.push(r.url());
  });
  await page.goto("/mm/index.html#fm");
  await expect(page.locator("#list button")).toHaveCount(3);
  const unique = new Set<string>();
  for (let i = 0; i < 3; i++) {
    await page.locator("#list button").nth(i).click();
    const pic = await page
      .locator("#small")
      .evaluate((c: HTMLCanvasElement) => c.toDataURL());
    unique.add(pic);
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.locator("#wav").click(),
    ]);
    const raw = await readFile(await download.path());
    expect(raw.toString("ascii", 0, 4)).toBe("RIFF");
    expect(raw.readUInt32LE(24)).toBe(22050);
    expect(raw.readUInt32LE(40)).toBe(16 * 22050 * 2);
    expect(raw.subarray(44).some((v) => v !== 0)).toBeTruthy();
  }
  expect(unique.size).toBe(3);
  await page.locator("#play").click();
  await expect(page.locator("#play")).toHaveText("Pausar");
  await page.locator("#seek").press("End");
  await expect(page.locator("#kind")).toContainText("01 / 03");
  await page.locator("#back").click();
  await page.locator("#next").click();
  await expect(page.locator("#kind")).toContainText("01 / 03");
  await page.locator("#phone").click();
  await expect(page.locator("#frame")).toBeVisible();
  await page.locator("#fm").click();
  await expect(page.locator("#play")).toHaveText("Ouvir");
  expect(external).toEqual([]);
});
test("Phone exporta apenas a arte em três tamanhos e cabe na tela móvel", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/mm/index.html#phone");
  for (const size of [2160, 1024, 1920]) {
    await page.selectOption("#ratio", String(size));
    await page.locator("#lock").click();
    await expect(page.locator("#clock")).toBeVisible();
    const png = () =>
      page.locator("#wall").evaluate((el: HTMLCanvasElement) => el.toDataURL());
    const a = await png();
    await page.locator("#home").click();
    await expect(page.locator("#apps")).toBeVisible();
    expect(await png()).toBe(a);
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.locator("#png").click(),
    ]);
    const raw = await readFile(await download.path());
    expect(raw.readUInt32BE(16)).toBe(size === 1024 ? 512 : 1080);
    expect(raw.readUInt32BE(20)).toBe(size);
    expect(raw.equals(Buffer.from(a.split(",")[1], "base64"))).toBeTruthy();
    await page.locator("#clean").click();
    await expect(page.locator("#apps")).toBeHidden();
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(390);
  }
  await page.locator("#fm").click();
  await expect(page.locator("#transport")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
});
