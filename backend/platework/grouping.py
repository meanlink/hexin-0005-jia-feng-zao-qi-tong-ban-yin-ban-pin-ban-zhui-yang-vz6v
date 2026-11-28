from fastapi import HTTPException

from infra.db import tx
from platework.models import MIN_SAMPLES
from platework.optics import group_signatures
from platework.sampling import impressions, plate_by_code


def combined_rows(db, code, revision):
    return db.all(
        """SELECT i.*, g.label, g.reach, g.order_index FROM impressions i
           LEFT JOIN print_groups g ON g.plate_code = i.plate_code AND g.sample_code = i.code AND g.revision = %s
           WHERE i.plate_code = %s ORDER BY i.code""",
        (revision, code),
    )


def launch_source(db, code):
    plate = plate_by_code(db, code, lock=True)
    if plate["measurement_revision"] < MIN_SAMPLES:
        raise HTTPException(409, f"至少取 {MIN_SAMPLES} 枚压痕方可辨识密度")
    return {"code": code, "revision": plate["measurement_revision"]}


def group_job(payload):
    code, revision = payload["code"], payload["revision"]
    with tx() as db:
        plate = plate_by_code(db, code, lock=True)
        if plate["measurement_revision"] != revision:
            return {"stale": True}
        samples = impressions(db, code)
    model = group_signatures(samples)
    with tx() as db:
        plate = plate_by_code(db, code, lock=True)
        if plate["measurement_revision"] != revision:
            return {"stale": True}
        for row in model:
            db.execute(
                """INSERT INTO print_groups (plate_code, sample_code, revision, label, reach, order_index)
                   VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (plate_code, sample_code, revision) DO NOTHING""",
                (code, row["sample_code"], revision, row["label"], row["reach"], row["order_index"]),
            )
    return {
        "stale": False,
        "groups": len({row["label"] for row in model if row["label"] >= 0}),
        "noise": sum(row["label"] < 0 for row in model),
        "revision": revision,
    }
