"""Async SQLAlchemy database engine and session management."""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    """Declarative base for all SQLAlchemy models."""
    pass


async def get_db():
    """FastAPI dependency that yields an async database session."""
    from app.errors import AppError

    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except AppError:
            # AppError is a business logic error (e.g., OUTSIDE_GPS_RADIUS).
            # We still want to persist any FailedScanAttempt records added
            # to the session before the error was raised.
            await session.commit()
            raise
        except Exception:
            await session.rollback()
            raise
