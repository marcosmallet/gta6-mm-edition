"""Marcador unificado do slot 4: orientação + canais + alfa numa foto só.

Até aqui cada pergunta tinha o seu marcador e a sua observação:
orientação UV (``uv_orientation``), canais R/G/B
(``channel_observation``) e semântica do alfa (``alpha_observation``),
unidos só na sessão que recebe cores pré-amostradas de fotos distintas
(``observation_session.evaluate_photo``). Cada troca de textura numa
futura observação autorizada é uma operação a mais — e os
classificadores separados pressupõem as outras dimensões resolvidas:
o de canais supõe alfa opaco comportado, o de alfa supõe canais
diretos, o de orientação supõe cor preservada. Se o alfa for
invertido, os patches opacos de canal/orientação viram cor de base;
se houver permutação de canais, os patches magenta/ciano do alfa
mudam de cor; se a UV estiver rodada, as grades de canal/alfa rodam
junto e os pontos geométricos de amostragem caem em outras regiões.

Este módulo fecha essa lacuna com um único marcador sintético
(1024×1024, DDS BC7 sRGB, 9 mipmaps, só slot 4) e um classificador
**conjunto** sobre as 560 combinações (8 transformações diedrais ×
10 hipóteses de canal × 7 hipóteses de alfa), modelando as
interações em vez de assumi-las:

- layout: cantos de orientação (alfa 255), grade 3×2 de canais
  (alfa 255) e grade 6×2 de alfa amarelo/azure, sem sobreposição —
  amarelo/azure têm luma extrema (226/48), então blend sRGB ×
  linear segue separável mesmo sob canal monocromático (margem
  ≈8 RMSE, contra ≈3,2 do magenta/ciano do marcador de alfa
  isolado); o azure (0,32,255) também quebra a invariância à
  permutação R↔G que amarelo/azul teriam com alfa invertido
  (degenerescência exata medida no arnês, RMSE 0 nas duas). A
  linha azure corre em ordem de alfa **decrescente** em u
  (19/12/2026): com as duas linhas crescentes, o nível de alfa
  correlacionava com a posição e o ajuste espacial/local absorvia
  parte do sinal — sob gamma 0,5 + sombra local 0,7 a margem do
  alfa parava em 4,62 (abaixo do portão 6) e blend_linear ficava
  em 0,18; invertida, 7,94 e 9,15, sem WRONG no arnês de 10
  casos (custo: canal unresolved, nunca errado, sob alfa
  invertido + sombra + gamma);
- pipeline assumido (registrado, hipótese E): RGB do slot 4 passa
  pela hipótese de canal, depois compõe sobre a cor de base pela
  hipótese de alfa, depois sofre sombreamento escalar da captura;
- a amostragem segue a transformação candidata: para cada uma das 8,
  os 22 centros são amostrados onde aquela transformação colocaria
  as regiões (amostrar pontos geométricos fixos cairia nas bordas
  das grades rodadas); a transformação verdadeira amostra os centros
  exatos, as demais amostram o que houver naqueles lugares;
- sombreamento e cor de base são ajustados por mínimos quadrados
  em cada combinação (blend linear em luz linear, por alternância);
- recusa honesta: ``incompatible`` se o melhor RMSE > 20 ou a faixa
  dinâmica < 40; ``ambiguous`` se a margem para a 2ª combinação
  < 6 RMSE. A família direta/tint segue inseparável — mas o
  resultado resolve dimensão a dimensão (transformação, canal, alfa)
  pela margem contra a melhor combinação que difere naquela
  dimensão, então uma ambiguidade restrita à família não esconde
  orientação e alfa decididos.

Evidência da ferramenta: D (local, sintética). Hipóteses seguem E;
``native_ready=false``; classificar não eleva evidência sem a fonte
registrada. Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019,
controle 674 intacto, arte sintética. O DDS não entra no M&M Pack v2.
"""

from __future__ import annotations

import argparse
import io
import itertools
import json
import math

from PIL import Image

from . import (
    alpha_observation,
    channel_observation,
    observation_session,
    perspective_sampling,
    uv_orientation,
)
from .marker_dds import SIZES, constant_bc7_block, dds_header, split_mips
from .mask_flags import MARKER_PATCHES, TARGET

MAX_RMSE = 20.0
MIN_MARGIN = 6.0
MIN_DYNAMIC_RANGE = 40.0
MIN_CHECKED_MIP = 64
TOLERANCE = 1
SHADING_RANGE = (0.05, 1.5)
DIRECT_TINT_FAMILY = observation_session.DIRECT_TINT_FAMILY

# Layout em frações UV (u0, v0, u1, v1), sem sobreposição.
CORNER_FRACTION = 0.18
CHANNEL_BOX = (0.23, 0.20, 0.77, 0.50)   # grade 3×2, alfa 255
ALPHA_BOX = (0.08, 0.56, 0.92, 0.82)     # grade 6×2, alfa variável
BACKGROUND_RGBA = (0, 0, 0, 255)
# Linhas de alfa próprias (não magenta/ciano): luma extrema preserva a
# separação blend sRGB × linear sob canal monocromático, e o azure
# quebra a invariância R↔G sob alfa invertido.
ALPHA_ROWS = (("yellow", (255, 255, 0)), ("azure", (0, 32, 255)))
ALPHA_PATCHES = tuple(
    (f"{row}_a{alpha}", rgb, alpha)
    for row, rgb in ALPHA_ROWS for alpha in alpha_observation.ALPHAS
)


class UnifiedMarkerError(ValueError):
    """Marcador/observação unificada inválidos."""


def _check(condition, message):
    if not condition:
        raise UnifiedMarkerError(message)


def _regions():
    """(grupo, nome, caixa UV, RGBA) de cada região do marcador."""
    regions = []
    edge = CORNER_FRACTION
    corner_boxes = {
        "tl": (0.0, 0.0, edge, edge),
        "tr": (1 - edge, 0.0, 1.0, edge),
        "br": (1 - edge, 1 - edge, 1.0, 1.0),
        "bl": (0.0, 1 - edge, edge, 1.0),
    }
    for corner in uv_orientation.CORNERS:
        regions.append(("corners", corner, corner_boxes[corner],
                        (*uv_orientation.CORNER_COLORS[corner], 255)))
    u0, v0, u1, v1 = CHANNEL_BOX
    for index, (name, rgb) in enumerate(MARKER_PATCHES):
        col, row = index % 3, index // 3
        box = (u0 + (u1 - u0) * col / 3, v0 + (v1 - v0) * row / 2,
               u0 + (u1 - u0) * (col + 1) / 3,
               v0 + (v1 - v0) * (row + 1) / 2)
        regions.append(("channel", name, box, (*rgb, 255)))
    u0, v0, u1, v1 = ALPHA_BOX
    for index, (name, rgb, alpha) in enumerate(ALPHA_PATCHES):
        # Segunda linha (azure) em alfa decrescente em u: decorrelaciona
        # nível de alfa de posição, para o ajuste espacial/local não
        # absorver o sinal do alfa (ver docstring do módulo).
        col, row = index % 6, index // 6
        if row == 1:
            col = 5 - col
        box = (u0 + (u1 - u0) * col / 6, v0 + (v1 - v0) * row / 2,
               u0 + (u1 - u0) * (col + 1) / 6,
               v0 + (v1 - v0) * (row + 1) / 2)
        regions.append(("alpha", name, box, (*rgb, alpha)))
    return tuple(regions)


REGIONS = _regions()
SAMPLE_POINTS = tuple(
    (group, name, ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2))
    for group, name, box, _rgba in REGIONS
)


def rgba_at_uv(u: float, v: float) -> tuple[int, int, int, int]:
    """RGBA-fonte do marcador no ponto UV (fundo fora das regiões)."""
    _check(0.0 <= u <= 1.0 and 0.0 <= v <= 1.0,
           f"Ponto UV fora do marcador: ({u}, {v})")
    for _group, _name, (u0, v0, u1, v1), rgba in REGIONS:
        if u0 <= u < u1 and v0 <= v < v1:
            return rgba
    return BACKGROUND_RGBA


def synthetic_image(size: int = 1024) -> Image.Image:
    """Imagem RGBA do marcador unificado (arte sintética, slot 4)."""
    _check(size >= 16 and size % 4 == 0,
           "Tamanho deve ser múltiplo de 4 ≥ 16.")
    image = Image.new("RGBA", (size, size), BACKGROUND_RGBA)
    for _group, _name, (u0, v0, u1, v1), rgba in REGIONS:
        image.paste(rgba, (round(u0 * size), round(v0 * size),
                           round(u1 * size), round(v1 * size)))
    return image


def build_unified_dds() -> bytes:
    """DDS BC7 sRGB 1024×1024, 9 mipmaps, mesmo tamanho do Pack v2."""
    payload = bytearray()
    for size in SIZES:
        for by in range(size // 4):
            for bx in range(size // 4):
                rgba = rgba_at_uv((bx * 4 + 2) / size,
                                  (by * 4 + 2) / size)
                payload += constant_bc7_block(rgba)
    return dds_header() + bytes(payload)


def read_back(dds: bytes) -> dict:
    """Decodifica cada mip (Pillow BC7) e amostra os centros RGBA."""
    try:
        mips = split_mips(dds)
    except ValueError as exc:
        raise UnifiedMarkerError(str(exc)) from exc
    with Image.open(io.BytesIO(dds), formats=["DDS"]) as main:
        main.load()
        _check(main.mode == "RGBA" and main.size == (1024, 1024),
               "Leitura DDS independente falhou.")
    levels = []
    for size in SIZES:
        image = Image.frombytes("RGBA", (size, size), mips[size],
                                "bcn", 7, "BC7")
        samples = []
        for group, name, (u, v) in SAMPLE_POINTS:
            expected = rgba_at_uv(u, v)
            got = image.getpixel((min(size - 1, int(u * size)),
                                  min(size - 1, int(v * size))))
            error = max(abs(got[i] - expected[i]) for i in range(4))
            samples.append({"group": group, "patch": name,
                            "expected": list(expected),
                            "got": list(got), "max_error": error})
        levels.append({
            "size": size,
            "checked": size >= MIN_CHECKED_MIP,
            "max_error": max(s["max_error"] for s in samples),
            "samples": samples,
        })
    checked = [level for level in levels if level["checked"]]
    return {
        "target": TARGET,
        "slot": 4,
        "editable_slot_only": True,
        "control_entry_untouched": 674,
        "dds_bytes": len(dds),
        "levels": levels,
        "max_error_checked": max(level["max_error"] for level in checked),
        "tolerance": TOLERANCE,
        "readback_ok": all(level["max_error"] <= TOLERANCE
                           for level in checked),
        "evidence": "D",
        "native_ready": False,
        "note": ("Mips menores que 64 são informativos. Read-back local "
                 "não é integração; o DDS não entra no M&M Pack v2."),
    }


# --- Pipeline de hipóteses ------------------------------------------------

def apply_channel(hypothesis: str, rgb) -> tuple[float, float, float]:
    """RGB do slot 4 sob uma hipótese de canal (sombreamento = 1)."""
    _check(hypothesis in channel_observation.HYPOTHESES,
           f"Hipótese de canal desconhecida: {hypothesis}")
    r, g, b = (float(c) for c in rgb)
    if hypothesis == "slot4_direct_rgb":
        return (r, g, b)
    if hypothesis in ("color_tint_multiply_argb",
                      "color_tint_multiply_abgr"):
        tint = channel_observation._tint_rgb(hypothesis[-4:])
        return tuple(c * t / 255 for c, t in zip(rgb, tint, strict=True))
    if hypothesis == "grayscale_luma":
        luma = 0.299 * r + 0.587 * g + 0.114 * b
        return (luma, luma, luma)
    if hypothesis == "red_mask_tinted":
        tint = channel_observation._tint_rgb("argb")
        return tuple(r / 255 * t for t in tint)
    perm = tuple("rgb".index(ch) for ch in hypothesis.removeprefix("perm_"))
    return tuple(float(rgb[i]) for i in perm)


def _alpha_weights(hypothesis: str, alpha: int) -> tuple[float, float]:
    """(peso do RGB, peso da base); espelha alpha_observation."""
    return alpha_observation._weights(hypothesis, alpha)


def predict(source_rgba, channel_hypothesis, alpha_hypothesis,
            base=(225.0, 228.0, 230.0), shading: float = 0.8):
    """Cor observada prevista de um ponto-fonte sob o pipeline."""
    _check(alpha_hypothesis in alpha_observation.HYPOTHESES,
           f"Hipótese de alfa desconhecida: {alpha_hypothesis}")
    chan = apply_channel(channel_hypothesis, source_rgba[:3])
    alpha = source_rgba[3]
    if alpha_hypothesis == "alpha_blend_linear":
        x = alpha / 255
        unit = [alpha_observation._srgb_encode(
                    x * alpha_observation._srgb_decode(chan[c])
                    + (1 - x) * alpha_observation._srgb_decode(base[c]))
                for c in range(3)]
    else:
        p, q = _alpha_weights(alpha_hypothesis, alpha)
        unit = [p * chan[c] + q * base[c] for c in range(3)]
    return tuple(shading * value for value in unit)


def _source_rgba(transform: str, u: float, v: float):
    """RGBA-fonte que a transformação UV coloca no ponto geométrico."""
    _check(transform in uv_orientation.TRANSFORMS,
           f"Transformação desconhecida: {transform}")
    su, sv = uv_orientation._INVERSE[transform](u, v)
    # Bordas exatas (u=1) caem fora das caixas [u0, u1): recolhe.
    return rgba_at_uv(min(su, 1 - 1e-9), min(sv, 1 - 1e-9))


_COMPLEMENT = {
    "identity": "identity", "rot90_cw": "rot90_ccw",
    "rot180": "rot180", "rot90_ccw": "rot90_cw",
    "flip_left_right": "flip_left_right",
    "flip_top_bottom": "flip_top_bottom",
    "transpose": "transpose", "transverse": "transverse",
}


def placed_centers(transform: str):
    """Centros geométricos das regiões sob a transformação candidata.

    Amostrar nestes pontos lê os centros exatos das regiões se a
    transformação candidata for a verdadeira.
    """
    _check(transform in _COMPLEMENT,
           f"Transformação desconhecida: {transform}")
    place = uv_orientation._INVERSE[_COMPLEMENT[transform]]
    return [place(u, v) for _group, _name, (u, v) in SAMPLE_POINTS]


def simulate_by_transform(transform, channel_hypothesis, alpha_hypothesis,
                          base=(225.0, 228.0, 230.0),
                          shading: float = 0.8):
    """Cores amostradas por transformação candidata, sob uma verdade.

    Para cada candidata, as cores nos centros que ela colocaria —
    calculadas do layout verdadeiro (região que a transformação
    verdadeira pôs em cada ponto geométrico).
    """
    result = {}
    for candidate in uv_orientation.TRANSFORMS:
        observed = {"corners": {}, "channel": {}, "alpha": {}}
        for (group, name, _uv), (u, v) in zip(
                SAMPLE_POINTS, placed_centers(candidate), strict=True):
            observed[group][name] = list(predict(
                _source_rgba(transform, u, v), channel_hypothesis,
                alpha_hypothesis, base, shading))
        result[candidate] = observed
    return result


def _transform_box(box, transform, size):
    """Caixa de pixels da região após a transformação diedral."""
    u0, v0, u1, v1 = box
    place = uv_orientation._INVERSE[_COMPLEMENT[transform]]
    placed = [place(u, v) for u, v in
              [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]]
    xs = [point[0] for point in placed]
    ys = [point[1] for point in placed]
    return (round(min(xs) * size), round(min(ys) * size),
            round(max(xs) * size), round(max(ys) * size))


def render_observed_image(transform, channel_hypothesis, alpha_hypothesis,
                          size: int = 512, base=(225.0, 228.0, 230.0),
                          shading: float = 0.8) -> Image.Image:
    """Imagem RGB sintética do marcador sob uma combinação completa."""
    _check(size >= 64, "Imagem sintética deve ter ≥ 64 px.")
    background = tuple(round(c) for c in predict(
        BACKGROUND_RGBA, channel_hypothesis, alpha_hypothesis,
        base, shading))
    image = Image.new("RGB", (size, size), background)
    for _group, _name, box, rgba in REGIONS:
        color = tuple(round(c) for c in predict(
            rgba, channel_hypothesis, alpha_hypothesis, base, shading))
        image.paste(color, _transform_box(box, transform, size))
    return image


# --- Classificador conjunto ----------------------------------------------

def _validate_observed(observed) -> list[tuple[float, float, float]]:
    _check(isinstance(observed, dict),
           "Observação deve ser objeto com corners/channel/alpha.")
    flat = []
    for group, name, _uv in SAMPLE_POINTS:
        patches = observed.get(group)
        _check(isinstance(patches, dict) and name in patches,
               f"Observação sem {group}.{name}.")
        rgb = patches[name]
        _check(isinstance(rgb, (list, tuple)) and len(rgb) == 3
               and all(isinstance(c, (int, float))
                       and not isinstance(c, bool) and 0 <= c <= 255
                       for c in rgb),
               f"{group}.{name}: esperado [R, G, B] em 0–255.")
        flat.append(tuple(float(c) for c in rgb))
    return flat


def _solve(matrix, vector):
    n = len(vector)
    rows = [list(matrix[i]) + [vector[i]] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(rows[r][col]))
        _check(abs(rows[pivot][col]) > 1e-12, "Sistema singular.")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        divisor = rows[col][col]
        rows[col] = [value / divisor for value in rows[col]]
        for row in range(n):
            if row != col and rows[row][col]:
                factor = rows[row][col]
                rows[row] = [value - factor * pivot_value
                             for value, pivot_value
                             in zip(rows[row], rows[col], strict=True)]
    return [rows[i][n] for i in range(n)]


def _clamp_fit(shading, base):
    shading = min(SHADING_RANGE[1], max(SHADING_RANGE[0], shading))
    base = [min(255.0, max(0.0, value)) for value in base]
    return shading, base


def _fit_linear(samples, observed, alpha_hypothesis):
    """Ajusta sombreamento/base (modelo linear no alfa) por MQ.

    ``samples``: lista de (rgb pós-canal, alfa). Desconhecidos:
    sombreamento s e base sombreada s·base por canal.
    """
    matrix = [[0.0] * 4 for _ in range(4)]
    vector = [0.0] * 4
    weights = [_alpha_weights(alpha_hypothesis, alpha)
               for _chan, alpha in samples]
    for (chan, _alpha), (p, q), obs in zip(samples, weights, observed,
                                           strict=True):
        for c in range(3):
            a = p * chan[c]
            matrix[0][0] += a * a
            matrix[0][1 + c] += a * q
            matrix[1 + c][0] += a * q
            matrix[1 + c][1 + c] += q * q
            vector[0] += a * obs[c]
            vector[1 + c] += q * obs[c]
    for i in range(4):
        matrix[i][i] += 1e-9
    shading, *shaded_base = _solve(matrix, vector)
    base = [value / shading if shading else 0.0 for value in shaded_base]
    shading, base = _clamp_fit(shading, base)
    squared = 0.0
    for (chan, _alpha), (p, q), obs in zip(samples, weights, observed,
                                           strict=True):
        for c in range(3):
            predicted = shading * (p * chan[c] + q * base[c])
            squared += (predicted - obs[c]) ** 2
    rmse = math.sqrt(squared / (3 * len(observed)))
    return rmse, {"shading": round(shading, 4),
                  "fitted_base": [round(value, 1) for value in base]}


def _fit_blend_linear(samples, observed, init_base, init_shading):
    """Ajusta sombreamento/base do blend em luz linear por alternância."""
    base = [float(value) for value in init_base]
    shading = float(init_shading)
    decoded = [[alpha_observation._srgb_decode(chan[c]) for c in range(3)]
               for chan, _alpha in samples]
    fractions = [alpha / 255 for _chan, alpha in samples]
    for _round in range(8):
        numerator = denominator = 0.0
        for index, obs in enumerate(observed):
            x = fractions[index]
            for c in range(3):
                unit = alpha_observation._srgb_encode(
                    x * decoded[index][c]
                    + (1 - x) * alpha_observation._srgb_decode(base[c]))
                numerator += unit * obs[c]
                denominator += unit * unit
        if denominator:
            shading = numerator / denominator
        shading, base = _clamp_fit(shading, base)
        for c in range(3):
            def error(candidate, c=c, shading=shading):
                total = 0.0
                decoded_base = alpha_observation._srgb_decode(candidate)
                for index, obs in enumerate(observed):
                    x = fractions[index]
                    predicted = shading * alpha_observation._srgb_encode(
                        x * decoded[index][c] + (1 - x) * decoded_base)
                    total += (predicted - obs[c]) ** 2
                return total

            # Newton numérico com passo limitado (erro separável/canal).
            for _step in range(4):
                current = base[c]
                step_h = 1.0
                f0 = error(current)
                plus = min(255.0, current + step_h)
                minus = max(0.0, current - step_h)
                f_plus = error(plus)
                f_minus = error(minus)
                gradient = (f_plus - f_minus) / max(plus - minus, 1e-9)
                curvature = (f_plus - 2 * f0 + f_minus) / step_h ** 2
                if curvature <= 1e-9:
                    break
                move = -gradient / curvature
                move = min(32.0, max(-32.0, move))
                base[c] = min(255.0, max(0.0, current + move))
                if abs(move) < 0.01:
                    break
    squared = 0.0
    for index, obs in enumerate(observed):
        x = fractions[index]
        for c in range(3):
            predicted = shading * alpha_observation._srgb_encode(
                x * decoded[index][c]
                + (1 - x) * alpha_observation._srgb_decode(base[c]))
            squared += (predicted - obs[c]) ** 2
    rmse = math.sqrt(squared / (3 * len(observed)))
    return rmse, {"shading": round(shading, 4),
                  "fitted_base": [round(value, 1) for value in base]}


def classify_by_transform(observed_by_transform) -> dict:
    """Classifica a combinação (transformação, canal, alfa) ou recusa.

    ``observed_by_transform``: cores amostradas nos centros colocados
    por cada transformação candidata (ver ``placed_centers`` e
    ``simulate_by_transform``). Devolve também a resolução por
    dimensão: margem contra a melhor combinação que difere naquela
    dimensão (≥ ``MIN_MARGIN`` resolve).
    """
    _check(isinstance(observed_by_transform, dict)
           and set(observed_by_transform)
           == set(uv_orientation.TRANSFORMS),
           "Observação deve trazer as 8 transformações candidatas.")
    flats = {transform: _validate_observed(observed_by_transform[transform])
             for transform in uv_orientation.TRANSFORMS}
    scores = []
    for transform in uv_orientation.TRANSFORMS:
        flat = flats[transform]
        # Nos centros colocados pela candidata, a previsão é a cor da
        # própria região; a candidata errada amostra outro lugar.
        sources = [rgba for _group, _name, _box, rgba in REGIONS]
        for channel_hypothesis in channel_observation.HYPOTHESES:
            samples = [(apply_channel(channel_hypothesis, rgba[:3]),
                        rgba[3]) for rgba in sources]
            srgb_fit = None
            srgb_rmse = None
            for alpha_hypothesis in alpha_observation.HYPOTHESES:
                if alpha_hypothesis == "alpha_blend_linear":
                    if srgb_fit is None:
                        srgb_rmse, srgb_fit = _fit_linear(
                            samples, flat, "alpha_blend_srgb")
                    rmse, fit = _fit_blend_linear(
                        samples, flat,
                        [min(254.0, max(1.0, value))
                         for value in srgb_fit["fitted_base"]],
                        srgb_fit["shading"])
                    if rmse > 2.0 and srgb_rmse < 25.0:
                        # Init na borda pode prender o Newton; tenta
                        # base neutra nas combinações plausíveis.
                        retry_rmse, retry_fit = _fit_blend_linear(
                            samples, flat, [160.0, 160.0, 160.0],
                            srgb_fit["shading"])
                        if retry_rmse < rmse:
                            rmse, fit = retry_rmse, retry_fit
                else:
                    rmse, fit = _fit_linear(samples, flat, alpha_hypothesis)
                    if alpha_hypothesis == "alpha_blend_srgb":
                        srgb_fit, srgb_rmse = fit, rmse
                scores.append({
                    "transform": transform,
                    "channel": channel_hypothesis,
                    "alpha": alpha_hypothesis,
                    "rmse": round(rmse, 3),
                    "fit": fit,
                })
    scores.sort(key=lambda s: (s["rmse"], s["transform"], s["channel"],
                               s["alpha"]))
    best, second = scores[0], scores[1]
    margin = round(second["rmse"] - best["rmse"], 3)
    candidates = [score for score in scores
                  if score["rmse"] - best["rmse"] < MIN_MARGIN]
    dynamic_range = (max(c for flat in flats.values() for rgb in flat
                         for c in rgb)
                     - min(c for flat in flats.values() for rgb in flat
                           for c in rgb))
    if best["rmse"] > MAX_RMSE or dynamic_range < MIN_DYNAMIC_RANGE:
        verdict = "incompatible"
    elif margin < MIN_MARGIN:
        verdict = "ambiguous"
    else:
        verdict = "classified"
    dimensions = {}
    for dimension in ("transform", "channel", "alpha"):
        rival = next(score for score in scores
                     if score[dimension] != best[dimension])
        dimension_margin = round(rival["rmse"] - best["rmse"], 3)
        dimensions[dimension] = {
            "value": best[dimension] if verdict != "incompatible" else None,
            "margin": dimension_margin,
            "resolved": (verdict != "incompatible"
                         and dimension_margin >= MIN_MARGIN),
            "nearest_rival": rival[dimension],
        }
    family_only = (
        verdict == "ambiguous"
        and all(score["transform"] == best["transform"]
                and score["alpha"] == best["alpha"]
                and score["channel"] in DIRECT_TINT_FAMILY
                for score in candidates)
        and best["channel"] in DIRECT_TINT_FAMILY
    )
    return {
        "target": TARGET,
        "slot": 4,
        "control_entry_untouched": 674,
        "verdict": verdict,
        "combination": ({key: best[key]
                         for key in ("transform", "channel", "alpha")}
                        if verdict == "classified" else None),
        "best": {key: best[key]
                 for key in ("transform", "channel", "alpha", "rmse")},
        "candidates": [{key: score[key]
                        for key in ("transform", "channel", "alpha",
                                    "rmse")}
                       for score in candidates]
        if verdict == "ambiguous" else [],
        "margin": margin,
        "dimensions": dimensions,
        "channel_family_ambiguity": family_only,
        "dynamic_range": round(dynamic_range, 3),
        "fit": best["fit"],
        "combinations_scored": len(scores),
        "evidence": "D",
        "native_ready": False,
        "note": ("Hipóteses seguem E: classificar não eleva evidência "
                 "sem a fonte registrada da observação. Pipeline "
                 "assumido: canal → alfa sobre a base → sombreamento."),
    }


def separability(transforms=uv_orientation.TRANSFORMS,
                 channels=("slot4_direct_rgb", "grayscale_luma",
                           "red_mask_tinted", "perm_grb"),
                 alphas=("alpha_ignored", "alpha_blend_srgb",
                         "alpha_blend_linear", "alpha_inverted_blend"),
                 base=(225.0, 228.0, 230.0), shading: float = 0.8) -> dict:
    """Arnês sintético: verdade × veredito conjunto, por combinação."""
    rows = {}
    for transform, channel, alpha in itertools.product(
            transforms, channels, alphas):
        verdict = classify_by_transform(simulate_by_transform(
            transform, channel, alpha, base, shading))
        key = f"{transform}|{channel}|{alpha}"
        rows[key] = {
            "verdict": verdict["verdict"],
            "best": verdict["best"],
            "margin": verdict["margin"],
            "dimensions_resolved": {
                name: info["resolved"]
                for name, info in verdict["dimensions"].items()
            },
            "channel_family_ambiguity":
                verdict["channel_family_ambiguity"],
        }
    return rows


# --- Foto e sessão --------------------------------------------------------

def sample_unified(image, quad, transform: str):
    """Amostra os 22 centros colocados pela candidata, numa foto."""
    sampled = perspective_sampling.sample_uv_points(
        image, quad, placed_centers(transform))
    observed = {"corners": {}, "channel": {}, "alpha": {}}
    for (group, name, _uv), rgb in zip(SAMPLE_POINTS, sampled,
                                       strict=True):
        observed[group][name] = list(rgb)
    return observed


def classify_photo(image, quad) -> dict:
    """Amostragem em perspectiva (8 candidatas) + classificação."""
    observed = {transform: sample_unified(image, quad, transform)
                for transform in uv_orientation.TRANSFORMS}
    verdict = classify_by_transform(observed)
    verdict["method"] = "perspective_unified"
    return verdict


def evaluate_photo(image, quad, provenance) -> dict:
    """Sessão de uma foto só, com proveniência obrigatória.

    ``ready_for_review`` exige transformação e alfa resolvidos e canal
    resolvido ou ambíguo só dentro da família direta/tint.
    """
    problems = observation_session.validate_provenance(provenance)
    verdict = classify_photo(image, quad)
    if problems:
        session_verdict = "blocked_provenance"
    elif verdict["verdict"] == "incompatible":
        session_verdict = "incompatible"
    elif (verdict["dimensions"]["transform"]["resolved"]
          and verdict["dimensions"]["alpha"]["resolved"]
          and (verdict["dimensions"]["channel"]["resolved"]
               or verdict["channel_family_ambiguity"])):
        session_verdict = "ready_for_review"
    else:
        session_verdict = "inconclusive"
    return {
        "target": TARGET,
        "verdict": session_verdict,
        "provenance_problems": problems,
        "classification": verdict,
        "sampling": {"method": "perspective_median",
                     "quad": [list(point) for point in quad]},
        "evidence": "D",
        "native_ready": False,
        "note": ("Nenhum veredito eleva evidência sem fonte registrada "
                 "e revisão humana."),
    }


def synthetic_session() -> dict:
    """Auto-teste: foto sintética em perspectiva, identidade/direto/blend."""
    image = render_observed_image(
        "identity", "slot4_direct_rgb", "alpha_blend_srgb", size=512)
    quad = perspective_sampling.QUADS["perspective_trapezoid"]
    photo = perspective_sampling._degrade(
        perspective_sampling._warp(image, quad), exposure=0.85, noise=3.0)
    provenance = {
        "source_kind": "synthetic_local",
        "variant": "white",
        "entry": 1019,
        "control_untouched": True,
        "synthetic_art": True,
        "recorded_by": "unified_marker.synthetic_session",
        "recorded_at": "local",
    }
    return evaluate_photo(photo, quad, provenance)


def to_markdown() -> str:
    audit = read_back(build_unified_dds())
    rows = separability()
    total = len(rows)
    family = sum(1 for row in rows.values()
                 if row["channel_family_ambiguity"])
    classified = sum(1 for row in rows.values()
                     if row["verdict"] == "classified")
    transform_resolved = sum(
        1 for row in rows.values()
        if row["dimensions_resolved"]["transform"])
    alpha_resolved = sum(
        1 for row in rows.values() if row["dimensions_resolved"]["alpha"])
    session = synthetic_session()
    classification = session["classification"]
    lines = [
        "# Marcador unificado do slot 4 (orientação + canais + alfa)", "",
        ("Evidência D (ferramenta local, arte sintética). Uma única "
         "textura e uma única foto passam a responder às três perguntas "
         "— orientação UV, hipótese de canal e semântica do alfa — com "
         "as interações modeladas (alfa invertido apaga patches "
         "opacos; permutação de canais recolore os patches de alfa; "
         "UV rodada permuta as grades). Hipóteses seguem E; "
         "`native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, "
         "entrada 1019, controle 674 intacto."), "",
        (f"- Layout sem sobreposição: cantos de orientação "
         f"({CORNER_FRACTION:.0%} do lado, alfa 255), grade 3×2 de "
         f"canais em {CHANNEL_BOX} (alfa 255) e grade 6×2 de alfa em "
         f"{ALPHA_BOX} (linha azure em alfa decrescente em u, para o "
         "ajuste espacial/local não absorver o sinal do alfa: margem "
         "4,62 → 7,94 sob gamma 0,5 + sombra local 0,7); DDS BC7 "
         "sRGB 1024×1024, 9 mipmaps "
         f"({audit['dds_bytes']} bytes), read-back dos 22 centros "
         f"(mips ≥ 64) com erro máximo {audit['max_error_checked']} "
         f"(tolerância {TOLERANCE}). Não entra no M&M Pack v2."),
        ("- Classificador conjunto sobre 560 combinações "
         "(8 transformações × 10 canais × 7 alfas), pipeline assumido "
         "canal → alfa sobre a base → sombreamento, com sombreamento "
         "e cor de base ajustados por mínimos quadrados em cada "
         "combinação. Recusas: `incompatible` (melhor RMSE > 20 ou "
         "faixa dinâmica < 40) e `ambiguous` (margem < 6 RMSE), com "
         "resolução por dimensão registrada à parte."),
        "",
        "## Separabilidade sintética (subconjunto representativo)",
        "",
        (f"Arnês de {total} combinações (8 transformações × canais "
         "direto/cinza/máscara R/perm_grb × alfas ignorado/blend sRGB/"
         "blend linear/invertido, base 225/228/230, sombreamento 0,8): "
         f"{classified} classificadas por inteiro, {family} ambíguas "
         "só dentro da família direta/tint (transformação e alfa "
         f"decididos), transformação resolvida em "
         f"{transform_resolved}/{total} e alfa resolvido em "
         f"{alpha_resolved}/{total}."),
        "",
        "## Auto-teste sintético (foto em perspectiva)",
        "",
        (f"- Sessão: `{session['verdict']}`; melhor combinação "
         f"`{classification['best']['transform']}` + "
         f"`{classification['best']['channel']}` + "
         f"`{classification['best']['alpha']}` "
         f"(RMSE {classification['best']['rmse']}, margem "
         f"{classification['margin']}, ambiguidade de família: "
         f"{str(classification['channel_family_ambiguity']).lower()})."),
        "",
        ("Uma observação autorizada futura precisa de uma troca de "
         "textura e uma foto com quadrilátero geométrico, em vez de "
         "três marcadores — e nenhuma dimensão é assumida para "
         "classificar as outras. Até lá, hipóteses seguem E e a "
         "integração nativa ainda não implementada."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true",
                        help="imprime docs/UNIFIED_MARKER.md")
    args = parser.parse_args()
    if args.markdown:
        print(to_markdown(), end="")
    else:
        session = synthetic_session()
        print(json.dumps(session, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
