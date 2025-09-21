from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.crud import get_job, update_job_status
from backend.schemas import JobStatusRead

router = APIRouter()

@router.get("/status/{job_id}", response_model=JobStatusRead)
def get_job_status(job_id: str, db: Session = Depends(get_db)):
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    import json
    result_path = job.result_path
    if job.result_path and job.job_type == "transcode":
        try:
            result_path = json.loads(job.result_path)
        except Exception:
            pass
    return JobStatusRead(
        id=job.id,
        status=job.status,
        result_path=result_path,
        job_type=job.job_type,
        created_at=str(job.created_at),
        finished_at=str(job.finished_at) if job.finished_at else None
    )

@router.get("/result/{job_id}")
def get_job_result(job_id: str, db: Session = Depends(get_db)):
    job = get_job(db, job_id)
    if not job or not job.result_path:
        raise HTTPException(status_code=404, detail="Result not found")
    import json
    result_path = job.result_path
    if job.result_path and job.job_type == "transcode":
        try:
            result_path = json.loads(job.result_path)
        except Exception:
            pass
    return {"result_path": result_path}
