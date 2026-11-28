from fastapi import HTTPException


def plate_by_code(db, code, lock=False):
    query = "SELECT * FROM plates WHERE code = %s"
    row = db.one(query + (" FOR UPDATE" if lock else ""), (code,))
    if not row:
        raise HTTPException(404, "印版编号未登记")
    return row


def plates(db):
    return db.all(
        """SELECT p.*, (SELECT COUNT(*) FROM impressions i WHERE i.plate_code = p.code) AS sample_count
           FROM plates p ORDER BY p.code"""
    )


def impressions(db, code):
    return db.all("SELECT * FROM impressions WHERE plate_code = %s ORDER BY code", (code,))


def add_plate(db, form):
    values = (form.code, form.title, form.rack, form.width_mm, form.height_mm)
    inserted = db.execute(
        """INSERT INTO plates (code, title, rack, width_mm, height_mm)
           VALUES (%s, %s, %s, %s, %s) ON CONFLICT (code) DO NOTHING""", values,
    )
    if not inserted:
        raise HTTPException(409, "印版编号已存在")
    return plate_by_code(db, form.code)


def add_sample(db, plate_code, form):
    plate_by_code(db, plate_code, lock=True)
    inserted = db.execute(
        """INSERT INTO impressions (plate_code, code, depth_um, lateral_mm, pin_mm, paper)
           VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (plate_code, code) DO NOTHING""",
        (plate_code, form.code, form.depth_um, form.lateral_mm, form.pin_mm, form.paper),
    )
    if not inserted:
        raise HTTPException(409, "此版的压痕样号已登记")
    db.execute("UPDATE plates SET measurement_revision = measurement_revision + 1 WHERE code = %s", (plate_code,))
    return plate_by_code(db, plate_code)["measurement_revision"]
