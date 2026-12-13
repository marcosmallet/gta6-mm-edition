import { expect, test, type Locator } from "@playwright/test";

const svg = (shirt: Locator) =>
  shirt
    .locator("svg")
    .first()
    .evaluate((node) => node.outerHTML);

for (const width of [1440, 390]) {
  test(`laboratório local em ${width}px preserva a azul e restaura a branca após falha`, async ({
    page,
    baseURL,
  }) => {
    await page.setViewportSize({ width, height: 844 });
    const blocked: string[] = [];
    await page.route("**/*", (route) => {
      const request = route.request();
      const url = new URL(request.url());
      if (
        url.origin !== baseURL ||
        /^\/api(?:\/|$)/.test(url.pathname) ||
        ["fetch", "xhr"].includes(request.resourceType())
      ) {
        blocked.push(url.href);
        return route.abort();
      }
      return route.continue();
    });
    await page.routeWebSocket("**/*", (socket) => {
      blocked.push(socket.url());
      return socket.close();
    });

    await page.goto("/lab/index.html");
    const white = page.locator("#white");
    const navy = page.locator("#navy");
    const events = page.locator("#events");
    await expect(white).toHaveAttribute("data-design", "plain");
    await expect(navy).toHaveAttribute("data-design", "plain");
    const original = await svg(white);
    const control = await svg(navy);

    const checkState = async (design: "plain" | "test") => {
      await expect(white).toHaveAttribute("data-design", design);
      await expect(navy).toHaveAttribute("data-design", "plain");
      expect(await svg(navy)).toBe(control);
      if (design === "plain") expect(await svg(white)).toBe(original);
      else expect(await svg(white)).not.toBe(original);
      await expect
        .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
        .toBe(width);
    };
    const act = async (name: string) => {
      const before = await events.innerText();
      await page.getByRole("button", { name, exact: true }).click();
      await expect.poll(() => events.innerText()).not.toBe(before);
    };

    await checkState("plain");
    await act("Aplicar estampa");
    await checkState("test");
    await act("Restaurar original");
    await checkState("plain");
    await act("Aplicar estampa");
    await checkState("test");
    await act("Simular falha");
    await expect(page.locator("#status")).toContainText(/recusada/i);
    await checkState("plain");
    await expect(events.getByRole("listitem").first()).toBeVisible();
    expect(blocked).toEqual([]);
  });
}

for (const width of [1440, 390]) {
  test(`a leitura guardada sobrevive à restauração em ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/lab/index.html");
    const note = page.locator("#snapshot-note");
    const pair = page.locator("#snapshot-pair");
    const hold = page.getByRole("button", { name: "Guardar leitura" });
    const release = page.getByRole("button", { name: "Liberar leitura" });
    await expect(pair).toBeHidden();
    await expect(release).toBeDisabled();
    await expect(note).toHaveAttribute("data-state", "empty");
    await page.locator("#apply").click();
    await hold.click();
    await expect(pair).toBeVisible();
    await expect(hold).toBeDisabled();
    await expect(note).toHaveAttribute("data-state", "same");
    const white = page.locator("#snapshot-white");
    const navy = page.locator("#snapshot-navy");
    const saved = [await svg(white), await svg(navy)];
    for (const action of ["restore", "fault"]) {
      await page.locator("#" + action).click();
      await expect(note).toHaveAttribute("data-state", "different");
      await expect(page.locator("#white")).toHaveAttribute(
        "data-design",
        "plain",
      );
      await expect(white).toHaveAttribute("data-design", "test");
      await expect(navy).toHaveAttribute("data-design", "plain");
      expect([await svg(white), await svg(navy)]).toEqual(saved);
      const ids = await page
        .locator("[id]")
        .evaluateAll((nodes) => nodes.map((n) => n.id));
      expect(new Set(ids).size).toBe(ids.length);
      await expect
        .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
        .toBe(width);
      await page.locator("#apply").click();
    }
    await release.click();
    await expect(note).toHaveAttribute("data-state", "released");
    await expect(pair).toBeHidden();
    await expect(pair.locator("svg")).toHaveCount(0);
    await expect(hold).toBeEnabled();
    await expect(release).toBeDisabled();
    await expect(page.locator("#white")).toHaveAttribute("data-design", "test");
    await hold.click();
    await page.reload();
    await expect(note).toHaveAttribute("data-state", "empty");
    await expect(page.locator("#white")).toHaveAttribute(
      "data-design",
      "plain",
    );
  });
}
