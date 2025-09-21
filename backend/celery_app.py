from celery import Celery
import os

broker_url = os.getenv("REDIS_BROKER_URL", "redis://localhost:6379/0")
celery_app = Celery("video_tasks", broker=broker_url)

# Only task signatures here, no implementation
metadata_task = celery_app.signature("celery_worker.process_metadata")
trim_task = celery_app.signature("celery_worker.process_trim")
overlay_task = celery_app.signature("celery_worker.process_overlay")
watermark_task = celery_app.signature("celery_worker.process_watermark")
transcode_task = celery_app.signature("celery_worker.process_transcode")
