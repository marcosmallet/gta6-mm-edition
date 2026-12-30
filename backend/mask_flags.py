"""Correlação MaskFlags × máscaras + marcadores sintéticos R/G/B.

Teste de falsificação da hipótese ``mask_flags_enable_slots``
(``backend/material_preset.py``, evidência E): branca 780E8D12 tem
MaskFlags F2 e 4 máscaras auxiliares; controle 99DDD0B0 tem C0 e
nenhuma. Só dois pontos não provam mapeamento bit→slot.

A tabela real (11.171 pares, PSO 0x2040000) é dado da cópia do titular
e **não** está neste repositório. Este módulo é o motor pronto para
rodá-la quando exportada localmente (JSON/CSV/.xlsx/.ods) com colunas
``key,mask_flags,mask_textures`` (5 valores separados por ``;`` ou
lista JSON), sem publicar os dados: só agregados saem no relatório.

Vereditos nunca elevam evidência sozinhos: mesmo correlação perfeita
gera apenas ``candidate_for_d`` (revisão humana + fonte registrada);
quebra do padrão falsifica o mapeamento simples bit→slot.

Marcadores: grade sintética R/G/B/cinza/branco/preto para o slot 4
(único editável), com interpretação esperada sob cada hipótese.
Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674.
"""

from __future__ import annotations

import argparse
import ast
import configparser
import csv
import hashlib
import io
import itertools
import json
import math
import re
import sqlite3
import tomllib
import unicodedata
import zipfile
from collections import Counter
from dataclasses import dataclass
from functools import cached_property
from html.parser import HTMLParser
from xml.etree import ElementTree

TARGET = {"title_id": "PPSA38500", "game_version": "01.002.002",
          "firmware": "13.60", "entry": 1019, "control_entry": 674}
MIN_ROWS_FOR_VERDICT = 30
MAPPING_ACCURACY_THRESHOLD = 0.95
# Acurácia bruta infla com slot raro: 96% de linhas sem auxiliar
# e flags constantes já davam 0,99 e candidate_for_d sem sinal
# nenhum. O veredito exige também acurácia balanceada (média de
# sensibilidade/especificidade por slot) no mesmo limiar e
# suporte mínimo das duas classes em cada slot auxiliar.
MIN_SLOT_CLASS_ROWS = 10
ZERO_VALUES = {"", "0", "0x0", "none", "null"}
# Ausência também sai da exportação como valor faltante da
# ferramenta: pandas grava NaN no JSON (e "NaN"/"<NA>"/"NaT"
# como texto), Excel grava "#N/A"/"N/A", JS grava "undefined".
# Nenhuma é hash hex, então nenhuma colide com textura real.
MISSING_VALUES = {"nan", "na", "n/a", "<na>", "nat", "#n/a",
                  "nil", "undefined", "-"}


class MaskFlagsError(ValueError):
    """Linha, flags ou marcador inválidos."""


@dataclass(frozen=True)
class Row:
    key: str
    mask_flags: int
    mask_textures: tuple[str, ...]  # exatamente 5 (slots 0-4)

    # Cacheado: a correlação acessa a presença dezenas de vezes
    # por linha (suporte, contingência, por bit, contraexemplos)
    # e recalcular _is_zero a cada acesso dominava o tempo nas
    # 11.171 peças da tabela real.
    @cached_property
    def aux_present(self) -> tuple[bool, ...]:
        return tuple(not _is_zero(t) for t in self.mask_textures[:4])

    @property
    def aux_count(self) -> int:
        return sum(self.aux_present)

    @cached_property
    def slot4_present(self) -> bool:
        return not _is_zero(self.mask_textures[4])


def _excel_text_marker(text: str) -> str:
    # Marcador de texto do Excel ("'242", '="242"'): forma de
    # preservar hash com zero à esquerda/forma científica no
    # CSV. A mesma exportação aplica o marcador à coluna
    # MaskFlags, onde ele recusava a tabela inteira; e
    # '="2.42E+02"' ainda marcava a coluna como hex pelo "e"
    # do expoente. Retorna o conteúdo, ou o texto intacto.
    if text.startswith("'") and not text.endswith("'"):
        return text[1:].strip()
    if text.startswith('="') and text.endswith('"') \
            and len(text) >= 4:
        return text[2:-1].replace('""', '"').strip()
    return text


def _hex_digits(text: str) -> str | None:
    # Forma de exportação de hash hex: caixa, prefixo 0x,
    # separadores de agrupamento ("AB00-CD", "0xAB00_CD",
    # "AB00 CD", "AB:00:CD", "AB00.CD00"), invólucro GUID
    # ("{AB00-CD00}", "(AB00-CD00)"), aspas de exportação
    # ('"AB00CD"', "'AB00CD'", inclusive sobre o GUID, e as
    # curvas de documento), invólucro de log ("[AB00CD]",
    # "<AB00CD>"), tabulação/espaço não separável de cópia de
    # planilha ("AB\t00CD"), dígitos fullwidth de documento
    # ("ＡＢ００ＣＤ"), caracteres invisíveis de cópia (BOM,
    # zero-width, hífen suave) e o marcador de texto do Excel
    # ("'AB00CD", '="AB00CD"' — forma de preservar hash com
    # zero à esquerda/forma científica no CSV), o prefixo de
    # cor/log ("#AB00CD") e a marcação Markdown de cópia de
    # documento/issue ("`AB00CD`", "**AB00CD**", "~~AB00CD~~")
    # e a notação hex de ferramenta/assembly ("$AB00CD",
    # "&HAB00CD", "AB00CDh") e o travessão tipográfico de
    # documento ("AB00–CD", "AB00—CD" — o autocorretor troca
    # o hífen de agrupamento) não mudam o valor. Retorna os
    # dígitos
    # hex normalizados, ou None se houver qualquer outro
    # caractere (chave não-hex como
    # "K-001" nunca colapsa).
    digits = unicodedata.normalize("NFKC", text).strip().casefold()
    for invisible in ("\ufeff", "\u200b", "\u200c", "\u200d",
                      "\u2060", "\u00ad"):
        digits = digits.replace(invisible, "")
    digits = _excel_text_marker(digits)
    while len(digits) >= 2 and (digits[0], digits[-1]) in (
            ("{", "}"), ("(", ")"), ("[", "]"), ("<", ">"),
            ('"', '"'), ("'", "'"), ("“", "”"), ("‘", "’"),
            ("`", "`"), ("*", "*"), ("~", "~")):
        digits = digits[1:-1].strip()
    digits = digits.removeprefix("#").strip()
    for prefix in ("$", "&h"):
        digits = digits.removeprefix(prefix).strip()
    if digits.endswith("h") and len(digits) > 1:
        digits = digits[:-1].strip()
    digits = digits.removeprefix("0x")
    for separator in ("-", "_", ":", ".",
                      # Travessões tipográficos (hífen, en/em
                      # dash, barra horizontal, sinal de menos):
                      # cópia de documento troca o "-" de
                      # agrupamento por um deles.
                      "\u2010", "\u2011", "\u2012", "\u2013",
                      "\u2014", "\u2015", "\u2212", "\ufe58",
                      "\ufe63"):
        digits = digits.replace(separator, "")
    digits = "".join(c for c in digits if not c.isspace())
    if digits and all(c in "0123456789abcdef" for c in digits):
        return digits
    return None


def _is_zero(value) -> bool:
    # Sentinela de ausência num campo de hash de 64 bits tende a
    # sair da exportação como "0000000000000000" (ou 0x...0, ou
    # null no JSON), não como "0": contar isso como presente
    # marcava os 4 slots auxiliares em toda linha e destruía a
    # correlação (aux_count constante -> insufficient_data).
    # Agrupado ("0000-0000-...") é a mesma sentinela.
    if value is None or value is False:
        return True
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        # NaN (pandas to_json sem ausência como null) não é
        # zero nem hash: contava como presente nos 4 slots e
        # destruía a correlação como a sentinela zero.
        return value == 0 or math.isnan(value)
    text = str(value).strip().lower()
    if text in ZERO_VALUES or text in MISSING_VALUES:
        return True
    # Hash hex puro (a forma normal da tabela) decide sem a
    # normalização completa de _hex_digits.
    if text and all(c in "0123456789abcdef" for c in text):
        return set(text) == {"0"}
    digits = _hex_digits(text)
    if digits is not None:
        return set(digits) == {"0"}
    try:
        # Zero na notação de base ("&B0", "%0", "0o0") é a
        # mesma sentinela de ausência.
        return _radix_value(text) == 0
    except ValueError:
        return False


_SCIENTIFIC_RE = re.compile(
    r"[+-]?(?:\d+[.,]\d+|\d+)[eE][+-]\d+"
    r"|[+-]?\d+[.,]\d+[eE][+-]?\d+")


def _is_scientific(text: str) -> bool:
    # Notação científica de planilha ("2.42E+02", pt-BR
    # "2,42E+02", "242e+0"): o "e" do expoente não é dígito
    # hex. Só as formas inequívocas entram — mantissa com
    # separador decimal ou expoente com sinal explícito;
    # "1E2" sem separador/sinal segue hex (0x1E2), porque
    # numa coluna hex ele pode ser valor de verdade.
    return _SCIENTIFIC_RE.fullmatch(text) is not None


_RADIX_RE = re.compile(
    r"(?P<sign>[+-]?)(?:"
    r"0[oO](?P<oct_prefix>[0-9]+)"
    r"|&[bB](?P<bin_vb>[0-9]+)"
    r"|&[oO](?P<oct_vb>[0-9]+)"
    r"|%(?P<bin_asm>[0-9]+)"
    r"|(?P<oct_suffix>[0-9]+)[oOqQ])")


def _radix_value(text: str) -> int | None:
    # Notação de base inequívoca de ferramenta/assembly/VB:
    # octal "0o362"/"&O362"/"362o"/"362q" e binário
    # "&B11110010"/"%11110010" (o "%" é o prefixo binário de
    # assembly) são o mesmo 242 do "0b11110010"/"&HF2" já
    # aceitos — recusavam a exportação inteira como inválidos.
    # Sufixo "b"/"d" fica fora: são dígitos hex, e "1B"/"9D"
    # numa coluna hex são valores de verdade, não binário/
    # decimal. Dígito fora da base ("&B102", "0o389") levanta
    # ValueError p/ a recusa nomeada de parse_flags.
    match = _RADIX_RE.fullmatch(text)
    if match is None:
        return None
    groups = match.groupdict()
    if groups["bin_vb"] or groups["bin_asm"]:
        value = int(groups["bin_vb"] or groups["bin_asm"], 2)
    else:
        value = int(groups["oct_prefix"] or groups["oct_vb"]
                    or groups["oct_suffix"], 8)
    return -value if groups["sign"] == "-" else value


def _is_hex_form(value) -> bool:
    text = _excel_text_marker(str(value).strip().lower())
    if text.startswith("0b") or _is_scientific(text) \
            or _RADIX_RE.fullmatch(text):
        # "&B101" tem "b": sem isto marcava a coluna como hex
        # e os valores só com dígitos eram lidos em outra base.
        return False
    if text[:1] in ("#", "$") or text.startswith("&h") \
            or (text.endswith("h") and len(text) > 1):
        # Marcador hex explícito de ferramenta/cor ("#F2",
        # "$10", "&H10", "10h"): mesmo só com dígitos ele
        # declara a base da coluna — sem isto "$10" lia 16 e
        # o "10" puro da mesma tabela lia dez, deslocando os
        # bits de metade das linhas.
        return _hex_digits(text) is not None
    return text.startswith("0x") or any(c in text for c in "abcdef")


def parse_flags(value, *, hex_column: bool = False) -> int:
    if isinstance(value, bool):
        raise MaskFlagsError(f"MaskFlags inválido: {value!r}")
    if isinstance(value, int):
        flags = value
    elif isinstance(value, float) and value.is_integer():
        # Planilha exporta número como 242.0 no JSON.
        flags = int(value)
    else:
        text = _excel_text_marker(str(value).strip())
        try:
            if _is_scientific(text):
                # Planilha grava float em notação científica
                # ("2.42E+02" = 242): sem isto o "e" caía no
                # caminho hex e recusava a exportação inteira
                # (ou, pior, lia outro número). Não inteiro
                # ("2.425E+02") recusa nomeado como inválido.
                number = float(text.replace(",", "."))
                if not number.is_integer():
                    raise ValueError(text)
                flags = int(number)
            elif _radix_value(text) is not None:
                # Octal/binário de ferramenta ("0o362",
                # "&B11110010", "%11110010", "362o"): mesma
                # família do "0b"/"&H" já aceitos.
                flags = _radix_value(text)
            elif (text[:1] in ("#", "$")
                    or text.casefold().startswith("&h")
                    or text.casefold().endswith("h")) \
                    and _hex_digits(text) is not None:
                # Mesma notação hex de ferramenta/assembly/cor
                # do hash ("#F2", "$F2", "&HF2", "F2h"): o "#"
                # recusava a exportação inteira como inválido.
                flags = int(_hex_digits(text), 16)
            elif text.casefold().startswith("0b"):
                # Forma binária de ferramenta de flags: sem isto
                # "0b11110010" caía no caminho hex (tem "b") e
                # virava um número gigante fora de 0-255.
                flags = int(text, 2)
            elif text.replace(".", "", 1).isdigit() \
                    and "." in text and float(text).is_integer():
                flags = int(float(text))
            elif text.replace(",", "", 1).isdigit() \
                    and "," in text \
                    and float(text.replace(",", ".")).is_integer():
                # Excel pt-BR grava o float com vírgula decimal
                # ("242,0") no CSV delimitado por ";".
                flags = int(float(text.replace(",", ".")))
            else:
                # Valor isolado só com dígitos é decimal ("192" =
                # 0xC0); numa coluna hex (algum valor com letra ou
                # 0x), o mesmo texto é hex ("10" = 0x10, não dez) —
                # ler decimal ali deslocava os bits e falsificava
                # um mapeamento perfeito da tabela exportada.
                flags = int(text, 16) \
                    if hex_column or _is_hex_form(text) else int(text)
        except ValueError as exc:
            # Repr truncado: valor com milhares de dígitos não
            # pode inundar o erro (nem vazar a chave vizinha).
            shown = repr(value)
            if len(shown) > 40:
                shown = shown[:37] + "..."
            raise MaskFlagsError(
                f"MaskFlags inválido: {shown}") from exc
    if not 0 <= flags <= 0xFF:
        # Formatar inteiro gigante (0xFFF... com 6000 dígitos)
        # estoura o limite de conversão int->str do Python e
        # vazava ValueError cru no lugar da recusa nomeada.
        shown = str(flags) if flags.bit_length() <= 64 \
            else f"inteiro de {flags.bit_length()} bits"
        raise MaskFlagsError(f"MaskFlags fora de 0-255: {shown}")
    return flags


def _scalar_text(value, *, texture: bool = False) -> str:
    """Texto de chave/textura: só escalar de exportação.

    Objeto/lista aninhados, ``true`` e ``Infinity`` num slot
    viravam o texto ``"{'x': 1}"``/``"True"``/``"inf"`` via
    ``str()`` e contavam como textura presente (ou peça
    fantasma, na chave), corrompendo a correlação em
    silêncio. Ausência legítima segue: ``None``/``False``/
    NaN em textura é slot vazio (``_is_zero`` já tratava
    ``False``/NaN assim, mas o ``str()`` aqui os convertia
    antes). Float inteiro de planilha normaliza p/ inteiro
    (``123.0`` é a mesma peça/hash que ``123``, não
    ``"123.0"``). Surrogate solto (JSON ``\\ud800``) recusado:
    quebra qualquer escrita UTF-8 do relatório depois.
    """
    if value is None or value is False:
        if texture:
            return ""
        raise MaskFlagsError("Chave vazia ou faltante.")
    if isinstance(value, bool) or not isinstance(
            value, (str, int, float)):
        raise MaskFlagsError(
            "Chave ou textura não escalar na exportação "
            "(objeto/lista/booleano em campo de hash).")
    if isinstance(value, float):
        if math.isnan(value):
            if texture:
                return ""
            raise MaskFlagsError("Chave vazia ou faltante.")
        if math.isinf(value) or not value.is_integer():
            raise MaskFlagsError(
                "Chave ou textura não inteira na exportação "
                "(campo de hash corrompido).")
        value = int(value)
    if isinstance(value, int):
        # Hash exportado como número (JSON/SQLite/Lua 0x…):
        # o inteiro é o valor do hash, não a forma decimal
        # dele — str(11206861) gravava "11206861", que não
        # casa com a mesma peça em hex ("AB00CD") e ainda
        # colide com a peça hex 11206861. A forma canônica
        # é o hex do valor. Negativo é hash com sinal sem
        # largura declarada (32 ou 64 bits?): recusar
        # nomeado em vez de peça fantasma "-1".
        if value < 0:
            raise MaskFlagsError(
                "Chave ou textura negativa na exportação "
                "(hash com sinal sem largura declarada).")
        return format(value, "X")
    text = str(value).strip()
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise MaskFlagsError(
            "Chave ou textura com surrogate solto "
            "(exportação corrompida).")
    return text


def make_row(key, mask_flags, mask_textures) -> Row:
    if isinstance(mask_textures, (str, bytes, dict)):
        raise MaskFlagsError(
            "MaskTextures não é lista de 5 slots na exportação.")
    textures = tuple(_scalar_text(t, texture=True)
                     for t in mask_textures)
    key_text = _scalar_text(key)
    if len(textures) != 5:
        raise MaskFlagsError(
            f"{key_text}: esperados 5 MaskTextures, "
            f"recebidos {len(textures)}")
    if not key_text or key_text.lower() in MISSING_VALUES:
        # Chave faltante (NaN de merge/exportação) viraria a
        # peça "nan": recusa nomeada, nunca linha fantasma.
        raise MaskFlagsError("Chave vazia ou faltante.")
    if any((ord(c) < 0x20 and c not in "\t\r\n")
           or ord(c) == 0x7F
           for c in key_text + "".join(textures)):
        # NUL/controle em chave ou textura é byte corrompido
        # (o csv aceita NUL na célula); sem recusar, viraria
        # peça fantasma que nunca correlaciona.
        raise MaskFlagsError(
            "Chave ou textura com caractere de controle "
            "(exportação corrompida).")
    return Row(key_text, parse_flags(mask_flags), textures)


# Cabeçalhos de exportação variam por ferramenta/planilha:
# "key,mask_flags,mask_textures", "Key,MaskFlags,MaskTextures"
# e o CSV do Excel pt-BR (delimitador ";", texturas separadas
# por "|" ou ",") são a mesma tabela. BOM de arquivo salvo no
# Windows também: sem tratar, a leitura morria com KeyError
# (CSV) ou devolvia zero linhas em silêncio (JSON).
_COLUMN_ALIASES = {"key": "key", "id": "key", "hash": "key",
                   "garmentkey": "key", "chave": "key",
                   "peca": "key",
                   "maskflags": "mask_flags",
                   "maskflagshex": "mask_flags",
                   "flags": "mask_flags",
                   "flagshex": "mask_flags",
                   "masktextures": "mask_textures",
                   # dBase trunca nome de campo em 10:
                   # MASK_TEXTU é mask_textures cortado.
                   "masktextu": "mask_textures",
                   "masktexture": "mask_textures",
                   "textures": "mask_textures",
                   "texturas": "mask_textures",
                   "mascaras": "mask_textures"}


def _squash_name(name) -> str:
    # "Peça", "Máscaras", "mask_flags_hex" e "MaskFlagsHex" são
    # o mesmo cabeçalho: sem acento/caixa/separador.
    decomposed = unicodedata.normalize("NFKD", str(name))
    plain = "".join(c for c in decomposed
                    if not unicodedata.combining(c))
    return "".join(c for c in unicodedata.normalize(
        "NFKC", plain).casefold() if c.isalnum())


def _normalize_record(record: dict) -> tuple:
    fields = {}
    slot_columns: dict[int, object] = {}
    for name, value in record.items():
        squashed = _squash_name(name)
        canonical = _COLUMN_ALIASES.get(squashed)
        if canonical is None:
            # Tabela com uma coluna por slot ("MaskTexture0"…
            # "MaskTexture4", "texture_0"…) é a mesma exportação;
            # sem isto ela morria como "mask_textures ausente".
            # Ferramenta/UI que numera os slots de 1 a 5
            # ("MaskTexture1"…"MaskTexture5") também: o conjunto
            # completo 1-5 é inequívoco e desloca p/ 0-4 abaixo;
            # parcial ou misto (0-5) segue recusando, porque aí
            # "MaskTexture1" pode ser o slot 0 ou o slot 1.
            for prefix in ("masktextures", "masktexture",
                           "texture", "slot"):
                suffix = squashed.removeprefix(prefix)
                if squashed.startswith(prefix) \
                        and suffix in ("0", "1", "2", "3", "4", "5"):
                    slot = int(suffix)
                    if slot in slot_columns:
                        raise MaskFlagsError(
                            "Coluna duplicada na exportação: "
                            f"mask_texture_{slot}")
                    slot_columns[slot] = value
                    break
            continue
        if canonical in fields:
            raise MaskFlagsError(
                f"Coluna duplicada na exportação: {canonical}")
        fields[canonical] = value
    if slot_columns:
        if "mask_textures" in fields:
            raise MaskFlagsError(
                "Exportação com mask_textures e colunas por slot "
                "ao mesmo tempo: forma ambígua.")
        if sorted(slot_columns) == [1, 2, 3, 4, 5]:
            slot_columns = {s - 1: v
                            for s, v in slot_columns.items()}
        if sorted(slot_columns) != [0, 1, 2, 3, 4]:
            raise MaskFlagsError(
                "Colunas por slot incompletas na exportação: "
                f"slots {sorted(slot_columns)} (esperados 0-4 "
                "ou 1-5).")
        fields["mask_textures"] = [slot_columns[s] for s in range(5)]
    missing = [c for c in ("key", "mask_flags", "mask_textures")
               if c not in fields]
    if missing:
        raise MaskFlagsError(
            "Colunas ausentes na exportação: " + ", ".join(missing)
            + " (esperadas key, mask_flags, mask_textures).")
    textures = fields["mask_textures"]
    if isinstance(textures, dict):
        # JSON com {"0": …, "4": …} (ou "slot0"…"slot4",
        # "mask_texture_0"…) por slot; conjunto completo
        # 1-5 é a numeração 1-based da mesma tabela.
        by_slot = {}
        for name, value in textures.items():
            squashed = _squash_name(name)
            for prefix in ("masktextures", "masktexture",
                           "texture", "slot", ""):
                suffix = squashed.removeprefix(prefix)
                if suffix in ("0", "1", "2", "3", "4", "5"):
                    slot = int(suffix)
                    break
            else:
                raise MaskFlagsError(
                    "mask_textures por slot com chave "
                    f"desconhecida: {name!r} (esperadas 0-4 "
                    "ou 1-5).")
            if slot in by_slot:
                raise MaskFlagsError(
                    "mask_textures por slot duplicado: "
                    f"slot {slot}.")
            by_slot[slot] = value
        if sorted(by_slot) == [1, 2, 3, 4, 5]:
            by_slot = {s - 1: v for s, v in by_slot.items()}
        if sorted(by_slot) != [0, 1, 2, 3, 4]:
            raise MaskFlagsError(
                "mask_textures por slot incompleto: "
                f"slots {sorted(by_slot)} (esperados 0-4 "
                "ou 1-5).")
        textures = [by_slot[s] for s in range(5)]
    if isinstance(textures, str) and textures.strip()[:1] in "[(":
        # Célula-lista: pandas to_csv de coluna-lista grava
        # "['0', ..., 'PRINT']" e JSON aninhado grava
        # '["0", ..., "PRINT"]'. Sem isto o split por vírgula
        # carregava hashes corrompidos ("[\"0\"", "\"PRINT\"]")
        # em silêncio — presença certa, identidade errada.
        cell = textures.strip()
        try:
            parsed_cell = json.loads(cell)
        except json.JSONDecodeError:
            try:
                parsed_cell = ast.literal_eval(cell)
            except (SyntaxError, ValueError) as exc:
                raise MaskFlagsError(
                    "mask_textures como lista ilegível na "
                    "exportação.") from exc
        if not isinstance(parsed_cell, (list, tuple)) or any(
                isinstance(v, (list, tuple, dict))
                for v in parsed_cell):
            raise MaskFlagsError(
                "mask_textures como lista deve ter 5 valores "
                "simples (slots 0-4).")
        textures = list(parsed_cell)
    if not isinstance(textures, list):
        textures = [part.strip() for part in
                    str(textures).replace("|", ";")
                    .replace(",", ";").split(";")]
        if len(textures) == 1:
            # Célula com hashes separados por espaço ou "/":
            # só aceita se der exatamente os 5 slots (hash
            # agrupado com espaço não vira lista por engano).
            spaced = re.split(r"[\s/]+", textures[0].strip())
            if len(spaced) == 5:
                textures = spaced
    return fields["key"], fields["mask_flags"], textures


def _is_column_name(name) -> bool:
    squashed = _squash_name(name)
    if squashed in _COLUMN_ALIASES:
        return True
    return any(squashed.startswith(prefix)
               and squashed.removeprefix(prefix)
               in ("0", "1", "2", "3", "4", "5")
               for prefix in ("masktextures", "masktexture",
                              "texture", "slot"))


def _recognized_columns(line: str, delimiter: str) -> set:
    """Colunas MaskFlags reconhecidas numa linha de CSV.

    Título de planilha ("Tabela MaskFlags") reconhece uma só;
    cabeçalho de verdade reconhece pelo menos duas, incluindo
    mask_flags — é o que separa preâmbulo de tabela.
    """
    cells = next(csv.reader(io.StringIO(line),
                            delimiter=delimiter), [])
    recognized = set()
    for cell in cells:
        squashed = _squash_name(cell)
        canonical = _COLUMN_ALIASES.get(squashed)
        if canonical is not None:
            recognized.add(canonical)
        elif _is_column_name(cell):
            recognized.add("mask_textures")
    return recognized


def _positional_record(values) -> dict:
    # Exportação posicional sem nomes de coluna (pandas
    # header=False / orient="values"), na ordem documentada:
    # key, mask_flags, mask_textures — ou key, mask_flags e
    # os 5 slots separados (7 valores). Qualquer outra
    # largura é ambígua: recusa, nunca adivinha a ordem.
    values = list(values)
    if len(values) == 3:
        return {"key": values[0], "mask_flags": values[1],
                "mask_textures": values[2]}
    if len(values) == 7:
        record = {"key": values[0], "mask_flags": values[1]}
        record.update({f"mask_texture_{slot}": values[2 + slot]
                       for slot in range(5)})
        return record
    raise MaskFlagsError(
        "Exportação posicional com largura "
        f"{len(values)} (esperadas 3 ou 7 colunas: key, "
        "mask_flags, mask_textures ou os 5 slots).")


def _same_hash(inner, key) -> bool:
    # Índice "AB00CD" com campo interno numérico 11206861 é
    # a mesma peça (o inteiro é o valor do hash); comparar
    # str() recusava a exportação como divergente. Inválido
    # não casa aqui e recusa nomeado depois, em make_row.
    try:
        return _canonical_key(_scalar_text(inner)) == \
            _canonical_key(str(key))
    except MaskFlagsError:
        return False


def _json_records(parsed) -> list[dict]:
    if isinstance(parsed, dict):
        if isinstance(parsed.get("columns"), list) \
                and isinstance(parsed.get("data"), list):
            # pandas orient="split": {"columns": [...],
            # "index": [...], "data": [[...], ...]}. Sem isto
            # o embrulho "data" era lido como lista de objetos
            # e a exportação morria no erro genérico.
            columns = parsed["columns"]
            if len(set(map(str, columns))) != len(columns):
                raise MaskFlagsError(
                    "JSON split com coluna duplicada.")
            records = []
            for row in parsed["data"]:
                if not isinstance(row, list) \
                        or len(row) != len(columns):
                    raise MaskFlagsError(
                        "JSON split com linha de largura "
                        "diferente das colunas.")
                records.append(dict(zip(columns, row)))
            return records
        if parsed and all(isinstance(v, dict)
                          for v in parsed.values()) \
                and all(_is_column_name(name) for name in parsed):
            # pandas orient="columns": {"key": {"0": ...},
            # "mask_flags": {"0": ...}, ...} — coluna por
            # fora, índice por dentro. Sem isto era lido como
            # dump indexado pela chave ("key" virava peça).
            index = list(next(iter(parsed.values())))
            if any(set(column) != set(index)
                   for column in parsed.values()):
                raise MaskFlagsError(
                    "JSON por colunas com índices divergentes "
                    "entre colunas.")
            return [{name: column[i] for name, column
                     in parsed.items()} for i in index]
        wrapped = next((parsed[name] for name in
                        ("rows", "data", "items", "records", "results")
                        if isinstance(parsed.get(name), list)), None)
        if wrapped is not None:
            parsed = wrapped
        elif any(_squash_name(name) in _COLUMN_ALIASES
                 for name in parsed):
            parsed = [parsed]  # objeto único, sem lista
        elif parsed and all(isinstance(v, dict)
                            for v in parsed.values()):
            if all(re.fullmatch(r"-?\d+", str(name))
                   for name in parsed) and all(
                    any(_squash_name(name)
                        in ("key", "id", "hash", "chave")
                        for name in value)
                    for value in parsed.values()):
                # pandas orient="index": {"0": {key, ...}, ...}
                # — o índice de fora é o número da linha, não a
                # chave da peça (que vem dentro). Sem isto era
                # recusado como dump indexado divergente. Índice
                # não inteiro divergindo do campo interno segue
                # recusado abaixo: aí é ambíguo de verdade.
                return [parsed[name] for name in
                        sorted(parsed, key=lambda n: int(n))]
            # Dump indexado pela chave: {"780E8D12": {...}, ...};
            # a chave do índice é a da peça. Divergência entre
            # índice e campo interno é ambígua: recusa.
            records = []
            for key, value in parsed.items():
                inner = next((v for name, v in value.items()
                              if _squash_name(name)
                              in ("key", "id", "hash", "chave")),
                             None)
                if inner is not None and not _same_hash(inner, key):
                    raise MaskFlagsError(
                        "JSON indexado com chave interna "
                        "divergente do índice.")
                records.append({**value, "key": key})
            return records
    if isinstance(parsed, list) and parsed and all(
            isinstance(d, list) for d in parsed):
        # pandas orient="values": [[key, flags, textures],
        # ...] (ou 7 valores com os slots separados).
        return [_positional_record(d) for d in parsed]
    if not isinstance(parsed, list) or not all(
            isinstance(d, dict) for d in parsed):
        raise MaskFlagsError(
            "JSON esperado: lista de objetos com key, "
            "mask_flags e mask_textures.")
    return parsed


def decode_export(raw: bytes) -> str:
    """Bytes da exportação local -> texto.

    Excel pt-BR salva "texto Unicode" em UTF-16 e CSV comum em
    Windows-1252 (cabeçalho "Peça"/"Máscaras" com acento):
    abrir como UTF-8 morria com UnicodeDecodeError cru antes
    de qualquer validação nomeada.
    """
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return raw.decode("utf-16")
        except UnicodeDecodeError:
            # UTF-16 truncado (comprimento ímpar, surrogate
            # solto no fim) vazava UnicodeDecodeError cru.
            raise MaskFlagsError(
                "Exportação UTF-16 truncada ou corrompida: "
                "salve de novo como UTF-8 ou CSV.") from None
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    try:
        return raw.decode("cp1252")
    except UnicodeDecodeError:
        # Bytes indefinidos no cp1252 (0x81, 0x8D, 0x8F,
        # 0x90, 0x9D) vazavam UnicodeDecodeError cru em
        # arquivo binário/corrompido.
        raise MaskFlagsError(
            "Exportação com bytes ilegíveis (não é UTF-8, "
            "UTF-16 nem Windows-1252 válido).") from None


def _sheet_loads(candidate: str) -> bool:
    try:
        load_rows(candidate)
    except MaskFlagsError:
        return False
    return True


def _pick_sheet_csv(candidates: list[str],
                    hidden: list[str] | None = None) -> str:
    """CSV da aba/tabela que contém a tabela MaskFlags.

    Pasta de trabalho real costuma ter capa/instruções antes
    dos dados ("Leia-me" na 1ª aba): ler só a primeira aba
    derrubava a exportação inteira como "sem cabeçalho
    reconhecido", mesmo com a tabela válida na aba seguinte.
    Prefere aba com cabeçalho reconhecido que carrega pelo
    caminho validado; depois aba posicional que carrega.
    Duas abas válidas no mesmo nível são ambíguas de verdade:
    recusa nomeada em vez de escolher uma calada. Nenhuma
    carregável devolve a primeira, p/ o erro nomeado original.
    Aba oculta (rascunho/auxiliar escondido pelo titular) não
    cria ambiguidade com a visível nem é escolhida havendo
    visível carregável; só entra se nenhuma visível carregar.
    """
    visible = list(dict.fromkeys(candidates))
    if hidden and not any(_sheet_loads(c) for c in visible):
        return _pick_sheet_csv(hidden)
    unique = visible
    if len(unique) == 1:
        return unique[0]
    tiers: list[list[str]] = [[], []]
    for candidate in unique:
        try:
            load_rows(candidate)
        except MaskFlagsError:
            continue
        has_header = any(
            _is_column_name(cell)
            for row in csv.reader(io.StringIO(candidate))
            for cell in row)
        tiers[0 if has_header else 1].append(candidate)
    for tier in tiers:
        if len(tier) > 1:
            raise MaskFlagsError(
                "Planilha com mais de uma aba/tabela válida "
                "MaskFlags: forma ambígua, deixe só a tabela "
                "de dados.")
        if tier:
            return tier[0]
    return unique[0]


def _xlsx_to_csv(raw: bytes) -> str:
    """Planilha de dados de um .xlsx -> CSV (só stdlib).

    Exportar do Excel/LibreOffice no formato nativo é o caminho
    mais provável do titular; sem isto o ZIP binário caía no
    decode cp1252 e morria com erro obscuro. As células viram
    texto e o CSV resultante passa pelo mesmo caminho validado
    (cabeçalho ou posicional), sem afrouxar portão nenhum.
    Aba de capa antes dos dados é pulada (_pick_sheet_csv).
    """
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile as exc:
        raise MaskFlagsError(
            "Arquivo ZIP inválido (esperado .xlsx, JSON ou CSV)."
        ) from exc
    if sum(info.file_size for info in archive.infolist()) \
            > 64 * 1024 * 1024:
        raise MaskFlagsError("Planilha .xlsx grande demais.")
    names = set(archive.namelist())
    if "xl/workbook.xml" not in names:
        raise MaskFlagsError(
            "ZIP sem xl/workbook.xml: não é um .xlsx.")
    try:
        workbook = ElementTree.fromstring(
            archive.read("xl/workbook.xml"))
        rels = ElementTree.fromstring(
            archive.read("xl/_rels/workbook.xml.rels"))
    except (KeyError, ElementTree.ParseError) as exc:
        raise MaskFlagsError(
            ".xlsx com workbook ilegível.") from exc
    targets = {rel.get("Id"): rel.get("Target", "")
               for rel in rels}
    sheet_targets = []
    for sheet in workbook.iter():
        if not sheet.tag.endswith("}sheet"):
            continue
        rel_id = next((value for name, value
                       in sheet.attrib.items()
                       if name.endswith("}id")), None)
        target = targets.get(rel_id, "").lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        # state="hidden"/"veryHidden": rascunho escondido não
        # compete com a aba visível de dados.
        is_hidden = sheet.get("state") in ("hidden",
                                           "veryHidden")
        if target in names and target not in [
                known for known, _ in sheet_targets]:
            sheet_targets.append((target, is_hidden))
    if not sheet_targets:
        raise MaskFlagsError(
            ".xlsx sem a primeira planilha referenciada.")
    shared = []
    if "xl/sharedStrings.xml" in names:
        try:
            strings = ElementTree.fromstring(
                archive.read("xl/sharedStrings.xml"))
        except ElementTree.ParseError as exc:
            raise MaskFlagsError(
                ".xlsx com sharedStrings ilegível.") from exc
        shared = ["".join(node.text or "" for node in item.iter()
                          if node.tag.endswith("}t"))
                  for item in strings
                  if item.tag.endswith("}si")]
    candidates, hidden_candidates = [], []
    for target, is_hidden in sheet_targets:
        try:
            worksheet = ElementTree.fromstring(
                archive.read(target))
        except ElementTree.ParseError as exc:
            raise MaskFlagsError(
                ".xlsx com planilha ilegível.") from exc
        rows = _xlsx_sheet_rows(worksheet, shared)
        if rows:
            buffer = io.StringIO()
            csv.writer(buffer).writerows(rows)
            (hidden_candidates if is_hidden
             else candidates).append(buffer.getvalue())
    if not candidates and not hidden_candidates:
        raise MaskFlagsError("Planilha .xlsx sem linhas.")
    return _pick_sheet_csv(candidates, hidden_candidates)


def _xlsx_sheet_rows(worksheet, shared) -> list[list[str]]:
    rows = []
    for row in worksheet.iter():
        if not row.tag.endswith("}row"):
            continue
        cells = {}
        for cell in row:
            if not cell.tag.endswith("}c"):
                continue
            letters = re.match(r"[A-Z]+", cell.get("r", ""))
            if not letters:
                continue
            column = 0
            for letter in letters.group():
                column = column * 26 + ord(letter) - 64
            kind = cell.get("t", "n")
            value = next((node.text or "" for node in cell
                          if node.tag.endswith("}v")), "")
            if kind == "s":
                try:
                    value = shared[int(value)]
                except (ValueError, IndexError) as exc:
                    raise MaskFlagsError(
                        ".xlsx com índice de texto compartilhado "
                        "inválido.") from exc
            elif kind == "inlineStr":
                value = "".join(
                    node.text or "" for node in cell.iter()
                    if node.tag.endswith("}t"))
            cells[column - 1] = value
        if cells:
            rows.append([cells.get(index, "")
                         for index in range(max(cells) + 1)])
    return [row for row in rows
            if any(cell.strip() for cell in row)]


def _ods_to_csv(raw: bytes) -> str:
    """Tabela de dados de um .ods -> CSV (só stdlib).

    O LibreOffice Calc grava .ods por padrão: sem isto o ZIP
    caía no erro "não é um .xlsx" e a exportação nativa dele
    morria, mesmo com o .xlsx do mesmo programa carregando.
    As células viram texto e o CSV resultante passa pelo
    mesmo caminho validado, sem afrouxar portão nenhum.
    """
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile as exc:
        raise MaskFlagsError(
            "Arquivo ZIP inválido (esperado .xlsx, .ods, "
            "JSON ou CSV).") from exc
    if sum(info.file_size for info in archive.infolist()) \
            > 64 * 1024 * 1024:
        raise MaskFlagsError("Planilha .ods grande demais.")
    names = set(archive.namelist())
    if "content.xml" not in names:
        raise MaskFlagsError(
            "ZIP sem content.xml: não é um .ods.")
    if "mimetype" in names:
        mime = archive.read("mimetype").decode(
            "utf-8", "replace").strip()
        if mime != "application/vnd.oasis.opendocument" \
                ".spreadsheet":
            raise MaskFlagsError(
                "Documento OpenDocument que não é planilha "
                ".ods.")
    try:
        content = ElementTree.fromstring(
            archive.read("content.xml"))
    except ElementTree.ParseError as exc:
        raise MaskFlagsError(
            ".ods com content.xml ilegível.") from exc

    def attr(element, suffix):
        return next((value for name, value
                     in element.attrib.items()
                     if name.endswith(suffix)), None)

    def repeat(element, suffix):
        try:
            return max(1, int(attr(element, suffix) or 1))
        except ValueError:
            return 1

    # Só tabelas de topo (filhas de office:spreadsheet): tabela
    # aninhada já entra nas linhas da mãe e viraria candidata
    # duplicada/ambígua. Capa antes dos dados é pulada depois
    # (_pick_sheet_csv), como no .xlsx.
    spreadsheet = next((el for el in content.iter()
                        if el.tag.endswith("}spreadsheet")), None)
    tables = [el for el in (spreadsheet if spreadsheet is not None
                            else content)
              if el.tag.endswith("}table")]
    if not tables:
        tables = [el for el in content.iter()
                  if el.tag.endswith("}table")]
    # Tabela oculta no Calc: estilo com table:display="false"
    # referenciado pelo table:style-name da tabela.
    hidden_styles = {
        attr(style, "}name")
        for style in content.iter()
        if style.tag.endswith("}style")
        and any(child.tag.endswith("}table-properties")
                and attr(child, "}display") == "false"
                for child in style)}
    candidates, hidden_candidates = [], []
    for table in tables:
        rows = []
        for row in table.iter():
            if not row.tag.endswith("}table-row"):
                continue
            cells = []
            for cell in row:
                if not cell.tag.endswith(
                        ("}table-cell", "}covered-table-cell")):
                    continue
                if cell.tag.endswith("}covered-table-cell"):
                    value = ""
                elif attr(cell, "}value-type") == "float" \
                        and attr(cell, "}value") is not None:
                    # Valor canônico (ponto decimal), não o
                    # texto formatado pt-BR ("242,00").
                    value = attr(cell, "}value")
                else:
                    value = "\n".join(
                        "".join(paragraph.itertext())
                        for paragraph in cell.iter()
                        if paragraph.tag.endswith("}p"))
                copies = repeat(cell, "}number-columns-repeated")
                if not value.strip():
                    # O Calc grava repetições enormes de células
                    # vazias à direita; uma basta (o CSV apara).
                    copies = 1
                elif copies > 64:
                    raise MaskFlagsError(
                        ".ods com célula repetida demais.")
                cells.extend([value] * copies)
            while cells and not cells[-1].strip():
                cells.pop()
            if not cells:
                continue
            copies = repeat(row, "}number-rows-repeated")
            if len(rows) + copies > 200_000:
                raise MaskFlagsError(
                    ".ods com linhas repetidas demais.")
            rows.extend([cells] * copies)
        if rows:
            buffer = io.StringIO()
            csv.writer(buffer).writerows(rows)
            (hidden_candidates
             if attr(table, "}style-name") in hidden_styles
             else candidates).append(buffer.getvalue())
    if not candidates and not hidden_candidates:
        raise MaskFlagsError("Planilha .ods sem linhas.")
    return _pick_sheet_csv(candidates, hidden_candidates)


def _spreadsheet_to_csv(raw: bytes) -> str:
    """ZIP de planilha (.xlsx ou .ods) -> CSV, pelo conteúdo."""
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names = set(archive.namelist())
    except zipfile.BadZipFile as exc:
        raise MaskFlagsError(
            "Arquivo ZIP inválido (esperado .xlsx, .ods, "
            "JSON ou CSV).") from exc
    if "xl/workbook.xml" in names:
        return _xlsx_to_csv(raw)
    if "content.xml" in names:
        return _ods_to_csv(raw)
    raise MaskFlagsError(
        "ZIP sem xl/workbook.xml nem content.xml: não é "
        ".xlsx nem .ods.")


def _json_no_duplicate_keys(pairs):
    # Chave JSON repetida no mesmo objeto ("key" duas vezes, ou
    # a mesma peça duas vezes no dump indexado) é forma
    # ambígua: o parser padrão fica com a última em silêncio e
    # a exportação carrega com identidade/flags trocados, sem
    # aviso — o mesmo defeito da coluna alias duplicada, que
    # já recusava. O nome da chave não entra no erro: no dump
    # indexado ela é a chave da peça.
    result = {}
    for name, value in pairs:
        if name in result:
            raise MaskFlagsError(
                "Chave JSON duplicada na exportação "
                "(forma ambígua).")
        result[name] = value
    return result


def _markdown_table_csv(lines: list[str]) -> str | None:
    """Tabela Markdown (cópia de documento/issue) -> CSV.

    A linha separadora (``|---|---|``) caía no caminho CSV por
    ``|`` como linha de dados e a exportação inteira morria com
    ``MaskFlags inválido: '---'``, mesmo com cabeçalho e dados
    válidos. Só converte com cabeçalho reconhecido (≥2 colunas,
    incluindo mask_flags) seguido de separadora com o mesmo
    número de células; o CSV resultante passa pelo caminho
    validado, sem afrouxar portão nenhum. ``\\|`` escapado é
    conteúdo da célula (texturas separadas por ``|``), não
    delimitador. Linha de dados com largura errada segue para
    o erro nomeado de colunas do caminho CSV.
    """
    def cells(line: str) -> list[str]:
        placeholder = "\x00"
        parts = line.strip().replace("\\|", placeholder).split("|")
        if parts and not parts[0].strip():
            parts = parts[1:]
        if parts and not parts[-1].strip():
            parts = parts[:-1]
        return [part.strip().replace(placeholder, "|")
                for part in parts]

    def is_separator(line: str, width: int) -> bool:
        parts = cells(line)
        return len(parts) == width and all(
            re.fullmatch(r":?-+:?", part) for part in parts)

    for index in range(len(lines) - 1):
        if "|" not in lines[index]:
            continue
        header = cells(lines[index])
        recognized = {_COLUMN_ALIASES.get(_squash_name(cell))
                      for cell in header}
        recognized.discard(None)
        if any(_is_column_name(cell) for cell in header):
            recognized.add("mask_textures")
        if len(recognized) < 2 or "mask_flags" not in recognized:
            continue
        if not is_separator(lines[index + 1], len(header)):
            continue
        rows = [header]
        for line in lines[index + 2:]:
            if not line.strip():
                continue
            if "|" not in line:
                # Texto fora da tabela após os dados: mantém a
                # linha p/ o caminho CSV recusar nomeado, em vez
                # de descartar conteúdo calado.
                rows.append([line.strip()])
                continue
            if is_separator(line, len(header)):
                # Separadora repetida de tabelas concatenadas; o
                # cabeçalho repetido já é pulado no caminho CSV.
                continue
            rows.append(cells(line))
        buffer = io.StringIO()
        csv.writer(buffer).writerows(rows)
        return buffer.getvalue()
    return None


def _html_table_csvs(text: str) -> list[tuple[bool, str]]:
    """Tabelas HTML (cópia de ferramenta web, ``pandas.to_html``,
    Excel "salvar como página") -> CSVs (oculta?, csv).

    A marcação caía no caminho CSV e a exportação inteira morria
    como "sem cabeçalho reconhecido", mesmo com cabeçalho e dados
    válidos. Só o texto das células entra (entidades decodificadas
    pelo parser, ``<br>`` como separador ``;`` das texturas);
    script/style são ignorados e o CSV resultante passa pelo
    caminho validado, sem afrouxar portão nenhum. Tabela oculta
    (``display:none``/``hidden``) é rascunho, como a aba oculta
    da planilha: só entra se nenhuma visível carregar.
    """
    class Tables(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.tables = []      # (hidden, rows)
            self._stack = []      # tabelas abertas (aninhadas)
            self._skip = 0        # dentro de script/style

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag in ("script", "style"):
                self._skip += 1
            elif tag == "table":
                style = (attrs.get("style") or "").replace(
                    " ", "").casefold()
                hidden = "hidden" in attrs \
                    or "display:none" in style \
                    or "visibility:hidden" in style
                self._stack.append([hidden, [], None, None])
            elif self._stack and not self._skip:
                top = self._stack[-1]
                if tag == "tr":
                    top[2] = []
                elif tag in ("td", "th") and top[2] is not None:
                    top[3] = []
                elif tag == "br" and top[3] is not None:
                    top[3].append(";")

        def handle_endtag(self, tag):
            if tag in ("script", "style") and self._skip:
                self._skip -= 1
            elif tag == "table" and self._stack:
                hidden, rows, _, _ = self._stack.pop()
                self.tables.append((hidden, rows))
            elif self._stack and not self._skip:
                top = self._stack[-1]
                if tag in ("td", "th") and top[3] is not None \
                        and top[2] is not None:
                    top[2].append(" ".join(
                        "".join(top[3]).split()))
                    top[3] = None
                elif tag == "tr" and top[2] is not None:
                    if any(cell for cell in top[2]):
                        top[1].append(top[2])
                    top[2] = None

        def handle_data(self, data):
            if self._stack and not self._skip \
                    and self._stack[-1][3] is not None:
                self._stack[-1][3].append(data)

    parser = Tables()
    parser.feed(text)
    parser.close()
    csvs = []
    for hidden, rows in parser.tables:
        if not rows:
            continue
        buffer = io.StringIO()
        csv.writer(buffer).writerows(rows)
        csvs.append((hidden, buffer.getvalue()))
    return csvs


def _xml_local(tag) -> str:
    return str(tag).rsplit("}", 1)[-1].rsplit(":", 1)[-1]


def _xml_records(text: str) -> list[dict] | str:
    """Exportação XML -> registros (ou CSV, no SpreadsheetML).

    ``pandas.to_xml``, ferramenta que grava
    ``<records><record><key>…`` e o "salvar como XML" do
    Excel (SpreadsheetML ``Workbook/Table/Row/Cell``) caíam
    no caminho CSV e a exportação inteira morria como "sem
    cabeçalho reconhecido", mesmo com dados válidos. Campo
    pode vir como elemento filho ou atributo, e
    ``mask_textures`` como lista de itens/slots; os registros
    passam por ``_normalize_record`` e o SpreadsheetML pelo
    caminho CSV validado, sem afrouxar portão nenhum. Campo
    repetido no mesmo registro recusa (não fica o último em
    silêncio) e ``DOCTYPE`` com entidade recusa nomeado.
    """
    if re.search(r"<!DOCTYPE[^>]*\[", text, re.IGNORECASE):
        raise MaskFlagsError(
            "XML com DOCTYPE/entidades não suportado: "
            "exporte sem DTD.")
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError as exc:
        raise MaskFlagsError("XML inválido na exportação.") \
            from exc
    # SpreadsheetML (Excel 2003 XML): cada Table é uma aba.
    tables = [el for el in root.iter()
              if _xml_local(el.tag) == "Table"]
    if tables and _xml_local(root.tag) == "Workbook":
        csvs = []
        for table in tables:
            rows = []
            for row_el in table:
                if _xml_local(row_el.tag) != "Row":
                    continue
                cells: list[str] = []
                for cell_el in row_el:
                    if _xml_local(cell_el.tag) != "Cell":
                        continue
                    # ss:Index pula colunas vazias omitidas.
                    index = next(
                        (v for name, v in cell_el.attrib.items()
                         if _xml_local(name) == "Index"), None)
                    if index is not None and index.isdigit():
                        cells.extend(
                            [""] * max(0, int(index) - 1
                                       - len(cells)))
                    data = next(
                        (child for child in cell_el
                         if _xml_local(child.tag) == "Data"),
                        None)
                    cells.append(
                        "".join(data.itertext()).strip()
                        if data is not None else "")
                if any(cells):
                    rows.append(cells)
            if rows:
                buffer = io.StringIO()
                csv.writer(buffer).writerows(rows)
                csvs.append(buffer.getvalue())
        if not csvs:
            raise MaskFlagsError(
                "XML SpreadsheetML sem tabela de dados.")
        return _pick_sheet_csv(csvs)

    def field_value(element):
        children = list(element)
        if not children:
            return (element.text or "").strip()
        # <mask_textures><slot0>A</slot0>… ou <item>A</item>…:
        # dict por slot quando os nomes são de slot, senão a
        # lista de textos na ordem — as duas formas que
        # _normalize_record já valida.
        if all(_is_column_name(_xml_local(child.tag))
               and _squash_name(_xml_local(child.tag))
               not in _COLUMN_ALIASES for child in children):
            return {_xml_local(child.tag):
                    (child.text or "").strip()
                    for child in children}
        return ["".join(child.itertext()).strip()
                for child in children]

    def record_of(element) -> dict | None:
        record: dict = {}
        seen: set = set()

        def add(name, value):
            canonical = _COLUMN_ALIASES.get(_squash_name(name))
            marker = canonical or (
                _squash_name(name)
                if _is_column_name(name) else None)
            if marker is not None:
                if marker in seen:
                    raise MaskFlagsError(
                        "Campo duplicado no registro XML: "
                        f"{marker}")
                seen.add(marker)
            record[name] = value

        for name, value in element.attrib.items():
            add(_xml_local(name), value.strip())
        for child in element:
            add(_xml_local(child.tag), field_value(child))
        canonical = {_COLUMN_ALIASES.get(_squash_name(name))
                     for name in record}
        has_textures = "mask_textures" in canonical or any(
            _is_column_name(name)
            and _squash_name(name) not in _COLUMN_ALIASES
            for name in record)
        if {"key", "mask_flags"} <= canonical and has_textures:
            return record
        return None

    candidates = []
    for element in root.iter():
        record = record_of(element)
        if record is not None:
            candidates.append((element, record))
    if not candidates:
        raise MaskFlagsError(
            "XML sem registros MaskFlags reconhecidos "
            "(esperados key, mask_flags, mask_textures "
            "por registro).")
    chosen = {id(element) for element, _ in candidates}
    for element, _ in candidates:
        if any(id(descendant) in chosen
               for descendant in element.iter()
               if descendant is not element):
            raise MaskFlagsError(
                "Registro XML aninhado dentro de outro "
                "registro: forma ambígua.")
    return [record for _, record in candidates]


def _yaml_scalar(token: str, lineno: int):
    token = token.strip()
    if token[:1] in "&*!|>":
        # Âncora/alias/tag/bloco literal: recusar nomeado em
        # vez de ler errado em silêncio.
        raise MaskFlagsError(
            "YAML com âncora, alias, tag ou bloco literal "
            f"não suportado (linha {lineno}).")
    if token in ("", "~", "null", "Null", "NULL"):
        return ""
    if len(token) >= 2 and token[0] == token[-1] == "'":
        return token[1:-1].replace("''", "'")
    if len(token) >= 2 and token[0] == token[-1] == '"':
        try:
            return json.loads(token)
        except json.JSONDecodeError as exc:
            raise MaskFlagsError(
                f"YAML com texto entre aspas inválido "
                f"(linha {lineno}).") from exc
    if token[:1] in "'\"":
        raise MaskFlagsError(
            f"YAML com aspas não fechadas (linha {lineno}).")
    return token


def _yaml_flow_split(inner: str, lineno: int) -> list[str]:
    parts, depth, quote, start = [], 0, None, 0
    for pos, char in enumerate(inner):
        if quote:
            if char == quote and inner[pos - 1] != "\\":
                quote = None
        elif char in "'\"":
            quote = char
        elif char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(inner[start:pos])
            start = pos + 1
    if quote or depth != 0:
        raise MaskFlagsError(
            f"YAML flow não fechado (linha {lineno}).")
    parts.append(inner[start:])
    return [part.strip() for part in parts
            if part.strip() or len(parts) > 1]


def _yaml_inline(token: str, lineno: int):
    token = token.strip()
    if token.startswith("[") and token.endswith("]"):
        inner = token[1:-1].strip()
        if not inner:
            return []
        return [_yaml_inline(part, lineno)
                for part in _yaml_flow_split(inner, lineno)]
    if token.startswith("{") and token.endswith("}"):
        inner = token[1:-1].strip()
        record = {}
        if inner:
            for part in _yaml_flow_split(inner, lineno):
                name, sep, value = part.partition(":")
                if not sep:
                    raise MaskFlagsError(
                        "YAML flow sem ':' "
                        f"(linha {lineno}).")
                name = _yaml_scalar(name, lineno)
                if name in record:
                    raise MaskFlagsError(
                        "Campo duplicado no YAML: "
                        f"{name} (linha {lineno}).")
                record[name] = _yaml_inline(value, lineno)
        return record
    if token[:1] in "[{":
        raise MaskFlagsError(
            f"YAML flow não fechado (linha {lineno}).")
    return _yaml_scalar(token, lineno)


_YAML_KEY = re.compile(
    r"^(?P<name>'[^']*'|\"[^\"]*\"|[^\s:#][^:#]*?)"
    r"\s*:(?:\s+(?P<value>.*))?$")


def _yaml_parse(text: str):
    """Subconjunto estrito de YAML: lista/mapa em bloco e
    flow, escalares simples ou entre aspas, comentários.
    O resultado (list/dict de textos) passa pelo mesmo
    caminho validado do JSON; recurso fora do subconjunto
    recusa nomeado, nunca lê errado em silêncio."""
    lines = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip() or raw.strip() in ("---", "...") \
                or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if raw[indent:indent + 1] == "\t":
            raise MaskFlagsError(
                "YAML com tabulação na indentação "
                f"(linha {lineno}).")
        content = raw.strip()
        # Comentário de fim de linha fora de aspas.
        quote = None
        for pos, char in enumerate(content):
            if quote:
                if char == quote and content[pos - 1] != "\\":
                    quote = None
            elif char in "'\"":
                quote = char
            elif char == "#" and pos and content[pos - 1] == " ":
                content = content[:pos].rstrip()
                break
        if content:
            lines.append([indent, content, lineno])
    if not lines:
        raise MaskFlagsError("YAML sem registros.")

    def parse_block(index, indent):
        _, content, lineno = lines[index]
        if content == "-" or content.startswith("- "):
            items = []
            while index < len(lines) \
                    and lines[index][0] == indent \
                    and (lines[index][1] == "-"
                         or lines[index][1].startswith("- ")):
                rest = lines[index][1][1:].strip()
                if not rest:
                    index += 1
                    if index < len(lines) \
                            and lines[index][0] > indent:
                        value, index = parse_block(
                            index, lines[index][0])
                    else:
                        value = ""
                    items.append(value)
                elif _YAML_KEY.match(rest) \
                        and not rest.startswith(("[", "{")):
                    # "- key: valor": o mapa começa na coluna
                    # do resto; as linhas seguintes do item
                    # alinham nela.
                    lines[index] = [indent + 2, rest,
                                    lines[index][2]]
                    value, index = parse_block(index, indent + 2)
                    items.append(value)
                else:
                    items.append(_yaml_inline(
                        rest, lines[index][2]))
                    index += 1
            return items, index
        if _YAML_KEY.match(content):
            record = {}
            while index < len(lines) \
                    and lines[index][0] == indent:
                match = _YAML_KEY.match(lines[index][1])
                if not match:
                    break
                lineno = lines[index][2]
                name = _yaml_scalar(match.group("name"), lineno)
                if name in record:
                    raise MaskFlagsError(
                        "Campo duplicado no YAML: "
                        f"{name} (linha {lineno}).")
                value = match.group("value")
                index += 1
                if value is not None and value.strip():
                    record[name] = _yaml_inline(value, lineno)
                elif index < len(lines) \
                        and lines[index][0] > indent:
                    record[name], index = parse_block(
                        index, lines[index][0])
                elif index < len(lines) \
                        and lines[index][0] == indent \
                        and (lines[index][1] == "-"
                             or lines[index][1].startswith("- ")):
                    # Sequência no mesmo nível da chave, forma
                    # comum de dump YAML.
                    record[name], index = parse_block(
                        index, indent)
                else:
                    record[name] = ""
            return record, index
        raise MaskFlagsError(
            f"YAML não reconhecido (linha {lineno}).")

    parsed, index = parse_block(0, lines[0][0])
    if index != len(lines):
        raise MaskFlagsError(
            "YAML com linha fora da estrutura "
            f"(linha {lines[index][2]}).")
    return parsed


def _looks_like_yaml(stripped: str) -> bool:
    # Só com nome de coluna conhecido na posição de campo:
    # dado CSV/posicional nunca casa, e YAML de outra tabela
    # segue recusando no caminho CSV em vez de ser adivinhado.
    meaningful = [line.strip() for line in stripped.splitlines()
                  if line.strip()
                  and not line.strip().startswith("#")
                  and line.strip() not in ("---", "...")]
    if not meaningful:
        return False
    for line in meaningful[:3]:
        match = re.match(r"^(?:-\s+)?(?P<name>[^\s:#]+)\s*:",
                         line)
        if match and _is_column_name(match.group("name")):
            return True
        if line.startswith("- {") and any(
                _is_column_name(name) for name in re.findall(
                    r"([A-Za-z_][\w]*)\s*:", line)):
            return True
    # Embrulho (records:/rows:/…) ou dump indexado pela
    # chave: 1ª linha é só "nome:" e a seguinte traz campo
    # conhecido indentado ou em lista.
    if re.fullmatch(r"[^\s:#]+:", meaningful[0]) \
            and len(meaningful) > 1:
        match = re.match(r"^(?:-\s+)?(?P<name>[^\s:#]+)\s*:",
                         meaningful[1])
        return bool(match
                    and _is_column_name(match.group("name")))
    return False


def _yaml_records(text: str) -> list[dict]:
    try:
        return _json_records(_yaml_parse(text))
    except MaskFlagsError as exc:
        raise MaskFlagsError(
            str(exc).replace("JSON", "YAML")) from exc


def _looks_like_toml(stripped: str) -> bool:
    # Só com nome de coluna conhecido em posição de campo
    # TOML (``key = "…"``, inline table, ``[[records]]`` ou
    # tabela ``[chave]`` seguida de campo conhecido): CSV,
    # posicional com marcador ``="…"`` do Excel e INI sem
    # aspas nunca casam, e TOML de outra tabela segue
    # recusando no caminho CSV em vez de ser adivinhado.
    meaningful = [line.strip() for line in stripped.splitlines()
                  if line.strip()
                  and not line.strip().startswith("#")]
    if not meaningful:
        return False
    field = re.compile(
        r"(?:^|[\[{,]\s*)\"?(?P<name>[A-Za-z_][\w-]*)\"?"
        r"\s*=\s*(?:\"|'|\[|\{|-?\d)")
    for line in meaningful[:5]:
        # records = [{key = …}]: o 1º campo da linha é o
        # embrulho; quem denuncia é o campo conhecido dentro.
        if any(_is_column_name(match.group("name"))
               for match in field.finditer(line)):
            return True
        header = re.fullmatch(
            r"\[\[?\s*\"?([A-Za-z_][\w.-]*)\"?\s*\]\]?", line)
        if header and header.group(1).casefold() in (
                "records", "rows", "items", "data", "results"):
            return True
    # Dump indexado pela chave: 1ª linha é só "[chave]" e a
    # seguinte traz campo conhecido.
    if re.fullmatch(r"\[[^\]]+\]", meaningful[0]) \
            and len(meaningful) > 1:
        return any(_is_column_name(match.group("name"))
                   for match in field.finditer(meaningful[1]))
    return False


def _toml_records(text: str) -> list[dict]:
    try:
        parsed = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise MaskFlagsError(f"TOML inválido: {exc}") from exc
    if isinstance(parsed, dict) and len(parsed) == 1:
        # [records.AB00CD] / records.AB00CD.mask_flags = …:
        # embrulho de tabela indexada pela chave, não peça
        # chamada "records".
        name, value = next(iter(parsed.items()))
        if name.casefold() in ("records", "rows", "items",
                               "data", "results") \
                and isinstance(value, dict):
            parsed = value
    try:
        return _json_records(parsed)
    except MaskFlagsError as exc:
        raise MaskFlagsError(
            str(exc).replace("JSON", "TOML")) from exc


def _looks_like_ini(stripped: str) -> bool:
    # Só seção simples "[nome]" (nunca "[[records]]" do TOML
    # nem "[AB00CD],F2,…" posicional) seguida de campo
    # conhecido "nome = valor"/"nome: valor": CSV/YAML de
    # outra tabela nunca casam e INI sem coluna conhecida
    # segue recusando no caminho CSV, sem adivinhar.
    meaningful = [line.strip() for line in stripped.splitlines()
                  if line.strip()
                  and not line.strip().startswith(("#", ";"))]
    if len(meaningful) < 2:
        return False
    if not re.fullmatch(r"\[[^\[\]=:]+\]", meaningful[0]):
        return False
    for line in meaningful[1:6]:
        match = re.match(r"(?P<name>[A-Za-z_][\w.-]*)\s*[=:]",
                         line)
        if match and _is_column_name(match.group("name")):
            return True
        if line.startswith("["):
            break
    return False


def _ini_records(text: str) -> list[dict]:
    # configparser (stdlib) sem interpolação (o "%" de um
    # valor não é referência) e estrito: seção/campo
    # duplicado recusa nomeado, nunca último-vence. Sem
    # comentário inline: ";" separa as texturas do valor.
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(text)
    except configparser.Error as exc:
        # A mensagem do parser cita a seção/linha (a chave
        # da peça do titular): só o número da linha sai.
        lines = re.findall(r"line (\d+)", str(exc))
        where = f" (linha {lines[0]})" if lines else ""
        raise MaskFlagsError(f"INI inválido{where}.") from exc
    if parser.defaults():
        # [DEFAULT] vazaria os campos p/ todas as seções:
        # forma ambígua, recusa em vez de herdar em silêncio.
        raise MaskFlagsError(
            "INI com seção DEFAULT: forma ambígua.")
    sections = {}
    for name in parser.sections():
        fields = {}
        for field, value in parser[name].items():
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] \
                    and value[0] in "\"'":
                # INI não tem aspas: as que a ferramenta pôs
                # são invólucro, não parte do hash/valor.
                value = value[1:-1]
            fields[field] = value
        sections[name] = fields
    if len(sections) == 1:
        name, fields = next(iter(sections.items()))
        if name.casefold() in ("record", "records", "row",
                               "rows", "item", "items", "data",
                               "result", "results") and any(
                _squash_name(field) in ("key", "id", "hash",
                                        "chave")
                for field in fields):
            return [fields]  # registro único embrulhado
    if sections and all(
            re.fullmatch(r"(?:record|row|item)[_-]?\d+",
                         name, re.IGNORECASE)
            for name in sections) and all(
            any(_squash_name(field) in ("key", "id", "hash",
                                        "chave")
                for field in fields)
            for fields in sections.values()):
        # [record_0]/[row1]…: o número é o índice da linha,
        # a chave da peça vem dentro (como orient="index").
        return [sections[name] for name in sorted(
            sections,
            key=lambda n: int(re.search(r"\d+$", n).group()))]
    try:
        return _json_records(sections)
    except MaskFlagsError as exc:
        raise MaskFlagsError(
            str(exc).replace("JSON", "INI")) from exc


def _sql_statements(text: str) -> list[str]:
    # Divide em instruções por ";" fora de aspas, removendo
    # comentários --, # e /* */ (incl. os condicionais
    # /*!...*/ do mysqldump). Aspas simples escapam por
    # duplicação ('') e por barra invertida (\', estilo
    # MySQL); identificador entre `...`/`"..."` não divide.
    statements, buf, i = [], [], 0
    while i < len(text):
        ch = text[i]
        pair = text[i:i + 2]
        if pair in ("--", "/*") or ch == "#":
            end = text.find("\n", i) if pair == "--" or ch == "#" \
                else text.find("*/", i + 2)
            if end == -1:
                break
            i = end if pair == "--" or ch == "#" else end + 2
            buf.append(" ")
        elif ch in "'\"`":
            j = i + 1
            while j < len(text):
                if text[j] == "\\" and ch == "'":
                    j += 2
                    continue
                if text[j] == ch:
                    if text[j + 1:j + 2] == ch:
                        j += 2
                        continue
                    break
                j += 1
            buf.append(text[i:j + 1])
            i = j + 1
        elif ch == ";":
            statements.append("".join(buf))
            buf, i = [], i + 1
        else:
            buf.append(ch)
            i += 1
    if "".join(buf).strip():
        statements.append("".join(buf))
    return [s.strip() for s in statements if s.strip()]


def _sql_split_top(text: str) -> list[str]:
    # Vírgulas de nível superior: fora de aspas e parênteses
    # (a lista de texturas "A;B;C" entre aspas não divide).
    parts, buf, depth, i = [], [], 0, 0
    while i < len(text):
        ch = text[i]
        if ch in "'\"`":
            j = i + 1
            while j < len(text):
                if text[j] == "\\" and ch == "'":
                    j += 2
                    continue
                if text[j] == ch:
                    if text[j + 1:j + 2] == ch:
                        j += 2
                        continue
                    break
                j += 1
            buf.append(text[i:j + 1])
            i = j + 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    parts.append("".join(buf))
    return [part.strip() for part in parts]


def _sql_ident(token: str) -> str:
    # `tabela`, "tabela", [tabela] e schema.tabela viram o
    # nome puro; o resto passa como está p/ o caminho validado.
    name = token.strip().rsplit(".", 1)[-1].strip()
    if len(name) >= 2 and name[0] in "`\"[" \
            and name[-1] in "`\"]":
        name = name[1:-1].replace(name[0] * 2, name[0])
    return name


def _sql_value(token: str, number: int):
    # Só literal: texto, número, NULL, TRUE/FALSE, 0x… e
    # X'…' (hex de texto). Expressão/função/subconsulta
    # recusam nomeadas — avaliar SQL aqui seria adivinhar
    # o valor que a ferramenta gravaria, sem vazar o token.
    token = token.strip()
    upper = token.upper()
    if upper == "NULL":
        return None
    if upper in ("TRUE", "FALSE"):
        return upper == "TRUE"
    match = re.fullmatch(r"[NnEeXx]'((?:[^']|'')*)'", token)
    if match and token[0] in "Xx":
        try:
            return bytes.fromhex(match.group(1)).decode("ascii")
        except (ValueError, UnicodeDecodeError) as exc:
            raise MaskFlagsError(
                f"SQL com literal X'…' ilegível "
                f"(instrução {number}).") from exc
    if match:
        token = "'" + match.group(1) + "'"
    if len(token) >= 2 and token[0] == token[-1] == "'":
        body = token[1:-1].replace("''", "'")
        return re.sub(r"\\(.)",
                      lambda m: {"n": "\n", "t": "\t",
                                 "r": "\r"}.get(m.group(1),
                                                m.group(1)),
                      body, flags=re.DOTALL)
    if re.fullmatch(r"[+-]?0[xX][0-9A-Fa-f]+", token):
        return int(token, 16)
    if re.fullmatch(r"[+-]?\d+", token):
        return int(token)
    if re.fullmatch(r"[+-]?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?",
                    token):
        return float(token)
    raise MaskFlagsError(
        f"SQL com valor não literal (instrução {number}): "
        "só texto, número e NULL são aceitos.")


def _looks_like_sql(stripped: str) -> bool:
    # Só dump que começa como SQL (INSERT/CREATE/PRAGMA/…)
    # e traz INSERT/REPLACE … INTO: CSV/posicional nunca
    # casam, e SQL de outra tabela recusa nomeado no parser
    # em vez de ser adivinhado.
    head = re.match(r"(?:INSERT|REPLACE|CREATE|PRAGMA|BEGIN|"
                    r"COMMIT|SET|LOCK|DROP|DELETE|UPDATE)\b|"
                    r"--|\/\*|#",
                    stripped, re.IGNORECASE)
    return bool(head) and bool(re.search(
        r"\b(?:INSERT|REPLACE)\b[^;]*\bINTO\b", stripped,
        re.IGNORECASE | re.DOTALL))


def _sql_records(text: str) -> list[dict]:
    # Dump .sql (sqlite .dump, mysqldump, exportação de
    # ferramenta): CREATE TABLE dá a ordem das colunas p/
    # INSERT sem lista; com lista, a lista manda; sem
    # nenhum dos dois, só a largura posicional 3/7. SET/
    # PRAGMA/transação/LOCK são moldura do dump e pulam;
    # qualquer outra instrução recusa nomeada.
    tables: dict[str, list[str]] = {}
    records: list[dict] = []
    for number, statement in enumerate(
            _sql_statements(text), start=1):
        create = re.match(
            r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"
            r"(?P<table>[\w.`\"\[\]]+)\s*\((?P<body>.*)\)\s*$",
            statement, re.IGNORECASE | re.DOTALL)
        if create:
            columns = []
            for part in _sql_split_top(create.group("body")):
                first = part.split(None, 1)[0] if part else ""
                if _sql_ident(first).casefold() in (
                        "primary", "unique", "check", "foreign",
                        "constraint"):
                    continue
                if re.match(r"(?:KEY|INDEX)\b[^()]*\(", part,
                            re.IGNORECASE):
                    # KEY idx (col) é índice; coluna chamada
                    # "key TEXT" é a chave da peça, não pula.
                    continue
                columns.append(_sql_ident(first))
            tables[_sql_ident(create.group("table"))
                   .casefold()] = columns
            continue
        if re.match(r"(?:PRAGMA|BEGIN|COMMIT|END|SET|LOCK|"
                    r"UNLOCK|DROP\s+TABLE|CREATE\s+(?:UNIQUE\s+)?"
                    r"INDEX)\b", statement, re.IGNORECASE):
            continue
        insert = re.match(
            r"(?:INSERT|REPLACE)\s+(?:OR\s+(?:IGNORE|REPLACE|"
            r"ABORT|FAIL|ROLLBACK)\s+)?INTO\s+"
            r"(?P<table>[\w.`\"\[\]]+)\s*"
            r"(?:\((?P<columns>[^)]*)\)\s*)?(?P<rest>.*)$",
            statement, re.IGNORECASE | re.DOTALL)
        if not insert:
            raise MaskFlagsError(
                f"SQL com instrução não suportada "
                f"(instrução {number}).")
        if insert.group("columns") is not None:
            columns = [_sql_ident(c) for c in
                       _sql_split_top(insert.group("columns"))]
            squashed = [_squash_name(c) for c in columns]
            if len(set(squashed)) != len(squashed):
                raise MaskFlagsError(
                    f"SQL com coluna duplicada na lista "
                    f"(instrução {number}).")
        else:
            columns = tables.get(
                _sql_ident(insert.group("table")).casefold())
        rest = insert.group("rest").strip()
        tuples = []
        if re.match(r"VALUES\b", rest, re.IGNORECASE):
            body = rest[len("VALUES"):].strip()
            while body.startswith("("):
                depth, i = 0, 0
                while i < len(body):
                    if body[i] in "'\"`":
                        quote, i = body[i], i + 1
                        while i < len(body):
                            if body[i] == "\\" and quote == "'":
                                i += 2
                                continue
                            if body[i] == quote:
                                if body[i + 1:i + 2] == quote:
                                    i += 2
                                    continue
                                break
                            i += 1
                    elif body[i] == "(":
                        depth += 1
                    elif body[i] == ")":
                        depth -= 1
                        if depth == 0:
                            break
                    i += 1
                if depth != 0:
                    raise MaskFlagsError(
                        f"SQL com VALUES não fechado "
                        f"(instrução {number}).")
                tuples.append(body[1:i])
                body = body[i + 1:].strip()
                if body.startswith(","):
                    body = body[1:].strip()
                else:
                    break
            if body and not re.fullmatch(
                    r"ON\s+CONFLICT(?:\s*\([^)]*\))?\s+"
                    r"DO\s+NOTHING", body, re.IGNORECASE):
                # ON CONFLICT DO UPDATE / ON DUPLICATE KEY
                # UPDATE mudaria o valor gravado: recusa.
                raise MaskFlagsError(
                    f"SQL com cláusula após VALUES não "
                    f"suportada (instrução {number}).")
        elif re.match(r"SET\b", rest, re.IGNORECASE):
            fields, seen = {}, set()
            for assignment in _sql_split_top(rest[3:]):
                name, sep, value = assignment.partition("=")
                if not sep:
                    raise MaskFlagsError(
                        f"SQL com SET ilegível "
                        f"(instrução {number}).")
                name = _sql_ident(name)
                if _squash_name(name) in seen:
                    raise MaskFlagsError(
                        f"SQL com coluna duplicada no SET "
                        f"(instrução {number}).")
                seen.add(_squash_name(name))
                fields[name] = _sql_value(value, number)
            records.append(fields)
            continue
        else:
            raise MaskFlagsError(
                f"SQL sem VALUES/SET (instrução {number}): "
                "INSERT … SELECT não é aceito.")
        for tuple_text in tuples:
            values = [_sql_value(v, number)
                      for v in _sql_split_top(tuple_text)]
            if columns is None:
                records.append(_positional_record(values))
            elif len(values) != len(columns):
                raise MaskFlagsError(
                    f"SQL com {len(values)} valores para "
                    f"{len(columns)} colunas "
                    f"(instrução {number}).")
            else:
                records.append(dict(zip(columns, values)))
    if not records:
        raise MaskFlagsError("SQL sem nenhum INSERT de dados.")
    return records


SQLITE_HEADER = b"SQLite format 3\x00"
SQLITE_MAX_ROWS = 1_000_000


def _sqlite_records(raw: bytes) -> list[dict]:
    """Tabela MaskFlags de um banco SQLite (.db/.sqlite).

    Ferramenta que guarda a tabela num banco local exporta o
    arquivo binário, não o dump: sem isto ele caía no decode
    cp1252 e morria com UnicodeDecodeError cru. O banco é
    desserializado em memória (nada é gravado) e só tabelas
    reais são lidas — view executaria a consulta gravada e
    tabela virtual invocaria o módulo dela. Como nas abas de
    planilha: tabela com colunas reconhecidas vence a
    posicional (3/7 colunas), duas válidas diferentes no
    mesmo nível recusam como ambíguas e nenhuma carregável
    recusa nomeada, sem vazar chave.
    """
    connection = sqlite3.connect(":memory:")
    try:
        connection.deserialize(raw)
        tables = [name for name, sql in connection.execute(
            "SELECT name, sql FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name")
            if not (sql or "").lstrip().casefold().startswith(
                "create virtual")]
        tiers: list[list[list[dict]]] = [[], []]
        for table in tables:
            quoted = '"' + table.replace('"', '""') + '"'
            columns = [row[1] for row in connection.execute(
                f"PRAGMA table_info({quoted})")]
            if not columns:
                continue
            values = connection.execute(
                f"SELECT * FROM {quoted} "
                f"LIMIT {SQLITE_MAX_ROWS + 1}").fetchall()
            if not values or len(values) > SQLITE_MAX_ROWS:
                continue
            cleaned = [[decode_export(v) if isinstance(v, bytes)
                         else "" if v is None else v
                         for v in row] for row in values]
            recognized = any(_is_column_name(c) for c in columns)
            try:
                if recognized:
                    records = [dict(zip(columns, row))
                               for row in cleaned]
                elif len(columns) in (3, 7):
                    records = [_positional_record(row)
                               for row in cleaned]
                else:
                    continue
                trial = [_normalize_record(d) for d in records]
                hex_column = any(
                    _is_hex_form(flags)
                    for _, flags, _ in trial
                    if not isinstance(flags, int))
                for key, flags, textures in trial:
                    make_row(key, parse_flags(
                        flags, hex_column=hex_column), textures)
            except MaskFlagsError:
                continue
            tiers[0 if recognized else 1].append(records)
    except sqlite3.Error as exc:
        raise MaskFlagsError(
            "Banco SQLite ilegível ou corrompido.") from exc
    finally:
        connection.close()
    for tier in tiers:
        unique = []
        for records in tier:
            if records not in unique:
                unique.append(records)
        if len(unique) > 1:
            raise MaskFlagsError(
                "Banco SQLite com mais de uma tabela válida "
                "MaskFlags: forma ambígua, deixe só a tabela "
                "de dados.")
        if unique:
            return unique[0]
    raise MaskFlagsError(
        "Banco SQLite sem tabela MaskFlags reconhecida "
        "(esperadas colunas key, mask_flags, mask_textures "
        "ou tabela posicional de 3/7 colunas).")


# Versões dBase/FoxPro conhecidas (byte 0 do .dbf).
DBF_VERSIONS = {0x02, 0x03, 0x04, 0x05, 0x30, 0x31, 0x32,
                0x43, 0x63, 0x83, 0x8B, 0x8E, 0xCB, 0xF5, 0xFB}


def _looks_like_dbf(raw: bytes) -> bool:
    """Estrutura .dbf íntegra o bastante p/ não confundir texto."""
    if len(raw) < 33 or raw[0] not in DBF_VERSIONS:
        return False
    header_len = int.from_bytes(raw[8:10], "little")
    record_len = int.from_bytes(raw[10:12], "little")
    return (header_len >= 33 and (header_len - 33) % 32 == 0
            and header_len <= len(raw)
            and raw[header_len - 1] == 0x0D
            and record_len > 1)


def _dbf_records(raw: bytes) -> list[dict]:
    """Tabela MaskFlags de um arquivo dBase (.dbf).

    Ferramenta antiga/GIS exporta .dbf: caía no decode cp1252
    e morria com erro cru ou CSV sem cabeçalho. Nome de campo
    tem no máximo 10 caracteres (MASK_TEXTU é mask_textures
    truncado, alias acima). Registro marcado como excluído
    ('*') é pulado — incluí-lo ressuscitaria peça apagada.
    Campo memo/binário (M/G/P) guarda ponteiro p/ outro
    arquivo: vira vazio e, se for coluna necessária, a
    validação recusa nomeada em vez de ler o ponteiro como
    dado. Estrutura inconsistente recusa nomeada, sem vazar
    chave.
    """
    count = int.from_bytes(raw[4:8], "little")
    header_len = int.from_bytes(raw[8:10], "little")
    record_len = int.from_bytes(raw[10:12], "little")
    fields = []
    for offset in range(32, header_len - 1, 32):
        descriptor = raw[offset:offset + 32]
        name = descriptor[:11].split(b"\x00")[0]
        try:
            name = decode_export(name).strip()
        except MaskFlagsError:
            name = ""
        fields.append((name, chr(descriptor[11]),
                       descriptor[16]))
    if not fields or sum(f[2] for f in fields) + 1 != record_len:
        raise MaskFlagsError(
            "Arquivo .dbf ilegível ou corrompido "
            "(largura de registro divergente).")
    if count > SQLITE_MAX_ROWS:
        raise MaskFlagsError(
            "Arquivo .dbf com registros demais.")
    body = raw[header_len:header_len + count * record_len]
    if len(body) < count * record_len:
        raise MaskFlagsError(
            "Arquivo .dbf truncado (registros faltando).")
    records = []
    for index in range(count):
        record = body[index * record_len:(index + 1) * record_len]
        if record[:1] == b"*":
            continue  # excluído logicamente
        if record[:1] not in (b" ", b"\x00"):
            raise MaskFlagsError(
                "Arquivo .dbf ilegível ou corrompido "
                "(marca de registro inválida).")
        values, position = [], 1
        for _name, kind, width in fields:
            chunk = record[position:position + width]
            position += width
            if kind in "MGP":
                values.append("")
            elif kind == "I" and width == 4:
                values.append(int.from_bytes(
                    chunk, "little", signed=True))
            elif kind == "L":
                values.append(chunk.decode(
                    "ascii", "replace").strip())
            else:
                values.append(decode_export(chunk).strip())
        if any(_is_column_name(name) for name, _, _ in fields):
            records.append(dict(zip(
                [name for name, _, _ in fields], values)))
        elif len(fields) in (3, 7):
            records.append(_positional_record(values))
        else:
            raise MaskFlagsError(
                "Arquivo .dbf sem colunas MaskFlags "
                "reconhecidas (esperadas KEY, MASK_FLAGS, "
                "MASK_TEXTU ou forma posicional de 3/7 "
                "campos).")
    if not records:
        raise MaskFlagsError(
            "Arquivo .dbf sem registros ativos.")
    return records


def _rows_from_records(records: list[tuple]) -> list[Row]:
    if not records:
        raise MaskFlagsError("Sem linhas na exportação.")
    # A base é da coluna, não de cada célula: se algum valor
    # veio em forma hex, os só com dígitos da mesma exportação
    # também são hex.
    hex_column = any(_is_hex_form(flags) for _, flags, _ in records
                     if not isinstance(flags, int))
    return [make_row(key, parse_flags(flags, hex_column=hex_column),
                     textures)
            for key, flags, textures in records]


def _looks_like_python_literal(stripped: str) -> bool:
    # Repr de console de ferramenta: aspas simples com nome de
    # coluna conhecido, ou tuplas posicionais. JSON válido já
    # foi tentado antes; CSV com hash entre aspas simples não
    # começa com [/{/( e não entra aqui.
    return bool(re.search(
        r"'(?:key|hash|chave|mask_?flags|mask_?textures|flags|"
        r"texturas|mascaras|records?)'\s*:",
        stripped, re.IGNORECASE)) or stripped.startswith(
            ("(", "[(", "({"))


def _python_literal_value(node):
    """Literal Python estrito: nada é executado.

    ast.literal_eval aceitaria também conjuntos e complexos;
    aqui só dict/list/tuple/str/bytes/número/bool/None, chave
    de dict repetida recusa (literal_eval ficaria com a última
    em silêncio, trocando identidade/flags sem aviso) e nome,
    chamada ou operação recusam nomeados.
    """
    if isinstance(node, ast.Dict):
        result = {}
        for key_node, value_node in zip(node.keys, node.values):
            if key_node is None:
                raise MaskFlagsError(
                    "Literal Python com ** não suportado na "
                    "exportação.")
            key = _python_literal_value(key_node)
            if not isinstance(key, (str, int)):
                raise MaskFlagsError(
                    "Literal Python com chave não textual na "
                    "exportação.")
            if key in result:
                raise MaskFlagsError(
                    "Campo duplicado no literal Python da "
                    "exportação.")
            result[key] = _python_literal_value(value_node)
        return result
    if isinstance(node, (ast.List, ast.Tuple)):
        return [_python_literal_value(item) for item in node.elts]
    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bytes):
            return decode_export(value)
        if value is None or isinstance(
                value, (str, int, float, bool)):
            return value
        raise MaskFlagsError(
            "Literal Python com valor não suportado na "
            "exportação.")
    if isinstance(node, ast.UnaryOp) and isinstance(
            node.op, (ast.USub, ast.UAdd)):
        value = _python_literal_value(node.operand)
        if isinstance(value, (int, float)) and not isinstance(
                value, bool):
            return -value if isinstance(node.op, ast.USub) else value
    raise MaskFlagsError(
        "Literal Python com expressão não suportada na "
        "exportação (só valores literais).")


def _python_literal_records(text: str) -> list[dict]:
    """Dump repr() de ferramenta/console Python.

    "[{'key': 'AB00CD', 'mask_flags': 'F2', ...}]" caía no
    caminho JSON e morria como "JSON/NDJSON inválido na
    linha 1". A estrutura convertida é a mesma do JSON
    (lista de dicts, indexado pela chave, {"records": [...]},
    slots por nome) e passa pelo caminho validado; lista de
    tuplas posicionais 3/7 também carrega.
    """
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError as exc:
        raise MaskFlagsError(
            "Literal Python inválido na exportação.") from exc
    parsed = _python_literal_value(tree.body)
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        # Tupla única posicional ("AB00CD", "F2", ...).
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Literal Python posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item) for item in parsed]
        raise MaskFlagsError(
            "Literal Python posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


def _looks_like_lua(stripped: str) -> bool:
    # Tabela Lua de ferramenta de jogo/mod: "return { {...} }",
    # "records = { ... }" ou "{ key = ..., mask_flags = ... }".
    # Só com coluna conhecida em posição de campo Lua (nome =
    # ou ["nome"] =), nunca JSON (dois-pontos) nem INI/TOML.
    if re.match(r"(?:return\b|[A-Za-z_]\w*\s*=)\s*\{\{",
                stripped) or (stripped.startswith("{{")
                              and not re.match(
                                  r"\{\s*\{\s*\.\w+\s*=",
                                  stripped)):
        # Tabelas posicionais, sem nome de coluna; "{{.key ="
        # é designated initializer C++, não Lua.
        return True
    if not re.search(
            r"(?:\b(?:key|hash|chave|mask_?flags|mask_?textures|"
            r"flags|texturas|mascaras|records?)\s*=|"
            r"\[\s*['\"](?:key|hash|chave|mask_?flags|"
            r"mask_?textures|flags|texturas|mascaras|records?)"
            r"['\"]\s*\]\s*=)", stripped, re.IGNORECASE):
        return False
    return stripped.startswith("{") or bool(re.match(
        r"(?:return\b|[A-Za-z_]\w*\s*=)\s*\{", stripped))


class _LuaParser:
    """Tabela Lua estrita: nada é executado.

    Só tabelas, strings, números, true/false/nil e comentários
    --; nome solto, chamada, concatenação (..) e operador
    recusam nomeados. Campo repetido recusa (Lua ficaria com
    o último em silêncio). Tabela só posicional vira lista;
    mista vira dict com índices inteiros a partir de 1.
    """

    def __init__(self, text: str):
        self.text, self.pos = text, 0

    def _fail(self):
        raise MaskFlagsError(
            "Tabela Lua inválida na exportação "
            "(só valores literais).")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("--", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            else:
                return

    def _peek(self) -> str:
        self._skip()
        return self.text[self.pos:self.pos + 1]

    def parse(self):
        self._skip()
        match = re.match(r"return\b|[A-Za-z_]\w*\s*=",
                         self.text[self.pos:])
        if match:
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.text[self.pos:self.pos + 1] == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail()
        return value

    def _value(self):
        char = self._peek()
        if char == "{":
            return self._table()
        if char in ("\"", "'"):
            return self._string()
        if self.text.startswith("[[", self.pos):
            end = self.text.find("]]", self.pos + 2)
            if end < 0:
                self._fail()
            value = self.text[self.pos + 2:end]
            self.pos = end + 2
            return value.lstrip("\n")
        match = re.match(
            r"-?0[xX][0-9a-fA-F]+|-?\d+(?:\.\d+)?"
            r"(?:[eE][+-]?\d+)?|true\b|false\b|nil\b",
            self.text[self.pos:])
        if not match:
            self._fail()
        token = match.group()
        self.pos += match.end()
        if token in ("true", "false"):
            return token == "true"
        if token == "nil":
            return None
        sign = -1 if token.startswith("-") else 1
        body = token.lstrip("-")
        if body.casefold().startswith("0x"):
            return sign * int(body, 16)
        return float(token) if any(c in token for c in ".eE") \
            else int(token)

    def _string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out = []
        escapes = {"n": "\n", "t": "\t", "r": "\r",
                   "\\": "\\", "\"": "\"", "'": "'"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char == quote:
                return "".join(out)
            if char == "\\":
                esc = self.text[self.pos:self.pos + 1]
                if esc not in escapes:
                    self._fail()
                out.append(escapes[esc])
                self.pos += 1
            elif char == "\n":
                self._fail()
            else:
                out.append(char)
        self._fail()

    def _table(self):
        self.pos += 1  # {
        named, positional = {}, []
        while True:
            char = self._peek()
            if char == "}":
                self.pos += 1
                break
            if char == "[" and not self.text.startswith(
                    "[[", self.pos):
                self.pos += 1
                key = self._value()
                if self._peek() != "]":
                    self._fail()
                self.pos += 1
                if self._peek() != "=":
                    self._fail()
                self.pos += 1
                self._add(named, key, self._value())
            else:
                match = re.match(r"[A-Za-z_]\w*\s*=(?!=)",
                                 self.text[self.pos:])
                if match and match.group().split("=")[0].strip() \
                        not in ("true", "false", "nil"):
                    key = match.group().split("=")[0].strip()
                    self.pos += match.end()
                    self._add(named, key, self._value())
                else:
                    positional.append(self._value())
            char = self._peek()
            if char in (",", ";"):
                self.pos += 1
            elif char != "}":
                self._fail()
        if not named:
            return positional
        for index, value in enumerate(positional, start=1):
            self._add(named, index, value)
        return named

    def _add(self, named, key, value):
        if not isinstance(key, (str, int)) \
                or isinstance(key, bool):
            raise MaskFlagsError(
                "Tabela Lua com chave não textual na "
                "exportação.")
        if key in named:
            raise MaskFlagsError(
                "Campo duplicado na tabela Lua da exportação.")
        named[key] = value


def _lua_records(text: str) -> list[dict]:
    """Dump de tabela Lua de ferramenta de jogo/mod.

    "return { {key = 'AB00CD', mask_flags = 'F2', ...} }"
    caía no caminho CSV e morria como "sem cabeçalho
    reconhecido". A estrutura convertida é a mesma do JSON
    (lista de tabelas, indexado pela chave, records = {...},
    slots por nome) e passa pelo caminho validado; tabelas
    posicionais 3/7 também carregam.
    """
    parsed = _LuaParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Tabela Lua posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item) for item in parsed]
        raise MaskFlagsError(
            "Tabela Lua posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, dict) and parsed and all(
            isinstance(key, int) for key in parsed):
        # {[1] = {...}, [2] = {...}}: índice Lua 1-based.
        parsed = [parsed[key] for key in sorted(parsed)]
    return _json_records(parsed)


def _looks_like_js(stripped: str) -> bool:
    # Objeto JS/JSON5 de ferramenta web: chave sem aspas com
    # dois-pontos, vírgula final, comentário ou atribuição
    # (const/export default/module.exports). JSON válido não
    # precisa daqui; YAML não começa com [/ { e Lua usa "=".
    if re.match(r"(?:export\s+default\b|module\.exports\s*=|"
                r"(?:const|let|var)\s+[A-Za-z_$][\w$]*\s*=|"
                r"[A-Za-z_$][\w$]*\s*=\s*[\[{])",
                stripped):
        return True
    if stripped[0] not in "[{" and not stripped.startswith("//"):
        return False
    if re.search(
            r"(?<![\w'\"$])(?:key|hash|chave|mask_?flags|"
            r"mask_?textures|flags|texturas|mascaras|records?|"
            r"slot\d|mask_texture_\d)\s*:",
            stripped, re.IGNORECASE):
        return True
    return bool(re.search(r",\s*[\]}]", stripped) and re.search(
        r"['\"](?:key|hash|chave|mask_?flags|mask_?textures|"
        r"flags|texturas|mascaras|records?)['\"]\s*:",
        stripped, re.IGNORECASE))


class _JsParser:
    """Objeto JS/JSON5 estrito: nada é executado.

    Só valores literais (objeto/array/string/número/bool/
    null/undefined), comentários e vírgula final. Chave
    duplicada recusa (JS ficaria com a última em silêncio,
    trocando identidade/flags sem aviso); nome solto,
    chamada, spread, chave computada e template com ${}
    recusam nomeados, sem vazar a chave.
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Objeto JS/JSON5 {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                end = self.text.find("*/", self.pos + 2)
                if end < 0:
                    self._fail("com comentário não fechado")
                self.pos = end + 2
            else:
                return

    def _peek(self) -> str:
        self._skip()
        return self.text[self.pos] if self.pos < len(
            self.text) else ""

    def _expect(self, char: str):
        if self._peek() != char:
            self._fail("inválido")
        self.pos += 1

    def parse(self):
        self._skip()
        prefix = re.match(
            r"(?:export\s+default|module\.exports\s*=|"
            r"(?:const|let|var)\s+[A-Za-z_$][\w$]*\s*=|"
            r"[A-Za-z_$][\w$]*\s*=)",
            self.text[self.pos:])
        if prefix:
            self.pos += prefix.end()
        value = self._value()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _value(self):
        char = self._peek()
        if char == "{":
            return self._object()
        if char == "[":
            return self._array()
        if char in ("'", "\"", "`"):
            return self._string()
        if char and (char.isdigit() or char in "+-."):
            return self._number()
        word = re.match(r"[A-Za-z_$][\w$]*",
                        self.text[self.pos:])
        if word:
            name = word.group()
            if name in ("true", "false"):
                self.pos += len(name)
                return name == "true"
            if name in ("null", "undefined"):
                self.pos += len(name)
                return None
            self._fail("com nome/expressão não suportada "
                       "(só valores literais)")
        self._fail("inválido")

    def _object(self) -> dict:
        self._expect("{")
        result = {}
        if self._peek() == "}":
            self.pos += 1
            return result
        while True:
            char = self._peek()
            if char in ("'", "\""):
                key = self._string()
            else:
                word = re.match(r"[A-Za-z_$][\w$]*",
                                self.text[self.pos:])
                if not word:
                    self._fail("com chave não suportada")
                key = word.group()
                self.pos += len(key)
            if key in result:
                self._fail("com campo duplicado")
            self._expect(":")
            result[key] = self._value()
            char = self._peek()
            if char == ",":
                self.pos += 1
                if self._peek() == "}":
                    self.pos += 1
                    return result
                continue
            if char == "}":
                self.pos += 1
                return result
            self._fail("inválido")

    def _array(self) -> list:
        self._expect("[")
        result = []
        if self._peek() == "]":
            self.pos += 1
            return result
        while True:
            result.append(self._value())
            char = self._peek()
            if char == ",":
                self.pos += 1
                if self._peek() == "]":
                    self.pos += 1
                    return result
                continue
            if char == "]":
                self.pos += 1
                return result
            self._fail("inválido")

    def _string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out = []
        escapes = {"n": "\n", "t": "\t", "r": "\r",
                   "b": "\b", "f": "\f", "v": "\v", "0": "\0"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char == quote:
                return "".join(out)
            if quote == "`" and char == "$" and self.pos < len(
                    self.text) and self.text[self.pos] == "{":
                self._fail("com template interpolado "
                           "não suportado")
            if char == "\\":
                if self.pos >= len(self.text):
                    break
                esc = self.text[self.pos]
                self.pos += 1
                if esc in escapes:
                    out.append(escapes[esc])
                elif esc == "x":
                    digits = self.text[self.pos:self.pos + 2]
                    if len(digits) != 2 or not all(
                            c in "0123456789abcdefABCDEF"
                            for c in digits):
                        self._fail("com escape inválido")
                    out.append(chr(int(digits, 16)))
                    self.pos += 2
                elif esc == "u":
                    digits = self.text[self.pos:self.pos + 4]
                    if len(digits) != 4 or not all(
                            c in "0123456789abcdefABCDEF"
                            for c in digits):
                        self._fail("com escape inválido")
                    out.append(chr(int(digits, 16)))
                    self.pos += 4
                elif esc == "\n":
                    continue  # continuação de linha
                else:
                    out.append(esc)
            elif char == "\n" and quote != "`":
                self._fail("com string não fechada")
            else:
                out.append(char)
        self._fail("com string não fechada")

    def _number(self):
        match = re.match(
            r"[+-]?(?:0[xX][0-9a-fA-F]+|"
            r"(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)",
            self.text[self.pos:])
        if not match:
            self._fail("com número inválido")
        token = match.group()
        self.pos += len(token)
        if re.match(r"[+-]?0[xX]", token):
            sign = -1 if token.startswith("-") else 1
            return sign * int(token.lstrip("+-"), 16)
        if any(c in token for c in ".eE"):
            return float(token)
        return int(token)


def _js_records(text: str) -> list[dict]:
    """Dump JS/JSON5 de ferramenta web/console.

    "[{key: 'AB00CD', mask_flags: 'F2', ...},]" caía no
    caminho JSON e morria como "JSON/NDJSON inválido na
    linha 1". A estrutura convertida é a mesma do JSON
    (lista de objetos, indexado pela chave, {records: [...]},
    slots por nome) e passa pelo caminho validado; arrays
    posicionais 3/7 também carregam.
    """
    parsed = _JsParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Objeto JS/JSON5 posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item) for item in parsed]
        raise MaskFlagsError(
            "Objeto JS/JSON5 posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


def _looks_like_php(stripped: str) -> bool:
    # Dump PHP de ferramenta web: var_export ("array (...)",
    # "['key' => ...]", "<?php return [...];", "$records =")
    # ou print_r ("Array ( [key] => ... )"). Lua usa "=" sem
    # ">", JS usa ":"; "=>" com coluna conhecida é PHP.
    if stripped.startswith("<?php"):
        return True
    if re.match(r"(?:return\s+)?(?:array\s*\(|\$\w+\s*=|"
                r"Array\s*\()", stripped):
        return True
    # "=>" fora de "{" inicial (hash Ruby) só aparece em PHP
    # entre os formatos aceitos; cobre também o posicional
    # "[['AB00CD', 'F2', ...]]" sem nome de coluna, que sem
    # isto caía no JSON. Posicional sem "=>" segue no caminho
    # Python/JSON, que carrega as mesmas linhas.
    return "=>" in stripped and not stripped.startswith("{")


class _PhpParser:
    """Array PHP estrito (var_export): nada é executado.

    Só valores literais (array/string/número/bool/null),
    comentários e vírgula final. Chave duplicada recusa (PHP
    ficaria com a última em silêncio, inclusive após coerção
    de chave numérica em string p/ int); variável, chamada,
    concatenação "." e interpolação "$" em aspas duplas
    recusam nomeados, sem vazar a chave.
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Array PHP {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith(("//", "#"), self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                end = self.text.find("*/", self.pos + 2)
                if end < 0:
                    self._fail("com comentário não fechado")
                self.pos = end + 2
            else:
                return

    def _peek(self) -> str:
        self._skip()
        return self.text[self.pos] if self.pos < len(
            self.text) else ""

    def _expect(self, char: str):
        if self._peek() != char:
            self._fail("inválido")
        self.pos += 1

    def parse(self):
        self._skip()
        prefix = re.match(
            r"(?:<\?php\s*)?(?:return\s+|\$\w+\s*=\s*)?",
            self.text[self.pos:])
        self.pos += prefix.end()
        value = self._value()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ";":
            self.pos += 1
            self._skip()
        if self.text.startswith("?>", self.pos):
            self.pos += 2
            self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _value(self):
        char = self._peek()
        if char == "[":
            return self._array("]")
        if char in ("'", "\""):
            return self._string()
        if char == "$":
            self._fail("com variável não suportada "
                       "(só valores literais)")
        if char and (char.isdigit() or char in "+-."):
            return self._number()
        word = re.match(r"[A-Za-z_]\w*",
                        self.text[self.pos:])
        if word:
            name = word.group()
            lowered = name.casefold()
            if lowered == "array":
                self.pos += len(name)
                self._expect("(")
                return self._array(")", opened=True)
            if lowered in ("true", "false"):
                self.pos += len(name)
                return lowered == "true"
            if lowered == "null":
                self.pos += len(name)
                return None
            self._fail("com nome/expressão não suportada "
                       "(só valores literais)")
        self._fail("inválido")

    def _array(self, closer: str, opened: bool = False):
        if not opened:
            self._expect("[")
        items = {}
        next_index = 0
        if self._peek() == closer:
            self.pos += 1
            return []
        while True:
            first = self._value()
            if self.text.startswith("=>", self.pos) or (
                    self._peek() == "=" and self.text.startswith(
                        "=>", self.pos)):
                self.pos += 2
                if isinstance(first, bool) or not isinstance(
                        first, (str, int)):
                    self._fail("com chave não suportada")
                # Coerção do PHP: string de inteiro canônico
                # vira int ("0" e 0 são a mesma chave).
                if isinstance(first, str) and re.fullmatch(
                        r"-?(?:0|[1-9]\d*)", first):
                    first = int(first)
                key = first
                value = self._value()
            else:
                key, value = next_index, first
            if key in items:
                self._fail("com campo duplicado")
            items[key] = value
            if isinstance(key, int):
                next_index = max(next_index, key + 1)
            char = self._peek()
            if char == ",":
                self.pos += 1
                if self._peek() == closer:
                    self.pos += 1
                    break
                continue
            if char == closer:
                self.pos += 1
                break
            if char == ".":
                self._fail("com concatenação não suportada")
            self._fail("inválido")
        if list(items) == list(range(len(items))):
            return list(items.values())
        return {str(k): v for k, v in items.items()}

    def _string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out = []
        escapes = {"n": "\n", "t": "\t", "r": "\r",
                   "v": "\v", "e": "\x1b", "f": "\f",
                   "\\": "\\", '"': '"', "$": "$"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char == quote:
                return "".join(out)
            if quote == '"' and char == "$" and self.pos < len(
                    self.text) and (
                    self.text[self.pos].isalpha()
                    or self.text[self.pos] in "_{"):
                self._fail("com interpolação não suportada")
            if char == "\\":
                if self.pos >= len(self.text):
                    break
                esc = self.text[self.pos]
                if quote == "'":
                    # Em aspas simples só \\ e \' escapam;
                    # o resto é literal, como no PHP.
                    if esc in "\\'":
                        out.append(esc)
                        self.pos += 1
                    else:
                        out.append(char)
                    continue
                self.pos += 1
                if esc in escapes:
                    out.append(escapes[esc])
                elif esc == "x":
                    digits = re.match(
                        r"[0-9a-fA-F]{1,2}",
                        self.text[self.pos:])
                    if not digits:
                        self._fail("com escape inválido")
                    out.append(chr(int(digits.group(), 16)))
                    self.pos += len(digits.group())
                elif esc in "01234567":
                    digits = re.match(
                        r"[0-7]{1,3}", self.text[self.pos - 1:])
                    out.append(chr(int(digits.group(), 8)))
                    self.pos += len(digits.group()) - 1
                else:
                    out.append("\\" + esc)
            else:
                out.append(char)
        self._fail("com string não fechada")

    def _number(self):
        match = re.match(
            r"[+-]?(?:0[xX][0-9a-fA-F_]+|0[bB][01_]+|"
            r"(?:\d[\d_]*\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)",
            self.text[self.pos:])
        if not match:
            self._fail("com número inválido")
        token = match.group().replace("_", "")
        self.pos += len(match.group())
        if re.match(r"[+-]?0[xXbB]", token):
            sign = -1 if token.startswith("-") else 1
            return sign * int(token.lstrip("+-"), 0)
        if any(c in token for c in ".eE"):
            return float(token)
        return int(token)


def _php_print_r(text: str):
    """Saída de print_r: "Array ( [key] => AB00CD ... )".

    Valores sem aspas até a próxima chave/fechamento; campo
    duplicado recusa nomeado, sem vazar a chave.
    """
    pos = 0

    def fail(detail):
        raise MaskFlagsError(
            f"Array PHP (print_r) {detail} na exportação.")

    def parse_array():
        nonlocal pos
        match = re.match(r"\s*Array\s*\(", text[pos:])
        if not match:
            fail("inválido")
        pos += match.end()
        items = {}
        while True:
            match = re.match(r"\s*\)", text[pos:])
            if match:
                pos += match.end()
                break
            match = re.match(r"\s*\[([^\]]*)\]\s*=>",
                             text[pos:])
            if not match:
                fail("inválido")
            key = match.group(1).strip()
            pos += match.end()
            if key in items:
                fail("com campo duplicado")
            if re.match(r"\s*Array\s*\(", text[pos:]):
                items[key] = parse_array()
            else:
                end = re.search(r"\n\s*(?:\[|\))", text[pos:])
                stop = pos + end.start() if end else len(text)
                items[key] = text[pos:stop].strip()
                pos = stop
        if list(items) == [str(i) for i in range(len(items))]:
            return list(items.values())
        return items

    value = parse_array()
    if text[pos:].strip():
        fail("com conteúdo após o valor")
    return value


def _php_records(text: str) -> list[dict]:
    """Dump PHP de ferramenta web (var_export/print_r).

    "array (array ('key' => 'AB00CD', ...))" caía no caminho
    CSV e morria como "sem cabeçalho reconhecido". A estrutura
    convertida é a mesma do JSON (lista de arrays, indexado
    pela chave, ['records' => [...]], slots por nome) e passa
    pelo caminho validado; posicionais 3/7 também carregam.
    """
    stripped = text.strip()
    if re.match(r"Array\s*\(", stripped):
        parsed = _php_print_r(stripped)
    else:
        parsed = _PhpParser(stripped).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Array PHP posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item) for item in parsed]
        raise MaskFlagsError(
            "Array PHP posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


def _looks_like_ruby(stripped: str) -> bool:
    # Hash Ruby (inspect/dump de ferramenta): chave símbolo
    # (":key =>"), "%w[...]" ou "nil" não existem em PHP/JS;
    # hash solto "{... => ...}" também é Ruby (PHP usa "[...]"
    # ou "array (...)"). Rocket com chave string dentro de
    # lista é ambíguo com PHP e só chega aqui como fallback.
    if re.search(r":[A-Za-z_]\w*\s*=>|%[wi][\[\(\{<|]",
                 stripped):
        return True
    if stripped.startswith("{") and "=>" in stripped:
        return True
    return stripped[0] in "[{" and bool(
        re.search(r"\bnil\b", stripped)) and bool(re.search(
            r"(?:key|mask_?flags|mask_?textures)\s*[:=]",
            stripped, re.IGNORECASE))


class _RubyParser:
    """Hash Ruby estrito (inspect): nada é executado.

    Só valores literais (hash/array/string/símbolo/%w/
    número/true/false/nil), comentários "#" e vírgula final.
    Chave duplicada recusa (Ruby ficaria com a última em
    silêncio, inclusive símbolo vs string da mesma coluna);
    interpolação "#{}", chamada, constante e concatenação
    recusam nomeados, sem vazar a chave.
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Hash Ruby {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text[self.pos] == "#":
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            else:
                return

    def parse(self):
        self._skip()
        # Atribuição simples ("records = [...]") de dump.
        match = re.match(r"[A-Za-z_]\w*\s*=(?![=>])",
                         self.text[self.pos:])
        if match:
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _value(self):
        self._skip()
        if self.pos >= len(self.text):
            self._fail("incompleto")
        char = self.text[self.pos]
        if char == "{":
            return self._hash()
        if char == "[":
            return self._array()
        if char in ("'", "\""):
            return self._string()
        if char == ":":
            match = re.match(r":([A-Za-z_]\w*[!?=]?)",
                             self.text[self.pos:])
            if not match:
                self._fail("com símbolo não suportado")
            self.pos += match.end()
            return match.group(1)
        if char == "%":
            return self._word_array()
        match = re.match(
            r"(?:0[xX][0-9A-Fa-f_]+|-?\d[\d_]*(?:\.\d+)?)"
            r"(?![\w.])", self.text[self.pos:])
        if match:
            self.pos += match.end()
            token = match.group(0).replace("_", "")
            return int(token, 16) if token.lower().startswith(
                ("0x", "-0x")) else (
                float(token) if "." in token else int(token))
        for word, value in (("true", True), ("false", False),
                            ("nil", None)):
            if self.text.startswith(word, self.pos) and not (
                    self.pos + len(word) < len(self.text)
                    and (self.text[self.pos + len(word)]
                         .isalnum()
                         or self.text[self.pos + len(word)]
                         == "_")):
                self.pos += len(word)
                return value
        self._fail("com nome/expressão não suportada "
                   "(só valores literais)")

    def _string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out = []
        escapes = {"n": "\n", "t": "\t", "r": "\r",
                   "\\": "\\", "'": "'", '"': '"'}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == quote:
                self.pos += 1
                return "".join(out)
            if quote == '"' and self.text.startswith(
                    "#{", self.pos):
                self._fail("com interpolação não suportada")
            if char == "\\" and self.pos + 1 < len(self.text):
                nxt = self.text[self.pos + 1]
                if quote == "'" and nxt not in "\\'":
                    out.append(char)
                    self.pos += 1
                    continue
                out.append(escapes.get(nxt, nxt))
                self.pos += 2
                continue
            out.append(char)
            self.pos += 1
        self._fail("com string não terminada")

    def _word_array(self) -> list:
        match = re.match(r"%[wi]([\[\(\{<|])",
                         self.text[self.pos:])
        if not match:
            self._fail("com literal % não suportado")
        close = {"[": "]", "(": ")", "{": "}",
                 "<": ">", "|": "|"}[match.group(1)]
        self.pos += match.end()
        end = self.text.find(close, self.pos)
        if end < 0:
            self._fail("com %w não terminado")
        words = self.text[self.pos:end].split()
        self.pos = end + 1
        return words

    def _array(self) -> list:
        self.pos += 1
        items = []
        while True:
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "]":
                self.pos += 1
                return items
            items.append(self._value())
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "]":
                continue
            self._fail("inválido")

    def _hash(self) -> dict:
        self.pos += 1
        result = {}
        while True:
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "}":
                self.pos += 1
                return result
            # "key:" (sintaxe nova) ou chave literal "=>".
            match = re.match(r"([A-Za-z_]\w*):(?![\w:])",
                             self.text[self.pos:])
            if match:
                key = match.group(1)
                self.pos += match.end()
            else:
                key = self._value()
                if not isinstance(key, (str, int)):
                    self._fail("com chave não suportada")
                self._skip()
                if not self.text.startswith("=>", self.pos):
                    self._fail("inválido (esperado =>)")
                self.pos += 2
            if key in result:
                self._fail("com campo duplicado")
            result[key] = self._value()
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "}":
                continue
            self._fail("inválido")


def _ruby_records(text: str) -> list[dict]:
    """Dump Ruby de ferramenta (inspect/hash literal).

    "[{:key => 'AB00CD', ...}]" caía no caminho PHP e morria
    como "Array PHP inválido"; "%w[...]" e "nil" morriam no
    JS. A estrutura convertida é a mesma do JSON (lista de
    hashes, indexado pela chave, {records: [...]}, slots por
    nome) e passa pelo caminho validado; posicionais 3/7
    também carregam.
    """
    parsed = _RubyParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Hash Ruby posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item) for item in parsed]
        raise MaskFlagsError(
            "Hash Ruby posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


def _looks_like_perl(stripped: str) -> bool:
    # Dump Perl (Data::Dumper/ferramenta): "$VAR1 =", "my $x =",
    # "qw(...)", "undef", "bless(" e chave bareword ("key =>")
    # não existem em PHP (chave entre aspas) nem em Ruby
    # (símbolo/string/"key:"); "$records = [['key' => ...]]"
    # segue PHP.
    if re.match(r"(?:my|our|local)\s+[\$@%]\w+\s*=", stripped):
        return True
    if re.match(r"\$VAR\d+\s*=", stripped):
        return True
    if re.search(r"\bqw\s*[\(\[\{</|!#]|\bbless\s*\(",
                 stripped):
        return True
    if "=>" in stripped and re.search(
            r"(?<![\w'\":$])(?:key|mask_?flags|mask_?textures|"
            r"records|slot[0-4])\s*=>", stripped, re.IGNORECASE):
        return True
    return "=>" in stripped and bool(
        re.search(r"\bundef\b", stripped))


class _PerlParser:
    """Dump Perl estrito (Data::Dumper): nada é executado.

    Só valores literais (hash/array/lista/string/q/qq/qw/
    número/undef, "bless({...}, 'Classe')" desembrulhado),
    comentários "#" e vírgula final. Chave duplicada recusa
    (Perl ficaria com a última em silêncio); variável como
    valor, chamada, interpolação "$"/"@" em aspas duplas e
    concatenação "." recusam nomeados, sem vazar a chave.
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Dump Perl {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text[self.pos] == "#":
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            else:
                return

    def parse(self):
        self._skip()
        # Atribuição de dump: "$VAR1 =", "my $records =".
        match = re.match(
            r"(?:(?:my|our|local)\s+)?[\$@%]\w+\s*=(?![=>])"
            r"|return\s+", self.text[self.pos:])
        if match:
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _value(self):
        self._skip()
        if self.pos >= len(self.text):
            self._fail("incompleto")
        char = self.text[self.pos]
        if char == "{":
            return self._hash()
        if char == "[":
            return self._sequence("]")
        if char == "(":
            return self._sequence(")")
        if char in ("'", "\""):
            return self._string()
        match = re.match(r"(qw|qq|q)\s*([\(\[\{</|!#])",
                         self.text[self.pos:])
        if match:
            return self._quoted(match)
        if self.text.startswith("bless", self.pos):
            return self._bless()
        match = re.match(
            r"(?:0[xX][0-9A-Fa-f_]+|-?\d[\d_]*(?:\.\d+)?)"
            r"(?![\w.])", self.text[self.pos:])
        if match:
            self.pos += match.end()
            token = match.group(0).replace("_", "")
            return int(token, 16) if token.lower().startswith(
                ("0x", "-0x")) else (
                float(token) if "." in token else int(token))
        if re.match(r"undef(?![\w])", self.text[self.pos:]):
            self.pos += len("undef")
            return None
        self._fail("com nome/expressão não suportada "
                   "(só valores literais)")

    def _bless(self):
        # Data::Dumper de objeto: bless( {...}, 'Classe' ).
        # Só desembrulha o literal; a classe é descartada e
        # nada é instanciado.
        match = re.match(r"bless\s*\(\s*", self.text[self.pos:])
        if not match:
            self._fail("com nome/expressão não suportada "
                       "(só valores literais)")
        self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos >= len(self.text) \
                or self.text[self.pos] != ",":
            self._fail("inválido (bless sem classe)")
        self.pos += 1
        self._skip()
        if self.pos >= len(self.text) \
                or self.text[self.pos] not in "'\"":
            self._fail("inválido (bless sem classe)")
        self._string()
        self._skip()
        if self.pos >= len(self.text) \
                or self.text[self.pos] != ")":
            self._fail("inválido")
        self.pos += 1
        return value

    def _quoted(self, match):
        kind, opening = match.group(1), match.group(2)
        close = {"(": ")", "[": "]", "{": "}",
                 "<": ">"}.get(opening, opening)
        self.pos += match.end()
        if opening in "([{<":
            depth, start = 1, self.pos
            while self.pos < len(self.text):
                char = self.text[self.pos]
                if char == "\\":
                    self.pos += 2
                    continue
                if char == opening:
                    depth += 1
                elif char == close:
                    depth -= 1
                    if depth == 0:
                        break
                self.pos += 1
            if depth:
                self._fail("com q/qw não terminado")
            inner = self.text[start:self.pos]
            self.pos += 1
        else:
            end = self.text.find(close, self.pos)
            if end < 0:
                self._fail("com q/qw não terminado")
            inner = self.text[self.pos:end]
            self.pos = end + 1
        if kind == "qw":
            return inner.split()
        if kind == "qq" and re.search(r"[\$@]\w", inner):
            self._fail("com interpolação não suportada")
        return inner.replace("\\" + close, close)

    def _string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out = []
        escapes = {"n": "\n", "t": "\t", "r": "\r",
                   "\\": "\\", "'": "'", '"': '"'}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == quote:
                self.pos += 1
                return "".join(out)
            if quote == '"' and char in "$@":
                self._fail("com interpolação não suportada")
            if char == "\\" and self.pos + 1 < len(self.text):
                nxt = self.text[self.pos + 1]
                if quote == "'" and nxt not in "\\'":
                    out.append(char)
                    self.pos += 1
                    continue
                out.append(escapes.get(nxt, nxt))
                self.pos += 2
                continue
            out.append(char)
            self.pos += 1
        self._fail("com string não terminada")

    def _sequence(self, close: str) -> list:
        self.pos += 1
        items = []
        while True:
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == close:
                self.pos += 1
                return items
            # "qw(...)" é lista: dentro de "[...]"/"(...)"
            # o Perl achata ("[qw(A B)]" tem 2 elementos).
            if re.match(r"qw\s*[\(\[\{</|!#]",
                        self.text[self.pos:]):
                items.extend(self._value())
            else:
                items.append(self._value())
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == close:
                continue
            self._fail("inválido")

    def _hash(self) -> dict:
        self.pos += 1
        result = {}
        while True:
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "}":
                self.pos += 1
                return result
            # "key =>" (bareword autoquotada) ou chave
            # literal "=>".
            match = re.match(r"([A-Za-z_]\w*)\s*=>",
                             self.text[self.pos:])
            if match:
                key = match.group(1)
                self.pos += match.end()
            else:
                key = self._value()
                if not isinstance(key, (str, int)):
                    self._fail("com chave não suportada")
                self._skip()
                if not self.text.startswith("=>", self.pos):
                    self._fail("inválido (esperado =>)")
                self.pos += 2
            if key in result:
                self._fail("com campo duplicado")
            result[key] = self._value()
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "}":
                continue
            self._fail("inválido")


def _perl_records(text: str) -> list[dict]:
    """Dump Perl de ferramenta (Data::Dumper/hash literal).

    "$VAR1 = [{ 'key' => ... }];" caía no caminho Ruby e
    morria como "nome/expressão não suportada". A estrutura
    convertida é a mesma do JSON (lista de hashes, indexado
    pela chave, {records => [...]}, slots por nome) e passa
    pelo caminho validado; posicionais 3/7 também carregam.
    """
    parsed = _PerlParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump Perl posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item) for item in parsed]
        raise MaskFlagsError(
            "Dump Perl posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


def _looks_like_powershell(stripped: str) -> bool:
    # Dump PowerShell (ferramenta Windows): hashtable "@{",
    # "[PSCustomObject]@{" e "$records = @(...)" não existem
    # em Perl/Ruby/PHP (Data::Dumper não emite "@{"); sem
    # isto caía no TOML/Ruby e morria nomeado.
    if stripped.startswith("@(") or re.search(
            r"@\{|\[PSCustomObject\]|\[ordered\]\s*@\{",
            stripped, re.IGNORECASE):
        return True
    return bool(re.match(
        r"\$[A-Za-z_]\w*\s*=\s*@[\(\{'\"]", stripped))


class _PowerShellParser:
    """Dump PowerShell estrito (hashtable/array): nada é
    executado.

    Só valores literais ("@{...}", "@(...)", "(...)",
    "[PSCustomObject]@{...}", "[ordered]@{...}", string
    simples/dupla/here-string, número, "$null/$true/$false"),
    comentários "#" e "<# #>". Separador de item é vírgula,
    ";" ou quebra de linha, como no PowerShell. Chave
    duplicada recusa inclusive mudando a caixa (hashtable do
    PowerShell é case-insensitive e o dump perderia um
    campo); variável como valor, comando, método,
    interpolação "$" em aspas duplas e concatenação "+"
    recusam nomeados, sem vazar a chave.
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Dump PowerShell {detail} na exportação.")

    def _skip(self) -> bool:
        """Espaço/comentário; True se houve separador
        (quebra de linha ou ";") no caminho."""
        separated = False
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == ";":
                separated = True
                self.pos += 1
            elif char.isspace():
                separated = separated or char in "\n\r"
                self.pos += 1
            elif self.text.startswith("<#", self.pos):
                end = self.text.find("#>", self.pos + 2)
                if end < 0:
                    self._fail("com comentário não terminado")
                separated = separated or "\n" in \
                    self.text[self.pos:end]
                self.pos = end + 2
            elif char == "#":
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            else:
                return separated
        return separated

    def parse(self):
        self._skip()
        # Atribuição de dump: "$records = @(...)".
        match = re.match(r"\$[A-Za-z_]\w*\s*=(?![=])\s*",
                         self.text[self.pos:])
        if match:
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _value(self):
        self._skip()
        if self.pos >= len(self.text):
            self._fail("incompleto")
        # Cast literal: "[PSCustomObject]@{...}",
        # "[ordered]@{...}", "[int]242" — só desembrulha.
        match = re.match(
            r"\[(?:PSCustomObject|ordered|string|int|long|"
            r"double|bool|array|hashtable)\]\s*",
            self.text[self.pos:], re.IGNORECASE)
        if match:
            self.pos += match.end()
            return self._value()
        if self.text.startswith("@{", self.pos):
            return self._hashtable()
        if self.text.startswith("@(", self.pos):
            return self._sequence(")")
        if self.text.startswith(("@'", '@"'), self.pos):
            return self._here_string()
        char = self.text[self.pos]
        if char == "(":
            return self._sequence(")", grouping=True)
        if char in ("'", "\""):
            return self._string()
        match = re.match(
            r"\$(null|true|false)(?![\w])",
            self.text[self.pos:], re.IGNORECASE)
        if match:
            self.pos += match.end()
            return {"null": None, "true": True,
                    "false": False}[match.group(1).casefold()]
        match = re.match(
            r"(?:0[xX][0-9A-Fa-f]+|-?\d+(?:\.\d+)?"
            r"(?:[eE][+-]?\d+)?)(?![\w.])",
            self.text[self.pos:])
        if match:
            self.pos += match.end()
            token = match.group(0)
            if token.casefold().lstrip("-").startswith("0x"):
                return int(token, 16)
            return float(token) if any(
                c in token for c in ".eE") else int(token)
        self._fail("com nome/expressão não suportada "
                   "(só valores literais)")

    def _string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out = []
        escapes = {"n": "\n", "t": "\t", "r": "\r",
                   "0": "\0", "`": "`", "$": "$",
                   '"': '"', "'": "'"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == quote:
                # Aspas simples: '' é uma aspa literal.
                if quote == "'" and self.text.startswith(
                        "''", self.pos):
                    out.append("'")
                    self.pos += 2
                    continue
                self.pos += 1
                return "".join(out)
            if quote == '"' and char == "$":
                self._fail("com interpolação não suportada")
            if quote == '"' and char == "`" \
                    and self.pos + 1 < len(self.text):
                nxt = self.text[self.pos + 1]
                out.append(escapes.get(nxt, nxt))
                self.pos += 2
                continue
            out.append(char)
            self.pos += 1
        self._fail("com string não terminada")

    def _here_string(self) -> str:
        quote = self.text[self.pos + 1]
        end = self.text.find("\n" + quote + "@", self.pos + 2)
        if end < 0:
            self._fail("com here-string não terminada")
        inner = self.text[self.pos + 2:end]
        self.pos = end + 3
        inner = inner.lstrip("\r\n")
        if quote == '"' and re.search(r"(?<!`)\$[\w(]", inner):
            self._fail("com interpolação não suportada")
        return inner.replace("`$", "$")

    def _separator(self, close: str) -> bool:
        """Após um item: True se a sequência continua."""
        separated = self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ",":
            self.pos += 1
            return True
        if self.pos < len(self.text) \
                and self.text[self.pos] == close:
            return False
        if separated:
            return True
        self._fail("inválido (esperado separador)")

    def _sequence(self, close: str, grouping=False) -> list:
        # "@(...)" é array; "(...)" solto é agrupamento ou
        # lista por vírgula ("('A','B')").
        self.pos += 2 if self.text.startswith(
            "@(", self.pos) else 1
        items = []
        while True:
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == close:
                self.pos += 1
                break
            items.append(self._value())
            if not self._separator(close):
                self.pos += 1  # fecha
                break
        if grouping and len(items) == 1:
            return items[0]
        return items

    def _hashtable(self) -> dict:
        self.pos += 2
        result, seen = {}, set()
        while True:
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "}":
                self.pos += 1
                return result
            match = re.match(r"([A-Za-z_]\w*)\s*=",
                             self.text[self.pos:])
            if match:
                key = match.group(1)
                self.pos += match.end()
            else:
                key = self._value()
                if not isinstance(key, (str, int)):
                    self._fail("com chave não suportada")
                self._skip()
                if self.pos >= len(self.text) \
                        or self.text[self.pos] != "=":
                    self._fail("inválido (esperado =)")
                self.pos += 1
            folded = str(key).casefold()
            if folded in seen:
                self._fail("com campo duplicado")
            seen.add(folded)
            result[key] = self._value()
            if not self._separator("}"):
                self.pos += 1  # fecha
                return result


def _powershell_records(text: str) -> list[dict]:
    """Dump PowerShell de ferramenta Windows (hashtable/
    PSCustomObject).

    "@(@{key='AB00CD'; ...})" caía no TOML e
    "$records = @(...)" no Ruby, morrendo nomeados. A
    estrutura convertida é a mesma do JSON (lista de
    hashtables, indexado pela chave, @{records=@(...)},
    slots por nome) e passa pelo caminho validado;
    posicionais 3/7 também carregam.
    """
    parsed = _PowerShellParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump PowerShell posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item)
                    for item in parsed]
        raise MaskFlagsError(
            "Dump PowerShell posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


def _looks_like_csharp(stripped: str) -> bool:
    # Dump C# (ferramenta .NET): "new[] { new { ... } }",
    # "var records = new List<...> { ... }" e Dictionary não
    # existem nos formatos anteriores; sem isto caía no TOML
    # e morria nomeado.
    return bool(re.match(
        r"(?:var\s+[A-Za-z_]\w*\s*=\s*)?new\s*"
        r"(?:\[\s*\]|\{|<|[A-Z][\w.]*(?:\s*<[^;{}]*>)?\s*[\{(])",
        stripped))


class _CSharpParser:
    """Dump C# estrito (object/collection initializer):
    nada é executado.

    Só valores literais ("new { ... }", "new Tipo { ... }",
    "new[] { ... }", "new List<T> { ... }", Dictionary com
    "[chave] = valor" ou "{ chave, valor }", string comum/
    verbatim, char, número com sufixo, "null/true/false"),
    comentários "//" e "/* */". Campo duplicado, variável,
    método, interpolação "$" e concatenação "+" recusam
    nomeados, sem vazar a chave.
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Dump C# {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                end = self.text.find("*/", self.pos + 2)
                if end < 0:
                    self._fail("com comentário não terminado")
                self.pos = end + 2
            else:
                return

    def parse(self):
        self._skip()
        match = re.match(r"var\s+[A-Za-z_]\w*\s*=(?![=])\s*",
                         self.text[self.pos:])
        if match:
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _value(self):
        self._skip()
        if self.pos >= len(self.text):
            self._fail("incompleto")
        if re.match(r"new(?![\w])", self.text[self.pos:]):
            return self._new()
        char = self.text[self.pos]
        if char == "{":
            return self._braces()
        if char == '"':
            return self._string()
        if self.text.startswith('@"', self.pos):
            return self._verbatim()
        if self.text.startswith('$"', self.pos) or \
                self.text.startswith('$@"', self.pos) or \
                self.text.startswith('@$"', self.pos):
            self._fail("com interpolação não suportada")
        if char == "'":
            return self._char()
        match = re.match(r"(null|true|false)(?![\w])",
                         self.text[self.pos:])
        if match:
            self.pos += match.end()
            return {"null": None, "true": True,
                    "false": False}[match.group(1)]
        match = re.match(
            r"(?:0[xX][0-9A-Fa-f_]+|-?\d[\d_]*"
            r"(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?)"
            r"[uUlLfFdDmM]*(?![\w.])",
            self.text[self.pos:])
        if match:
            token = match.group(0).rstrip("uUlLfFdDmM") \
                .replace("_", "")
            self.pos += match.end()
            if token.casefold().lstrip("-").startswith("0x"):
                return int(token, 16)
            return float(token) if any(
                c in token for c in ".eE") else int(token)
        self._fail("com nome/expressão não suportada "
                   "(só valores literais)")

    def _new(self):
        self.pos += 3
        self._skip()
        # Tipo opcional: "[]", "Tipo", "Tipo<T>", "Tipo[]".
        match = re.match(
            r"(?:\[\s*\]|[A-Za-z_][\w.]*"
            r"(?:\s*<[^;{}()]*>)?(?:\s*\[\s*\])?)\s*",
            self.text[self.pos:])
        if match:
            self.pos += match.end()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == "(":
            # Construtor sem argumentos: "new Tipo() { ... }".
            if not re.match(r"\(\s*\)", self.text[self.pos:]):
                self._fail("com construtor não suportado "
                           "(só initializer literal)")
            self.pos = self.text.index(")", self.pos) + 1
            self._skip()
        if self.pos >= len(self.text) \
                or self.text[self.pos] != "{":
            self._fail("inválido (esperado { do initializer)")
        return self._braces()

    def _braces(self):
        """"{ ... }": objeto (campo = valor), Dictionary
        ("[chave] = valor" / "{ chave, valor }") ou lista."""
        self.pos += 1
        items, result, mode = [], {}, None
        while True:
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "}":
                self.pos += 1
                break
            field = re.match(r"@?([A-Za-z_]\w*)\s*=(?![=])",
                             self.text[self.pos:])
            if field and mode in (None, "object"):
                mode = "object"
                key = field.group(1)
                self.pos += field.end()
                if key in result:
                    self._fail("com campo duplicado")
                result[key] = self._value()
            elif self.pos < len(self.text) \
                    and self.text[self.pos] == "[" \
                    and mode in (None, "dict"):
                mode = "dict"
                self.pos += 1
                key = self._value()
                self._skip()
                if self.pos >= len(self.text) \
                        or self.text[self.pos] != "]":
                    self._fail("inválido (esperado ])")
                self.pos += 1
                self._skip()
                if self.pos >= len(self.text) \
                        or self.text[self.pos] != "=":
                    self._fail("inválido (esperado =)")
                self.pos += 1
                if not isinstance(key, (str, int)):
                    self._fail("com chave não suportada")
                if key in result:
                    self._fail("com campo duplicado")
                result[key] = self._value()
            elif self.pos < len(self.text) \
                    and self.text[self.pos] == "{" \
                    and mode in (None, "dict"):
                # Entrada Dictionary "{ chave, valor }": só
                # vira dict se tiver exatamente 2 itens e o
                # primeiro for chave escalar.
                save = self.pos
                entry = self._braces()
                if isinstance(entry, list) and len(entry) == 2 \
                        and isinstance(entry[0], (str, int)) \
                        and isinstance(entry[1], (dict, list)):
                    mode = "dict"
                    if entry[0] in result:
                        self._fail("com campo duplicado")
                    result[entry[0]] = entry[1]
                elif mode == "dict":
                    self._fail("com entrada de Dictionary "
                               "inválida")
                else:
                    mode = "list"
                    items.append(entry)
                    _ = save
            else:
                if mode in ("object", "dict"):
                    self._fail("inválido (mistura de formas)")
                mode = "list"
                items.append(self._value())
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "}":
                continue
            self._fail("inválido (esperado , ou })")
        return result if mode in ("object", "dict") else items

    def _string(self) -> str:
        self.pos += 1
        out = []
        escapes = {"n": "\n", "t": "\t", "r": "\r",
                   "0": "\0", "\\": "\\", '"': '"',
                   "'": "'", "a": "\a", "b": "\b",
                   "f": "\f", "v": "\v"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == '"':
                self.pos += 1
                return "".join(out)
            if char == "\\" and self.pos + 1 < len(self.text):
                nxt = self.text[self.pos + 1]
                if nxt in "xuU":
                    width = {"x": 2, "u": 4, "U": 8}[nxt]
                    digits = self.text[
                        self.pos + 2:self.pos + 2 + width]
                    if len(digits) != width or not all(
                            c in "0123456789abcdefABCDEF"
                            for c in digits):
                        self._fail("com escape inválido")
                    out.append(chr(int(digits, 16)))
                    self.pos += 2 + width
                    continue
                if nxt not in escapes:
                    self._fail("com escape inválido")
                out.append(escapes[nxt])
                self.pos += 2
                continue
            if char == "\n":
                self._fail("com string não terminada")
            out.append(char)
            self.pos += 1
        self._fail("com string não terminada")

    def _verbatim(self) -> str:
        self.pos += 2
        out = []
        while self.pos < len(self.text):
            if self.text.startswith('""', self.pos):
                out.append('"')
                self.pos += 2
                continue
            if self.text[self.pos] == '"':
                self.pos += 1
                return "".join(out)
            out.append(self.text[self.pos])
            self.pos += 1
        self._fail("com string não terminada")

    def _char(self) -> str:
        match = re.match(r"'(\\.|[^'\\])'", self.text[self.pos:])
        if not match:
            self._fail("com char inválido")
        self.pos += match.end()
        token = match.group(1)
        if token.startswith("\\"):
            return {"n": "\n", "t": "\t", "r": "\r",
                    "0": "\0"}.get(token[1], token[1])
        return token


def _csharp_records(text: str) -> list[dict]:
    """Dump C# de ferramenta .NET (object/collection
    initializer).

    "new[] { new { ... } }" caía no TOML e morria nomeado.
    A estrutura convertida é a mesma do JSON (lista de
    objetos, Dictionary indexado pela chave,
    new { records = ... }, slots por nome) e passa pelo
    caminho validado; posicionais 3/7 também carregam.
    """
    parsed = _CSharpParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump C# posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item)
                    for item in parsed]
        raise MaskFlagsError(
            "Dump C# posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


_ELIXIR_KNOWN = (r"(?:key|hash|chave|mask_?[Ff]lags|"
                 r"mask_?[Tt]extures|flags|texturas|"
                 r"mascaras|slot[0-4]|records)")


def _looks_like_elixir(stripped: str) -> bool:
    # Dump Elixir (inspect de ferramenta BEAM/Elixir):
    # mapa "%{key: ...}", struct "%Record{...}", par
    # "\"key\" => valor"/":key => valor", keyword list
    # "[[key: ..., mask_flags: ...]]" e tupla posicional
    # sob atribuição não existem nos formatos anteriores
    # (Ruby usa "key:" sem "%{}", JS chave sem "%");
    # sem isto caía no JS/Ruby/CSV e morria nomeado. Só
    # reivindica com coluna conhecida em posição Elixir,
    # p/ não roubar vizinho Ruby/JS.
    if re.search(
            r"%(?:[A-Z][\w.]*\s*)?\{[^}]*?(?:"
            + _ELIXIR_KNOWN + r"\s*:|\""
            + _ELIXIR_KNOWN + r"\"\s*=>|:"
            + _ELIXIR_KNOWN + r"\s*=>)", stripped, re.DOTALL):
        return True
    if re.search(
            r"%(?:[A-Z][\w.]*\s*)?\{", stripped) and re.search(
                r"(?<![\w'\"])" + _ELIXIR_KNOWN + r"\s*:",
                stripped):
        return True
    if re.search(
            r"\[\s*\[\s*" + _ELIXIR_KNOWN + r"\s*:",
            stripped) and re.search(
                r"(?<![\w'\"])mask_?[Ff]lags\s*:", stripped):
        return True
    if re.match(
            r"[a-z_]\w*\s*=(?![=>])\s*\[\s*(?:\{\s*\"|\[\s*"
            + _ELIXIR_KNOWN + r"\s*:)", stripped) and re.search(
                r"(?<![\w'\"])mask_?[Ff]lags\s*:|"
                r"\{\s*\"[^\"]*\"\s*,\s*(?:0[xXbBoO]|\d)",
                stripped):
        return True
    return bool(re.search(
        r"%\{\s*records\s*:", stripped))


class _ElixirParser:
    """Dump Elixir estrito (inspect): nada é executado.

    Só valores literais (mapa "%{key: ...}" / par
    "\\"key\\" => valor" / átomo ":key => valor", struct
    "%Record{...}", keyword list, lista com cons "|",
    tupla posicional, string dupla, charlist, sigil
    "~s(...)"/"~w(...)", átomo ":print", número
    decimal/hex/binário/octal com "_", "nil/true/false"),
    comentários "#". Campo duplicado, variável, update
    "%{mapa | ...}", interpolação "\\#{...}",
    concatenação "<>", keyword misturado com posicional
    e largura errada recusam nomeados, sem vazar a chave.
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Dump Elixir {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char.isspace():
                self.pos += 1
            elif char == "#":
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            else:
                return

    def parse(self):
        self._skip()
        match = re.match(
            r"[a-z_]\w*\s*=(?![=>])\s*",
            self.text[self.pos:])
        if match and re.match(
                r"(?:%|\[|\{|~[sw]\b|\"|')",
                self.text[self.pos + match.end():]):
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _dict_from_pairs(self, pairs) -> dict:
        result, seen = {}, set()
        for key, value in pairs:
            if key == "__struct__":
                continue
            if not isinstance(key, (str, int)) \
                    or isinstance(key, bool):
                self._fail("com chave não suportada")
            marker = (type(key), key)
            if marker in seen:
                self._fail("com campo duplicado")
            seen.add(marker)
            result[key] = value
        return result

    def _entries(self, closer: str):
        # Devolve [(tipo, nome|chave, valor)] com tipo
        # "keyword"/"pair"/"pos"; cons "|" vira ("tail").
        entries = []
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == closer:
            self.pos += 1
            return entries
        while True:
            self._skip()
            if self.text.startswith("|", self.pos) \
                    and closer == "]":
                self.pos += 1
                entries.append(("tail", None, self._value()))
            else:
                keyword = re.match(
                    r"([A-Za-z_]\w*[?!]?)\s*:(?![=:])\s*",
                    self.text[self.pos:])
                if keyword and keyword.group(1) not in (
                        "nil", "true", "false"):
                    self.pos += keyword.end()
                    entries.append((
                        "keyword", keyword.group(1),
                        self._value()))
                else:
                    first = self._value()
                    self._skip()
                    if self.text.startswith("=>", self.pos):
                        self.pos += 2
                        entries.append(
                            ("pair", first, self._value()))
                    else:
                        entries.append(("pos", None, first))
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                self._skip()
                if self.pos < len(self.text) \
                        and self.text[self.pos] == closer:
                    self.pos += 1
                    return entries
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == closer:
                self.pos += 1
                return entries
            self._fail(
                f"inválido (esperado , ou {closer})")

    def _value(self):
        self._skip()
        if self.pos >= len(self.text):
            self._fail("incompleto")
        rest = self.text[self.pos:]
        if rest.startswith("%{") or re.match(
                r"%[A-Z][\w.]*\s*\{", rest):
            struct = re.match(r"%(?:[A-Z][\w.]*)?\s*\{", rest)
            self.pos += struct.end()
            self._skip()
            # "%{mapa | key: ...}": update exige variável.
            if re.match(r"[a-z_]\w*\s*\|",
                        self.text[self.pos:]):
                self._fail(
                    "com update de mapa (só valores "
                    "literais)")
            entries = self._entries("}")
            pairs = []
            for kind, key, val in entries:
                if kind in ("keyword", "pair"):
                    pairs.append((key, val))
                else:
                    self._fail("com mapa sem pares chave => valor")
            return self._dict_from_pairs(pairs)
        if rest[0] == "[":
            self.pos += 1
            entries = self._entries("]")
            kinds = {kind for kind, _, _ in entries}
            if "tail" in kinds:
                if kinds - {"pos", "tail"} or [
                        kind for kind, _, _ in entries
                        ].count("tail") != 1 \
                        or entries[-1][0] != "tail":
                    self._fail("com cons | inválido")
                tail = entries[-1][2]
                if not isinstance(tail, list):
                    self._fail("com cons | sobre não-lista")
                return [val for _, _, val in entries[:-1]] \
                    + tail
            if kinds == {"keyword"}:
                return self._dict_from_pairs(
                    [(name, val) for _, name, val in entries])
            if "keyword" in kinds or "pair" in kinds:
                self._fail(
                    "com keyword/par misturado com "
                    "posicional")
            return [val for _, _, val in entries]
        if rest[0] == "{":
            self.pos += 1
            entries = self._entries("}")
            kinds = {kind for kind, _, _ in entries}
            if kinds == {"keyword"}:
                return self._dict_from_pairs(
                    [(name, val) for _, name, val in entries])
            if "keyword" in kinds or "pair" in kinds:
                self._fail(
                    "com keyword/par misturado com "
                    "posicional")
            return [val for _, _, val in entries]
        if rest[0] == '"' or rest[0] == "'":
            return self._string(rest[0])
        if re.match(r"~[sw][\(\[\{<\|/]", rest):
            return self._sigil()
        atom = re.match(r":([A-Za-z_]\w*[?!]?)", rest)
        if atom:
            self.pos += atom.end()
            return atom.group(1)
        match = re.match(
            r"(nil|true|false)(?![\w])", rest)
        if match:
            self.pos += match.end()
            return {"nil": None, "true": True,
                    "false": False}[match.group(1)]
        match = re.match(
            r"-?(?:0[xX][0-9A-Fa-f_]+|0[bB][01_]+|"
            r"0[oO][0-7_]+|\d[\d_]*"
            r"(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?)"
            r"(?![\w.])", rest)
        if match:
            token = match.group(0)
            self.pos += match.end()
            clean = token.replace("_", "")
            lowered = clean.casefold().lstrip("-")
            if lowered.startswith("0x"):
                return int(clean, 16)
            if lowered.startswith("0b"):
                return int(clean, 2)
            if lowered.startswith("0o"):
                return int(clean, 8)
            if any(c in clean for c in ".eE"):
                return float(clean)
            return int(clean)
        self._fail(
            "com nome/expressão não suportada "
            "(só valores literais)")

    def _string(self, quote: str) -> str:
        self.pos += 1
        out = []
        escapes = {"n": "\n", "r": "\r", "t": "\t",
                   "s": " ", "e": "\x1b"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == quote:
                self.pos += 1
                return "".join(out)
            if char == "\n":
                self._fail("com string não terminada")
            if self.text.startswith("#{", self.pos):
                self._fail(
                    "com interpolação de string "
                    "(só valores literais)")
            if char == "\\":
                nxt = self.text[self.pos + 1:self.pos + 2]
                if not nxt:
                    break
                if nxt == "u":
                    uni = re.match(
                        r"\\u\{([0-9A-Fa-f]+)\}|"
                        r"\\u([0-9A-Fa-f]{4})",
                        self.text[self.pos:])
                    if not uni:
                        self._fail("com escape inválido")
                    out.append(chr(int(
                        uni.group(1) or uni.group(2), 16)))
                    self.pos += uni.end()
                    continue
                if nxt == "x":
                    hexa = re.match(
                        r"\\x([0-9A-Fa-f]{2})",
                        self.text[self.pos:])
                    if not hexa:
                        self._fail("com escape inválido")
                    out.append(chr(int(hexa.group(1), 16)))
                    self.pos += hexa.end()
                    continue
                out.append(escapes.get(nxt, nxt))
                self.pos += 2
                continue
            out.append(char)
            self.pos += 1
        self._fail("com string não terminada")

    def _sigil(self):
        kind = self.text[self.pos + 1]
        opener = self.text[self.pos + 2]
        closer = {"(": ")", "[": "]", "{": "}",
                  "<": ">", "|": "|", "/": "/"}[opener]
        end = self.text.find(closer, self.pos + 3)
        if end < 0:
            self._fail("com sigil não terminado")
        value = self.text[self.pos + 3:end]
        self.pos = end + 1
        if "#{" in value:
            self._fail(
                "com interpolação de string "
                "(só valores literais)")
        if kind == "w":
            return value.split()
        return value


def _elixir_records(text: str) -> list[dict]:
    """Dump Elixir de ferramenta BEAM/Elixir.

    "records = [%{key: ...}]" caía no JS e
    "[%{\\"key\\" => ...}]" no Ruby, morrendo nomeados. A
    estrutura convertida é a mesma do JSON (lista de
    mapas, mapa indexado pela chave, %{records: ...},
    slots por nome, struct/keyword list) e passa pelo
    caminho validado; posicionais 3/7 (tupla) também
    carregam.
    """
    parsed = _ElixirParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump Elixir posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item)
                    for item in parsed]
        raise MaskFlagsError(
            "Dump Elixir posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


_SCALA_KNOWN = (r"(?:key|hash|chave|mask_?[Ff]lags|"
                r"mask_?[Tt]extures|flags|texturas|mascaras|"
                r"slot[0-4]|records)")

_SCALA_COLLECTIONS = (
    "List", "Seq", "Vector", "Array", "ArrayBuffer",
    "ListBuffer", "Set", "HashSet", "SortedSet",
    "IndexedSeq", "Iterable", "Buffer", "Queue", "Stack",
    "LazyList", "Stream", "collection.immutable.List",
    "collection.immutable.Seq",
    "collection.immutable.Vector",
    "collection.mutable.ArrayBuffer",
    "collection.mutable.ListBuffer")
_SCALA_MAPS = (
    "Map", "HashMap", "ListMap", "SortedMap", "TreeMap",
    "LinkedHashMap", "immutable.Map", "mutable.Map",
    "collection.immutable.Map", "collection.mutable.Map",
    "collection.immutable.HashMap",
    "collection.immutable.ListMap")


def _looks_like_scala(stripped: str) -> bool:
    # Dump Scala (ferramenta JVM/Scala): par "chave" -> valor
    # ou símbolo 'chave -> valor, coleção capitalizada
    # "List(Map(...))"/"Vector(Record(...))" e "val x: Tipo ="
    # com coleção Scala não existem nos formatos anteriores
    # (Kotlin usa listOf/mapOf e "to", Java List.of/Map.of);
    # sem isto caía no CSV/TOML e morria nomeado. Só
    # reivindica com coluna conhecida em posição Scala,
    # p/ não roubar vizinho Kotlin/Java.
    if re.search(
            r"(?:\"" + _SCALA_KNOWN + r"\"|'"
            + _SCALA_KNOWN + r")\s*->", stripped):
        return True
    collections = (
        r"(?:List|Seq|Vector|Array|ArrayBuffer|ListBuffer|"
        r"Set|HashSet|SortedSet|IndexedSeq|Iterable|Buffer|"
        r"Queue|Stack|LazyList|Stream|Map|HashMap|ListMap|"
        r"SortedMap|TreeMap|LinkedHashMap)")
    if re.search(
            r"\b" + collections
            + r"\s*(?:\[[^\[\]]*(?:\[[^\]]*\][^\[\]]*)*\])?"
            r"\s*\(", stripped) and re.search(
                r"(?<![\w'\"])" + _SCALA_KNOWN
                + r"\s*=(?![=>])|\"" + _SCALA_KNOWN
                + r"\"\s*->|'" + _SCALA_KNOWN + r"\s*->",
                stripped):
        return True
    if re.match(
            r"(?:(?:private|protected|final|lazy)\s+)*"
            r"(?:val|var)\s+[A-Za-z_]\w*\s*"
            r"(?::\s*[^=;]+?)?\s*=\s*" + collections
            + r"(?=\s*(?:\(|\[))",
            stripped) and re.search(
                r"(?<![\w'\"])" + _SCALA_KNOWN + r"\s*=",
                stripped):
        return True
    if re.search(r"::\s*Nil\b", stripped) and re.search(
            r"(?<![\w'\"])" + _SCALA_KNOWN + r"\s*=",
            stripped):
        return True
    return bool(re.search(
        r"\bTuple[37]\s*\(", stripped) and re.search(
            r"\b(?:List|Seq|Vector|Array)\s*\(", stripped))


class _ScalaParser:
    """Dump Scala estrito (List/Map/case class): nada é
    executado.

    Só valores literais ("List(Map(\"key\" -> ...))",
    "Vector(Record(key = ..., maskFlags = ...))",
    "Map(\"AB00CD\" -> Map(...))" indexado, tupla
    posicional/Tuple3, "Some(...)", símbolo "'key",
    string dupla/tripla/raw, número decimal/hex/binário
    com "_" e sufixo L, "null/true/false/None/Nil",
    cons "::" sobre lista literal), comentários "//" e
    "/* */" aninhados. Campo duplicado, variável,
    método, interpolação "s\"...$x\"", concatenação "+",
    spread "_*", nomeado misturado com posicional e
    largura errada recusam nomeados, sem vazar a chave.
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Dump Scala {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                # Comentário de bloco Scala aninha.
                depth = 0
                while self.pos < len(self.text):
                    if self.text.startswith("/*", self.pos):
                        depth += 1
                        self.pos += 2
                    elif self.text.startswith("*/", self.pos):
                        depth -= 1
                        self.pos += 2
                        if depth == 0:
                            break
                    else:
                        self.pos += 1
                else:
                    self._fail("com comentário não terminado")
            else:
                return

    def parse(self):
        self._skip()
        match = re.match(
            r"(?:(?:(?:private|protected|final|lazy)\s+)*"
            r"(?:val|var)\s+)?[A-Za-z_]\w*\s*"
            r"(?::\s*[^=;]+?)?\s*=(?![=>])\s*",
            self.text[self.pos:])
        # Só consome atribuição se houver val/var, tipo
        # anotado (saída de REPL "records: List[...] =")
        # ou coleção/construtor Scala após o "="; um
        # "key = ..." solto não é atribuição de dump.
        if match and (
                re.match(r"(?:(?:private|protected|final|"
                         r"lazy)\s+)*(?:val|var)\b",
                         self.text[self.pos:])
                or ":" in match.group(0)
                or re.match(
                    r"(?:List|Seq|Vector|Array|Map|HashMap|"
                    r"ListMap|[A-Z][\w.]*)\s*(?:\[|\()",
                    self.text[self.pos + match.end():])):
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _dict_from_pairs(self, pairs) -> dict:
        result, seen = {}, set()
        for key, value in pairs:
            if not isinstance(key, (str, int)) \
                    or isinstance(key, bool):
                self._fail("com chave não suportada")
            marker = (type(key), key)
            if marker in seen:
                self._fail("com campo duplicado")
            seen.add(marker)
            result[key] = value
        return result

    def _args(self):
        # "(" já consumido; devolve [(tipo, nome|chave,
        # valor)] com tipo "named"/"pair"/"pos".
        args = []
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ")":
            self.pos += 1
            return args
        while True:
            self._skip()
            if self.text.startswith("_*", self.pos):
                self._fail(
                    "com spread _* (só valores literais)")
            named = re.match(
                r"([A-Za-z_]\w*)\s*=(?![=>])",
                self.text[self.pos:])
            if named and named.group(1) not in (
                    "true", "false", "null", "None", "Nil"):
                self.pos += named.end()
                args.append(
                    ("named", named.group(1), self._value()))
            else:
                first = self._value()
                self._skip()
                if re.match(r":\s*_\*", self.text[self.pos:]):
                    self._fail(
                        "com spread _* (só valores literais)")
                if self.text.startswith("->", self.pos):
                    self.pos += 2
                    args.append(
                        ("pair", first, self._value()))
                else:
                    args.append(("pos", None, first))
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                self._skip()
                if self.pos < len(self.text) \
                        and self.text[self.pos] == ")":
                    self.pos += 1
                    return args
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ")":
                self.pos += 1
                return args
            self._fail("inválido (esperado , ou ))")

    def _type_params(self):
        # "[" na posição atual após nome de coleção/
        # construtor: consome "[...]" balanceado só com
        # nomes de tipo e pontuação de tipo dentro.
        depth = 0
        start = self.pos
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == "[":
                depth += 1
            elif char == "]":
                depth -= 1
                if depth == 0:
                    self.pos += 1
                    return
            elif not (char.isalnum()
                      or char in "_ ,.=>:?+\\-()"):
                break
            self.pos += 1
        self.pos = start
        self._fail("com parâmetros de tipo não suportados")

    def _value(self):
        self._skip()
        if self.pos >= len(self.text):
            self._fail("incompleto")
        rest = self.text[self.pos:]
        if rest[0] == "(":
            self.pos += 1
            args = self._args()
            kinds = {kind for kind, _, _ in args}
            if kinds == {"pair"}:
                return self._dict_from_pairs(
                    [(key, val) for _, key, val in args])
            if "named" in kinds or "pair" in kinds:
                self._fail(
                    "com nomeado/par misturado com "
                    "posicional")
            values = [val for _, _, val in args]
            value = values[0] if len(values) == 1 else values
            return self._cons(value)
        if rest[0] == '"' or re.match(
                r"(?:s|raw|f)\"", rest):
            return self._cons(self._string())
        symbol = re.match(r"'([A-Za-z_]\w*)(?![\w'])", rest)
        if symbol:
            self.pos += symbol.end()
            return self._cons(symbol.group(1))
        char = re.match(r"'((?:\\.|[^'\\]))'", rest)
        if char:
            self.pos += char.end()
            token = char.group(1)
            escapes = {"n": "\n", "r": "\r", "t": "\t",
                       "b": "\b", "f": "\f"}
            if token.startswith("\\"):
                return self._cons(
                    escapes.get(token[1:], token[1:]))
            return self._cons(token)
        match = re.match(
            r"(null|true|false|None|Nil)(?![\w])", rest)
        if match:
            self.pos += match.end()
            value = {"null": None, "true": True,
                     "false": False, "None": None,
                     "Nil": []}[match.group(1)]
            return self._cons(value)
        match = re.match(
            r"-?(?:0[xX][0-9A-Fa-f_]+|0[bB][01_]+|"
            r"\d[\d_]*(?:\.\d[\d_]*)?"
            r"(?:[eE][+-]?\d+)?)[LlFfDd]?(?![\w.])", rest)
        if match:
            token = match.group(0)
            self.pos += match.end()
            clean = token.replace("_", "").rstrip("LlFfDd")
            lowered = clean.casefold().lstrip("-")
            if lowered.startswith("0x"):
                return self._cons(int(clean, 16))
            if lowered.startswith("0b"):
                return self._cons(int(clean, 2))
            if any(c in clean for c in ".eE"):
                return self._cons(float(clean))
            return self._cons(int(clean))
        ctor = re.match(
            r"([A-Za-z_][\w.]*)\s*(\[)?", rest)
        if not ctor or not (
                ctor.group(1)[0].isupper()
                or "." in ctor.group(1)):
            self._fail(
                "com nome/expressão não suportada "
                "(só valores literais)")
        owner = ctor.group(1)
        self.pos += ctor.end()
        if ctor.group(2):
            self.pos -= 1
            self._type_params()
            self._skip()
        if self.text.startswith(".empty", self.pos) and (
                owner in _SCALA_COLLECTIONS
                or owner in _SCALA_MAPS):
            self.pos += len(".empty")
            return self._cons(
                {} if owner in _SCALA_MAPS else [])
        if self.pos >= len(self.text) \
                or self.text[self.pos] != "(":
            self._fail(
                "com nome/expressão não suportada "
                "(só valores literais)")
        self.pos += 1
        args = self._args()
        kinds = {kind for kind, _, _ in args}
        if owner in _SCALA_MAPS:
            pairs = []
            for kind, key, val in args:
                if kind == "pair":
                    pairs.append((key, val))
                elif kind == "pos" and isinstance(val, list) \
                        and len(val) == 2:
                    pairs.append((val[0], val[1]))
                else:
                    self._fail("com Map sem pares chave -> valor")
            return self._cons(self._dict_from_pairs(pairs))
        if owner in _SCALA_COLLECTIONS:
            if kinds - {"pos"}:
                self._fail(
                    "com nomeado/par em coleção posicional")
            values = [val for _, _, val in args]
            if owner.endswith("Set") or owner == "Set":
                seen = set()
                for item in values:
                    marker = repr(item)
                    if marker in seen:
                        self._fail(
                            "com elemento duplicado no "
                            "conjunto")
                    seen.add(marker)
            return self._cons(values)
        if owner in ("Some", "Option"):
            if kinds != {"pos"} or len(args) != 1:
                self._fail(f"com {owner} inválido")
            return self._cons(args[0][2])
        if re.fullmatch(r"Tuple\d+", owner):
            if kinds - {"pos"}:
                self._fail("com Tuple nomeado")
            return self._cons(
                [val for _, _, val in args])
        if "." in owner and not any(
                part[:1].isupper()
                for part in owner.split(".")):
            self._fail(
                "com método não suportado "
                "(só valores literais)")
        if "pair" in kinds:
            self._fail("com par -> fora de Map")
        if "named" in kinds and kinds != {"named"}:
            self._fail(
                "com nomeado misturado com posicional")
        if kinds == {"named"}:
            return self._cons(self._dict_from_pairs(
                [(name, val) for _, name, val in args]))
        return self._cons([val for _, _, val in args])

    def _cons(self, value):
        # "x :: List(...)" / "x :: Nil": cons sobre lista
        # literal. Qualquer outro operador recusa no
        # chamador (conteúdo após o valor / esperado ,).
        self._skip()
        if self.text.startswith("::", self.pos):
            self.pos += 2
            tail = self._value()
            if not isinstance(tail, list):
                self._fail("com cons :: sobre não-lista")
            return [value] + tail
        return value

    def _string(self) -> str:
        prefix = re.match(r"(s|raw|f)?\"", self.text[self.pos:])
        interpolator = prefix.group(1)
        self.pos += prefix.end() - 1
        if self.text.startswith('"""', self.pos):
            end = self.text.find('"""', self.pos + 3)
            if end < 0:
                self._fail("com string não terminada")
            value = self.text[self.pos + 3:end]
            self.pos = end + 3
            if interpolator in ("s", "f") and re.search(
                    r"\$(?:[A-Za-z_]|\{)", value):
                self._fail(
                    "com interpolação de string "
                    "(só valores literais)")
            return value
        self.pos += 1
        out = []
        escapes = {"n": "\n", "r": "\r", "t": "\t",
                   "b": "\b", "f": "\f"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == '"':
                self.pos += 1
                return "".join(out)
            if char == "\n":
                self._fail("com string não terminada")
            if interpolator in ("s", "f") and char == "$":
                nxt = self.text[self.pos + 1:self.pos + 2]
                if nxt == "{" or nxt.isalpha() or nxt == "_":
                    self._fail(
                        "com interpolação de string "
                        "(só valores literais)")
                out.append(char)
                self.pos += 1
                continue
            if interpolator != "raw" and char == "\\":
                nxt = self.text[self.pos + 1:self.pos + 2]
                if not nxt:
                    break
                if nxt == "u":
                    uni = re.match(
                        r"\\u([0-9A-Fa-f]{4})",
                        self.text[self.pos:])
                    if not uni:
                        self._fail("com escape inválido")
                    out.append(chr(int(uni.group(1), 16)))
                    self.pos += uni.end()
                    continue
                out.append(escapes.get(nxt, nxt))
                self.pos += 2
                continue
            out.append(char)
            self.pos += 1
        self._fail("com string não terminada")


def _scala_records(text: str) -> list[dict]:
    """Dump Scala de ferramenta JVM/Scala.

    "val records = List(Map(\"key\" -> ...))" caía no CSV
    e "Vector(Record(key = ...))" no TOML, morrendo
    nomeados. A estrutura convertida é a mesma do JSON
    (lista de mapas, mapa indexado pela chave,
    Map("records" -> ...), slots por nome, case class
    nomeada) e passa pelo caminho validado; posicionais
    3/7 (tupla/Tuple3) também carregam.
    """
    parsed = _ScalaParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump Scala posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item)
                    for item in parsed]
        raise MaskFlagsError(
            "Dump Scala posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


_DART_KNOWN = (r"(?:key|hash|chave|mask_?[Ff]lags|"
               r"mask_?[Tt]extures|flags|texturas|mascaras|"
               r"slot[0-4]|records)")


def _looks_like_dart(stripped: str) -> bool:
    # Dump Dart (ferramenta Flutter/Dart): mapa com aspas
    # simples sob "const/final", literal com genéricos
    # "<Map<String, Object?>>[...]", record nomeado
    # "(key: '...', maskFlags: ...)", construtor com
    # argumento nomeado e aspas simples, "MapEntry(...)",
    # chave símbolo "{#key: ...}" e string raw como valor
    # de campo conhecido não existem nos formatos
    # anteriores (Swift usa aspas duplas, Kotlin "=",
    # JS chave sem aspas); sem isto caía no JS/Swift e
    # morria nomeado. Só reivindica com coluna conhecida
    # em posição Dart, p/ não roubar vizinho JS/Python.
    if re.search(
            r"(?:^|[=\[{(,]\s*)<[\w\s,?<>.\[\]]+>\s*[\[{]",
            stripped) and re.search(
                r"'" + _DART_KNOWN + r"'\s*:"
                r"|(?<![\w'\"])" + _DART_KNOWN + r"\s*:\s*r?'",
                stripped):
        return True
    if re.match(
            r"(?:(?:static\s+)?(?:const|final|late(?:\s+final)?))"
            r"\b[^=;]*=\s*(?:const\s+)?"
            r"(?:[\[{]\s*\{?\s*'" + _DART_KNOWN + r"'\s*:"
            r"|\{\s*'[^']*'\s*:\s*\{?\s*'"
            + _DART_KNOWN + r"'\s*:"
            r"|\[\s*\(\s*r?'|\(\s*" + _DART_KNOWN + r"\s*:)",
            stripped):
        return True
    if re.search(
            r"(?:^|[\[{(,]\s*)(?:[A-Z][\w.]*\s*)?\(\s*"
            + _DART_KNOWN + r"\s*:\s*(?:r?'|\d|0[xX]|\[|\{)",
            stripped):
        return True
    if re.search(
            r"\b(?:MapEntry|Map\.fromEntries|Map\.from|"
            r"Map\.unmodifiable|List\.from|List\.unmodifiable|"
            r"Set\.from|Set\.unmodifiable)\s*\(",
            stripped) and re.search(
                r"'" + _DART_KNOWN + r"'\s*[:,)]"
                r"|(?<![\w'\"])" + _DART_KNOWN + r"\s*:",
                stripped):
        return True
    if re.search(
            r"(?:^|[\[{(,]\s*)(?:[A-Z][\w.]*\s*)?\(\s*"
            + _DART_KNOWN + r"\s*:",
            stripped) and re.search(
                r"(?<![\w'\"])" + _DART_KNOWN + r"\s*:\s*r?'",
                stripped):
        # Construtor/record nomeado com aspas simples em
        # outro campo: o valor do 1º campo pode ser
        # variável e ainda é Dart recusando nomeado,
        # não Swift (que usa aspas duplas).
        return True
    if re.search(r"\{\s*#" + _DART_KNOWN + r"\s*:", stripped):
        return True
    return bool(re.search(
        r"(?:'" + _DART_KNOWN + r"'|(?<![\w'\"])"
        + _DART_KNOWN + r")\s*:\s*r['\"]",
        stripped))


class _DartParser:
    """Dump Dart estrito (mapa/record/construtor): nada é
    executado.

    Só valores literais ("{'key': ...}", "[...]",
    "{...}" conjunto, "(key: ..., maskFlags: ...)"
    record nomeado ou posicional, "Record(key: ...)",
    literal com genéricos "<String>[...]", "const"
    antes do literal, "MapEntry/Map.fromEntries/
    Map.from/List.from", string simples/dupla/raw
    "r'...'", tripla e adjacente, número decimal/hex,
    "null/true/false", chave símbolo "#key"),
    comentários "//" e "/* */" aninhados. Campo
    duplicado, variável, método, spread "...",
    collection if/for, interpolação "$x"/"${...}",
    concatenação "+", nomeado misturado com posicional
    e largura errada recusam nomeados, sem vazar a
    chave.
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Dump Dart {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                # Comentário de bloco Dart aninha.
                depth = 0
                while self.pos < len(self.text):
                    if self.text.startswith("/*", self.pos):
                        depth += 1
                        self.pos += 2
                    elif self.text.startswith("*/", self.pos):
                        depth -= 1
                        self.pos += 2
                        if depth == 0:
                            break
                    else:
                        self.pos += 1
                else:
                    self._fail("com comentário não terminado")
            else:
                return

    def parse(self):
        self._skip()
        match = re.match(
            r"(?:(?:static\s+)?"
            r"(?:const|final|late(?:\s+final)?|var)\s+)?"
            r"(?:[A-Za-z_][\w.]*\s*(?:<[^=;]*>)?\s+)?"
            r"[A-Za-z_]\w*\s*=(?![=])\s*|return\s+",
            self.text[self.pos:])
        if match:
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _dict_from_pairs(self, pairs) -> dict:
        result, seen = {}, set()
        for key, value in pairs:
            if not isinstance(key, (str, int)) \
                    or isinstance(key, bool):
                self._fail("com chave não suportada")
            marker = (type(key), key)
            if marker in seen:
                self._fail("com campo duplicado")
            seen.add(marker)
            result[key] = value
        return result

    def _args(self):
        # "(" já consumido; devolve ([(rótulo|None, valor)],
        # vírgula final?) — a vírgula distingue record de
        # um campo "(x,)" de parêntese "(x)".
        args, trailing = [], False
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ")":
            self.pos += 1
            return args, trailing
        while True:
            self._skip()
            named = re.match(
                r"([A-Za-z_]\w*)\s*:(?![=:])",
                self.text[self.pos:])
            name = None
            if named:
                name = named.group(1)
                self.pos += named.end()
            args.append((name, self._value()))
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                self._skip()
                if self.pos < len(self.text) \
                        and self.text[self.pos] == ")":
                    self.pos += 1
                    return args, True
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ")":
                self.pos += 1
                return args, trailing
            self._fail("inválido (esperado , ou ))")

    def _elements(self, closer: str) -> list:
        # "[" ou "{" já consumido conforme o chamador;
        # devolve itens (valor ou par (chave, valor)).
        items = []
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == closer:
            self.pos += 1
            return items
        while True:
            self._skip()
            if self.text.startswith("...", self.pos):
                self._fail(
                    "com spread (só valores literais)")
            if re.match(r"(?:if|for)\s*\(",
                        self.text[self.pos:]):
                self._fail(
                    "com collection if/for "
                    "(só valores literais)")
            first = self._value()
            self._skip()
            if closer == "}" and self.pos < len(self.text) \
                    and self.text[self.pos] == ":":
                self.pos += 1
                items.append((first, self._value()))
            else:
                items.append(first)
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                self._skip()
                if self.pos < len(self.text) \
                        and self.text[self.pos] == closer:
                    self.pos += 1
                    return items
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == closer:
                self.pos += 1
                return items
            self._fail(
                f"inválido (esperado , ou {closer})")

    def _generics(self):
        # "<" na posição atual: consome "<...>" balanceado
        # só com nomes de tipo, "?", "," e "." dentro.
        depth = 0
        start = self.pos
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == "<":
                depth += 1
            elif char == ">":
                depth -= 1
                if depth == 0:
                    self.pos += 1
                    return
            elif not (char.isalnum() or char in "_ ,?.[]"):
                break
            self.pos += 1
        self.pos = start
        self._fail("com genéricos não suportados")

    def _value(self):
        self._skip()
        if self.pos >= len(self.text):
            self._fail("incompleto")
        rest = self.text[self.pos:]
        if re.match(r"const(?![\w])\s*", rest):
            self.pos += re.match(
                r"const(?![\w])\s*", rest).end()
            return self._value()
        if rest[0] == "<":
            self._generics()
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] in "[{":
                return self._value()
            self._fail("com genéricos sem literal")
        if rest[0] == "[":
            self.pos += 1
            return self._elements("]")
        if rest[0] == "{":
            self.pos += 1
            items = self._elements("}")
            pairs = [item for item in items
                     if isinstance(item, tuple)]
            if pairs and len(pairs) != len(items):
                self._fail("com mapa e conjunto misturados")
            if pairs:
                return self._dict_from_pairs(pairs)
            if not items:
                return {}
            seen = set()
            for item in items:
                marker = repr(item)
                if marker in seen:
                    self._fail(
                        "com elemento duplicado no conjunto")
                seen.add(marker)
            return items
        if rest[0] == "(":
            self.pos += 1
            args, trailing = self._args()
            named = [name for name, _ in args
                     if name is not None]
            if named and len(named) != len(args):
                self._fail(
                    "com nomeado misturado com posicional")
            if named:
                return self._dict_from_pairs(
                    [(name, val) for name, val in args])
            values = [val for _, val in args]
            if len(values) == 1 and not trailing:
                return values[0]
            return values
        if rest[0] in "'\"" or re.match(r"r['\"]", rest):
            return self._string()
        symbol = re.match(r"#([A-Za-z_]\w*)", rest)
        if symbol:
            self.pos += symbol.end()
            return symbol.group(1)
        match = re.match(r"(null|true|false)(?![\w])", rest)
        if match:
            self.pos += match.end()
            return {"null": None, "true": True,
                    "false": False}[match.group(1)]
        match = re.match(
            r"-?(?:0[xX][0-9A-Fa-f]+|\d+"
            r"(?:\.\d+)?(?:[eE][+-]?\d+)?)(?![\w.])",
            rest)
        if match:
            token = match.group(0)
            self.pos += match.end()
            if token.casefold().lstrip("-").startswith("0x"):
                return int(token, 16)
            if any(c in token for c in ".eE"):
                return float(token)
            return int(token)
        ctor = re.match(
            r"([A-Za-z_][\w.]*)\s*(<[^(){};]*>)?\s*\(",
            rest)
        if not ctor:
            self._fail(
                "com nome/expressão não suportada "
                "(só valores literais)")
        owner = ctor.group(1)
        self.pos += ctor.end()
        args, _ = self._args()
        named = [name for name, _ in args if name is not None]
        if owner == "MapEntry":
            if named or len(args) != 2:
                self._fail("com MapEntry inválido")
            return {args[0][1]: args[1][1]} \
                if isinstance(args[0][1], (str, int)) \
                else self._fail("com chave não suportada")
        if owner in ("Map.fromEntries",):
            if named or len(args) != 1 \
                    or not isinstance(args[0][1], list):
                self._fail("com Map.fromEntries inválido")
            pairs = []
            for item in args[0][1]:
                if not isinstance(item, dict) \
                        or len(item) != 1:
                    self._fail(
                        "com Map.fromEntries inválido")
                pairs.extend(item.items())
            return self._dict_from_pairs(pairs)
        if owner in ("Map.from", "Map.unmodifiable",
                     "List.from", "List.unmodifiable",
                     "Set.from", "Set.unmodifiable"):
            if named or len(args) != 1:
                self._fail(f"com {owner} inválido")
            return args[0][1]
        if "." in owner and not owner[0].isupper():
            self._fail(
                "com método não suportado "
                "(só valores literais)")
        if named and len(named) != len(args):
            self._fail(
                "com nomeado misturado com posicional")
        if named:
            return self._dict_from_pairs(
                [(name, val) for name, val in args])
        return [val for _, val in args]

    def _one_string(self) -> str:
        raw = self.text[self.pos] == "r"
        if raw:
            self.pos += 1
        quote = self.text[self.pos]
        triple = self.text.startswith(quote * 3, self.pos)
        self.pos += 3 if triple else 1
        out = []
        escapes = {"n": "\n", "r": "\r", "t": "\t",
                   "b": "\b", "f": "\f", "v": "\v"}
        while self.pos < len(self.text):
            if triple and self.text.startswith(
                    quote * 3, self.pos):
                self.pos += 3
                return "".join(out)
            char = self.text[self.pos]
            if not triple and char == quote:
                self.pos += 1
                return "".join(out)
            if not triple and char == "\n":
                self._fail("com string não terminada")
            if not raw and char == "$":
                nxt = self.text[self.pos + 1:self.pos + 2]
                if nxt == "{" or nxt.isalpha() or nxt == "_":
                    self._fail(
                        "com interpolação de string "
                        "(só valores literais)")
                out.append(char)
                self.pos += 1
                continue
            if not raw and char == "\\":
                nxt = self.text[self.pos + 1:self.pos + 2]
                if not nxt:
                    break
                if nxt == "x":
                    hexa = re.match(
                        r"\\x([0-9A-Fa-f]{2})",
                        self.text[self.pos:])
                    if not hexa:
                        self._fail("com escape inválido")
                    out.append(chr(int(hexa.group(1), 16)))
                    self.pos += hexa.end()
                    continue
                if nxt == "u":
                    uni = re.match(
                        r"\\u\{([0-9A-Fa-f]{1,6})\}"
                        r"|\\u([0-9A-Fa-f]{4})",
                        self.text[self.pos:])
                    if not uni:
                        self._fail("com escape inválido")
                    out.append(chr(int(
                        uni.group(1) or uni.group(2), 16)))
                    self.pos += uni.end()
                    continue
                out.append(escapes.get(nxt, nxt))
                self.pos += 2
                continue
            out.append(char)
            self.pos += 1
        self._fail("com string não terminada")

    def _string(self) -> str:
        # Strings adjacentes concatenam em Dart:
        # "'AB' '00CD'" é literal, sem operador.
        parts = [self._one_string()]
        while True:
            saved = self.pos
            self._skip()
            rest = self.text[self.pos:]
            if rest[:1] in ("'", '"') \
                    or re.match(r"r['\"]", rest):
                parts.append(self._one_string())
                continue
            self.pos = saved
            return "".join(parts)


def _dart_records(text: str) -> list[dict]:
    """Dump Dart de ferramenta Flutter/Dart.

    "const records = <Map<String, Object?>>[...]" e
    "[(key: '...', maskFlags: ...)]" caíam no JS/Swift
    e morriam nomeados. A estrutura convertida é a
    mesma do JSON (lista de mapas, mapa indexado pela
    chave, {'records': ...}, slots por nome,
    record/construtor nomeado) e passa pelo caminho
    validado; posicionais 3/7 (record/lista) também
    carregam.
    """
    parsed = _DartParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump Dart posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item)
                    for item in parsed]
        raise MaskFlagsError(
            "Dump Dart posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


_SWIFT_KNOWN = (r"(?:key|hash|chave|mask_?[Ff]lags|"
                r"mask_?[Tt]extures|flags|texturas|mascaras|"
                r"slot[0-4]|records)")


def _looks_like_swift(stripped: str) -> bool:
    # Dump Swift (ferramenta macOS/iOS): dicionário
    # "[\"key\": ...]", struct rotulada "Record(key: ...,
    # maskFlags: ...)" e "let records = [...]" não existem
    # nos formatos anteriores (JS usa {key: ...} e "let"
    # com objeto; Python usa {'key': ...}); sem isto caía
    # no JSON/JS e morria nomeado. Só reivindica com coluna
    # conhecida em posição de chave/rótulo Swift, ou tupla
    # posicional sob "let/var" (Python não tem "let").
    prefix = (r"(?:(?:let|var)\s+[A-Za-z_]\w*"
              r"(?:\s*:\s*[^=;]+?)?\s*=(?![=])\s*|return\s+)?")
    value = (
        r"(?:\[\s*(?:\[\s*\"" + _SWIFT_KNOWN + r"\"\s*:"
        r"|\"" + _SWIFT_KNOWN + r"\"\s*:"
        r"|\"[^\"]*\"\s*:\s*(?:\[\s*\"" + _SWIFT_KNOWN
        + r"\"\s*:|[A-Z][\w.]*\s*\(\s*" + _SWIFT_KNOWN
        + r"\s*:)"
        r"|[A-Z][\w.]*\s*\(\s*" + _SWIFT_KNOWN + r"\s*:)"
        r"|[A-Z][\w.]*\s*\(\s*" + _SWIFT_KNOWN + r"\s*:"
        r"|\(\s*" + _SWIFT_KNOWN + r"\s*:)")
    if re.match(prefix + value, stripped):
        return True
    return bool(re.match(
        r"(?:let|var)\s+[A-Za-z_]\w*"
        r"(?:\s*:\s*[^=;]+?)?\s*=(?![=])\s*"
        r"(?:\[\s*\(|Dictionary\s*\(\s*"
        r"uniqueKeysWithValues\s*:)",
        stripped))


class _SwiftParser:
    """Dump Swift estrito (dicionário/struct rotulada):
    nada é executado.

    Só valores literais ("[\"key\": ...]", "[...]",
    "Record(key: ..., maskFlags: ...)", tupla rotulada ou
    posicional, "Array/Set/Dictionary(uniqueKeysWithValues:)",
    "Optional(...)", string comum/raw "#\"...\"#"/multilinha,
    número hex/binário/octal com "_", "nil/true/false"),
    comentários "//" e "/* */" aninhados. Campo duplicado,
    variável, método, concatenação "+", interpolação
    "\\(...)", rotulado misturado com posicional e largura
    errada recusam nomeados, sem vazar a chave.
    """

    _NUMERIC = ("Int", "Int8", "Int16", "Int32", "Int64",
                "UInt", "UInt8", "UInt16", "UInt32",
                "UInt64", "Double", "Float")

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Dump Swift {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                # Comentário de bloco Swift aninha.
                depth = 0
                while self.pos < len(self.text):
                    if self.text.startswith("/*", self.pos):
                        depth += 1
                        self.pos += 2
                    elif self.text.startswith("*/", self.pos):
                        depth -= 1
                        self.pos += 2
                        if depth == 0:
                            break
                    else:
                        self.pos += 1
                else:
                    self._fail("com comentário não terminado")
            else:
                return

    def parse(self):
        self._skip()
        match = re.match(
            r"(?:let|var)\s+[A-Za-z_]\w*"
            r"(?:\s*:\s*[^=;]+?)?\s*=(?![=])\s*|return\s+",
            self.text[self.pos:])
        if match:
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _dict_from_pairs(self, pairs) -> dict:
        result, seen = {}, set()
        for key, value in pairs:
            if not isinstance(key, (str, int)) \
                    or isinstance(key, bool):
                self._fail("com chave não suportada")
            marker = (type(key), key)
            if marker in seen:
                self._fail("com campo duplicado")
            seen.add(marker)
            result[key] = value
        return result

    def _args(self) -> list:
        # "(" já consumido; devolve (rótulo|None, valor).
        args = []
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ")":
            self.pos += 1
            return args
        while True:
            self._skip()
            named = re.match(
                r"([A-Za-z_]\w*)\s*:(?![=:])",
                self.text[self.pos:])
            name = None
            if named:
                name = named.group(1)
                self.pos += named.end()
            args.append((name, self._value()))
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                self._skip()
                if self.pos < len(self.text) \
                        and self.text[self.pos] == ")":
                    self.pos += 1
                    return args
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ")":
                self.pos += 1
                return args
            self._fail("inválido (esperado , ou ))")

    def _bracket(self):
        # "[" já consumido: array "[...]" ou dicionário
        # "[chave: valor]" ("[:]" é o dicionário vazio).
        self._skip()
        if self.text.startswith(":]", self.pos):
            self.pos += 2
            return {}
        if self.pos < len(self.text) \
                and self.text[self.pos] == "]":
            self.pos += 1
            return []
        items, pairs = [], []
        while True:
            first = self._value()
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ":":
                self.pos += 1
                pairs.append((first, self._value()))
            else:
                items.append(first)
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                self._skip()
                if self.pos < len(self.text) \
                        and self.text[self.pos] == "]":
                    self.pos += 1
                    break
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "]":
                self.pos += 1
                break
            self._fail("inválido (esperado , ou ])")
        if items and pairs:
            self._fail("com array e dicionário misturados")
        return self._dict_from_pairs(pairs) if pairs else items

    def _value(self):
        self._skip()
        if self.pos >= len(self.text):
            self._fail("incompleto")
        rest = self.text[self.pos:]
        if rest[0] == "[":
            self.pos += 1
            return self._bracket()
        if rest[0] == "(":
            self.pos += 1
            args = self._args()
            named = [name for name, _ in args
                     if name is not None]
            if named and len(named) != len(args):
                self._fail(
                    "com rótulo misturado com posicional")
            if named:
                return self._dict_from_pairs(
                    [(name, val) for name, val in args])
            values = [val for _, val in args]
            return values[0] if len(values) == 1 else values
        if rest[0] == '"' or re.match(r'#+"', rest):
            return self._string()
        match = re.match(r"(nil|true|false)(?![\w])", rest)
        if match:
            self.pos += match.end()
            return {"nil": None, "true": True,
                    "false": False}[match.group(1)]
        match = re.match(
            r"-?(?:0[xX][0-9A-Fa-f_]+|0[bB][01_]+|"
            r"0[oO][0-7_]+|\d[\d_]*"
            r"(?:\.\d[\d_]*)?(?:[eE][+-]?\d[\d_]*)?)"
            r"(?![\w.])", rest)
        if match:
            token = match.group(0).replace("_", "")
            self.pos += match.end()
            lowered = token.casefold().lstrip("-")
            if lowered.startswith("0x"):
                return int(token, 16)
            if lowered.startswith("0b"):
                return int(token, 2)
            if lowered.startswith("0o"):
                return int(token, 8)
            if any(c in token for c in ".eE"):
                return float(token)
            return int(token)
        ctor = re.match(r"([A-Z][\w.]*)\s*\(", rest)
        if not ctor:
            self._fail(
                "com nome/expressão não suportada "
                "(só valores literais)")
        owner = ctor.group(1).rsplit(".", 1)[-1]
        self.pos += ctor.end()
        args = self._args()
        named = [name for name, _ in args if name is not None]
        if owner in ("Array", "Set", "Optional") \
                or owner in self._NUMERIC:
            if named or len(args) != 1:
                self._fail(f"com {owner} inválido")
            return args[0][1]
        if owner == "Dictionary":
            if named != ["uniqueKeysWithValues"] \
                    or len(args) != 1 \
                    or not isinstance(args[0][1], list):
                self._fail("com Dictionary inválido")
            pairs = []
            for item in args[0][1]:
                if not isinstance(item, list) \
                        or len(item) != 2:
                    self._fail("com Dictionary inválido")
                pairs.append((item[0], item[1]))
            return self._dict_from_pairs(pairs)
        if named and len(named) != len(args):
            self._fail(
                "com rótulo misturado com posicional")
        if named:
            return self._dict_from_pairs(
                [(name, val) for name, val in args])
        return [val for _, val in args]

    def _string(self) -> str:
        raw = re.match(r'(#+)"""|(#+)"|"""|"', self.text[self.pos:])
        hashes = raw.group(1) or raw.group(2) or ""
        multiline = '"""' in raw.group(0)
        self.pos += raw.end()
        if multiline:
            end = self.text.find('"""' + hashes, self.pos)
            if end < 0:
                self._fail("com string não terminada")
            body = self.text[self.pos:end]
            self.pos = end + 3 + len(hashes)
            if ("\\" + hashes + "(") in body:
                self._fail(
                    "com interpolação de string "
                    "(só valores literais)")
            return body.strip("\n").strip()
        out = []
        escapes = {"n": "\n", "r": "\r", "t": "\t",
                   "\\": "\\", '"': '"', "'": "'", "0": "\0"}
        while self.pos < len(self.text):
            if hashes and self.text.startswith(
                    '"' + hashes, self.pos):
                self.pos += 1 + len(hashes)
                return "".join(out)
            char = self.text[self.pos]
            if not hashes and char == '"':
                self.pos += 1
                return "".join(out)
            if char == "\n":
                self._fail("com string não terminada")
            if char == "\\":
                nxt = self.text[self.pos + 1:self.pos + 2]
                if hashes:
                    # Raw: só "\#..." escapa/interpola.
                    if self.text.startswith(
                            "\\" + hashes, self.pos):
                        after = self.pos + 1 + len(hashes)
                        if self.text[after:after + 1] == "(":
                            self._fail(
                                "com interpolação de string "
                                "(só valores literais)")
                        out.append(
                            self.text[after:after + 1])
                        self.pos = after + 1
                        continue
                    out.append(char)
                    self.pos += 1
                    continue
                if nxt == "(":
                    self._fail(
                        "com interpolação de string "
                        "(só valores literais)")
                if nxt == "u":
                    uni = re.match(
                        r"\\u\{([0-9A-Fa-f]{1,8})\}",
                        self.text[self.pos:])
                    if not uni:
                        self._fail("com escape inválido")
                    out.append(chr(int(uni.group(1), 16)))
                    self.pos += uni.end()
                    continue
                if nxt not in escapes:
                    self._fail("com escape inválido")
                out.append(escapes[nxt])
                self.pos += 2
                continue
            out.append(char)
            self.pos += 1
        self._fail("com string não terminada")


def _swift_records(text: str) -> list[dict]:
    """Dump Swift de ferramenta macOS/iOS.

    "[\\"key\\": ...]" caía no JSON e "Record(key: ...)" no
    JS, morrendo nomeados. A estrutura convertida é a mesma
    do JSON (lista de dicionários, mapa indexado pela
    chave, ["records": ...], slots por nome, struct/tupla
    rotulada) e passa pelo caminho validado; posicionais
    3/7 (tupla) também carregam.
    """
    parsed = _SwiftParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump Swift posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item)
                    for item in parsed]
        raise MaskFlagsError(
            "Dump Swift posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


def _looks_like_kotlin(stripped: str) -> bool:
    # Dump Kotlin (ferramenta JVM/Android): "listOf(mapOf(
    # "key" to ...))" e "val records = listOf(Record(key =
    # ...))" não existem nos formatos anteriores (Java usa
    # List.of/Map.of com maiúscula); sem isto caía no CSV e
    # morria como "sem cabeçalho reconhecido". Só reivindica
    # com construtor de coleção Kotlin ou argumento nomeado
    # de coluna conhecida no início.
    return bool(re.match(
        r"(?:(?:const\s+)?(?:val|var)\s+[A-Za-z_]\w*"
        r"(?:\s*:\s*[^=;]+?)?\s*=\s*)?"
        r"(?:listOf|mutableListOf|listOfNotNull|setOf|"
        r"mutableSetOf|linkedSetOf|hashSetOf|arrayOf|"
        r"mapOf|mutableMapOf|linkedMapOf|hashMapOf|"
        r"sortedMapOf)\s*(?:<[^()]*>)?\s*\(",
        stripped)) or bool(re.match(
        r"(?:(?:const\s+)?(?:val|var)\s+[A-Za-z_]\w*"
        r"(?:\s*:\s*[^=;]+?)?\s*=\s*)?"
        r"[A-Z][\w.]*\s*\(\s*"
        r"(?:key|hash|chave|mask_?[Ff]lags|mask_?[Tt]extures|"
        r"flags|texturas|mascaras|slot[0-4])\s*=(?![=])",
        stripped))


class _KotlinParser:
    """Dump Kotlin estrito (listOf/mapOf, data class):
    nada é executado.

    Só valores literais ("listOf/setOf/arrayOf/mapOf" e
    variantes mutáveis, par "chave to valor" e "Pair(...)" só
    dentro de mapa, construtor posicional "Record(...)" ou
    nomeado "Record(key = ..., maskFlags = ...)", string
    comum/raw de aspas triplas, char, número hex/binário com
    sufixo, "null/true/false"), comentários "//" e "/* */"
    aninhados. Campo duplicado, variável, método,
    concatenação "+", template "${...}" e nomeado misturado
    com posicional recusam nomeados, sem vazar a chave.
    """

    _LISTS = ("listOf", "mutableListOf", "listOfNotNull",
              "setOf", "mutableSetOf", "linkedSetOf",
              "hashSetOf", "arrayOf")
    _MAPS = ("mapOf", "mutableMapOf", "linkedMapOf",
             "hashMapOf", "sortedMapOf")

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Dump Kotlin {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                # Comentário de bloco Kotlin aninha.
                depth = 0
                while self.pos < len(self.text):
                    if self.text.startswith("/*", self.pos):
                        depth += 1
                        self.pos += 2
                    elif self.text.startswith("*/", self.pos):
                        depth -= 1
                        self.pos += 2
                        if depth == 0:
                            break
                    else:
                        self.pos += 1
                else:
                    self._fail("com comentário não terminado")
            else:
                return

    def parse(self):
        self._skip()
        match = re.match(
            r"(?:const\s+)?(?:val|var)\s+[A-Za-z_]\w*"
            r"(?:\s*:\s*[^=;]+?)?\s*=(?![=])\s*",
            self.text[self.pos:])
        if match:
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _args(self) -> list:
        # "(" já consumido; devolve (nome|None, valor).
        args = []
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ")":
            self.pos += 1
            return args
        while True:
            self._skip()
            named = re.match(
                r"([A-Za-z_]\w*)\s*=(?![=])",
                self.text[self.pos:])
            name = None
            if named:
                name = named.group(1)
                self.pos += named.end()
            args.append((name, self._value()))
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                self._skip()
                if self.pos < len(self.text) \
                        and self.text[self.pos] == ")":
                    self.pos += 1
                    return args
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ")":
                self.pos += 1
                return args
            self._fail("inválido (esperado , ou ))")

    def _map_from_pairs(self, pairs) -> dict:
        result = {}
        for key, value in pairs:
            if not isinstance(key, (str, int)):
                self._fail("com chave não suportada")
            if key in result:
                self._fail("com campo duplicado")
            result[key] = value
        return result

    def _value(self):
        self._skip()
        if self.pos >= len(self.text):
            self._fail("incompleto")
        rest = self.text[self.pos:]
        call = re.match(
            r"(listOfNotNull|mutableListOf|mutableSetOf|"
            r"mutableMapOf|linkedSetOf|linkedMapOf|"
            r"hashSetOf|hashMapOf|sortedMapOf|listOf|"
            r"setOf|arrayOf|mapOf|Pair)"
            r"\s*(?:<[^()]*>)?\s*\(", rest)
        if call:
            owner = call.group(1)
            self.pos += call.end()
            args = self._args()
            if any(name is not None for name, _ in args):
                self._fail("com argumento nomeado em coleção")
            values = [value for _, value in args]
            if owner == "Pair":
                if len(values) != 2:
                    self._fail("com Pair inválido")
                return ("__pair__", values[0], values[1])
            if owner in self._MAPS:
                pairs = []
                for value in values:
                    if not (isinstance(value, tuple)
                            and value[0] == "__pair__"):
                        self._fail(
                            "com mapa sem par 'to'/Pair")
                    pairs.append((value[1], value[2]))
                return self._map_from_pairs(pairs)
            return values
        if self.text.startswith('"""', self.pos):
            value = self._raw_string()
        elif rest[0] == '"':
            value = self._string()
        elif rest[0] == "'":
            value = self._char()
        else:
            match = re.match(r"(null|true|false)(?![\w])", rest)
            if match:
                self.pos += match.end()
                value = {"null": None, "true": True,
                         "false": False}[match.group(1)]
            else:
                match = re.match(
                    r"-?(?:0[xX][0-9A-Fa-f_]+|"
                    r"0[bB][01_]+|\d[\d_]*"
                    r"(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?)"
                    r"(?:[fFL]|uL|UL|u|U)?(?![\w.])",
                    rest)
                if match:
                    token = match.group(0).replace("_", "")
                    token = re.sub(
                        r"(?:[fFL]|uL|UL|u|U)$", "", token)
                    self.pos += match.end()
                    lowered = token.casefold().lstrip("-")
                    if lowered.startswith("0x"):
                        value = int(token, 16)
                    elif lowered.startswith("0b"):
                        value = int(token, 2)
                    elif any(c in token for c in ".eE"):
                        value = float(token)
                    else:
                        value = int(token)
                else:
                    ctor = re.match(
                        r"[A-Z][\w.]*\s*\(", rest)
                    if not ctor:
                        self._fail(
                            "com nome/expressão não suportada "
                            "(só valores literais)")
                    self.pos += ctor.end()
                    args = self._args()
                    named = [name for name, _ in args
                             if name is not None]
                    if named and len(named) != len(args):
                        self._fail(
                            "com argumento nomeado misturado "
                            "com posicional")
                    if named:
                        return self._map_from_pairs(
                            [(name, val)
                             for name, val in args])
                    value = [val for _, val in args]
        # Par infixo "chave to valor": só faz sentido como
        # entrada de mapa; fora dele o chamador recusa.
        self._skip()
        infix = re.match(r"to(?![\w])\s*", self.text[self.pos:])
        if infix:
            self.pos += infix.end()
            return ("__pair__", value, self._value())
        return value

    def _string(self) -> str:
        self.pos += 1
        out = []
        escapes = {"n": "\n", "t": "\t", "r": "\r",
                   "b": "\b", "\\": "\\", '"': '"',
                   "'": "'", "$": "$"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == '"':
                self.pos += 1
                return "".join(out)
            if char == "$":
                self._fail("com template de string "
                           "(só valores literais)")
            if char == "\\" and self.pos + 1 < len(self.text):
                nxt = self.text[self.pos + 1]
                if nxt == "u":
                    digits = self.text[
                        self.pos + 2:self.pos + 6]
                    if len(digits) != 4 or not all(
                            c in "0123456789abcdefABCDEF"
                            for c in digits):
                        self._fail("com escape inválido")
                    out.append(chr(int(digits, 16)))
                    self.pos += 6
                    continue
                if nxt not in escapes:
                    self._fail("com escape inválido")
                out.append(escapes[nxt])
                self.pos += 2
                continue
            if char == "\n":
                self._fail("com string não terminada")
            out.append(char)
            self.pos += 1
        self._fail("com string não terminada")

    def _raw_string(self) -> str:
        end = self.text.find('"""', self.pos + 3)
        if end < 0:
            self._fail("com string raw não terminada")
        body = self.text[self.pos + 3:end]
        if re.search(r"\$[A-Za-z_{]", body):
            self._fail("com template de string "
                       "(só valores literais)")
        self.pos = end + 3
        return body.strip("\n").strip()

    def _char(self) -> str:
        match = re.match(r"'(\\.|[^'\\])'", self.text[self.pos:])
        if not match:
            self._fail("com char inválido")
        self.pos += match.end()
        token = match.group(1)
        if token.startswith("\\"):
            return {"n": "\n", "t": "\t", "r": "\r"}.get(
                token[1], token[1])
        return token


def _kotlin_records(text: str) -> list[dict]:
    """Dump Kotlin de ferramenta JVM (listOf/mapOf).

    "listOf(mapOf(\"key\" to ...))" caía no CSV e morria
    como "sem cabeçalho reconhecido". A estrutura convertida
    é a mesma do JSON (lista de mapas, mapa indexado pela
    chave, mapOf("records" to ...), slots por nome, data
    class nomeada) e passa pelo caminho validado;
    posicionais 3/7 (arrayOf/construtor) também carregam.
    """
    parsed = _KotlinParser(text.strip()).parse()
    if isinstance(parsed, tuple):
        raise MaskFlagsError(
            "Dump Kotlin com par 'to'/Pair solto na "
            "exportação.")
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump Kotlin posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item)
                    for item in parsed]
        raise MaskFlagsError(
            "Dump Kotlin posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)



def _looks_like_java(stripped: str) -> bool:
    # Dump Java (ferramenta JVM): "List.of(Map.of(...))",
    # "new ArrayList<>(...)" e "new String[][]{{...}}" não
    # existem nos formatos anteriores; sem isto caía no CSV
    # ("sem linhas") ou no C# (construtor recusado).
    return bool(re.match(
        r"(?:(?:final\s+)?var\s+[A-Za-z_]\w*\s*=\s*)?"
        r"(?:(?:List|Map|Set|Arrays)\s*\.\s*"
        r"(?:of|ofEntries|asList|entry)\s*\(|"
        r"new\s+(?:ArrayList|LinkedList|HashSet|TreeSet|"
        r"HashMap|LinkedHashMap|TreeMap)\s*<|"
        r"new\s+[A-Za-z_][\w.]*\s*(?:\[\s*\])+\s*\{|"
        r"new\s+[A-Z][\w.]*\s*\()",
        stripped)) or bool(re.match(
        r"(?:final\s+)?(?:List|Map|Set|Collection|Object|"
        r"String|Object)\b[^;=]*\b[A-Za-z_]\w*\s*=\s*"
        r"(?:List|Map|Set|Arrays|new)\b",
        stripped))


class _JavaParser:
    """Dump Java estrito (List/Map.of, arrays, record):
    nada é executado.

    Só valores literais ("List.of/Arrays.asList/Set.of",
    "Map.of/Map.ofEntries/Map.entry", "new ArrayList<>/"
    "HashMap<>(...)", "new String[][]{{...}}", construtor
    posicional "new Record(...)", string comum/text block,
    char, número com sufixo, "null/true/false"), comentários
    "//" e "/* */". Campo duplicado (Map.of lançaria em
    tempo de execução), variável, método, concatenação "+"
    e Map.of ímpar recusam nomeados, sem vazar a chave.
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, detail: str):
        raise MaskFlagsError(
            f"Dump Java {detail} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                end = self.text.find("*/", self.pos + 2)
                if end < 0:
                    self._fail("com comentário não terminado")
                self.pos = end + 2
            else:
                return

    def parse(self):
        self._skip()
        match = re.match(
            r"(?:(?:final\s+)?var\s+[A-Za-z_]\w*|"
            r"(?:final\s+)?(?:List|Map|Set|Collection|Object|"
            r"String|Object)\b[^;=]*\b[A-Za-z_]\w*)\s*=(?![=])\s*",
            self.text[self.pos:])
        if match:
            self.pos += match.end()
        value = self._value()
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("com conteúdo após o valor")
        return value

    def _args(self) -> list:
        # "(" já consumido pelo chamador via _call/_new.
        args = []
        self._skip()
        if self.pos < len(self.text) \
                and self.text[self.pos] == ")":
            self.pos += 1
            return args
        while True:
            args.append(self._value())
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ")":
                self.pos += 1
                return args
            self._fail("inválido (esperado , ou ))")

    def _map_from_pairs(self, pairs) -> dict:
        result = {}
        for key, value in pairs:
            if not isinstance(key, (str, int)):
                self._fail("com chave não suportada")
            if key in result:
                self._fail("com campo duplicado")
            result[key] = value
        return result

    def _value(self):
        self._skip()
        if self.pos >= len(self.text):
            self._fail("incompleto")
        rest = self.text[self.pos:]
        call = re.match(
            r"(List|Map|Set|Arrays)\s*\.\s*"
            r"(ofEntries|of|asList|entry)\s*\(", rest)
        if call:
            owner, method = call.groups()
            self.pos += call.end()
            args = self._args()
            if method == "entry" and owner == "Map":
                if len(args) != 2:
                    self._fail("com Map.entry inválido")
                return ("__entry__", args[0], args[1])
            if method == "ofEntries" and owner == "Map":
                pairs = []
                for arg in args:
                    if not (isinstance(arg, tuple)
                            and arg[0] == "__entry__"):
                        self._fail(
                            "com ofEntries sem Map.entry")
                    pairs.append((arg[1], arg[2]))
                return self._map_from_pairs(pairs)
            if method == "of" and owner == "Map":
                if len(args) % 2:
                    self._fail("com Map.of ímpar")
                return self._map_from_pairs(
                    zip(args[::2], args[1::2]))
            if method in ("of", "asList"):
                return args
            self._fail("com chamada não suportada")
        if re.match(r"entry\s*\(", rest):
            self.pos += re.match(r"entry\s*\(", rest).end()
            args = self._args()
            if len(args) != 2:
                self._fail("com entry inválido")
            return ("__entry__", args[0], args[1])
        if re.match(r"new(?![\w])", rest):
            return self._new()
        char = self.text[self.pos]
        if char == "{":
            return self._braces()
        if self.text.startswith('"""', self.pos):
            return self._text_block()
        if char == '"':
            return self._string()
        if char == "'":
            return self._char()
        match = re.match(r"(null|true|false)(?![\w])", rest)
        if match:
            self.pos += match.end()
            return {"null": None, "true": True,
                    "false": False}[match.group(1)]
        match = re.match(
            r"(?:0[xX][0-9A-Fa-f_]+|-?\d[\d_]*"
            r"(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?)"
            r"[lLfFdD]?(?![\w.])",
            rest)
        if match:
            token = match.group(0).rstrip("lLfFdD") \
                .replace("_", "")
            self.pos += match.end()
            if token.casefold().lstrip("-").startswith("0x"):
                return int(token, 16)
            return float(token) if any(
                c in token for c in ".eE") else int(token)
        self._fail("com nome/expressão não suportada "
                   "(só valores literais)")

    def _new(self):
        self.pos += 3
        self._skip()
        match = re.match(r"[A-Za-z_][\w.]*", self.text[self.pos:])
        if not match:
            self._fail("inválido (esperado tipo após new)")
        type_name = match.group(0).rsplit(".", 1)[-1]
        self.pos += match.end()
        self._skip()
        # Genéricos balanceados: "<Map<String, Object>>".
        if self.pos < len(self.text) \
                and self.text[self.pos] == "<":
            depth = 0
            while self.pos < len(self.text):
                char = self.text[self.pos]
                if char == "<":
                    depth += 1
                elif char == ">":
                    depth -= 1
                    if depth == 0:
                        self.pos += 1
                        break
                elif char in ";{}()":
                    self._fail("com genérico inválido")
                self.pos += 1
            else:
                self._fail("com genérico não terminado")
            self._skip()
        # Array: "new String[][]{{...}, {...}}".
        dims = 0
        while re.match(r"\[\s*\]", self.text[self.pos:]):
            dims += 1
            self.pos += re.match(
                r"\[\s*\]", self.text[self.pos:]).end()
            self._skip()
        if dims:
            if self.pos >= len(self.text) \
                    or self.text[self.pos] != "{":
                self._fail("inválido (esperado { do array)")
            return self._braces()
        if self.pos >= len(self.text) \
                or self.text[self.pos] != "(":
            self._fail("inválido (esperado ( do construtor)")
        self.pos += 1
        args = self._args()
        if type_name in ("ArrayList", "LinkedList", "HashSet",
                         "TreeSet"):
            if len(args) == 1 and isinstance(args[0], list):
                return args[0]
            if not args:
                return []
            self._fail("com coleção não suportada")
        if type_name in ("HashMap", "LinkedHashMap", "TreeMap"):
            if len(args) == 1 and isinstance(args[0], dict):
                return args[0]
            if not args:
                return {}
            self._fail("com mapa não suportado")
        # Construtor posicional (record/classe de dados):
        # os argumentos são as colunas, na ordem.
        return args

    def _braces(self):
        self.pos += 1
        items = []
        while True:
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "}":
                self.pos += 1
                return items
            items.append(self._value())
            self._skip()
            if self.pos < len(self.text) \
                    and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < len(self.text) \
                    and self.text[self.pos] == "}":
                continue
            self._fail("inválido (esperado , ou })")

    def _string(self) -> str:
        self.pos += 1
        out = []
        escapes = {"n": "\n", "t": "\t", "r": "\r",
                   "b": "\b", "f": "\f", "\\": "\\",
                   '"': '"', "'": "'"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == '"':
                self.pos += 1
                return "".join(out)
            if char == "\\" and self.pos + 1 < len(self.text):
                nxt = self.text[self.pos + 1]
                if nxt == "u":
                    digits = self.text[
                        self.pos + 2:self.pos + 6]
                    if len(digits) != 4 or not all(
                            c in "0123456789abcdefABCDEF"
                            for c in digits):
                        self._fail("com escape inválido")
                    out.append(chr(int(digits, 16)))
                    self.pos += 6
                    continue
                if nxt not in escapes:
                    self._fail("com escape inválido")
                out.append(escapes[nxt])
                self.pos += 2
                continue
            if char == "\n":
                self._fail("com string não terminada")
            out.append(char)
            self.pos += 1
        self._fail("com string não terminada")

    def _text_block(self) -> str:
        end = self.text.find('"""', self.pos + 3)
        if end < 0:
            self._fail("com text block não terminado")
        body = self.text[self.pos + 3:end]
        self.pos = end + 3
        return body.strip("\n").strip()

    def _char(self) -> str:
        match = re.match(r"'(\\.|[^'\\])'", self.text[self.pos:])
        if not match:
            self._fail("com char inválido")
        self.pos += match.end()
        token = match.group(1)
        if token.startswith("\\"):
            return {"n": "\n", "t": "\t", "r": "\r"}.get(
                token[1], token[1])
        return token


def _java_records(text: str) -> list[dict]:
    """Dump Java de ferramenta JVM (List/Map.of, arrays).

    "List.of(Map.of(...))" caía no CSV e morria como "sem
    linhas"; "new ArrayList<>(...)" caía no C#. A estrutura
    convertida é a mesma do JSON (lista de mapas, Map
    indexado pela chave, Map.of("records", ...), slots por
    nome) e passa pelo caminho validado; posicionais 3/7
    (array/record) também carregam.
    """
    parsed = _JavaParser(text.strip()).parse()
    if isinstance(parsed, tuple):
        raise MaskFlagsError(
            "Dump Java com Map.entry solto na exportação.")
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, (list, dict)) for item in parsed):
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump Java posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) for item in parsed):
        if all(len(item) in (3, 7) for item in parsed):
            return [_positional_record(item)
                    for item in parsed]
        raise MaskFlagsError(
            "Dump Java posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)



_RUST_ASSIGN = re.compile(
    r"(?:let\s+(?:mut\s+)?|const\s+|static\s+)"
    r"[A-Za-z_]\w*\s*(?::[^=;]*?)?=\s*")


def _looks_like_rust(stripped: str) -> bool:
    # Dump Rust (ferramenta Rust, Debug {:#?}/vec!):
    # "vec![Record { ... }]", "[Record { ... }]" e
    # "HashMap::from([...])" não existem nos formatos
    # anteriores; sem isto caía no CSV/JS e morria nomeado.
    # Struct único sem marcador Rust segue no Go, que já o
    # carrega; só reivindica com vec!/Some/None/raw string.
    assign = _RUST_ASSIGN.match(stripped)
    rest = stripped[assign.end():] if assign else stripped
    if re.match(r"(?:vec!\s*\[|(?:HashMap|BTreeMap)::"
                r"(?:from|from_iter)\s*\()", rest):
        return True
    if re.match(r"&?\[\s*[A-Z]\w*(?:::\w+)*\s*\{", rest):
        return True
    if re.match(r'\{\s*"[^"]*"\s*:\s*[A-Z]\w*\s*\{', rest):
        return True
    if re.match(r"[A-Z]\w*(?:::\w+)*\s*\{", rest) and \
            re.search(r"\b(?:vec!|Some\(|None\b)", rest):
        # Struct embrulho/único com marcador Rust dentro:
        # "Export { records: vec![...] }".
        return True
    return bool(assign) and bool(re.match(r"&?\[", rest)) \
        and bool(re.search(r"\b(?:vec!|Some\(|None\b)", rest))


class _RustParser:
    """Literal/Debug Rust estrito: nada é executado."""

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, what: str):
        raise MaskFlagsError(
            f"Dump Rust com {what} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                # Comentário de bloco Rust aninha.
                depth, self.pos = 1, self.pos + 2
                while depth and self.pos < len(self.text):
                    if self.text.startswith("/*", self.pos):
                        depth, self.pos = depth + 1, self.pos + 2
                    elif self.text.startswith("*/", self.pos):
                        depth, self.pos = depth - 1, self.pos + 2
                    else:
                        self.pos += 1
                if depth:
                    self._fail("comentário não fechado")
            else:
                return

    def _peek(self) -> str:
        self._skip()
        return self.text[self.pos:self.pos + 1]

    def _expect(self, char: str):
        if self._peek() != char:
            self._fail(f"sintaxe inesperada (esperado {char!r})")
        self.pos += 1

    def parse(self):
        self._skip()
        assign = _RUST_ASSIGN.match(self.text[self.pos:])
        if assign:
            self.pos += assign.end()
        value = self._value()
        self._skip()
        if self._peek() == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("conteúdo após o valor")
        return value

    def _string(self) -> str:
        raw = re.match(r'(?:b?r)(#+)"', self.text[self.pos:]) \
            or re.match(r'b?r"', self.text[self.pos:])
        if raw:
            hashes = raw.group(1) if raw.lastindex else ""
            start = self.pos + raw.end()
            end = self.text.find('"' + hashes, start)
            if end < 0:
                self._fail("string raw não fechada")
            value = self.text[start:end]
            self.pos = end + 1 + len(hashes)
            return value
        if self.text.startswith('b"', self.pos):
            self.pos += 1
        self._expect('"')
        out = []
        escapes = {"n": "\n", "r": "\r", "t": "\t", "0": "\0",
                   "\\": "\\", '"': '"', "'": "'"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char == '"':
                return "".join(out)
            if char != "\\":
                out.append(char)
                continue
            if self.pos >= len(self.text):
                break
            esc = self.text[self.pos]
            self.pos += 1
            if esc in escapes:
                out.append(escapes[esc])
            elif esc == "x":
                digits = self.text[self.pos:self.pos + 2]
                if not re.fullmatch(r"[0-9A-Fa-f]{2}", digits):
                    self._fail("escape \\x inválido")
                out.append(chr(int(digits, 16)))
                self.pos += 2
            elif esc == "u":
                match = re.match(r"\{([0-9A-Fa-f_]+)\}",
                                 self.text[self.pos:])
                if not match:
                    self._fail("escape unicode inválido")
                out.append(chr(int(
                    match.group(1).replace("_", ""), 16)))
                self.pos += match.end()
            elif esc == "\n":
                # Continuação de linha: ignora o branco inicial
                # da linha seguinte, como o Rust.
                while self.pos < len(self.text) and \
                        self.text[self.pos] in " \t":
                    self.pos += 1
            else:
                self._fail("escape desconhecido")
        self._fail("string não fechada")

    def _char(self) -> str:
        if self.text.startswith("b'", self.pos):
            self.pos += 1
        match = re.match(r"'(\\.|[^'\\])'", self.text[self.pos:],
                         re.DOTALL)
        if not match:
            self._fail("char ou lifetime não suportado")
        self.pos += match.end()
        token = match.group(1)
        if not token.startswith("\\"):
            return token
        escapes = {"n": "\n", "r": "\r", "t": "\t", "0": "\0",
                   "\\": "\\", "'": "'", '"': '"'}
        if token[1] in escapes and len(token) == 2:
            return escapes[token[1]]
        self._fail("escape de char não suportado")

    def _sequence(self, close: str) -> list:
        # Elementos separados por vírgula (final opcional) ou
        # repetição "[valor; N]" / "vec![valor; N]".
        items = []
        while True:
            self._skip()
            if self._peek() == close:
                self.pos += 1
                return items
            items.append(self._value())
            self._skip()
            if self._peek() == ";" and len(items) == 1:
                self.pos += 1
                match = re.match(r"\d[\d_]*",
                                 self.text[self.pos:].lstrip())
                if not match:
                    self._fail("repetição sem contagem literal")
                self._skip()
                self.pos += match.end()
                count = int(match.group().replace("_", ""))
                if count > 10000:
                    self._fail("repetição grande demais")
                self._expect(close)
                return items * count
            if self._peek() == ",":
                self.pos += 1
                continue
            if self._peek() == close:
                continue
            self._fail("sintaxe inesperada entre elementos")

    def _struct_fields(self) -> dict:
        self._expect("{")
        fields, seen = {}, set()
        while True:
            self._skip()
            if self._peek() == "}":
                self.pos += 1
                return fields
            if self.text.startswith("..", self.pos):
                self._fail("struct update (..) não suportado")
            match = re.match(r"(?:r#)?([A-Za-z_]\w*)\s*:",
                             self.text[self.pos:])
            if not match:
                self._fail("campo sem valor (shorthand/variável)")
            name = match.group(1)
            self.pos += match.end()
            squashed = _squash_name(name)
            if squashed in seen:
                self._fail("campo duplicado")
            seen.add(squashed)
            fields[name] = self._value()
            self._skip()
            if self._peek() == ",":
                self.pos += 1
                continue
            if self._peek() == "}":
                continue
            self._fail("sintaxe inesperada entre campos")

    def _map(self) -> dict:
        # Debug de HashMap/BTreeMap: {"chave": valor, ...}.
        self._expect("{")
        items, seen = {}, set()
        while True:
            self._skip()
            if self._peek() == "}":
                self.pos += 1
                return items
            key = self._value()
            if not isinstance(key, (str, int)):
                self._fail("chave de mapa não literal simples")
            self._expect(":")
            squashed = _squash_name(key)
            if squashed in seen:
                self._fail("chave duplicada")
            seen.add(squashed)
            items[str(key)] = self._value()
            self._skip()
            if self._peek() == ",":
                self.pos += 1
                continue
            if self._peek() == "}":
                continue
            self._fail("sintaxe inesperada entre elementos")

    def _value(self):
        self._skip()
        char = self._peek()
        rest = self.text[self.pos:]
        if char == '"' or re.match(r'b?r#*"|b"', rest):
            value = self._string()
        elif char == "'" or rest.startswith("b'"):
            value = self._char()
        elif char == "&":
            self.pos += 1
            if re.match(r"(?:mut\s+)?(?:\[|vec!|\"|[A-Z])",
                        self.text[self.pos:].lstrip()):
                value = self._value()
            else:
                self._fail("referência para variável")
        elif re.match(r"vec!\s*\[", rest):
            self.pos += re.match(r"vec!\s*\[", rest).end()
            value = self._sequence("]")
        elif char == "[":
            self.pos += 1
            value = self._sequence("]")
        elif char == "{":
            value = self._map()
        elif char == "(":
            self.pos += 1
            items = self._sequence(")")
            value = items[0] if len(items) == 1 else items
        elif re.match(r"(?:HashMap|BTreeMap)::"
                      r"(?:from|from_iter)\s*\(", rest):
            self.pos += re.match(
                r"(?:HashMap|BTreeMap)::(?:from|from_iter)\s*\(",
                rest).end()
            pairs = self._value()
            self._expect(")")
            if not isinstance(pairs, list) or any(
                    not isinstance(pair, list) or len(pair) != 2
                    for pair in pairs):
                self._fail("mapa sem pares (chave, valor)")
            value, seen = {}, set()
            for key, item in pairs:
                if not isinstance(key, (str, int)):
                    self._fail("chave de mapa não literal simples")
                squashed = _squash_name(key)
                if squashed in seen:
                    self._fail("chave duplicada")
                seen.add(squashed)
                value[str(key)] = item
        elif re.match(r"Some\s*\(", rest):
            self.pos += re.match(r"Some\s*\(", rest).end()
            value = self._value()
            self._expect(")")
        elif re.match(r"Box::new\s*\(", rest):
            self.pos += re.match(r"Box::new\s*\(", rest).end()
            value = self._value()
            self._expect(")")
        elif re.match(r"(?:true|false|None)\b", rest):
            match = re.match(r"true|false|None", rest)
            self.pos += match.end()
            value = {"true": True, "false": False,
                     "None": None}[match.group()]
        elif re.match(r"-?(?:0[xX][0-9A-Fa-f_]+|0[bB][01_]+|"
                      r"0[oO][0-7_]+|\d[\d_]*(?:\.\d[\d_]*)?)"
                      r"(?:[uif](?:8|16|32|64|128|size))?\b", rest):
            match = re.match(
                r"-?(?:0[xX][0-9A-Fa-f_]+|0[bB][01_]+|"
                r"0[oO][0-7_]+|\d[\d_]*(?:\.\d[\d_]*)?)"
                r"(?:[uif](?:8|16|32|64|128|size))?", rest)
            token = match.group()
            self.pos += match.end()
            token = re.sub(r"(?:[uif](?:8|16|32|64|128|size))$",
                           "", token)
            if token.endswith("_") or "__" in token \
                    or "_." in token or "._" in token:
                # "24_" casava no regex e o int() vazava
                # ValueError cru, sem nome nem contexto.
                self._fail("número com separador inválido")
            clean = token.replace("_", "")
            if "." in token:
                value = float(clean)
            elif re.fullmatch(r"-?0\d+", clean):
                # Rust não tem octal por zero à esquerda:
                # "042" é decimal 42; int(, 0) recusava e
                # vazava ValueError cru.
                value = int(clean, 10)
            else:
                value = int(clean, 0)
        elif re.match(r"[A-Za-z_]\w*(?:::\w+)*\s*\{", rest):
            # Struct literal/Debug: Record { campo: valor }.
            self.pos += re.match(
                r"[A-Za-z_]\w*(?:::\w+)*\s*", rest).end()
            value = self._struct_fields()
        elif re.match(r"[A-Z]\w*(?:::\w+)*\s*\(", rest):
            # Tuple struct posicional: Record("AB", "F2", ...).
            self.pos += re.match(
                r"[A-Z]\w*(?:::\w+)*\s*\(", rest).end()
            value = self._sequence(")")
        elif re.match(r"[A-Za-z_]", char):
            self._fail("variável, chamada ou macro")
        else:
            self._fail("valor ilegível")
        self._skip()
        if self._peek() == "+":
            self._fail("concatenação/operação")
        if re.match(r"\.[A-Za-z_]", self.text[self.pos:]):
            self._fail("método ou acesso a campo")
        if self.text.startswith("::", self.pos):
            self._fail("caminho/chamada não suportada")
        return value


def _rust_records(text: str) -> list[dict]:
    """Dump Rust de ferramenta (Debug {:#?}, vec!/HashMap).

    "vec![Record { ... }]" caía no CSV e "[Record { ... }]"
    no JS, morrendo nomeados. A estrutura convertida é a
    mesma do JSON (lista de structs, mapa indexado pela
    chave, {"records": ...} via struct embrulho, slots por
    nome, Some/None) e passa pelo caminho validado;
    posicionais 3/7 (tuplas/tuple struct) também carregam.
    """
    parsed = _RustParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, dict) for item in parsed):
        if all(isinstance(item, list) for item in parsed):
            if all(len(item) in (3, 7) for item in parsed):
                return [_positional_record(item)
                        for item in parsed]
            raise MaskFlagsError(
                "Dump Rust posicional com largura inválida "
                "(esperadas 3 ou 7 colunas).")
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump Rust posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


def _looks_like_go(stripped: str) -> bool:
    # Dump Go (ferramenta Go, fmt %#v): "[]main.Record{{...}}",
    # "map[string]Record{...}" e "records :=" não existem nos
    # formatos anteriores; sem isto caía no JS/CSV/JSON e
    # morria nomeado.
    return bool(re.match(
        r"(?:(?:var\s+)?[A-Za-z_]\w*\s*(?::=|=)\s*)?"
        r"(?:\[\s*\d*\s*\]|map\s*\[|&?[A-Za-z_][\w.]*\s*\{)",
        stripped)) and (
        ":=" in stripped[:80]
        or re.match(r"(?:\[\s*\d*\s*\]|map\s*\[)", stripped)
        or re.search(r"\b(?:Key|MaskFlags|MaskTextures|"
                     r"Slot\d|key|mask_flags|mask_textures)\s*:",
                     stripped) is not None)


class _GoParser:
    """Literal composto Go estrito: nada é executado."""

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, what: str):
        raise MaskFlagsError(
            f"Dump Go com {what} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                end = self.text.find("*/", self.pos + 2)
                if end < 0:
                    self._fail("comentário não fechado")
                self.pos = end + 2
            else:
                return

    def _peek(self) -> str:
        self._skip()
        return self.text[self.pos:self.pos + 1]

    def _expect(self, char: str):
        if self._peek() != char:
            self._fail(f"sintaxe inesperada (esperado {char!r})")
        self.pos += 1

    def parse(self):
        self._skip()
        match = re.match(
            r"(?:var\s+)?[A-Za-z_]\w*\s*(?::=|=)\s*",
            self.text[self.pos:])
        if match and not re.match(
                r"(?:true|false|nil)\b",
                self.text[self.pos:]):
            # Atribuição "records := ..." / "var records = ...";
            # só consome se o que segue é literal composto.
            rest = self.text[self.pos + match.end():]
            if re.match(r"(?:\[\s*\d*\s*\]|map\s*\[|&?[A-Za-z_])",
                        rest):
                self.pos += match.end()
        value = self._value()
        self._skip()
        if self._peek() == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("conteúdo após o valor")
        return value

    def _type(self):
        # Consome o tipo do literal composto: [], [N], map[K]V,
        # *T, pkg.Tipo, interface{}, struct{...} anônimo.
        self._skip()
        if self._peek() == "*":
            self.pos += 1
            return self._type()
        if self._peek() == "[":
            self.pos += 1
            self._skip()
            digits = re.match(r"\d*", self.text[self.pos:])
            self.pos += digits.end()
            self._expect("]")
            return self._type()
        match = re.match(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*",
                         self.text[self.pos:])
        if not match:
            self._fail("tipo ilegível")
        name = match.group()
        self.pos += match.end()
        if name == "map":
            self._expect("[")
            self._type()
            self._expect("]")
            return self._type()
        if name in ("interface", "struct") \
                and self._peek() == "{":
            depth = 0
            while self.pos < len(self.text):
                char = self.text[self.pos]
                self.pos += 1
                if char == "{":
                    depth += 1
                elif char == "}":
                    depth -= 1
                    if depth == 0:
                        return
            self._fail("tipo não fechado")

    def _string(self) -> str:
        quote = self.text[self.pos]
        if quote == "`":
            end = self.text.find("`", self.pos + 1)
            if end < 0:
                self._fail("string raw não fechada")
            value = self.text[self.pos + 1:end]
            self.pos = end + 1
            return value.replace("\r\n", "\n")
        self.pos += 1
        out = []
        escapes = {"a": "\a", "b": "\b", "f": "\f", "n": "\n",
                   "r": "\r", "t": "\t", "v": "\v",
                   "\\": "\\", '"': '"', "'": "'"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char == quote:
                return "".join(out)
            if char != "\\":
                out.append(char)
                continue
            if self.pos >= len(self.text):
                break
            esc = self.text[self.pos]
            self.pos += 1
            if esc in escapes:
                out.append(escapes[esc])
            elif esc == "x":
                digits = self.text[self.pos:self.pos + 2]
                if not re.fullmatch(r"[0-9A-Fa-f]{2}", digits):
                    self._fail("escape \\x inválido")
                out.append(chr(int(digits, 16)))
                self.pos += 2
            elif esc in "uU":
                size = 4 if esc == "u" else 8
                digits = self.text[self.pos:self.pos + size]
                if not re.fullmatch(
                        rf"[0-9A-Fa-f]{{{size}}}", digits):
                    self._fail("escape unicode inválido")
                out.append(chr(int(digits, 16)))
                self.pos += size
            else:
                self._fail("escape desconhecido")
        self._fail("string não fechada")

    def _value(self):
        self._skip()
        char = self._peek()
        if char in ("\"", "'", "`"):
            value = self._string()
        elif char == "{":
            value = self._composite()
        elif char == "&":
            self.pos += 1
            value = self._value()
            if not isinstance(value, (dict, list)):
                self._fail("ponteiro para valor simples")
        elif char == "[" or re.match(
                r"(?:map\s*\[|[A-Za-z_][\w.]*\s*\{)",
                self.text[self.pos:]):
            self._type()
            if self._peek() == "(":
                self._fail("conversão/chamada de função")
            value = self._composite()
        elif re.match(r"-?(?:0[xX][0-9A-Fa-f_]+|\d[\d_]*)"
                      r"(?:\.\d+)?\b", self.text[self.pos:]):
            match = re.match(
                r"-?(?:0[xX][0-9A-Fa-f_]+|\d[\d_]*)(?:\.\d+)?",
                self.text[self.pos:])
            token = match.group().replace("_", "")
            self.pos += match.end()
            if "." in token:
                value = float(token)
            elif re.fullmatch(r"-?0[0-7]+", token):
                # Octal legado Go: "0362" é 242; o int(, 0)
                # do Python recusa zero à esquerda e vazava
                # ValueError cru.
                value = int(token, 8)
            elif re.fullmatch(r"-?0\d+", token):
                self._fail("octal inválido (dígito 8/9)")
            else:
                value = int(token, 0)
        elif re.match(r"(?:true|false|nil)\b",
                      self.text[self.pos:]):
            match = re.match(r"true|false|nil",
                             self.text[self.pos:])
            self.pos += match.end()
            value = {"true": True, "false": False,
                     "nil": None}[match.group()]
        elif re.match(r"[A-Za-z_]", char):
            self._fail("variável ou chamada de função")
        else:
            self._fail("valor ilegível")
        self._skip()
        if self._peek() == "+":
            self._fail("concatenação/operação")
        if self._peek() == "." and re.match(
                r"\.[A-Za-z_]", self.text[self.pos:]):
            self._fail("método ou acesso a campo")
        return value

    def _composite(self):
        self._expect("{")
        items = []
        keyed = None
        seen = set()
        while True:
            self._skip()
            if self._peek() == "}":
                self.pos += 1
                break
            # Elemento com chave: Campo: valor (struct) ou
            # "chave": valor / 0: valor (map/array indexado).
            save = self.pos
            key = None
            char = self._peek()
            if char in ("\"", "'", "`"):
                candidate = self._string()
                if self._peek() == ":":
                    key = candidate
                    self.pos += 1
                else:
                    self.pos = save
            elif re.match(r"[A-Za-z_]\w*\s*:",
                          self.text[self.pos:]) and not re.match(
                    r"(?:map\s*\[|[A-Za-z_][\w.]*\s*\{)",
                    self.text[self.pos:]):
                match = re.match(r"([A-Za-z_]\w*)\s*:",
                                 self.text[self.pos:])
                key = match.group(1)
                self.pos += match.end()
            elif re.match(r"\d+\s*:", self.text[self.pos:]):
                match = re.match(r"(\d+)\s*:",
                                 self.text[self.pos:])
                key = match.group(1)
                self.pos += match.end()
            if keyed is None:
                keyed = key is not None
            elif keyed != (key is not None):
                self._fail("elementos com e sem chave misturados")
            if key is not None:
                squashed = _squash_name(key)
                if squashed in seen:
                    self._fail("campo duplicado")
                seen.add(squashed)
            value = self._value()
            items.append((key, value))
            self._skip()
            if self._peek() == ",":
                self.pos += 1
                continue
            if self._peek() == "}":
                continue
            self._fail("sintaxe inesperada entre elementos")
        if keyed:
            return {key: value for key, value in items}
        return [value for _, value in items]


def _go_records(text: str) -> list[dict]:
    """Dump Go de ferramenta (fmt %#v, literal composto).

    "[]main.Record{{Key: ...}}" caía no JS e
    "map[string]Record{...}" no CSV, morrendo nomeados.
    A estrutura convertida é a mesma do JSON (lista de
    structs/maps, map indexado pela chave, {"records": ...},
    slots por nome) e passa pelo caminho validado;
    posicionais 3/7 (struct/array sem campos) também
    carregam.
    """
    parsed = _GoParser(text.strip()).parse()
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, dict) for item in parsed):
        if all(isinstance(item, list) for item in parsed):
            if all(len(item) in (3, 7) for item in parsed):
                return [_positional_record(item)
                        for item in parsed]
            raise MaskFlagsError(
                "Dump Go posicional com largura inválida "
                "(esperadas 3 ou 7 colunas).")
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump Go posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


_CPP_PREAMBLE = re.compile(
    r"(?:\s*(?:#\s*(?:include|pragma|define)\b[^\n]*"
    r"|using\s+namespace\s+[A-Za-z_][\w:]*\s*;))+")


def _looks_like_cpp(stripped: str) -> bool:
    # Dump C++ de ferramenta (initializer list): o
    # "std::vector<Record> records = {{...}}" caía no CSV
    # posicional e carregava identidade trocada em silêncio
    # (a chave virava o texto da declaração); designated
    # initializer "{.key = ...}" e lista de listas "{{...}}"
    # também não existem nos formatos anteriores. Só
    # reivindica com marcador C++ inequívoco no início.
    preamble = _CPP_PREAMBLE.match(stripped)
    rest = stripped[preamble.end():].lstrip() if preamble \
        else stripped
    if preamble and rest.startswith("{"):
        return True
    if re.match(r"std::(?:vector|array|map|unordered_map|"
                r"unordered_set|set|list|deque|"
                r"initializer_list|pair|optional|string|"
                r"make_pair|make_optional)\b", rest):
        return True
    if re.match(r"\{\s*(?:\{|\.\w+\s*=)", rest):
        return True
    decl = re.match(
            r"(?:(?:const|constexpr|static|inline|extern"
            r"|struct|class)\s+)*"
            r"([A-Za-z_]\w*)(?:::[A-Za-z_]\w*)*"
            r"(?:\s*<[^;{}]*>)?\s*[&*]?\s*"
            r"([A-Za-z_]\w*)\s*(?:\[\s*\d*\s*\])?\s*"
            r"(?:=\s*\{|\{)", rest)
    if decl and decl.group(1) not in (
            "export", "default", "local", "var", "let",
            "function", "return", "module") \
            and decl.group(2) != "default":
        # Declaração com initializer list: "Record records[]"
        # " = {...}", "const std::vector<...> kRecords{...}".
        # C# põe o [] no tipo e Java usa List.of/new: nenhum
        # dos dois casa aqui.
        return True
    return bool(re.match(
        r"[A-Z]\w*(?:::\w+)*\s*\{", rest)) and bool(
        re.search(r"\b(?:nullptr|std::|R\"|u8\")", rest))


class _CppParser:
    """Initializer list C++ estrita: nada é executado."""

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _fail(self, what: str):
        raise MaskFlagsError(
            f"Dump C++ com {what} na exportação.")

    def _skip(self):
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif self.text.startswith("/*", self.pos):
                end = self.text.find("*/", self.pos + 2)
                if end < 0:
                    self._fail("comentário não fechado")
                self.pos = end + 2
            else:
                return

    def _peek(self) -> str:
        self._skip()
        return self.text[self.pos:self.pos + 1]

    def _expect(self, char: str):
        if self._peek() != char:
            self._fail(f"sintaxe inesperada (esperado {char!r})")
        self.pos += 1

    def _skip_template(self):
        # "<...>" de tipo: balanceado, sem strings de dado.
        depth = 0
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char == "<":
                depth += 1
            elif char == ">":
                depth -= 1
                if depth == 0:
                    return
            elif char in "{};":
                break
        self._fail("template não fechado")

    def parse(self):
        self._skip()
        preamble = _CPP_PREAMBLE.match(self.text[self.pos:])
        if preamble:
            self.pos += preamble.end()
        self._skip()
        # Declaração "tipo nome[] = {...}" / "tipo nome{...}":
        # consome tipo+nome só se o que segue é initializer;
        # senão volta e lê como valor (construtor solto).
        save = self.pos
        decl = re.match(
            r"(?:(?:const|constexpr|static|inline|extern|"
            r"struct|class)\s+)*"
            r"(?:[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*|auto)",
            self.text[self.pos:])
        if decl:
            probe = self.pos + decl.end()
            while probe < len(self.text) \
                    and self.text[probe].isspace():
                probe += 1
            if probe < len(self.text) \
                    and self.text[probe] == "<":
                self.pos = probe
                try:
                    self._skip_template()
                except MaskFlagsError:
                    self.pos = save
                else:
                    probe = self.pos
            tail = re.match(
                r"\s*[&*]?\s*[A-Za-z_]\w*\s*"
                r"(?:\[\s*\d*\s*\])?\s*(?:=\s*)?(?=[{])",
                self.text[probe:])
            if tail and decl.group().strip() not in (
                    "return",):
                self.pos = probe + tail.end()
            else:
                self.pos = save
        value = self._value()
        self._skip()
        if self._peek() == ";":
            self.pos += 1
            self._skip()
        if self.pos != len(self.text):
            self._fail("conteúdo após o valor")
        return value

    def _string(self) -> str:
        # Prefixos u8/u/U/L e raw string R"delim(...)delim";
        # literais adjacentes concatenam em tempo de
        # compilação ("AB" "CD" é um literal só em C++).
        parts = []
        while True:
            self._skip()
            rest = self.text[self.pos:]
            raw = re.match(r'(?:u8|u|U|L)?R"([^()\s\\]{0,16})\(',
                           rest)
            if raw:
                end_marker = ")" + raw.group(1) + '"'
                start = self.pos + raw.end()
                end = self.text.find(end_marker, start)
                if end < 0:
                    self._fail("string raw não fechada")
                parts.append(self.text[start:end])
                self.pos = end + len(end_marker)
            else:
                prefix = re.match(r'(?:u8|u|U|L)(?=")', rest)
                if prefix:
                    self.pos += prefix.end()
                if self._peek() != '"':
                    break
                self.pos += 1
                out = []
                escapes = {"n": "\n", "r": "\r", "t": "\t",
                           "0": "\0", "\\": "\\", '"': '"',
                           "'": "'", "a": "\a", "b": "\b",
                           "f": "\f", "v": "\v", "?": "?"}
                while self.pos < len(self.text):
                    char = self.text[self.pos]
                    self.pos += 1
                    if char == '"':
                        break
                    if char == "\n":
                        self._fail("string não fechada")
                    if char != "\\":
                        out.append(char)
                        continue
                    if self.pos >= len(self.text):
                        self._fail("string não fechada")
                    esc = self.text[self.pos]
                    self.pos += 1
                    if esc in escapes:
                        out.append(escapes[esc])
                    elif esc == "x":
                        digits = re.match(
                            r"[0-9A-Fa-f]+",
                            self.text[self.pos:])
                        if not digits:
                            self._fail("escape \\x inválido")
                        out.append(chr(int(
                            digits.group(), 16) & 0xFF))
                        self.pos += digits.end()
                    elif esc in "uU":
                        width = 4 if esc == "u" else 8
                        digits = self.text[
                            self.pos:self.pos + width]
                        if not re.fullmatch(
                                rf"[0-9A-Fa-f]{{{width}}}",
                                digits):
                            self._fail("escape unicode inválido")
                        out.append(chr(int(digits, 16)))
                        self.pos += width
                    elif esc in "01234567":
                        digits = esc + (
                            re.match(r"[0-7]{0,2}",
                                     self.text[self.pos:])
                            .group())
                        out.append(chr(int(digits, 8) & 0xFF))
                        self.pos += len(digits) - 1
                    elif esc == "\n":
                        continue  # continuação de linha
                    else:
                        self._fail("escape desconhecido")
                else:
                    self._fail("string não fechada")
                parts.append("".join(out))
            # Só continua se o próximo token é outro literal.
            save = self.pos
            self._skip()
            if not re.match(r'(?:u8|u|U|L)?R"|(?:u8|u|U|L)?"',
                            self.text[self.pos:]):
                self.pos = save
                break
        if not parts:
            self._fail("string ilegível")
        return "".join(parts)

    def _char(self) -> str:
        prefix = re.match(r"(?:u8|u|U|L)(?=')",
                          self.text[self.pos:])
        if prefix:
            self.pos += prefix.end()
        match = re.match(r"'(\\.|[^'\\])'",
                         self.text[self.pos:], re.DOTALL)
        if not match:
            self._fail("char não suportado")
        self.pos += match.end()
        token = match.group(1)
        if not token.startswith("\\"):
            return token
        escapes = {"n": "\n", "r": "\r", "t": "\t", "0": "\0",
                   "\\": "\\", "'": "'", '"': '"'}
        if len(token) == 2 and token[1] in escapes:
            return escapes[token[1]]
        self._fail("escape de char não suportado")

    def _braced(self):
        # "{...}": designated (".campo = valor", vira dict)
        # ou posicional (lista); misturar os dois recusa.
        self._expect("{")
        items, fields, seen = [], {}, set()
        designated = None
        while True:
            self._skip()
            if self._peek() == "}":
                self.pos += 1
                return fields if designated else items
            match = re.match(r"\.([A-Za-z_]\w*)\s*=",
                             self.text[self.pos:])
            if match:
                if designated is False:
                    self._fail("designated misturado com "
                               "posicional")
                designated = True
                name = match.group(1)
                self.pos += match.end()
                squashed = _squash_name(name)
                if squashed in seen:
                    self._fail("campo duplicado")
                seen.add(squashed)
                fields[name] = self._value()
            else:
                if designated:
                    self._fail("posicional misturado com "
                               "designated")
                designated = False
                items.append(self._value())
            self._skip()
            if self._peek() == ",":
                self.pos += 1
                continue
            if self._peek() == "}":
                continue
            self._fail("sintaxe inesperada entre elementos")

    def _parens(self) -> list:
        self._expect("(")
        items = []
        while True:
            self._skip()
            if self._peek() == ")":
                self.pos += 1
                return items
            items.append(self._value())
            self._skip()
            if self._peek() == ",":
                self.pos += 1
                continue
            if self._peek() == ")":
                continue
            self._fail("sintaxe inesperada entre argumentos")

    def _value(self):
        self._skip()
        char = self._peek()
        rest = self.text[self.pos:]
        if char == '"' or re.match(
                r'(?:u8|u|U|L)?R"|(?:u8|u|U|L)"',
                                   rest):
            value = self._string()
        elif char == "'" or re.match(r"(?:u8|u|U|L)'", rest):
            value = self._char()
        elif char == "{":
            value = self._braced()
        elif re.match(r"(?:true|false|nullptr|NULL|"
                      r"std::nullopt)\b", rest):
            match = re.match(
                r"true|false|nullptr|NULL|std::nullopt", rest)
            self.pos += match.end()
            value = {"true": True, "false": False}.get(
                match.group())
        elif re.match(r"std::(?:make_pair|make_optional|"
                      r"pair|optional|string)\b", rest):
            # std::make_pair("chave", {...}) é o par do mapa;
            # std::string("...")/optional embrulham o literal.
            self.pos += re.match(
                r"std::(?:make_pair|make_optional|pair|"
                r"optional|string)", rest).end()
            self._skip()
            if self._peek() == "<":
                self._skip_template()
            self._skip()
            if self._peek() == "{":
                inner = self._braced()
                value = inner[0] if isinstance(inner, list) \
                    and len(inner) == 1 else inner
            elif self._peek() == "(":
                args = self._parens()
                if len(args) == 1:
                    value = args[0]
                elif len(args) == 2:
                    value = args
                else:
                    self._fail("construtor std com aridade "
                               "inesperada")
            else:
                self._fail("construtor std sem literal")
        elif re.match(r"std::(?:vector|array|map|"
                      r"unordered_map|unordered_set|set|list|"
                      r"deque|initializer_list)\b", rest):
            self.pos += re.match(
                r"std::(?:vector|array|map|unordered_map|"
                r"unordered_set|set|list|deque|"
                r"initializer_list)", rest).end()
            self._skip()
            if self._peek() == "<":
                self._skip_template()
            self._skip()
            if self._peek() == "{":
                value = self._braced()
            elif self._peek() == "(":
                args = self._parens()
                value = args[0] if len(args) == 1 else args
            else:
                self._fail("container std sem literal")
        elif re.match(r"(?:static_cast|const_cast|"
                      r"reinterpret_cast)<", rest):
            self.pos += re.match(
                r"(?:static_cast|const_cast|"
                r"reinterpret_cast)", rest).end()
            self._skip_template()
            args = self._parens()
            if len(args) != 1:
                self._fail("cast sem literal único")
            value = args[0]
        elif re.match(r"-?(?:0[xX][0-9A-Fa-f']+|0[bB][01']+|"
                      r"\d[\d']*(?:\.\d[\d']*)?)"
                      r"(?:[uUlLfF]+)?\b", rest):
            match = re.match(
                r"-?(?:0[xX][0-9A-Fa-f']+|0[bB][01']+|"
                r"\d[\d']*(?:\.\d[\d']*)?)"
                r"(?:[uUlLfF]+)?", rest)
            token = match.group()
            self.pos += match.end()
            token = re.sub(r"(?:[uUlLfF]+)$", "",
                           token.replace("'", ""))
            if "." in token:
                value = float(token)
            elif re.fullmatch(r"-?0[0-7]+", token):
                # Octal C++: "0362" é 242, não 362.
                value = int(token, 8)
            else:
                value = int(token, 0)
        elif re.match(r"[A-Z]\w*(?:::\w+)*\s*(?:<|[{(\x28])",
                      rest):
            # Construtor de tipo: Record{...} (designated ou
            # posicional) ou Record(...). Nome minúsculo é
            # chamada de função: recusa abaixo.
            self.pos += re.match(r"[A-Z]\w*(?:::\w+)*",
                                 rest).end()
            self._skip()
            if self._peek() == "<":
                self._skip_template()
                self._skip()
            if self._peek() == "{":
                value = self._braced()
            elif self._peek() == "(":
                value = self._parens()
            else:
                self._fail("tipo sem literal")
        elif re.match(r"[A-Za-z_]", char):
            self._fail("variável, chamada ou macro")
        else:
            self._fail("valor ilegível")
        self._skip()
        if self._peek() == "+":
            self._fail("concatenação/operação")
        if re.match(r"(?:\.|->)[A-Za-z_]",
                    self.text[self.pos:]):
            self._fail("método ou acesso a campo")
        if self.text.startswith("::", self.pos):
            self._fail("caminho/chamada não suportada")
        return value


def _cpp_records(text: str) -> list[dict]:
    """Dump C++ de ferramenta (initializer list).

    "std::vector<Record> records = {{...}}" caía no CSV
    posicional e carregava identidade trocada em silêncio.
    A estrutura convertida é a mesma do JSON (lista de
    structs designated/posicionais, mapa indexado pela
    chave via pares, {"records": ...} via struct embrulho,
    slots por nome, nullptr/nullopt) e passa pelo caminho
    validado; posicionais 3/7 também carregam.
    """
    parsed = _CppParser(text.strip()).parse()
    while isinstance(parsed, list) and len(parsed) == 1 \
            and isinstance(parsed[0], list) \
            and len(parsed[0]) == 1 \
            and isinstance(parsed[0][0], list):
        # std::array<Record, 1> records{{{...}}}: a chave
        # extra é o embrulho do array, não uma peça.
        parsed = parsed[0]
    if isinstance(parsed, list) and parsed and all(
            isinstance(item, list) and len(item) == 2
            and isinstance(item[0], str)
            and isinstance(item[1], (dict, list))
            for item in parsed):
        # Valor do par posicional sem a chave (ela é o
        # índice): {flags, texturas} ou {flags, 5 slots}.
        converted = []
        for key, item in parsed:
            if isinstance(item, list):
                if len(item) == 2:
                    item = {"mask_flags": item[0],
                            "mask_textures": item[1]}
                elif len(item) == 6:
                    item = {"mask_flags": item[0],
                            **{f"slot{s}": item[s + 1]
                               for s in range(5)}}
                else:
                    break
            converted.append([key, item])
        else:
            parsed = converted
        # std::map/unordered_map: pares {"chave", {...}}.
        indexed, seen = {}, set()
        for key, item in parsed:
            squashed = _squash_name(key)
            if squashed in seen:
                raise MaskFlagsError(
                    "Dump C++ com chave duplicada na "
                    "exportação.")
            seen.add(squashed)
            indexed[key] = item
        return _json_records(indexed)
    if isinstance(parsed, list) and parsed and not any(
            isinstance(item, dict) for item in parsed):
        if all(isinstance(item, list) for item in parsed):
            if all(len(item) in (3, 7) for item in parsed):
                return [_positional_record(item)
                        for item in parsed]
            raise MaskFlagsError(
                "Dump C++ posicional com largura inválida "
                "(esperadas 3 ou 7 colunas).")
        if len(parsed) in (3, 7):
            return [_positional_record(parsed)]
        raise MaskFlagsError(
            "Dump C++ posicional com largura inválida "
            "(esperadas 3 ou 7 colunas).")
    return _json_records(parsed)


def load_rows(text: str | bytes) -> list[Row]:
    """Ponto de entrada público: recusa nomeada, nunca crash.

    Aninhamento profundo demais (dump cortado/corrompido com
    milhares de ``[``/``{``) estourava a recursão dos parsers
    Lua/JS/Python/TOML e vazava ``RecursionError`` cru; inteiro
    com milhares de dígitos vazava o ``ValueError`` do limite
    de conversão do Python (JSON). Ambos viram MaskFlagsError
    aqui, na raiz, cobrindo todos os formatos de uma vez.
    """
    try:
        return _load_rows(text)
    except csv.Error:
        # Campo maior que o limite do módulo csv (128 KiB)
        # vazava _csv.Error cru; é exportação corrompida ou
        # célula gigante, recusa nomeada como as demais.
        raise MaskFlagsError(
            "Exportação com campo grande demais para ler "
            "(célula gigante ou arquivo corrompido).") from None
    except RecursionError:
        raise MaskFlagsError(
            "Exportação aninhada fundo demais para ler "
            "(estrutura corrompida ou truncada).") from None
    except ValueError as exc:
        if isinstance(exc, MaskFlagsError):
            raise
        if "integer string conversion" in str(exc):
            raise MaskFlagsError(
                "Exportação com número de dígitos demais "
                "para ler.") from None
        raise


def _load_rows(text: str | bytes) -> list[Row]:
    """Aceita JSON, NDJSON, objeto JS/JSON5, array PHP,
    hash Ruby, dump Perl, hashtable PowerShell,
    dump Elixir (mapa/struct/keyword list),
    dump Scala (List/Map/case class),
    dump Dart (mapa/record/construtor),
    dump Swift (dicionário/struct rotulada),
    dump Kotlin (listOf/mapOf),
    initializer C#, dump Java, dump Go, dump Rust,
    initializer list C++,
    literal Python,
    tabela Lua, YAML, TOML, INI, SQL, CSV, Markdown, HTML,
    XML, .xlsx, .ods, SQLite (.db) ou dBase (.dbf)."""
    if isinstance(text, bytes) \
            and text.startswith(SQLITE_HEADER):
        return _rows_from_records(
            [_normalize_record(d)
             for d in _sqlite_records(text)])
    if isinstance(text, bytes) and _looks_like_dbf(text):
        return _rows_from_records(
            [_normalize_record(d) for d in _dbf_records(text)])
    if isinstance(text, bytes):
        if text.startswith(b"PK\x03\x04"):
            text = _spreadsheet_to_csv(text)
        elif text.startswith(b"\xd0\xcf\x11\xe0"):
            raise MaskFlagsError(
                "Planilha .xls antiga não suportada: salve como "
                ".xlsx ou CSV.")
        else:
            text = decode_export(text)
    stripped = text.strip().lstrip("\ufeff").strip()
    if not stripped:
        raise MaskFlagsError("Entrada vazia.")
    if "<table" in stripped.casefold() and not (
            stripped.startswith("<?xml")
            and "<workbook" in stripped.casefold()):
        # SpreadsheetML tem <Table> de planilha, não de HTML:
        # com declaração XML + Workbook quem trata é o XML.
        # Tabela HTML: cada tabela tenta o caminho validado;
        # visível que carrega vence oculta (rascunho), duas
        # visíveis válidas diferentes são ambíguas e nenhuma
        # carregando recusa nomeada, sem adivinhar.
        loaded, first_error = [], None
        for hidden, table_csv in _html_table_csvs(stripped):
            try:
                rows = load_rows(table_csv)
            except MaskFlagsError as exc:
                first_error = first_error or exc
                continue
            loaded.append((hidden, rows))
        visible = [rows for hidden, rows in loaded if not hidden]
        chosen = visible or [rows for _, rows in loaded]
        if not chosen:
            raise MaskFlagsError(
                "Tabela HTML sem cabeçalho MaskFlags "
                "reconhecido.") from first_error
        if any(rows != chosen[0] for rows in chosen[1:]):
            raise MaskFlagsError(
                "Duas tabelas HTML válidas diferentes "
                "(forma ambígua).")
        return chosen[0]
    if stripped.startswith("<?xml") or (
            stripped[0] == "<" and re.search(
                r"<\s*(?:key|hash|chave|mask_?flags|"
                r"mask_?textures|flags|texturas|mascaras)"
                r"[\s>/]|\bmask_?(?:flags|textures)\s*=",
                stripped, re.IGNORECASE)):
        # XML só com declaração ou nome de coluna conhecido:
        # dado posicional com hash entre <> ("<AB00CD>,F2,…")
        # segue no caminho CSV, nunca vira XML por engano.
        xml = _xml_records(stripped)
        if isinstance(xml, str):
            return load_rows(xml)
        records = [_normalize_record(d) for d in xml]
    elif _looks_like_perl(stripped):
        # Dump Perl (Data::Dumper de ferramenta): "$VAR1 ="
        # caía no Ruby e morria nomeado; parser estrito
        # (nada executado) vira a mesma estrutura do JSON e
        # passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _perl_records(stripped)]
    elif _looks_like_powershell(stripped):
        # Dump PowerShell (ferramenta Windows): "@{...}"
        # caía no TOML e "$records = @(...)" no Ruby,
        # morrendo nomeados; parser estrito (nada executado)
        # vira a mesma estrutura do JSON e passa pelo
        # caminho validado.
        records = [_normalize_record(d)
                   for d in _powershell_records(stripped)]
    elif _looks_like_elixir(stripped):
        # Dump Elixir (inspect de ferramenta BEAM/Elixir):
        # "records = [%{key: ...}]" caía no JS e
        # "[%{\"key\" => ...}]" no Ruby, morrendo
        # nomeados; parser estrito (nada executado) vira
        # a mesma estrutura do JSON e passa pelo caminho
        # validado.
        records = [_normalize_record(d)
                   for d in _elixir_records(stripped)]
    elif _looks_like_scala(stripped):
        # Dump Scala (ferramenta JVM/Scala):
        # "val records = List(Map(\"key\" -> ...))" caía
        # no CSV e "Vector(Record(key = ...))" no TOML,
        # morrendo nomeados; parser estrito (nada
        # executado) vira a mesma estrutura do JSON e
        # passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _scala_records(stripped)]
    elif _looks_like_dart(stripped):
        # Dump Dart (ferramenta Flutter/Dart):
        # "const records = <Map<String, Object?>>[...]"
        # caía no JS e "[(key: '...', ...)]" no Swift,
        # morrendo nomeados; parser estrito (nada
        # executado) vira a mesma estrutura do JSON e
        # passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _dart_records(stripped)]
    elif _looks_like_swift(stripped):
        # Dump Swift (ferramenta macOS/iOS):
        # "[\"key\": ...]" caía no JSON e "Record(key: ...)"
        # no JS, morrendo nomeados; parser estrito (nada
        # executado) vira a mesma estrutura do JSON e passa
        # pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _swift_records(stripped)]
    elif _looks_like_rust(stripped):
        # Dump Rust (ferramenta Rust, Debug {:#?}/vec!):
        # "vec![Record { ... }]" caía no CSV e
        # "[Record { ... }]" no JS, morrendo nomeados;
        # parser estrito (nada executado) vira a mesma
        # estrutura do JSON e passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _rust_records(stripped)]
    elif _looks_like_go(stripped):
        # Dump Go (ferramenta Go, fmt %#v): "[]main.Record{{...}}"
        # caía no JS e "map[string]Record{...}" no CSV,
        # morrendo nomeados; parser estrito (nada executado)
        # vira a mesma estrutura do JSON e passa pelo
        # caminho validado.
        records = [_normalize_record(d)
                   for d in _go_records(stripped)]
    elif _looks_like_kotlin(stripped):
        # Dump Kotlin (ferramenta JVM): "listOf(mapOf(
        # \"key\" to ...))" caía no CSV e morria nomeado;
        # parser estrito (nada executado) vira a mesma
        # estrutura do JSON e passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _kotlin_records(stripped)]
    elif _looks_like_java(stripped):
        # Dump Java (ferramenta JVM): "List.of(Map.of(...))"
        # caía no CSV e "new ArrayList<>(...)" no C#,
        # morrendo nomeados; parser estrito (nada executado)
        # vira a mesma estrutura do JSON e passa pelo
        # caminho validado.
        records = [_normalize_record(d)
                   for d in _java_records(stripped)]
    elif _looks_like_csharp(stripped):
        # Dump C# (ferramenta .NET): "new[] { new { ... } }"
        # caía no TOML e morria nomeado; parser estrito
        # (nada executado) vira a mesma estrutura do JSON e
        # passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _csharp_records(stripped)]
    elif _looks_like_ruby(stripped):
        # Hash Ruby (inspect de ferramenta): símbolo/%w/nil
        # caíam no PHP/JS e morriam nomeados; parser estrito
        # (nada executado) vira a mesma estrutura do JSON e
        # passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _ruby_records(stripped)]
    elif _looks_like_php(stripped):
        # Dump PHP (var_export/print_r de ferramenta web):
        # caía no caminho CSV e morria como "sem cabeçalho
        # reconhecido"; parser estrito (nada executado) vira
        # a mesma estrutura do JSON e passa pelo caminho
        # validado.
        try:
            records = [_normalize_record(d)
                       for d in _php_records(stripped)]
        except MaskFlagsError:
            # Rocket com chave string em lista de hashes é
            # Ruby inspect, não PHP: "[{\"key\" => ...}]".
            # PHP válido nunca chega aqui; Ruby inválido
            # recusa nomeado pelo próprio parser.
            if "{" not in stripped:
                raise
            records = [_normalize_record(d)
                       for d in _ruby_records(stripped)]
    elif _looks_like_lua(stripped):
        # Tabela Lua (ferramenta de jogo/mod): "return {{...}}"
        # caía no CSV e morria como "sem cabeçalho reconhecido";
        # parser estrito (nada executado) vira a mesma estrutura
        # do JSON e passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _lua_records(stripped)]
    elif _looks_like_cpp(stripped):
        # Dump C++ (ferramenta nativa, initializer list):
        # "std::vector<Record> records = {{...}}" caía no
        # CSV posicional e carregava identidade trocada em
        # silêncio; parser estrito (nada executado) vira a
        # mesma estrutura do JSON e passa pelo caminho
        # validado.
        records = [_normalize_record(d)
                   for d in _cpp_records(stripped)]
    elif _looks_like_sql(stripped):
        # Dump .sql (sqlite .dump/mysqldump/ferramenta):
        # caía no caminho CSV e morria como "Sem linhas na
        # exportação". INSERT vira dict p/ o caminho
        # validado; CREATE TABLE dá a ordem sem lista.
        records = [_normalize_record(d)
                   for d in _sql_records(stripped)]
    elif _looks_like_toml(stripped):
        # Exportação TOML (dump de ferramenta/config):
        # "[[records]]" caía no caminho JSON e morria como
        # "JSON/NDJSON inválido na linha 1". tomllib (stdlib)
        # vira a mesma estrutura do JSON e passa pelo caminho
        # validado; campo duplicado já recusa no parser.
        try:
            records = [_normalize_record(d)
                       for d in _toml_records(stripped)]
        except MaskFlagsError as exc:
            if not str(exc).startswith("TOML inválido") \
                    or not _looks_like_ini(stripped):
                raise
            # "[chave]" com flags numéricas e texturas sem
            # aspas denuncia TOML pelo dígito, mas é INI:
            # o parser TOML recusou e a forma INI carrega
            # pelo caminho validado. "[[records]]" quebrado
            # não é INI e segue recusando acima.
            records = [_normalize_record(d)
                       for d in _ini_records(stripped)]
    elif _looks_like_ini(stripped):
        # Exportação INI (dump de ferramenta/config, uma
        # seção por peça): "[AB00CD]" caía no caminho JSON
        # e morria como "JSON/NDJSON inválido na linha 1".
        # configparser (stdlib) vira a mesma estrutura do
        # JSON indexado e passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _ini_records(stripped)]
    elif _looks_like_js(stripped):
        # Objeto JS/JSON5 (ferramenta web/console): chave sem
        # aspas/vírgula final caía no JSON e morria como
        # "JSON/NDJSON inválido na linha 1"; parser estrito
        # (nada executado) vira a mesma estrutura do JSON e
        # passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _js_records(stripped)]
    elif stripped[0] == "(" or (
            stripped[0] in "[{"
            and _looks_like_python_literal(stripped)):
        records = [_normalize_record(d)
                   for d in _python_literal_records(stripped)]
    elif stripped[0] in "[{":
        try:
            parsed = json.loads(
                stripped,
                object_pairs_hook=_json_no_duplicate_keys)
        except json.JSONDecodeError:
            # NDJSON: um objeto por linha, forma comum de dump
            # em streaming. Linha inválida vira erro nomeado
            # (com o número da linha, sem expor o conteúdo),
            # nunca traceback cru do parser.
            parsed = []
            for number, line in enumerate(
                    stripped.splitlines(), start=1):
                if not line.strip():
                    continue
                try:
                    item = json.loads(
                        line,
                        object_pairs_hook=_json_no_duplicate_keys)
                except json.JSONDecodeError as exc:
                    raise MaskFlagsError(
                        "JSON/NDJSON inválido na linha "
                        f"{number}.") from exc
                if not isinstance(item, dict):
                    raise MaskFlagsError(
                        "NDJSON esperado: um objeto por linha "
                        f"(linha {number}).")
                parsed.append(item)
        records = [_normalize_record(d)
                   for d in _json_records(parsed)]
    elif _looks_like_yaml(stripped):
        # Exportação YAML (dump de ferramenta/config): caía
        # no caminho CSV e morria como "sem cabeçalho
        # reconhecido". Subconjunto estrito vira a mesma
        # estrutura do JSON e passa pelo caminho validado.
        records = [_normalize_record(d)
                   for d in _yaml_records(stripped)]
    else:
        # "|" também delimita CSV de algumas ferramentas;
        # sem ele o cabeçalho virava coluna única e a linha
        # morria como "número de colunas diferente". O
        # delimitador do cabeçalho é o que revela nomes de
        # coluna conhecidos; sem nenhum nome conhecido, a
        # exportação é posicional sem cabeçalho (pandas
        # header=False) e o delimitador é o que produz
        # largura uniforme 3/7 com flags e 5 texturas
        # válidas — contar separadores na 1ª linha escolheria
        # o ";" das texturas no CSV por vírgula.
        # Preâmbulo de ferramenta antes da tabela: comentários
        # ("# exportado em...") e a diretiva "sep=;" que o
        # próprio Excel grava na 1ª linha. Sem remover, o
        # cabeçalho não era a 1ª linha e a exportação inteira
        # morria como "sem cabeçalho reconhecido". Só o prefixo
        # é removido; linha de dados nunca começa com "#"/"sep=".
        sep_hint = None
        lines = stripped.splitlines()
        # Comentário só é preâmbulo se há cabeçalho depois dele;
        # sem cabeçalho, uma 1ª linha com "#" pode ser dado
        # posicional e removê-la calada perderia uma peça.
        has_header = any(
            _is_column_name(cell)
            for line in lines
            for delimiter in (";", "\t", ",", "|")
            for cell in next(csv.reader(
                io.StringIO(line), delimiter=delimiter), []))
        while lines:
            first = lines[0].strip()
            if not first or (has_header
                             and first.startswith(("#", "//"))):
                lines.pop(0)
            elif first.casefold().startswith("sep=") \
                    and len(first) == 5:
                sep_hint = first[4]
                lines.pop(0)
            else:
                break
        stripped = "\n".join(lines)
        if not stripped:
            raise MaskFlagsError("Sem linhas na exportação.")
        markdown_csv = _markdown_table_csv(lines)
        if markdown_csv is not None:
            stripped = markdown_csv
            lines = stripped.splitlines()
        candidates = (";", "\t", ",", "|")
        if sep_hint in candidates:
            candidates = (sep_hint, *(c for c in candidates
                                       if c != sep_hint))
        # Título/banner antes do cabeçalho, na mesma aba ou no
        # CSV ("Tabela MaskFlags — exportado em...", linha de
        # fonte, linha em branco): arranjo comum de pasta real
        # que derrubava a exportação inteira, porque só a 1ª
        # linha era tentada como cabeçalho. Cabeçalho de
        # verdade reconhece ≥2 colunas; o localizado após
        # preâmbulo precisa incluir mask_flags, p/ uma linha
        # de dados posicional nunca ser confundida com ele.
        # Sem cabeçalho localizado, o comportamento antigo
        # fica: 1 nome reconhecido na 1ª linha ainda gera o
        # erro nomeado de colunas ausentes.
        def best_header(line, *, need_flags):
            scored = [(len(recognized), -order, candidate)
                      for order, candidate in enumerate(candidates)
                      if len(recognized := _recognized_columns(
                          line, candidate)) >= 2
                      and (not need_flags
                           or "mask_flags" in recognized)]
            return max(scored)[2] if scored else None

        header_delimiter = best_header(lines[0],
                                       need_flags=False)
        if header_delimiter is None:
            for index in range(1, len(lines)):
                header_delimiter = best_header(
                    lines[index], need_flags=True)
                if header_delimiter is not None:
                    lines = lines[index:]
                    stripped = "\n".join(lines)
                    break
        if header_delimiter is None:
            header_delimiter = next(
                (candidate for candidate in candidates
                 if _recognized_columns(lines[0], candidate)),
                None)
        if header_delimiter is not None:
            reader = csv.DictReader(io.StringIO(stripped),
                                    delimiter=header_delimiter)
            # Cabeçalho com a mesma coluna reconhecida duas
            # vezes ("key,key,...", "mask_texture_0" repetido):
            # o DictReader colapsa nomes idênticos e fica com o
            # último valor em silêncio, trocando identidade/
            # flags/textura sem aviso — a coluna alias duplicada
            # ("key,chave") já recusava em _normalize_record,
            # mas nunca via a idêntica. Coluna desconhecida
            # repetida ("obs,obs") segue tolerada.
            seen_names = set()
            for name in reader.fieldnames or []:
                if name in seen_names \
                        and _is_column_name(name):
                    canonical = _COLUMN_ALIASES.get(
                        _squash_name(name), _squash_name(name))
                    raise MaskFlagsError(
                        "Coluna duplicada na exportação: "
                        f"{canonical}")
                seen_names.add(name)
            header = [str(name).strip().casefold()
                      for name in reader.fieldnames or []]
            raw_records = []
            for record in reader:
                if [str(v).strip().casefold()
                        for v in record.values()
                        if v is not None] == header:
                    # Cabeçalho repetido no meio: exportações
                    # concatenadas. Sem pular, "mask_flags" era
                    # lido como hex e o erro saía enganoso
                    # ("fora de 0-255: 578").
                    continue
                raw_records.append(record)
            # Rodapé após os dados — linha de total da Tabela
            # do Excel ("Total geral", contagem) e nota/fonte
            # numa célula só — arranjo comum de pasta real que
            # derrubava a exportação inteira. Só o bloco final
            # é descartado, e só nas formas inequívocas: rótulo
            # de total sem as 5 texturas, ou célula única de
            # nota (com espaço/dois-pontos; hash sozinho não é
            # nota). Linha igual no meio segue recusando.
            def is_footer(record):
                values = [str(v).strip() for v in record.values()
                          if v is not None]
                nonempty = [v for v in values if v]
                if len(nonempty) == 1 and (
                        any(c.isspace() for c in nonempty[0])
                        or ":" in nonempty[0]):
                    return True
                key_value = next(
                    (str(v).strip() for name, v in record.items()
                     if name is not None and _COLUMN_ALIASES.get(
                         _squash_name(name)) == "key"), "")
                if _squash_name(key_value) not in (
                        "total", "totalgeral", "grandtotal",
                        "subtotal", "totais"):
                    return False
                try:
                    _, _, textures = _normalize_record(record)
                except MaskFlagsError:
                    return True
                return len(textures) != 5 or not any(
                    str(t).strip() for t in textures)

            while len(raw_records) > 1 \
                    and is_footer(raw_records[-1]):
                raw_records.pop()
            records = []
            for record in raw_records:
                if None in record or any(v is None
                                         for v in record.values()):
                    raise MaskFlagsError(
                        "Linha CSV com número de colunas diferente "
                        "do cabeçalho.")
                records.append(_normalize_record(record))
        else:
            records = None
            for candidate in candidates:
                rows = [row for row in csv.reader(
                    io.StringIO(stripped), delimiter=candidate)
                    if row and any(cell.strip() for cell in row)]
                if rows and len({len(row) for row in rows}) == 1 \
                        and len(rows[0]) in (4, 8):
                    # pandas header=False com index=True (padrão):
                    # coluna de índice 0,1,2,... antes das 3/7
                    # colunas. Só descarta se for sequência exata
                    # a partir de 0 ou 1; qualquer outra 1ª coluna
                    # é largura ambígua e recusa abaixo.
                    index = [row[0].strip() for row in rows]
                    if index == [str(i) for i in range(len(rows))] \
                            or index == [str(i + 1)
                                         for i in range(len(rows))]:
                        rows = [row[1:] for row in rows]
                if not rows or len({len(row) for row in rows}) != 1 \
                        or len(rows[0]) not in (3, 7):
                    continue
                try:
                    trial = [_normalize_record(
                        _positional_record(row)) for row in rows]
                    for key, flags, textures in trial:
                        if not str(key).strip() \
                                or len(textures) != 5:
                            raise MaskFlagsError(
                                "linha posicional inválida")
                        parse_flags(flags, hex_column=True) \
                            if _is_hex_form(flags) \
                            else parse_flags(flags)
                except MaskFlagsError:
                    continue
                records = trial
                break
            if records is None:
                raise MaskFlagsError(
                    "CSV sem cabeçalho reconhecido nem forma "
                    "posicional válida (esperadas 3 ou 7 "
                    "colunas: key, mask_flags, mask_textures "
                    "ou os 5 slots).")
    return _rows_from_records(records)


# Linhas conhecidas (fatos D de docs/MATERIAL_RESEARCH.md), só 2 pontos.
KNOWN_ROWS = (
    make_row("780E8D12", 0xF2,
             ["F689DBDD85B0F79C", "1F1E10FACFDD318B", "981DADCFCDCBD873",
              "5E4C62E908A811CC", "9AD9A9CD2697B2E7"]),
    make_row("99DDD0B0", 0xC0, ["0", "0", "0", "0", "670891C1CAFD29E3"]),
)


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3 or len(set(xs)) < 2 or len(set(ys)) < 2:
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) *
                    sum((y - my) ** 2 for y in ys))
    return round(num / den, 4) if den else None


def _slot_support(rows: list[Row]) -> list[dict]:
    return [{"slot": slot,
             "present": sum(r.aux_present[slot] for r in rows),
             "absent": sum(not r.aux_present[slot] for r in rows)}
            for slot in range(4)]


def _best_bit_slot_mapping(rows: list[Row]) -> dict:
    """Melhor mapeamento injetivo bit→slot aux (bit ligado <=> slot presente).

    A seleção maximiza a acurácia balanceada (média por slot de
    sensibilidade e especificidade; slot sem as duas classes não
    entra) e usa a acurácia bruta só como desempate: com slot
    raro, a bruta premia bit sempre desligado sem sinal nenhum.
    ``baseline_accuracy`` é o trivial prever a classe majoritária
    de cada slot, para comparar com a bruta do mapeamento.
    """
    support = _slot_support(rows)
    baseline = sum(max(s["present"], s["absent"])
                   for s in support) / (len(rows) * 4) if rows else 0.0
    # Tabela de contingência bit×slot numa passagem só: varrer
    # as linhas dentro das 1.680 permutações custava >120 s nas
    # 11.171 peças da tabela real (medido 24/12/2026) — o motor
    # não rodaria a exportação do titular em tempo útil. Os
    # contadores são os mesmos inteiros, então acurácias,
    # empates e veredito saem idênticos.
    table = [[[0, 0, 0, 0] for _ in range(4)] for _ in range(8)]
    for row in rows:
        present = row.aux_present
        for bit in range(8):
            predicted = bool((row.mask_flags >> bit) & 1)
            for slot in range(4):
                cell = table[bit][slot]
                if predicted and present[slot]:
                    cell[0] += 1
                elif predicted:
                    cell[1] += 1
                elif present[slot]:
                    cell[3] += 1
                else:
                    cell[2] += 1
    best = None
    equivalent: list[tuple[int, ...]] = []
    passing: list[tuple[int, ...]] = []
    for bits in itertools.permutations(range(8), 4):
        correct = 0
        balanced_slots: list[float | None] = []
        for slot in range(4):
            tp, fp, tn, fn = table[bits[slot]][slot]
            correct += tp + tn
            balanced_slots.append(
                (tp / (tp + fn) + tn / (tn + fp)) / 2
                if tp + fn and tn + fp else None)
        total = len(rows) * 4
        accuracy = correct / total if total else 0.0
        measured = [b for b in balanced_slots if b is not None]
        balanced = (sum(measured) / len(measured)
                    if measured else None)
        score = (balanced if balanced is not None else -1.0, accuracy)
        # Empate exato não é o único caso não identificável: um
        # segundo mapeamento que também passa em todos os portões
        # (bruta, balanceada e pior slot) é uma leitura rival dos
        # mesmos dados — ex.: bits que discordam em 4 de 200
        # linhas, troca deles com balanceada 0,99 e pior slot
        # 0,98. Candidato exige ser o único aprovado.
        if accuracy >= MAPPING_ACCURACY_THRESHOLD \
                and balanced is not None \
                and balanced >= MAPPING_ACCURACY_THRESHOLD \
                and measured and min(measured) \
                >= MAPPING_ACCURACY_THRESHOLD:
            passing.append(bits)
        # Bits perfeitamente correlacionados empatam: o primeiro
        # permutado não é "o" mapeamento. Registrar todos os
        # equivalentes no topo para o veredito não fingir
        # identificabilidade (ex.: flags só 0xF0/0x00 repetidas
        # davam candidate_for_d com bit_for_slot arbitrário).
        if best is not None and score == best["_score"]:
            equivalent.append(bits)
        if best is None or score > best["_score"]:
            equivalent = [bits]
            # Só agregados saem: contar contraexemplos sem expor
            # as chaves das peças da tabela do titular.
            counterexample_count = sum(
                any(((row.mask_flags >> bits[s]) & 1)
                    != row.aux_present[s] for s in range(4))
                for row in rows)
            best = {"bit_for_slot": list(bits),
                    "accuracy": round(accuracy, 4),
                    "balanced_accuracy": (round(balanced, 4)
                                          if balanced is not None
                                          else None),
                    # A média esconde slot fraco: 1,1,1,0,80 dá
                    # balanceada 0,95 e virava candidato com um
                    # slot errando 20% das duas classes.
                    "slot_balanced_accuracy": [
                        round(b, 4) if b is not None else None
                        for b in balanced_slots],
                    "min_slot_balanced_accuracy": (
                        round(min(measured), 4) if measured
                        else None),
                    "baseline_accuracy": round(baseline, 4),
                    "slot_support": support,
                    "counterexample_count": counterexample_count,
                    "_score": score}
    del best["_score"]
    best["equivalent_mappings"] = len(equivalent)
    best["passing_mappings"] = len(passing)
    # Bits ambíguos = união dos mapeamentos aprovados nos
    # portões; sem nenhum aprovado, a dos equivalentes no topo.
    rivals = passing if passing else equivalent
    best["ambiguous_bits_for_slot"] = [
        sorted({bits[slot] for bits in rivals}) for slot in range(4)]
    return best


def _canonical_key(key: str) -> str:
    # Chave é hash hex: caixa, prefixo 0x, zeros à esquerda e
    # separadores de agrupamento são só forma de exportação
    # ("780E8D12", "780e8d12", "0x780E8D12", "0780E8D12",
    # "780E-8D12" são a mesma peça). Chave não-hex mantém a
    # forma, só sem caixa ("K-001" != "K001").
    digits = _hex_digits(key)
    if digits is not None:
        return digits.lstrip("0") or "0"
    return key.strip().casefold()


def correlate(rows: list[Row]) -> dict:
    if not rows:
        raise MaskFlagsError("Sem linhas para correlacionar.")
    # A mesma peça exportada duas vezes em formas diferentes
    # (merge de exportações) não é peça nova — contar as duas
    # inflava linhas e suporte por slot e 15 peças duplicadas
    # já passavam nos portões como candidate_for_d.
    keys = [_canonical_key(r.key) for r in rows]
    if len(set(keys)) != len(keys):
        raise MaskFlagsError("Chaves duplicadas na tabela.")
    by_flags: dict[str, Counter] = {}
    for row in rows:
        by_flags.setdefault(f"{row.mask_flags:02X}", Counter())[
            row.aux_count] += 1
    per_bit = []
    for bit in range(8):
        on = [r for r in rows if r.mask_flags >> bit & 1]
        off = [r for r in rows if not r.mask_flags >> bit & 1]
        per_bit.append({
            "bit": bit, "rows_on": len(on), "rows_off": len(off),
            "aux_mean_on": round(sum(r.aux_count for r in on) / len(on), 3)
            if on else None,
            "aux_mean_off": round(sum(r.aux_count for r in off) / len(off), 3)
            if off else None,
            "slot_presence_on": [round(
                sum(r.aux_present[s] for r in on) / len(on), 3)
                if on else None for s in range(4)],
        })
    mapping = _best_bit_slot_mapping(rows)
    enough = len(rows) >= MIN_ROWS_FOR_VERDICT and \
        len({r.aux_count for r in rows}) > 1
    # Slot sem suporte das duas classes não identifica bit: a
    # acurácia bruta alta aí é só a classe majoritária.
    supported = all(
        s["present"] >= MIN_SLOT_CLASS_ROWS
        and s["absent"] >= MIN_SLOT_CLASS_ROWS
        for s in mapping["slot_support"])
    if not enough:
        verdict = "insufficient_data"
    elif mapping["accuracy"] < MAPPING_ACCURACY_THRESHOLD:
        verdict = "simple_bit_slot_mapping_falsified"
    elif not supported or mapping["balanced_accuracy"] is None \
            or mapping["balanced_accuracy"] \
            < MAPPING_ACCURACY_THRESHOLD:
        verdict = "insufficient_slot_support"
    elif mapping["min_slot_balanced_accuracy"] is None \
            or mapping["min_slot_balanced_accuracy"] \
            < MAPPING_ACCURACY_THRESHOLD:
        # Média no limiar com um slot fraco não identifica o
        # mapeamento inteiro: sem candidato p/ D.
        verdict = "mapping_consistent_weak_slot"
    elif mapping["equivalent_mappings"] > 1 \
            or mapping["passing_mappings"] > 1:
        # Consistente, mas bits correlacionados não identificam
        # qual bit é de qual slot — empate exato ou rival também
        # aprovado nos portões: sem candidato p/ D.
        verdict = "mapping_consistent_ambiguous"
    else:
        verdict = "mapping_consistent_candidate_for_d"
    return {
        "target": TARGET, "rows": len(rows),
        "evidence": "E",  # nunca elevado automaticamente
        "candidate_for_d": verdict.endswith("candidate_for_d"),
        "verdict": verdict,
        "aux_count_distribution": dict(sorted(
            Counter(r.aux_count for r in rows).items())),
        "flags_x_aux_count": {k: dict(sorted(v.items()))
                              for k, v in sorted(by_flags.items())},
        "popcount_vs_aux_pearson": _pearson(
            [float(r.mask_flags.bit_count()) for r in rows],
            [float(r.aux_count) for r in rows]),
        "per_bit": per_bit, "best_mapping": mapping,
        "slot4_present_rows": sum(r.slot4_present for r in rows),
        "note": ("Agregados apenas; tabela bruta não é publicada. "
                 "Correlação não prova semântica no shader."),
    }


# --- Marcadores sintéticos R/G/B para o slot 4 ---------------------------
MARKER_PATCHES = (
    ("red", (255, 0, 0)), ("green", (0, 255, 0)), ("blue", (0, 0, 255)),
    ("gray128", (128, 128, 128)), ("white", (255, 255, 255)),
    ("black", (0, 0, 0)),
)
MARKER_INTERPRETATION = {
    "slot4_direct_rgb": "Patches mantêm matiz puro; cinza neutro.",
    "aux_slots_tint_mask": "Desvio de matiz segue MaskTints/ColorTint "
                           "da branca (FFDCE3E5), igual em todos os patches.",
    "garment_preset_inheritance": "Desvio não explicado pelas tintas "
                                  "conhecidas indica preset/herança (F).",
}


def marker_grid(size: int = 1024) -> dict:
    """Grade 3×2 de patches puros (RGBA), determinística, slot 4 apenas."""
    if size < 6 or size % 2:
        raise MaskFlagsError("Tamanho do marcador deve ser par e >= 6.")
    cols, rows_n = 3, 2
    pixels = bytearray()
    for y in range(size):
        patch_row = min(y * rows_n // size, rows_n - 1)
        for x in range(size):
            patch_col = min(x * cols // size, cols - 1)
            r, g, b = MARKER_PATCHES[patch_row * cols + patch_col][1]
            pixels += bytes((r, g, b, 255))
    return {"size": size, "slot": 4, "editable_slot_only": True,
            "patches": [name for name, _ in MARKER_PATCHES],
            "layout": "3x2: red green blue / gray128 white black",
            "sha256": hashlib.sha256(bytes(pixels)).hexdigest(),
            "rgba": bytes(pixels),
            "interpretation": MARKER_INTERPRETATION,
            "control_entry_untouched": 674}


def assess(rows: list[Row] | None = None) -> dict:
    rows = list(KNOWN_ROWS if rows is None else rows)
    marker = marker_grid(64)
    return {"correlation": correlate(rows),
            "known_rows_only": rows == list(KNOWN_ROWS),
            "real_table_in_repo": False,
            "marker": {k: v for k, v in marker.items() if k != "rgba"},
            "native_ready": False}


def to_markdown(rows: list[Row] | None = None) -> str:
    result = assess(rows)
    corr = result["correlation"]
    lines = [
        "# MaskFlags × máscaras — correlação e marcadores R/G/B", "",
        ("Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · "
        "controle 674 · arte sintética. Gerado por "
        "`backend/mask_flags.py`; nenhum nível elevado sem prova."), "",
        ("- A tabela real das 11.171 peças **não** está neste repositório "
        "(dado da cópia do titular); o motor roda localmente sobre "
        "exportação JSON/CSV e publica só agregados."),
        (f"- Linhas analisadas nesta geração: {corr['rows']} "
        f"({'só branca/controle conhecidos' if result['known_rows_only'] else 'tabela fornecida'})."),
        (f"- Veredito: `{corr['verdict']}` (evidência E; "
        f"`candidate_for_d={str(corr['candidate_for_d']).lower()}`)."),
        (f"- Melhor mapeamento bit→slot: bits "
        f"{corr['best_mapping']['bit_for_slot']} para slots 0–3, "
        f"acurácia {corr['best_mapping']['accuracy']} "
        f"(balanceada {corr['best_mapping']['balanced_accuracy']}, "
        f"pior slot "
        f"{corr['best_mapping']['min_slot_balanced_accuracy']}, "
        f"baseline trivial "
        f"{corr['best_mapping']['baseline_accuracy']}; candidato "
        f"exige balanceada e pior slot "
        f"≥{MAPPING_ACCURACY_THRESHOLD} e ≥"
        f"{MIN_SLOT_CLASS_ROWS} linhas de cada classe por slot; "
        f"{corr['best_mapping']['counterexample_count']} "
        f"contraexemplo(s), contados sem expor chaves; "
        f"{corr['best_mapping']['equivalent_mappings']} mapeamento(s) "
        f"equivalente(s) no topo e "
        f"{corr['best_mapping']['passing_mappings']} aprovado(s) nos "
        f"portões — mais de um aprovado é ambíguo e não gera "
        f"candidato)."),
        ("- Marcadores sintéticos slot 4: grade 3×2 "
        "R/G/B/cinza128/branco/preto, alfa 255, controle 674 intacto; "
        "desvio de matiz falsifica `slot4_direct_rgb`."),
        "- `native_ready=false`: correlação/marcador não são integração.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true")
    parser.add_argument("--input", help="exportação local JSON/CSV/.xlsx/.ods/SQLite (não versionar)")
    args = parser.parse_args()
    rows = None
    if args.input:
        with open(args.input, "rb") as handle:
            rows = load_rows(handle.read())
    print(to_markdown(rows) if args.markdown
          else json.dumps(assess(rows), indent=2))


if __name__ == "__main__":
    main()
