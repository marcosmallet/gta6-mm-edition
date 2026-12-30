"""Matriz pontuada de alternativas de integração (0–100).

Pontua cada alternativa conhecida contra critérios fixos, sempre a partir
de fonte primária registrada em ``docs/COMPATIBILITY_MATRIX.md``. A nota
mede prontidão documental para a missão; ela **nunca** desbloqueia a
integração nativa sozinha. O portão (``gate``) exige, em conjunto, âmbito
PS5, versão alvo, textura de vestuário, preservação do controle 674,
restauração, estabilidade e evidência A/B. Sem isso, o veredito permanece
não elegível, qualquer que seja a nota.

Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674,
arte sintética. Nenhuma operação no console é descrita ou executada aqui.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from typing import Literal

EvidenceLevel = Literal["A", "B", "C", "D", "E", "F"]
Scope = Literal["ps5", "local-pc"]

TARGET = {
    "title_id": "PPSA38500",
    "game_version": "01.002.002",
    "firmware": "13.60",
    "entry": 1019,
    "control_entry": 674,
}


class MatrixError(ValueError):
    """Critério, pontuação ou alternativa inválida."""


@dataclass(frozen=True)
class Criterion:
    id: str
    label: str
    weight: int
    description: str


CRITERIA: tuple[Criterion, ...] = (
    Criterion(
        "alvo_versao",
        "Versão alvo documentada",
        20,
        "PPSA38500 em 01.002.002 e FW 13.60 declarados na fonte primária.",
    ),
    Criterion(
        "textura_vestuario",
        "Textura de vestuário 3D",
        25,
        "Suporte comprovado à textura da peça (BC7, nove mipmaps), "
        "não apenas imagem de interface ou redirecionamento genérico.",
    ),
    Criterion(
        "preservacao",
        "Preservação de não selecionados",
        15,
        "Controle azul-marinho (entrada 674) e demais variantes intactos.",
    ),
    Criterion(
        "restauracao",
        "Restauração e reversibilidade",
        15,
        "Retorno comprovado ao estado original, sem resíduo.",
    ),
    Criterion(
        "estabilidade",
        "Estabilidade e reprodutibilidade",
        15,
        "Execução estável e repetida na configuração alvo, sem relatos "
        "de falha com arquivo original.",
    ),
    Criterion(
        "documentacao_licenca",
        "Documentação e licença",
        10,
        "Fonte primária fixada por commit/release e licença identificada.",
    ),
)

WEIGHTS = {c.id: c.weight for c in CRITERIA}

# Portão de elegibilidade nativa: mínimos por critério, além de âmbito
# PS5, evidência A/B e nota total >= 80. Nota alta sem portão não libera.
GATE_MINIMUMS = {
    "alvo_versao": 16,
    "textura_vestuario": 20,
    "preservacao": 15,
    "restauracao": 15,
    "estabilidade": 10,
    "documentacao_licenca": 5,
}
GATE_TOTAL = 80
GATE_EVIDENCE = ("A", "B")


@dataclass(frozen=True)
class Alternative:
    id: str
    display_name: str
    scope: Scope
    evidence: EvidenceLevel
    scores: dict[str, int]
    rationale: dict[str, str]
    sources: tuple[str, ...]
    blockers: tuple[str, ...] = ()

    @property
    def total(self) -> int:
        return sum(self.scores.values())


def validate(alternatives: list[Alternative]) -> None:
    if sum(WEIGHTS.values()) != 100:
        raise MatrixError("Pesos dos critérios devem somar 100.")
    seen: set[str] = set()
    for alt in alternatives:
        if alt.id in seen:
            raise MatrixError(f"Alternativa duplicada: {alt.id}")
        seen.add(alt.id)
        if alt.evidence not in ("A", "B", "C", "D", "E", "F"):
            raise MatrixError(f"{alt.id}: evidência inválida {alt.evidence!r}.")
        if set(alt.scores) != set(WEIGHTS):
            raise MatrixError(
                f"{alt.id}: critérios {sorted(alt.scores)} != {sorted(WEIGHTS)}."
            )
        for criterion, score in alt.scores.items():
            if not isinstance(score, int) or isinstance(score, bool):
                raise MatrixError(f"{alt.id}/{criterion}: nota não inteira.")
            if not 0 <= score <= WEIGHTS[criterion]:
                raise MatrixError(
                    f"{alt.id}/{criterion}: nota {score} fora de "
                    f"0–{WEIGHTS[criterion]}."
                )
            if score > 0 and criterion not in alt.rationale:
                raise MatrixError(
                    f"{alt.id}/{criterion}: nota positiva sem justificativa."
                )
        if alt.total > 0 and not alt.sources:
            raise MatrixError(f"{alt.id}: nota positiva sem fonte primária.")
        if alt.evidence == "F" and alt.total > 0:
            raise MatrixError(
                f"{alt.id}: evidência F (não verificada) não pode pontuar."
            )


@dataclass(frozen=True)
class Assessment:
    id: str
    display_name: str
    scope: Scope
    evidence: EvidenceLevel
    total: int
    scores: dict[str, int]
    gate_passed: bool
    gate_failures: list[str]
    blockers: list[str]
    sources: list[str]


def assess(alt: Alternative) -> Assessment:
    failures: list[str] = []
    if alt.scope != "ps5":
        failures.append("Âmbito local (PC), não é integração nativa no PS5.")
    if alt.evidence not in GATE_EVIDENCE:
        failures.append(
            f"Evidência {alt.evidence}; o portão exige A ou B para o "
            "resultado descrito."
        )
    if alt.total < GATE_TOTAL:
        failures.append(f"Nota {alt.total} abaixo do mínimo {GATE_TOTAL}.")
    for criterion, minimum in GATE_MINIMUMS.items():
        if alt.scores[criterion] < minimum:
            failures.append(
                f"{criterion}: {alt.scores[criterion]}/{WEIGHTS[criterion]} "
                f"abaixo do mínimo {minimum}."
            )
    return Assessment(
        id=alt.id,
        display_name=alt.display_name,
        scope=alt.scope,
        evidence=alt.evidence,
        total=alt.total,
        scores=dict(alt.scores),
        gate_passed=not failures,
        gate_failures=failures,
        blockers=list(alt.blockers),
        sources=list(alt.sources),
    )


def rank(alternatives: list[Alternative]) -> list[Assessment]:
    validate(alternatives)
    # Determinístico: nota desc, depois id asc. Âmbito não altera a ordem;
    # quem decide elegibilidade é o portão, não a posição no ranking.
    ordered = sorted(alternatives, key=lambda a: (-a.total, a.id))
    return [assess(a) for a in ordered]


def gap_to_gate(alt: Alternative) -> dict[str, int]:
    """Quanto falta, por critério, para atingir os mínimos do portão."""
    return {
        criterion: max(0, minimum - alt.scores[criterion])
        for criterion, minimum in GATE_MINIMUMS.items()
    }


def default_alternatives() -> list[Alternative]:
    """Alternativas conhecidas, pontuadas só com o que a fonte primária diz.

    Revisão de 22/12/2026: ShadowMountPlus segue em 1.7beta12
    (40fea1c) e kraken-mount publicou a v0.6.1 (1a3478c; PS4
    param.sfo, homebrew /app0, MkPFS, ampr-emu-ng 0.5.4); as issues
    #239/#237/#245 e #130 não ganharam correção documentada para a
    configuração alvo. Nada foi elevado.
    """
    matrix = "docs/COMPATIBILITY_MATRIX.md"
    return [
        Alternative(
            id="standalone-lab",
            display_name="Laboratório gráfico independente (PC)",
            scope="local-pc",
            evidence="D",
            scores={
                "alvo_versao": 10,
                "textura_vestuario": 20,
                "preservacao": 15,
                "restauracao": 15,
                "estabilidade": 12,
                "documentacao_licenca": 10,
            },
            rationale={
                "alvo_versao": "Valida o perfil PPSA38500 01.002.002 no PC; "
                "sem console, por isso metade dos pontos.",
                "textura_vestuario": "Carrega DDS BC7 com nove mipmaps e "
                "alterna original/personalizada em slot sintético; o "
                "drawable real segue desconhecido.",
                "preservacao": "Controle 674 imutável, verificado em teste.",
                "restauracao": "Restauração verificada após alternância.",
                "estabilidade": "Ciclos repetidos aprovados no PC (evidência D).",
                "documentacao_licenca": "Código e testes neste repositório.",
            },
            sources=("backend/texture_lab.py", "backend/texture_bridge.py"),
            blockers=("Não é integração nativa; não prova carregamento no PS5.",),
        ),
        Alternative(
            id="vi-patch",
            display_name="VI-Patch",
            scope="ps5",
            evidence="C",
            scores={
                "alvo_versao": 16,
                "textura_vestuario": 0,
                "preservacao": 0,
                "restauracao": 0,
                "estabilidade": 7,
                "documentacao_licenca": 5,
            },
            rationale={
                "alvo_versao": "README cita PPSA38500 01.002.001 e 01.002.002.",
                "estabilidade": "Documentação para PS5 sem confirmação da "
                "camiseta; rádio/capas dependem de configuração adicional.",
                "documentacao_licenca": "Release v1.9.5 fixada; licença geral "
                "não identificada, por isso metade dos pontos.",
            },
            sources=(matrix, "ZiZc3/VI-Patch v1.9.5"),
            blockers=("Documenta rádio e capas; não habilita a camiseta.",),
        ),
        Alternative(
            id="shadowmountplus-nsfs",
            display_name="ShadowMountPlus (redirecionamento NSFS)",
            scope="ps5",
            evidence="E",
            scores={
                "alvo_versao": 10,
                "textura_vestuario": 5,
                "preservacao": 0,
                "restauracao": 3,
                "estabilidade": 0,
                "documentacao_licenca": 9,
            },
            rationale={
                "alvo_versao": "Issue #239 é FW 13.60/PPSA38500, mas o patch "
                "não foi especificado e o resultado foi falha.",
                "textura_vestuario": "Redirecionamento genérico de arquivo; "
                "leitura da textura da roupa não comprovada.",
                "restauracao": "Remoção do redirecionamento é plausível, "
                "não demonstrada para este recurso.",
                "documentacao_licenca": "GPL-3.0, release 1.7beta12 fixada.",
            },
            sources=(matrix, "drakmor/ShadowMountPlus#239", "#237", "#245"),
            blockers=(
                "#239: SIGBUS na inicialização inclusive com arquivo original.",
                ("#237/#245: erro 28 e desligamento relatados em outras "
                "configurações, sem correção documentada para o alvo."),
            ),
        ),
        Alternative(
            id="kraken-mount",
            display_name="kraken-mount",
            scope="ps5",
            evidence="C",
            scores={
                "alvo_versao": 6,
                "textura_vestuario": 5,
                "preservacao": 0,
                "restauracao": 3,
                "estabilidade": 4,
                "documentacao_licenca": 9,
            },
            rationale={
                "alvo_versao": "Montagem em interno/M.2/USB documentada; "
                "configuração alvo da camiseta não declarada.",
                "textura_vestuario": "Montagem genérica; streaming de "
                "texturas do título já falhou no relato #130.",
                "restauracao": "Desmontar é plausível, não demonstrado para "
                "este recurso.",
                "estabilidade": "#130 (fechada) sem comprovação de correção "
                "na configuração alvo; a v0.6.1 traz correções PS4/"
                "homebrew e ampr-emu-ng 0.5.4, não o streaming de "
                "PPSA38500.",
                "documentacao_licenca": "GPL-3.0-or-later, release v0.6.1 fixada.",
            },
            sources=(matrix, "quer3q/kraken-mount#130", "quer3q/kraken-mount v0.6.1"),
            blockers=("Sem contrato de edição/restauração da peça.",),
        ),
        Alternative(
            id="leonidaid",
            display_name="LeonidaID",
            scope="ps5",
            evidence="B",
            scores={
                "alvo_versao": 8,
                "textura_vestuario": 0,
                "preservacao": 0,
                "restauracao": 0,
                "estabilidade": 8,
                "documentacao_licenca": 9,
            },
            rationale={
                "alvo_versao": "Documenta PPSA38500 01.002.001, não 01.002.002.",
                "estabilidade": "Imagens de interface ilustradas pelo autor "
                "(evidência B para esse resultado, não para a camiseta).",
                "documentacao_licenca": "MIT, release v0.3.0 fixada.",
            },
            sources=(matrix, "heryandp/leonida-id-public v0.3.0"),
            blockers=("Sem API pública para roupas; 01.002.002 não confirmado.",),
        ),
        Alternative(
            id="ampr-emu-ng",
            display_name="ampr-emu-ng",
            scope="ps5",
            evidence="C",
            scores={
                "alvo_versao": 6,
                "textura_vestuario": 3,
                "preservacao": 0,
                "restauracao": 0,
                "estabilidade": 5,
                "documentacao_licenca": 9,
            },
            rationale={
                "alvo_versao": "Acesso a dados documentado; alvo da peça "
                "não declarado.",
                "textura_vestuario": "Trata de acesso a dados (PKG/zstd/LZ4/"
                "avulsos), não da textura da peça.",
                "estabilidade": "Documentação para PS5 sem confirmação da camiseta.",
                "documentacao_licenca": "GPL-3.0-or-later, release v0.5.3 fixada.",
            },
            sources=(matrix, "quer3q/ampr-emu-ng v0.5.3"),
            blockers=("Sem contrato de edição/restauração da peça.",),
        ),
        Alternative(
            id="leonidax",
            display_name="LeonidaX",
            scope="ps5",
            evidence="C",
            scores={
                "alvo_versao": 5,
                "textura_vestuario": 0,
                "preservacao": 0,
                "restauracao": 0,
                "estabilidade": 5,
                "documentacao_licenca": 7,
            },
            rationale={
                "alvo_versao": "Menu explicitamente limitado a 01.002.001, "
                "mesmo citando FW 13.60; alvo fora do suporte declarado.",
                "estabilidade": "Documentação para a versão citada, sem a camiseta.",
                "documentacao_licenca": "MIT, release v2.1.0 fixada.",
            },
            sources=(matrix, "a0yark/LeonidaX v2.1.0"),
            blockers=("Versão alvo fora do suporte declarado.",),
        ),
        Alternative(
            id="ml6",
            display_name="ML6",
            scope="ps5",
            evidence="C",
            scores={
                "alvo_versao": 4,
                "textura_vestuario": 0,
                "preservacao": 0,
                "restauracao": 0,
                "estabilidade": 4,
                "documentacao_licenca": 7,
            },
            rationale={
                "alvo_versao": "README menciona FW 11.60 e 01.002.001.",
                "estabilidade": "Framework experimental, sem importação "
                "autorizada de vestuário para o alvo.",
                "documentacao_licenca": "MIT/GPL-3.0 por parte; sem release "
                "estável localizada.",
            },
            sources=(matrix, "ClumsyPandal1/ML6"),
            blockers=("Sem importação de vestuário documentada para o alvo.",),
        ),
        Alternative(
            id="scripthook-vi-ps5",
            display_name="ScriptHook VI PS5",
            scope="ps5",
            evidence="F",
            scores={criterion: 0 for criterion in WEIGHTS},
            rationale={},
            sources=(matrix,),
            blockers=(
                ("Sem commit nem licença verificáveis (404 na revisão); "
                "referência em outro projeto não prova disponibilidade."),
            ),
        ),
    ]


def report(alternatives: list[Alternative] | None = None) -> dict:
    alternatives = alternatives or default_alternatives()
    assessments = rank(alternatives)
    native = [a for a in assessments if a.scope == "ps5"]
    return {
        "target": TARGET,
        "criteria": [asdict(c) for c in CRITERIA],
        "gate": {
            "total_minimum": GATE_TOTAL,
            "evidence_required": list(GATE_EVIDENCE),
            "criterion_minimums": GATE_MINIMUMS,
            "scope_required": "ps5",
        },
        "ranking": [asdict(a) for a in assessments],
        "best_native": asdict(max(native, key=lambda a: a.total)) if native else None,
        "native_integration": (
            "eligible" if any(a.gate_passed for a in native) else "not_implemented"
        ),
        "note": (
            "Nota mede prontidão documental. Nenhuma alternativa passa no "
            "portão; integração nativa ainda não implementada e nenhuma "
            "evidência foi elevada sem prova."
        ),
    }


def to_markdown(data: dict | None = None) -> str:
    data = data or report()
    lines = [
        "# Matriz pontuada de alternativas de integração",
        "",
        ("Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · "
        "controle 674 · arte sintética. Nota de 0–100 por critérios fixos; "
        "o portão de elegibilidade nativa é separado e nenhuma nota, "
        "sozinha, desbloqueia a integração."),
        "",
        "| Critério | Peso |",
        "|---|---:|",
    ]
    lines += [f"| {c['label']} | {c['weight']} |" for c in data["criteria"]]
    lines += [
        "",
        "| # | Alternativa | Âmbito | Evidência | Nota | Portão |",
        "|---:|---|---|---|---:|---|",
    ]
    for index, item in enumerate(data["ranking"], 1):
        lines.append(
            f"| {index} | {item['display_name']} | {item['scope']} | "
            f"{item['evidence']} | {item['total']} | "
            f"{'aprovado' if item['gate_passed'] else 'não elegível'} |"
        )
    lines += ["", (f"**Integração nativa: {data['native_integration']}.** "
              f"{data['note']}"), ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Emite a matriz pontuada de alternativas de integração."
    )
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    data = report()
    if args.format == "markdown":
        print(to_markdown(data))
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
