"""Log dimensions, dry observations, and the original tape label on a physical roll."""
from pydantic import BaseModel, Field

from core.errors import DomainError
from domain import strike_book

Features=("moisture","diameter_mm","width_mm")


class Dimensions(BaseModel):
    moisture: float = Field(ge=0,le=60,allow_inf_nan=False)
    diameter_mm: int = Field(ge=40,le=1500)
    width_mm: int = Field(ge=100,le=5000)


class Check(Dimensions):
    previous_label: str = Field(pattern=strike_book.Code)
    weight_kg: float = Field(gt=0,le=100,allow_inf_nan=False)
    proof: str = Field(pattern=strike_book.Code)


class Source(Dimensions):
    code: str = Field(pattern=strike_book.Code)
    material: strike_book.Material


def add(conn, code, body, actor):
    obj=strike_book.roll(conn,code,lock=True)
    if obj["state"]!="collected" or obj["label"]!=body.previous_label:
        raise DomainError(409,"Custody check must match the original unboxed roll number")
    return conn.execute(
        "INSERT INTO wrap_checks(roll,previous_label,moisture,diameter_mm,width_mm,weight_kg,proof,counted_by) "
        "VALUES(%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
        (code,body.previous_label,body.moisture,body.diameter_mm,body.width_mm,body.weight_kg,body.proof,actor),
    ).fetchone()


def latest(conn, code):
    return conn.execute("SELECT * FROM wrap_checks WHERE roll=%s ORDER BY id DESC LIMIT 1",(code,)).fetchone()


def add_source(conn, item):
    return conn.execute("INSERT INTO archived_wraps VALUES(%s,%s,%s,%s,%s) RETURNING *",
                        (item.code,item.material,item.moisture,item.diameter_mm,item.width_mm)).fetchone()


def vector(item):
    return [item[key] for key in Features]
