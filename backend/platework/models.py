from enum import StrEnum


class PaperKind(StrEnum):
    COTTON = "cotton"
    RAG = "rag"


class BinderState(StrEnum):
    DRAFT = "draft"
    ISSUED = "issued"


FEATURES = ("depth_um", "lateral_mm", "pin_mm")
# Physical tolerances, held fixed across fixtures and newly recorded samples.
SCALES = (60.0, 0.48, 0.36)
MIN_SAMPLES = 3
MAX_REACH = 0.8
