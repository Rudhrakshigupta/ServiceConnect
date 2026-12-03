import os
import sys
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.config import settings

logger = logging.getLogger("serviceconnect.database")
logging.basicConfig(level=logging.INFO)

is_testing = os.getenv("TESTING") == "1" or "pytest" in sys.modules

if is_testing:
    db_url = "sqlite:///./serviceconnect_test.db"
    connect_args = {"check_same_thread": False}
    engine = create_engine(db_url, echo=False, future=True, connect_args=connect_args)
    logger.info("Test environment detected: using SQLite test database.")
else:
    db_url = settings.get_database_url
    connect_args = {}
    if db_url.startswith("postgresql"):
        connect_args = {"connect_timeout": 2}
    elif db_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}

    try:
        engine = create_engine(
            db_url,
            echo=False,
            future=True,
            connect_args=connect_args,
            pool_pre_ping=True
        )
        with engine.connect() as conn:
            pass
        logger.info(f"Database engine successfully connected using: {db_url.split('@')[-1] if '@' in db_url else db_url}")
    except Exception as e:
        logger.warning(
            f"Unable to connect to primary database at {db_url} ({e}). "
            f"Falling back to local SQLite database (serviceconnect.db) for reliable development and testing."
        )
        db_url = "sqlite:///./serviceconnect.db"
        connect_args = {"check_same_thread": False}
        engine = create_engine(db_url, echo=False, future=True, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependency that provides an independent database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
