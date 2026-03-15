import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session

from src.config import settings

logger = logging.getLogger("taganrog-api")

engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def get_db() -> Session:
    """Database session dependency"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_media_table():
    """Ensure initiative_media table exists"""
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS initiative_media (
                id SERIAL PRIMARY KEY,
                initiative_id INT NOT NULL REFERENCES initiatives(id) ON DELETE CASCADE,
                file_path TEXT NOT NULL,
                media_type VARCHAR(100) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_initiative_media_initiative_id
            ON initiative_media (initiative_id);
        """))


# Initialize media table on startup
ensure_media_table()