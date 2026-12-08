# open-SQwiki

**The open database of bikes, e-bikes, scooters and every light means of transport: specs, prices and where to buy. In SQLite, community-built, every number sourced.**

Specs for light vehicles are scattered across maker sites, PDFs and shop pages, in different units and with different names. Open SQwiki puts them in one place, in one format, with a link to where every number comes from. Anyone can use it, and anyone can add to it.

It is the open core of [SQwiki.com](https://sqwiki.com), the marketplace and wiki for light means of transport (LMT).

## Two databases

| | What it answers | Tables |
|---|---|---|
| **`models.sqlite`** | What is this vehicle? | `types`, `fields`, `brands`, `models`, `variants`, `specs`, view `model_overview` |
| **`offers.sqlite`** | Where can I get it, for how much? | `stores`, `offers` |

Types covered: bike, e-bike, cargo bike, kick scooter, moped, skateboard, electric unicycle, mobility scooter and wheelchair.

## Use it

Download both files from the [latest release](../../releases/latest), or build them yourself:

```bash
python3 scripts/build.py      # Python 3.9+, no dependencies
sqlite3 dist/models.sqlite
```

Every e-bike under 25 kg with at least 80 km of range:

```sql
SELECT brand, model, weight_kg, range_km
FROM model_overview
WHERE type = 'ebike' AND weight_kg < 25 AND range_km >= 80
ORDER BY weight_kg;
```

The cheapest new offer for each model, joining the two databases:

```sql
ATTACH 'dist/offers.sqlite' AS o;
SELECT m.brand, m.model, MIN(f.price) AS from_price, f.currency
FROM model_overview m JOIN o.offers f ON f.model_id = m.id
WHERE f.condition = 'new'
GROUP BY m.id;
```

## Add to it

Adding a model is one JSON file; adding a store's offers is a few CSV lines. See [CONTRIBUTING.md](CONTRIBUTING.md). Every pull request is checked automatically: wrong units, impossible values, missing sources and unknown models fail the check.

```
types.json                       spec templates: which specs each type has, units, allowed values
data/models/<brand>/<model>.json one file per model, with sources
data/stores.csv                  one line per store
data/offers/<country>/<store>.csv one line per offer
schema/                          the SQLite tables
scripts/build.py                 checks everything and builds dist/*.sqlite
```

## License

- **Data** (`data/`, `types.json`): [CC BY-SA 4.0](DATA-LICENSE.md). Use it anywhere: credit "Open SQwiki (sqwiki.com)" and share your improvements under the same license.
- **Code** (`scripts/`, `schema/`, `.github/`): [MIT](LICENSE).
