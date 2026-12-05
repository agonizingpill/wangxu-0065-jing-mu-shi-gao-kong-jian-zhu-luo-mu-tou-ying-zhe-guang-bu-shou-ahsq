"""Reading-based reconstruction of mixed residual roll labels."""

from domain import recognition


def field(code, diameter, width, material="woven", tag=None):
    return {
        "code": code, "material": material, "new_diameter_mm": diameter,
        "new_width_mm": width, "residual_tag": tag,
    }


def roll(code, label, length, material="woven", diameter=None, width=None):
    return {
        "code": code, "label": label, "material": material, "length_m": length,
        "old_diameter_mm": diameter, "old_width_mm": width,
    }


def old_of(rolls):
    return {
        item["code"]: {"diameter_mm": item["old_diameter_mm"], "width_mm": item["old_width_mm"]}
        for item in rolls
        if item["old_diameter_mm"] is not None
    }


def summarize(fields, rolls, schemes):
    return recognition._summarize(fields, rolls, schemes)


def test_distinct_readings_single_scheme():
    rolls = [roll("R1", "T1", 40, diameter=300, width=1200),
             roll("R2", "T2", 20, diameter=600, width=2200)]
    fields = [field("F2", 605, 2205, tag="T2"), field("F1", 305, 1205, tag="T1")]
    schemes, reason = recognition.enumerate_schemes(fields, rolls, old_of(rolls))
    assert reason is None
    assert len(schemes) == 1
    summary = summarize(fields, rolls, schemes)
    assert summary["recognized_rolls"] == ["R1", "R2"]
    assert summary["recognized_m"] == 60


def test_ambiguous_pair_is_withheld():
    rolls = [roll("R1", "T1", 40, diameter=300, width=1200),
             roll("R2", "T2", 20, diameter=320, width=1210)]
    fields = [field("F1", 310, 1205, tag="T1"), field("F2", 312, 1207, tag="T2")]
    schemes, reason = recognition.enumerate_schemes(fields, rolls, old_of(rolls))
    assert reason is None and len(schemes) == 2
    summary = summarize(fields, rolls, schemes)
    assert summary["recognized_rolls"] == []
    assert summary["possible"]["F1"] == ["R1", "R2"]


def test_material_blocks_pairing():
    rolls = [roll("R1", "T1", 40, material="laminated", diameter=300, width=1200)]
    fields = [field("F1", 300, 1200, material="woven")]
    schemes, reason = recognition.enumerate_schemes(fields, rolls, old_of(rolls))
    assert schemes == [] and reason == "unmatched"


def test_count_mismatch_hangs():
    rolls = [roll("R1", "T1", 40), roll("R2", "T2", 20)]
    fields = [field("F1", 300, 1200)]
    schemes, reason = recognition.enumerate_schemes(fields, rolls, {})
    assert schemes == [] and reason == "unmatched"


def test_pin_forces_attribution():
    rolls = [roll("R1", "T1", 40, diameter=300, width=1200),
             roll("R2", "T2", 20, diameter=320, width=1210)]
    fields = [field("F1", 310, 1205, tag="T1"), field("F2", 312, 1207, tag="T2")]
    schemes, reason = recognition.enumerate_schemes(
        fields, rolls, old_of(rolls), {"F1": "R2"},
    )
    assert reason is None and len(schemes) == 1
    summary = summarize(fields, rolls, schemes)
    assert summary["recognized_rolls"] == ["R1", "R2"]
    assert summary["recognized_m"] == 60


def test_inconsistent_pins_conflict():
    rolls = [roll("R1", "T1", 40, diameter=300, width=1200),
             roll("R2", "T2", 20, diameter=600, width=2200)]
    fields = [field("F1", 310, 1205), field("F2", 605, 2205)]
    schemes, reason = recognition.enumerate_schemes(fields, rolls, old_of(rolls), {"F1": "R1", "F2": "R1"})
    assert schemes == [] and reason == "conflict"


def test_reading_outside_tolerance_is_impossible():
    rolls = [roll("R1", "T1", 40, diameter=600, width=2200)]
    fields = [field("F1", 300, 1200)]
    schemes, reason = recognition.enumerate_schemes(fields, rolls, old_of(rolls))
    assert schemes == [] and reason == "unmatched"


def _candidate(code, minimum, average):
    return {"field_roll": code, "min_recognized_rolls": minimum, "average_recognized_m": average}


def test_dominating_candidate_replaces():
    ranked = recognition.choose([
        _candidate("F-A", 2, 65.0),
        _candidate("F-B", 2, 65.0),   # tie on both, stable by code
        _candidate("F-C", 2, 70.0),   # no worse and better metres -> wins
        _candidate("F-D", 1, 90.0),   # worse guarantee, ignored despite metres
    ])
    assert ranked[0]["field_roll"] == "F-C"


def test_worse_on_metres_never_replaces():
    ranked = recognition.choose([
        _candidate("F-A", 2, 90.0),
        _candidate("F-B", 2, 80.0),
    ])
    assert ranked[0]["field_roll"] == "F-A"


def test_better_guarantee_beats_metres():
    ranked = recognition.choose([
        _candidate("F-A", 2, 10.0),
        _candidate("F-B", 3, 9.0),
    ])
    assert ranked[0]["field_roll"] == "F-B"


def test_scheme_probabilities_sum_to_one():
    rolls = [roll("R1", "T1", 40, diameter=300, width=1200),
             roll("R2", "T2", 20, diameter=320, width=1210)]
    fields = [field("F1", 310, 1205, tag="T1"), field("F2", 312, 1207, tag="T2")]
    schemes, _ = recognition.enumerate_schemes(fields, rolls, old_of(rolls))
    total = sum(weight for _, weight in schemes)
    shares = [weight / total for _, weight in schemes]
    assert abs(sum(shares) - 1.0) < 1e-9
    # the matching residual tag is the more likely explanation
    assert max(shares) > 0.5


def test_recognized_metres_count_each_roll_once():
    rolls = [roll("R1", "T1", 40, diameter=300, width=1200),
             roll("R2", "T2", 20, diameter=600, width=2200)]
    fields = [field("F1", 305, 1205, tag="T1"), field("F2", 605, 2205, tag="T2")]
    schemes, _ = recognition.enumerate_schemes(fields, rolls, old_of(rolls))
    summary = summarize(fields, rolls, schemes)
    assert summary["recognized_m"] == 60
    assert summary["recognized_rolls"] == ["R1", "R2"]
