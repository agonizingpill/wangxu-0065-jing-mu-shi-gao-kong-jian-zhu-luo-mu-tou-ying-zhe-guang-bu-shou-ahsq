"""Actual stage removal calls, original roll labels and assigned cabinets."""
from typing import Literal

from pydantic import BaseModel, Field

from core.errors import DomainError

Code = r"^[A-Z0-9-]{3,29}$"
Material = Literal["woven","laminated"]


class Shade(BaseModel):
    code: str = Field(pattern=Code)
    strike: str = Field(pattern=Code)
    label: str = Field(pattern=Code)
    material: Material
    length_m: float = Field(gt=0,le=200,allow_inf_nan=False)


def roll(conn, code, *, lock=False):
    sql = "SELECT * FROM shade_rolls WHERE code=%s"
    row = conn.execute(sql + (" FOR UPDATE" if lock else ""), (code,)).fetchone()
    if row is None:
        raise DomainError(404,"Strike roll not registered")
    return row


def add(conn, body):
    return conn.execute(
        "INSERT INTO shade_rolls(code,strike,label,material,length_m) VALUES(%s,%s,%s,%s,%s) RETURNING *",
        (body.code,body.strike,body.label,body.material,body.length_m),
    ).fetchone()


def cabinet(conn, code, *, lock=False):
    sql="SELECT c.*,s.pad_mark FROM cabinets c JOIN strike_calls s ON c.strike=s.code WHERE c.code=%s"
    row=conn.execute(sql+(" FOR UPDATE OF c" if lock else ""),(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Assigned cabinet not found")
    return row
