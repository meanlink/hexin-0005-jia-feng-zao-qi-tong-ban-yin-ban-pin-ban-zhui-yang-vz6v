from fastapi import APIRouter, Depends, HTTPException

from infra.auth import access
from infra.db import tx
from infra.queue import enqueue
from platework.binding import add_binder, binder_by_code, binders, entries, issue, remove, reserve
from platework.demo import seed
from platework.grouping import combined_rows, group_job, launch_source
from platework.models import BinderState
from platework.reassign import reassign
from platework.sampling import add_plate, add_sample, plate_by_code, plates
from platework.schemas import BinderForm, EntryForm, ImpressionForm, PlateForm, ReassignForm

router = APIRouter(dependencies=[Depends(access())])
write = access("operator", "admin")
JOBS = {"press-density": group_job}


@router.get("/plates")
def archive():
    with tx() as db:
        return plates(db)


@router.post("/plates", status_code=201, dependencies=[Depends(write)])
def register_plate(form: PlateForm):
    with tx() as db:
        return add_plate(db, form)


@router.get("/plates/{code}/impressions")
def observations(code: str):
    with tx() as db:
        plate = plate_by_code(db, code, lock=True)
        return {"plate": plate, "samples": combined_rows(db, code, plate["measurement_revision"])}


@router.post("/plates/{code}/impressions", status_code=201, dependencies=[Depends(write)])
def observe(code: str, form: ImpressionForm):
    with tx() as db:
        return {"revision": add_sample(db, code, form)}


@router.post("/plates/{code}/density", status_code=202, dependencies=[Depends(write)])
def calculate(code: str):
    with tx() as db:
        payload = launch_source(db, code)
    return {"job_id": enqueue("press-density", payload)}


@router.post("/plates/{code}/impressions/{sample}/reassign")
def reassign_impression(code: str, sample: str, form: ReassignForm, actor=Depends(access("admin"))):
    with tx() as db:
        return reassign(db, code, sample, form.to_plate, actor["email"], form.request_id)


@router.get("/binders")
def binder_index():
    with tx() as db:
        return binders(db)


@router.post("/binders", status_code=201, dependencies=[Depends(write)])
def create_binder(form: BinderForm):
    with tx() as db:
        return add_binder(db, form)


@router.get("/binders/{code}")
def read_binder(code: str):
    with tx() as db:
        return {"binder": binder_by_code(db, code, lock=True), "entries": entries(db, code)}


@router.post("/binders/{code}/entries", status_code=201, dependencies=[Depends(write)])
def bind(code: str, form: EntryForm):
    with tx() as db:
        return reserve(db, code, form)


@router.delete("/binders/{code}/entries/{plate}", dependencies=[Depends(write)])
def unbind(code: str, plate: str):
    with tx() as db:
        return remove(db, code, plate)


@router.post("/binders/{code}/issue")
def finalize(code: str, actor=Depends(access("admin"))):
    with tx() as db:
        return issue(db, code, actor["email"])


@router.get("/handover/{code}")
def handover(code: str):
    with tx() as db:
        binder = binder_by_code(db, code)
        if binder["state"] != BinderState.ISSUED:
            raise HTTPException(409, "拼版册签发后才可交接")
        return {"binder": binder, "entries": entries(db, code)}
