"""M&M Pack v2 for validated standalone DDS. This router never opens game files."""

import argparse
import base64
import binascii
import io
import json
import re
import zipfile
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Annotated, Literal

import PIL
from fastapi import APIRouter, HTTPException, Response
from pydantic import Field, StringConstraints

from . import dds_author as dds
from .mm_pack import BOX, HASH, SIZES, Strict, canonical, check, digest
from .settings import atomic, space, workspace

router = APIRouter(prefix="/api/production")
MAX_PACKAGE = 18 * 1024**2
MAX_PNG = 5 * 1024**2
Png = Annotated[str, StringConstraints(max_length=7 * 1024**2)]
SHA = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
Filter = Literal["box", "bilinear", "bicubic", "lanczos"]
ASSETS = {"base.png", "art.png", "composition.png", "stamp.dds", "quality.json"}
LIMITS = dict.fromkeys(ASSETS | {"manifest.json"}, MAX_PNG)
LIMITS.update(
    {"stamp.dds": dds.DDS_BYTES, "quality.json": 32768, "manifest.json": 8192}
)
BUSY = Lock()
# Pixels do PNG 1019 auditado em quality.original, com RGBA completo e alfa.
BASE_1019_PIXELS = "9d833f340c5dd0fea1d010c708e9c71765714c37a413ec8abec4064975e25333"


class Manifest(Strict):
    schema_version: Literal[2] = 2
    purpose: Literal["local-development"] = "local-development"
    evidence: Literal["D"] = "D"
    platform: Literal["PC"] = "PC"
    reference_profile: Literal["PPSA38500-01.002.002"] = "PPSA38500-01.002.002"
    reference_item: Literal["4215264C"] = "4215264C"
    reference_texture: Literal["9AD9A9CD2697B2E7"] = HASH
    reference_entry: Literal[1019] = 1019
    reference_record: Literal["780E8D12"] = "780E8D12"
    reference_tint: Literal["FFDCE3E5"] = "FFDCE3E5"
    reference_mask_flags: Literal["F2"] = "F2"
    reference_layer_uv: Literal[1] = 1
    control_entry: Literal[674] = 674
    mesh_uv: None = None
    shader: None = None
    ps5_validated: Literal[False] = False
    reproduction_input: Literal["composition.png"] = "composition.png"
    artwork: Literal["editor-layer", "source-image", "synthetic-fixture"]
    base_provenance: Literal["local-unverified", "authenticated-1019"]
    allowed_box: tuple[int, int, int, int]
    changed_box: tuple[int, int, int, int]
    mip_filter: Filter
    encoder: Literal["ispc-texcomp==1.0.1"] = "ispc-texcomp==1.0.1"
    profile: Literal["alpha_fast"] = dds.PROFILE
    tail_strategy: Literal["composite-error-64"] = "composite-error-64"
    pillow: Annotated[str, StringConstraints(pattern=r"^\d+\.\d+\.\d+$")]
    files: dict[str, SHA] = Field(min_length=5, max_length=5)


class Request(Strict):
    original: Png
    modified: Png
    art: Png
    artwork: Literal["editor-layer", "source-image", "synthetic-fixture"]
    area: list[int] = Field(min_length=4, max_length=4)
    mip_filter: Filter = dds.DEFAULT_FILTER


def decode_url(value):
    prefix = "data:image/png;base64,"
    check(value.startswith(prefix), "Esperado PNG.")
    try:
        return base64.b64decode(value[len(prefix) :], validate=True)
    except binascii.Error as exc:
        raise ValueError("PNG base64 inválido.") from exc


def zip_bytes(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as z:
        for path, body in sorted(files.items()):
            info = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            z.writestr(info, body)
    return output.getvalue()


def checked_inputs(files, area):
    base = dds.read_png(files["base.png"], dds.CANVAS)
    result = dds.read_png(files["composition.png"], dds.CANVAS)
    dds.read_png(files["art.png"])
    provenance = (
        "authenticated-1019"
        if digest(base.tobytes()) == BASE_1019_PIXELS
        else "local-unverified"
    )
    return result, dds.composition_bounds(base, result, area), provenance


@lru_cache(maxsize=1)
def build(
    base, composition, artwork_png, area, filter_name, artwork="synthetic-fixture"
):
    files = {
        "base.png": dds.png_bytes(dds.read_png(base, dds.CANVAS)),
        "composition.png": dds.png_bytes(dds.read_png(composition, dds.CANVAS)),
        "art.png": dds.png_bytes(dds.read_png(artwork_png)),
    }
    result, change, provenance = checked_inputs(files, area)
    levels = list(dds.mip_images(result, filter_name))
    files["stamp.dds"] = dds.author(levels, refine_tail=True)
    files["quality.json"] = canonical(dds.audit(files["stamp.dds"], levels))
    manifest = Manifest(
        artwork=artwork,
        base_provenance=provenance,
        allowed_box=area,
        changed_box=change,
        mip_filter=filter_name,
        pillow=PIL.__version__,
        files={path: digest(body) for path, body in files.items()},
    )
    files["manifest.json"] = canonical(manifest.model_dump())
    raw = zip_bytes(files)
    check(len(raw) <= MAX_PACKAGE, "Pacote local excede 18 MiB.")
    return raw, manifest


@lru_cache(maxsize=1)
def validate(raw):
    check(0 < len(raw) <= MAX_PACKAGE, "Tamanho do pacote inválido.")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            entries = z.infolist()
            check(
                len(entries) == len(LIMITS) and set(z.namelist()) == LIMITS.keys(),
                "Entrada ausente, duplicada ou com caminho inválido.",
            )
            check(
                all(
                    i.compress_type == zipfile.ZIP_STORED
                    and i.flag_bits == 0
                    and i.external_attr == 0o100600 << 16
                    and 0 < i.file_size == i.compress_size <= LIMITS[i.filename]
                    for i in entries
                ),
                "Formato ou tamanho de entrada ZIP inválido.",
            )
            files = {k: z.read(k) for k in LIMITS}
    except (zipfile.BadZipFile, RuntimeError, EOFError, NotImplementedError) as exc:
        raise ValueError("ZIP corrompido.") from exc
    m = Manifest.model_validate_json(files["manifest.json"])
    check(raw == zip_bytes(files), "Estrutura ZIP não canônica.")
    check(
        files["manifest.json"] == canonical(m.model_dump()),
        "Manifesto incompleto ou não canônico.",
    )
    check(
        set(m.files) == ASSETS
        and all(digest(files[path]) == key for path, key in m.files.items()),
        "Hashes do pacote divergentes.",
    )
    composition, change, provenance = checked_inputs(files, m.allowed_box)
    check(change == m.changed_box, "Área de alteração divergente.")
    check(
        provenance == m.base_provenance,
        "A procedência declarada da base diverge dos pixels.",
    )
    levels = list(dds.mip_images(composition, m.mip_filter))
    derived = dds.audit(files["stamp.dds"], levels)
    check(canonical(derived) == files["quality.json"], "Auditoria do DDS divergente.")
    return m, files


def folder():
    root = workspace() / "production"
    if root.resolve() != root:
        raise HTTPException(400, "Caminho de exportação inválido.")
    return root


@router.get("/capability")
def capability():
    try:
        dds.encoder()
    except RuntimeError as exc:
        return {"available": False, "message": str(exc)}
    return {"available": True, "allowed_box": BOX}


@router.post("")
def generate(request: Request):
    if not BUSY.acquire(blocking=False):
        raise HTTPException(409, "Já há uma codificação DDS em andamento.")
    try:
        workspace_path = workspace()
        space(workspace_path, MAX_PACKAGE)
        raw, manifest = build(
            decode_url(request.original),
            decode_url(request.modified),
            decode_url(request.art),
            tuple(request.area),
            request.mip_filter,
            request.artwork,
        )
        root = folder()
        root.mkdir(exist_ok=True)
        key = digest(raw)
        path = root / (key + ".zip")
        if path.resolve() != path:
            raise HTTPException(400, "Caminho de exportação inválido.")
        if (
            not path.is_file()
            or path.stat().st_size != len(raw)
            or path.read_bytes() != raw
        ):
            atomic(path, raw)
        return {"id": key, "manifest": manifest.model_dump()}
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc
    finally:
        BUSY.release()


def read_saved(key):
    if not re.fullmatch(r"[0-9a-f]{64}", key):
        raise HTTPException(404, "Exportação DDS inexistente.")
    path = folder() / (key + ".zip")
    try:
        if path.resolve() != path or path.stat().st_size > MAX_PACKAGE:
            raise ValueError("Pacote fora dos limites.")
        with path.open("rb") as source:
            raw = source.read(MAX_PACKAGE + 1)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Exportação DDS inexistente.") from exc
    check(digest(raw) == key, "Pacote local corrompido.")
    return raw, validate(raw)[1]


@router.get("/{key}/mip/{level}")
def mip(key: str, level: int):
    if level not in range(len(SIZES)):
        raise HTTPException(404, "Nível DDS inexistente.")
    _, files = read_saved(key)
    image = dds.decode_level(dds.mip_blocks(files["stamp.dds"]), SIZES[level])
    return Response(dds.png_bytes(image), media_type="image/png")


@router.get("/{key}/{artifact}")
def download(key: str, artifact: Literal["dds", "zip", "quality", "base"]):
    raw, files = read_saved(key)
    body, media, filename = {
        "dds": (files["stamp.dds"], "application/octet-stream", "MM-stamp.dds"),
        "zip": (raw, "application/zip", "MM-Pack-v2.zip"),
        "quality": (files["quality.json"], "application/json", "MM-quality.json"),
        "base": (files["base.png"], "image/png", "MM-base.png"),
    }[artifact]
    headers = (
        {}
        if artifact == "base"
        else {"Content-Disposition": f'attachment; filename="{filename}"'}
    )
    return Response(body, media_type=media, headers=headers)


def main():
    parser = argparse.ArgumentParser(description="Valida um M&M Pack v2 no PC.")
    parser.add_argument("pack", type=Path)
    parser.add_argument(
        "--reproduce", action="store_true", help="Repete a codificação sem gravar."
    )
    args = parser.parse_args()
    try:
        with args.pack.open("rb") as source:
            raw = source.read(MAX_PACKAGE + 1)
        m, files = validate(raw)
        if args.reproduce:
            composition = dds.read_png(files["composition.png"], dds.CANVAS)
            generated = dds.author(
                dds.mip_images(composition, m.mip_filter), refine_tail=True
            )
            check(generated == files["stamp.dds"], "A recodificação do DDS divergiu.")
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"Pacote recusado. {error}\n")
    print(
        json.dumps(
            {
                "sha256": digest(raw),
                "reproduced": args.reproduce,
                "manifest": m.model_dump(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
