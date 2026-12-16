"""Leitura local dos níveis BC7 do M&M Pack v1 autenticado."""

import io
import math
from functools import lru_cache
from threading import Lock

from fastapi import APIRouter, HTTPException, Response
from PIL import Image, ImageChops, ImageMath, ImageStat

from scripts.audit_shirt import mip_blocks

from .mm_pack import BOX, DDS, SIZES, digest
from .rage import verified_probe
from .runtime import validated
from .settings import workspace

router = APIRouter(prefix="/api/quality")
_lock = Lock()
# Arte sintética de referência antes do encoder, independente do relatório no HD.
REFERENCE = "fd9d7b07e44f6a82e8937ff36b8dd49f1c9769d0880a2cd356511a455bde66f4"


def decode_level(blocks, size):
    return Image.frombytes("RGBA", (size, size), bytes(blocks[size]), "bcn", 7, "BC7")


def grayscale_ssim(a, b, background):
    """Índice global na luma de 8 bits, com variâncias populacionais."""
    base = Image.new("RGBA", a.size, (background,) * 3 + (255,))
    left = Image.alpha_composite(base, a).convert("L")
    right = Image.alpha_composite(base, b).convert("L")
    first, second = ImageStat.Stat(left), ImageStat.Stat(right)
    x, y = first.mean[0], second.mean[0]
    total = first.var[0] + second.var[0]
    mse = ImageStat.Stat(ImageChops.difference(left, right)).rms[0] ** 2
    twice_covariance = total - mse + (x - y) ** 2
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return round(
        ((2 * x * y + c1) / (x * x + y * y + c1))
        * ((twice_covariance + c2) / (total + c2)),
        8,
    )


def linear_planes(image):
    """RGB sRGB para luz linear e depois pré-multiplicação. Alfa sem gama."""
    lut = [
        v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        for v in (i / 255 for i in range(256))
    ]
    alpha = image.getchannel("A").point([v / 255 for v in range(256)], mode="F")
    return [
        ImageMath.lambda_eval(
            lambda v: v["x"] * v["a"],
            x=image.getchannel(k).point(lut, mode="F"),
            a=alpha,
        )
        for k in "RGB"
    ]


def linear_error(reference, image):
    errors = []
    for plane, actual in zip(reference, linear_planes(image), strict=True):
        expected = plane.resize(image.size, Image.Resampling.LANCZOS)
        err = ImageMath.lambda_eval(
            lambda v: abs(v["x"] - v["y"]), x=expected, y=actual
        )
        errors.append(
            round(err.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0)), 7)
        )
    return errors


def difference(a, b):
    if a.size != b.size or a.mode != "RGBA" or b.mode != "RGBA":
        raise ValueError("Esperados dois planos RGBA de mesmo tamanho.")
    delta = ImageChops.difference(a, b)
    stats = ImageStat.Stat(delta)
    mse = sum(stats.sum2[:3]) / (3 * a.width * a.height)
    # A comparação pré-multiplicada evita que RGB invisível domine o resultado.
    visible = ImageChops.difference(a.convert("RGBa"), b.convert("RGBa"))
    return {
        "mae_rgba": [round(v, 6) for v in stats.mean],
        "max_rgba": [high for _, high in stats.extrema],
        "mae_premult_rgb": [round(v, 6) for v in ImageStat.Stat(visible).mean[:3]],
        "psnr_rgb_db": round(10 * math.log10(255**2 / mse), 3) if mse else None,
        "alpha_changed": a.width * a.height - delta.getchannel("A").histogram()[0],
        "ssim_global_black": grayscale_ssim(a, b, 0),
        "ssim_global_white": grayscale_ssim(a, b, 255),
    }


@lru_cache(maxsize=1)
def analyze(dds: bytes, png: bytes | None):
    blocks = mip_blocks(dds)
    if png is not None:
        with Image.open(io.BytesIO(png), formats=["PNG"]) as im:
            if im.size != (1024, 1024):
                raise ValueError("Resolução de referência divergente.")
            reference = im.convert("RGBA")
    else:
        reference = decode_level(blocks, SIZES[0])
    planes = linear_planes(reference)
    levels = []
    for i, size in enumerate(SIZES):
        image = decode_level(blocks, size)
        alpha = image.getchannel("A")
        hist = alpha.histogram()
        record = {
            "level": i,
            "size": size,
            "sha256": digest(blocks[size]),
            "coverage_128": round(sum(hist[128:]) / size**2, 6),
            "alpha_mean": round(ImageStat.Stat(alpha).mean[0], 4),
            "partial_pixels": size**2 - hist[0] - hist[255],
            "alpha_bounds": alpha.getbbox(),
        }
        if i or png is not None:
            expected = reference.resize(image.size, Image.Resampling.LANCZOS)
            record["difference"] = difference(expected, image)
            record["difference"]["mae_linear_premult_rgb"] = linear_error(planes, image)
            if not i:
                delta = ImageChops.difference(expected, image)
                delta.paste((0, 0, 0, 0), BOX)
                record["outside_changed"] = bool(delta.getbbox(alpha_only=False))
        levels.append(record)
    return {
        "dds_sha256": digest(dds),
        "reference": "PNG" if png is not None else "Mip 0",
        "filter": "Pillow Lanczos RGBA",
        "levels": levels,
    }


def reference_png():
    try:
        report, _ = verified_probe(True)
        if report:
            path = report.parent / "test.png"
            if path.resolve() == path and path.stat().st_size <= 4 * 1024**2:
                png = path.read_bytes()
                if digest(png) == REFERENCE:
                    return png
    except (OSError, ValueError, HTTPException):
        pass
    return None


@router.get("/original")
def original():
    report, _ = verified_probe(True)
    if report:
        path = report.parent / "base" / "1019.png"
        if path.resolve() == path and path.stat().st_size <= 8 * 1024**2:
            data = path.read_bytes()
            if (
                digest(data)
                == "c380f54c26c10b3b28496b510675c5fc74d4f09ab3c13d187dd1e615abad0cc6"
            ):
                return Response(data, media_type="image/png")
    raise HTTPException(404, "Base 1019 auditada indisponível.")


@router.get("")
def report():
    with _lock:
        return analyze(validated(workspace())[2][DDS], reference_png())


@router.get("/mip/{level}")
def preview(level: int):
    if level not in range(len(SIZES)):
        raise HTTPException(404, "Nível inexistente.")
    with _lock:
        image = decode_level(mip_blocks(validated(workspace())[2][DDS]), SIZES[level])
        out = io.BytesIO()
        image.save(out, "PNG")
    return Response(out.getvalue(), media_type="image/png")


@router.get("/pack")
def download():
    with _lock:
        raw, _, _ = validated(workspace())
    return Response(
        raw,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="MM-TEST-001-v1.zip"'},
    )
