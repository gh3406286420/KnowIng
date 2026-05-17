from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite:///./data.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _migrate():
    """Add missing columns to existing tables."""
    import sqlalchemy as sa
    with engine.connect() as conn:
        # Check if folder_type column exists in folders table
        insp = sa.inspect(engine)
        cols = [c["name"] for c in insp.get_columns("folders")]
        if "folder_type" not in cols:
            conn.execute(sa.text("ALTER TABLE folders ADD COLUMN folder_type VARCHAR(20)"))
            conn.commit()

        # Check if order_index column exists in questions table
        cols = [c["name"] for c in insp.get_columns("questions")]
        if "order_index" not in cols:
            conn.execute(sa.text("ALTER TABLE questions ADD COLUMN order_index INTEGER DEFAULT 0"))
            conn.commit()


def init_db():
    import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _migrate()