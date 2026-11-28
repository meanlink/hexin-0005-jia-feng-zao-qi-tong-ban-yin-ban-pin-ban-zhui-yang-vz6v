from datetime import date
from typing import Annotated

from pydantic import BaseModel, Field

from platework.models import PaperKind

Code = Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9-]{1,19}$")]


class PlateForm(BaseModel):
    code: Code
    title: str = Field(min_length=2, max_length=100)
    rack: str = Field(min_length=1, max_length=40)
    width_mm: float = Field(ge=20, le=650, allow_inf_nan=False)
    height_mm: float = Field(ge=20, le=650, allow_inf_nan=False)


class ImpressionForm(BaseModel):
    code: Code
    depth_um: float = Field(ge=20, le=900, allow_inf_nan=False)
    lateral_mm: float = Field(ge=-10, le=10, allow_inf_nan=False)
    pin_mm: float = Field(ge=-10, le=10, allow_inf_nan=False)
    paper: PaperKind


class BinderForm(BaseModel):
    code: Code
    title: str = Field(min_length=2, max_length=100)
    shift_date: date


class EntryForm(BaseModel):
    plate_code: Code
    sample_code: Code
    revision: int = Field(ge=1)
    note: str = Field(min_length=2, max_length=200)


class ReassignForm(BaseModel):
    to_plate: Code
    request_id: str | None = Field(default=None, max_length=80)
