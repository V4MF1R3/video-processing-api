# Video Processing API

A FastAPI-based backend for asynchronous video processing with Celery, Redis, and Postgres. Supports upload, trim, overlay, watermark, and transcode operations using ffmpeg.

## Features
- Upload videos
- Trim videos
- Add overlays (text, image, video) with config
- Add watermarks with config
- Transcode videos to multiple qualities
- Asynchronous job queue with Celery
- Job status and result endpoints
- Dockerized deployment

## Quick Start

### 1. Build and Run with Docker Compose
```sh
docker-compose up --build
```

- API: http://localhost:8000
- Redis: localhost:6379
- Postgres: localhost:5432
- Media files: `./media` directory

### 2. API Documentation
Visit [http://localhost:8000/docs](http://localhost:8000/docs) for interactive OpenAPI docs.

### 3. Environment Variables
Configure `.env` for database, broker, and media directory settings.

### 4. Endpoints Overview
- `POST /upload` — Upload a video file
- `GET /videos` — List uploaded videos
- `POST /trim` — Trim a video
- `POST /overlay` — Add overlays (batch, config)
- `POST /watermark` — Add watermark (config)
- `POST /transcode` — Transcode video to multiple qualities
- `GET /status/{job_id}` — Get job status
- `GET /result/{job_id}` — Get job result

### 5. Celery Worker
Celery runs in a separate container and processes jobs asynchronously.

### 6. Database Migrations
Use Alembic for schema migrations:
```sh
alembic upgrade head
```

## Test Cases (API Examples)

You can use the provided `test_cases.postman_collection.json` with Postman, or test endpoints manually:

### Upload Video
```
POST /upload
Form-data: file=<your_video.mp4>
```


### Trim Video
```
POST /trim
Body (JSON):
{
	"video_id": <video_id>,
	"start_time": 10,
	"end_time": 20
}
```
*Replace `<video_id>` with the actual ID returned from the upload endpoint.*


### Overlay (Batch)
```
POST /overlay
Form-data:
	video_id: <video_id>
	overlays: <overlays.json>
	files: <Image Overlay.png>
	files: <B-roll 1.mp4>
```
*Replace `<video_id>` with the actual ID returned from the upload endpoint.*


### Watermark
```
POST /watermark
Form-data:
	video_id: <video_id>
	position: 10:10
	image_file: <Image Overlay.png>
	config: {"width": 200, "height": 100}
```
*Replace `<video_id>` with the actual ID returned from the upload endpoint.*


### Transcode
```
POST /transcode?video_id=<video_id>
```
*Replace `<video_id>` with the actual ID returned from the upload endpoint.*

### Job Status
```
GET /status/<job_id>
```

### Download Processed Video
```
GET /result/<job_id>
```

See the Postman collection for more details and example payloads.
