from pydantic import BaseModel
from typing import Optional, List, Dict

class VideoCreate(BaseModel):
    filename: str
    duration: float
    size: int

class VideoRead(VideoCreate):
    id: int
    upload_time: str

class TrimRequest(BaseModel):
    video_id: int
    start_time: float
    end_time: float

class TrimmedVideoRead(BaseModel):
    id: int
    video_id: int
    filename: str
    start_time: float
    end_time: float
    duration: float
    created_at: str

class OverlayCreate(BaseModel):
    video_id: int
    type: str
    content: str
    position: str
    start_time: float
    end_time: float
    language: Optional[str] = None
    config: Optional[dict] = None

class WatermarkCreate(BaseModel):
    video_id: int
    image_path: str
    position: str

from typing import Union

class JobStatusRead(BaseModel):
    id: str
    status: str
    result_path: Optional[Union[str, dict]] = None
    job_type: str
    created_at: str
    finished_at: Optional[str] = None

class VideoVersionRead(BaseModel):
    id: int
    video_id: int
    quality: str
    file_path: str
    created_at: str

class VideoListRead(BaseModel):
    videos: List[VideoRead]

class MetadataCallback(BaseModel):
    job_type: str
    filename: str
    duration: float
    size: int

class TrimCallback(BaseModel):
    job_type: str
    video_id: int
    output_path: str
    start_time: float
    end_time: float

class OverlayCallback(BaseModel):
    job_type: str
    video_id: int
    output_path: str
    overlay_type: str
    content: str
    position: str
    start_time: float
    end_time: float
    language: Optional[str] = None
    config: Optional[dict] = None

class WatermarkCallback(BaseModel):
    job_type: str
    video_id: int
    output_path: str
    image_path: str
    position: str

class TranscodeCallback(BaseModel):
    job_type: str
    video_id: int
    outputs: Dict[str, str]
