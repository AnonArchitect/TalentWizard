"""
Database connection test utility.
Used by startup scripts to verify database connectivity.
"""

import asyncio
import sys
from loguru import logger

from app.config import Settings
from app.db.database import async_engine, get_db


async def test_connection():
    """Test database connection and basic functionality."""
    try:
        cfg = Settings()
        logger.info(f"Testing connection to: {cfg.SUPABASE_URL}")
        
        # Test basic connection
        async with async_engine.begin() as conn:
            result = await conn.execute("SELECT 1 as test")
            row = result.fetchone()
            assert row[0] == 1
            logger.success("✅ Basic database connection successful")
        
        # Test session creation
        async for session in get_db():
            result = await session.execute("SELECT current_database(), current_user")
            row = result.fetchone()
            db_name, user = row
            logger.success(f"✅ Database session successful: {db_name} as {user}")
            break
        
        # Test table existence (basic schema check)
        async with async_engine.begin() as conn:
            result = await conn.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name IN ('jobs', 'candidates', 'skills')
            """)
            tables = [row[0] for row in result.fetchall()]
            
            if len(tables) >= 3:
                logger.success(f"✅ Required tables found: {', '.join(tables)}")
            else:
                logger.warning(f"⚠️ Some tables missing. Found: {', '.join(tables)}")
                logger.info("Run database_schema.sql to create missing tables")
        
        logger.success("🎉 Database connection test completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Database connection test failed: {str(e)}")
        logger.error("Please check your Supabase credentials and database setup")
        return False


async def main():
    """Main function for running connection test."""
    success = await test_connection()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())