"""Contrato de leitura local para os DDS já validados. Não carrega código externo do pacote."""

import re
import struct
from dataclasses import dataclass
from pathlib import Path

from scripts.audit_shirt import mip_blocks

from .mm_pack import HASH, NAVY, REL, SIZES, TITLE, VERSION, Baseline, check, digest


@dataclass(frozen=True)
class TextureKey:
    entry: int
    texture: str
    item: str
    path: str = REL
    title: str = TITLE
    version: str = VERSION


WHITE = TextureKey(1019, HASH, "4215264C")
BLUE = TextureKey(674, NAVY, "34428AA7")


def etpf_check(file, rows):
    # Cabeçalho e registros publicados em docs/shared.md e em OpenRage ttpf Entry::parse.
    with file.open("rb") as f:
        header = f.read(16)
        check(len(header) == 16, "Cabeçalho incompleto.")
        magic, version, count, _ = struct.unpack("<4sIII", header)
        check(
            (magic, version, count) == (b"ETPF", 0x270, 1716)
            and set(rows) == set(range(count)),
            "Cabeçalho PS5 divergente.",
        )
        records = f.read(count * 16)
        keys = f.read(count * 8)
        check(len(keys) == count * 8, "Tabela de identificadores incompleta.")
    for idx, key in [(1019, HASH), (674, NAVY)]:
        size, layout = struct.unpack_from("<II", records, 16 * idx)
        found = struct.unpack_from("<Q", keys, 8 * idx)[0]
        fields = (
            (size & 16383) + 1,
            ((size >> 14) & 16383) + 1,
            (size >> 28) + (layout & 7),
            (layout >> 3) & 127,
        )
        check(
            found == int(key, 16) and fields == (1024, 1024, 9, 99),
            "Metadados ETPF divergentes.",
        )
        check(
            rows[idx][:3] == ("hash_" + key, "1024x1024", "Bc7UnormSrgb")
            and re.search(r"\b9 mip\(s\)", rows[idx][3]),
            "OpenRage divergiu da tabela ETPF.",
        )


def read_originals(path: Path, temp: Path) -> tuple[bytes, bytes]:
    """O chamador autentica o TTPF e fornece uma pasta temporária exclusiva."""
    from .rage import run, ttp_rows

    check(
        path.resolve() == path and temp.resolve() == temp and temp.is_dir(),
        "Caminho do leitor inválido.",
    )
    rows = ttp_rows(run("ttpf", "info", path))
    etpf_check(path, rows)
    out = temp / "originals"
    out.mkdir()
    for key in (WHITE, BLUE):
        run("ttpf", "export", path, out, "--format", "dds", "--index", key.entry)

    def read(index):
        dds = out / f"{index}.dds"
        check(
            dds.resolve() == dds
            and dds.stat().st_size == 148 + sum(n * n for n in SIZES),
            "Exportação DDS fora do perfil.",
        )
        return dds.read_bytes()

    return read(WHITE.entry), read(BLUE.entry)


class ResourceAdapter:
    """Modelo de um consumidor de DDS em memória, limitado às duas peças conhecidas."""

    def __init__(self, originals: tuple[bytes, bytes], baseline: Baseline):
        self._baseline = baseline
        self._originals = {WHITE: originals[0], BLUE: originals[1]}
        self._override: bytes | None = None
        self._verify_originals()

    def _verify_originals(self):
        for key, expected in (
            (WHITE, self._baseline.original_dds),
            (BLUE, self._baseline.navy),
        ):
            data = self.read(key)
            check(
                type(data) is bytes and digest(data) == expected,
                "DDS de origem divergente.",
            )
            mip_blocks(data)

    def read(self, key: TextureKey) -> bytes:
        check(
            type(key) is TextureKey
            and type(key.entry) is int
            and key in self._originals,
            "Recurso fora do perfil.",
        )
        if self._override is not None and key == WHITE:
            return self._override
        return self._originals[key]

    def level(self, key: TextureKey, level: int) -> memoryview:
        check(type(level) is int and 0 <= level < len(SIZES), "Nível inexistente.")
        return mip_blocks(self.read(key))[SIZES[level]]

    def activate(self, data: bytes):
        check(
            self._override is None
            and type(data) is bytes
            and digest(data) == self._baseline.replacement,
            "DDS temporário alterado ou sessão já ativa.",
        )
        mip_blocks(data)
        self._override = data

    def deactivate(self):
        self._override = None

    def verify_restored(self):
        check(self._override is None, "Substituição ainda ativa.")
        self._verify_originals()

    def verify_active(self, audit: dict):
        check(
            self._override is not None
            and digest(self.read(WHITE)) == self._baseline.replacement
            and digest(self.read(BLUE)) == self._baseline.navy,
            "Seleção de DDS divergente.",
        )
        original = mip_blocks(self._originals[WHITE])
        navy = mip_blocks(self._originals[BLUE])
        result = []
        for i, width in enumerate(SIZES):
            blocks = self.level(WHITE, i)
            check(
                blocks != original[width] and self.level(BLUE, i) == navy[width],
                "Mudança indevida na cadeia de níveis.",
            )
            result.append({"width": width, "height": width, "sha256": digest(blocks)})
        check(result == audit["texture"]["mips"], "Níveis divergentes da auditoria.")
        return [
            item | {"bytes": len(self.level(WHITE, i))} for i, item in enumerate(result)
        ]
