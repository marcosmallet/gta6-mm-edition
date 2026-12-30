"""Sessão conjunta de observação: orientação UV + canais do slot 4.

Une os dois classificadores locais existentes
(``backend/uv_orientation.py`` e ``backend/channel_observation.py``)
num único veredito auditável para uma futura observação autorizada
(captura ou prévia registrada pelo titular). A sessão exige
proveniência completa antes de considerar qualquer resultado
revisável e nunca eleva evidência sozinha: o veredito apenas diz se
a observação é consistente, ambígua ou incompatível com as hipóteses
registradas. ``native_ready`` permanece ``False``.

Regra da família direta/tint: o ``ColorTint`` da branca é quase
neutro, então ``slot4_direct_rgb`` e as duas hipóteses de tint são
inseparáveis com sombreamento livre (ver
``channel_observation.separability``). Uma ambiguidade restrita a
essa família é aceitável para revisão — a foto RGB é preservada a
±14% de escurecimento quase neutro sob qualquer uma das três — mas
continua registrada como ambiguidade, nunca como classificação.

Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674
intacto, arte sintética. Evidência da ferramenta: D (local).
"""

from __future__ import annotations

import argparse
import json

from . import (
    alpha_capture_robustness,
    alpha_observation,
    capture_robustness,
    channel_observation,
    perspective_sampling,
    photometric_calibration,
    uv_orientation,
)
from .mask_flags import TARGET

DIRECT_TINT_FAMILY = frozenset({
    "slot4_direct_rgb",
    "color_tint_multiply_argb",
    "color_tint_multiply_abgr",
})
SOURCE_KINDS = ("synthetic_local", "authorized_capture",
                "authorized_preview")
REQUIRED_PROVENANCE = (
    "source_kind", "variant", "entry", "control_untouched",
    "synthetic_art", "recorded_by", "recorded_at",
)


class ObservationSessionError(ValueError):
    """Sessão de observação inválida."""


def _check(condition, message):
    if not condition:
        raise ObservationSessionError(message)


def validate_provenance(provenance) -> list[str]:
    """Devolve a lista de problemas de proveniência (vazia = completa)."""
    _check(isinstance(provenance, dict), "Proveniência deve ser objeto.")
    problems = []
    for field in REQUIRED_PROVENANCE:
        if field not in provenance or provenance[field] in (None, ""):
            problems.append(f"campo ausente: {field}")
    if problems:
        return problems
    if provenance["source_kind"] not in SOURCE_KINDS:
        problems.append(f"source_kind inválido: {provenance['source_kind']}")
    if provenance["entry"] != 1019:
        problems.append(f"entrada divergente do alvo: {provenance['entry']}")
    if provenance["control_untouched"] is not True:
        problems.append("controle 674 não declarado intacto")
    if provenance["synthetic_art"] is not True:
        problems.append("arte não declarada sintética")
    return problems


def evaluate(corners, patches, provenance,
             calibrate_patches: bool = False,
             chromaticity_fallback: bool = False,
             alpha_patches=None,
             alpha_gain_fallback: bool = False) -> dict:
    """Veredito conjunto de uma sessão de observação.

    ``corners``: cores observadas tl/tr/br/bl (marcador de orientação).
    ``patches``: cores observadas dos 6 patches R/G/B (slot 4).
    ``calibrate_patches``: normaliza os patches pelas âncoras neutras
    (``backend/photometric_calibration.py``) antes de classificar o
    canal; se os portões de qualidade recusarem, vale a classificação
    bruta e a recusa fica registrada em ``calibration``.
    ``chromaticity_fallback``: se o classificador cru de orientação
    recusar (``incompatible`` — ex.: captura escurecida por exposição),
    tenta a cromaticidade dos cantos
    (``backend/capture_robustness.py``); só um ``classified`` por essa
    via substitui a orientação, e o veredito cru fica registrado em
    ``orientation_raw``. Sem a flag, nada muda.
    ``alpha_patches``: cores observadas dos 12 patches do marcador de
    alfa (``backend/alpha_observation.py``); quando presente, o
    veredito de alfa participa da sessão (``incompatible`` derruba,
    ``ambiguous`` torna inconclusiva, ``classified`` é registrado).
    Sem ele, ``alpha`` é ``None`` e nada muda.
    ``alpha_gain_fallback``: se o classificador cru de alfa recusar
    (``incompatible`` — ex.: balanço de branco da captura), tenta a
    via com ganho por canal
    (``backend/alpha_capture_robustness.py``); só um ``classified``
    por essa via substitui o alfa, e o veredito cru fica registrado
    em ``alpha_raw``. Sem a flag, nada muda.
    Vereditos: ``ready_for_review`` (orientação classificada e canal
    classificado ou ambíguo só dentro da família direta/tint, com
    proveniência completa), ``inconclusive`` (ambiguidade fora da
    família ou orientação ambígua), ``incompatible`` (algum
    classificador recusou a observação) ou ``blocked_provenance``
    (proveniência incompleta — classificadores nem são consultados
    para fins de revisão, embora os resultados brutos sejam anexados).
    """
    problems = validate_provenance(provenance)
    orientation = uv_orientation.classify(corners)
    orientation_raw = None
    if (chromaticity_fallback
            and orientation["verdict"] == "incompatible"):
        fallback = capture_robustness.classify_chromaticity(corners)
        if fallback["verdict"] == "classified":
            orientation_raw = orientation
            orientation = fallback
    calibration = None
    if calibrate_patches:
        calibration = photometric_calibration.calibrate(patches)
    if calibration is not None and calibration["verdict"] == "calibrated":
        channel = channel_observation.classify(calibration["patches"])
    else:
        channel = channel_observation.classify(patches)
    family_ambiguity = (
        channel["verdict"] == "ambiguous"
        and set(channel["candidates"]) <= DIRECT_TINT_FAMILY
        and bool(channel["candidates"])
    )
    alpha = (alpha_observation.classify(alpha_patches)
             if alpha_patches is not None else None)
    alpha_raw = None
    if (alpha_gain_fallback and alpha is not None
            and alpha["verdict"] == "incompatible"):
        fallback = alpha_capture_robustness.classify_per_channel_gain(
            alpha_patches)
        if fallback["verdict"] == "classified":
            alpha_raw = alpha
            alpha = fallback
    alpha_verdict = alpha["verdict"] if alpha is not None else None
    if problems:
        verdict = "blocked_provenance"
    elif "incompatible" in (orientation["verdict"], channel["verdict"],
                            alpha_verdict):
        verdict = "incompatible"
    elif orientation["verdict"] == "classified" and (
        channel["verdict"] == "classified" or family_ambiguity
    ) and alpha_verdict in (None, "classified"):
        verdict = "ready_for_review"
    else:
        verdict = "inconclusive"
    return {
        "target": TARGET,
        "entry": 1019,
        "control_entry_untouched": 674,
        "verdict": verdict,
        "provenance_problems": problems,
        "orientation": orientation,
        "orientation_raw": orientation_raw,
        "channel": channel,
        "alpha": alpha,
        "alpha_raw": alpha_raw,
        "calibration": calibration,
        "channel_family_ambiguity": family_ambiguity,
        "evidence": "D",
        "native_ready": False,
        "note": (
            "ready_for_review não eleva evidência nem prova integração "
            "nativa: apenas indica observação consistente o bastante "
            "para revisão humana com a fonte registrada. Promover "
            "qualquer elo exige decisão registrada à parte."
        ),
    }


def _photo_parts(photo, label):
    _check(isinstance(photo, (list, tuple)) and len(photo) == 2,
           f"{label}: esperado (imagem, quadrilátero tl/tr/br/bl).")
    return photo[0], photo[1]


def evaluate_photo(orientation_photo, channel_photo, provenance,
                   alpha_photo=None,
                   calibrate_patches: bool = False) -> dict:
    """Sessão direto de fotos não alinhadas (imagem + quadrilátero).

    Cada foto é ``(imagem PIL, quad tl/tr/br/bl geométrico)`` do
    marcador correspondente — cantos identificados pela cor apagariam
    a transformação UV, por isso a ordem é geométrica. Amostra por
    mediana em perspectiva (``backend/perspective_sampling.py``, com
    os portões de qualidade dele: quadrilátero inválido levanta
    ``PerspectiveSamplingError``, nunca amostra inventada) e avalia
    com os fallbacks de captura ligados (cromaticidade para
    orientação escurecida, ganho por canal para alfa com balanço de
    branco), registrando os vereditos crus em ``orientation_raw`` /
    ``alpha_raw`` quando usados. Proveniência e vereditos são os de
    ``evaluate()``; ``sampling`` registra método e quadriláteros.
    """
    o_image, o_quad = _photo_parts(orientation_photo, "orientation_photo")
    c_image, c_quad = _photo_parts(channel_photo, "channel_photo")
    corners = perspective_sampling.sample_orientation_corners(
        o_image, o_quad)
    patches = perspective_sampling.sample_channel_patches(c_image, c_quad)
    alpha_patches = None
    quads = {"orientation": [list(p) for p in o_quad],
             "channel": [list(p) for p in c_quad]}
    if alpha_photo is not None:
        a_image, a_quad = _photo_parts(alpha_photo, "alpha_photo")
        alpha_patches = perspective_sampling.sample_alpha_patches(
            a_image, a_quad)
        quads["alpha"] = [list(p) for p in a_quad]
    result = evaluate(
        corners, patches, provenance,
        calibrate_patches=calibrate_patches,
        chromaticity_fallback=True,
        alpha_patches=alpha_patches,
        alpha_gain_fallback=True,
    )
    result["sampling"] = {"method": "perspective_median", "quads": quads}
    return result


def synthetic_session() -> dict:
    """Auto-teste sintético: identidade + família direta/tint."""
    corners = {c: list(rgb)
               for c, rgb in uv_orientation.expected_corners(
                   "identity").items()}
    patches = {name: list(rgb) for name, rgb in
               channel_observation.predictions()[
                   "slot4_direct_rgb"].items()}
    provenance = {
        "source_kind": "synthetic_local",
        "variant": "white",
        "entry": 1019,
        "control_untouched": True,
        "synthetic_art": True,
        "recorded_by": "observation_session.synthetic_session",
        "recorded_at": "local",
    }
    return evaluate(corners, patches, provenance)


def to_markdown() -> str:
    session = synthetic_session()
    orientation = session["orientation"]
    channel = session["channel"]
    lines = [
        "# Sessão conjunta de observação (orientação + canais)",
        "",
        ("Evidência D (ferramenta local, arte sintética). Une "
        "`backend/uv_orientation.py` e `backend/channel_observation.py` "
        "num veredito único com proveniência obrigatória. "
        "`native_ready=false`; nenhum veredito eleva evidência sozinho. "
        "Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, "
        "controle 674 intacto."),
        "",
        "## Regras",
        "",
        ("- Proveniência completa é pré-requisito: fonte, variante, "
        "entrada 1019, controle 674 intacto, arte sintética, quem e "
        "quando registrou. Sem ela: `blocked_provenance`."),
        ("- Qualquer classificador `incompatible` ⇒ sessão "
        "`incompatible`."),
        ("- `ready_for_review` exige orientação classificada e canal "
        "classificado — ou ambíguo restrito à família direta/tint "
        "(`slot4_direct_rgb`, `color_tint_multiply_argb/abgr`), que é "
        "inseparável com sombreamento livre e preserva a foto RGB a "
        "±14% de escurecimento quase neutro."),
        ("- Ambiguidade fora da família ou orientação ambígua ⇒ "
        "`inconclusive`."),
        "",
        "## Auto-teste sintético (identidade + direto)",
        "",
        (f"- Orientação: `{orientation['verdict']}` "
        f"({orientation['transform']}, margem {orientation['margin']})."),
        (f"- Canal: `{channel['verdict']}` "
        f"(candidatos: {', '.join(channel['candidates'])})."),
        (f"- Sessão: `{session['verdict']}` "
        f"(ambiguidade de família: "
        f"{str(session['channel_family_ambiguity']).lower()})."),
        "",
        ("Uma captura futura autorizada entra por `evaluate()` com os "
        "cantos e patches amostrados, ou por `evaluate_photo()` direto "
        "de fotos não alinhadas (imagem + quadrilátero geométrico "
        "tl/tr/br/bl por marcador, amostragem em perspectiva com "
        "fallbacks de captura), sempre com a proveniência registrada; "
        "a revisão humana decide qualquer promoção de elo."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime docs/OBSERVATION_SESSION.md")
    args = parser.parse_args()
    if args.markdown:
        print(to_markdown(), end="")
    else:
        print(json.dumps(synthetic_session(), indent=2,
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
