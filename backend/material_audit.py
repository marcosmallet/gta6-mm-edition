"""Audita somente os metadados ETPF e as exportações XML locais já disponíveis."""

import json
import struct
from collections import defaultdict
from xml.etree import ElementTree as ET

from .materials import LAYERS, SHARED, VICE, reference


def joaat(name):
    result = 0
    for byte in name.lower().encode("ascii"):
        result = ((result + byte) * 1025) & 0xFFFFFFFF
        result ^= result >> 6
    result = (result * 9) & 0xFFFFFFFF
    return f"{((result ^ (result >> 11)) * 32769) & 0xFFFFFFFF:08X}"


def verify(value, expected, field):
    if value != expected:
        raise ValueError(f"Metadados divergentes em {field}")


def etpf(path, index):
    """Confere um registro diretamente na tabela descrita em TTPF_SPEC."""
    with path.open("rb") as stream:
        magic, version, count, _ = struct.unpack("<4sIII", stream.read(16))
        verify((magic, version), (b"ETPF", 0x270), "ETPF")
        if not 0 <= index < count:
            raise ValueError("Entrada fora da tabela")
        stream.seek(16 + 16 * index)
        size, layout = struct.unpack("<II", stream.read(8))
        stream.seek(16 + 16 * count + 8 * index)
        key = struct.unpack("<Q", stream.read(8))[0]
    return (
        f"{key:016X}",
        (size & 16383) + 1,
        ((size >> 14) & 16383) + 1,
        (size >> 28) + (layout & 7),
        (layout >> 3) & 127,
    )


def values(node, path, digits):
    return [
        f"{n:0{digits}X}" if n else "0"
        for item in node.findall(path)
        if (n := int(item.attrib["value"])) >= 0
    ]


def masks(path, catalog):
    table = ET.parse(path).getroot().find("hash_76D87206")
    if table is None or len(table) % 2:
        raise ValueError("Tabela de peças inválida")
    wanted = set(LAYERS) | {item.texture_hash for item in catalog.values()}
    users = defaultdict(set)
    seen = set()
    for i in range(0, len(table), 2):
        key, value = table[i], table[i + 1]
        verify((key.tag, value.tag), ("Key", "Value"), "par Key/Value")
        item_hash = key.text.removeprefix("hash_")
        if item_hash in seen:
            raise ValueError("Chave repetida")
        seen.add(item_hash)
        textures = values(value, ".//MaskTextures/Item", 16)
        for texture in wanted.intersection(textures):
            users[texture].add(item_hash)
        if item_hash not in catalog:
            continue
        item = catalog[item_hash]
        params = item.material
        verify(joaat(item.garment), item_hash, "JOAAT")
        verify(textures, params["MaskTextures"].split(", "), "MaskTextures")
        verify(
            values(value, ".//MaskTints/Item", 8),
            params["MaskTints"].split(", "),
            "MaskTints",
        )
        verify(value.findtext(".//MaskFlags"), params["MaskFlags"], "MaskFlags")
        verify(
            value.find(".//MaskScale").get("value"), params["MaskScale"], "MaskScale"
        )
        verify(values(value, "ColorTint", 8), [params["ColorTint"]], "ColorTint")
    for key, item in catalog.items():
        verify(
            users[item.texture_hash],
            {key, *SHARED} if key == VICE else {key},
            "referências",
        )
    return {
        "items": len(seen),
        "unique_users": {k: len(users[k]) for k in sorted(wanted)},
    }


def transforms(path, catalog):
    by_texture = {item.texture_hash: item for item in catalog.values()}
    records = defaultdict(list)
    depth = 0
    # Um Item externo contém muitos Item filhos. Liberar apenas ao concluir o externo.
    for event, node in ET.iterparse(path, events=("start", "end")):
        if event == "start":
            depth += 1
            continue
        if depth == 3 and node.tag == "Item":
            for texture in values(node, "hash_EF888D7E/Item/hash_5ADAFF50/Item", 16):
                if texture not in by_texture:
                    continue
                row = by_texture[texture]
                record = node.findtext("Name").removeprefix("hash_")
                verify(node.find("Uv").get("value"), row.material["Uv"], "Uv")
                verify(node.find("DrawableName").get("value"), "0", "DrawableName")
                verify(
                    node.findtext("LayerItems/Item/Name"),
                    "hash_" + row.material["LayerName"],
                    "LayerItems",
                )
                matrix = list(map(float, node.findtext("UvTransform").split()))
                verify(len(matrix), 12, "UvTransform")
                if row.item_hash != VICE:
                    verify(record, row.material["RecordName"], "Name")
                    verify(
                        matrix,
                        list(map(float, row.material["UvTransform"].split())),
                        "UvTransform",
                    )
                records[texture].append(record)
            node.clear()
        depth -= 1
    for key, row in catalog.items():
        verify(
            len(records[row.texture_hash]), 8 if key == VICE else 1, "referências UV"
        )
    return dict(records)


def audit(folder, peds):
    catalog = {item.item_hash: item for item in reference()}
    for key, item in catalog.items():
        expected = (
            item.texture_hash,
            item.width,
            item.height,
            item.mips,
            98 if key == VICE else 99,
        )
        verify(etpf(peds / item.file, item.entry), expected, item.file)
    for index, key in zip([5981, 793, 3677, 2334], LAYERS, strict=True):
        verify(
            etpf(peds / "peds_loose.ttpf", index), (key, 256, 256, 7, 71), "peds_loose"
        )
    inventory = folder / "0xFC0000.pso.xml"
    count = None
    if inventory.is_file():
        keys = [
            n.text
            for n in ET.parse(inventory)
            .getroot()
            .findall("hash_D7010B19/hash_D7010B19/Item")
        ]
        for key in catalog:
            verify(keys.count("hash_" + key), 1, "índice de chaves")
        count = len(set(keys))
    return masks(folder / "0x2040000.pso.xml", catalog) | {
        "inventory_distinct_keys": count,
        "uv_records": transforms(folder / "0x1900000.pso.xml", catalog),
    }


if __name__ == "__main__":
    from scripts.copy_assets import LOG, ROOT

    print(json.dumps(audit(LOG / "openrage-clear", ROOT / "data/ttdb/peds"), indent=2))
