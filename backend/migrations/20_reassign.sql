ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_title VARCHAR(100);
ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_rack VARCHAR(40);
ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_width_mm DOUBLE PRECISION;
ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_height_mm DOUBLE PRECISION;
ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_depth_um DOUBLE PRECISION;
ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_lateral_mm DOUBLE PRECISION;
ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_pin_mm DOUBLE PRECISION;
ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_paper VARCHAR(20);
ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_label INTEGER;
ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_reach DOUBLE PRECISION;
ALTER TABLE binder_entries ADD COLUMN IF NOT EXISTS snap_cluster_revision INTEGER;

ALTER TABLE binder_entries DROP CONSTRAINT IF EXISTS binder_entries_plate_code_sample_code_revision_fkey;

UPDATE binder_entries e
SET snap_title = p.title, snap_rack = p.rack,
    snap_width_mm = p.width_mm, snap_height_mm = p.height_mm,
    snap_depth_um = i.depth_um, snap_lateral_mm = i.lateral_mm,
    snap_pin_mm = i.pin_mm, snap_paper = i.paper,
    snap_label = g.label, snap_reach = g.reach,
    snap_cluster_revision = e.revision
FROM plates p, impressions i, print_groups g
WHERE p.code = e.plate_code
  AND i.plate_code = e.plate_code AND i.code = e.sample_code
  AND g.plate_code = e.plate_code AND g.sample_code = e.sample_code
  AND g.revision = e.revision
  AND e.snap_depth_um IS NULL;

CREATE TABLE IF NOT EXISTS impression_transfers (
    id BIGSERIAL PRIMARY KEY,
    intent_key VARCHAR(80),
    sample_code VARCHAR(20) NOT NULL,
    from_plate VARCHAR(20) NOT NULL REFERENCES plates(code),
    to_plate VARCHAR(20) NOT NULL REFERENCES plates(code),
    from_revision INTEGER NOT NULL CHECK (from_revision > 0),
    to_revision INTEGER NOT NULL CHECK (to_revision > 0),
    actor VARCHAR(150) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (from_plate <> to_plate)
);

CREATE UNIQUE INDEX IF NOT EXISTS impression_transfers_intent
    ON impression_transfers(intent_key) WHERE intent_key IS NOT NULL;
