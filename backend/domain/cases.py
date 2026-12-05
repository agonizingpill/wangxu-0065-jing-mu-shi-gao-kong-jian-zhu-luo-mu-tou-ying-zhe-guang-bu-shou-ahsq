"""Reserve compatible physical labels in a single assigned cabinet."""
from pydantic import BaseModel, Field

from core.errors import DomainError
from domain import fit_policy,strike_book


class Case(BaseModel):
    code: str = Field(pattern=strike_book.Code)
    cabinet: str = Field(pattern=strike_book.Code)
    profiles: list[int] = Field(min_length=1,max_length=4)


def prepare(conn,body,actor):
    cabinet=strike_book.cabinet(conn,body.cabinet,lock=True)
    approved=fit_policy.evaluate(conn,cabinet,body.profiles)
    result=conn.execute(
        "INSERT INTO collection_cases(code,cabinet,opened_by) VALUES(%s,%s,%s) RETURNING *",
        (body.code,body.cabinet,actor),
    ).fetchone()
    for line in approved:
        conn.execute("INSERT INTO collection_lines VALUES(%s,%s,%s)",(body.code,line["roll"],line["id"]))
        conn.execute("UPDATE shade_rolls SET state='reserved' WHERE code=%s",(line["roll"],))
    return result


def get(conn,code,*,lock=False):
    sql="SELECT * FROM collection_cases WHERE code=%s"
    row=conn.execute(sql+(" FOR UPDATE" if lock else ""),(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Roll cabinet case missing")
    return row


def labels(conn,code):
    return conn.execute(
        "SELECT l.roll,l.profile,r.label FROM collection_lines l JOIN shade_rolls r ON l.roll=r.code "
        "WHERE l.collection=%s ORDER BY l.roll",(code,),
    ).fetchall()
