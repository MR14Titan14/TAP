from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from .database import Base


class Track(Base):
    __tablename__ = "tracks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    artist = Column(String(150), nullable=False)
    album = Column(String(150), nullable=False, default="Single")
    genre = Column(String(80), nullable=False, default="Electronic")
    rating = Column(Integer, nullable=False, default=5)
    notes = Column(Text, nullable=False, default="")
    file_path = Column(String(300), nullable=False)
    duration_sec = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
