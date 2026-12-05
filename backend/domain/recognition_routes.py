"""Mixed residual labels: field measurements, dismantle advice and inner tags."""
from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import recognition

router = APIRouter(tags=["Mixed labels"])


@router.post("/calls/{strike}/field-rolls", status_code=201)
def measure(strike: str, body: recognition.FieldRoll, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return recognition.add_field(conn, strike, body, actor["username"])


@router.put("/calls/{strike}/field-rolls/{code}/residual-tag")
def tag(strike: str, code: str, body: recognition.ResidualTag, _actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return recognition.set_residual_tag(conn, strike, code, body)


@router.put("/rolls/{code}/old-readings")
def old_readings(code: str, body: recognition.OldReadings, _actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return recognition.set_old_readings(conn, code, body)


@router.get("/calls/{strike}/inner-tag-recommendation")
def recommend(strike: str, _actor=Depends(allow())):
    with transaction() as conn:
        return recognition.recommendation(conn, strike)


@router.get("/calls/{strike}/recognition")
def analyze(strike: str, _actor=Depends(allow())):
    with transaction() as conn:
        return recognition.analyze(conn, strike)


@router.post("/calls/{strike}/recognition/settle")
def settle(strike: str, _actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return recognition.settle(conn, strike)


@router.post("/inner-tags", status_code=201)
def inner_tag(body: recognition.InnerTag, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return recognition.record_inner_tag(conn, body, actor["username"])


@router.post("/calls/{strike}/inner-tags", status_code=201)
def inner_tag_at_call(strike: str, body: recognition.InnerTag,
                      actor=Depends(allow("operator", "admin"))):
    """A receipt accepted under a call is still filed at the object's own venue."""
    with transaction() as conn:
        recognition._strike(conn, strike)
        return recognition.record_inner_tag(conn, body, actor["username"])


@router.get("/calls/{strike}/bookings")
def bookings(strike: str, _actor=Depends(allow())):
    with transaction() as conn:
        return recognition.bookings(conn, strike)
