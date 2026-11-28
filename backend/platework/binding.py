from fastapi import HTTPException

from platework.models import BinderState
from platework.sampling import plate_by_code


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
    return db.all(
        """SELECT e.*, p.title, p.rack, p.width_mm, p.height_mm, p.measurement_revision,
                  i.depth_um, i.lateral_mm, i.pin_mm, i.paper, g.label, g.reach
           FROM binder_entries e JOIN plates p ON p.code = e.plate_code
           JOIN impressions i ON i.plate_code = e.plate_code AND i.code = e.sample_code
           JOIN print_groups g ON g.plate_code = e.plate_code
                 AND g.sample_code = e.sample_code AND g.revision = e.revision
           WHERE e.binder_code = %s ORDER BY e.plate_code""",
        (code,),
    )


def reserve(db, code, form):
    draft_binder(db, code)
    plate = plate_by_code(db, form.plate_code, lock=True)
    if plate["measurement_revision"] != form.revision:
        raise HTTPException(409, "取样记录已变化，请重算当前版密度")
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
    db.execute(
        """UPDATE binders SET state = 'issued', issued_by = %s, issued_at = CURRENT_TIMESTAMP
           WHERE code = %s""", (user, code),
    )
    return binder_by_code(db, code)
