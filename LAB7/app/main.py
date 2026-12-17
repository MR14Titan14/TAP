from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import mimetypes
import os
import re
import uuid
import wave
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import or_
from sqlalchemy.orm import Session

from .database import Base, SessionLocal, engine, get_db
from .models import Track
from .seed import seed_initial_tracks

BASE_DIR = Path(__file__).resolve().parent.parent
MEDIA_DIR = Path(os.getenv("MEDIA_DIR", str(BASE_DIR / "media" / "audio")))
TEMPLATES_DIR = Path(os.getenv("TEMPLATES_DIR", "/app/templates"))
HTTP_LOG_DIR = Path(os.getenv("HTTP_LOG_DIR", "/var/log/audiostream"))
HTTP_LOG_FILE = Path(os.getenv("HTTP_LOG_FILE", str(HTTP_LOG_DIR / "access.log")))
APP_ENV = os.getenv("APP_ENV", "local")
ALLOWED_EXTS = {".wav", ".mp3", ".ogg", ".flac", ".m4a"}
MSK_TZ = timezone(timedelta(hours=3))

SORT_OPTIONS = {
    "rating_desc": (Track.rating.desc(), Track.created_at.desc()),
    "title_asc": (Track.title.asc(), Track.id.asc()),
    "duration_desc": (Track.duration_sec.desc(), Track.title.asc()),
    "duration_asc": (Track.duration_sec.asc(), Track.title.asc()),
}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    HTTP_LOG_DIR.mkdir(parents=True, exist_ok=True)
    HTTP_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_tracks(db, MEDIA_DIR)
    finally:
        db.close()
    yield


app = FastAPI(title="AudioStream — Локальный аудио-стриминг", lifespan=lifespan)
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
templates.env.auto_reload = True
templates.env.cache = None


@app.middleware("http")
async def log_http_connections(request: Request, call_next):
    timestamp = datetime.now(MSK_TZ).isoformat(timespec="seconds")
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        client_ip = forwarded.split(",")[0].strip()
    elif request.client:
        client_ip = request.client.host
    else:
        client_ip = "-"

    response = await call_next(request)

    if request.url.path != "/health":
        HTTP_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with HTTP_LOG_FILE.open("a", encoding="utf-8") as log_fh:
            log_fh.write(f"{timestamp} {client_ip} {request.method} {request.url.path} {response.status_code}\n")
    return response


@app.get("/health")
def health():
    return {"status": "ok", "env": APP_ENV}


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    q: str = Query(default="", description="Поиск по названию, исполнителю, альбому"),
    genre: str = Query(default="", description="Фильтр по жанру"),
    min_rating: Optional[str] = Query(default="", description="Минимальная оценка"),
    sort: str = Query(default="rating_desc", description="Сортировка каталога"),
    db: Session = Depends(get_db),
):
    query = db.query(Track)
    q_clean = q.strip()
    if q_clean:
        pattern = f"%{q_clean}%"
        query = query.filter(
            or_(
                Track.title.ilike(pattern),
                Track.artist.ilike(pattern),
                Track.album.ilike(pattern),
                Track.notes.ilike(pattern),
            )
        )
    if genre.strip():
        query = query.filter(Track.genre == genre.strip())
    min_rating_int: Optional[int] = None
    if min_rating and min_rating.isdigit():
        min_rating_int = int(min_rating)
        query = query.filter(Track.rating >= min_rating_int)

    selected_sort = sort if sort in SORT_OPTIONS else "rating_desc"
    tracks = query.order_by(*SORT_OPTIONS[selected_sort]).all()
    all_genres = [
        row[0]
        for row in db.query(Track.genre).distinct().order_by(Track.genre.asc()).all()
    ]
    total_count = db.query(Track).count()
    avg_rating = (
        round(sum(t.rating for t in tracks) / len(tracks), 2) if tracks else 0.0
    )
    total_duration = sum((t.duration_sec or 0) for t in tracks)

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "tracks": tracks,
            "genres": all_genres,
            "q": q_clean,
            "selected_genre": genre.strip(),
            "min_rating": min_rating_int,
            "selected_sort": selected_sort,
            "total_count": total_count,
            "shown_count": len(tracks),
            "avg_rating": avg_rating,
            "total_duration": total_duration,
            "app_env": APP_ENV,
        },
    )


@app.post("/tracks/upload")
async def upload_track(
    title: str = Form(...),
    artist: str = Form(...),
    album: str = Form("Single"),
    genre: str = Form("Electronic"),
    rating: int = Form(5),
    notes: str = Form(""),
    audio_file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    ext = Path(audio_file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Неподдерживаемый формат ({ext}). Разрешены: {', '.join(sorted(ALLOWED_EXTS))}",
        )
    safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(audio_file.filename).stem)[:40] or "track"
    stored_name = f"{safe_stem}_{uuid.uuid4().hex[:8]}{ext}"
    dest = MEDIA_DIR / stored_name

    content = await audio_file.read()
    dest.write_bytes(content)

    duration_sec = 0
    if ext == ".wav":
        try:
            with wave.open(str(dest), "r") as wf:
                duration_sec = int(wf.getnframes() / max(1, wf.getframerate()))
        except Exception:
            duration_sec = 0

    clamped_rating = max(1, min(5, rating))
    track = Track(
        title=title.strip(),
        artist=artist.strip(),
        album=(album.strip() or "Single"),
        genre=(genre.strip() or "Electronic"),
        rating=clamped_rating,
        notes=notes.strip(),
        file_path=stored_name,
        duration_sec=duration_sec,
    )
    db.add(track)
    db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.get("/stream/{track_id}")
def stream_track(track_id: int, db: Session = Depends(get_db)):
    track = db.query(Track).filter(Track.id == track_id).first()
    if not track:
        raise HTTPException(status_code=404, detail="Трек не найден")
    file_path = MEDIA_DIR / track.file_path
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Аудиофайл отсутствует в хранилище")
    media_type, _ = mimetypes.guess_type(str(file_path))
    return FileResponse(path=str(file_path), media_type=media_type or "audio/mpeg", filename=track.file_path)


@app.post("/tracks/{track_id}/update")
def update_track(
    track_id: int,
    rating: int = Form(...),
    notes: str = Form(""),
    db: Session = Depends(get_db),
):
    track = db.query(Track).filter(Track.id == track_id).first()
    if not track:
        raise HTTPException(status_code=404, detail="Трек не найден")
    track.rating = max(1, min(5, rating))
    track.notes = notes.strip()
    db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.post("/tracks/{track_id}/delete")
def delete_track(track_id: int, db: Session = Depends(get_db)):
    track = db.query(Track).filter(Track.id == track_id).first()
    if not track:
        raise HTTPException(status_code=404, detail="Трек не найден")
    file_path = MEDIA_DIR / track.file_path
    db.delete(track)
    db.commit()
    if file_path.is_file():
        file_path.unlink(missing_ok=True)
    return RedirectResponse(url="/", status_code=303)


@app.get("/api/tracks")
def api_tracks(db: Session = Depends(get_db)):
    tracks = db.query(Track).order_by(Track.id.asc()).all()
    return [
        {
            "id": t.id,
            "title": t.title,
            "artist": t.artist,
            "album": t.album,
            "genre": t.genre,
            "rating": t.rating,
            "notes": t.notes,
            "file_path": t.file_path,
            "duration_sec": t.duration_sec,
            "stream_url": f"/stream/{t.id}",
        }
        for t in tracks
    ]
