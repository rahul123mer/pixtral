#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PostgreSQL Database Helper Module for Pixtral Surveillance System

Provides connection pooling and helper functions for PostgreSQL database operations.
Based on the ai-box-prod PostgreSQL helper pattern.
"""
import os
import yaml
import psycopg2
from psycopg2 import pool, extras
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from typing import Optional, Dict, Any, List
from contextlib import contextmanager
from pathlib import Path
import logging

# Load .env file from repo root
try:
    from dotenv import load_dotenv
    REPO_ROOT = Path(__file__).resolve().parents[2]  # Go up to ai-box-prod
    env_file = REPO_ROOT / ".env"
    if env_file.exists():
        load_dotenv(str(env_file))
        print(f"[INFO] Loaded .env from {env_file}")
    else:
        print(f"[WARN] .env file not found at {env_file}")
except ImportError:
    print("[WARN] python-dotenv not installed, using existing environment variables")

logger = logging.getLogger(__name__)


def load_db_config_from_yaml() -> Dict[str, Any]:
    """
    Load database configuration from config.yaml
    
    Returns:
        Dictionary with database connection parameters
    """
    config_path = Path(__file__).parent / "config.yaml"
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        db_config = config.get('database', {})
        use_remote = db_config.get('use_remote', True)
        
        if use_remote:
            # Use remote database configuration
            remote_config = db_config.get('remote', {})
            return {
                'host': remote_config.get('host', '20.118.64.135'),
                'port': remote_config.get('port', 5432),
                'database': remote_config.get('database', 'schooldb'),
                'user': remote_config.get('user', 'schooluser'),
                'password': remote_config.get('password', 'schoolpass')
            }
        else:
            # Use local database configuration
            local_config = db_config.get('local', {})
            password = local_config.get('password', '') or os.getenv('POSTGRES_PASSWORD', '')
            
            if not password:
                raise ValueError("Local database password must be set in config.yaml or POSTGRES_PASSWORD env variable")
            
            return {
                'host': local_config.get('host', 'localhost'),
                'port': local_config.get('port', 5432),
                'database': local_config.get('database', 'surveillance'),
                'user': local_config.get('user', 'aibox_user'),
                'password': password
            }
    except Exception as e:
        logger.error(f"Failed to load config.yaml: {e}")
        # Fallback to environment variables
        return {
            'host': os.getenv('POSTGRES_HOST', 'localhost'),
            'port': int(os.getenv('POSTGRES_PORT', '5432')),
            'database': os.getenv('POSTGRES_SURVEILLANCE_DB', 'surveillance'),
            'user': os.getenv('POSTGRES_USER', 'aibox_user'),
            'password': os.getenv('POSTGRES_PASSWORD', '')
        }


class SurveillancePostgreSQLHelper:
    """
    PostgreSQL connection pool manager for Pixtral Surveillance System
    
    Usage:
        db = SurveillancePostgreSQLHelper()
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM camera_frame_master")
                rows = cur.fetchall()
    """
    
    def __init__(self, 
                 host: Optional[str] = None,
                 port: Optional[int] = None,
                 database: Optional[str] = None,
                 user: Optional[str] = None,
                 password: Optional[str] = None,
                 min_conn: int = 1,
                 max_conn: int = 10):
        """
        Initialize PostgreSQL connection pool for surveillance system
        
        Args:
            host: PostgreSQL host (default from env POSTGRES_HOST)
            port: PostgreSQL port (default from env POSTGRES_PORT or 5432)
            database: Database name (default from env POSTGRES_SURVEILLANCE_DB)
            user: Database user (default from env POSTGRES_USER)
            password: Database password (default from env POSTGRES_PASSWORD)
            min_conn: Minimum connections in pool
            max_conn: Maximum connections in pool
        """
        self.host = host or os.getenv("POSTGRES_HOST", "localhost")
        self.port = port or int(os.getenv("POSTGRES_PORT", "5432"))
        self.database = database or os.getenv("POSTGRES_SURVEILLANCE_DB", "surveillance")
        self.user = user or os.getenv("POSTGRES_USER", "aibox_user")
        self.password = password or os.getenv("POSTGRES_PASSWORD", "")
        
        if not self.password:
            raise ValueError("PostgreSQL password must be set via POSTGRES_PASSWORD env var or constructor")
        
        try:
            self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
                min_conn,
                max_conn,
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            logger.info(f"Surveillance PostgreSQL connection pool created: {self.user}@{self.host}:{self.port}/{self.database}")
        except psycopg2.Error as e:
            logger.error(f"Failed to create surveillance PostgreSQL connection pool: {e}")
            raise
    
    @contextmanager
    def get_connection(self):
        """
        Get a connection from the pool (context manager)
        
        Usage:
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM camera_frame_master")
        """
        conn = self.connection_pool.getconn()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Surveillance database error: {e}")
            raise
        finally:
            self.connection_pool.putconn(conn)
    
    def close_all(self):
        """Close all connections in the pool"""
        if self.connection_pool:
            self.connection_pool.closeall()
            logger.info("All surveillance PostgreSQL connections closed")


def create_database_if_not_exists(
    host: str,
    port: int,
    database: str,
    user: str,
    password: str
):
    """
    Create surveillance database if it doesn't exist
    
    Args:
        host: PostgreSQL host
        port: PostgreSQL port
        database: Database name to create
        user: Database user (must have CREATE DATABASE privilege)
        password: Database password
    """
    # Connect to default 'postgres' database
    conn = psycopg2.connect(
        host=host,
        port=port,
        database="postgres",
        user=user,
        password=password
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    
    try:
        with conn.cursor() as cur:
            # Check if database exists
            cur.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s",
                (database,)
            )
            exists = cur.fetchone()
            
            if not exists:
                cur.execute(f'CREATE DATABASE "{database}"')
                logger.info(f"Surveillance database '{database}' created successfully")
            else:
                logger.info(f"Surveillance database '{database}' already exists")
    finally:
        conn.close()


def execute_schema_file(conn, schema_file: Path):
    """
    Execute SQL schema file for surveillance system
    
    Args:
        conn: psycopg2 connection
        schema_file: Path to SQL file
    """
    if not schema_file.exists():
        raise FileNotFoundError(f"Surveillance schema file not found: {schema_file}")
    
    sql = schema_file.read_text(encoding="utf-8")
    
    with conn.cursor() as cur:
        cur.execute(sql)
    
    conn.commit()
    logger.info(f"Surveillance schema file executed: {schema_file}")


def init_surveillance_database(
    schema_file: Path,
    host: Optional[str] = None,
    port: Optional[int] = None,
    database: Optional[str] = None,
    user: Optional[str] = None,
    password: Optional[str] = None
):
    """
    Initialize surveillance database with schema
    
    Args:
        schema_file: Path to PostgreSQL schema SQL file
        host: PostgreSQL host (default from env)
        port: PostgreSQL port (default from env)
        database: Database name (default from env)
        user: Database user (default from env)
        password: Database password (default from env)
    """
    host = host or os.getenv("POSTGRES_HOST", "localhost")
    port = port or int(os.getenv("POSTGRES_PORT", "5432"))
    database = database or os.getenv("POSTGRES_SURVEILLANCE_DB", "surveillance")
    user = user or os.getenv("POSTGRES_USER", "aibox_user")
    password = password or os.getenv("POSTGRES_PASSWORD", "")
    
    if not password:
        raise ValueError("PostgreSQL password must be set")
    
    # Create database if it doesn't exist
    try:
        create_database_if_not_exists(host, port, database, user, password)
    except psycopg2.Error as e:
        logger.warning(f"Could not create surveillance database (may already exist or lack privileges): {e}")
    
    # Connect to target database and execute schema
    conn = psycopg2.connect(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password
    )
    
    try:
        execute_schema_file(conn, schema_file)
        logger.info(f"Surveillance database '{database}' initialized with schema from {schema_file}")
    finally:
        conn.close()


# Singleton instance (module-level)
_surveillance_db: Optional[SurveillancePostgreSQLHelper] = None


def get_surveillance_db() -> SurveillancePostgreSQLHelper:
    """Get singleton PostgreSQL helper for surveillance database"""
    global _surveillance_db
    if _surveillance_db is None:
        # Load configuration from config.yaml
        db_config = load_db_config_from_yaml()
        logger.info(f"Connecting to database: {db_config['user']}@{db_config['host']}:{db_config['port']}/{db_config['database']}")
        
        _surveillance_db = SurveillancePostgreSQLHelper(
            host=db_config['host'],
            port=db_config['port'],
            database=db_config['database'],
            user=db_config['user'],
            password=db_config['password']
        )
    return _surveillance_db


def close_surveillance_db():
    """Close surveillance database connection pool"""
    global _surveillance_db
    if _surveillance_db:
        _surveillance_db.close_all()
        _surveillance_db = None


# Utility functions for common operations
def execute_query(query: str, params: tuple = (), fetch: str = 'all') -> Any:
    """
    Execute a query and return results
    
    Args:
        query: SQL query string
        params: Query parameters
        fetch: 'all', 'one', or 'none'
    
    Returns:
        Query results or None
    """
    db = get_surveillance_db()
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            
            if fetch == 'all':
                return cur.fetchall()
            elif fetch == 'one':
                return cur.fetchone()
            else:
                return None


def execute_insert(query: str, params: tuple = ()) -> Optional[int]:
    """
    Execute an INSERT query and return the inserted ID
    
    Args:
        query: SQL INSERT query string
        params: Query parameters
    
    Returns:
        Inserted record ID or None
    """
    db = get_surveillance_db()
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query + " RETURNING pkid", params)
            result = cur.fetchone()
            return result[0] if result else None


def get_table_count(table_name: str) -> int:
    """
    Get row count for a table
    
    Args:
        table_name: Name of the table
    
    Returns:
        Number of rows in the table
    """
    result = execute_query(f"SELECT COUNT(*) FROM {table_name}", fetch='one')
    return result[0] if result else 0
