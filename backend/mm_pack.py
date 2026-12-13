"""Formato interno M&M Pack v1. Só a arte sintética previamente auditada é aceita."""

import hashlib
import io
import json
import zipfile
from dataclasses import dataclass
from typing import Literal

from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

from scripts.audit_shirt import levels
from scripts.probe_color import BOX, HASH, REL

TITLE = "PPSA38500"
VERSION = "01.002.002"
NAVY = "670891C1CAFD29E3"
DDS = f"textures/{HASH}.dds"
PREVIEW = "previews/preview.png"
AUDIT = "validation/audit.json"
ROLLBACK = "rollback/manifest.json"
HASHES = "validation/hashes.json"
MANIFEST = "manifest.json"
FILES = {DDS, PREVIEW, AUDIT, ROLLBACK, HASHES, MANIFEST}
PREFIX = "mm-pack/"
CREATED = "2026-12-12T18:40:10Z"
DUAL_SHA = "92c11e9f5f1fd0a584e5366db31cbb4463f50dad168b63fda809c4733f6da4a5"
MAX_SIZE = 2 * 1024 * 1024
SIZES = [1024 >> i for i in range(9)]


def digest(data: bytes):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return json.dumps(
        data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def check(condition, message):
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class Baseline:
    source: str
    copy: str
    original_dds: str
    replacement: str
    navy: str


# Valores externos ao ZIP. A interface nunca importa a confiança do próprio pacote.
TEST_001 = Baseline(
    "c84992c05c0d98685b5d044fca3a3cb2caf74524373d5bba7709581e193d4f5f",
    "4717635ebaa0166be2fa683ea6c07a9da2e02e9deed5465b07db792559e4111a",
    "3ad1f63b9b7a3aa64ea3655a2276adf97c9b6fba52d90ad2d37e90ff3ec431e0",
    "6f1fccbbd26058867d8ded1f3e2882fc87118976ab4b02f52ab0ed3962457e1d",
    "e809a15cebfb0a4ade48ca789710e2a792ac5ff0054f1d39f7e470c9ae85c8b1",
)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class TextureOverrideManifest(Strict):
    schema_version: Literal[1] = 1
    title_id: Literal["PPSA38500"] = TITLE
    game_versions: list[Literal["01.002.002"]] = Field(
        default_factory=lambda: [VERSION], min_length=1, max_length=1
    )
    source_tTPF_path: Literal["data/ttdb/peds/decorations_3_3.ttpf"] = REL
    entry_index: Literal[1019] = 1019
    texture_hash: Literal["9AD9A9CD2697B2E7"] = HASH
    item_hash: Literal["4215264C"] = "4215264C"
    internal_name: Literal["garment_s01_tshirtcrewneck_mr1_012_060"] = (
        "garment_s01_tshirtcrewneck_mr1_012_060"
    )
    format: Literal["BC7_UNORM_SRGB"] = "BC7_UNORM_SRGB"
    color_space: Literal["sRGB"] = "sRGB"
    width: Literal[1024] = 1024
    height: Literal[1024] = 1024
    mip_count: Literal[9] = 9
    source_sha256: str = Field(pattern="^[a-f0-9]{64}$")
    replacement_sha256: str = Field(pattern="^[a-f0-9]{64}$")
    print_bounds: tuple[Literal[168], Literal[16], Literal[856], Literal[1008]] = BOX
    provenance: Literal["M&M TEST 001 / OpenRage 0.2.0 / local"] = (
        "M&M TEST 001 / OpenRage 0.2.0 / local"
    )
    created_at: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
    contains_personal_media: Literal[False] = False


class RollbackManifest(Strict):
    source_file: str = REL
    expected_original_sha256: str
    provider_state: Literal[
        "idle", "staged", "active", "inactive", "verified", "failed"
    ] = "idle"
    staged_files: list[str] = Field(default_factory=list)
    cleanup_steps: list[str] = Field(
        default_factory=lambda: [
            "deactivate",
            "remove_local_stage",
            "verify_source_sha256",
        ]
    )
    final_verification_status: Literal["pending", "verified", "failed"] = "pending"


def inspect_dds(data):
    chain = levels(data)
    with Image.open(io.BytesIO(data), formats=["DDS"]) as im:
        im.load()
        alpha = im.getchannel("A")
        bounds = alpha.getbbox()
        check(
            bounds
            and bounds[0] >= BOX[0]
            and bounds[1] >= BOX[1]
            and bounds[2] <= BOX[2]
            and bounds[3] <= BOX[3],
            "Alfa fora da estampa ou vazio.",
        )
        histogram = alpha.histogram()
        preview = io.BytesIO()
        # A prévia não leva o RGB de pixels totalmente transparentes.
        Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).crop(
            BOX
        ).convert("RGB").save(preview, "PNG")
    return {
        "alpha": {
            "transparent": histogram[0],
            "opaque": histogram[255],
            "partial": 1024**2 - histogram[0] - histogram[255],
            "bounds": list(bounds),
        },
        "sha256": digest(data),
        "mips": [{"width": n, "height": n, "sha256": chain[str(n)]} for n in SIZES],
    }, preview.getvalue()


def validate_audit(audit, trust):
    check(
        audit["total"] == 1716
        and audit["unchanged"] == 1715
        and audit["changed"] == ["1019.dds"],
        "Alteração fora de 1019.",
    )
    check(audit["navySHA256"] == trust.navy, "A entrada 674 mudou.")
    check(
        audit["originalSHA256"] == trust.source and audit["copySHA256"] == trust.copy,
        "Origem ou cópia divergente.",
    )


@dataclass(frozen=True)
class PackBuilder:
    trust: Baseline
    created_at: str
    viewer: bool = False

    def build(self, dds):
        details, preview = inspect_dds(dds)
        t = self.trust
        check(details["sha256"] == t.replacement, "DDS não pertence ao M&M TEST 001.")
        manifest = TextureOverrideManifest(
            source_sha256=t.source,
            replacement_sha256=t.replacement,
            created_at=self.created_at,
        )
        audit = {
            "total": 1716,
            "unchanged": 1715,
            "changed": ["1019.dds"],
            "originalSHA256": t.source,
            "copySHA256": t.copy,
            "navySHA256": t.navy,
            "originalDDS": t.original_dds,
            "navyEntry": 674,
            "navyHash": NAVY,
            "texture": details,
            "viewer_0_6_0": self.viewer,
            "consoleValidated": False,
        }
        files = {
            MANIFEST: canonical(manifest.model_dump()),
            DDS: dds,
            PREVIEW: preview,
            AUDIT: canonical(audit),
            ROLLBACK: canonical(
                RollbackManifest(expected_original_sha256=t.source).model_dump()
            ),
        }
        files[HASHES] = canonical({k: digest(v) for k, v in files.items()})
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as z:
            for k, v in sorted(files.items()):
                item = zipfile.ZipInfo(PREFIX + k, (1980, 1, 1, 0, 0, 0))
                item.create_system = 3
                item.external_attr = 0o100600 << 16
                z.writestr(item, v)
        return stream.getvalue()


@dataclass(frozen=True)
class ManifestValidator:
    builder: PackBuilder

    def validate(self, raw):
        check(0 < len(raw) <= MAX_SIZE, "Tamanho do pacote inválido.")
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                check(
                    len(z.infolist()) == len(FILES)
                    and set(z.namelist()) == {PREFIX + k for k in FILES},
                    "Caminho não permitido, arquivo ausente ou duplicado.",
                )
                check(
                    all(
                        i.compress_type == 0
                        and i.flag_bits == 0
                        and i.file_size == i.compress_size
                        and i.external_attr == 0o100600 << 16
                        for i in z.infolist()
                    )
                    and sum(i.file_size for i in z.infolist()) <= MAX_SIZE,
                    "Entrada ZIP inválida.",
                )
                files = {k: z.read(PREFIX + k) for k in FILES}
        except (zipfile.BadZipFile, RuntimeError, EOFError, NotImplementedError) as exc:
            raise ValueError("ZIP corrompido.") from exc
        hashes = files.pop(HASHES)
        check(
            hashes == canonical({k: digest(v) for k, v in files.items()}),
            "Hashes divergentes.",
        )
        m = TextureOverrideManifest.model_validate_json(files[MANIFEST])
        t = self.builder.trust
        check(
            m.source_sha256 == t.source
            and m.replacement_sha256 == digest(files[DDS]) == t.replacement,
            "Hash do manifesto divergente.",
        )
        check(
            raw == self.builder.build(files[DDS]),
            "Pacote divergente da arte e auditoria locais.",
        )
        return files
