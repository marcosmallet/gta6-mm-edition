import * as T from "three";

type Picture = { png: Uint8Array; image?: HTMLCanvasElement };
export type Part = {
  name: string;
  mesh: T.BufferGeometry;
  sets: T.BufferAttribute[];
  color: T.Color;
  roughness: number;
  metalness: number;
  opacity: number;
  base?: Picture;
  normal?: Picture;
  orm?: Picture;
  cutoff?: number;
};

export const LIMIT = 16 * 1024 * 1024;
const utf8 = new TextDecoder("utf-8", { fatal: true });
function check(
  condition: unknown,
  message = "Estrutura glTF inválida ou fora dos limites.",
): asserts condition {
  if (!condition) throw new Error(message);
}
function integer(n: number, lo = 0, hi = LIMIT) {
  check(Number.isSafeInteger(n) && n >= lo && n <= hi);
  return n;
}

function unpack(input: ArrayBuffer) {
  check(
    input.byteLength > 4 && input.byteLength <= LIMIT,
    "Escolha um modelo de até 16 MiB.",
  );
  const view = new DataView(input);
  const u32 = (i: number) => view.getUint32(i, true);
  let json: Uint8Array, binary: Uint8Array | undefined;
  if (u32(0) === 0x46546c67) {
    check(
      input.byteLength >= 28 &&
        u32(4) === 2 &&
        u32(8) === input.byteLength &&
        u32(16) === 0x4e4f534a,
      "Cabeçalho GLB inválido.",
    );
    const end = 20 + u32(12);
    check(
      end % 4 === 0 &&
        end + 8 <= input.byteLength &&
        u32(end + 4) === 0x004e4942 &&
        u32(end) % 4 === 0 &&
        end + 8 + u32(end) === input.byteLength,
      "Bloco BIN inválido.",
    );
    json = new Uint8Array(input, 20, u32(12));
    binary = new Uint8Array(input, end + 8);
  } else json = new Uint8Array(input);
  const doc = JSON.parse(utf8.decode(json));
  check(
    doc?.asset?.version === "2.0" &&
      doc.buffers?.length === 1 &&
      !doc.extensionsRequired?.length,
    "Use glTF 2.0 sem extensões obrigatórias, com um único buffer embutido.",
  );
  const { uri, byteLength } = doc.buffers[0];
  integer(byteLength, 1);
  if (!binary) {
    check(
      typeof uri === "string" &&
        /^data:application\/(?:octet-stream|gltf-buffer);base64,/i.test(uri),
      "Inclua os dados no glTF ou exporte como GLB. Links externos são recusados.",
    );
    const text = atob(uri.slice(uri.indexOf(",") + 1));
    check(text.length === byteLength);
    binary = new Uint8Array(text.length);
    for (let i = 0; i < text.length; i++) binary[i] = text.charCodeAt(i);
  } else
    check(
      uri === undefined &&
        binary.length >= byteLength &&
        binary.length - byteLength <= 3,
    );
  // Decoder inputs are restricted to embedded bytes.
  check(
    (doc.images ?? []).every(
      (image: { uri?: string }) =>
        image.uri === undefined ||
        /^data:image\/(png|jpeg);base64,/i.test(image.uri),
    ),
    "Use imagens incorporadas ao modelo.",
  );
  return {
    doc,
    data: new DataView(binary.buffer, binary.byteOffset, byteLength),
  };
}

export function readModel(input: ArrayBuffer): Part[] {
  const { doc, data } = unpack(input);
  const parts: Part[] = [];
  let remaining = 3_000_000;
  const pictures = new Map<number, Picture>();
  let pixels = 4 * 1024 * 1024;
  function picture(info?: { index: number; texCoord?: number }) {
    if (!info || (info.texCoord && info.texCoord !== 0)) return;
    const id = integer(doc.textures[integer(info.index)].source);
    const known = pictures.get(id);
    if (known) return known;
    const img = doc.images[id];
    if (
      img.mimeType === "image/jpeg" ||
      img.uri?.startsWith("data:image/jpeg;")
    )
      return;
    check(pictures.size < 8, "Limite de oito PNG incorporados.");
    let png: Uint8Array;
    if (img.uri !== undefined) {
      check(/^data:image\/png;base64,/i.test(img.uri));
      const text = atob(img.uri.slice(img.uri.indexOf(",") + 1));
      png = new Uint8Array(text.length);
      for (let i = 0; i < text.length; i++) png[i] = text.charCodeAt(i);
    } else {
      const b = doc.bufferViews[integer(img.bufferView)];
      const start = integer(b.byteOffset ?? 0);
      check(
        img.mimeType === "image/png" &&
          b.buffer === 0 &&
          start + integer(b.byteLength) <= data.byteLength,
      );
      png = new Uint8Array(data.buffer, data.byteOffset + start, b.byteLength);
    }
    const header = new DataView(png.buffer, png.byteOffset, png.byteLength);
    check(
      png.length >= 33 &&
        header.getUint32(0) === 0x89504e47 &&
        header.getUint32(4) === 0x0d0a1a0a &&
        header.getUint32(8) === 13 &&
        header.getUint32(12) === 0x49484452,
      "Cabeçalho PNG inválido.",
    );
    pixels -=
      integer(header.getUint32(16), 1, 2048) *
      integer(header.getUint32(20), 1, 2048);
    check(pixels >= 0, "A soma das imagens excede 4 megapixels.");
    const item = { png };
    pictures.set(id, item);
    return item;
  }
  function attribute(id: number, size: number, uv = false) {
    const a = doc.accessors[integer(id)],
      b = doc.bufferViews[integer(a.bufferView)];
    check(
      b.buffer === 0 &&
        !a.sparse &&
        a.type === ["", "SCALAR", "VEC2", "VEC3"][size],
    );
    const kind = a.componentType;
    check(
      size === 1
        ? [5121, 5123, 5125].includes(kind) && !a.normalized
        : (kind === 5126 && !a.normalized) ||
            (uv && [5121, 5123].includes(kind) && a.normalized === true),
    );
    const bytes = kind === 5121 ? 1 : kind === 5123 ? 2 : 4;
    const stride = integer(b.byteStride ?? size * bytes, size * bytes, 252);
    const start = integer(b.byteOffset ?? 0);
    const offset = integer(a.byteOffset ?? 0);
    const count = integer(a.count, 1, 400_000);
    remaining -= count * size;
    check(
      remaining >= 0 &&
        start + integer(b.byteLength) <= data.byteLength &&
        offset + (count - 1) * stride + size * bytes <= b.byteLength,
      "Buffer truncado ou modelo complexo demais.",
    );
    const values =
      size === 1 ? new Uint32Array(count) : new Float32Array(count * size);
    for (let i = 0; i < count; i++)
      for (let j = 0; j < size; j++) {
        const p = start + offset + i * stride + j * bytes;
        const v =
          kind === 5126
            ? data.getFloat32(p, true)
            : kind === 5125
              ? data.getUint32(p, true)
              : bytes === 2
                ? data.getUint16(p, true)
                : data.getUint8(p);
        check(Number.isFinite(v) && Math.abs(v) < 1e7);
        values[i * size + j] = a.normalized
          ? v / (bytes === 1 ? 255 : 65535)
          : v;
      }
    return new T.BufferAttribute(values, size);
  }
  function vector(v: number[], n: number) {
    check(
      Array.isArray(v) &&
        v.length === n &&
        v.every((x) => Number.isFinite(x) && Math.abs(x) < 1e6),
    );
    return v;
  }
  function factor(v: number) {
    check(Number.isFinite(v) && v >= 0 && v <= 1);
    return v;
  }
  const seen = new Set<number>();
  function visit(id: number, parent: T.Matrix4, depth: number) {
    check(
      depth < 64 && !seen.has(id) && seen.size < 1024,
      "Hierarquia inválida ou extensa demais.",
    );
    seen.add(id);
    const node = doc.nodes[integer(id)];
    const local = new T.Matrix4();
    if (node.matrix) local.fromArray(vector(node.matrix, 16));
    else
      local.compose(
        new T.Vector3(...vector(node.translation ?? [0, 0, 0], 3)),
        new T.Quaternion(
          ...vector(node.rotation ?? [0, 0, 0, 1], 4),
        ).normalize(),
        new T.Vector3(...vector(node.scale ?? [1, 1, 1], 3)),
      );
    const world = parent.clone().multiply(local);
    if (node.mesh !== undefined) {
      const source = doc.meshes[integer(node.mesh)];
      for (const p of source.primitives) {
        check(
          parts.length < 64 && (p.mode ?? 4) === 4,
          "Use até 64 primitivas triangulares.",
        );
        const g = new T.BufferGeometry(),
          a = p.attributes;
        const pos = attribute(a.POSITION, 3);
        g.setAttribute("position", pos);
        if (p.indices !== undefined) {
          const indices = attribute(p.indices, 1);
          check(
            indices.count % 3 === 0 &&
              indices.array.every((i) => i < pos.count),
            "Índice de triângulo inválido.",
          );
          g.setIndex(indices);
        } else check(pos.count % 3 === 0);
        const sets: T.BufferAttribute[] = [];
        for (let i = 0; i < 4 && a["TEXCOORD_" + i] !== undefined; i++) {
          const set = attribute(a["TEXCOORD_" + i], 2, true);
          check(set.count === pos.count);
          sets.push(set);
        }
        if (sets.length) g.setAttribute("uv", sets[0]);
        if (a.NORMAL !== undefined) {
          const normal = attribute(a.NORMAL, 3);
          check(normal.count === pos.count);
          g.setAttribute("normal", normal);
        } else g.computeVertexNormals();
        g.applyMatrix4(world);
        check(pos.array.every((v) => Number.isFinite(v) && Math.abs(v) < 1e7));
        const mat =
          p.material === undefined ? {} : doc.materials[integer(p.material)];
        const pbr = mat.pbrMetallicRoughness ?? {};
        const [r, green, b, alpha] = vector(
          pbr.baseColorFactor ?? [1, 1, 1, 1],
          4,
        ).map(factor);
        parts.push({
          name: String(mat.name ?? source.name ?? node.name ?? "Malha").slice(
            0,
            80,
          ),
          mesh: g,
          sets,
          color: new T.Color(r, green, b),
          roughness: factor(pbr.roughnessFactor ?? 1),
          metalness: factor(pbr.metallicFactor ?? 1),
          opacity:
            mat.alphaMode === "BLEND" || mat.alphaMode === "MASK" ? alpha : 1,
          cutoff: mat.alphaMode === "MASK" ? factor(mat.alphaCutoff ?? 0.5) : 0,
          base: picture(pbr.baseColorTexture),
          normal: picture(mat.normalTexture),
          orm: picture(pbr.metallicRoughnessTexture),
        });
      }
    }
    for (const c of node.children ?? []) visit(c, world, depth + 1);
  }
  const roots = doc.scenes[integer(doc.scene ?? 0)].nodes;
  for (const id of roots) visit(id, new T.Matrix4(), 0);
  check(
    parts.some((p) => p.sets.length),
    "Não há coordenadas TEXCOORD_0 na cena.",
  );
  const bounds = new T.Box3();
  for (const p of parts) {
    p.mesh.computeBoundingBox();
    bounds.union(p.mesh.boundingBox!);
  }
  const center = bounds.getCenter(new T.Vector3()),
    diagonal = bounds.getSize(new T.Vector3()).length();
  check(diagonal > 1e-8);
  const s = 3.1 / diagonal;
  for (const p of parts)
    p.mesh.translate(-center.x, -center.y, -center.z).scale(s, s, s);
  return parts;
}

export async function decodeMaps(parts: Part[]) {
  for (const part of parts)
    for (const pic of [part.base, part.normal, part.orm]) {
      if (!pic || pic.image) continue;
      const image = new Image();
      const url = URL.createObjectURL(
        new Blob([pic.png.slice()], { type: "image/png" }),
      );
      try {
        image.src = url;
        await image.decode();
        const canvas = document.createElement("canvas");
        canvas.width = Math.min(1024, image.naturalWidth);
        canvas.height = Math.min(1024, image.naturalHeight);
        canvas
          .getContext("2d")!
          .drawImage(image, 0, 0, canvas.width, canvas.height);
        pic.image = canvas;
      } finally {
        URL.revokeObjectURL(url);
      }
    }
  return parts;
}

// Amostra centros de células. O intervalo semiaberto evita contar duas vezes
// a aresta compartilhada entre triângulos vizinhos.
export function estimateCoverage(
  mesh: T.BufferGeometry,
  uv: T.BufferAttribute,
) {
  const n = 128;
  const delta = new Int32Array(n * (n + 1));
  const boundary = (value: number) =>
    Math.max(0, Math.min(n, Math.ceil(value * n - 0.5)));
  let rowsLeft = 1_000_000;
  const count = mesh.index?.count ?? uv.count;
  for (let i = 0; i < count; i += 3) {
    const points = [i, i + 1, i + 2]
      .map((j) => {
        const idx = mesh.index ? mesh.index.getX(j) : j;
        return { x: uv.getX(idx), y: uv.getY(idx) };
      })
      .sort((a, b) => a.y - b.y || a.x - b.x);
    const [a, b, c] = points;
    const first = boundary(a.y),
      end = boundary(c.y);
    rowsLeft -= end - first;
    if (rowsLeft < 0) return null;
    for (let row = first; row < end; row++) {
      const y = (row + 0.5) / n;
      const u = y < b.y ? a : b,
        v = y < b.y ? b : c;
      const x1 = boundary(a.x + ((c.x - a.x) * (y - a.y)) / (c.y - a.y));
      const x2 = boundary(u.x + ((v.x - u.x) * (y - u.y)) / (v.y - u.y));
      delta[row * (n + 1) + Math.min(x1, x2)]++;
      delta[row * (n + 1) + Math.max(x1, x2)]--;
    }
  }
  let depth = 0,
    covered = 0,
    shared = 0;
  for (const d of delta) {
    depth += d;
    if (depth > 0) covered++;
    if (depth > 1) shared++;
  }
  return { covered: covered / (n * n), overlap: shared / (n * n) };
}

export function uvSummary(mesh: T.BufferGeometry, uv: T.BufferAttribute) {
  let positive = 0,
    negative = 0,
    flat = 0,
    outside = 0;
  const count = mesh.index?.count ?? uv.count;
  const index = (i: number) => (mesh.index ? mesh.index.getX(i) : i);
  for (let i = 0; i < count; i += 3) {
    const a = index(i),
      b = index(i + 1),
      c = index(i + 2);
    const sign =
      (uv.getX(b) - uv.getX(a)) * (uv.getY(c) - uv.getY(a)) -
      (uv.getY(b) - uv.getY(a)) * (uv.getX(c) - uv.getX(a));
    if (Math.abs(sign) < 1e-10) flat++;
    else if (sign > 0) positive++;
    else negative++;
  }
  for (const value of uv.array) if (value < 0 || value > 1) outside++;
  return { positive, negative, flat, outside };
}

export function countUvIslands(mesh: T.BufferGeometry, uv: T.BufferAttribute) {
  const vertices = mesh.getAttribute("position");
  const triangles = (mesh.index?.count ?? vertices.count) / 3;
  if (triangles > 40_000) return null;
  const edgeOwner = new Map<string, number>();
  const canonicalVertices = new Map<string, number>();
  const vertexIds = new Int32Array(vertices.count).fill(-1);
  const parent = new Int32Array(triangles);
  const rank = new Uint8Array(triangles);
  let islands = 0;
  const root = (start: number) => {
    let node = start;
    while (parent[node] !== node) {
      parent[node] = parent[parent[node]];
      node = parent[node];
    }
    return node;
  };
  function id(i: number) {
    if (vertexIds[i] >= 0) return vertexIds[i];
    const key = [
      vertices.getX(i),
      vertices.getY(i),
      vertices.getZ(i),
      uv.getX(i),
      uv.getY(i),
    ].join(",");
    let value = canonicalVertices.get(key);
    if (value === undefined) {
      value = canonicalVertices.size;
      canonicalVertices.set(key, value);
    }
    return (vertexIds[i] = value);
  }
  const index = (i: number) => mesh.index?.getX(i) ?? i;
  for (let t = 0; t < triangles; t++) {
    const [a, b, c] = [0, 1, 2].map((i) => index(t * 3 + i));
    const area =
      (uv.getX(b) - uv.getX(a)) * (uv.getY(c) - uv.getY(a)) -
      (uv.getY(b) - uv.getY(a)) * (uv.getX(c) - uv.getX(a));
    if (Math.abs(area) < 1e-10) continue;
    parent[t] = t;
    islands++;
    const [x, y, z] = [a, b, c].map(id);
    for (const [u, v] of [
      [x, y],
      [y, z],
      [z, x],
    ]) {
      const key = Math.min(u, v) + ":" + Math.max(u, v);
      const owner = edgeOwner.get(key);
      if (owner === undefined) {
        edgeOwner.set(key, t);
        continue;
      }
      let p = root(owner),
        q = root(t);
      if (p === q) continue;
      if (rank[p] < rank[q]) [p, q] = [q, p];
      parent[q] = p;
      if (rank[p] === rank[q]) rank[p]++;
      islands--;
    }
  }
  return islands;
}
