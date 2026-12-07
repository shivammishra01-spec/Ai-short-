import os
import tempfile
import zipfile
import subprocess
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

app = FastAPI(title="AI Shorts Maker API", version="1.0.0")

# For initial testing only. Later, replace "*" with your deployed website domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"status": "ok", "message": "AI Shorts Maker backend is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/api/split")
async def split_video(
    video: UploadFile = File(...),
    duration: int = Form(30),
    count: int = Form(3),
):
    if not video.filename:
        raise HTTPException(400, "Video file is required")
    if duration not in (30, 45, 60):
        raise HTTPException(400, "Duration must be 30, 45, or 60 seconds")
    if count not in (1, 2, 3, 5):
        raise HTTPException(400, "Count must be 1, 2, 3, or 5")
    allowed = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
    suffix = Path(video.filename).suffix.lower()
    if suffix not in allowed:
        raise HTTPException(400, "Supported formats: MP4, MOV, M4V, WEBM, MKV")

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        source = work / f"input{suffix}"
        with source.open("wb") as out:
            while chunk := await video.read(1024 * 1024):
                out.write(chunk)

        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(source)],
            capture_output=True, text=True
        )
        if probe.returncode != 0:
            raise HTTPException(400, "Could not read this video. Try another file.")
        try:
            total = float(probe.stdout.strip())
        except ValueError:
            raise HTTPException(400, "Video duration could not be detected.")
        possible = int(total // duration)
        actual = min(count, possible)
        if actual < 1:
            raise HTTPException(400, f"Video must be at least {duration} seconds long.")

        clips = work / "clips"
        clips.mkdir()
        for i in range(actual):
            start = int(i * (total - duration) / max(1, actual - 1))
            output = clips / f"short-{i+1}.mp4"
            cmd = [
                "ffmpeg", "-y", "-ss", str(start), "-i", str(source),
                "-t", str(duration), "-map", "0:v:0", "-map", "0:a?",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-c:a", "aac", "-movflags", "+faststart", str(output)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0 or not output.exists():
                raise HTTPException(500, "FFmpeg could not create a clip.")

        archive = work / "shorts.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for clip in clips.glob("*.mp4"):
                z.write(clip, arcname=clip.name)

        # FileResponse sends the ZIP before TemporaryDirectory is cleaned up.
        zip_bytes = archive.read_bytes()
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="ai-shorts-clips.zip"'},
        )
