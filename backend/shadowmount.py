"""Somente duas consultas documentadas pela API v1 do ShadowMountPlus."""

import http.client
import ipaddress
import json
import re
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field

from .settings import config, require


class Observation(BaseModel):
    checked: date
    manager: str = Field(pattern=r"^[a-zA-Z0-9.+_-]{1,32}$")
    title_id: Literal["PPSA38500"]
    version: str = Field(pattern=r"^([0-9]{1,2}\.\d{3}\.\d{3})?$")
    source_type: Literal["pkg", "folder", "image"] | None
    installed_pkg: bool | None
    hasBackport: bool | None


def local_observation():
    from scripts.copy_assets import LOG, ROOT

    if Path(config().source) != ROOT:
        return None
    path = LOG / "console-profile.json"
    try:
        if path.resolve() == path and path.stat().st_size <= 4096:
            return Observation.model_validate_json(path.read_bytes())
    except (OSError, ValueError):
        pass
    return None


def inspect_game(host: str):
    try:
        ip = ipaddress.IPv4Address(host)
    except ValueError:
        raise HTTPException(400, "Configure o IP privado do PS5.")
    require(
        any(
            ip in ipaddress.ip_network(n)
            for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
        ),
        "Use o IP privado do PS5.",
    )

    def read(route, body):
        try:
            with closing(
                http.client.HTTPConnection(str(ip), 10101, timeout=12)
            ) as conn:
                conn.request(
                    "POST",
                    "/api/v1/" + route,
                    json.dumps(body),
                    {"Content-Type": "application/json"},
                )
                response = conn.getresponse()
                require(
                    response.status == 200, "ShadowMount+ não respondeu com sucesso."
                )
                raw = response.read(1024 * 1024 + 1)
                require(len(raw) <= 1024 * 1024, "Resposta muito grande.")
                data = json.loads(raw)
        except (OSError, ValueError, http.client.HTTPException, RecursionError):
            raise HTTPException(
                502, "Não foi possível ler a API do ShadowMount+ na porta 10101."
            )
        require(
            isinstance(data, dict) and data.get("status") == 0,
            "Resposta inválida do ShadowMount+.",
        )
        return data

    meta = read("version", {})
    version = meta.get("shadowmount_version")
    require(
        meta.get("api_version") == 1
        and isinstance(version, str)
        and re.fullmatch(r"[a-zA-Z0-9.\-+_]{1,32}", version),
        "Versão da API desconhecida.",
    )
    data = read("games/info", {"title_id": "PPSA38500"})
    require(
        data.get("title_id") == "PPSA38500" and data.get("platform") == "ps5",
        "Título ou plataforma divergente.",
    )

    def game_version(value):
        return (
            value
            if isinstance(value, str)
            and re.fullmatch(r"[0-9]{1,2}\.\d{3}\.\d{3}", value)
            else ""
        )

    patch = data.get("patch")
    return {
        "manager": version,
        "title_id": "PPSA38500",
        "version": game_version(data.get("version")),
        "patchVersion": game_version(patch.get("version"))
        if data.get("patch_info_status") == 0
        and isinstance(patch, dict)
        and patch.get("installed") is True
        else "",
        "source_type": data["source_type"]
        if data.get("source_type") in ("pkg", "folder", "image")
        else None,
        "installed_pkg": data.get("installed_pkg")
        if type(data.get("installed_pkg")) is bool
        else None,
        "hasBackport": bool(data["backport_path"])
        if isinstance(data.get("backport_path"), str)
        else None,
    }
