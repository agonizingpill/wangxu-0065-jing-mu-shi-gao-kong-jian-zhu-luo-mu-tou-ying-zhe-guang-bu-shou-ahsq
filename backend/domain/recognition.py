"""Reconstruct mixed residual roll labels against the origin strike register.

A field roll is a physical object recovered from a venue.  Its outer residual
tag may name another roll because tags got swapped, so the tag is evidence only.
New diameter/width readings are compared with the original roll's old readings;
every one-to-one pairing that fits inside reading tolerances and matches material
is a feasible assignment.  A late inner tag is a hard fact: it pins one field
object to one original roll.

Attribution is booked only when every feasible pairing agrees on it.  Anything
else is pending.  Repeating a receipt is a no-op; a contradicting receipt is
refused.
"""
from __future__ import annotations

from math import exp

from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field

from core.errors import DomainError
from domain import strike_book

MAX_MATCHED_ROLLS = 9
DIAMETER_TOL_MM = 25.0
DIAMETER_TOL_REL = 0.04
WIDTH_TOL_MM = 40.0
WIDTH_TOL_REL = 0.04
TAG_MATCH_FACTOR = 2.0
TAG_MISMATCH_FACTOR = 0.75
MISSING_OLD_FACTOR = 0.6


class FieldRoll(BaseModel):
    code: str = Field(pattern=strike_book.Code)
    material: strike_book.Material
    new_diameter_mm: int = Field(ge=40, le=1500)
    new_width_mm: int = Field(ge=100, le=5000)
    residual_tag: str | None = Field(default=None, pattern=strike_book.Code)


class ResidualTag(BaseModel):
    residual_tag: str | None = Field(default=None, pattern=strike_book.Code)


class OldReadings(BaseModel):
    diameter_mm: int = Field(ge=40, le=1500)
    width_mm: int = Field(ge=100, le=5000)


class InnerTag(BaseModel):
    receipt: str = Field(pattern=strike_book.Code)
    field_roll: str = Field(pattern=strike_book.Code)
    read_tag: str = Field(pattern=strike_book.Code)


def _strike(conn, strike):
    row = conn.execute("SELECT * FROM strike_calls WHERE code=%s", (strike,)).fetchone()
    if row is None:
        raise DomainError(404, "Strike call missing")
    return row


def _field(conn, strike, code):
    row = conn.execute(
        "SELECT * FROM field_rolls WHERE code=%s AND strike=%s", (code, strike)
    ).fetchone()
    if row is None:
        raise DomainError(404, "Field roll missing")
    return row


def _tag_strike_roll(conn, strike, tag):
    row = conn.execute(
        "SELECT * FROM shade_rolls WHERE label=%s AND strike=%s", (tag, strike)
    ).fetchone()
    if row is None:
        raise DomainError(409, "Residual tag does not belong to this strike call")
    return row


def add_field(conn, strike, body, actor):
    _strike(conn, strike)
    if body.residual_tag is not None:
        _tag_strike_roll(conn, strike, body.residual_tag)
    try:
        row = conn.execute(
            "INSERT INTO field_rolls(code,strike,material,new_diameter_mm,new_width_mm,residual_tag,measured_by) "
            "VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING *",
            (body.code, strike, body.material, body.new_diameter_mm, body.new_width_mm,
             body.residual_tag, actor),
        ).fetchone()
    except UniqueViolation:
        raise DomainError(409, "Field roll already registered") from None
    _settle(conn, strike)
    return row


def set_residual_tag(conn, strike, code, body):
    item = _field(conn, strike, code)
    if body.residual_tag is not None:
        _tag_strike_roll(conn, strike, body.residual_tag)
    row = conn.execute(
        "UPDATE field_rolls SET residual_tag=%s WHERE code=%s RETURNING *",
        (body.residual_tag, item["code"]),
    ).fetchone()
    _settle(conn, strike)
    return row


def set_old_readings(conn, code, body):
    item = strike_book.roll(conn, code)
    row = conn.execute(
        "UPDATE shade_rolls SET old_diameter_mm=%s,old_width_mm=%s WHERE code=%s RETURNING *",
        (body.diameter_mm, body.width_mm, code),
    ).fetchone()
    if conn.execute("SELECT 1 FROM field_rolls WHERE strike=%s LIMIT 1", (item["strike"],)).fetchone():
        _settle(conn, item["strike"])
    return row


def _pair(field, old, roll):
    """Reading weight for one (field object, original roll) pair, or None."""
    if field["material"] != roll["material"]:
        return None
    if old is None:
        weight = MISSING_OLD_FACTOR
    else:
        diameter_tol = max(DIAMETER_TOL_MM, old["diameter_mm"] * DIAMETER_TOL_REL)
        width_tol = max(WIDTH_TOL_MM, old["width_mm"] * WIDTH_TOL_REL)
        dd = (field["new_diameter_mm"] - old["diameter_mm"]) / diameter_tol
        dw = (field["new_width_mm"] - old["width_mm"]) / width_tol
        if abs(dd) > 1.0 or abs(dw) > 1.0:
            return None
        weight = exp(-0.5 * (dd * dd + dw * dw))
    tag = field["residual_tag"]
    if tag is None:
        return weight
    return weight * (TAG_MATCH_FACTOR if tag == roll["label"] else TAG_MISMATCH_FACTOR)


def enumerate_schemes(fields, rolls, old, pins=None):
    """Return every one-to-one feasible pairing of field objects to rolls.

    ``fields`` and ``rolls`` are ordered sequences of mappings; ``old`` maps a
    roll code to its historical diameter/width; ``pins`` fixes a field code to a
    roll code after an inner tag has been read.
    """
    pins = {} if pins is None else dict(pins)
    if not fields and not rolls:
        return [], "empty"
    if len(fields) != len(rolls):
        return [], "unmatched"
    if len(fields) > MAX_MATCHED_ROLLS:
        return [], "too_many"
    if len({value for value in pins.values() if value}) != sum(1 for value in pins.values() if value):
        return [], "conflict"
    known = {roll["code"] for roll in rolls}
    if any(value not in known for value in pins.values() if value):
        return [], "conflict"

    allowed = []
    for field in fields:
        pinned = pins.get(field["code"])
        options = []
        for position, roll in enumerate(rolls):
            if pinned is not None and roll["code"] != pinned:
                continue
            weight = _pair(field, old.get(roll["code"]), roll)
            if weight is not None:
                options.append((position, weight))
        if pinned is not None and not options:
            return [], "conflict"
        allowed.append(options)

    order = sorted(range(len(fields)), key=lambda slot: len(allowed[slot]))
    schemes = []
    assignment = [None] * len(fields)
    used = set()

    def walk(depth, running):
        if depth == len(order):
            schemes.append((tuple(assignment), running))
            return
        slot = order[depth]
        for position, weight in allowed[slot]:
            if position in used:
                continue
            used.add(position)
            assignment[slot] = position
            walk(depth + 1, running * weight)
            used.remove(position)
            assignment[slot] = None

    walk(0, 1.0)
    if not schemes:
        return [], "unmatched"
    return schemes, None


def _enumerate(conn, strike, pins):
    fields = conn.execute(
        "SELECT * FROM field_rolls WHERE strike=%s ORDER BY code", (strike,)
    ).fetchall()
    rolls = conn.execute(
        "SELECT * FROM shade_rolls WHERE strike=%s ORDER BY code", (strike,)
    ).fetchall()
    old = {
        roll["code"]: {"diameter_mm": roll["old_diameter_mm"], "width_mm": roll["old_width_mm"]}
        for roll in rolls
        if roll["old_diameter_mm"] is not None and roll["old_width_mm"] is not None
    }
    schemes, reason = enumerate_schemes(fields, rolls, old, pins)
    return {"fields": fields, "rolls": rolls, "schemes": schemes, "reason": reason}


def _pins(conn, strike):
    return {
        row["field_roll"]: row["original_roll"] for row in conn.execute(
            "SELECT field_roll,original_roll FROM inner_tag_receipts WHERE strike=%s", (strike,)
        )
    }


def _summarize(fields, rolls, schemes):
    total = sum(weight for _, weight in schemes)
    recognized = []
    possible = {}
    for slot, field in enumerate(fields):
        values = {assignment[slot] for assignment, _ in schemes}
        possible[field["code"]] = sorted(rolls[value]["code"] for value in values)
        if len(values) == 1:
            recognized.append(rolls[values.pop()])
    return {
        "scheme_count": len(schemes),
        "weight": total,
        "possible": possible,
        "recognized_rolls": sorted(roll["code"] for roll in recognized),
        "recognized_count": len(recognized),
        "recognized_m": round(sum(roll["length_m"] for roll in recognized), 6),
    }


def analyze(conn, strike, limit=50):
    _strike(conn, strike)
    scan = _enumerate(conn, strike, _pins(conn, strike))
    fields, rolls, schemes = scan["fields"], scan["rolls"], scan["schemes"]
    if not schemes:
        return {"strike": strike, "scheme_count": 0, "reason": scan["reason"],
                "summary": None, "schemes": []}
    summary = _summarize(fields, rolls, schemes)
    total = summary["weight"] or 1.0
    ordered = sorted(schemes, key=lambda item: (-item[1], item[0]))
    shown = [
        {
            "probability": round(weight / total, 6),
            "pairs": [
                {"field_roll": fields[slot]["code"], "original_roll": rolls[position]["code"]}
                for slot, position in enumerate(assignment)
            ],
        }
        for assignment, weight in ordered[:limit]
    ]
    return {"strike": strike, "scheme_count": len(schemes), "reason": None,
            "summary": summary, "schemes": shown}


def choose(candidates):
    """Rank dismantle candidates; a no-worse-and-better candidate replaces.

    Ordering is maximin: first the guaranteed number of rolls recovered, then
    the expected metres.  The tie-break by code only makes the result stable.
    """
    return sorted(
        candidates,
        key=lambda item: (-item["min_recognized_rolls"], -item["average_recognized_m"],
                          item["field_roll"]),
    )


def recommendation(conn, strike):
    """Which one field roll should be dismantled for its inner tag.

    Report the guaranteed number of rolls and the expected metres recovered.
    If another candidate is no worse on both and better on at least one, it
    replaces the earlier recommendation.
    """
    _strike(conn, strike)
    pins = _pins(conn, strike)
    scan = _enumerate(conn, strike, pins)
    fields, rolls, schemes = scan["fields"], scan["rolls"], scan["schemes"]
    if not schemes:
        return {
            "strike": strike, "scheme_count": 0, "reason": scan["reason"],
            "recommended_field_roll": None, "min_recognized_rolls": 0,
            "average_recognized_m": 0.0, "candidates": [],
            "current": {"recognized_count": 0, "recognized_m": 0.0},
        }

    current = _summarize(fields, rolls, schemes)
    total = current["weight"] or 1.0
    candidates = []
    for slot, field in enumerate(fields):
        if field["code"] in pins:
            continue
        values = {assignment[slot] for assignment, _ in schemes}
        if len(values) < 2:
            continue
        outcomes = []
        for value in sorted(values):
            restricted = [item for item in schemes if item[0][slot] == value]
            weight = sum(item[1] for item in restricted)
            if weight <= 0:
                continue
            summary = _summarize(fields, rolls, restricted)
            outcomes.append({
                "inner_tag": rolls[value]["label"],
                "original_roll": rolls[value]["code"],
                "probability": round(weight / total, 6),
                "recognized_count": summary["recognized_count"],
                "recognized_m": summary["recognized_m"],
                "recognized_rolls": summary["recognized_rolls"],
            })
        if not outcomes:
            continue
        candidates.append({
            "field_roll": field["code"],
            "min_recognized_rolls": min(item["recognized_count"] for item in outcomes),
            "average_recognized_m": round(
                sum(item["probability"] * item["recognized_m"] for item in outcomes), 6
            ),
            "outcomes": outcomes,
        })

    if not candidates:
        return {
            "strike": strike, "scheme_count": current["scheme_count"],
            "reason": "no_ambiguous_field_roll", "recommended_field_roll": None,
            "min_recognized_rolls": current["recognized_count"],
            "average_recognized_m": current["recognized_m"],
            "candidates": [], "current": current,
        }

    ranked = choose(candidates)
    chosen = ranked[0]
    return {
        "strike": strike, "scheme_count": current["scheme_count"], "reason": None,
        "recommended_field_roll": chosen["field_roll"],
        "min_recognized_rolls": chosen["min_recognized_rolls"],
        "average_recognized_m": chosen["average_recognized_m"],
        "candidates": ranked, "current": current,
    }


def _settle(conn, strike):
    pins = _pins(conn, strike)
    scan = _enumerate(conn, strike, pins)
    fields, rolls, schemes, reason = scan["fields"], scan["rolls"], scan["schemes"], scan["reason"]
    possible = _summarize(fields, rolls, schemes)["possible"] if schemes else {
        field["code"]: [] for field in fields
    }
    lengths = {roll["code"]: float(roll["length_m"]) for roll in rolls}
    rows = []
    for field in fields:
        code = field["code"]
        options = possible.get(code, [])
        if not schemes:
            status, original, recovered = "pending", None, 0.0
            basis = "conflict" if reason == "conflict" else (
                "too_many" if reason == "too_many" else (
                    "no_scheme" if reason == "empty" else "unmatched"))
        elif len(options) == 1:
            original, status = options[0], "booked"
            basis = "pinned" if code in pins else "certain"
            recovered = lengths[original]
        else:
            status, original, recovered = "pending", None, 0.0
            basis = "ambiguous"
        rows.append(conn.execute(
            "INSERT INTO recognition_bookings(strike,field_roll,original_roll,status,basis,scheme_count,"
            "possible_rolls,recovered_m,updated_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,now()) "
            "ON CONFLICT (strike,field_roll) DO UPDATE SET original_roll=EXCLUDED.original_roll,"
            "status=EXCLUDED.status,basis=EXCLUDED.basis,scheme_count=EXCLUDED.scheme_count,"
            "possible_rolls=EXCLUDED.possible_rolls,recovered_m=EXCLUDED.recovered_m,updated_at=now() "
            "RETURNING *",
            (strike, code, original, status, basis, len(schemes), options, recovered),
        ).fetchone())
    return rows, len(schemes)


def settle(conn, strike):
    rows, schemes = _settle(conn, strike)
    booked = [row for row in rows if row["status"] == "booked"]
    return {
        "strike": strike, "scheme_count": schemes, "booked_count": len(booked),
        "booked_m": round(sum(float(row["recovered_m"]) for row in booked), 6),
        "pending_count": len(rows) - len(booked), "bookings": rows,
    }


def bookings(conn, strike):
    _strike(conn, strike)
    rows = conn.execute(
        "SELECT * FROM recognition_bookings WHERE strike=%s ORDER BY field_roll", (strike,)
    ).fetchall()
    booked = [row for row in rows if row["status"] == "booked"]
    return {
        "strike": strike, "bookings": rows, "booked_count": len(booked),
        "booked_m": round(sum(float(row["recovered_m"]) for row in booked), 6),
        "pending_count": len(rows) - len(booked),
    }


def record_inner_tag(conn, body, actor):
    """File a late inner tag at the original venue of the field object.

    The venue is taken from the field roll itself, never from the clerk's
    submission, so a mis-filed receipt still lands on the originating strike
    call.  The receipt number is the idempotency key: replaying the same
    receipt performs no new booking, and a contradicting receipt is refused
    rather than overwriting custody.
    """
    field = conn.execute(
        "SELECT * FROM field_rolls WHERE code=%s", (body.field_roll,)
    ).fetchone()
    if field is None:
        raise DomainError(404, "Field roll missing")
    strike = field["strike"]
    _strike(conn, strike)
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
                 (f"recognition:{strike}",))
    original = conn.execute(
        "SELECT * FROM shade_rolls WHERE label=%s", (body.read_tag,)
    ).fetchone()
    if original is None:
        raise DomainError(404, "Inner tag does not match a registered roll label")
    if original["strike"] != strike:
        raise DomainError(409, "Late inner tag belongs to a different strike call")

    existing = conn.execute(
        "SELECT * FROM inner_tag_receipts WHERE receipt=%s", (body.receipt,)
    ).fetchone()
    if existing is not None:
        same = (existing["strike"] == strike and existing["field_roll"] == body.field_roll
                and existing["original_roll"] == original["code"])
        if not same:
            raise DomainError(409, "Receipt already recorded for another inner tag")
        current = conn.execute(
            "SELECT * FROM recognition_bookings WHERE strike=%s AND field_roll=%s",
            (strike, body.field_roll),
        ).fetchone()
        return {"receipt": existing, "booking": current, "duplicate": True}

    # A retry may arrive under a fresh receipt number; the physical fact is
    # the same, so it must not be booked twice either.
    fact = conn.execute(
        "SELECT * FROM inner_tag_receipts WHERE strike=%s AND field_roll=%s AND original_roll=%s",
        (strike, body.field_roll, original["code"]),
    ).fetchone()
    if fact is not None:
        current = conn.execute(
            "SELECT * FROM recognition_bookings WHERE strike=%s AND field_roll=%s",
            (strike, body.field_roll),
        ).fetchone()
        return {"receipt": fact, "booking": current, "duplicate": True}

    prior = conn.execute(
        "SELECT * FROM inner_tag_receipts WHERE strike=%s AND field_roll=%s",
        (strike, body.field_roll),
    ).fetchone()
    if prior is not None:
        raise DomainError(409, "Field roll already has a different inner tag")
    other = conn.execute(
        "SELECT * FROM inner_tag_receipts WHERE strike=%s AND original_roll=%s",
        (strike, original["code"]),
    ).fetchone()
    if other is not None:
        raise DomainError(409, "Original roll is already pinned to another field roll")

    row = conn.execute(
        "INSERT INTO inner_tag_receipts(receipt,strike,field_roll,original_roll,original_tag,recorded_by) "
        "VALUES(%s,%s,%s,%s,%s,%s) RETURNING *",
        (body.receipt, strike, body.field_roll, original["code"], body.read_tag, actor),
    ).fetchone()
    rows, _ = _settle(conn, strike)
    current = next(item for item in rows if item["field_roll"] == body.field_roll)
    return {"receipt": row, "booking": current, "duplicate": False}
