import { expect, test } from "@playwright/test";

test("edição sintética, recuperação do projeto, comparação e exportação", async ({
  page,
}) => {
  await page.goto("/");
  const editor = page.getByRole("button", {
    name: "Editor de estampas",
    exact: true,
  });
  await editor.click();
  const panel = page.locator(".mm-editor");
  const slider = panel.locator("input[type=range]").first();
  await slider.fill("25");
  await expect(panel.getByText(/Região em pixels/)).toContainText("X 256");
  await panel.getByRole("button", { name: "Salvar projeto" }).click();
  await expect(panel.getByText("Projeto salvo no workspace.")).toBeVisible();
  await slider.fill("0");
  await panel.getByRole("button", { name: "Reabrir" }).click();
  await expect(
    panel.getByText("Projeto reaberto com a base salva."),
  ).toBeVisible();
  await expect(slider).toHaveValue("25");
  await page
    .getByRole("button", { name: /prévia/i })
    .first()
    .click();
  await expect(panel.locator("svg.mm-shirt")).toHaveCount(2);
  await expect(panel.getByText("Textura modificada")).toBeVisible();
  await panel.getByRole("button", { name: "Exportar PNG" }).click();
  await expect(page.getByText(/PNG validado/i).first()).toBeVisible();
});
