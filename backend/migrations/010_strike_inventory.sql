CREATE TABLE strike_calls (
    code text PRIMARY KEY, venue text NOT NULL, pad_mark text NOT NULL
);
CREATE TABLE shade_rolls (
    code text PRIMARY KEY, strike text NOT NULL REFERENCES strike_calls(code), label text NOT NULL UNIQUE,
    material text NOT NULL CHECK(material IN('woven','laminated')),
    length_m real NOT NULL CHECK(length_m>0), state text NOT NULL DEFAULT 'collected'
      CHECK(state IN('collected','reserved','packed'))
);
CREATE TABLE cabinets (
    code text PRIMARY KEY, strike text NOT NULL REFERENCES strike_calls(code),
    available_kg real NOT NULL CHECK(available_kg>0), gross_max int NOT NULL CHECK(gross_max>0)
);
