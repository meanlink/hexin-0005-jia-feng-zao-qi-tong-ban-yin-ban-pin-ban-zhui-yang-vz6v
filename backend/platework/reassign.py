"""Move one impression to another copper plate (改归).

The whole move is a single transaction: the impression leaves the source plate and
lands on the target plate, both measurement revisions advance, every cluster that
was computed before the move is discarded, and each plate is re-clustered from the
samples it now holds.  Signed（已签发）folios are untouched: they keep the sample
number, readings and cluster they were issued with.
"""
from fastapi import HTTPException

from platework.models import MIN_SAMPLES
from platework.optics import group_signatures
from platework.sampling import impressions, plate_by_code


def rebuild_groups(db, code, revision):
    samples = impressions(db, code)
    if len(samples) < MIN_SAMPLES:
        return {"revision": revision, "samples": len(samples),
                "groups": 0, "noise": 0, "ready": False}
    model = group_signatures(samples)
    for row in model:
        db.execute(
            """INSERT INTO print_groups (plate_code, sample_code, revision, label, reach, order_index)
               VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (plate_code, sample_code, revision) DO NOTHING""",
            (code, row["sample_code"], revision, row["label"], row["reach"], row["order_index"]),
        )
    return {
        "revision": revision,
        "samples": len(samples),
        "groups": len({row["label"] for row in model if row["label"] >= 0}),
        "noise": sum(row["label"] < 0 for row in model),
        "ready": True,
    }


def _replay(record):
    """Report a completed transfer without touching plates, samples or clusters again."""
    return {
        "ok": True,
        "replayed": True,
        "sample": record["sample_code"],
        "from_plate": record["from_plate"],
        "to_plate": record["to_plate"],
        "from_revision": record["from_revision"],
        "to_revision": record["to_revision"],
        "removed_entries": 0,
        "groups": None,
    }


def _earlier_transfer(db, sample_code, from_plate):
    return db.one(
        """SELECT * FROM impression_transfers
           WHERE sample_code = %s AND from_plate = %s ORDER BY id DESC LIMIT 1""",
        (sample_code, from_plate),
    )


def reassign(db, from_plate, sample_code, to_plate, actor, intent=None):
    if from_plate == to_plate:
        raise HTTPException(409, "目标铜版与原版相同，无需改归")
    if intent is not None and len(intent) > 80:
        raise HTTPException(422, "请求编号过长")

    # Draft folios that may be disturbed by the move are locked first, in code
    # order, matching reserve()/issue() which also take the binder before the
    # plate.  Skipping this could deadlock against a clerk reserving a sample.
    for row in db.all(
        """SELECT DISTINCT b.code FROM binders b
           JOIN binder_entries e ON e.binder_code = b.code
           WHERE b.state = 'draft' AND e.plate_code IN (%s, %s) ORDER BY b.code""",
        (from_plate, to_plate),
    ):
        db.one("SELECT code FROM binders WHERE code = %s FOR UPDATE", (row["code"],))

    # Lock both plates in a stable order so two clerks cannot move the same
    # impression simultaneously, and so transfers sharing a plate cannot deadlock.
    for code in sorted({from_plate, to_plate}):
        plate_by_code(db, code, lock=True)

    # The same retry may arrive more than once; only one transfer is recorded.
    if intent:
        record = db.one("SELECT * FROM impression_transfers WHERE intent_key = %s", (intent,))
        if record is not None:
            if (record["sample_code"], record["from_plate"], record["to_plate"]) != (
                    sample_code, from_plate, to_plate):
                raise HTTPException(409, "该请求编号已用于其他改归")
            return _replay(record)

    sample = db.one(
        "SELECT * FROM impressions WHERE plate_code = %s AND code = %s FOR UPDATE",
        (from_plate, sample_code),
    )
    if sample is None:
        # The impression is already gone from the source.  A repeated submit of
        # a completed move replays; anything else is refused rather than guessed.
        earlier = _earlier_transfer(db, sample_code, from_plate)
        if earlier is not None:
            if earlier["to_plate"] == to_plate:
                return _replay(earlier)
            here = db.one("SELECT plate_code FROM impressions WHERE code = %s "
                          "ORDER BY plate_code LIMIT 1", (sample_code,))
            raise HTTPException(
                409, f"这枚压痕已改归至 {here['plate_code'] if here else earlier['to_plate']}")
        raise HTTPException(404, "原版没有这枚压痕")

    taken = db.one("SELECT code FROM impressions WHERE plate_code = %s AND code = %s",
                   (to_plate, sample_code))
    if taken is not None:
        raise HTTPException(409, "目标铜版已有同号压痕，整笔退回")

    inserted = db.execute(
        """INSERT INTO impressions (plate_code, code, depth_um, lateral_mm, pin_mm, paper)
           VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (plate_code, code) DO NOTHING""",
        (to_plate, sample_code, sample["depth_um"], sample["lateral_mm"],
         sample["pin_mm"], sample["paper"]),
    )
    if not inserted:
        raise HTTPException(409, "目标铜版已有同号压痕，整笔退回")

    from_revision = plate_by_code(db, from_plate)["measurement_revision"] + 1
    to_revision = plate_by_code(db, to_plate)["measurement_revision"] + 1

    # Every cluster on both plates was computed from the old sample sets and is
    # now stale.  Expire them before the sample row leaves the source plate, so
    # the rebuild below can never inherit an old label.
    db.execute("DELETE FROM print_groups WHERE plate_code IN (%s, %s)",
               (from_plate, to_plate))
    db.execute("DELETE FROM impressions WHERE plate_code = %s AND code = %s",
               (from_plate, sample_code))

    db.execute("UPDATE plates SET measurement_revision = %s WHERE code = %s",
               (from_revision, from_plate))
    db.execute("UPDATE plates SET measurement_revision = %s WHERE code = %s",
               (to_revision, to_plate))

    # Draft folios pointing at the vanished sample cannot stand; they would block
    # signing.  Issued folios keep their frozen snapshot and are never touched.
    removed = db.execute(
        """DELETE FROM binder_entries e USING binders b
           WHERE e.binder_code = b.code AND b.state = 'draft'
             AND e.plate_code = %s AND e.sample_code = %s""",
        (from_plate, sample_code),
    )

    db.execute(
        """INSERT INTO impression_transfers
               (intent_key, sample_code, from_plate, to_plate, from_revision, to_revision, actor)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (intent, sample_code, from_plate, to_plate, from_revision, to_revision, actor),
    )

    return {
        "ok": True,
        "replayed": False,
        "sample": sample_code,
        "from_plate": from_plate,
        "to_plate": to_plate,
        "from_revision": from_revision,
        "to_revision": to_revision,
        "removed_entries": removed,
        "groups": {
            from_plate: rebuild_groups(db, from_plate, from_revision),
            to_plate: rebuild_groups(db, to_plate, to_revision),
        },
    }
