CREATE TABLE IF NOT EXISTS plates (
    code VARCHAR(20) PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    rack VARCHAR(40) NOT NULL,
    width_mm DOUBLE PRECISION NOT NULL CHECK (width_mm > 0),
    height_mm DOUBLE PRECISION NOT NULL CHECK (height_mm > 0),
    measurement_revision INTEGER NOT NULL DEFAULT 0 CHECK (measurement_revision >= 0)
);

CREATE TABLE IF NOT EXISTS impressions (
    plate_code VARCHAR(20) REFERENCES plates(code) NOT NULL,
    code VARCHAR(20) NOT NULL,
    depth_um DOUBLE PRECISION NOT NULL CHECK (depth_um BETWEEN 20 AND 900),
    lateral_mm DOUBLE PRECISION NOT NULL CHECK (lateral_mm BETWEEN -10 AND 10),
    pin_mm DOUBLE PRECISION NOT NULL CHECK (pin_mm BETWEEN -10 AND 10),
    paper VARCHAR(20) NOT NULL CHECK (paper IN ('cotton', 'rag')),
    PRIMARY KEY (plate_code, code)
);

CREATE TABLE IF NOT EXISTS print_groups (
    plate_code VARCHAR(20) NOT NULL,
    sample_code VARCHAR(20) NOT NULL,
    revision INTEGER NOT NULL CHECK (revision > 0),
    label INTEGER NOT NULL CHECK (label >= -1),
    reach DOUBLE PRECISION CHECK (reach >= 0),
    order_index INTEGER NOT NULL CHECK (order_index >= 0),
    PRIMARY KEY (plate_code, sample_code, revision),
    UNIQUE (plate_code, revision, order_index),
    FOREIGN KEY (plate_code, sample_code) REFERENCES impressions(plate_code, code)
);

CREATE TABLE IF NOT EXISTS binders (
    code VARCHAR(20) PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    shift_date DATE NOT NULL,
    state VARCHAR(12) NOT NULL DEFAULT 'draft' CHECK (state IN ('draft', 'issued')),
    issued_by VARCHAR(120),
    issued_at TIMESTAMPTZ,
    CHECK (
        (state = 'draft' AND issued_by IS NULL AND issued_at IS NULL) OR
        (state = 'issued' AND issued_by IS NOT NULL AND issued_at IS NOT NULL)
    )
);

CREATE TABLE IF NOT EXISTS binder_entries (
    binder_code VARCHAR(20) NOT NULL REFERENCES binders(code),
    plate_code VARCHAR(20) NOT NULL,
    sample_code VARCHAR(20) NOT NULL,
    revision INTEGER NOT NULL,
    note VARCHAR(200) NOT NULL,
    PRIMARY KEY (binder_code, plate_code),
    FOREIGN KEY (plate_code, sample_code, revision) REFERENCES print_groups(plate_code, sample_code, revision)
);
