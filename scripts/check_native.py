"""Ensaio C++17 opcional no PC. Execute como módulo pelo Python do Windows."""

import subprocess
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import HTTPException

from backend.mm_pack import DDS, TEST_001, canonical, check, digest
from backend.settings import atomic, sha, space, workspace

ROOT = Path(__file__).resolve().parents[1]


def wsl(*args: str, payload: bytes = b"") -> bytes:
    return subprocess.run(
        ["wsl.exe", "-d", "Ubuntu", "--exec", *args],
        cwd=ROOT,
        input=payload,
        capture_output=True,
        check=True,
        timeout=120,
    ).stdout


def compile_probe(temp: Path) -> str:
    linux = wsl("wslpath", "-a", "-u", str(temp)).decode().rstrip("\r\n")
    check(linux.startswith("/") and "\n" not in linux, "Caminho WSL inválido.")
    binary = linux + "/probe"
    wsl(
        "env",
        "TMPDIR=" + linux,
        "g++",
        "-std=c++17",
        "-Wall",
        "-Wextra",
        "-Werror",
        "-pedantic",
        "-O2",
        "native/probe.cpp",
        "-o",
        binary,
    )
    return binary


def verify_cycle(binary: str, white: bytes, navy: bytes, test: bytes) -> str:
    result = wsl(binary, payload=white + navy + test)
    # Entrada DDS DX10 completa. A saída contém apenas os blocos dos nove níveis.
    baseline = white[148:] + navy[148:]
    active = test[148:] + navy[148:]
    check(result == baseline + active + baseline, "Seleção nativa divergente.")
    return digest(result)


def record(target: Path, status: str, **fields):
    atomic(
        target,
        canonical(
            {
                "status": status,
                "checked_at": datetime.now(UTC).isoformat(),
                "platform": "PC / WSL Ubuntu",
                **fields,
            }
        ),
    )


def main() -> int:
    stage = "abertura do workspace"
    report = None
    try:
        root = workspace()
        report = root / "native-check.json"
        record(report, "running")
        stage = "validação do pacote e do perfil"
        from backend.resources import read_originals
        from backend.runtime import (
            SimulatorRuntimeProvider,
            context,
            local_source,
            validated,
        )

        check(
            SimulatorRuntimeProvider.probe_compatibility(context()).supported,
            "Perfil inválido.",
        )
        raw, _, files = validated(root)
        source = local_source()
        space(root, 32 * 1024**2)
        stage = "compilação no Ubuntu"
        with TemporaryDirectory(dir=root, prefix="mm-native-") as folder:
            temp = Path(folder)
            binary = compile_probe(temp)
            stage = "SHA-256 inicial do TTPF"
            before = sha(source)
            check(before == TEST_001.source, "Origem divergente.")
            try:
                stage = "leitura dos dois DDS pelo OpenRage"
                white, navy = read_originals(source, temp)
                test = files[DDS]
                stage = "SHA-256 dos três DDS"
                hashes = {
                    "original_1019": digest(white),
                    "original_674": digest(navy),
                    "replacement_1019": digest(test),
                }
                check(
                    hashes
                    == {
                        "original_1019": TEST_001.original_dds,
                        "original_674": TEST_001.navy,
                        "replacement_1019": TEST_001.replacement,
                    },
                    "DDS divergente.",
                )
                stage = "comparação dos bytes nas três fases"
                output = verify_cycle(binary, white, navy, test)
            finally:
                previous = stage
                stage = "SHA-256 final do TTPF"
                after = sha(source)
                check(after == before, "Origem alterada.")
                stage = previous
            stage = "limpeza do diretório temporário"
        stage = "gravação do resultado"
        record(
            report,
            "verified",
            pack_sha256=digest(raw),
            source_before=before,
            source_after=after,
            dds_sha256=hashes,
            output_sha256=output,
            phases=["before", "active", "after"],
            levels_per_entry=9,
        )
    except (
        OSError,
        ValueError,
        ImportError,
        KeyError,
        RuntimeError,
        HTTPException,
        subprocess.SubprocessError,
        KeyboardInterrupt,
    ):
        # Não persistir mensagens externas, dados do processo ou caminhos pessoais.
        if report is not None:
            try:
                record(report, "failed", stage=stage)
            except (OSError, HTTPException):
                report = None
        print(f"Falha na etapa de {stage}.")
        if report is None:
            print(
                "Não foi possível atualizar o relatório. Desconsidere resultados anteriores."
            )
        return 1
    print(
        "Verificação nativa concluída no PC. Consulte native-check.json no workspace."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
