# Contributing

Thanks for helping. The rule that matters most: **every number has a source**, meaning a link to the maker's page, a spec sheet, or a test.

## Add a model

1. Copy [`data/models/example-bikes/_example-bikes-city-500-2026.json`](data/models/example-bikes/_example-bikes-city-500-2026.json).
2. Put it in `data/models/<brand>/<brand>-<model>-<year>.json`, all lowercase, words joined by `-`, for example `data/models/cube/cube-kathmandu-hybrid-one-800-2026.json`.
3. Fill in what you know and leave out what you don't:
   - `brand`, `name` and `type` are required. `type` is one of: `bike`, `ebike`, `cargo`, `kick-scooter`, `moped`, `skateboard`, `unicycle`, `mobility`, `wheelchair`.
   - `powertrain` is `electric` or `manual`.
   - `source` is the link your specs come from. If one spec comes from somewhere else, write it as `{ "value": 90, "source": "https://..." }`.
   - `specs` may use only the specs [`types.json`](types.json) lists for that type, in its units: kg, W, Wh, km, km/h, cm, inches for wheels.
   - `variants` are colours and frame sizes. Add `weight_kg` only when it differs.
4. A new model year is a new file.

## Add a store and its offers

1. Add one line to [`data/stores.csv`](data/stores.csv): `id,name,country,city,address,website`. `country` is the 2-letter code (EE, LV, NL, ...).
2. Add the offers in `data/offers/<country>/<store-id>.csv`, with the same columns as [`_example.csv`](data/offers/ee/_example.csv):
   `store_id,model_id,variant_id,price,currency,condition,url,seen_at`
   - `model_id` is a model's file name without `.json`. The model must exist first.
   - `condition` is `new` or `used`. `seen_at` is the day you checked the price (`2026-12-08`).

Stores adding their own offers are very welcome.

## Check before you open the pull request

```bash
python3 scripts/build.py
```

It lists every problem with the file and line. If it prints `OK`, the pull request check will pass too.

## Don't

- Copy descriptions or photos from other sites. Write your own words, and link instead of copying.
- Guess. A missing spec is better than a wrong one.
