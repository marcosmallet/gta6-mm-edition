"""Preset/paleta/canais: registros 780E8D12 (branca) × 99DDD0B0 (controle).

Correlaciona os slots de máscara/tinta já levantados localmente
(``docs/TRACE_1019.md`` e ``docs/MATERIAL_RESEARCH.md``) sem elevar
hipótese a fato:

- Fatos (D): valores brutos de ``MaskTextures``/``MaskTints`` por slot,
  ``ColorTint``, ``MaskFlags``, ``MaskScale``, ``OverlayPreset`` vazio e
  a identidade dos registros de camada exceto id/hash da textura.
- Desconhecido (F): ``GarmentPreset`` e sua herança, ordem de aplicação
  das camadas e semântica de cada canal no shader final.
- Hipóteses (E): papel de cada slot/canal, sempre com teste capaz de
  falsificá-la usando arte sintética (M&M TEST 001).

Regra de segurança derivada dos dados: só o slot 4 (quinta posição) é
exclusivo da variante (1 chave distinta); os slots 0–3 são
compartilhados por dezenas/centenas de peças e nunca são alvo de
edição. O controle 674 permanece imutável.

Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674.
Nenhuma operação no console é descrita ou executada aqui.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from typing import Literal

EvidenceLevel = Literal["D", "E", "F"]

TARGET = {
    "title_id": "PPSA38500",
    "game_version": "01.002.002",
    "firmware": "13.60",
    "entry": 1019,
    "control_entry": 674,
    "white_record": "780E8D12",
    "control_record": "99DDD0B0",
}


class MaterialPresetError(ValueError):
    """Slot, hipótese ou evidência inválidos."""


@dataclass(frozen=True)
class Slot:
    index: int
    white_texture: str
    control_texture: str
    white_tint: str
    control_tint: str
    distinct_keys: int  # chaves distintas que citam a textura da branca
    format: str
    editable: bool
    evidence: EvidenceLevel = "D"
    source: str = "docs/MATERIAL_RESEARCH.md (0x2040000.pso)"


# Slots 0–3: máscaras auxiliares BC1 256×256 compartilhadas (branca) e
# zeros no controle. Slot 4: textura da estampa, exclusiva da variante.
SLOTS = (
    Slot(0, "F689DBDD85B0F79C", "0", "70D1D1D1", "0", 233, "BC1 256×256", False),
    Slot(1, "1F1E10FACFDD318B", "0", "35CECECE", "0", 86, "BC1 256×256", False),
    Slot(2, "981DADCFCDCBD873", "0", "4EBBBBBB", "0", 107, "BC1 256×256", False),
    Slot(3, "5E4C62E908A811CC", "0", "12AFAFB1", "0", 91, "BC1 256×256", False),
    Slot(
        4,
        "9AD9A9CD2697B2E7",
        "670891C1CAFD29E3",
        "0",
        "0",
        1,
        "BC7 sRGB 1024×1024",
        True,
        source="docs/TRACE_1019.md (ETPF, entrada 1019/674)",
    ),
)

# Campos de material por variante (valores brutos, sem interpretar ordem
# de canais da paleta).
VARIANTS = {
    "white": {
        "item": "4215264C",
        "record": "780E8D12",
        "entry": 1019,
        "color_tint": "FFDCE3E5",
        "mask_flags": 0xF2,
        "mask_scale": 1.0,
        "overlay_preset": "",
        "garment_preset": None,  # herança pendente (F)
    },
    "control": {
        "item": "34428AA7",
        "record": "99DDD0B0",
        "entry": 674,
        "color_tint": "FF41210E",
        "mask_flags": 0xC0,
        "mask_scale": 1.0,
        "overlay_preset": "",
        "garment_preset": None,
    },
}

# Canais medidos no DDS (MATERIAL_RESEARCH.md): auxiliares 0,1,3 só têm
# canal R não nulo; a 2 é quase cinza; a estampa usa RGB 0–255.
CHANNEL_FACTS = {
    "aux_red_only_slots": (0, 1, 3),
    "aux_near_gray_slots": (2,),
    "print_rgb_full_range": True,
    "print_alpha_bounds": "[168,856) × [16,1008)",
}


@dataclass(frozen=True)
class Hypothesis:
    name: str
    statement: str
    evidence: EvidenceLevel
    basis: str
    falsification_test: str


HYPOTHESES = (
    Hypothesis(
        "aux_slots_tint_mask",
        "Slots 0–3 funcionam como máscaras de tinta (tint mask/paleta): "
        "canal único ou cinza multiplicado pela MaskTint do slot.",
        "E",
        "Auxiliares BC1 com G=B=0 (slots 0,1,3) ou quase cinza (slot 2) "
        "e MaskTints não nulas só na branca; controle zera textura e tinta.",
        "Arte sintética monocromática por canal no slot 4 e comparação "
        "com/sem máscaras auxiliares em prévia local; se a cor final não "
        "depender das MaskTints, a hipótese cai.",
    ),
    Hypothesis(
        "slot4_direct_rgb",
        "O slot 4 passa RGB direto (MaskTint=0 não tinge a estampa).",
        "E",
        "MaskTints[4]=0 nas duas variantes e RGB da estampa cobre "
        "0–255 em todos os canais; zero pode, porém, significar outra "
        "convenção (ex.: tinta herdada do preset).",
        "Marcadores sintéticos R/G/B puros e cinza médio no slot 4; "
        "desvio sistemático de matiz indica tinta/preset atuando.",
    ),
    Hypothesis(
        "mask_flags_enable_slots",
        "Bits de MaskFlags habilitam slots: F2 (branca) × C0 (controle) "
        "diferem nos bits 0x32, coincidindo com os 4 slots auxiliares "
        "presentes só na branca.",
        "E",
        "XOR F2^C0=0x32 (bits 1,4,5); branca tem 4 máscaras auxiliares "
        "e controle nenhuma, mas há outras variáveis (ColorTint).",
        "Correlacionar MaskFlags × nº de máscaras não nulas nas 11.171 "
        "peças da tabela local; quebra do padrão falsifica o mapeamento "
        "bit→slot.",
    ),
    Hypothesis(
        "garment_preset_inheritance",
        "GarmentPreset resolvido por herança define shader/paleta final.",
        "F",
        "OverlayPreset vazio é campo distinto; nenhum registro local "
        "resolve a herança do preset da peça.",
        "Obter declaração autorizada de preset/material da variante ou "
        "GLB/glTF com materiais; sem isso permanece F.",
    ),
)


def validate(slots=SLOTS, hypotheses=HYPOTHESES) -> None:
    if [s.index for s in slots] != list(range(5)):
        raise MaterialPresetError("Slots devem ser 0–4 em ordem.")
    editable = [s.index for s in slots if s.editable]
    if editable != [4]:
        raise MaterialPresetError(
            f"Só o slot 4 pode ser editável; recebido {editable}."
        )
    for slot in slots:
        if slot.editable and slot.distinct_keys != 1:
            raise MaterialPresetError(
                f"Slot {slot.index} editável mas compartilhado por "
                f"{slot.distinct_keys} chaves."
            )
        if not slot.editable and slot.distinct_keys <= 1:
            raise MaterialPresetError(
                f"Slot {slot.index} marcado compartilhado sem prova."
            )
    for hyp in hypotheses:
        if hyp.evidence == "D":
            raise MaterialPresetError(
                f"{hyp.name}: hipótese não pode reivindicar D sem prova."
            )
        if not hyp.basis.strip() or not hyp.falsification_test.strip():
            raise MaterialPresetError(
                f"{hyp.name}: base e teste de falsificação obrigatórios."
            )


def diff_variants() -> dict:
    """Diferenças bruta branca × controle (fatos D, sem interpretação)."""
    white, control = VARIANTS["white"], VARIANTS["control"]
    flags_xor = white["mask_flags"] ^ control["mask_flags"]
    return {
        "records": [white["record"], control["record"]],
        "layer_records_identical_except": ["record_id", "texture_hash"],
        "color_tint": [white["color_tint"], control["color_tint"]],
        "mask_flags": [f"{white['mask_flags']:02X}", f"{control['mask_flags']:02X}"],
        "mask_flags_xor": f"{flags_xor:02X}",
        "mask_flags_diff_bits": [b for b in range(8) if flags_xor >> b & 1],
        "mask_scale_equal": white["mask_scale"] == control["mask_scale"],
        "overlay_preset_empty_both": (
            white["overlay_preset"] == control["overlay_preset"] == ""
        ),
        "garment_preset": "unknown (F)",
        "slots_differing": [
            s.index
            for s in SLOTS
            if (s.white_texture, s.white_tint)
            != (s.control_texture, s.control_tint)
        ],
        "slot4_tint_zero_both": SLOTS[4].white_tint == SLOTS[4].control_tint == "0",
    }


def assess() -> dict:
    validate()
    return {
        "target": TARGET,
        "slots": [asdict(s) for s in SLOTS],
        "diff": diff_variants(),
        "channel_facts": {
            k: list(v) if isinstance(v, tuple) else v
            for k, v in CHANNEL_FACTS.items()
        },
        "hypotheses": [asdict(h) for h in HYPOTHESES],
        "editable_slots": [s.index for s in SLOTS if s.editable],
        "color_predictable": False,
        "blockers": [
            ("GarmentPreset/herança desconhecidos (F): aparência final "
            "não é previsível só pelos valores brutos."),
            ("Ordem de aplicação das camadas e semântica dos canais no "
            "shader sem declaração de material (F)."),
            ("Hipóteses de canal (E) aguardam marcadores sintéticos e/ou "
            "correlação na tabela de 11.171 peças."),
        ],
    }


def to_markdown() -> str:
    result = assess()
    diff = result["diff"]
    lines = [
        "# Preset, paleta e canais — 780E8D12 × 99DDD0B0",
        "",
        ("Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · "
        "controle 674 · arte sintética. Gerado por "
        "`backend/material_preset.py` a partir de `docs/TRACE_1019.md` e "
        "`docs/MATERIAL_RESEARCH.md`; nenhum nível foi elevado sem prova."),
        "",
        "| Slot | Textura branca | Controle | Tint branca | Chaves | Editável |",
        "|---|---|---|---|---|---|",
    ]
    for s in result["slots"]:
        lines.append(
            f"| {s['index']} | `{s['white_texture']}` | "
            f"`{s['control_texture']}` | `{s['white_tint']}` | "
            f"{s['distinct_keys']} | {'sim' if s['editable'] else 'não'} |"
        )
    lines += [
        "",
        (f"- Registros de camada idênticos exceto "
        f"{', '.join(diff['layer_records_identical_except'])} (D)."),
        (f"- `ColorTint` {diff['color_tint'][0]} × {diff['color_tint'][1]}; "
        f"`MaskFlags` {diff['mask_flags'][0]} × {diff['mask_flags'][1]} "
        f"(XOR {diff['mask_flags_xor']}, bits "
        f"{diff['mask_flags_diff_bits']}); `MaskScale` igual; "
        f"`OverlayPreset` vazio nos dois (D)."),
        ("- `GarmentPreset`/herança: desconhecido (F). Cor final **não** "
        "previsível só pelos valores brutos."),
        ("- Só o slot 4 é exclusivo (1 chave) e editável; slots 0–3 são "
        "compartilhados (233/86/107/91 chaves) e ficam intactos."),
        "",
        "## Hipóteses de canal",
        "",
        "| Hipótese | Evidência | Teste de falsificação |",
        "|---|---|---|",
    ]
    for h in result["hypotheses"]:
        lines.append(
            f"| {h['name']} | {h['evidence']} | {h['falsification_test']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    print(to_markdown() if args.markdown else json.dumps(assess(), indent=2))


if __name__ == "__main__":
    main()
