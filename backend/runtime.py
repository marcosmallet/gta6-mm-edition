"""A API permite uma única operação local, sem seleção dinâmica de executáveis."""

import json
from dataclasses import asdict
from threading import Lock
from typing import Literal

from fastapi import APIRouter, HTTPException, Response

from .capabilities import provider_checks
from .evidence import GARMENT_EVIDENCE, REGISTRY
from .mm_pack import (
    CREATED,
    DUAL_SHA,
    MAX_SIZE,
    PREVIEW,
    REL,
    TEST_001,
    ManifestValidator,
    PackBuilder,
    Strict,
    canonical,
    check,
    digest,
)
from .providers import PROVIDERS, CompatibilityContext, SimulatorRuntimeProvider
from .rage import cli
from .resources import BLUE, WHITE, read_originals
from .settings import atomic, config, workspace
from .shadowmount import local_observation

router = APIRouter(prefix="/api/runtime")
lock = Lock()


def context():
    c = config()
    seen = local_observation()
    return CompatibilityContext(
        c.title,
        c.version,
        "13.60",
        seen.source_type if seen and seen.source_type else "unknown",
        "SSD M.2",
        seen.manager if seen else "unknown",
        seen.version if seen else None,
    )


def validated(root):
    raw_path = root / "MM-TEST-001-v1.zip"
    check(
        raw_path.resolve() == raw_path
        and raw_path.is_file()
        and raw_path.stat().st_size <= MAX_SIZE,
        "Pacote local inválido.",
    )
    with raw_path.open("rb") as stream:
        raw = stream.read(MAX_SIZE + 1)
    # A marca de validação dupla só pode ser exibida para a compilação já verificada.
    dual = digest(raw) == DUAL_SHA
    validator = ManifestValidator(PackBuilder(TEST_001, CREATED, dual))
    return raw, validator, validator.validate(raw)


def local_source():
    from pathlib import Path

    from scripts.copy_assets import ROOT

    check(Path(config().source) == ROOT, "Selecione a origem auditada.")
    original = ROOT / REL
    check(
        original.resolve() == original and original.is_file(), "Original indisponível."
    )
    return original


@router.get("")
def summary():
    ctx = context()
    result = {
        "context": asdict(ctx),
        "registry": REGISTRY,
        "garment_evidence": GARMENT_EVIDENCE,
        "providers": [],
        "pack": None,
        "ready": False,
    }
    try:
        raw, _, files = validated(workspace())
        result["pack"] = {
            "sha256": digest(raw),
            "size": len(raw),
            "audit": json.loads(files["validation/audit.json"]),
        }
    except (OSError, ValueError, HTTPException):
        result["reason"] = "Pacote v1 indisponível ou inválido. Consulte mm-pack-v1."
    source_ok = False
    try:
        local_source()
        cli()
        source_ok = True
    except (OSError, ValueError, HTTPException):
        result.setdefault("reason", "Confira o HD, a origem e a CLI OpenRage 0.2.0.")
    pack_ok = result["pack"] is not None
    for p in PROVIDERS:
        match = p.probe_compatibility(ctx)
        result["providers"].append(
            {
                "id": p.id,
                "name": p.display_name,
                **asdict(match),
                "checks": provider_checks(p.id, ctx, pack_ok, source_ok),
            }
        )
        if p is SimulatorRuntimeProvider:
            result["ready"] = match.supported and pack_ok and source_ok
    return result


@router.get("/diagnostic.json")
def diagnostic():
    # Somente informações reprodutíveis, sem endereço, caminhos ou arquivos locais.
    result = summary()
    ctx = result["context"]
    allowed = {
        "title_id": ("PPSA38500",),
        "game_version": ("01.002.001", "01.002.002", "1.002.001", "1.002.002"),
        "observed_version": ("01.002.001", "01.002.002", "1.002.001", "1.002.002"),
        "firmware": ("13.60",),
        "install_type": ("pkg", "folder", "image"),
        "storage_type": ("SSD M.2",),
        "shadowmount": ("1.7beta12",),
    }
    data = {
        "schema_version": 1,
        "scope": "local_preflight",
        "console_validated": False,
        "console_actions_available": False,
        "context": {
            k: ctx[k] if ctx[k] in known else "unknown" for k, known in allowed.items()
        },
        "requested": asdict(WHITE),
        "preserve": asdict(BLUE),
        "pack_sha256": result["pack"]["sha256"] if result["pack"] else None,
        "simulation_ready": result["ready"],
        "providers": result["providers"],
        "registry": REGISTRY,
    }
    return Response(
        canonical(data),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="mm-diagnostic.json"'},
    )


@router.get("/preview")
def preview():
    return Response(validated(workspace())[2][PREVIEW], media_type="image/png")


@router.get("/observations/{kind}")
def observations(kind: Literal["json", "md"]):
    path = workspace() / f"mm-watch.{kind}"
    if (
        path.resolve() != path
        or not path.is_file()
        or path.stat().st_size > 2 * 1024**2
    ):
        raise HTTPException(404, "Execute o monitor público opcional no PC.")
    return Response(
        path.read_bytes(),
        media_type="application/json" if kind == "json" else "text/plain",
        headers={"Content-Disposition": f'attachment; filename="mm-watch.{kind}"'},
    )


class SimulatorRequest(Strict):
    provider: Literal["simulator"] = "simulator"


@router.post("/simulate")
def simulate(request: SimulatorRequest):
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Há uma simulação em andamento.")
    try:
        root = workspace()
        sim = None
        log = root / "runtime-last.json"
        atomic(log, canonical({"provider": "simulator", "result": "running"}))
        try:
            raw, validator, _ = validated(root)
            sim = SimulatorRuntimeProvider(
                context(), validator, local_source(), root, reader=read_originals
            )
            result = sim.run(raw)
        except (OSError, ValueError, HTTPException) as exc:
            atomic(
                log,
                canonical(
                    {
                        "provider": "simulator",
                        "events": sim.events if sim else [],
                        "result": "failed",
                        "rollback": sim.rollback.model_dump() if sim else None,
                    }
                ),
            )
            raise HTTPException(
                408
                if isinstance(exc, HTTPException) and exc.status_code == 408
                else 400,
                "Falha na simulação. Confira o perfil, o OpenRage e a integridade dos arquivos.",
            ) from exc
        atomic(log, canonical(result))
        return result
    finally:
        lock.release()
