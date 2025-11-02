# Design Document

## Overview

The Cron Job Manager is a FastAPI-based backend service that provides REST API endpoints for managing scheduled jobs and automatically executes them using APScheduler. The system uses SQLite for data persistence and implements five distinct task handlers for different job types.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    A[FastAPI REST API] --> B[Job Management Service]
    B --> C[SQLite Database]
    B --> D[APScheduler]
    D --> E[Task Handlers]
    E --> F[Healthcheck Handler]
    E --> G[Email Handler]
    E --> H[Script Handler]
    E --> I[API Fetch Handler]
    E --> J[Cleanup Handler]
    F --> K[External APIs]
    G --> L[SMTP Server]
    H --> M[Local Python Scripts]
    I --> N[Storage Directory]
    J --> O[Target Directories]
```

### Component Architecture

- **FastAPI Application**: Exposes REST endpoints and handles HTTP requests
- **Job Management Service**: Business logic for CRUD operations and job validation
- **APScheduler**: Manages job scheduling and triggers execution at specified times
- **Task Handlers**: Specialized executors for each of the five job types
- **Database Layer**: SQLite database with SQLModel ORM for data persistence
- **Storage Layer**: Local filesystem for logs, API responses, and temporary files

## Components and Interfaces

### 1. Database Models

#### Job Model
```python
class Job(SQLModel, table=True):
    id: Optional[int] = Field(primary_key=True)
    name: str = Field(max_length=100)
    task_type: TaskType
    cron_expression: str = Field(max_length=50)
    config: dict = Field(sa_column=Column(JSON))
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
```

#### JobRun Model
```python
class JobRun(SQLModel, table=True):
    id: Optional[int] = Field(primary_key=True)
    job_id: int = Field(foreign_key="job.id")
    status: ExecutionStatus
    started_at: datetime
    completed_at: Optional[datetime]
    duration_seconds: Optional[float]
    result_data: Optional[dict] = Field(sa_column=Column(JSON))
    error_message: Optional[str]
    log_file_path: Optional[str]
```

### 2. REST API Endpoints

#### Job Management
- `POST /jobs` - Create new job
- `GET /jobs` - List all jobs with pagination
- `GET /jobs/{job_id}` - Get specific job details
- `PUT /jobs/{job_id}` - Update existing job
- `DELETE /jobs/{job_id}` - Delete job and stop scheduling

#### Job Execution History
- `GET /jobs/{job_id}/runs` - Get execution history for specific job
- `GET /runs` - Get all job runs with filtering options
- `GET /runs/{run_id}` - Get specific job run details

#### System Status
- `GET /health` - System health check
- `GET /scheduler/status` - Scheduler status and active jobs

### 3. Task Handler Interface

```python
class BaseTaskHandler(ABC):
    @abstractmethod
    async def execute(self, job: Job) -> TaskResult:
        """Execute the task and return results"""
        pass
    
    @abstractmethod
    def validate_config(self, config: dict) -> bool:
        """Validate job configuration for this task type"""
        pass
```

### 4. Task Handler Implementations

#### Healthcheck Handler
- Performs HTTP GET requests to target URLs
- Records response time, status code, and response headers
- Handles connection timeouts and SSL verification
- Configuration: `{"url": "https://example.com", "timeout": 30, "verify_ssl": true}`

#### Email Handler
- Connects to SMTP servers for email delivery
- Supports HTML and plain text email formats
- Handles multiple recipients (TO, CC, BCC)
- Configuration: `{"smtp_host": "smtp.gmail.com", "smtp_port": 587, "username": "user", "password": "pass", "to": ["email@example.com"], "subject": "Subject", "body": "Message"}`

#### Script Handler
- Executes Python scripts in subprocess
- Captures stdout, stderr, and exit codes
- Sets working directory and environment variables
- Configuration: `{"script_path": "/path/to/script.py", "args": ["arg1", "arg2"], "working_dir": "/path", "timeout": 300}`

#### API Fetch Handler
- Makes HTTP requests to external APIs
- Validates JSON responses and saves to storage
- Supports authentication headers and query parameters
- Configuration: `{"url": "https://api.example.com/data", "headers": {"Authorization": "Bearer token"}, "params": {"limit": 100}}`

#### Cleanup Handler
- Scans directories for files older than specified age
- Calculates freed disk space and file counts
- Supports file pattern matching and recursive scanning
- Configuration: `{"target_dir": "/path/to/clean", "days_old": 7, "pattern": "*.log", "recursive": true}`

## Data Models

### Enums and Types

```python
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
```

### Configuration Schemas

Each task type has a specific Pydantic schema for configuration validation:

- `HealthcheckConfig`: URL, timeout, SSL verification options
- `EmailConfig`: SMTP settings, recipients, message content
- `ScriptConfig`: Script path, arguments, environment settings
- `FetchConfig`: API endpoint, authentication, request parameters
- `CleanupConfig`: Target directory, age threshold, file patterns

## Error Handling

### Error Categories

1. **Validation Errors**: Invalid CRON expressions, missing required config fields
2. **Execution Errors**: Task handler failures, network timeouts, file system errors
3. **System Errors**: Database connection issues, scheduler failures
4. **Configuration Errors**: Invalid task configurations, missing dependencies

### Error Response Format

```python
class ErrorResponse(BaseModel):
    error_code: str
    message: str
    details: Optional[dict] = None
    timestamp: datetime
```

### Logging Strategy

- **Application Logs**: FastAPI request/response logging with structured JSON format
- **Job Execution Logs**: Individual log files per job run stored in `/logs` directory
- **Error Logs**: Centralized error logging with stack traces and context
- **Audit Logs**: Job creation, modification, and deletion events

## Testing Strategy

### Unit Testing

- **Model Tests**: Database model validation and relationships
- **Handler Tests**: Individual task handler execution with mocked dependencies
- **API Tests**: FastAPI endpoint testing with test database
- **Scheduler Tests**: APScheduler integration with mock job execution

### Integration Testing

- **End-to-End Tests**: Complete job lifecycle from creation to execution
- **Database Tests**: SQLite operations and data integrity
- **External Service Tests**: SMTP, HTTP API, and file system interactions

### Test Data Management

- **Fixtures**: Predefined job configurations for each task type
- **Mock Services**: HTTP server mocks for API testing
- **Test Database**: Separate SQLite database for testing isolation
- **Cleanup**: Automatic test data cleanup after test execution

### Performance Testing

- **Concurrent Execution**: Multiple jobs running simultaneously
- **Database Load**: Large numbers of jobs and execution history
- **Memory Usage**: Long-running scheduler memory consumption
- **File System**: Storage directory cleanup and disk usage

## Deployment Configuration

### Environment Variables

```bash
DATABASE_URL=sqlite:///./cron_jobs.db
LOG_LEVEL=INFO
STORAGE_DIR=./storage
LOGS_DIR=./logs
SCHEDULER_TIMEZONE=UTC
MAX_CONCURRENT_JOBS=10
```

### Directory Structure

```
project-root/
├── src/backend/
│   ├── main.py              # FastAPI application entry point
│   ├── models.py            # SQLModel database models
│   ├── db.py                # Database connection and session management
│   ├── scheduler.py         # APScheduler configuration and job management
│   ├── schemas.py           # Pydantic request/response schemas
│   ├── utils.py             # Utility functions and helpers
│   └── tasks/               # Task handler implementations
│       ├── __init__.py
│       ├── base.py          # Base task handler interface
│       ├── healthcheck.py   # HTTP healthcheck handler
│       ├── email.py         # SMTP email handler
│       ├── script.py        # Python script execution handler
│       ├── fetch.py         # API data fetching handler
│       └── cleanup.py       # File cleanup handler
├── storage/                 # API response storage directory
├── logs/                    # Job execution logs
├── tests/                   # Test suite
├── requirements.txt         # Python dependencies
└── README.md               # Project documentation
```

### Dependencies

```txt
fastapi==0.104.1
uvicorn==0.24.0
sqlmodel==0.0.14
apscheduler==3.10.4
requests==2.31.0
aiosmtplib==3.0.1
python-multipart==0.0.6
pydantic==2.5.0
python-crontab==3.0.0
```