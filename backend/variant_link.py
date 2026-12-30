"""Vínculo variante 4215264C → kit/estado → drawable (backlog nº 1).

Modela a cadeia de identidade da camiseta branca como elos com nível de
evidência (A–F), a partir apenas do levantamento local já registrado em
``docs/TRACE_1019.md`` e ``docs/LOCAL_KIT_SEARCH.md``. O objetivo é tornar
explícito — e testável — o que está confirmado, o que é candidato (E) e o
que continua desconhecido (F), sem elevar hipótese a fato.

Regras:
- Elo confirmado (D) exige destino e fonte; candidato (E) exige destino,
  fonte e justificativa; desconhecido (F) não pode ter destino.
- Nenhum elo local pode reivindicar A/B: não houve operação no console.
- ``native_ready`` só é verdadeiro se todos os elos obrigatórios estiverem
  confirmados (D ou acima) — hoje é falso: kit/estado e drawable faltam.
- O controle azul-marinho (674) é comparado por simetria: os registros de
  camada só podem diferir em identificador e hash de textura.

Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674,
arte sintética. Nenhuma operação no console é descrita ou executada aqui.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from typing import Literal

EvidenceLevel = Literal["A", "B", "C", "D", "E", "F"]
Status = Literal["confirmed", "candidate", "unknown"]

TARGET = {
    "title_id": "PPSA38500",
    "game_version": "01.002.002",
    "firmware": "13.60",
    "entry": 1019,
    "control_entry": 674,
    "item": "4215264C",
    "control_item": "34428AA7",
}

# Ordem obrigatória da cadeia de identidade.
STAGES = (
    "item_variant",
    "layer_record",
    "category",
    "kit_state",
    "drawable",
    "lod_slots_shader_uv",
    "texture_entry",
)

_STATUS_BY_EVIDENCE: dict[str, Status] = {
    "D": "confirmed",
    "E": "candidate",
    "F": "unknown",
}


class VariantLinkError(ValueError):
    """Elo, evidência ou simetria de controle inválidos."""


@dataclass(frozen=True)
class Link:
    stage: str
    source_node: str
    target_node: str | None
    relation: str
    evidence: EvidenceLevel
    source: str
    notes: str = ""
    required: bool = True

    @property
    def status(self) -> Status:
        return _STATUS_BY_EVIDENCE[self.evidence]


def validate(links: list[Link]) -> None:
    stages = [link.stage for link in links]
    if stages != list(STAGES):
        raise VariantLinkError(
            f"Cadeia deve seguir as etapas {list(STAGES)}; recebido {stages}."
        )
    for link in links:
        if link.evidence in ("A", "B", "C"):
            raise VariantLinkError(
                f"{link.stage}: evidência {link.evidence} exige console/fonte "
                "externa; a cadeia local só admite D/E/F."
            )
        if not link.source.strip():
            raise VariantLinkError(f"{link.stage}: fonte obrigatória.")
        if link.evidence == "F" and link.target_node is not None:
            raise VariantLinkError(
                f"{link.stage}: elo desconhecido (F) não pode ter destino."
            )
        if link.evidence in ("D", "E") and not link.target_node:
            raise VariantLinkError(
                f"{link.stage}: elo {link.evidence} exige destino identificado."
            )
        if link.evidence == "E" and not link.notes.strip():
            raise VariantLinkError(
                f"{link.stage}: candidato (E) exige justificativa explícita."
            )


def default_chain() -> list[Link]:
    """Cadeia da variante branca conforme TRACE_1019/LOCAL_KIT_SEARCH."""
    return [
        Link(
            "item_variant",
            "item:4215264C",
            "variant:branca-060",
            "variante",
            "D",
            "docs/TRACE_1019.md (0x2040000.pso)",
            "Chave de item da branca; controle 34428AA7/674 preservado.",
        ),
        Link(
            "layer_record",
            "variant:branca-060",
            "record:780E8D12",
            "registro de camada",
            "D",
            "docs/TRACE_1019.md (0x1900000.pso)",
            "Slot_Default, camada A2A1EB20 índice 0, Uv=1, DrawableName=0.",
        ),
        Link(
            "category",
            "record:780E8D12",
            "category:B7174333",
            "categoria",
            "D",
            "docs/TRACE_1019.md (JOAAT TShirts)",
            "Categoria compartilhada por 1.294 registros; não identifica a peça.",
        ),
        Link(
            "kit_state",
            "category:B7174333",
            None,
            "kit/estado",
            "F",
            "docs/TRACE_1019.md (0x14C0000/0x17C0000.pso)",
            "Ramos 74D6FEC5 e C5703B23 dependem de contexto; nenhum campo "
            "liga um ramo a 4215264C. GarmentPreset por herança pendente.",
        ),
        Link(
            "drawable",
            "kit_state:desconhecido",
            None,
            "drawable",
            "F",
            "docs/LOCAL_KIT_SEARCH.md",
            "Candidato de família tshirtcrewneck_mr1_012_regular_cc_un_short"
            "_full+hi aparece em outro registro, sem vínculo à 1019; "
            "DrawableName=0 nos registros da variante.",
        ),
        Link(
            "lod_slots_shader_uv",
            "drawable:desconhecido",
            None,
            "LOD/slots/shader/UV",
            "F",
            "docs/REMAINING_BLOCKERS.md",
            "Sem GLB/glTF autorizado da variante: LOD, primitivas, shader "
            "final e conjunto UV (Uv=1 ≠ TEXCOORD_1 comprovado) em aberto.",
        ),
        Link(
            "texture_entry",
            "record:780E8D12",
            "entry:decorations_3_3.ttpf#1019",
            "textura",
            "D",
            "docs/TRACE_1019.md (ETPF)",
            "9AD9A9CD2697B2E7, BC7 sRGB 1024×1024, nove mipmaps, "
            "quinta posição de MaskTextures.",
        ),
    ]


# Registros de camada (campos comparáveis) conforme TRACE_1019.md.
WHITE_RECORD = {
    "record_id": "780E8D12",
    "texture_hash": "9AD9A9CD2697B2E7",
    "slot": "Slot_Default",
    "category": "B7174333",
    "layer": "A2A1EB20",
    "layer_index": 0,
    "uv": 1,
    "drawable_name": 0,
    "uv_offset": (0, 0),
    "shear": (0, 0),
}
NAVY_RECORD = {
    **WHITE_RECORD,
    "record_id": "99DDD0B0",
    "texture_hash": "670891C1CAFD29E3",
}
EXPECTED_CONTROL_DIFFS = ("record_id", "texture_hash")


def control_symmetry(
    white: dict | None = None, navy: dict | None = None
) -> dict:
    """O controle 674 só pode diferir em id do registro e hash da textura."""
    white = WHITE_RECORD if white is None else white
    navy = NAVY_RECORD if navy is None else navy
    if set(white) != set(navy):
        raise VariantLinkError("Registros branca/controle com campos distintos.")
    diffs = sorted(k for k in white if white[k] != navy[k])
    return {
        "diffs": diffs,
        "expected_diffs": list(EXPECTED_CONTROL_DIFFS),
        "symmetric": diffs == sorted(EXPECTED_CONTROL_DIFFS),
    }


def assess(links: list[Link] | None = None) -> dict:
    links = default_chain() if links is None else links
    validate(links)
    counts = {"confirmed": 0, "candidate": 0, "unknown": 0}
    for link in links:
        counts[link.status] += 1
    blockers = [
        f"{link.stage}: {link.notes}"
        for link in links
        if link.required and link.status != "confirmed"
    ]
    return {
        "target": TARGET,
        "counts": counts,
        "native_ready": not blockers,
        "blockers": blockers,
        "control_symmetry": control_symmetry(),
        "links": [asdict(link) | {"status": link.status} for link in links],
    }


def to_markdown(links: list[Link] | None = None) -> str:
    result = assess(links)
    lines = [
        "# Vínculo variante 4215264C → kit/estado → drawable",
        "",
        ("Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · "
        "controle 674 · arte sintética. Gerado por "
        "`backend/variant_link.py` a partir de `docs/TRACE_1019.md` e "
        "`docs/LOCAL_KIT_SEARCH.md`; nenhum nível foi elevado sem prova."),
        "",
        "| Etapa | De | Para | Estado | Evidência | Fonte |",
        "|---|---|---|---|---|---|",
    ]
    for link in result["links"]:
        lines.append(
            f"| {link['stage']} | `{link['source_node']}` | "
            f"`{link['target_node'] or '—'}` | {link['status']} | "
            f"{link['evidence']} | {link['source']} |"
        )
    counts = result["counts"]
    lines += [
        "",
        (f"Confirmados: {counts['confirmed']} · candidatos: "
        f"{counts['candidate']} · desconhecidos: {counts['unknown']}. "
        f"Pronto para integração nativa: "
        f"{'sim' if result['native_ready'] else 'não'}."),
        "",
        "## Bloqueios",
        "",
        *[f"- {blocker}" for blocker in result["blockers"]],
        "",
        "## Simetria do controle 674",
        "",
        (f"Diferenças branca × azul-marinho: "
        f"{', '.join(result['control_symmetry']['diffs'])} "
        f"(esperado: {', '.join(EXPECTED_CONTROL_DIFFS)}; "
        f"simétrico: {'sim' if result['control_symmetry']['symmetric'] else 'não'})."),
        "",
        ("Próxima evidência que mudaria o estado: catálogo de kits ou "
        "GLB/glTF autorizado ligando 4215264C a drawable, LOD, slots, "
        "shader e conjunto UV — ou registro de GarmentPreset/herança "
        "que resolva o ramo de categoria."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    print(to_markdown() if args.markdown else json.dumps(assess(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
