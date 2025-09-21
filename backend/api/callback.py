from fastapi import APIRouter, Request, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.crud import create_video, create_trimmed_video, create_overlay, create_watermark, create_video_version
from backend.schemas import MetadataCallback, TrimCallback, OverlayCallback, WatermarkCallback, TranscodeCallback

router = APIRouter()

@router.post("/job_callback")
async def job_callback(request: Request, db: Session = Depends(get_db)):
    data = await request.json()
    job_type = data.get("job_type")
    job_id = data.get("job_id")

    from backend.crud import create_job, update_job_status
    if job_id:
        result_path = data.get("output_path") or data.get("outputs")
        if isinstance(result_path, dict):
            for k, v in result_path.items():
                if isinstance(v, str):
                    result_path[k] = v.replace("\\", "/")
            import json
            result_path = json.dumps(result_path)
        update_job_status(db, job_id=job_id, status="finished", result_path=result_path)

    if job_type == "metadata":
        payload = MetadataCallback(**data)
        video = create_video(db, filename=payload.filename, duration=payload.duration, size=payload.size)
        return {"video_id": video.id, "filename": payload.filename, "duration": payload.duration, "size": payload.size}

    elif job_type == "trim":
        payload = TrimCallback(**data)
        trimmed = create_trimmed_video(db, video_id=payload.video_id, filename=payload.output_path, start_time=payload.start_time, end_time=payload.end_time, duration=payload.end_time - payload.start_time)
        return {"trimmed_video_id": trimmed.id, "output_path": payload.output_path}

    elif job_type == "overlay":
        payload = OverlayCallback(**data)
        overlay = create_overlay(db, video_id=payload.video_id, type=payload.overlay_type, content=payload.content, position=payload.position, start_time=payload.start_time, end_time=payload.end_time, language=payload.language, config=payload.config)
        return {"overlay_id": overlay.id, "output_path": payload.output_path}

    elif job_type == "watermark":
        payload = WatermarkCallback(**data)
        watermark = create_watermark(db, video_id=payload.video_id, image_path=payload.image_path, position=payload.position)
        return {"watermark_id": watermark.id, "output_path": payload.output_path}

    elif job_type == "transcode":
        payload = TranscodeCallback(**data)
        version_ids = []
        for quality, file_path in payload.outputs.items():
            version = create_video_version(db, video_id=payload.video_id, quality=quality, file_path=file_path)
            version_ids.append(version.id)
        return {"video_id": payload.video_id, "version_ids": version_ids}

    else:
        raise HTTPException(status_code=400, detail="Unknown job type")
