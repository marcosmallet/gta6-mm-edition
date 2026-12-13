"""Gera um pacote privado usando o ensaio RGB existente. Nenhuma conexão externa."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.mm_pack import (
    CREATED,
    DUAL_SHA,
    HASHES,
    REL,
    TEST_001,
    ManifestValidator,
    PackBuilder,
    canonical,
    check,
    digest,
    validate_audit,
)
from backend.rage import checked_audit, cli, ttp_rows, verified_probe
from backend.resources import etpf_check
from backend.settings import atomic, sha, workspace

from .audit_shirt import levels
from .copy_assets import ROOT
from .probe_outline import run
from .viewer_check import VIEWER_SHA


def check_viewer(path, audit):
    if not path.exists():
        return False
    check(
        path.resolve() == path and path.stat().st_size < 32768,
        "Caminho de auditoria inválido.",
    )
    data = json.loads(path.read_bytes())
    check(
        data.get("status") != "incomplete", "Verificação do segundo leitor incompleta."
    )
    validate_audit(data, TEST_001)
    check(
        data["viewer"] == VIEWER_SHA
        and all(data[k] == audit[k] for k in ("levelsOriginal", "levelsTest")),
        "TTPF Viewer divergente.",
    )
    for name, expected in [
        ("original-674", TEST_001.navy),
        ("test-674", TEST_001.navy),
        ("original-1019", TEST_001.original_dds),
        ("test-1019", TEST_001.replacement),
    ]:
        row = data["details"][name]
        check(
            row["viewer"] == row["openrage"] == expected,
            "DDS divergente no segundo leitor.",
        )
    return True


def main():
    report, info = verified_probe(True)
    check(report is not None, "Falta a validação RGB.")
    folder = report.parent
    audit = json.loads((folder / "audit-dds.json").read_bytes())
    check(checked_audit(info, audit), "Auditoria divergente.")
    validate_audit(audit, TEST_001)
    second = check_viewer(folder / "viewer-check.json", audit)
    # Fixa o instante do ativo de teste desta revisão para rebuilds determinísticos.
    builder = PackBuilder(TEST_001, CREATED, second)
    exe = cli()
    with TemporaryDirectory(dir=folder) as tmp:
        for name, path, key, expected in [
            ("source", ROOT / REL, "levelsOriginal", TEST_001.source),
            ("test", folder / "test.ttpf", "levelsTest", TEST_001.copy),
        ]:
            print("Verificando", name, flush=True)
            check(path.resolve() == path and sha(path) == expected, "TTPF divergente.")
            rows = ttp_rows(run(exe, folder, "ttpf", "info", path))
            etpf_check(path, rows)
            out = Path(tmp) / name
            for idx in (674, 1019):
                run(
                    exe,
                    folder,
                    "ttpf",
                    "export",
                    path,
                    out,
                    "--format",
                    "dds",
                    "--index",
                    idx,
                )
            check(sha(out / "674.dds") == TEST_001.navy, "Azul-marinho alterada.")
            dds = (out / "1019.dds").read_bytes()
            check(
                levels(dds) == audit[key]
                and digest(dds)
                == (
                    TEST_001.original_dds if name == "source" else TEST_001.replacement
                ),
                "DDS 1019 divergente.",
            )
        raw = builder.build(dds)
        ManifestValidator(builder).validate(raw)
        check(raw == builder.build(dds), "ZIP não reproduzível.")
    target = workspace() / "MM-TEST-001-v1.zip"
    check(
        not second or digest(raw) == DUAL_SHA,
        "O pacote diverge do resultado auditado com dois leitores.",
    )
    atomic(target, raw)
    files = ManifestValidator(builder).validate(raw)
    hashes = {name: digest(data) for name, data in files.items()}
    hashes[HASHES] = digest(canonical(hashes))
    atomic(
        target.with_suffix(".sha256.json"),
        canonical({"zip": digest(raw), "files": hashes}),
    )
    print(target, len(raw), digest(raw), "viewer", second)


if __name__ == "__main__":
    main()
