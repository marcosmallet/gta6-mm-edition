"""M&M Texture Bridge: contrato de integração de texturas do M&M Edition.

Recebe um M&M Pack v2, valida manifesto, hashes e o DDS BC7 de forma
independente (somente biblioteca padrão), descreve o recurso alvo, avalia
provedores conhecidos contra o ambiente alvo e produz um plano de integração
com evidências e bloqueios explícitos.

Nenhum provedor aqui instala, ativa ou altera recursos no console. Provedores
sem suporte comprovado para a textura de vestuário na versão alvo são
representados pelo estado real, nunca como operações fictícias.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import struct
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

EvidenceLevel = Literal["A", "B", "C", "D", "E", "F"]
ProviderState = Literal["available", "experimental", "unknown"]

TARGET = {
    "title_id": "PPSA38500",
    "game_version": "01.002.002",
    "firmware": "13.60",
    "item": "4215264C",
    "layer_record": "780E8D12",
    "texture_hash": "9AD9A9CD2697B2E7",
    "entry": 1019,
    "control_item": "34428AA7",
    "control_entry": 674,
    "control_texture_hash": "670891C1CAFD29E3",
    "format": "BC7 UNORM sRGB",
    "dxgi": 99,
    "width": 1024,
    "height": 1024,
    "mipmaps": 9,
    "allowed_box": (168, 16, 856, 1008),
}
MIP_SIZES = [1024 >> i for i in range(9)]
# BC7: blocos 4x4 de 16 bytes; níveis menores que 4 px ocupam um bloco.
MIP_BYTES = [max(1, (n // 4) ** 2) * 16 for n in MIP_SIZES]
DDS_HEADER_BYTES = 148
DDS_BYTES = DDS_HEADER_BYTES + sum(MIP_BYTES)
PACK_ENTRIES = {
    "manifest.json",
    "base.png",
    "art.png",
    "composition.png",
    "stamp.dds",
    "quality.json",
}
MAX_PACKAGE = 18 * 1024**2


class BridgeError(ValueError):
    """Pacote, textura ou plano inválido para o Bridge."""


def digest(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


@dataclass(frozen=True)
class ResourceDescriptor:
    """Identidade e requisitos do recurso gráfico alvo."""

    title_id: str = TARGET["title_id"]
    game_version: str = TARGET["game_version"]
    firmware: str = TARGET["firmware"]
    item: str = TARGET["item"]
    layer_record: str = TARGET["layer_record"]
    texture_hash: str = TARGET["texture_hash"]
    entry: int = TARGET["entry"]
    control_item: str = TARGET["control_item"]
    control_entry: int = TARGET["control_entry"]
    format: str = TARGET["format"]
    dxgi: int = TARGET["dxgi"]
    width: int = TARGET["width"]
    height: int = TARGET["height"]
    mipmaps: int = TARGET["mipmaps"]
    allowed_box: tuple[int, int, int, int] = TARGET["allowed_box"]
    resource_kind: str = "garment-texture-3d"


@dataclass(frozen=True)
class TextureReport:
    valid: bool
    size: int
    sha256: str
    dxgi: int | None
    width: int | None
    height: int | None
    mipmaps: int | None
    mip_bytes: list[int]
    mip_sha256: list[str]
    problems: list[str] = field(default_factory=list)


class TextureValidator:
    """Valida estruturalmente um DDS BC7 sRGB DXGI 99 com nove mipmaps.

    Validade estrutural não é prova de compatibilidade nativa no PS5.
    """

    @staticmethod
    def validate_dds(raw: bytes) -> TextureReport:
        problems: list[str] = []
        dxgi = width = height = mipmaps = None
        if len(raw) != DDS_BYTES:
            problems.append(f"Tamanho {len(raw)} != {DDS_BYTES} bytes esperados.")
        if len(raw) >= DDS_HEADER_BYTES:
            if raw[:4] != b"DDS ":
                problems.append("Assinatura DDS ausente.")
            header_size, _flags, height, width = struct.unpack_from("<4I", raw, 4)
            mipmaps = struct.unpack_from("<I", raw, 28)[0]
            fourcc = raw[84:88]
            dxgi = struct.unpack_from("<I", raw, 128)[0]
            if header_size != 124:
                problems.append(f"Cabeçalho legado de {header_size} != 124 bytes.")
            if fourcc != b"DX10":
                problems.append("Pixel format não é DX10.")
            if dxgi != TARGET["dxgi"]:
                problems.append(f"DXGI {dxgi} != 99 (BC7 UNORM sRGB).")
            if (width, height) != (TARGET["width"], TARGET["height"]):
                problems.append(f"Resolução {width}x{height} != 1024x1024.")
            if mipmaps != TARGET["mipmaps"]:
                problems.append(f"Mipmaps {mipmaps} != 9.")
        else:
            problems.append("Arquivo menor que o cabeçalho DDS/DX10 de 148 bytes.")
        mip_sha: list[str] = []
        offset = DDS_HEADER_BYTES
        for size in MIP_BYTES:
            chunk = raw[offset : offset + size]
            mip_sha.append(digest(chunk) if len(chunk) == size else "")
            if len(chunk) != size:
                problems.append("Cadeia de mipmaps truncada.")
                break
            offset += size
        return TextureReport(
            valid=not problems,
            size=len(raw),
            sha256=digest(raw),
            dxgi=dxgi,
            width=width,
            height=height,
            mipmaps=mipmaps,
            mip_bytes=list(MIP_BYTES),
            mip_sha256=mip_sha,
            problems=problems,
        )


@dataclass(frozen=True)
class PackageReport:
    valid: bool
    manifest: dict
    entries: list[str]
    file_hashes_ok: bool
    texture: TextureReport
    problems: list[str] = field(default_factory=list)


class PackageReader:
    """Lê e confere um M&M Pack v2 sem abrir arquivos do jogo."""

    @staticmethod
    def read(raw: bytes) -> PackageReport:
        problems: list[str] = []
        if not 0 < len(raw) <= MAX_PACKAGE:
            raise BridgeError("Tamanho do pacote inválido.")
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                names = archive.namelist()
                if len(names) != len(set(names)):
                    problems.append("Entradas duplicadas no ZIP.")
                if set(names) != PACK_ENTRIES:
                    problems.append(
                        f"Entradas {sorted(names)} != contrato Pack v2 "
                        f"{sorted(PACK_ENTRIES)}."
                    )
                files = {name: archive.read(name) for name in set(names)}
        except (zipfile.BadZipFile, RuntimeError, EOFError) as exc:
            raise BridgeError("ZIP corrompido.") from exc
        manifest: dict = {}
        try:
            manifest = json.loads(files.get("manifest.json", b"{}"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            problems.append("manifest.json não é JSON válido.")
        expected = {
            "schema_version": 2,
            "evidence": "D",
            "platform": "PC",
            "reference_profile": "PPSA38500-01.002.002",
            "reference_item": TARGET["item"],
            "reference_texture": TARGET["texture_hash"],
            "reference_entry": TARGET["entry"],
            "control_entry": TARGET["control_entry"],
            "ps5_validated": False,
        }
        for key, value in expected.items():
            if manifest.get(key) != value:
                problems.append(f"Manifesto: {key}={manifest.get(key)!r} != {value!r}.")
        declared = manifest.get("files") or {}
        hashes_ok = set(declared) == PACK_ENTRIES - {"manifest.json"} and all(
            name in files and digest(files[name]) == declared[name] for name in declared
        )
        if not hashes_ok:
            problems.append("Hashes declarados no manifesto divergem dos arquivos.")
        texture = TextureValidator.validate_dds(files.get("stamp.dds", b""))
        problems.extend(texture.problems)
        return PackageReport(
            valid=not problems,
            manifest=manifest,
            entries=sorted(files),
            file_hashes_ok=hashes_ok,
            texture=texture,
            problems=problems,
        )

    @classmethod
    def read_path(cls, path: str | Path) -> PackageReport:
        return cls.read(Path(path).read_bytes())


@dataclass(frozen=True)
class ProviderCapabilities:
    id: str
    display_name: str
    state: ProviderState
    evidence: EvidenceLevel
    platforms: tuple[str, ...]
    resource_kinds: tuple[str, ...]
    game_versions: tuple[str, ...]
    supports_garment_texture: bool
    preserves_unselected: bool | None
    offers_restoration: bool | None
    reversible: bool | None
    blockers: tuple[str, ...] = ()
    references: tuple[str, ...] = ()


class ProviderRegistry:
    """Provedores conhecidos, com estado honesto de compatibilidade."""

    def __init__(self, providers: list[ProviderCapabilities] | None = None):
        self._providers = {p.id: p for p in (providers or default_providers())}

    def register(self, provider: ProviderCapabilities) -> None:
        self._providers[provider.id] = provider

    def get(self, provider_id: str) -> ProviderCapabilities:
        return self._providers[provider_id]

    def all(self) -> list[ProviderCapabilities]:
        return list(self._providers.values())


def default_providers() -> list[ProviderCapabilities]:
    return [
        ProviderCapabilities(
            id="standalone-lab",
            display_name="Laboratório gráfico independente (PC)",
            state="available",
            evidence="D",
            platforms=("PC",),
            resource_kinds=("garment-texture-3d", "dds-bc7"),
            game_versions=(),
            supports_garment_texture=True,
            preserves_unselected=True,
            offers_restoration=True,
            reversible=True,
            references=("docs/TEXTURE_LOADING_LAB.md",),
        ),
        ProviderCapabilities(
            id="leonidaid",
            display_name="LeonidaID",
            state="experimental",
            evidence="B",
            platforms=("PS5",),
            resource_kinds=("ui-image",),
            game_versions=("01.002.001",),
            supports_garment_texture=False,
            preserves_unselected=None,
            offers_restoration=None,
            reversible=None,
            blockers=(
                ("Documenta texturas de interface em 01.002.001; sem API pública "
                "para roupas nem suporte confirmado a 01.002.002."),
            ),
            references=("backend/providers.py", "docs/COMPATIBILITY_MATRIX.md"),
        ),
        ProviderCapabilities(
            id="nsfs",
            display_name="ShadowMount+ NSFS",
            state="experimental",
            evidence="E",
            platforms=("PS5",),
            resource_kinds=("file-redirection",),
            game_versions=(),
            supports_garment_texture=False,
            preserves_unselected=None,
            offers_restoration=None,
            reversible=None,
            blockers=(
                ("Issue #239 relata falha com arquivo original na configuração "
                "FW 13.60/PPSA38500/pacote; leitura e restauração do TTPF da "
                "roupa não comprovadas."),
            ),
            references=("drakmor/ShadowMountPlus#239",),
        ),
        ProviderCapabilities(
            id="shvi",
            display_name="ScriptHook VI PS5",
            state="experimental",
            evidence="C",
            platforms=("PS5",),
            resource_kinds=("ui-image",),
            game_versions=(),
            supports_garment_texture=False,
            preserves_unselected=None,
            offers_restoration=None,
            reversible=None,
            blockers=(
                ("SDK descreve imagens na tela; sem API documentada para a "
                "textura da roupa nem suporte confirmado a 01.002.002."),
            ),
            references=("backend/providers.py",),
        ),
    ]


@dataclass(frozen=True)
class CompatibilityVerdict:
    provider_id: str
    compatible: bool
    state: ProviderState
    evidence: EvidenceLevel
    reasons: list[str]
    blockers: list[str]


class CompatibilityChecker:
    """Compara capacidades declaradas com o recurso e o ambiente alvo."""

    @staticmethod
    def check(
        provider: ProviderCapabilities, resource: ResourceDescriptor
    ) -> CompatibilityVerdict:
        reasons: list[str] = []
        blockers: list[str] = list(provider.blockers)
        if provider.state != "available":
            blockers.append(f"Provedor em estado '{provider.state}'.")
        if resource.resource_kind not in provider.resource_kinds:
            blockers.append(
                f"Não declara suporte a '{resource.resource_kind}' "
                f"(declara: {', '.join(provider.resource_kinds) or 'nada'})."
            )
        if not provider.supports_garment_texture:
            blockers.append("Sem suporte comprovado a textura de vestuário 3D.")
        if provider.game_versions and resource.game_version not in provider.game_versions:
            blockers.append(
                f"Versões declaradas {provider.game_versions} não incluem "
                f"{resource.game_version}."
            )
        if provider.preserves_unselected is not True:
            blockers.append("Preservação de recursos não selecionados não comprovada.")
        if provider.offers_restoration is not True or provider.reversible is not True:
            blockers.append("Restauração/reversibilidade não comprovadas.")
        compatible = not blockers
        if compatible:
            reasons.append(
                "Capacidades declaradas cobrem o recurso, com preservação e "
                "restauração; evidência "
                f"{provider.evidence} (não é prova nativa no PS5)."
            )
        return CompatibilityVerdict(
            provider_id=provider.id,
            compatible=compatible,
            state=provider.state,
            evidence=provider.evidence,
            reasons=reasons,
            blockers=blockers,
        )


@dataclass
class EvidenceCollector:
    events: list[dict] = field(default_factory=list)

    def record(self, kind: str, detail: str, level: EvidenceLevel = "D") -> None:
        self.events.append({"kind": kind, "detail": detail, "level": level})


@dataclass(frozen=True)
class IntegrationPlan:
    resource: ResourceDescriptor
    package_valid: bool
    selected_provider: str | None
    verdicts: list[CompatibilityVerdict]
    states: list[str]
    blockers: list[str]
    next_steps: list[str]
    evidence: list[dict]


class IntegrationPlanner:
    """Monta o plano sem inventar operações de instalação."""

    def __init__(self, registry: ProviderRegistry | None = None):
        self.registry = registry or ProviderRegistry()

    def plan(
        self, package: PackageReport, resource: ResourceDescriptor | None = None
    ) -> IntegrationPlan:
        resource = resource or ResourceDescriptor()
        collector = EvidenceCollector()
        collector.record(
            "package-validation",
            f"Pack v2 válido={package.valid}; DDS sha256={package.texture.sha256}; "
            f"nove mipmaps conferidos={package.texture.valid}.",
        )
        verdicts = [
            CompatibilityChecker.check(p, resource) for p in self.registry.all()
        ]
        for verdict in verdicts:
            collector.record(
                "provider-check",
                f"{verdict.provider_id}: compatível={verdict.compatible}, "
                f"estado={verdict.state}.",
                verdict.evidence,
            )
        compatible = [v for v in verdicts if v.compatible]
        selected = compatible[0].provider_id if compatible and package.valid else None
        blockers: list[str] = []
        if not package.valid:
            blockers.append("Pacote inválido: " + "; ".join(package.problems))
        native = [
            v for v in verdicts if v.provider_id != "standalone-lab" and v.compatible
        ]
        if not native:
            blockers.append(
                "Nenhum provedor nativo PS5 comprovado para textura de vestuário "
                "em PPSA38500 01.002.002; integração no jogo ainda não implementada."
            )
        states = ["received", "validated" if package.valid else "rejected"]
        if selected:
            states += ["provider-selected", "ready-for-lab"]
        next_steps = [
            ("Executar o ciclo de vida da textura no laboratório independente "
            "(alternância, cache, descarte e restauração) com arte sintética."),
            ("Reavaliar provedores quando houver interface documentada para "
            "textura de vestuário na versão alvo."),
            ("Completar o vínculo variante 4215264C -> kit/estado -> drawable "
            "com LOD, slots de material, shader e conjunto UV."),
        ]
        return IntegrationPlan(
            resource=resource,
            package_valid=package.valid,
            selected_provider=selected,
            verdicts=verdicts,
            states=states,
            blockers=blockers,
            next_steps=next_steps,
            evidence=collector.events,
        )


class DiagnosticReporter:
    @staticmethod
    def to_dict(plan: IntegrationPlan, package: PackageReport) -> dict:
        return {
            "bridge": "M&M Texture Bridge",
            "resource": asdict(plan.resource),
            "package": {
                "valid": package.valid,
                "entries": package.entries,
                "file_hashes_ok": package.file_hashes_ok,
                "problems": package.problems,
                "texture": asdict(package.texture),
                "manifest_ps5_validated": package.manifest.get("ps5_validated"),
            },
            "selected_provider": plan.selected_provider,
            "states": plan.states,
            "verdicts": [asdict(v) for v in plan.verdicts],
            "blockers": plan.blockers,
            "next_steps": plan.next_steps,
            "evidence": plan.evidence,
            "native_ps5_integration": "not_implemented",
        }


def diagnose(raw: bytes) -> dict:
    package = PackageReader.read(raw)
    plan = IntegrationPlanner().plan(package)
    return DiagnosticReporter.to_dict(plan, package)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Valida um M&M Pack v2 e emite o diagnóstico do Texture Bridge."
    )
    parser.add_argument("pack", help="Caminho do M&M Pack v2 (.zip)")
    args = parser.parse_args(argv)
    report = diagnose(Path(args.pack).read_bytes())
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["package"]["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
