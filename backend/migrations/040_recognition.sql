-- Mixed residual labels: reconstruct which original roll each field object is.
ALTER TABLE shade_rolls ADD COLUMN old_diameter_mm int CHECK(old_diameter_mm BETWEEN 40 AND 1500);
ALTER TABLE shade_rolls ADD COLUMN old_width_mm int CHECK(old_width_mm BETWEEN 100 AND 5000);

-- One physical object recovered from a venue.  The residual tag is evidence,
-- not identity: outer tags got mixed between rolls, so it may name the wrong
-- original roll.
CREATE TABLE field_rolls (
    code text PRIMARY KEY,
    strike text NOT NULL REFERENCES strike_calls(code),
    material text NOT NULL CHECK(material IN('woven','laminated')),
    new_diameter_mm int NOT NULL CHECK(new_diameter_mm BETWEEN 40 AND 1500),
    new_width_mm int NOT NULL CHECK(new_width_mm BETWEEN 100 AND 5000),
    residual_tag text,
    measured_by text NOT NULL,
    measured_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX field_rolls_strike ON field_rolls(strike);

-- A late inner tag is filed at the venue the read roll was collected from.
CREATE TABLE inner_tag_receipts (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    receipt text NOT NULL UNIQUE,
    strike text NOT NULL REFERENCES strike_calls(code),
    field_roll text NOT NULL REFERENCES field_rolls(code),
    original_roll text NOT NULL REFERENCES shade_rolls(code),
    original_tag text NOT NULL,
    recorded_by text NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(strike,field_roll),
    UNIQUE(strike,original_roll)
);

-- Agreed-only ledger.  A row is booked only when every feasible pairing gives
-- that field object the same original roll; otherwise it stays pending.
CREATE TABLE recognition_bookings (
    strike text NOT NULL REFERENCES strike_calls(code),
    field_roll text NOT NULL REFERENCES field_rolls(code),
    original_roll text REFERENCES shade_rolls(code),
    status text NOT NULL CHECK(status IN('booked','pending')),
    basis text NOT NULL CHECK(basis IN('pinned','certain','ambiguous','unmatched','no_scheme','conflict','too_many')),
    scheme_count int NOT NULL DEFAULT 0,
    possible_rolls text[] NOT NULL DEFAULT '{}',
    recovered_m real NOT NULL DEFAULT 0,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(strike,field_roll)
);
