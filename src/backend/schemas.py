from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator
from .models import TaskType, ExecutionStatus


# Task-specific configuration schemas
class HealthcheckConfig(BaseModel):
    url: str = Field(..., description="Target URL for health check")
    timeout: int = Field(default=30, ge=1, le=300, description="Request timeout in seconds")
    verify_ssl: bool = Field(default=True, description="Verify SSL certificates")


class EmailConfig(BaseModel):
    smtp_host: str = Field(..., description="SMTP server hostname")
    smtp_port: int = Field(default=587, ge=1, le=65535, description="SMTP server port")
    username: str = Field(..., description="SMTP username")
    password: str = Field(..., description="SMTP password")
    to: List[str] = Field(..., min_items=1, description="Recipient email addresses")
    cc: Optional[List[str]] = Field(default=None, description="CC email addresses")
    bcc: Optional[List[str]] = Field(default=None, description="BCC email addresses")
    subject: str = Field(..., description="Email subject")
    body: str = Field(..., description="Email body content")
    is_html: bool = Field(default=False, description="Whether body is HTML format")


class ScriptConfig(BaseModel):
    script_path: str = Field(..., description="Path to Python script file")
    args: Optional[List[str]] = Field(default=None, description="Script arguments")
    working_dir: Optional[str] = Field(default=None, description="Working directory for script execution")
    timeout: int = Field(default=300, ge=1, le=3600, description="Script execution timeout in seconds")
    env_vars: Optional[Dict[str, str]] = Field(default=None, description="Environment variables")


class FetchConfig(BaseModel):
    url: str = Field(..., description="API endpoint URL")
    headers: Optional[Dict[str, str]] = Field(default=None, description="HTTP headers")
    params: Optional[Dict[str, Any]] = Field(default=None, description="Query parameters")
    timeout: int = Field(default=30, ge=1, le=300, description="Request timeout in seconds")
    verify_ssl: bool = Field(default=True, description="Verify SSL certificates")


class CleanupConfig(BaseModel):
    target_dir: str = Field(..., description="Directory to clean up")
    days_old: int = Field(..., ge=1, description="Delete files older than this many days")
    pattern: Optional[str] = Field(default="*", description="File pattern to match")
    recursive: bool = Field(default=False, description="Scan subdirectories recursively")
    dry_run: bool = Field(default=False, description="Preview files to delete without actually deleting")


# Job request/response schemas
class JobCreate(BaseModel):
    name: str = Field(..., max_length=100, description="Job name")
    task_type: TaskType = Field(..., description="Type of task to execute")
    cron_expression: str = Field(..., max_length=50, description="CRON expression for scheduling")
    config: Dict[str, Any] = Field(..., description="Task-specific configuration")
    is_active: bool = Field(default=True, description="Whether job is active")

    @validator('cron_expression')
    def validate_cron_expression(cls, v):
        try:
            # Basic validation - check if cron expression is valid
            parts = v.strip().split()
            if len(parts) != 5:
                raise ValueError("CRON expression must have exactly 5 parts")
            return v
        except Exception:
            raise ValueError("Invalid CRON expression format")


class JobUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100, description="Job name")
    cron_expression: Optional[str] = Field(None, max_length=50, description="CRON expression for scheduling")
    config: Optional[Dict[str, Any]] = Field(None, description="Task-specific configuration")
    is_active: Optional[bool] = Field(None, description="Whether job is active")

    @validator('cron_expression')
    def validate_cron_expression(cls, v):
        if v is not None:
            try:
                parts = v.strip().split()
                if len(parts) != 5:
                    raise ValueError("CRON expression must have exactly 5 parts")
                return v
            except Exception:
                raise ValueError("Invalid CRON expression format")
        return v


class JobResponse(BaseModel):
    id: int
    name: str
    task_type: TaskType
    cron_expression: str
    config: Dict[str, Any]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class JobRunResponse(BaseModel):
    id: int
    job_id: int
    status: ExecutionStatus
    started_at: datetime
    completed_at: Optional[datetime]
    duration_seconds: Optional[float]
    result_data: Optional[Dict[str, Any]]
    error_message: Optional[str]
    log_file_path: Optional[str]

    class Config:
        orm_mode = True


# Pagination and list responses
class JobListResponse(BaseModel):
    jobs: List[JobResponse]
    total: int
    page: int
    size: int


class JobRunListResponse(BaseModel):
    runs: List[JobRunResponse]
    total: int
    page: int
    size: int


# Error response schema
class ErrorResponse(BaseModel):
    error_code: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# System status schemas
class SchedulerStatus(BaseModel):
    is_running: bool
    active_jobs_count: int
    next_run_time: Optional[datetime]


class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    database_connected: bool
    scheduler_running: bool