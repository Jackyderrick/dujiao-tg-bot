import os
import mysql.connector
from mysql.connector import pooling
from logging import getLogger

logger = getLogger(__name__)

db_pool = None

def init_db():
    """
    初始化数据库连接池
    """
    global db_pool
    try:
        db_config = {
            "host": os.getenv("DB_HOST", "localhost"),
            "user": os.getenv("DB_USER"),
            "password": os.getenv("DB_PASSWORD"),
            "database": os.getenv("DB_NAME"),
        }
        db_pool = pooling.MySQLConnectionPool(
            pool_name="tgfaka_pool",
            pool_size=5,
            **db_config
        )
        logger.info("Database pool initialized successfully.")
        # 尝试获取一个连接以验证配置
        conn = db_pool.get_connection()
        conn.close()
        logger.info("Database connection verified.")
    except mysql.connector.Error as err:
        logger.error(f"Failed to initialize database pool: {err}")
        exit(1) # 如果数据库无法连接，直接退出程序

def get_db_connection():
    """
    从连接池获取一个数据库连接
    """
    if db_pool is None:
        logger.error("Database pool is not initialized. Call init_db() first.")
        return None
    try:
        return db_pool.get_connection()
    except mysql.connector.Error as err:
        logger.error(f"Error getting connection from pool: {err}")
        return None