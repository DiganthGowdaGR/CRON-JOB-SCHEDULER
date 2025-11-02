import os
from sqlmodel import SQLModel, create_engine, Session
from typing import Generator


# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./cron_jobs.db")

# Create engine
engine = create_engine(
    DATABASE_URL,
    echo=False,  # Set to True for SQL query logging
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)


def create_db_and_tables():
    """Create database tables if they don't exist"""
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    """Dependency to get database session"""
    with Session(engine) as session:
        yield session


def get_db_session() -> Session:
    """Get a database session for non-FastAPI usage"""
    return Session(engine)