import asyncio
import subprocess
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any
from .base import BaseTaskHandler, TaskResult
from ..models import Job
from ..schemas import ScriptConfig
from ..utils import create_job_log_file, write_job_log, validate_file_path


class ScriptHandler(BaseTaskHandler):
    """Handler for Python script execution tasks"""
    
    def __init__(self):
        super().__init__()
        self.task_type = "run_script"
    
    async def execute(self, job: Job) -> TaskResult:
        """Execute Python script and capture output"""
        start_time = datetime.now()
        log_path = create_job_log_file(job.id)
        
        try:
            # Validate and parse configuration
            config = ScriptConfig(**job.config)
            
            write_job_log(log_path, f"Starting script execution: {config.script_path}")
            
            # Validate script file exists
            if not validate_file_path(config.script_path):
                error_msg = f"Script file not found: {config.script_path}"
                write_job_log(log_path, f"ERROR: {error_msg}")
                
                end_time = datetime.now()
                duration = self._calculate_duration(start_time, end_time)
                
                return self._create_error_result(
                    error_message=error_msg,
                    duration=duration,
                    log_path=log_path
                )
            
            # Prepare command
            cmd = ["python", config.script_path]
            if config.args:
                cmd.extend(config.args)
            
            write_job_log(log_path, f"Command: {' '.join(cmd)}")
            
            # Prepare environment variables
            env = os.environ.copy()
            if config.env_vars:
                env.update(config.env_vars)
                write_job_log(log_path, f"Environment variables: {list(config.env_vars.keys())}")
            
            # Set working directory
            working_dir = config.working_dir or os.path.dirname(config.script_path)
            write_job_log(log_path, f"Working directory: {working_dir}")
            
            # Execute script
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=working_dir,
                env=env
            )
            
            try:
                # Wait for completion with timeout
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=config.timeout
                )
                
                # Decode output
                stdout_text = stdout.decode('utf-8', errors='replace')
                stderr_text = stderr.decode('utf-8', errors='replace')
                
                # Write output to log
                if stdout_text:
                    write_job_log(log_path, f"STDOUT:\n{stdout_text}")
                
                if stderr_text:
                    write_job_log(log_path, f"STDERR:\n{stderr_text}")
                
                write_job_log(log_path, f"Script completed with exit code: {process.returncode}")
                
                # Prepare result data
                result_data = {
                    "script_path": config.script_path,
                    "exit_code": process.returncode,
                    "stdout": stdout_text,
                    "stderr": stderr_text,
                    "command": cmd,
                    "working_directory": working_dir,
                    "stdout_length": len(stdout_text),
                    "stderr_length": len(stderr_text)
                }
                
                # Calculate duration
                end_time = datetime.now()
                duration = self._calculate_duration(start_time, end_time)
                
                # Check if script succeeded (exit code 0)
                if process.returncode == 0:
                    return self._create_success_result(
                        result_data=result_data,
                        duration=duration,
                        log_path=log_path
                    )
                else:
                    error_msg = f"Script failed with exit code {process.returncode}"
                    if stderr_text:
                        error_msg += f": {stderr_text[:200]}..."
                    
                    return self._create_error_result(
                        error_message=error_msg,
                        duration=duration,
                        log_path=log_path
                    )
                
            except asyncio.TimeoutError:
                # Kill the process if it's still running
                try:
                    process.kill()
                    await process.wait()
                except:
                    pass
                
                error_msg = f"Script execution timed out after {config.timeout} seconds"
                write_job_log(log_path, f"ERROR: {error_msg}")
                
                end_time = datetime.now()
                duration = self._calculate_duration(start_time, end_time)
                
                return self._create_timeout_result(
                    duration=duration,
                    log_path=log_path
                )
                
        except subprocess.SubprocessError as e:
            error_msg = f"Subprocess error: {str(e)}"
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
        """Validate script execution configuration"""
        try:
            # Use Pydantic model for validation
            script_config = ScriptConfig(**config)
            
            # Additional validation
            if not script_config.script_path:
                raise ValueError("Script path is required")
            
            # Check if script path is absolute or relative
            script_path = Path(script_config.script_path)
            if not script_path.suffix == '.py':
                raise ValueError("Script must be a Python file (.py)")
            
            # Validate timeout
            if script_config.timeout < 1 or script_config.timeout > 3600:
                raise ValueError("Timeout must be between 1 and 3600 seconds")
            
            # Validate working directory if provided
            if script_config.working_dir:
                working_dir = Path(script_config.working_dir)
                if not working_dir.exists() or not working_dir.is_dir():
                    raise ValueError(f"Working directory does not exist: {script_config.working_dir}")
            
            # Validate environment variables
            if script_config.env_vars:
                for key, value in script_config.env_vars.items():
                    if not isinstance(key, str) or not isinstance(value, str):
                        raise ValueError("Environment variables must be string key-value pairs")
            
            return True
            
        except Exception as e:
            raise ValueError(f"Invalid script configuration: {str(e)}")