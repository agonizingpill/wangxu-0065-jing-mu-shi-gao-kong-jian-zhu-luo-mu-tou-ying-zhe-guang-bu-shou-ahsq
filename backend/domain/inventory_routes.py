"""Read the call sheet, and register roll collection against its origin."""
from fastapi import APIRouter, Depends
from core.access import allow
from core.db import transaction
from domain import strike_book

router=APIRouter(tags=["Strike inventory"])


@router.get("/calls")
def calls(_user=Depends(allow())):
    with transaction() as conn:
        return conn.execute("SELECT * FROM strike_calls ORDER BY code").fetchall()


@router.get("/rolls")
def rolls(_user=Depends(allow())):
    with transaction() as conn:
        return conn.execute("SELECT * FROM shade_rolls ORDER BY code").fetchall()


@router.post("/rolls",status_code=201)
def add(body:strike_book.Shade,_user=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return strike_book.add(conn,body)


@router.get("/cabinets/{code}")
def cabinet(code:str,_user=Depends(allow())):
    with transaction() as conn:
        return strike_book.cabinet(conn,code)
