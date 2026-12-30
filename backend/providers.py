"""Contrato local dos provedores de runtime, incluindo os adaptadores PS5."""

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal, Protocol

from .mm_pack import (
    AUDIT,
    DDS,
    ROLLBACK,
    TITLE,
    VERSION,
    ManifestValidator,
    RollbackManifest,
    check,
    digest,
)
from .resources import BLUE, WHITE, ResourceAdapter, read_originals
from .settings import sha


@dataclass(frozen=True)
class CompatibilityContext:
    title_id: str
    game_version: str
    firmware: str
    install_type: str
    storage_type: str
    shadowmount: str = "unknown"
    observed_version: str | None = None


@dataclass(frozen=True)
class CompatibilityResult:
    supported: bool
    confidence: Literal["A", "B", "C", "D", "E", "F"]
    reasons: list[str]
    evidence_refs: list[str]
    blocking_conditions: list[str]
    status: Literal["Supported", "Experimental", "Unknown"]


class RuntimeProvider(Protocol):
    id: str
    display_name: str
    supported_platforms: tuple[str, ...]

    def probe_compatibility(
        self, context: CompatibilityContext
    ) -> CompatibilityResult: ...
    def validate_pack(self, pack: bytes) -> dict[str, bytes]: ...
    def stage(self, pack: bytes) -> None: ...
    def activate(self) -> None: ...
    def status(self) -> str: ...
    def deactivate(self) -> None: ...
    def verify_rollback(self) -> bool: ...


class CompatibilityMatrix:
    @staticmethod
    def simulator(context):
        reasons = []
        if context.title_id != TITLE:
            reasons.append("O pacote exige PPSA38500.")
        if context.game_version not in (VERSION, "1.002.002"):
            reasons.append("A simulação exige a revisão 01.002.002.")
        if context.observed_version is not None and context.observed_version not in (
            VERSION,
            "1.002.002",
        ):
            reasons.append(
                "A versão do registro local do console não confirma o perfil 01.002.002."
            )
        return CompatibilityResult(
            not reasons,
            "D",
            ["Teste no PC com o pacote local. Nenhuma comunicação com o console."],
            ["rage", "viewer"],
            reasons,
            "Unknown" if reasons else "Supported",
        )

    @staticmethod
    def nsfs(context):
        match = (
            context.title_id,
            context.firmware,
            context.install_type,
            context.shadowmount,
        ) == (TITLE, "13.60", "pkg", "1.7beta12")
        reason = (
            "O relato 239 descreve falha com RPF original na mesma configuração de firmware, título, pacote e gerenciador."
            if match
            else "Não há evidência para essa configuração."
        )
        return CompatibilityResult(
            False,
            "E",
            [reason],
            ["nsfs"],
            ["Falta comprovar leitura e restauração do TTPF desta roupa."],
            "Experimental" if match else "Unknown",
        )


class Ps5Provider:
    """Adaptador PS5 sem implementação de integração ainda.

    Os métodos não levantam erro por bloqueio: retornam o estado atual
    (nada preparado/ativado) até existir uma implementação real.
    """

    supported_platforms: tuple[str, ...] = ("PS5",)

    def status(self):
        return "experimental"

    def validate_pack(self, pack):
        return {}

    def stage(self, pack):
        return None

    def activate(self):
        return None

    def deactivate(self):
        return None

    def verify_rollback(self):
        return False


class LeonidaIdProvider(Ps5Provider):
    id = "leonidaid"
    display_name = "LeonidaID"

    @staticmethod
    def probe_compatibility(context):
        return CompatibilityResult(
            False,
            "B",
            ["A versão 0.3.0 documenta texturas da interface em 01.002.001."],
            ["leonida"],
            ["Sem API pública para roupas ou suporte confirmado a 01.002.002."],
            "Experimental",
        )


class NsfsProvider(Ps5Provider):
    id = "nsfs"
    display_name = "ShadowMount+ NSFS"
    probe_compatibility = staticmethod(CompatibilityMatrix.nsfs)


class ScriptHookProvider(Ps5Provider):
    id = "shvi"
    display_name = "ScriptHook VI PS5"

    @staticmethod
    def probe_compatibility(context):
        return CompatibilityResult(
            False,
            "C",
            [
                "O SDK descreve imagens na tela. O renderizador do PS5 ignora essas chamadas."
            ],
            ["shvi", "shvi-sdk"],
            [
                "Faltam suporte documentado à revisão 01.002.002 e uma API para a textura da roupa."
            ],
            "Experimental",
        )


class SimulatorRuntimeProvider:
    id = "simulator"
    display_name = "Simulador local"
    supported_platforms = ("Windows",)
    probe_compatibility = staticmethod(CompatibilityMatrix.simulator)

    def __init__(
        self,
        context,
        validator: ManifestValidator,
        source: Path,
        root: Path,
        *,
        reader=read_originals,
    ):
        self.context = context
        self.validator = validator
        self.source = source
        self.root = root
        self.reader = reader
        self.adapter: ResourceAdapter | None = None
        self.audit = {}
        self.temp = None
        self.expected = validator.builder.trust
        self.rollback = RollbackManifest(expected_original_sha256=self.expected.source)
        self.events = ["idle"]
        self.source_checks: list[str] = []

    def status(self):
        return self.rollback.provider_state

    def transition(self, state, **kwargs):
        self.rollback = RollbackManifest(
            **(self.rollback.model_dump() | kwargs | {"provider_state": state})
        )
        self.events.append(state)

    def validate_pack(self, pack):
        check(self.probe_compatibility(self.context).supported, "Perfil incompatível.")
        return self.validator.validate(pack)

    def original_matches(self):
        if self.source.resolve() != self.source:
            return False
        measured = sha(self.source)
        self.source_checks.append(measured)
        return measured == self.expected.source

    def stage(self, pack):
        check(self.status() == "idle", "Sessão já iniciada.")
        files = self.validate_pack(pack)
        check(
            self.root.resolve() == self.root
            and self.root.is_dir()
            and not self.source.is_relative_to(self.root),
            "Área temporária inválida.",
        )
        if not self.original_matches():
            self.transition("failed", final_verification_status="failed")
            raise ValueError("SHA-256 do original divergente.")
        self.rollback = RollbackManifest.model_validate_json(files[ROLLBACK])
        self.temp = TemporaryDirectory(dir=self.root, prefix="mm-sim-")
        try:
            folder = Path(self.temp.name)
            originals = self.reader(self.source, folder)
            self.adapter = ResourceAdapter(originals, self.expected)
            self.audit = json.loads(files[AUDIT])
            path = folder / "1019.dds"
            with path.open("xb") as handle:
                handle.write(files[DDS])
            self.transition("staged", staged_files=[path.name])
        except BaseException:
            self.adapter = None
            self.transition("failed", final_verification_status="failed")
            self.temp.cleanup()
            self.temp = None
            raise

    def resolve(self, index):
        check(type(index) is int and index in (1019, 674), "Entrada alheia ao ensaio.")
        if self.adapter is None:
            return self.expected.original_dds if index == 1019 else self.expected.navy
        return digest(self.adapter.read(WHITE if index == 1019 else BLUE))

    def activate(self):
        check(self.status() == "staged", "Ativação fora de ordem.")
        path = Path(self.temp.name) / "1019.dds"
        check(
            path.resolve() == path
            and path.stat().st_size == len(self.adapter.read(WHITE)),
            "DDS temporário alterado.",
        )
        self.adapter.activate(path.read_bytes())
        self.transition("active")

    def deactivate(self):
        check(self.status() in ("active", "staged"), "Desativação fora de ordem.")
        self.adapter.deactivate()
        try:
            self.temp.cleanup()
        except OSError:
            self.transition("failed", final_verification_status="failed")
            raise
        self.transition("inactive", staged_files=[])

    def verify_rollback(self):
        check(self.status() == "inactive", "Restauração fora de ordem.")
        try:
            self.adapter.verify_restored()
            ok = (
                not Path(self.temp.name).exists()
                and self.resolve(1019) == self.expected.original_dds
                and self.original_matches()
            )
        except (OSError, ValueError):
            ok = False
        self.transition(
            "verified" if ok else "failed",
            final_verification_status="verified" if ok else "failed",
        )
        return ok

    def run(self, pack):
        self.stage(pack)
        try:
            self.activate()
            mips = self.adapter.verify_active(self.audit)
        finally:
            self.deactivate()
            check(self.verify_rollback(), "Falha ao verificar a restauração.")
        return {
            "resource_check": {
                "source": "openrage" if self.reader is read_originals else "synthetic",
                "entry_index": WHITE.entry,
                "preserved_index": BLUE.entry,
                "replacement_sha256": self.expected.replacement,
                "mips": mips,
                "unchanged": self.audit["unchanged"],
                "rollback_verified": self.status() == "verified",
            },
            "pack": digest(pack),
            "checked_at": datetime.now(UTC).isoformat(),
            "original_before": self.source_checks[0],
            "original_after": self.source_checks[-1],
            "events": self.events,
            "rollback": self.rollback.model_dump(),
            "provider": self.id,
        }


PROVIDERS: tuple[type[RuntimeProvider], ...] = (
    SimulatorRuntimeProvider,
    LeonidaIdProvider,
    NsfsProvider,
    ScriptHookProvider,
)
