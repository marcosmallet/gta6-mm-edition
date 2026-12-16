"""Catálogo de referência do Material Studio. Não depende de arquivos do jogo."""

import hashlib
import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .settings import config, require, space, workspace

router = APIRouter(prefix="/api/materials")
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
ItemHash = Annotated[str, StringConstraints(pattern=r"^[a-fA-F0-9]{8}$", to_upper=True)]
TextureHash = Annotated[
    str, StringConstraints(pattern=r"^[a-fA-F0-9]{16}$", to_upper=True)
]
FIELDS = [
    "name",
    "hash",
    "shader",
    "preset",
    "GarmentPreset",
    "MaskFlags",
    "MaskTint",
    "MaskTextures",
    "MaskTints",
    "ColorTint",
    "MaskScale",
    "base_color",
    "normal",
    "roughness",
    "metallic",
    "opacity",
    "decal",
    "uv_sets",
    "model",
    "Uv",
    "UvTransform",
    "LayerName",
    "RecordName",
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Garment(Strict):
    item_hash: ItemHash
    texture_hash: TextureHash
    name: Text
    character: Text | None = None
    category: Text | None = None
    variant: Text | None = None
    garment: Text | None = None
    file: str | None = Field(None, pattern=r"^[\w-]{1,120}\.[a-zA-Z0-9]{1,12}$")
    entry: int | None = Field(None, ge=0, le=2**31 - 1)
    format: Text | None = None
    width: int | None = Field(None, ge=1, le=32768)
    height: int | None = Field(None, ge=1, le=32768)
    mips: int | None = Field(None, ge=1, le=16)
    material: dict[Text, Text | None] = Field(default_factory=dict, max_length=40)


class Catalog(Strict):
    source: Text
    platform: Text | None = None
    version: Text | None = None
    items: list[Garment] = Field(min_length=1, max_length=100)


class Note(Strict):
    item_hash: ItemHash
    kind: Literal["hypothesis", "experiment"]
    text: Annotated[
        str, StringConstraints(min_length=1, max_length=1000, strip_whitespace=True)
    ]


# Fatos pontuais do levantamento descrito em MATERIAL_RESEARCH.md.
WHITE = "4215264C"
NAVY = "34428AA7"
VICE = "E5EBEF7F"
SHARED = [
    "40C61113",
    "45A8929C",
    "CED4ACD3",
    "965CBAC8",
    "82394761",
    "72FF89BD",
    "E2F5EA88",
]
LAYERS = [
    "F689DBDD85B0F79C",
    "1F1E10FACFDD318B",
    "981DADCFCDCBD873",
    "5E4C62E908A811CC",
]
TRANSFORM = "20.089448928833008 0 0 0 0 20.089448928833008 0 0 -9.277679443359375 -10.997527122497559 1 0"

# Medições do Mip 0 com alfa > 0, reproduzíveis via scripts.material_channels.
MEASURED = {
    WHITE: ("247941", "74.702 / 53.196 / 101.882 / 249.939"),
    NAVY: ("249883", "86.211 / 69.167 / 103.259 / 249.486"),
    VICE: ("130033", "0.458 / 122.741 / 0.458 / 231.683"),
}


def reference():
    for key, index, texture, suffix, variant, flags, record in (
        (WHITE, 1019, "9AD9A9CD2697B2E7", "060", "Branca", "0xF2", "780E8D12"),
        (NAVY, 674, "670891C1CAFD29E3", "061", "Azul-marinho", "0xC0", "99DDD0B0"),
        (VICE, 912, "8F380686FBCCDD56", "057", "Contorno branco", "0x72", None),
    ):
        vice = key == VICE
        masks = ["0"] * 4 if key == NAVY else LAYERS
        tints = (
            ["0"] * 4
            if key == NAVY
            else ["70D1D1D1", "35CECECE", "4EBBBBBB", "12AFAFB1"]
        )
        tint = "FF212121" if vice else "0"
        yield Garment(
            name="Vice City" if vice else "Drip Drops Mascot T-Shirt",
            character="Jason",
            category="Camisetas",
            variant=variant,
            item_hash=key,
            texture_hash=texture,
            garment=f"garment_s01_tshirtcrewneck_mr1_012_{suffix}",
            file="decorations_2_3.ttpf" if vice else "decorations_3_3.ttpf",
            entry=index,
            format="BC7_UNORM" if vice else "BC7_UNORM_SRGB",
            width=1024,
            height=1024,
            mips=9,
            material={
                "MaskFlags": flags,
                "MaskTint": tint,
                "MaskTextures": ", ".join([*masks, texture]),
                "MaskTints": ", ".join([*tints, tint, "0", "0"]),
                "ColorTint": "FF41210E" if key == NAVY else "FFDCE3E5",
                "MaskScale": "1.0",
                "Uv": "1",
                "RecordName": record,
                "LayerName": "A2A1EB20",
                "UvTransform": None if vice else TRANSFORM,
            },
        )


def _insert(db, item, source, platform, version, *, seed=False):
    key = item.item_hash
    date = "2026-12-15" if seed else datetime.now(UTC).date().isoformat()
    confidence = "arquivo local" if seed else "não verificado"
    texture = f"texture:{item.texture_hash}"
    owner = f"item:{key}"
    variant = f"variant:{key}"
    material = dict.fromkeys(FIELDS) | item.material
    db.execute(
        "INSERT INTO garments VALUES (?,?,?)",
        (
            key,
            item.texture_hash,
            json.dumps(
                item.model_dump()
                | {
                    "material": material,
                    "source": source,
                    "confidence": confidence,
                    "platform": platform,
                    "version": version,
                },
                ensure_ascii=False,
            ),
        ),
    )

    def link(start, relation, target, notes="", certainty=None):
        level = certainty or confidence
        if target is None:
            level = "desconhecido"
        identity = json.dumps([key, start, relation, target])
        db.execute(
            "INSERT INTO edges VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                hashlib.sha256(identity.encode()).hexdigest()[:24],
                key,
                start,
                relation,
                target,
                source,
                version,
                platform,
                "D"
                if seed and level in (confidence, "múltiplas fontes")
                else "E"
                if seed and level == "inferido"
                else "F",
                level,
                date,
                notes,
            ),
        )

    if item.character:
        link(
            f"character:{item.character}",
            "personagem",
            owner,
            "Associação nominal em investigação." if seed else "",
            "inferido" if seed else None,
        )
    link(owner, "variante", variant, item.variant or "", "inferido" if seed else None)
    if item.garment:
        link(
            variant,
            "peça",
            f"garment:{item.garment}",
            "Nome candidato com JOAAT conferido." if seed else "",
            "inferido" if seed else None,
        )
    link(variant, "modelo", f"model:{material['model']}" if material["model"] else None)
    name = material["hash"] or material["name"]
    mat = f"material:{name}" if name else None
    link(variant, "material", mat)
    if mat:
        link(mat, "textura", texture)
    for field in ("shader", "preset", "GarmentPreset"):
        value = material[field]
        link(mat or variant, field, f"{field}:{value}" if value else None)

    # A relação com a máscara independe de conhecer o shader ou o drawable.
    for ref in [key, *(SHARED if seed and key == VICE else [])]:
        link(
            f"item:{ref}",
            "máscara 5" if seed else "referência",
            texture,
            "MaskTextures[4] em 0x2040000." if seed else "",
        )
    if seed and key != NAVY:
        for i, mask in enumerate(LAYERS, 1):
            link(
                owner,
                f"máscara {i}",
                f"texture:{mask}",
                "peds_loose.ttpf · BC1 256×256",
            )
    if seed and material["RecordName"]:
        link(
            f"record:{material['RecordName']}",
            "referência UV",
            texture,
            "0x1900000 · Uv=1. Sem associação comprovada a um canal glTF.",
        )
    if item.file:
        link(
            texture,
            "arquivo",
            f"file:{item.file}",
            "Tabela ETPF e índice OpenRage." if seed else "",
            "múltiplas fontes" if seed else None,
        )
        if item.entry is not None:
            link(texture, "entrada", f"entry:{item.file}#{item.entry}")
    if item.mips:
        for i in range(item.mips):
            link(texture, "mipmap", f"mip:{item.texture_hash}/{i}")
    for channel in "RGBA":
        link(texture, f"função de {channel}", None)


@contextmanager
def database(*, writing=False):
    base = workspace()
    path = base / "materials.sqlite3"
    require(path.resolve() == path, "Caminho de catálogo inválido.")
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        if writing or not db.execute("PRAGMA user_version").fetchone()[0]:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("PRAGMA user_version").fetchone()[0]:
                db.execute(
                    "CREATE TABLE garments(id TEXT PRIMARY KEY, texture TEXT, data TEXT)"
                )
                db.execute("""CREATE TABLE edges(id TEXT PRIMARY KEY,
                    owner TEXT REFERENCES garments, "from" TEXT, type TEXT, "to" TEXT,
                    source TEXT, version TEXT, platform TEXT, evidence TEXT, confidence TEXT,
                    date TEXT, notes TEXT)""")
                db.execute('CREATE INDEX by_texture ON edges("to",owner)')
                db.execute("CREATE INDEX by_owner ON edges(owner)")
                db.execute(
                    "CREATE TABLE notes(owner TEXT REFERENCES garments, kind TEXT, text TEXT, date TEXT)"
                )
                db.execute("CREATE INDEX by_garment ON notes(owner)")
                for item in reference():
                    _insert(
                        db,
                        item,
                        "data.rpf · PSO 0x2040000 + 0x1900000 · ETPF",
                        "PS5",
                        "01.002.002 (perfil informado)",
                        seed=True,
                    )
                db.execute("PRAGMA user_version=1")
        require(
            db.execute("PRAGMA user_version").fetchone()[0] == 1,
            "Versão de catálogo desconhecida.",
        )
        yield db


def _refs(db, texture):
    return [
        r[0].split(":", 1)[1]
        for r in db.execute(
            """SELECT DISTINCT "from" FROM edges WHERE "to"=? AND "from" LIKE 'item:%' ORDER BY 1""",
            ("texture:" + texture,),
        )
    ]


def _items(db, q="", texture=None):
    items = []
    sql = "SELECT id,texture,data FROM garments"
    params = ()
    if texture:
        sql += ' WHERE id IN (SELECT owner FROM edges WHERE "to"=?)'
        params = ("texture:" + texture,)
    from scripts.copy_assets import LOG, ROOT

    local = Path(config().source) == ROOT
    for key, h, data in db.execute(sql + " ORDER BY rowid", params):
        if q and q.casefold() not in data.casefold():
            continue
        item = json.loads(data)
        if key in MEASURED:
            count, mean = MEASURED[key]
            item["material"].update(
                {
                    "Pixels com alfa > 0": count,
                    "Média RGBA visível": mean,
                    "Usos das máscaras 1–4 no PSO": "233 / 86 / 107 / 91"
                    if key != NAVY
                    else "Sem texturas",
                }
            )
        thumb = None
        if local and key in (WHITE, NAVY, VICE):
            group, index = (2 if key == VICE else 3), item["entry"]
            if (
                LOG / "candidates" / f"decorations_{group}_3" / f"{index}.jpg"
            ).is_file():
                thumb = f"/api/rage/candidates/{group}/{index}"
        notes = db.execute(
            "SELECT kind,text,date FROM notes WHERE owner=? ORDER BY rowid DESC", (key,)
        )
        items.append(
            item
            | {
                "references": _refs(db, h),
                "thumbnail": thumb,
                "notes": [dict(n) for n in notes],
            }
        )
    return items


@router.get("")
def catalog(q: Annotated[str, Query(max_length=200)] = ""):
    with database() as db:
        return {"items": _items(db, q.strip())}


@router.get("/graph")
def graph(texture: TextureHash):
    with database() as db:
        edges = db.execute(
            """SELECT * FROM edges WHERE owner IN (SELECT owner FROM edges WHERE "to"=?)
               ORDER BY rowid""",
            ("texture:" + texture,),
        )
        return {
            "items": _items(db, texture=texture),
            "references": _refs(db, texture),
            "edges": [dict(r) for r in edges],
        }


@router.post("/notes")
def note(data: Note):
    with database(writing=True) as db:
        require(
            db.execute(
                "SELECT 1 FROM garments WHERE id=?", (data.item_hash,)
            ).fetchone(),
            "Peça desconhecida.",
        )
        require(
            db.execute(
                "SELECT count(*) FROM notes WHERE owner=?", (data.item_hash,)
            ).fetchone()[0]
            < 50,
            "Limite de 50 registros por peça.",
        )
        db.execute(
            "INSERT INTO notes VALUES (?,?,?,?)",
            (data.item_hash, data.kind, data.text, datetime.now(UTC).isoformat()),
        )
        return {"items": _items(db)}


@router.post("/import")
def import_catalog(data: Catalog):
    space(workspace(), 4 * 1024**2)
    with database(writing=True) as db:
        require(
            db.execute("SELECT count(*) FROM garments").fetchone()[0] + len(data.items)
            <= 500,
            "Limite local de 500 peças.",
        )
        try:
            for item in data.items:
                _insert(db, item, data.source, data.platform, data.version)
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "Catálogo rejeitado. Item repetido.") from exc
        return {"items": _items(db)}
