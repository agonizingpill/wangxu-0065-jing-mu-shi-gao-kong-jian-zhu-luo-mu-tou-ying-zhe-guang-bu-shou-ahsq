"""Prepare and sign serialized dry-cabinet placement."""
from fastapi import APIRouter, Depends
from core.access import allow
from core.db import transaction
from domain import cases,sealing

router=APIRouter(prefix="/cases",tags=["Physical custody"])


@router.post("",status_code=201)
def prepare(body:cases.Case,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return cases.prepare(conn,body,actor["username"])


@router.get("/{code}")
def detail(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return sealing.get(conn,code)


@router.post("/{code}/seal",status_code=201)
def sign(code:str,body:sealing.Seal,actor=Depends(allow("admin"))):
    with transaction() as conn:
        return sealing.sign(conn,code,body,actor["username"])
