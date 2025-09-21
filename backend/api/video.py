from fastapi import APIRouter, UploadFile, File, Depends, Request, HTTPException, Form
from fastapi import Body
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.crud import create_video, get_videos
from backend.celery_app import metadata_task
from backend.schemas import VideoRead, VideoListRead, TrimRequest
from backend.models import Video
import os
import uuid
import json

router = APIRouter()

from dotenv import load_dotenv
load_dotenv()
MEDIA_DIR = os.getenv("MEDIA_DIR", "media")
DEFAULT_CALLBACK_URL = os.getenv("CALLBACK_URL", "http://localhost:8000/job_callback")

@router.post("/upload", response_model=dict)
async def upload_video(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Upload a video file.
    Stores the uploaded video in the media directory, enqueues a metadata extraction job, and returns a job_id for tracking.
    """
    job_id = uuid.uuid4().hex
    unique_filename = f"{job_id}_{file.filename}"
    file_path = os.path.join(MEDIA_DIR, unique_filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())
    async_result = metadata_task.apply_async(args=[file_path], kwargs={"callback_url": DEFAULT_CALLBACK_URL, "filename": unique_filename, "job_id": job_id})
    from backend.crud import create_job
    create_job(db, job_id, None, "pending", "metadata", None)
    return {"job_id": job_id}

@router.get("/videos", response_model=VideoListRead)
def list_videos(db: Session = Depends(get_db)):
    """
    List all uploaded videos with metadata.
    Returns a list of videos with id, filename, duration, size, and upload time.
    """
    videos = get_videos(db)
    return VideoListRead(videos=[
        VideoRead(
            id=v.id,
            filename=v.filename,
            duration=v.duration,
            size=v.size,
            upload_time=str(v.upload_time)
        ) for v in videos
    ])

@router.post("/trim")
def trim_video_api(request: TrimRequest, db: Session = Depends(get_db)):
    """
    Trim a video by specifying start and end times.
    Creates a trimmed video segment, enqueues a trim job, and returns a job_id for tracking.
    """
    video = db.query(Video).filter(Video.id == request.video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    input_path = os.path.join(MEDIA_DIR, video.filename)
    job_id = uuid.uuid4().hex
    output_filename = f"trimmed_{job_id}_{video.filename}"
    output_path = os.path.join(MEDIA_DIR, output_filename)
    from backend.celery_app import trim_task
    trim_task.apply_async(args=[input_path, output_path, request.start_time, request.end_time], kwargs={"callback_url": DEFAULT_CALLBACK_URL, "video_id": video.id, "job_id": job_id})
    from backend.crud import create_job
    create_job(db, job_id, video.id, "pending", "trim", None)
    return {"job_id": job_id}

@router.post("/overlay")
async def add_overlay_api(
    video_id: int = Form(...),
    overlays: UploadFile = File(...),
    db: Session = Depends(get_db),
    files: list[UploadFile] = File(None)
):
    """
    Add overlays (text, image, video) to a video.
    Accepts overlays as a JSON file upload and optional files for image/video overlays. Supports batch overlays with config for position, scale, opacity, etc. Enqueues an overlay job and returns a job_id for tracking.
    """
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    input_path = os.path.join(MEDIA_DIR, video.filename)
    job_id = uuid.uuid4().hex
    output_filename = f"overlay_{job_id}_{video.filename}"
    output_path = os.path.join(MEDIA_DIR, output_filename)
    from backend.celery_app import overlay_task

    try:
        overlays_bytes = await overlays.read()
        overlays_list = json.loads(overlays_bytes.decode())
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid overlays JSON file")

    file_index = 0
    delete_files = []
    for overlay in overlays_list:
        if overlay["type"] in ["image", "video"]:
            if files and file_index < len(files):
                overlay_file = files[file_index]
                overlay_content_filename = f"overlay_{job_id}_{overlay_file.filename}"
                overlay_content_path = os.path.join(MEDIA_DIR, overlay_content_filename)
                with open(overlay_content_path, "wb") as f:
                    f.write(await overlay_file.read())
                overlay["content"] = overlay_content_path
                delete_files.append(overlay_content_path)
                file_index += 1

    overlay_task.apply_async(
        args=[input_path, output_path, overlays_list],
        kwargs={"callback_url": DEFAULT_CALLBACK_URL, "video_id": video.id, "delete_overlay_files": delete_files, "job_id": job_id}
    )
    from backend.crud import create_job
    create_job(db, job_id, video.id, "pending", "overlay", None)
    return {"job_id": job_id}


@router.post("/watermark")
async def add_watermark_api(
    video_id: int = Form(...),
    position: str = Form(...),
    image_file: UploadFile = File(...),
    config: str = Form(None),
    db: Session = Depends(get_db)
):
    """
    Add a watermark image to a video.
    Accepts watermark image and config (width, height, opacity, etc.), enqueues a watermark job, and returns a job_id for tracking.
    """
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    input_path = os.path.join(MEDIA_DIR, video.filename)
    job_id = uuid.uuid4().hex
    output_filename = f"watermark_{job_id}_{video.filename}"
    output_path = os.path.join(MEDIA_DIR, output_filename)
    job_id = uuid.uuid4().hex
    from backend.celery_app import watermark_task
    watermark_image_filename = f"watermark_{job_id}_{image_file.filename}"
    watermark_image_path = os.path.join(MEDIA_DIR, watermark_image_filename)
    with open(watermark_image_path, "wb") as f:
        f.write(await image_file.read())
    import json
    config_dict = None
    if config:
        try:
            config_dict = json.loads(config)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid config JSON")
    watermark_task.apply_async(
        args=[input_path, output_path, watermark_image_path, position],
        kwargs={"callback_url": DEFAULT_CALLBACK_URL, "video_id": video.id, "delete_watermark_file": watermark_image_path, "job_id": job_id, "config": config_dict}
    )
    from backend.crud import create_job
    create_job(db, job_id, video.id, "pending", "watermark", None)
    return {"job_id": job_id}

@router.post("/transcode")
def transcode_api(video_id: int, db: Session = Depends(get_db)):
    """
    Transcode a video to multiple qualities (1080p, 720p, 480p).
    Preserves aspect ratio and pads as needed. Enqueues a transcode job and returns a job_id for tracking.
    """
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    input_path = os.path.join(MEDIA_DIR, video.filename)
    output_dir = MEDIA_DIR
    qualities = ["1080p", "720p", "480p"]
    job_id = uuid.uuid4().hex
    from backend.celery_app import transcode_task
    transcode_task.apply_async(args=[input_path, output_dir, qualities], kwargs={"callback_url": DEFAULT_CALLBACK_URL, "video_id": video.id, "job_id": job_id})
    from backend.crud import create_job
    create_job(db, job_id, video.id, "pending", "transcode", None)
    return {"job_id": job_id}
