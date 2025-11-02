import os
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select

from .db import create_db_and_tables, get_session
from .models import Job, JobRun, TaskType, ExecutionStatus
from .schemas import (
    JobCreate, JobUpdate, JobResponse, JobRunResponse,
    JobListResponse, JobRunListResponse, ErrorResponse,
    HealthResponse, SchedulerStatus
)
from .tasks.factory import register_all_handlers, validate_task_config
from .scheduler import JobScheduler
from .utils import setup_logging


# Global scheduler instance
scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global scheduler
    
    # Startup
    logging.info("Starting Cron Job Manager...")
    
    # Set up logging
    setup_logging(
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        logs_dir=os.getenv("LOGS_DIR", "logs")
    )
    
    # Create database tables
    create_db_and_tables()
    logging.info("Database initialized")
    
    # Register task handlers
    register_all_handlers()
    logging.info("Task handlers registered")
    
    # Initialize and start scheduler
    scheduler = JobScheduler()
    await scheduler.start()
    logging.info("Scheduler started")
    
    yield
    
    # Shutdown
    logging.info("Shutting down Cron Job Manager...")
    if scheduler:
        await scheduler.shutdown()
    logging.info("Scheduler stopped")


# Create FastAPI application
app = FastAPI(
    title="Cron Job Manager",
    description="A FastAPI-based backend service for managing and executing scheduled jobs using CRON expressions",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for frontend
app.mount("/static", StaticFiles(directory="../frontend"), name="static")


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error_code=f"HTTP_{exc.status_code}",
            message=exc.detail,
            timestamp=datetime.utcnow()
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logging.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error_code="INTERNAL_SERVER_ERROR",
            message="An internal server error occurred",
            timestamp=datetime.utcnow()
        ).dict()
    )


# Root endpoint to serve frontend
@app.get("/")
async def serve_frontend():
    """Serve the frontend application"""
    return FileResponse("../frontend/app.html")


# Health check endpoint
@app.get("/health", response_model=HealthResponse)
async def health_check(session: Session = Depends(get_session)):
    """System health check"""
    try:
        # Test database connection
        session.exec(select(Job).limit(1))
        db_connected = True
    except Exception:
        db_connected = False
    
    scheduler_running = scheduler is not None and scheduler.is_running()
    
    status = "healthy" if db_connected and scheduler_running else "unhealthy"
    
    return HealthResponse(
        status=status,
        timestamp=datetime.utcnow(),
        database_connected=db_connected,
        scheduler_running=scheduler_running
    )


# Scheduler status endpoint
@app.get("/scheduler/status", response_model=SchedulerStatus)
async def get_scheduler_status():
    """Get scheduler status and information"""
    if not scheduler:
        raise HTTPException(status_code=503, detail="Scheduler not initialized")
    
    return SchedulerStatus(
        is_running=scheduler.is_running(),
        active_jobs_count=scheduler.get_active_jobs_count(),
        next_run_time=scheduler.get_next_run_time()
    )


# Job management endpoints
@app.post("/jobs", response_model=JobResponse, status_code=201)
async def create_job(job_data: JobCreate, session: Session = Depends(get_session)):
    """Create a new scheduled job"""
    try:
        # Validate task configuration
        validate_task_config(job_data.task_type, job_data.config)
        
        # Create job in database
        job = Job(
            name=job_data.name,
            task_type=job_data.task_type,
            cron_expression=job_data.cron_expression,
            config=job_data.config,
            is_active=job_data.is_active,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        session.add(job)
        session.commit()
        session.refresh(job)
        
        # Schedule job if active
        if job.is_active and scheduler:
            await scheduler.add_job(job)
        
        logging.info(f"Created job {job.id}: {job.name}")
        return JobResponse.from_orm(job)
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logging.error(f"Failed to create job: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create job")


@app.get("/jobs", response_model=JobListResponse)
async def list_jobs(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    task_type: Optional[TaskType] = Query(None, description="Filter by task type"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    session: Session = Depends(get_session)
):
    """List all jobs with pagination and filtering"""
    try:
        # Build query
        query = select(Job)
        
        if task_type:
            query = query.where(Job.task_type == task_type)
        
        if is_active is not None:
            query = query.where(Job.is_active == is_active)
        
        # Get total count
        total_query = select(Job)
        if task_type:
            total_query = total_query.where(Job.task_type == task_type)
        if is_active is not None:
            total_query = total_query.where(Job.is_active == is_active)
        
        total = len(session.exec(total_query).all())
        
        # Apply pagination
        offset = (page - 1) * size
        query = query.offset(offset).limit(size)
        
        jobs = session.exec(query).all()
        
        return JobListResponse(
            jobs=[JobResponse.from_orm(job) for job in jobs],
            total=total,
            page=page,
            size=size
        )
        
    except Exception as e:
        logging.error(f"Failed to list jobs: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve jobs")


@app.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: int, session: Session = Depends(get_session)):
    """Get a specific job by ID"""
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobResponse.from_orm(job)


@app.put("/jobs/{job_id}", response_model=JobResponse)
async def update_job(job_id: int, job_update: JobUpdate, session: Session = Depends(get_session)):
    """Update an existing job"""
    try:
        job = session.get(Job, job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Update fields if provided
        update_data = job_update.dict(exclude_unset=True)
        
        # Validate config if provided
        if "config" in update_data:
            task_type = update_data.get("task_type", job.task_type)
            validate_task_config(task_type, update_data["config"])
        
        # Apply updates
        for field, value in update_data.items():
            setattr(job, field, value)
        
        job.updated_at = datetime.utcnow()
        
        session.add(job)
        session.commit()
        session.refresh(job)
        
        # Update scheduler
        if scheduler:
            await scheduler.update_job(job)
        
        logging.info(f"Updated job {job.id}: {job.name}")
        return JobResponse.from_orm(job)
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logging.error(f"Failed to update job {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update job")


@app.delete("/jobs/{job_id}")
async def delete_job(job_id: int, session: Session = Depends(get_session)):
    """Delete a job and stop its scheduling"""
    try:
        job = session.get(Job, job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Remove from scheduler
        if scheduler:
            await scheduler.remove_job(job_id)
        
        # Delete from database
        session.delete(job)
        session.commit()
        
        logging.info(f"Deleted job {job_id}: {job.name}")
        return {"message": "Job deleted successfully"}
        
    except Exception as e:
        logging.error(f"Failed to delete job {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete job")


# Job execution history endpoints
@app.get("/jobs/{job_id}/runs", response_model=JobRunListResponse)
async def get_job_runs(
    job_id: int,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    session: Session = Depends(get_session)
):
    """Get execution history for a specific job"""
    try:
        # Verify job exists
        job = session.get(Job, job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Get job runs
        query = select(JobRun).where(JobRun.job_id == job_id).order_by(JobRun.started_at.desc())
        
        # Get total count
        total = len(session.exec(select(JobRun).where(JobRun.job_id == job_id)).all())
        
        # Apply pagination
        offset = (page - 1) * size
        query = query.offset(offset).limit(size)
        
        runs = session.exec(query).all()
        
        return JobRunListResponse(
            runs=[JobRunResponse.from_orm(run) for run in runs],
            total=total,
            page=page,
            size=size
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Failed to get job runs for job {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve job runs")


@app.get("/runs", response_model=JobRunListResponse)
async def get_all_runs(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    status: Optional[ExecutionStatus] = Query(None, description="Filter by status"),
    session: Session = Depends(get_session)
):
    """Get all job runs with filtering and pagination"""
    try:
        # Build query
        query = select(JobRun).order_by(JobRun.started_at.desc())
        
        if status:
            query = query.where(JobRun.status == status)
        
        # Get total count
        total_query = select(JobRun)
        if status:
            total_query = total_query.where(JobRun.status == status)
        
        total = len(session.exec(total_query).all())
        
        # Apply pagination
        offset = (page - 1) * size
        query = query.offset(offset).limit(size)
        
        runs = session.exec(query).all()
        
        return JobRunListResponse(
            runs=[JobRunResponse.from_orm(run) for run in runs],
            total=total,
            page=page,
            size=size
        )
        
    except Exception as e:
        logging.error(f"Failed to get job runs: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve job runs")


@app.get("/runs/{run_id}", response_model=JobRunResponse)
async def get_job_run(run_id: int, session: Session = Depends(get_session)):
    """Get a specific job run by ID"""
    run = session.get(JobRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Job run not found")
    
    return JobRunResponse.from_orm(run)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)