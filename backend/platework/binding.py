from fastapi import HTTPException

from platework.models import BinderState, MIN_SAMPLES
from platework.sampling import plate_by_code

SNAPSHOT_FROM_LIVE = """
    snap_title = p.title, snap_rack = p.rack,
    snap_width_mm = p.width_mm, snap_height_mm = p.height_mm,
    snap_depth_um = i.depth_um, snap_lateral_mm = i.lateral_mm,
    snap_pin_mm = i.pin_mm, snap_paper = i.paper,
    snap_label = g.label, snap_reach = g.reach
"""


def binder_by_code(db, code, lock=False):
    query = "SELECT * FROM binders WHERE code = %s"
    row = db.one(query + (" FOR UPDATE" if lock else ""), (code,))
    if not row:
        raise HTTPException(404, "拼版册不存在")
    return row


def binders(db):
    return db.all(
        """SELECT b.*, (SELECT COUNT(*) FROM binder_entries e WHERE e.binder_code = b.code) AS entry_count
           FROM binders b ORDER BY b.code"""
    )


def add_binder(db, form):
    inserted = db.execute(
        """INSERT INTO binders (code, title, shift_date) VALUES (%s, %s, %s)
           ON CONFLICT (code) DO NOTHING""", (form.code, form.title, form.shift_date),
    )
    if not inserted:
        raise HTTPException(409, "已有同号拼版册")
    return binder_by_code(db, form.code)


def draft_binder(db, code):
    binder = binder_by_code(db, code, lock=True)
    if binder["state"] != BinderState.DRAFT:
        raise HTTPException(409, "已签发的拼版册不可更动")
    return binder


def entries(db, code):
    """Issued folios read their frozen snapshot; draft folios read live evidence.

    The left joins keep an entry visible even after its plate was re-clustered or
    its sample was reassigned, so the clerk can still撤下 it instead of it vanishing.
    """
    return db.all(
        """SELECT e.*, b.state AS binder_state,
                  p.measurement_revision,
                  CASE WHEN b.state = 'issued' THEN COALESCE(e.snap_title, p.title) ELSE p.title END AS title,
                  CASE WHEN b.state = 'issued' THEN COALESCE(e.snap_rack, p.rack) ELSE p.rack END AS rack,
                  CASE WHEN b.state = 'issued' THEN COALESCE(e.snap_width_mm, p.width_mm) ELSE p.width_mm END AS width_mm,
                  CASE WHEN b.state = 'issued' THEN COALESCE(e.snap_height_mm, p.height_mm) ELSE p.height_mm END AS height_mm,
                  CASE WHEN b.state = 'issued' THEN COALESCE(e.snap_depth_um, i.depth_um) ELSE i.depth_um END AS depth_um,
                  CASE WHEN b.state = 'issued' THEN COALESCE(e.snap_lateral_mm, i.lateral_mm) ELSE i.lateral_mm END AS lateral_mm,
                  CASE WHEN b.state = 'issued' THEN COALESCE(e.snap_pin_mm, i.pin_mm) ELSE i.pin_mm END AS pin_mm,
                  CASE WHEN b.state = 'issued' THEN COALESCE(e.snap_paper, i.paper) ELSE i.paper END AS paper,
                  CASE WHEN b.state = 'issued' THEN COALESCE(e.snap_label, g.label) ELSE g.label END AS label,
                  CASE WHEN b.state = 'issued' THEN COALESCE(e.snap_reach, g.reach) ELSE g.reach END AS reach
           FROM binder_entries e JOIN binders b ON b.code = e.binder_code
           JOIN plates p ON p.code = e.plate_code
           LEFT JOIN impressions i ON i.plate_code = e.plate_code AND i.code = e.sample_code
           LEFT JOIN print_groups g ON g.plate_code = e.plate_code
                 AND g.sample_code = e.sample_code AND g.revision = e.revision
           WHERE e.binder_code = %s ORDER BY e.plate_code""",
        (code,),
    )


def freeze_snapshots(db, code):
    db.execute(
        f"""UPDATE binder_entries e SET {SNAPSHOT_FROM_LIVE}, snap_cluster_revision = e.revision
            FROM plates p, impressions i, print_groups g
            WHERE e.binder_code = %s AND p.code = e.plate_code
              AND i.plate_code = e.plate_code AND i.code = e.sample_code
              AND g.plate_code = e.plate_code AND g.sample_code = e.sample_code
              AND g.revision = e.revision""",
        (code,),
    )


def reserve(db, code, form):
    draft_binder(db, code)
    plate = plate_by_code(db, form.plate_code, lock=True)
    if plate["measurement_revision"] != form.revision:
        raise HTTPException(409, "取样记录已变化，请重算当前版密度")
    sample_count = db.one("SELECT COUNT(*) AS n FROM impressions WHERE plate_code = %s",
                          (form.plate_code,))["n"]
    if sample_count < MIN_SAMPLES:
        raise HTTPException(409, f"{form.plate_code} 样数不足 {MIN_SAMPLES} 枚，先补留样再选样入册")
    group = db.one(
        """SELECT label FROM print_groups WHERE plate_code = %s AND sample_code = %s AND revision = %s""",
        (form.plate_code, form.sample_code, form.revision),
    )
    if group is None:
        raise HTTPException(409, "该留样尚未在当前版次辨识")
    if group["label"] < 0:
        raise HTTPException(409, "离群压痕不能进入拼版册，请挑选簇内代表")
    inserted = db.execute(
        """INSERT INTO binder_entries(binder_code, plate_code, sample_code, revision, note)
           VALUES (%s, %s, %s, %s, %s) ON CONFLICT (binder_code, plate_code) DO NOTHING""",
        (code, form.plate_code, form.sample_code, form.revision, form.note),
    )
    if not inserted:
        raise HTTPException(409, "同一印版在本册已有代表压痕")
    return entries(db, code)


def remove(db, code, plate):
    draft_binder(db, code)
    if not db.execute("DELETE FROM binder_entries WHERE binder_code = %s AND plate_code = %s", (code, plate)):
        raise HTTPException(404, "拼版册没有此版的代表压痕")
    return entries(db, code)


def issue(db, code, user):
    draft_binder(db, code)
    current = entries(db, code)
    if not current:
        raise HTTPException(409, "空册不能签发，至少纳入一版")
    for entry in current:
        plate = plate_by_code(db, entry["plate_code"], lock=True)
        if entry["revision"] != plate["measurement_revision"]:
            raise HTTPException(409, f"{entry['plate_code']} 有新取样，请更新旧代表后再签发")
        if entry["label"] is None:
            raise HTTPException(409, f"{entry['plate_code']} 的簇已失效，请重新选样入册")
    freeze_snapshots(db, code)
    db.execute(
        """UPDATE binders SET state = 'issued', issued_by = %s, issued_at = CURRENT_TIMESTAMP
           WHERE code = %s""", (user, code),
    )
    return binder_by_code(db, code)
