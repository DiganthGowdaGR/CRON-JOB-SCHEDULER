from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, Optional
from pydantic import BaseModel
from ..models import Job, ExecutionStatus


class TaskResult(BaseModel):
    """Standardized result format for task execution"""
    status: ExecutionStatus
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    log_file_path: Optional[str] = None
    duration_seconds: Optional[float] = None


class BaseTaskHandler(ABC):
    """Abstract base class for all task handlers"""
    
    def __init__(self):
        self.task_type = None
    
    @abstractmethod
    async def execute(self, job: Job) -> TaskResult:
        """
        Execute the task and return results
        
        Args:
            job: The job configuration containing task-specific config
            
        Returns:
            TaskResult: Execution results with status and data
        """
        pass
    
    @abstractmethod
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """
        Validate job configuration for this task type
        
        Args:
            config: Task-specific configuration dictionary
            
        Returns:
            bool: True if configuration is valid
            
        Raises:
            ValueError: If configuration is invalid with descriptive message
        """
        pass
    
    def _create_log_filename(self, job_id: int, timestamp: datetime) -> str:
        """Create standardized log filename"""
        return f"job_{job_id}_{timestamp.strftime('%Y%m%d_%H%M%S')}.log"
    
    def _calculate_duration(self, start_time: datetime, end_time: datetime) -> float:
        """Calculate execution duration in seconds"""
        return (end_time - start_time).total_seconds()
    
    def _create_success_result(self, result_data: Dict[str, Any], 
                             duration: float = None, 
                             log_path: str = None) -> TaskResult:
        """Helper to create successful task result"""
        return TaskResult(
            status=ExecutionStatus.SUCCESS,
            result_data=result_data,
            duration_seconds=duration,
            log_file_path=log_path
        )
    
    def _create_error_result(self, error_message: str, 
                           duration: float = None, 
                           log_path: str = None) -> TaskResult:
        """Helper to create failed task result"""
        return TaskResult(
            status=ExecutionStatus.FAILED,
            error_message=error_message,
            duration_seconds=duration,
            log_file_path=log_path
        )
    
    def _create_timeout_result(self, duration: float = None, 
                             log_path: str = None) -> TaskResult:
        """Helper to create timeout task result"""
        return TaskResult(
            status=ExecutionStatus.TIMEOUT,
            error_message="Task execution timed out",
            duration_seconds=duration,
            log_file_path=log_path
        )