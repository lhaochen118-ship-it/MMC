"""Hidden truth access (the ONLY module that reads sim_truth_demand — INV-10)."""

from __future__ import annotations

import math
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import models as m
from app.domain.core import rng_for


def hourly_walkin_demand(
    db: Session,
    *,
    seed: int,
    epoch: int,
    item_id: str,
    d: date,
    list_price: int,
    p_ref: int,
) -> dict[int, int]:
    """True walk-in demand per hour, adjusted for in-session price changes (§10.2 φ rule)."""
    rows = db.execute(
        select(m.SimTruthDemand.hour, m.SimTruthDemand.true_demand).where(
            m.SimTruthDemand.item_id == item_id, m.SimTruthDemand.date == d
        )
    ).all()
    base = {int(h): int(q) for h, q in rows}
    if list_price == p_ref:
        return base
    phi = math.pow(list_price / p_ref, -1.2)
    out: dict[int, int] = {}
    for h, q in base.items():
        g = rng_for(seed, epoch, "phi", item_id, d.isoformat(), h)
        out[h] = int(g.binomial(q, phi)) if phi <= 1 else q + int(g.poisson(q * (phi - 1)))
    return out


def split_half_hour(q: int) -> tuple[int, int]:
    """Hour 13 is split at 13:30: integer halves, remainder to the first half (§2.2 rule 2)."""
    return q - q // 2, q // 2


def even_split(total: int, n: int) -> list[int]:
    """Integer split into n parts, remainder to the earliest parts."""
    base, rem = divmod(total, n)
    return [base + (1 if i < rem else 0) for i in range(n)]
