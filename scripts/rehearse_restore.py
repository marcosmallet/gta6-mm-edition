"""Ensaio de restauração em arquivo temporário. Nenhuma operação de rede."""

import hashlib
import json
from datetime import UTC, datetime
from tempfile import TemporaryFile

from backend.rage import verified_probe
from backend.settings import atomic, require, space

from .copy_assets import LOG, ROOT
from .probe_color import REL, verify_item

BLOCK = 65536


def rehearse(original, candidate, folder, original_sha, candidate_sha):
    size = original.stat().st_size
    require(size == candidate.stat().st_size and size > 0, "Tamanhos divergentes.")
    require(original_sha != candidate_sha, "Sem modificação.")
    space(folder, 2 * size)
    baseline = hashlib.sha256()
    modified = hashlib.sha256()
    offsets = []
    saved = 0
    with TemporaryFile(dir=folder) as scratch, TemporaryFile(dir=folder) as undo:
        with original.open("rb") as src, candidate.open("rb") as test:
            while chunk := src.read(16 * 1024**2):
                other = test.read(len(chunk))
                require(len(chunk) == len(other), "Leitura incompleta.")
                baseline.update(chunk)
                modified.update(other)
                start = scratch.tell()
                scratch.write(other)
                if chunk != other:
                    for pos in range(0, len(chunk), BLOCK):
                        before = chunk[pos : pos + BLOCK]
                        if before != other[pos : pos + BLOCK]:
                            offsets.append(start + pos)
                            saved += undo.write(before)
            require(not test.read(1) and scratch.tell() == size, "Arquivo mudou.")
        require(baseline.hexdigest() == original_sha, "Origem divergente do manifesto.")
        require(modified.hexdigest() == candidate_sha, "Cópia divergente do teste.")
        scratch.seek(0)
        require(
            hashlib.file_digest(scratch, "sha256").hexdigest() == candidate_sha,
            "Falha ao copiar.",
        )
        undo.seek(0)
        for offset in offsets:
            scratch.seek(offset)
            scratch.write(undo.read(BLOCK))
        scratch.seek(0)
        restored = hashlib.file_digest(scratch, "sha256").hexdigest()
        require(restored == original_sha, "Restauração local divergente.")
    return {
        "bytes": size,
        "blockSize": BLOCK,
        "changedBlocks": len(offsets),
        "backupBytes": saved,
        "originalSHA256": original_sha,
        "copySHA256": candidate_sha,
        "restoredSHA256": restored,
        "checkedUTC": datetime.now(UTC).isoformat(),
        "scope": "local-temporary-file",
    }


def main():
    report, info = verified_probe(True)
    require(report is not None, "Falta o ensaio RGB.")
    folder = report.parent
    original = ROOT / REL
    candidate = folder / "test.ttpf"
    require(
        original.resolve() == original and candidate.resolve() == candidate,
        "Caminho inesperado.",
    )
    manifest = json.loads((LOG / "manifest.json").read_bytes())
    expected = manifest["verified"][REL]
    require(
        expected == info["originalSHA256"]
        and manifest["sizes"][REL] == original.stat().st_size,
        "Manifesto divergente.",
    )
    verify_item()
    result = rehearse(original, candidate, folder, expected, info["copySHA256"])
    atomic(folder / "restore-check.json", json.dumps(result, indent=2).encode())
    print(json.dumps(result))


if __name__ == "__main__":
    main()
