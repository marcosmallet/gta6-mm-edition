import { describe, expect, it } from "vitest";
import { bounds, restoreAlpha } from "./Editor";

describe("Região editável", () => {
  const base = { width: 512, height: 256 };
  it("converte proporções em pixels nos dois eixos", () => {
    expect(bounds(base, { x: 25, y: 50, w: 50, h: 25 })).toEqual({
      x: 128,
      y: 128,
      w: 256,
      h: 64,
    });
  });
  it("limita o recorte às bordas", () => {
    expect(bounds(base, { x: 99, y: 99, w: 100, h: 100 })).toEqual({
      x: 506,
      y: 253,
      w: 6,
      h: 3,
    });
  });
  it("mantém pelo menos um pixel em imagens pequenas", () => {
    expect(
      bounds({ width: 1, height: 1 }, { x: 50, y: 50, w: 1, h: 1 }),
    ).toEqual({ x: 0, y: 0, w: 1, h: 1 });
  });
  it("recusa origens fora da tela e tamanhos nulos", () => {
    for (const invalid of [{ x: -1 }, { y: 100 }, { w: 0 }, { h: NaN }])
      expect(() =>
        bounds(base, { x: 0, y: 0, w: 100, h: 100, ...invalid }),
      ).toThrow("Região");
  });
});
describe("Máscara de transparência", () => {
  it("mantém RGB editado e recupera apenas alfa original", () => {
    const original = new Uint8ClampedArray([1, 2, 3, 0, 4, 5, 6, 130]);
    const edited = new Uint8ClampedArray([9, 8, 7, 255, 6, 5, 4, 255]);
    restoreAlpha(original, edited);
    expect([...edited]).toEqual([9, 8, 7, 0, 6, 5, 4, 130]);
    expect([...original]).toEqual([1, 2, 3, 0, 4, 5, 6, 130]);
  });
  it("recusa buffers incompatíveis", () => {
    expect(() =>
      restoreAlpha(new Uint8ClampedArray(4), new Uint8ClampedArray(3)),
    ).toThrow("RGBA");
  });
});
