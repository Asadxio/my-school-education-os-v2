import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.shared.config.settings import config

# Note: In a real app we'd use async engines, but for simplicity here we use sync or assume standard setup.
# Using sync for straightforward Outbox pattern implementation in this milestone.
db_url = config.db_url
if "sqlite" in db_url:
    engine = create_engine(db_url, echo=False)
else:
    engine = create_engine(
        db_url,
        echo=False,
        pool_size=int(os.getenv("DATABASE_POOL_SIZE", "5")),
        max_overflow=int(os.getenv("DATABASE_MAX_OVERFLOW", "5")),
        pool_timeout=int(os.getenv("DATABASE_POOL_TIMEOUT", "30")),
    )
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
