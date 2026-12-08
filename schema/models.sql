-- models.sqlite: what each vehicle is.
-- Built from types.json and data/models/**/*.json by scripts/build.py.

CREATE TABLE types (
  id              TEXT PRIMARY KEY,   -- ebike, kick-scooter, ...
  label           TEXT NOT NULL,
  always_electric INTEGER NOT NULL    -- 1 when every model of this type has a motor
);

CREATE TABLE fields (
  key   TEXT PRIMARY KEY,             -- weightKg, batteryWh, ...
  label TEXT NOT NULL,
  kind  TEXT NOT NULL,                -- number | choice | bool
  unit  TEXT
);

CREATE TABLE brands (
  id   TEXT PRIMARY KEY,              -- cube
  name TEXT NOT NULL                  -- Cube
);

CREATE TABLE models (
  id          TEXT PRIMARY KEY,       -- cube-kathmandu-hybrid-one-800-2026 (the file name)
  brand_id    TEXT NOT NULL REFERENCES brands(id),
  name        TEXT NOT NULL,
  year        INTEGER,
  type        TEXT NOT NULL REFERENCES types(id),
  powertrain  TEXT NOT NULL,          -- electric | manual
  rrp_eur     REAL,                   -- maker's recommended price
  url         TEXT,                   -- maker's page
  description TEXT
);

CREATE TABLE variants (
  model_id   TEXT NOT NULL REFERENCES models(id),
  id         TEXT NOT NULL,           -- grey-m
  colour     TEXT,
  frame_size TEXT,
  weight_kg  REAL,                    -- only when it differs from the model
  PRIMARY KEY (model_id, id)
);

CREATE TABLE specs (
  model_id   TEXT NOT NULL REFERENCES models(id),
  key        TEXT NOT NULL REFERENCES fields(key),
  value      TEXT NOT NULL,           -- numbers as text, cast when you query: CAST(value AS REAL)
  source_url TEXT NOT NULL,           -- where this number comes from
  PRIMARY KEY (model_id, key)
);

-- One row per model with its main specs as columns, for quick queries.
CREATE VIEW model_overview AS
SELECT m.id, b.name AS brand, m.name AS model, m.year, m.type, m.powertrain, m.rrp_eur,
  (SELECT CAST(value AS REAL) FROM specs WHERE model_id = m.id AND key = 'weightKg')    AS weight_kg,
  (SELECT CAST(value AS REAL) FROM specs WHERE model_id = m.id AND key = 'batteryWh')   AS battery_wh,
  (SELECT CAST(value AS REAL) FROM specs WHERE model_id = m.id AND key = 'rangeKm')     AS range_km,
  (SELECT CAST(value AS REAL) FROM specs WHERE model_id = m.id AND key = 'topSpeedKmh') AS top_speed_kmh,
  (SELECT CAST(value AS REAL) FROM specs WHERE model_id = m.id AND key = 'motorW')      AS motor_w
FROM models m JOIN brands b ON b.id = m.brand_id;
