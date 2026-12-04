"""SQLAlchemy 2 database engine, session factory, and declarative base."""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import Settings, get_settings


class Base(DeclarativeBase):
    pass


def build_engine(settings: Settings | None = None):
    cfg = settings or get_settings()
    connect_args = {}
    if cfg.database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    engine = create_engine(cfg.database_url, connect_args=connect_args, future=True)

    if cfg.database_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


_engine = build_engine()
SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db(engine=None) -> None:
    # Ensure all models are registered before metadata.create_all
    import app.models.entities  # noqa: F401

    target = engine or _engine
    Base.metadata.create_all(bind=target)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
