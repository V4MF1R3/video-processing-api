from sqlalchemy.orm import Session
from backend.models import Video, TrimmedVideo, Overlay, Watermark, Job, VideoVersion
from datetime import datetime, timezone

def create_video(db: Session, filename: str, duration: float, size: int):
    video = Video(filename=filename, duration=duration, size=size)
    db.add(video)
    db.commit()
    db.refresh(video)
    return video

def get_videos(db: Session):
    return db.query(Video).all()

def create_trimmed_video(db: Session, video_id: int, filename: str, start_time: float, end_time: float, duration: float):
    trimmed = TrimmedVideo(video_id=video_id, filename=filename, start_time=start_time, end_time=end_time, duration=duration)
    db.add(trimmed)
    db.commit()
    db.refresh(trimmed)
    return trimmed

def create_overlay(db: Session, video_id: int, type: str, content: str, position: str, start_time: float, end_time: float, language=None, config=None):
    overlay = Overlay(video_id=video_id, type=type, content=content, position=position, start_time=start_time, end_time=end_time, language=language, config=config)
    db.add(overlay)
    db.commit()
    db.refresh(overlay)
    return overlay

def create_watermark(db: Session, video_id: int, image_path: str, position: str):
    watermark = Watermark(video_id=video_id, image_path=image_path, position=position)
    db.add(watermark)
    db.commit()
    db.refresh(watermark)
    return watermark

def create_job(db: Session, job_id: str, video_id: int, status: str, job_type: str, result_path=None):
    job = Job(id=job_id, video_id=video_id, status=status, job_type=job_type, result_path=result_path)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job

def update_job_status(db: Session, job_id: str, status: str, result_path=None):
    job = db.query(Job).filter(Job.id == job_id).first()
    if job:
        job.status = status
        if result_path is not None:
            job.result_path = result_path
        if status == "finished":
            job.finished_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(job)
    return job

def get_job(db: Session, job_id: str):
    return db.query(Job).filter(Job.id == job_id).first()

def create_video_version(db: Session, video_id: int, quality: str, file_path: str):
    version = VideoVersion(video_id=video_id, quality=quality, file_path=file_path)
    db.add(version)
    db.commit()
    db.refresh(version)
    return version

def get_video_versions(db: Session, video_id: int):
    return db.query(VideoVersion).filter(VideoVersion.video_id == video_id).all()
