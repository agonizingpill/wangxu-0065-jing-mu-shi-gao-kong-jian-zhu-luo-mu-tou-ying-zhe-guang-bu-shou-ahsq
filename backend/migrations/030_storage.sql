CREATE TABLE collection_cases (
    code text PRIMARY KEY, cabinet text NOT NULL UNIQUE REFERENCES cabinets(code),
    opened_by text NOT NULL, stage text NOT NULL DEFAULT 'prepared' CHECK(stage IN('prepared','sealed'))
);
CREATE TABLE collection_lines (
    collection text NOT NULL REFERENCES collection_cases(code), roll text NOT NULL UNIQUE REFERENCES shade_rolls(code),
    profile bigint NOT NULL REFERENCES wrap_profiles(id), PRIMARY KEY(collection,roll)
);
CREATE TABLE cabinet_seals (
    collection text PRIMARY KEY REFERENCES collection_cases(code), seal text NOT NULL UNIQUE,
    pad_mark text NOT NULL, actual_checker text NOT NULL, signed_at timestamptz NOT NULL DEFAULT now()
);
