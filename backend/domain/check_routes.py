"""Collect roll dimensions, record archive references and request a profile."""
from fastapi import APIRouter, Depends
from core.access import allow
from core.db import transaction
from core.jobs import enqueue
from domain import profiles,strike_book,wrap_checks

router=APIRouter(tags=["Roll condition and density"])


@router.post("/archive-wraps",status_code=201)
def source(body:wrap_checks.Source,_actor=Depends(allow("admin"))):
    with transaction() as conn:
        return wrap_checks.add_source(conn,body)


@router.post("/rolls/{code}/checks",status_code=201)
def approve_check(code:str,body:wrap_checks.Check,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return wrap_checks.add(conn,code,body,actor["username"])


@router.post("/rolls/{code}/profiles",status_code=202)
def cluster(code:str,_actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        strike_book.roll(conn,code)
        return enqueue(conn,"roll_cluster",{"roll":code})


@router.get("/profiles/{ident}")
def get(ident:int,_actor=Depends(allow())):
    with transaction() as conn:
        return profiles.get(conn,ident)
