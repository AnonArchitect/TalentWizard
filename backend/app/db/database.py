"""
Database configuration and session management for AI Sourcer MVP.
Uses SQLAlchemy with async PostgreSQL via asyncpg for Supabase integration.
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
from typing import AsyncGenerator
import asyncio
from loguru import logger

from ..config import settings


# SQLAlchemy declarative base for ORM models
Base = declarative_base()

# Global async engine instance
engine = None
AsyncSessionLocal = None


def create_database_engine():
    """
    Create and configure the async SQLAlchemy engine for Supabase PostgreSQL.
    Uses connection pooling and proper async configuration.
    """
    global engine, AsyncSessionLocal
    
    # Convert postgres:// to postgresql+asyncpg:// if needed
    database_url = settings.database_url
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif not database_url.startswith("postgresql+asyncpg://"):
        database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    
    # Create async engine with optimized settings for Supabase
    engine = create_async_engine(
        database_url,
        echo=settings.debug,  # Log SQL queries in debug mode
        future=True,
        pool_pre_ping=True,  # Validate connections before use
        pool_recycle=3600,   # Recycle connections every hour
        poolclass=NullPool if settings.debug else None,  # Disable pooling in debug
        connect_args={
            "server_settings": {
                "application_name": f"{settings.app_name}_v{settings.app_version}",
            }
        }
    )
    
    # Create async session factory
    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False
    )
    
    logger.info(
        "app/db/database.py: Database engine created successfully",
        extra={
            "database_url_masked": database_url.split("@")[-1] if "@" in database_url else "***",
            "echo_sql": settings.debug,
            "pool_recycle": 3600
        }
    )


async def get_database_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency function to provide database sessions to FastAPI routes.
    Ensures proper session lifecycle management with automatic cleanup.
    
    Yields:
        AsyncSession: Configured database session
        
    Raises:
        Exception: Re-raises any database connection errors
    """
    if AsyncSessionLocal is None:
        create_database_engine()
    
    async with AsyncSessionLocal() as session:
        try:
            logger.debug("app/db/database.py: Database session created")
            yield session
            await session.commit()
            logger.debug("app/db/database.py: Database session committed successfully")
        except Exception as e:
            await session.rollback()
            logger.error(
                "app/db/database.py: Database session error, rolling back",
                extra={"error": str(e), "error_type": type(e).__name__}
            )
            raise
        finally:
            await session.close()
            logger.debug("app/db/database.py: Database session closed")


async def create_tables():
    """
    Create all database tables defined in the ORM models.
    Should be called during application startup.
    """
    if engine is None:
        create_database_engine()
    
    try:
        async with engine.begin() as conn:
            # Import models to ensure they're registered
            from . import models
            
            # Create all tables
            await conn.run_sync(Base.metadata.create_all)
            
        logger.info("app/db/database.py: All database tables created successfully")
        
    except Exception as e:
        logger.error(
            "app/db/database.py: Failed to create database tables",
            extra={"error": str(e), "error_type": type(e).__name__}
        )
        raise


async def close_database():
    """
    Close the database engine and all connections.
    Should be called during application shutdown.
    """
    global engine
    
    if engine:
        await engine.dispose()
        logger.info("app/db/database.py: Database engine disposed successfully")
        engine = None


# Initialize engine on module import
create_database_engine()