"""Bind the cluster result to the latest check for one physical roll."""
from psycopg.types.json import Jsonb
from core.errors import DomainError
from domain import density,strike_book,wrap_checks


def run(conn, code):
    item=strike_book.roll(conn,code,lock=True)
    current=wrap_checks.latest(conn,code)
    if item["state"]!="collected" or current is None:
        raise DomainError(409,"A recent custody check is needed for an unboxed roll")
    archive=conn.execute(
        "SELECT * FROM archived_wraps WHERE material=%s ORDER BY code",(item["material"],),
    ).fetchall()
    result,digest=density.find(current,archive)
    return conn.execute(
        "INSERT INTO wrap_profiles(checked,stats,archive_hash) VALUES(%s,%s,%s) RETURNING *",
        (current["id"],Jsonb(result),digest),
    ).fetchone()


def get(conn, ident):
    row=conn.execute("SELECT p.*,c.roll FROM wrap_profiles p JOIN wrap_checks c ON p.checked=c.id WHERE p.id=%s",
                     (ident,)).fetchone()
    if row is None:
        raise DomainError(404,"Wrap cluster profile missing")
    return row
