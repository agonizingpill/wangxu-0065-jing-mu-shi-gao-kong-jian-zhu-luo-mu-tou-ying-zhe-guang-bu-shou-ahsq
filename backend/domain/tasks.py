"""Asynchronous core neighborhood lookup."""
from core.errors import DomainError
from domain.profiles import run as assess


def run(conn,kind,payload):
    if kind=="roll_cluster":
        return assess(conn,payload["roll"])
    raise DomainError(422,"Unknown roll package job")
