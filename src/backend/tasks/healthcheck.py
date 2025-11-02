import asyncio
import time
from datetime import datetime
from typing import Dict, Any
import requests
from .base import BaseTaskHandler, TaskResult
from ..models import Job
from ..schemas import HealthcheckConfig
from ..utils import create_job_log_file, write_job_log


class HealthcheckHandler(BaseTaskHandler):
    """Handler for HTTP healthcheck tasks"""
    
    def __init__(self):
        super().__init__()
        self.task_type = "healthcheck"
    
    async def execute(self, job: Job) -> TaskResult:
        """Execute healthcheck by making HTTP GET request"""
        start_time = datetime.now()
        log_path = create_job_log_file(job.id)
        
        try:
            # Validate and parse configuration
            config = HealthcheckConfig(**job.config)
            
            write_job_log(log_path, f"Starting healthcheck for URL: {config.url}")
            
            # Record start time for latency measurement
            request_start = time.time()
            
            # Make HTTP request
            response = requests.get(
                config.url,
                timeout=config.timeout,
                verify=config.verify_ssl,
                allow_redirects=True
            )
            
            # Calculate latency
            latency_ms = (time.time() - request_start) * 1000
            
            # Prepare result data
            result_data = {
                "url": config.url,
                "status_code": response.status_code,
                "latency_ms": round(latency_ms, 2),
                "response_headers": dict(response.headers),
                "content_length": len(response.content),
                "final_url": response.url  # In case of redirects
            }
            
            write_job_log(log_path, f"Response: {response.status_code}, Latency: {latency_ms:.2f}ms")
            
            # Calculate duration
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_success_result(
                result_data=result_data,
                duration=duration,
                log_path=log_path
            )
            
        except requests.exceptions.Timeout:
            error_msg = f"Request timed out after {config.timeout} seconds"
            write_job_log(log_path, f"ERROR: {error_msg}")
            
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_timeout_result(
                duration=duration,
                log_path=log_path
            )
            
        except requests.exceptions.ConnectionError as e:
            error_msg = f"Connection error: {str(e)}"
            write_job_log(log_path, f"ERROR: {error_msg}")
            
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_error_result(
                error_message=error_msg,
                duration=duration,
                log_path=log_path
            )
            
        except requests.exceptions.RequestException as e:
            error_msg = f"Request failed: {str(e)}"
            write_job_log(log_path, f"ERROR: {error_msg}")
            
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_error_result(
                error_message=error_msg,
                duration=duration,
                log_path=log_path
            )
            
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            write_job_log(log_path, f"ERROR: {error_msg}")
            
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_error_result(
                error_message=error_msg,
                duration=duration,
                log_path=log_path
            )
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate healthcheck configuration"""
        try:
            # Use Pydantic model for validation
            HealthcheckConfig(**config)
            
            # Additional validation
            url = config.get("url", "")
            if not url.startswith(("http://", "https://")):
                raise ValueError("URL must start with http:// or https://")
            
            timeout = config.get("timeout", 30)
            if not isinstance(timeout, int) or timeout < 1 or timeout > 300:
                raise ValueError("Timeout must be between 1 and 300 seconds")
            
            return True
            
        except Exception as e:
            raise ValueError(f"Invalid healthcheck configuration: {str(e)}")