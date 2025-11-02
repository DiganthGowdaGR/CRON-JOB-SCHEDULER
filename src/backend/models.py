from datetime import datetime
from enum import Enum
from typing import Optional
from sqlmodel import SQLModel, Field, Column, JSON


class TaskType(str, Enum):
    HEALTHCHECK = "healthcheck"
    EMAIL_SEND = "email_send"
    RUN_SCRIPT = "run_script"
    FETCH_API = "fetch_api"
    CLEANUP = "cleanup"


class ExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"


class Job(SQLModel, table=True):
    id: Optional[int] = Field(primary_key=True)
    name: str = Field(max_length=100)
    task_type: TaskType
    cron_expression: str = Field(max_length=50)
    config: dict = Field(sa_column=Column(JSON))
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class JobRun(SQLModel, table=True):
    id: Optional[int] = Field(primary_key=True)
    job_id: int = Field(foreign_key="job.id")
    status: ExecutionStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    result_data: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    error_message: Optional[str] = None
    log_file_path: Optional[str] = None