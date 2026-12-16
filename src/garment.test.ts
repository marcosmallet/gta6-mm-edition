import { describe, it, expect } from "vitest";
import { BufferGeometry, Float32BufferAttribute } from "three";
import { countUvIslands, estimateCoverage } from "./garmentModel";
import { demo, isolate } from "./garmentDemo";
import { readModel, uvSummary, LIMIT } from "./garmentModel";

const bytes = new Uint8Array(
  new Float32Array([
    0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 1, 0,
  ]).buffer,
);
function fixture() {
  return {
    asset: { version: "2.0" },
    buffers: [
      {
        byteLength: bytes.byteLength,
        uri:
          "data:application/octet-stream;base64," +
          btoa(String.fromCharCode(...bytes)),
      },
    ],
    bufferViews: [{ buffer: 0, byteLength: bytes.byteLength }],
    accessors: [
      {
        bufferView: 0,
        componentType: 5126,
        count: 3,
        type: "VEC3",
        byteOffset: 0,
      },
      ...[36, 60].map((byteOffset) => ({
        bufferView: 0,
        componentType: 5126,
        count: 3,
        type: "VEC2",
        byteOffset,
      })),
    ],
    meshes: [
      {
        primitives: [
          {
            attributes: { POSITION: 0, TEXCOORD_0: 1, TEXCOORD_1: 2 },
            material: 0,
          },
        ],
      },
    ],
    materials: [
      {
        name: "Tecido",
        pbrMetallicRoughness: { metallicFactor: 0.1, roughnessFactor: 0.75 },
      },
    ],
    nodes: [{ mesh: 0, children: [] as number[] }],
    scenes: [{ nodes: [0] }],
  };
}
function json(doc: unknown) {
  return new TextEncoder().encode(JSON.stringify(doc)).buffer;
}
function glb() {
  const doc = fixture();
  const txt = new Uint8Array(
    json({ ...doc, buffers: [{ byteLength: bytes.byteLength }] }),
  );
  const length = Math.ceil(txt.length / 4) * 4;
  const buf = new ArrayBuffer(28 + length + bytes.byteLength);
  new Uint32Array(buf, 0, 5).set([
    0x46546c67,
    2,
    buf.byteLength,
    length,
    0x4e4f534a,
  ]);
  new Uint8Array(buf, 20, length).fill(32).set(txt);
  new Uint32Array(buf, 20 + length, 2).set([bytes.byteLength, 0x004e4942]);
  new Uint8Array(buf, 28 + length).set(bytes);
  return buf;
}
describe("Modelo da peça", () => {
  it("mede cobertura UV e distingue arestas vizinhas de sobreposição", () => {
    const uv = new Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2);
    const mesh = new BufferGeometry();
    mesh.setIndex([0, 1, 2, 0, 2, 3]);
    expect(estimateCoverage(mesh, uv)).toEqual({ covered: 1, overlap: 0 });
    mesh.setIndex([0, 1, 2, 0, 2, 3, 2, 1, 0, 3, 2, 0]);
    expect(estimateCoverage(mesh, uv)).toEqual({ covered: 1, overlap: 1 });
    mesh.setIndex([0, 0, 0]);
    expect(estimateCoverage(mesh, uv)).toEqual({ covered: 0, overlap: 0 });
    mesh.setIndex(Array(8000).fill([0, 1, 2]).flat());
    expect(estimateCoverage(mesh, uv)).toBeNull();
  });
  for (const [name, buffer] of [
    ["GLB", glb()],
    ["glTF", json(fixture())],
  ] as const) {
    it(
      "carrega " + name + ", fatores PBR e conjuntos com orientações opostas",
      () => {
        const [p] = readModel(buffer);
        expect(p.name).toBe("Tecido");
        expect(p.roughness).toBe(0.75);
        expect(p.metalness).toBe(0.1);
        expect(uvSummary(p.mesh, p.sets[0])).toEqual({
          positive: 1,
          negative: 0,
          flat: 0,
          outside: 0,
        });
        expect(uvSummary(p.mesh, p.sets[1]).negative).toBe(1);
      },
    );
  }
  it("recusa URI externa e caminho relativo antes de ler dados", () => {
    const doc = fixture();
    for (const s of [
      "https://example.invalid/image",
      "../bad.bin",
      "file:///bad",
    ]) {
      doc.buffers[0].uri = s;
      expect(() => readModel(json(doc))).toThrow(/externos/);
    }
    expect(() =>
      readModel(json({ ...fixture(), images: [{ uri: "../bad.png" }] })),
    ).toThrow(/incorporadas/);
  });
  it("rejeita hierarquia circular, conteúdo truncado e dimensões excessivas", () => {
    const doc = fixture();
    doc.nodes[0].children = [0];
    expect(() => readModel(json(doc))).toThrow(/Hierarquia/);
    expect(() => readModel(glb().slice(0, -1))).toThrow(/GLB/);
    expect(() => readModel(new ArrayBuffer(LIMIT + 1))).toThrow(/16 MiB/);
    const bad = fixture();
    bad.accessors[1].count = 100;
    expect(() => readModel(json(bad))).toThrow(/truncado/);
  });
  it("mantém a área sintética em 0–1 sem degenerações", () => {
    const [p] = demo();
    const s = uvSummary(p.mesh, p.sets[0]);
    expect(s.flat + s.outside).toBe(0);
    expect(s.positive + s.negative).toBe(1040);
  });
  it("separa ilhas na costura mesmo com vértices duplicados", () => {
    const mesh = new BufferGeometry();
    mesh.setAttribute(
      "position",
      new Float32BufferAttribute(
        [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 1, 0],
        3,
      ),
    );
    const continuous = new Float32BufferAttribute(
      [0, 0, 1, 0, 0, 1, 0, 1, 1, 0, 1, 1],
      2,
    );
    const seam = new Float32BufferAttribute(
      [0, 0, 1, 0, 0, 1, 0.25, 0.75, 0.75, 0.25, 1, 1],
      2,
    );
    expect(countUvIslands(mesh, continuous)).toBe(1);
    expect(countUvIslands(mesh, seam)).toBe(2);
  });
  it("verifica o cabeçalho PNG incorporado e limita a expansão", () => {
    const doc = fixture();
    function input(uri: string) {
      return json({
        ...doc,
        materials: [{ normalTexture: { index: 0 } }],
        textures: [{ source: 0 }],
        images: [{ uri }],
      });
    }
    const prefix = "data:image/png;base64,";
    const png =
      "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=";
    expect(readModel(input(prefix + png))[0].normal?.png.byteLength).toBe(68);
    expect(() => readModel(input(prefix + "AAAA"))).toThrow(/PNG/);
    const data = atob(png);
    expect(() =>
      readModel(
        input(prefix + btoa(data.slice(0, 16) + "\x7f" + data.slice(17))),
      ),
    ).toThrow();
  });
  it("separa os quatro canais sem misturar o alfa", () => {
    const rgba = [1, 2, 3, 4];
    for (let c = 0; c <= 4; c++) {
      const pixels = new Uint8ClampedArray(rgba);
      isolate(pixels, c);
      expect([...pixels]).toEqual(c ? [c, c, c, 255] : rgba);
    }
  });
});
