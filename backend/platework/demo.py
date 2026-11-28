from platework.optics import group_signatures

PLATES = [
    ("C-14", "铜版雨廊", "铜柜 2-上", 186, 143),
    ("C-21", "河堤木桩", "铜柜 2-下", 134, 160),
    ("C-35", "山窗夜油", "铜柜 3-左", 202, 156),
]
OFFSETS = [
    (-5, -.03, -.03), (-2, -.01, 0), (0, .02, .01), (3, -.01, .018), (6, .04, .028),
]


def seed(db):
    for plate in PLATES:
        inserted = db.execute(
            """INSERT INTO plates (code, title, rack, width_mm, height_mm)
               VALUES (%s, %s, %s, %s, %s) ON CONFLICT (code) DO NOTHING""", plate,
        )
        if not inserted:
            continue
        code = plate[0]
        rows = []
        if code != "C-35":
            for label, center, paper in [
                ("A", (220, -.54, .14), "cotton"), ("B", (334, .63, -.38), "rag"),
            ]:
                for idx, (depth, lateral, pin) in enumerate(OFFSETS, 1):
                    rows.append((code, f"{label}-{idx:02}", center[0] + depth,
                                 center[1] + lateral, center[2] + pin, paper))
            rows.append((code, "NOISE-01", 740, 5.2, -2.8, "rag"))
        for row in rows:
            db.execute(
                """INSERT INTO impressions (plate_code, code, depth_um, lateral_mm, pin_mm, paper)
                   VALUES (%s, %s, %s, %s, %s, %s)""", row,
            )
        db.execute("UPDATE plates SET measurement_revision = %s WHERE code = %s", (len(rows), code))
    db.execute(
        """INSERT INTO binders (code, title, shift_date) VALUES ('B-26', '浅墨交接', '2026-11-25')
           ON CONFLICT (code) DO NOTHING"""
    )
    archive_added = db.execute(
        """INSERT INTO binders (code, title, shift_date, state, issued_by, issued_at)
           VALUES ('B-22', '前班短样册', '2026-11-22', 'issued', 'binder@demo.test', '2026-11-22T04:30:00Z')
           ON CONFLICT (code) DO NOTHING"""
    )
    if archive_added:
        historic_samples = db.all(
            """SELECT * FROM impressions WHERE plate_code = 'C-21' AND LEFT(code, 2) = 'A-'
               ORDER BY code""",
        )
        for row in group_signatures(historic_samples):
            db.execute(
                """INSERT INTO print_groups (plate_code, sample_code, revision, label, reach, order_index)
                   VALUES ('C-21', %s, 5, %s, %s, %s) ON CONFLICT (plate_code, sample_code, revision) DO NOTHING""",
                (row["sample_code"], row["label"], row["reach"], row["order_index"]),
            )
        db.execute(
            """INSERT INTO binder_entries (binder_code, plate_code, sample_code, revision, note)
               VALUES ('B-22','C-21','A-01',5,'前班棉纸，位移刻度另存原盒')
               ON CONFLICT (binder_code, plate_code) DO NOTHING"""
        )
    return {
        name: db.one(f"SELECT COUNT(*) AS n FROM {name}")["n"]
        for name in ("plates", "impressions", "print_groups", "binders", "binder_entries")
    }
