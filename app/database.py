"""
Database configuration and connection management.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import StaticPool

# Database URL configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "sqlite+aiosqlite:///./courses_app.db"
)

# For async SQLite
ASYNC_DATABASE_URL = os.getenv(
    "ASYNC_DATABASE_URL",
    "sqlite+aiosqlite:///./courses_app.db"
)

# Create async engine for FastAPI dependencies
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=True,
    poolclass=StaticPool,
)

# Create sync engine for migrations and setup
sync_engine = create_engine(
    DATABASE_URL.replace("sqlite+aiosqlite", "sqlite"),
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Session factories
AsyncSessionLocal = sessionmaker(
    async_engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)

SessionLocal = sessionmaker(
    sync_engine, 
    autocommit=False, 
    autoflush=False
)

# Base class for models
Base = declarative_base()

async def get_db():
    """Dependency to get async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

def init_db():
    """Initialize database tables synchronously."""
    Base.metadata.create_all(bind=sync_engine)
