"""Laboratório independente do ciclo de vida de texturas (evidência D).

Modela, em CPU e com recursos sintéticos, o ciclo que um provedor nativo
precisaria sustentar: carregar DDS BC7 validado, associar textura a material,
alternar original/personalizada, servir os nove mipmaps, cache limitado,
descarte, restauração do original e diagnóstico. Não é integração com o
jogo nem prova de compatibilidade no PS5.
"""

from __future__ import annotations

import time
from collections import OrderedDict
from dataclasses import dataclass, field

from .texture_bridge import (
    DDS_HEADER_BYTES,
    MIP_BYTES,
    MIP_SIZES,
    BridgeError,
    TextureReport,
    TextureValidator,
    digest,
)


@dataclass
class LoadedTexture:
    name: str
    report: TextureReport
    mips: list[bytes]
    loads: int = 1
    last_used: float = field(default_factory=time.monotonic)

    @property
    def resident_bytes(self) -> int:
        return sum(len(m) for m in self.mips)


@dataclass
class MaterialSlot:
    name: str
    original: str
    active: str
    control: bool = False


class TextureLab:
    """Cache de texturas com slots de material e restauração verificável."""

    def __init__(self, cache_budget_bytes: int = 8 * 1024**2):
        if cache_budget_bytes <= 0:
            raise BridgeError("Orçamento de cache deve ser positivo.")
        self.budget = cache_budget_bytes
        self._textures: OrderedDict[str, LoadedTexture] = OrderedDict()
        self._slots: dict[str, MaterialSlot] = {}
        self.events: list[dict] = []
        self.evictions = 0
        self.swaps = 0
        self.restores = 0

    # -- carregamento -----------------------------------------------------
    def load(self, name: str, raw: bytes) -> LoadedTexture:
        report = TextureValidator.validate_dds(raw)
        if not report.valid:
            raise BridgeError(f"DDS inválido para '{name}': {report.problems}")
        existing = self._textures.get(name)
        if existing is not None:
            if existing.report.sha256 != report.sha256:
                raise BridgeError(
                    f"'{name}' já carregada com outro conteúdo; descarte antes."
                )
            existing.loads += 1
            existing.last_used = time.monotonic()
            self._textures.move_to_end(name)
            self._log("cache-hit", name)
            return existing
        mips, offset = [], DDS_HEADER_BYTES
        for size in MIP_BYTES:
            mips.append(raw[offset : offset + size])
            offset += size
        texture = LoadedTexture(name=name, report=report, mips=mips)
        self._textures[name] = texture
        self._log("load", name, sha256=report.sha256)
        self._evict_to_budget(protected=name)
        return texture

    def unload(self, name: str) -> bool:
        if any(slot.active == name for slot in self._slots.values()):
            raise BridgeError(f"'{name}' está ativa em um slot; restaure antes.")
        removed = self._textures.pop(name, None)
        if removed is not None:
            self._log("unload", name, freed=removed.resident_bytes)
        return removed is not None

    # -- slots de material -------------------------------------------------
    def bind_slot(self, slot: str, original: str, *, control: bool = False) -> None:
        if original not in self._textures:
            raise BridgeError(f"Textura original '{original}' não carregada.")
        self._slots[slot] = MaterialSlot(slot, original, original, control)
        self._log("bind", slot, original=original, control=control)

    def swap(self, slot: str, replacement: str) -> None:
        material = self._slot(slot)
        if material.control:
            raise BridgeError(f"Slot de controle '{slot}' não pode ser alterado.")
        if replacement not in self._textures:
            raise BridgeError(f"Textura '{replacement}' não carregada.")
        material.active = replacement
        self.swaps += 1
        self._touch(replacement)
        self._log("swap", slot, active=replacement)

    def restore(self, slot: str) -> bool:
        material = self._slot(slot)
        was_swapped = material.active != material.original
        material.active = material.original
        if was_swapped:
            self.restores += 1
        self._touch(material.original)
        self._log("restore", slot, active=material.active)
        return self.verify_slot(slot)

    def verify_slot(self, slot: str) -> bool:
        material = self._slot(slot)
        active = self._textures.get(material.active)
        return (
            active is not None
            and material.active == material.original
            and digest(b"".join(active.mips))
            == digest(b"".join(self._textures[material.original].mips))
        )

    # -- acesso ------------------------------------------------------------
    def mip(self, name: str, level: int) -> bytes:
        if not 0 <= level < len(MIP_SIZES):
            raise BridgeError(f"Nível de mip {level} fora de 0–8.")
        texture = self._textures.get(name)
        if texture is None:
            raise BridgeError(f"Textura '{name}' não carregada.")
        self._touch(name)
        return texture.mips[level]

    def active_texture(self, slot: str) -> str:
        return self._slot(slot).active

    # -- diagnóstico --------------------------------------------------------
    def diagnostics(self) -> dict:
        return {
            "evidence": "D",
            "native_ps5_integration": "not_implemented",
            "budget_bytes": self.budget,
            "resident_bytes": sum(t.resident_bytes for t in self._textures.values()),
            "textures": {
                name: {
                    "sha256": t.report.sha256,
                    "loads": t.loads,
                    "mipmaps": len(t.mips),
                    "resident_bytes": t.resident_bytes,
                }
                for name, t in self._textures.items()
            },
            "slots": {
                name: {
                    "original": s.original,
                    "active": s.active,
                    "control": s.control,
                    "restored": s.active == s.original,
                }
                for name, s in self._slots.items()
            },
            "swaps": self.swaps,
            "restores": self.restores,
            "evictions": self.evictions,
            "events": list(self.events),
        }

    # -- internos ------------------------------------------------------------
    def _slot(self, slot: str) -> MaterialSlot:
        try:
            return self._slots[slot]
        except KeyError:
            raise BridgeError(f"Slot '{slot}' inexistente.") from None

    def _touch(self, name: str) -> None:
        texture = self._textures.get(name)
        if texture is not None:
            texture.last_used = time.monotonic()
            self._textures.move_to_end(name)

    def _evict_to_budget(self, protected: str) -> None:
        active = {slot.active for slot in self._slots.values()}
        while sum(t.resident_bytes for t in self._textures.values()) > self.budget:
            victim = next(
                (n for n in self._textures if n != protected and n not in active),
                None,
            )
            if victim is None:
                break
            freed = self._textures.pop(victim).resident_bytes
            self.evictions += 1
            self._log("evict", victim, freed=freed)

    def _log(self, kind: str, subject: str, **extra) -> None:
        self.events.append({"kind": kind, "subject": subject, **extra})


def run_lifecycle(original: bytes, custom: bytes, control: bytes, cycles: int = 25):
    """Exercita alternância/restauração repetidas preservando o controle."""
    lab = TextureLab()
    lab.load("original-1019", original)
    lab.load("custom-1019", custom)
    lab.load("control-674", control)
    lab.bind_slot("garment-white", "original-1019")
    lab.bind_slot("garment-navy", "control-674", control=True)
    control_before = digest(b"".join(lab._textures["control-674"].mips))
    started = time.perf_counter()
    for _ in range(cycles):
        lab.swap("garment-white", "custom-1019")
        for level in range(9):
            lab.mip("custom-1019", level)
        if not lab.restore("garment-white"):
            raise BridgeError("Restauração do slot branco falhou.")
    elapsed = time.perf_counter() - started
    control_after = digest(b"".join(lab._textures["control-674"].mips))
    report = lab.diagnostics()
    report["cycles"] = cycles
    report["elapsed_seconds"] = round(elapsed, 6)
    report["control_preserved"] = control_before == control_after
    report["final_state_restored"] = lab.active_texture("garment-white") == (
        "original-1019"
    )
    return report
