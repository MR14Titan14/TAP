import math
import struct
import wave
from pathlib import Path
from sqlalchemy.orm import Session
from .models import Track

SAMPLE_TRACKS = [
    {
        "filename": "midnight_pulse.wav",
        "title": "Midnight Pulse",
        "artist": "Synthwave Lab",
        "album": "Night Drive",
        "genre": "Synthwave",
        "rating": 5,
        "duration_sec": 4,
        "notes": "Отличный трек для ночного кодинга, чистый бас.",
        "freqs": [220.0, 277.18, 329.63],
    },
    {
        "filename": "morning_coffee.wav",
        "title": "Morning Coffee",
        "artist": "Lo-Fi Beats",
        "album": "Warm Tape",
        "genre": "Lo-Fi",
        "rating": 4,
        "duration_sec": 3,
        "notes": "Спокойный фон для учебы и чтения документации.",
        "freqs": [261.63, 329.63, 392.0],
    },
    {
        "filename": "deep_focus.wav",
        "title": "Deep Focus",
        "artist": "Ambient Works",
        "album": "Static Clouds",
        "genre": "Ambient",
        "rating": 5,
        "duration_sec": 5,
        "notes": "Любимый трек для глубокой концентрации.",
        "freqs": [196.0, 246.94, 293.66],
    },
]


def generate_wav(path: Path, freqs: list[float], duration_sec: int = 3, rate: int = 22050) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n_samples = duration_sec * rate
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for i in range(n_samples):
            t = i / rate
            envelope = min(1.0, t * 4.0) * min(1.0, (duration_sec - t) * 4.0)
            val = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
            sample = int(max(-1.0, min(1.0, val * 0.45 * envelope)) * 32767)
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    return duration_sec


def seed_initial_tracks(db: Session, media_dir: Path) -> None:
    if db.query(Track).count() > 0:
        return
    for item in SAMPLE_TRACKS:
        file_path = media_dir / item["filename"]
        dur = generate_wav(file_path, item["freqs"], duration_sec=item["duration_sec"])
        track = Track(
            title=item["title"],
            artist=item["artist"],
            album=item["album"],
            genre=item["genre"],
            rating=item["rating"],
            notes=item["notes"],
            file_path=item["filename"],
            duration_sec=dur,
        )
        db.add(track)
    db.commit()
