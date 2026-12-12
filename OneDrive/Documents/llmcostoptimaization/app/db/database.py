import logging
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config.settings import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

# Base declarative class for SQLAlchemy models
Base = declarative_base()

# Attempt to connect to PostgreSQL, fallback gracefully if unreachable
_engine = None
try:
    _engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        connect_args={"connect_timeout": 3} if "postgres" in settings.DATABASE_URL else {}
    )
    # Test connection
    with _engine.connect() as conn:
        logger.info("Successfully connected to PostgreSQL database.")
except Exception as e:
    logger.warning(
        f"Could not connect to PostgreSQL at {settings.DATABASE_URL} ({e}). "
        f"Falling back to local SQLite database for conversation storage."
    )
    _engine = create_engine(
        "sqlite:///./conversation_memory.db",
        connect_args={"check_same_thread": False}
    )

engine = _engine
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator:
    """FastAPI dependency for yielding database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all required tables in the database and apply safe schema migrations."""
    try:
        from app.db import models  # Ensure all models are registered
        Base.metadata.create_all(bind=engine)

        # Ensure user_id column exists on conversations table for existing databases
        from sqlalchemy import inspect, text
        with engine.connect() as conn:
            inspector = inspect(engine)
            if "conversations" in inspector.get_table_names():
                columns = [col["name"] for col in inspector.get_columns("conversations")]
                if "user_id" not in columns:
                    logger.info("Migrating schema: adding 'user_id' column to conversations table...")
                    conn.execute(text("ALTER TABLE conversations ADD COLUMN user_id INTEGER;"))
                    conn.commit()
                if "last_response_metadata" not in columns:
                    logger.info("Migrating schema: adding 'last_response_metadata' column to conversations table...")
                    conn.execute(text("ALTER TABLE conversations ADD COLUMN last_response_metadata TEXT;"))
                    conn.commit()
            if "conversation_messages" in inspector.get_table_names():
                msg_cols = [col["name"] for col in inspector.get_columns("conversation_messages")]
                if "metadata_json" not in msg_cols:
                    logger.info("Migrating schema: adding 'metadata_json' column to conversation_messages table...")
                    conn.execute(text("ALTER TABLE conversation_messages ADD COLUMN metadata_json TEXT;"))
                    conn.commit()
            if "conversation_summaries" in inspector.get_table_names():
                sum_cols = [col["name"] for col in inspector.get_columns("conversation_summaries")]
                if "last_latency" not in sum_cols:
                    logger.info("Migrating schema: adding 'last_latency' column to conversation_summaries table...")
                    conn.execute(text("ALTER TABLE conversation_summaries ADD COLUMN last_latency FLOAT;"))
                    conn.commit()

        logger.info("Database tables initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize database tables: {e}")
