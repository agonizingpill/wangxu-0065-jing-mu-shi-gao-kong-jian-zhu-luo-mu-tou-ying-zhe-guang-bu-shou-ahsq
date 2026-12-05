"""Confirm all labels on a dry pad before written handover to storage."""
from pydantic import BaseModel, Field

from core.errors import DomainError
from domain import cases,strike_book


class Seal(BaseModel):
    seal: str = Field(pattern=strike_book.Code)
    pad_mark: str = Field(pattern=strike_book.Code)
    dry_pad_confirmed: bool
    actual_labels: list[str] = Field(min_length=1,max_length=4)


def sign(conn,code,body,worker):
    case=cases.get(conn,code,lock=True)
    location=strike_book.cabinet(conn,case["cabinet"])
    if case["stage"]!="prepared" or case["opened_by"]==worker:
        raise DomainError(409,"A different clerk must verify the prepared cabinet")
    refs=cases.labels(conn,code)
    if sorted(body.actual_labels)!=sorted(x["label"] for x in refs) or not body.dry_pad_confirmed or body.pad_mark!=location["pad_mark"]:
        raise DomainError(409,"Original roll labels and the specified dry pad must match actual custody")
    conn.execute("UPDATE collection_cases SET stage='sealed' WHERE code=%s",(code,))
    conn.execute("UPDATE shade_rolls SET state='packed' WHERE code IN(SELECT roll FROM collection_lines WHERE collection=%s)",(code,))
    return conn.execute("INSERT INTO cabinet_seals(collection,seal,pad_mark,actual_checker) VALUES(%s,%s,%s,%s) RETURNING *",
                        (code,body.seal,body.pad_mark,worker)).fetchone()


def get(conn,code):
    return {"case":cases.get(conn,code),"contents":cases.labels(conn,code),
            "seal":conn.execute("SELECT * FROM cabinet_seals WHERE collection=%s",(code,)).fetchone()}
