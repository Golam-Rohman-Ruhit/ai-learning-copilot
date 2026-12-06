"""Engine and schema helpers."""
from pathlib import Path

from sqlalchemy import Engine, create_engine

from app.config import PROJECT_ROOT, Settings
from app.db.models import Base


def build_engine(settings: Settings) -> Engine:
    """Build a SQLite engine at settings.db_path (created with parents)."""
    db_path = Path(settings.db_path)
    if not db_path.is_absolute():
        db_path = PROJECT_ROOT / db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})


def init_db(engine: Engine) -> None:
    """Create all tables if they do not exist."""
    Base.metadata.create_all(engine)
