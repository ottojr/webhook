import oracledb
from contextlib import contextmanager
import logging
from .config import settings

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.pool = None
    
    async def create_pool(self):
        try:
            self.pool = oracledb.create_pool(
                user=settings.oracle_user,
                password=settings.oracle_password,
                dsn=settings.oracle_dsn,
                min=2,
                max=10,
                increment=1,
                timeout=60,
                wait_timeout=30
            )
            logger.info("Oracle connection pool created successfully")
        except Exception as e:
            logger.error(f"Error creating connection pool: {e}")
            raise
    
    @contextmanager
    def get_connection(self):
        connection = None
        try:
            connection = self.pool.acquire()
            yield connection
        except Exception as e:
            if connection:
                connection.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            if connection:
                self.pool.release(connection)
    
    async def close_pool(self):
        if self.pool:
            self.pool.close()
            logger.info("Oracle connection pool closed")

# Global database instance
db = Database()