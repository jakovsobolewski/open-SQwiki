-- offers.sqlite: where you can get each vehicle, and for how much.
-- Built from data/stores.csv and data/offers/**/*.csv by scripts/build.py.
-- model_id and variant_id point into models.sqlite (ATTACH it to join).

CREATE TABLE stores (
  id      TEXT PRIMARY KEY,           -- tallinn-bike-shop
  name    TEXT NOT NULL,
  country TEXT NOT NULL,              -- ISO code: EE, LV, NL, ...
  city    TEXT,
  address TEXT,
  website TEXT
);

CREATE TABLE offers (
  store_id   TEXT NOT NULL REFERENCES stores(id),
  model_id   TEXT NOT NULL,           -- models.sqlite: models.id
  variant_id TEXT,                    -- models.sqlite: variants.id, when the store sells one variant
  price      REAL NOT NULL,
  currency   TEXT NOT NULL,           -- EUR
  condition  TEXT NOT NULL,           -- new | used
  url        TEXT NOT NULL,           -- the offer on the store's site
  seen_at    TEXT NOT NULL            -- YYYY-MM-DD the price was last checked
);

CREATE INDEX offers_model ON offers(model_id);
