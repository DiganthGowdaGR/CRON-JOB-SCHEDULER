import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any
import requests
from .base import BaseTaskHandler, TaskResult
from ..models import Job
from ..schemas import FetchConfig
from ..utils import create_job_log_file, write_job_log, sanitize_filename, get_file_size_mb


class FetchHandler(BaseTaskHandler):
    """Handler for API data fetching tasks"""
    
    def __init__(self):
        super().__init__()
        self.task_type = "fetch_api"
    
    async def execute(self, job: Job) -> TaskResult:
        """Execute API fetch and save JSON response"""
        start_time = datetime.now()
        log_path = create_job_log_file(job.id)
        
        try:
            # Validate and parse configuration
            config = FetchConfig(**job.config)
            
            write_job_log(log_path, f"Starting API fetch from: {config.url}")
            
            # Prepare request parameters
            headers = config.headers or {}
            params = config.params or {}
            
            if headers:
                write_job_log(log_path, f"Request headers: {list(headers.keys())}")
            if params:
                write_job_log(log_path, f"Request params: {list(params.keys())}")
            
            # Make API request
            response = requests.get(
                config.url,
                headers=headers,
                params=params,
                timeout=config.timeout,
                verify=config.verify_ssl
            )
            
            write_job_log(log_path, f"Response status: {response.status_code}")
            write_job_log(log_path, f"Response size: {len(response.content)} bytes")
            
            # Check if response is successful
            response.raise_for_status()
            
            # Validate JSON format
            try:
                json_data = response.json()
            except json.JSONDecodeError as e:
                error_msg = f"Response is not valid JSON: {str(e)}"
                write_job_log(log_path, f"ERROR: {error_msg}")
                
                end_time = datetime.now()
                duration = self._calculate_duration(start_time, end_time)
                
                return self._create_error_result(
                    error_message=error_msg,
                    duration=duration,
                    log_path=log_path
                )
            
            # Create storage directory if it doesn't exist
            storage_dir = os.getenv("STORAGE_DIR", "storage")
            Path(storage_dir).mkdir(exist_ok=True)
            
            # Generate filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"api_fetch_job_{job.id}_{timestamp}.json"
            file_path = os.path.join(storage_dir, filename)
            
            # Save JSON data to file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, indent=2, ensure_ascii=False)
            
            write_job_log(log_path, f"JSON data saved to: {file_path}")
            
            # Get file size
            file_size_mb = get_file_size_mb(file_path)
            
            # Prepare result data
            result_data = {
                "url": config.url,
                "status_code": response.status_code,
                "response_headers": dict(response.headers),
                "file_path": file_path,
                "file_size_mb": round(file_size_mb, 3),
                "json_keys": list(json_data.keys()) if isinstance(json_data, dict) else None,
                "json_type": type(json_data).__name__,
                "content_length": len(response.content),
                "final_url": response.url
            }
            
            # Add array length if response is a list
            if isinstance(json_data, list):
                result_data["array_length"] = len(json_data)
            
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
            
        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP error: {str(e)}"
            write_job_log(log_path, f"ERROR: {error_msg}")
            
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_error_result(
                error_message=error_msg,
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
            
        except IOError as e:
            error_msg = f"File I/O error: {str(e)}"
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
        """Validate API fetch configuration"""
        try:
            # Use Pydantic model for validation
            fetch_config = FetchConfig(**config)
            
            # Additional validation
            if not fetch_config.url:
                raise ValueError("URL is required")
            
            if not fetch_config.url.startswith(("http://", "https://")):
                raise ValueError("URL must start with http:// or https://")
            
            # Validate timeout
            if fetch_config.timeout < 1 or fetch_config.timeout > 300:
                raise ValueError("Timeout must be between 1 and 300 seconds")
            
            # Validate headers format
            if fetch_config.headers:
                if not isinstance(fetch_config.headers, dict):
                    raise ValueError("Headers must be a dictionary")
                
                for key, value in fetch_config.headers.items():
                    if not isinstance(key, str) or not isinstance(value, str):
                        raise ValueError("Header keys and values must be strings")
            
            # Validate params format
            if fetch_config.params:
                if not isinstance(fetch_config.params, dict):
                    raise ValueError("Parameters must be a dictionary")
            
            return True
            
        except Exception as e:
            raise ValueError(f"Invalid fetch configuration: {str(e)}")