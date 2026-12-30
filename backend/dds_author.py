"""Author standalone BC7 DDS on CPU and check them with an independent reader."""

import io
import struct
from array import array
from importlib.metadata import version

from PIL import Image, ImageChops, ImageStat

from scripts.audit_shirt import mip_blocks

from .mm_pack import BOX, SIZES, check, digest
from .quality import decode_level, difference, linear_error, linear_planes

DDS_BYTES = 1_398_244
CANVAS = (1024, 1024)
ENCODER_VERSION = "1.0.1"
PROFILE = "alpha_fast"
# BOX (média de área) é o padrão desde 17/12/2026: na carta sintética de
# backend/mip_legibility.py preserva traço de 16 px em 64x64 (demais: 32 px)
# e a massa de alfa com deriva máxima ~17x menor que bilinear/bicubic/
# lanczos. Bilinear segue selecionável; ver docs/MIP_LEGIBILITY.md.
DEFAULT_FILTER = "box"
TAIL_PROFILES = ("alpha_veryfast", "alpha_basic", "alpha_slow")
FILTERS = {
    "box": Image.Resampling.BOX,
    "bilinear": Image.Resampling.BILINEAR,
    "bicubic": Image.Resampling.BICUBIC,
    "lanczos": Image.Resampling.LANCZOS,
}


def encoder():
    try:
        import ispc_texcomp

        if version("ispc_texcomp") == ENCODER_VERSION:
            return ispc_texcomp
    except ImportError:
        pass
    raise RuntimeError(
        "Codificador BC7 indisponível. Instale requirements-dds.txt no ambiente do Studio."
    )


def png_bytes(image):
    fp = io.BytesIO()
    image.save(fp, "PNG")
    return fp.getvalue()


def read_png(raw, size=None):
    check(0 < len(raw) <= 5 * 1024**2, "PNG fora do limite de 5 MiB.")
    check(
        len(raw) >= 33 and raw[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR",
        "Cabeçalho PNG inválido.",
    )
    width, height = struct.unpack_from(">II", raw, 16)
    check(0 < width <= 1024 and 0 < height <= 1024, "Dimensões do PNG incompatíveis.")
    with Image.open(io.BytesIO(raw), formats=["PNG"]) as source:
        gamma = source.info.get("gamma")
        primaries = source.info.get("chromaticity")
        srgb_primaries = (0.3127, 0.329, 0.64, 0.33, 0.3, 0.6, 0.15, 0.06)
        check(
            not source.info.get("icc_profile")
            and (gamma is None or abs(gamma - 0.45455) <= 0.0001)
            and (
                primaries is None
                or all(
                    abs(a - b) <= 0.0001
                    for a, b in zip(primaries, srgb_primaries, strict=True)
                )
            ),
            "O PNG deve estar em sRGB. Converta o perfil antes da exportação.",
        )
        check(
            0 < source.width <= 1024
            and 0 < source.height <= 1024
            and (size is None or source.size == size)
            and not getattr(source, "is_animated", False),
            "Dimensões ou quadros do PNG incompatíveis.",
        )
        image = source.convert("RGBA")
        return Image.frombytes("RGBA", image.size, image.tobytes())


def composition_bounds(base, result, area):
    check(base.size == result.size == CANVAS, "Formato esperado: 1024 × 1024.")
    x0, y0, x1, y1 = area
    check(
        BOX[0] <= x0 < x1 <= BOX[2] and BOX[1] <= y0 < y1 <= BOX[3],
        "Recorte fora da região 1019.",
    )
    change = ImageChops.difference(base, result).getbbox(alpha_only=False)
    check(
        change
        and x0 <= change[0] < change[2] <= x1
        and y0 <= change[1] < change[3] <= y1,
        "A composição está vazia ou mudou pixels fora da área permitida.",
    )
    return change


def srgb(linear):
    v = max(0.0, min(1.0, linear))
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def reduced(planes, size, resample):
    channels = []
    for plane in planes:
        values = array("f")
        values.frombytes(plane.resize((size, size), resample).tobytes())
        channels.append(values)
    out = bytearray(size * size * 4)
    for i, (r, g, b, a) in enumerate(zip(*channels, strict=True)):
        if a <= 0 or (alpha := min(255, round(a * 255))) == 0:
            continue
        pos = i * 4
        out[pos : pos + 4] = bytes(
            (
                round(255 * srgb(r / a)),
                round(255 * srgb(g / a)),
                round(255 * srgb(b / a)),
                alpha,
            )
        )
    return Image.frombytes("RGBA", (size, size), bytes(out))


def mip_images(image, filter_name):
    check(image.size == CANVAS and image.mode == "RGBA", "Composição RGBA inválida.")
    check(filter_name in FILTERS, "Filtro de mipmaps desconhecido.")
    alpha = image.getchannel("A").point([v / 255 for v in range(256)], mode="F")
    planes = [*linear_planes(image), alpha]
    yield image
    for size in SIZES[1:]:
        yield reduced(planes, size, FILTERS[filter_name])


def dds_header():
    # DDSD_CAPS | HEIGHT | WIDTH | PIXELFORMAT | MIPMAPCOUNT | LINEARSIZE.
    legacy = [124, 0xA1007, 1024, 1024, 1024**2, 0, 9] + [0] * 11
    pixel_format = struct.pack("<II4s5I", 32, 4, b"DX10", 0, 0, 0, 0, 0)
    caps = [0x401008, 0, 0, 0, 0]
    dx10 = [99, 3, 0, 1, 1]  # sRGB, textura 2D, uma superfície, alfa direto.
    return (
        b"DDS "
        + struct.pack("<18I", *legacy)
        + pixel_format
        + struct.pack("<10I", *caps, *dx10)
    )


def composite_error(reference, blocks, size):
    decoded = decode_level({size: blocks}, size)
    alpha = ImageChops.difference(reference.getchannel("A"), decoded.getchannel("A"))
    loss = ImageStat.Stat(alpha).sum2[0]
    for value in (0, 255):
        background = Image.new("RGBA", reference.size, (value, value, value, 255))
        a = Image.alpha_composite(background, reference).convert("RGB")
        b = Image.alpha_composite(background, decoded).convert("RGB")
        loss += sum(ImageStat.Stat(ImageChops.difference(a, b)).sum2)
    return loss


def author(levels, profile=PROFILE, *, refine_tail=False):
    codec = encoder()
    settings = codec.BC7EncSettings.from_profile(profile)
    alternatives = (
        [codec.BC7EncSettings.from_profile(name) for name in TAIL_PROFILES]
        if refine_tail
        else []
    )
    parts = [dds_header()]
    for level, n in zip(levels, SIZES, strict=True):
        check(level.mode == "RGBA" and level.size == (n, n), "Nível RGBA inválido.")
        surface = codec.RGBASurface(level.tobytes(), n, n, n * 4)
        blocks = codec.compress_blocks_bc7(surface, settings)
        if n <= 64 and alternatives:
            candidates = [blocks] + [
                codec.compress_blocks_bc7(surface, alternative)
                for alternative in alternatives
            ]
            blocks = min(candidates, key=lambda data: composite_error(level, data, n))
        check(len(blocks) == n**2, "Tamanho BC7 inesperado.")
        parts.append(blocks)
    return b"".join(parts)


def validate_dds(raw):
    check(
        len(raw) == DDS_BYTES and raw[:148] == dds_header(),
        "Cabeçalho ou tamanho DDS inválido.",
    )
    blocks = mip_blocks(raw)
    # BC7 escolhe um modo pelo primeiro bit 1. Um primeiro byte nulo é reservado.
    check(
        all(
            all(plane[i] for i in range(0, len(plane), 16)) for plane in blocks.values()
        ),
        "Bloco BC7 com modo inválido.",
    )
    with Image.open(io.BytesIO(raw), formats=["DDS"]) as main:
        main.load()
        check(
            main.mode == "RGBA" and main.size == CANVAS, "Leitura independente falhou."
        )
        check(main.tobytes() == decode_level(blocks, 1024).tobytes(), "Mip 0 ilegível.")
    return blocks


def audit(raw, levels):
    blocks = validate_dds(raw)
    report = []
    for i, (n, reference) in enumerate(zip(SIZES, levels, strict=True)):
        decoded = decode_level(blocks, n)
        a, b = reference.getchannel("A"), decoded.getchannel("A")
        if i == 0:
            hist = a.histogram()
            low, high = b.getextrema()
            check(
                (sum(hist[:16]) < 1024 or low < 240)
                and (sum(hist[32:]) < 1024 or high >= 16),
                "O DDS perdeu a transparência ou a cobertura no Mip 0.",
            )
        metrics = difference(reference, decoded)
        metrics["mae_linear_premult_rgb"] = linear_error(
            linear_planes(reference), decoded
        )
        report.append(
            {
                "level": i,
                "width": n,
                "height": n,
                "byte_length": len(blocks[n]),
                "sha256": digest(blocks[n]),
                "alpha_coverage_input": sum(a.histogram()[128:]) / n**2,
                "alpha_coverage_output": sum(b.histogram()[128:]) / n**2,
                "alpha_bounds_input": a.getbbox(),
                "alpha_bounds_output": b.getbbox(),
                "difference": metrics,
            }
        )
    return report
