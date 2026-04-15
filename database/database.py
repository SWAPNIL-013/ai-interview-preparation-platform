"""
Database connection, session factory, and initialisation helpers.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from database.models import Base
from config.config import DATABASE_URL, MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
import mysql.connector


def create_database_if_not_exists():
    """Create the MySQL schema if it doesn't exist yet."""
    try:
        conn = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        conn.commit()
        cursor.close()
        conn.close()
        print(f"✅ Database '{MYSQL_DATABASE}' ready.")
    except Exception as e:
        print(f"⚠️  Could not create database: {e}")


engine = None
SessionLocal = None


def get_engine():
    global engine
    if engine is None:
        create_database_if_not_exists()
        engine = create_engine(
            DATABASE_URL,
            pool_size=10,
            max_overflow=20,
            pool_recycle=3600,
            echo=False,
        )
    return engine


def get_session_factory():
    global SessionLocal
    if SessionLocal is None:
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
    return SessionLocal


def init_db():
    """Create all tables."""
    eng = get_engine()
    Base.metadata.create_all(bind=eng)
    print("✅ All tables created / verified.")


def get_db() -> Session:
    """FastAPI dependency: yield a DB session."""
    factory = get_session_factory()
    db = factory()
    try:
        yield db
    finally:
        db.close()
