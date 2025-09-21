from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Video(Base):
    __tablename__ = "videos"
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    duration = Column(Float)  # seconds
    size = Column(Integer)    # bytes
    upload_time = Column(DateTime(timezone=True), server_default=func.now())
    trimmed_videos = relationship("TrimmedVideo", back_populates="original_video")
    versions = relationship("VideoVersion", back_populates="video")

class TrimmedVideo(Base):
    __tablename__ = "trimmed_videos"
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id"))
    filename = Column(String, nullable=False)
    start_time = Column(Float)
    end_time = Column(Float)
    duration = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    original_video = relationship("Video", back_populates="trimmed_videos")

class Overlay(Base):
    __tablename__ = "overlays"
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id"))
    type = Column(String)  # text, image, video
    content = Column(Text) # text or file path
    position = Column(String)  # e.g., "top-left"
    start_time = Column(Float)
    end_time = Column(Float)
    language = Column(String, nullable=True)  # for text overlays
    config = Column(Text, nullable=True)      # extra config (JSON)

class Watermark(Base):
    __tablename__ = "watermarks"
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id"))
    image_path = Column(String)
    position = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Job(Base):
    __tablename__ = "jobs"
    id = Column(String, primary_key=True, index=True)  # UUID
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=True)
    status = Column(String)  # pending, processing, done, failed
    result_path = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    finished_at = Column(DateTime(timezone=True), nullable=True)
    job_type = Column(String)  # upload, trim, overlay, watermark, transcode

class VideoVersion(Base):
    __tablename__ = "video_versions"
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id"))
    quality = Column(String)  # 1080p, 720p, 480p
    file_path = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    video = relationship("Video", back_populates="versions")