#!/usr/bin/env python3
"""Check every data file and build dist/models.sqlite and dist/offers.sqlite.

    python3 scripts/build.py

No dependencies: Python 3.9+ standard library only. Exits with 1 and lists
every problem when a file breaks a rule, so CI fails the pull request.
Files whose name starts with "_" are examples and are skipped.
"""

import csv
import json
import re
import sqlite3
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DIST = ROOT / "dist"
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
URL = re.compile(r"^https?://\S+$")

errors: list[str] = []


def err(where: Path, msg: str) -> None:
    errors.append(f"{where.relative_to(ROOT)}: {msg}")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def files(folder: Path, pattern: str) -> list[Path]:
    return sorted(p for p in folder.glob(pattern) if not p.name.startswith("_"))


# ── Templates ────────────────────────────────────────────────────────────────

templates = json.loads((ROOT / "types.json").read_text())
TYPES = {t["id"]: t for t in templates["types"]}
FIELDS = {f["key"]: f for f in templates["fields"]}


def allowed_specs(type_id: str, electric: bool) -> list[str]:
    t = TYPES[type_id]
    return templates["common"] + (templates["electric"] if electric else []) + t["specs"]


def check_value(where: Path, type_id: str, key: str, value) -> str | None:
    """The value as text for the database, or None after reporting why it is wrong."""
    f = FIELDS[key]
    if f["kind"] == "bool":
        if not isinstance(value, bool):
            return err(where, f"{key} must be true or false")
        return "true" if value else "false"
    if f["kind"] == "choice":
        options = TYPES[type_id]["subTypes"] if key == "subType" else f.get("options", [])
        if value not in options:
            return err(where, f"{key} must be one of {', '.join(options)} (got {value!r})")
        return value
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return err(where, f"{key} must be a number in {f.get('unit', '')}".rstrip())
    if f.get("integer") and value != int(value):
        return err(where, f"{key} must be a whole number")
    if ("min" in f and value < f["min"]) or ("max" in f and value > f["max"]):
        return err(where, f"{key} = {value} is outside {f.get('min')}..{f.get('max')} {f.get('unit', '')}".rstrip())
    return str(value)


# ── Models ───────────────────────────────────────────────────────────────────

brands: dict[str, str] = {}
models: list[dict] = []
variants: list[tuple] = []
specs: list[tuple] = []
model_ids: set[str] = set()
variant_ids: set[tuple] = set()

for path in files(DATA / "models", "*/*.json"):
    try:
        m = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        err(path, f"not valid JSON: {e}")
        continue
    model_id, brand_id = path.stem, path.parent.name
    for need in ("brand", "name", "type"):
        if not m.get(need):
            err(path, f"{need} is required")
    if not m.get("brand") or not m.get("name") or m.get("type") not in TYPES:
        if m.get("type") and m["type"] not in TYPES:
            err(path, f"type must be one of {', '.join(TYPES)}")
        continue
    if not SLUG.match(model_id):
        err(path, "file name must be lowercase words joined by '-'")
    if slug(m["brand"]) != brand_id:
        err(path, f"folder must be data/models/{slug(m['brand'])}/ for brand {m['brand']!r}")
    if brand_id in brands and brands[brand_id] != m["brand"]:
        err(path, f"brand is spelled {brands[brand_id]!r} elsewhere")
    brands.setdefault(brand_id, m["brand"])

    t = TYPES[m["type"]]
    powertrain = m.get("powertrain", "electric" if t["alwaysElectric"] else None)
    if powertrain not in ("electric", "manual"):
        err(path, "powertrain must be electric or manual")
        continue
    if t["alwaysElectric"] and powertrain != "electric":
        err(path, f"a {t['label']} is always electric")
    for key in ("url", "source"):
        if m.get(key) and not URL.match(m[key]):
            err(path, f"{key} must be a link (https://...)")

    allowed = allowed_specs(m["type"], powertrain == "electric")
    for key, raw in (m.get("specs") or {}).items():
        if key not in FIELDS:
            err(path, f"unknown spec {key!r}")
            continue
        if key not in allowed:
            err(path, f"{key} is not a spec of type {m['type']} (see types.json)")
            continue
        value, source = (raw.get("value"), raw.get("source")) if isinstance(raw, dict) else (raw, m.get("source"))
        text = check_value(path, m["type"], key, value)
        if not source or not URL.match(source):
            err(path, f"{key} needs a source link (set \"source\" on the model, or give this spec its own)")
        elif text is not None:
            specs.append((model_id, key, text, source))

    for v in m.get("variants") or []:
        if not v.get("id") or not SLUG.match(v["id"]):
            err(path, "every variant needs an id like 'grey-m'")
            continue
        variants.append((model_id, v["id"], v.get("colour"), v.get("frame_size"), v.get("weight_kg")))
        variant_ids.add((model_id, v["id"]))

    if model_id in model_ids:
        err(path, f"model {model_id} exists twice")
    model_ids.add(model_id)
    models.append(dict(id=model_id, brand_id=brand_id, name=m["name"], year=m.get("year"), type=m["type"],
                       powertrain=powertrain, rrp_eur=m.get("rrp_eur"), url=m.get("url"), description=m.get("description")))

# ── Stores and offers ────────────────────────────────────────────────────────

stores: list[tuple] = []
store_ids: set[str] = set()
stores_csv = DATA / "stores.csv"
with stores_csv.open(newline="") as fh:
    for n, row in enumerate(csv.DictReader(fh), start=2):
        where = f"line {n}"
        if not SLUG.match(row.get("id") or ""):
            err(stores_csv, f"{where}: id must be lowercase words joined by '-'")
        elif row["id"] in store_ids:
            err(stores_csv, f"{where}: store {row['id']} exists twice")
        if not row.get("name") or not re.match(r"^[A-Z]{2}$", row.get("country") or ""):
            err(stores_csv, f"{where}: name and a 2-letter country code (EE, NL, ...) are required")
        store_ids.add(row.get("id"))
        stores.append((row.get("id"), row.get("name"), row.get("country"), row.get("city") or None,
                       row.get("address") or None, row.get("website") or None))

offers: list[tuple] = []
for path in files(DATA / "offers", "**/*.csv"):
    with path.open(newline="") as fh:
        for n, row in enumerate(csv.DictReader(fh), start=2):
            where = f"line {n}"
            if row.get("store_id") not in store_ids:
                err(path, f"{where}: store {row.get('store_id')!r} is not in data/stores.csv")
            if row.get("model_id") not in model_ids:
                err(path, f"{where}: model {row.get('model_id')!r} is not in data/models/")
            if row.get("variant_id") and (row.get("model_id"), row["variant_id"]) not in variant_ids:
                err(path, f"{where}: variant {row['variant_id']!r} is not a variant of {row.get('model_id')}")
            try:
                price = float(row.get("price") or "")
            except ValueError:
                price = 0
            if price <= 0:
                err(path, f"{where}: price must be a number above 0")
            if row.get("condition") not in ("new", "used"):
                err(path, f"{where}: condition must be new or used")
            if not re.match(r"^[A-Z]{3}$", row.get("currency") or ""):
                err(path, f"{where}: currency must be a 3-letter code (EUR)")
            if not URL.match(row.get("url") or ""):
                err(path, f"{where}: url must be a link to the offer")
            try:
                date.fromisoformat(row.get("seen_at") or "")
            except ValueError:
                err(path, f"{where}: seen_at must be a date like 2026-12-08")
            offers.append((row.get("store_id"), row.get("model_id"), row.get("variant_id") or None, price,
                           row.get("currency"), row.get("condition"), row.get("url"), row.get("seen_at")))

# ── Write ────────────────────────────────────────────────────────────────────

if errors:
    print(f"{len(errors)} problem(s):", *errors, sep="\n  ", file=sys.stderr)
    sys.exit(1)

DIST.mkdir(exist_ok=True)


def fresh(name: str, schema: str) -> sqlite3.Connection:
    target = DIST / name
    target.unlink(missing_ok=True)
    db = sqlite3.connect(target)
    db.executescript((ROOT / "schema" / schema).read_text())
    return db


db = fresh("models.sqlite", "models.sql")
db.executemany("INSERT INTO types VALUES (?,?,?)", [(t["id"], t["label"], int(t["alwaysElectric"])) for t in TYPES.values()])
db.executemany("INSERT INTO fields VALUES (?,?,?,?)", [(f["key"], f["label"], f["kind"], f.get("unit")) for f in FIELDS.values()])
db.executemany("INSERT INTO brands VALUES (?,?)", sorted(brands.items()))
db.executemany("INSERT INTO models VALUES (:id,:brand_id,:name,:year,:type,:powertrain,:rrp_eur,:url,:description)", models)
db.executemany("INSERT INTO variants VALUES (?,?,?,?,?)", variants)
db.executemany("INSERT INTO specs VALUES (?,?,?,?)", specs)
db.commit()
db.close()

db = fresh("offers.sqlite", "offers.sql")
db.executemany("INSERT INTO stores VALUES (?,?,?,?,?,?)", stores)
db.executemany("INSERT INTO offers VALUES (?,?,?,?,?,?,?,?)", offers)
db.commit()
db.close()

print(f"OK: {len(brands)} brands, {len(models)} models, {len(specs)} specs, "
      f"{len(stores)} stores, {len(offers)} offers -> dist/models.sqlite, dist/offers.sqlite")
