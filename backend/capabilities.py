"""Critérios de leitura do painel. Nenhum deles habilita uma operação no PS5."""

from typing import Literal

from .providers import CompatibilityContext, CompatibilityMatrix

Status = Literal["verified", "missing", "incompatible", "unknown"]


def _row(key: str, label: str, status: Status, detail: str) -> dict[str, str]:
    return {"key": key, "label": label, "status": status, "detail": detail}


def provider_checks(
    provider_id: str, context: CompatibilityContext, pack_ok: bool, source_ok: bool
) -> list[dict[str, str]]:
    """Resume o perfil, a documentação pública e os pré-requisitos já avaliados."""
    profile = CompatibilityMatrix.simulator(context)
    version = _row(
        "version",
        "Perfil do pacote",
        "verified" if profile.supported else "incompatible",
        "PPSA38500 · 01.002.002"
        if profile.supported
        else " ".join(profile.blocking_conditions),
    )
    if provider_id == "simulator":
        return [
            version,
            _row(
                "pack",
                "M&M TEST 001",
                "verified" if pack_ok else "missing",
                "Entrada 1019 de decorations_3_3.ttpf. Variante 674 preservada."
                if pack_ok
                else "Falta um pacote válido para a entrada 1019.",
            ),
            _row(
                "format",
                "BC7 sRGB · 9 níveis",
                "verified" if pack_ok else "unknown",
                "DDS de 1024 × 1024 validado no pacote."
                if pack_ok
                else "A conferência do DDS depende do pacote.",
            ),
            _row(
                "source",
                "Origem e leitor",
                "verified" if source_ok else "missing",
                "TTPF e OpenRage disponíveis no PC."
                if source_ok
                else "Falta confirmar a origem local ou o leitor OpenRage.",
            ),
            _row(
                "rollback",
                "Restauração local",
                "unknown",
                "O simulador compara o SHA-256 da origem antes e depois de cada ensaio.",
            ),
        ]

    if provider_id == "nsfs":
        if profile.supported:
            version = _row(
                "version", "Versão do jogo", "unknown", "O relato #239 omite a revisão."
            )
        match = CompatibilityMatrix.nsfs(context).status == "Experimental"
        scope = _row(
            "scope",
            "Relato #239",
            "unknown",
            "Título, firmware, PKG e gerenciador coincidem. SIGBUS com RPF original."
            if match
            else "Os dados disponíveis não confirmam a configuração do relato.",
        )
        selection = (
            "O redirecionamento atua no arquivo inteiro, sem seleção da estampa."
        )
    elif provider_id in ("leonidaid", "shvi"):
        leonida = provider_id == "leonidaid"
        if profile.supported:
            version = _row(
                "version",
                "Versão documentada",
                "incompatible",
                "A revisão publicada para PS5 indica 01.002.001. O pacote exige 01.002.002.",
            )
        scope = (
            _row(
                "scope",
                "Recursos documentados",
                "verified",
                "Interface em 01.002.001. Alvos platform.ttpf e ttdb_ui.ttpf.",
            )
            if leonida
            else _row(
                "scope",
                "Imagens do SDK",
                "incompatible",
                "A API desenha imagens 2D na tela. No PS5, os renderizadores as ignoram.",
            )
        )
        selection = (
            "Falta uma interface pública para selecionar estampas em pacotes .tt62."
            if leonida
            else "O SDK não documenta a seleção de estampas por índice ou hash."
        )
    else:
        raise ValueError("Provedor sem critérios de compatibilidade.")

    return [
        version,
        scope,
        _row("target", "decorations_3_3.ttpf · 1019", "missing", selection),
        _row(
            "format",
            "BC7 sRGB · 9 níveis",
            "unknown",
            "Falta confirmar a leitura da estampa nesse formato no PS5.",
        ),
        _row(
            "rollback",
            "Restauração da peça",
            "unknown",
            "Retorno ao original e preservação da variante 674 pendentes no PS5.",
        ),
    ]
