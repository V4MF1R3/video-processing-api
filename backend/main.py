from fastapi import FastAPI
from backend.api.video import router as video_router
from backend.api.job import router as job_router
from backend.api.callback import router as callback_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(video_router)
app.include_router(job_router)
app.include_router(callback_router)
