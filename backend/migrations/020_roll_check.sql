CREATE TABLE wrap_checks (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    roll text NOT NULL REFERENCES shade_rolls(code), previous_label text NOT NULL,
    moisture real NOT NULL CHECK(moisture BETWEEN 0 AND 60), diameter_mm int NOT NULL CHECK(diameter_mm BETWEEN 40 AND 1500),
    width_mm int NOT NULL CHECK(width_mm BETWEEN 100 AND 5000), weight_kg real NOT NULL CHECK(weight_kg>0),
    proof text NOT NULL UNIQUE, counted_by text NOT NULL
);
CREATE TABLE archived_wraps (
    code text PRIMARY KEY, material text NOT NULL CHECK(material IN('woven','laminated')),
    moisture real NOT NULL, diameter_mm int NOT NULL, width_mm int NOT NULL
);
CREATE TABLE wrap_profiles (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    checked bigint NOT NULL REFERENCES wrap_checks(id), stats jsonb NOT NULL, archive_hash char(64) NOT NULL
);
