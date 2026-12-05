"""Check physical capacity and require a common dry core group."""
from core.errors import DomainError
from domain import profiles,strike_book,wrap_checks


def evaluate(conn, cabinet, array):
    if not 1<=len(array)==len(set(array))<=4:
        raise DomainError(409,"One to four distinct roll profiles are required")
    items=sorted([profiles.get(conn,ident) for ident in array],key=lambda x:x["roll"])
    if len({x["roll"] for x in items})!=len(items):
        raise DomainError(409,"A roll cannot appear twice")
    compat=set()
    total=0.0
    for profile in items:
        roll=strike_book.roll(conn,profile["roll"],lock=True)
        check=wrap_checks.latest(conn,roll["code"])
        stats=profile["stats"]
        if roll["strike"]!=cabinet["strike"] or roll["state"]!="collected":
            raise DomainError(409,"Cabinet and collected blind rolls must share the same strike call")
        if check is None or check["id"]!=profile["checked"] or not stats["dry_confirmed"] or stats["group"]==-1:
            raise DomainError(409,"Each roll needs its latest dry, non-outlier condition")
        if check["width_mm"]>cabinet["gross_max"]:
            raise DomainError(409,"Actual roll dimensions exceed cabinet specification")
        compat.add((roll["material"],profile["archive_hash"],stats["group"]))
        total+=check["weight_kg"]
    if len(compat)!=1 or total>cabinet["available_kg"]:
        raise DomainError(409,"Cabinet requires one same-corpus cluster with remaining load capacity")
    return items
