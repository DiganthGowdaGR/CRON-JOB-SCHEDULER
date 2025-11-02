import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.executors.asyncio import AsyncIOExecutor
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
from sqlmodel import Session, select
from .db import get_db_session, engine
from .models import Job, JobRun, ExecutionStatus
from .tasks.factory import TaskHandlerFactory


class JobScheduler:
    """Manages job scheduling and execution using APScheduler"""
    
    def __init__(self):
        # Configure job store
        jobstores = {
            'default': SQLAlchemyJobStore(engine=engine)
        }
        
        # Configure executors
        executors = {
            'default': AsyncIOExecutor()
        }
        
        # Job defaults
        job_defaults = {
            'coalesce': False,
            'max_instances': 1
        }
        
        # Create scheduler
        self.scheduler = AsyncIOScheduler(
            jobstores=jobstores,
            executors=executors,
            job_defaults=job_defaults,
            timezone='UTC'
        )
        
        # Add event listeners
        self.scheduler.add_listener(self._job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(self._job_error, EVENT_JOB_ERROR)
        
        self._running = False
        logging.info("JobScheduler initialized")
    
    async def start(self):
        """Start the scheduler and load existing jobs"""
        try:
            self.scheduler.start()
            self._running = True
            
            # Load existing active jobs from database
            await self._load_existing_jobs()
            
            logging.info("JobScheduler started successfully")
            
        except Exception as e:
            logging.error(f"Failed to start scheduler: {e}")
            raise
    
    async def shutdown(self):
        """Shutdown the scheduler"""
        try:
            if self._running:
                self.scheduler.shutdown(wait=True)
                self._running = False
                logging.info("JobScheduler shutdown successfully")
        except Exception as e:
            logging.error(f"Error during scheduler shutdown: {e}")
    
    def is_running(self) -> bool:
        """Check if scheduler is running"""
        return self._running and self.scheduler.running
    
    def get_active_jobs_count(self) -> int:
        """Get count of active scheduled jobs"""
        return len(self.scheduler.get_jobs())
    
    def get_next_run_time(self) -> Optional[datetime]:
        """Get next scheduled job run time"""
        jobs = self.scheduler.get_jobs()
        if not jobs:
            return None
        
        next_times = [job.next_run_time for job in jobs if job.next_run_time]
        return min(next_times) if next_times else None
    
    async def add_job(self, job: Job):
        """Add a job to the scheduler"""
        try:
            if not job.is_active:
                return
            
            # Remove existing job if it exists
            await self.remove_job(job.id)
            
            # Add new job
            self.scheduler.add_job(
                func=self._execute_job,
                trigger='cron',
                args=[job.id],
                id=str(job.id),
                name=job.name,
                **self._parse_cron_expression(job.cron_expression)
            )
            
            logging.info(f"Added job {job.id} to scheduler: {job.name}")
            
        except Exception as e:
            logging.error(f"Failed to add job {job.id} to scheduler: {e}")
            raise
    
    async def update_job(self, job: Job):
        """Update an existing job in the scheduler"""
        try:
            # Remove and re-add the job
            await self.remove_job(job.id)
            
            if job.is_active:
                await self.add_job(job)
            
            logging.info(f"Updated job {job.id} in scheduler: {job.name}")
            
        except Exception as e:
            logging.error(f"Failed to update job {job.id} in scheduler: {e}")
            raise
    
    async def remove_job(self, job_id: int):
        """Remove a job from the scheduler"""
        try:
            job_id_str = str(job_id)
            if self.scheduler.get_job(job_id_str):
                self.scheduler.remove_job(job_id_str)
                logging.info(f"Removed job {job_id} from scheduler")
        except Exception as e:
            logging.error(f"Failed to remove job {job_id} from scheduler: {e}")
    
    async def _load_existing_jobs(self):
        """Load existing active jobs from database"""
        try:
            session = get_db_session()
            active_jobs = session.exec(
                select(Job).where(Job.is_active == True)
            ).all()
            
            for job in active_jobs:
                await self.add_job(job)
            
            logging.info(f"Loaded {len(active_jobs)} existing jobs")
            session.close()
            
        except Exception as e:
            logging.error(f"Failed to load existing jobs: {e}")
    
    def _parse_cron_expression(self, cron_expr: str) -> Dict[str, Any]:
        """Parse CRON expression into APScheduler format"""
        parts = cron_expr.strip().split()
        if len(parts) != 5:
            raise ValueError("Invalid CRON expression format")
        
        minute, hour, day, month, day_of_week = parts
        
        return {
            'minute': minute,
            'hour': hour,
            'day': day,
            'month': month,
            'day_of_week': day_of_week
        }
    
    async def _execute_job(self, job_id: int):
        """Execute a job and record results"""
        session = get_db_session()
        start_time = datetime.utcnow()
        
        try:
            # Get job from database
            job = session.get(Job, job_id)
            if not job:
                logging.error(f"Job {job_id} not found in database")
                return
            
            # Create job run record
            job_run = JobRun(
                job_id=job_id,
                status=ExecutionStatus.RUNNING,
                started_at=start_time
            )
            session.add(job_run)
            session.commit()
            session.refresh(job_run)
            
            logging.info(f"Starting execution of job {job_id}: {job.name}")
            
            # Get task handler and execute
            handler = TaskHandlerFactory.create_handler(job.task_type)
            result = await handler.execute(job)
            
            # Update job run with results
            job_run.status = result.status
            job_run.completed_at = datetime.utcnow()
            job_run.duration_seconds = result.duration_seconds
            job_run.result_data = result.result_data
            job_run.error_message = result.error_message
            job_run.log_file_path = result.log_file_path
            
            session.add(job_run)
            session.commit()
            
            logging.info(f"Job {job_id} completed with status: {result.status}")
            
        except Exception as e:
            logging.error(f"Error executing job {job_id}: {e}")
            
            # Update job run with error
            try:
                job_run.status = ExecutionStatus.FAILED
                job_run.completed_at = datetime.utcnow()
                job_run.error_message = str(e)
                job_run.duration_seconds = (datetime.utcnow() - start_time).total_seconds()
                
                session.add(job_run)
                session.commit()
            except:
                pass
        
        finally:
            session.close()
    
    def _job_executed(self, event):
        """Handle job execution event"""
        logging.info(f"Job {event.job_id} executed successfully")
    
    def _job_error(self, event):
        """Handle job error event"""
        logging.error(f"Job {event.job_id} failed: {event.exception}")