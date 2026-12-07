import tempfile, zipfile, subprocess, socket, ipaddress
from pathlib import Path
from urllib.parse import urlparse, urljoin
import httpx
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

app=FastAPI(title="AI Shorts Maker API",version="1.1.0")
app.add_middleware(CORSMiddleware,allow_origins=["https://shivammishra01-spec.github.io"],allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["*"])
MAX=250*1024*1024
EXTS={".mp4",".mov",".m4v",".webm",".mkv"}

@app.get("/")
def home(): return {"status":"ok"}
@app.get("/health")
def health(): return {"status":"healthy"}

def validate(url):
    p=urlparse(url)
    if p.scheme!="https" or not p.hostname or p.username or p.password:
        raise HTTPException(400,"Use a public HTTPS direct video-file URL.")
    try:
        for item in socket.getaddrinfo(p.hostname,443,type=socket.SOCK_STREAM):
            if not ipaddress.ip_address(item[4][0]).is_global:
                raise HTTPException(400,"Private/local URLs are blocked.")
    except socket.gaierror: raise HTTPException(400,"Video host could not be resolved.")
    ext=Path(p.path).suffix.lower()
    if ext not in EXTS: raise HTTPException(400,"URL must directly point to MP4, MOV, M4V, WEBM or MKV. YouTube watch links are not supported.")
    return ext

def make_zip(src,work,duration,count):
    if duration not in (30,45,60) or count not in (1,2,3,5): raise HTTPException(400,"Invalid duration or clip count.")
    pr=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(src)],capture_output=True,text=True)
    try: total=float(pr.stdout.strip())
    except: raise HTTPException(400,"Could not read video.")
    n=min(count,int(total//duration))
    if n<1: raise HTTPException(400,f"Video must be at least {duration} seconds.")
    clips=work/"clips"; clips.mkdir()
    for i in range(n):
        start=int(i*(total-duration)/max(1,n-1)); out=clips/f"short-{i+1}.mp4"
        r=subprocess.run(["ffmpeg","-y","-ss",str(start),"-i",str(src),"-t",str(duration),"-map","0:v:0","-map","0:a?","-c:v","libx264","-preset","veryfast","-crf","23","-c:a","aac","-movflags","+faststart",str(out)],capture_output=True)
        if r.returncode: raise HTTPException(500,"FFmpeg failed to create clips.")
    archive=work/"shorts.zip"
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        for f in clips.glob("*.mp4"): z.write(f,f.name)
    return Response(archive.read_bytes(),media_type="application/zip",headers={"Content-Disposition":'attachment; filename="ai-shorts-clips.zip"'})

@app.post("/api/split")
async def split(video:UploadFile=File(...),duration:int=Form(30),count:int=Form(3)):
    ext=Path(video.filename or "").suffix.lower()
    if ext not in EXTS: raise HTTPException(400,"Unsupported video format.")
    with tempfile.TemporaryDirectory() as t:
        w=Path(t); src=w/f"input{ext}"; size=0
        with src.open("wb") as out:
            while chunk:=await video.read(1024*1024):
                size+=len(chunk)
                if size>MAX: raise HTTPException(413,"Video limit is 250 MB.")
                out.write(chunk)
        return make_zip(src,w,duration,count)

@app.post("/api/split-url")
async def split_url(url:str=Form(...),duration:int=Form(30),count:int=Form(3)):
    ext=validate(url)
    with tempfile.TemporaryDirectory() as t:
        w=Path(t); src=w/f"input{ext}"; current=url
        async with httpx.AsyncClient(timeout=httpx.Timeout(30,read=120),follow_redirects=False) as c:
            for _ in range(4):
                validate(current)
                async with c.stream("GET",current) as r:
                    if r.status_code in (301,302,303,307,308):
                        loc=r.headers.get("location")
                        if not loc: raise HTTPException(400,"Invalid redirect.")
                        current=urljoin(current,loc); continue
                    if r.status_code!=200: raise HTTPException(400,f"Video source HTTP {r.status_code}.")
                    ct=r.headers.get("content-type","").lower()
                    if not (ct.startswith("video/") or "octet-stream" in ct): raise HTTPException(400,"URL did not return a video file.")
                    size=0
                    with src.open("wb") as out:
                        async for chunk in r.aiter_bytes(1024*1024):
                            size+=len(chunk)
                            if size>MAX: raise HTTPException(413,"Video limit is 250 MB.")
                            out.write(chunk)
                    break
            else: raise HTTPException(400,"Too many redirects.")
        return make_zip(src,w,duration,count)
