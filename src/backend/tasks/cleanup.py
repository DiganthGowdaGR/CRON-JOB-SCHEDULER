import asyncio
import os
import glob
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List
from .base import BaseTaskHandler, TaskResult
from ..models import Job
from ..schemas import CleanupConfig
from ..utils import create_job_log_file, write_job_log, validate_directory_path


class CleanupHandler(BaseTaskHandler):
    """Handler for file cleanup tasks"""
    
    def __init__(self):
        super().__init__()
        self.task_type = "cleanup"
    
    async def execute(self, job: Job) -> TaskResult:
        """Execute file cleanup in target directory"""
        start_time = datetime.now()
        log_path = create_job_log_file(job.id)
        
        try:
            # Validate and parse configuration
            config = CleanupConfig(**job.config)
            
            write_job_log(log_path, f"Starting cleanup in directory: {config.target_dir}")
            write_job_log(log_path, f"Delete files older than {config.days_old} days")
            write_job_log(log_path, f"File pattern: {config.pattern}")
            write_job_log(log_path, f"Recursive: {config.recursive}")
            write_job_log(log_path, f"Dry run: {config.dry_run}")
            
            # Validate target directory exists
            if not validate_directory_path(config.target_dir):
                error_msg = f"Target directory does not exist: {config.target_dir}"
                write_job_log(log_path, f"ERROR: {error_msg}")
                
                end_time = datetime.now()
                duration = self._calculate_duration(start_time, end_time)
                
                return self._create_error_result(
                    error_message=error_msg,
                    duration=duration,
                    log_path=log_path
                )
            
            # Calculate cutoff date
            cutoff_date = datetime.now() - timedelta(days=config.days_old)
            write_job_log(log_path, f"Cutoff date: {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Find files to delete
            files_to_delete = self._find_old_files(
                config.target_dir,
                config.pattern,
                cutoff_date,
                config.recursive
            )
            
            write_job_log(log_path, f"Found {len(files_to_delete)} files to delete")
            
            # Calculate total size before deletion
            total_size_bytes = 0
            for file_path in files_to_delete:
                try:
                    total_size_bytes += os.path.getsize(file_path)
                except OSError:
                    continue
            
            total_size_mb = total_size_bytes / (1024 * 1024)
            write_job_log(log_path, f"Total size to free: {total_size_mb:.2f} MB")
            
            deleted_files = []
            failed_deletions = []
            
            if config.dry_run:
                write_job_log(log_path, "DRY RUN - No files will be actually deleted")
                deleted_files = files_to_delete  # Simulate successful deletion
            else:
                # Delete files
                for file_path in files_to_delete:
                    try:
                        os.remove(file_path)
                        deleted_files.append(file_path)
                        write_job_log(log_path, f"Deleted: {file_path}")
                    except OSError as e:
                        failed_deletions.append({"file": file_path, "error": str(e)})
                        write_job_log(log_path, f"Failed to delete {file_path}: {e}")
            
            # Prepare result data
            result_data = {
                "target_directory": config.target_dir,
                "pattern": config.pattern,
                "days_old": config.days_old,
                "recursive": config.recursive,
                "dry_run": config.dry_run,
                "cutoff_date": cutoff_date.isoformat(),
                "files_found": len(files_to_delete),
                "files_deleted": len(deleted_files),
                "files_failed": len(failed_deletions),
                "total_size_mb": round(total_size_mb, 3),
                "deleted_files": deleted_files[:50],  # Limit to first 50 for response size
                "failed_deletions": failed_deletions
            }
            
            if len(deleted_files) > 50:
                result_data["deleted_files_truncated"] = True
                result_data["total_deleted_files"] = len(deleted_files)
            
            write_job_log(log_path, f"Cleanup completed: {len(deleted_files)} files deleted")
            
            # Calculate duration
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_success_result(
                result_data=result_data,
                duration=duration,
                log_path=log_path
            )
            
        except PermissionError as e:
            error_msg = f"Permission denied: {str(e)}"
            write_job_log(log_path, f"ERROR: {error_msg}")
            
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_error_result(
                error_message=error_msg,
                duration=duration,
                log_path=log_path
            )
            
        except OSError as e:
            error_msg = f"File system error: {str(e)}"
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
    
    def _find_old_files(self, target_dir: str, pattern: str, cutoff_date: datetime, recursive: bool) -> List[str]:
        """Find files older than cutoff date matching pattern"""
        old_files = []
        
        try:
            if recursive:
                # Use glob with recursive pattern
                search_pattern = os.path.join(target_dir, "**", pattern)
                file_paths = glob.glob(search_pattern, recursive=True)
            else:
                # Search only in target directory
                search_pattern = os.path.join(target_dir, pattern)
                file_paths = glob.glob(search_pattern)
            
            for file_path in file_paths:
                try:
                    # Skip directories
                    if os.path.isdir(file_path):
                        continue
                    
                    # Get file modification time
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    
                    # Check if file is older than cutoff
                    if file_mtime < cutoff_date:
                        old_files.append(file_path)
                        
                except OSError:
                    # Skip files that can't be accessed
                    continue
                    
        except Exception:
            # Return empty list if search fails
            pass
        
        return old_files
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate cleanup configuration"""
        try:
            # Use Pydantic model for validation
            cleanup_config = CleanupConfig(**config)
            
            # Additional validation
            if not cleanup_config.target_dir:
                raise ValueError("Target directory is required")
            
            # Validate days_old
            if cleanup_config.days_old < 1:
                raise ValueError("days_old must be at least 1")
            
            # Validate pattern
            if not cleanup_config.pattern:
                raise ValueError("File pattern cannot be empty")
            
            # Basic pattern validation (check for dangerous patterns)
            dangerous_patterns = ["/", "\\", "..", "*.*"]
            if cleanup_config.pattern in dangerous_patterns:
                raise ValueError(f"Potentially dangerous pattern: {cleanup_config.pattern}")
            
            # Validate target directory path
            target_path = Path(cleanup_config.target_dir)
            if not target_path.is_absolute():
                # Convert to absolute path for validation
                target_path = Path.cwd() / target_path
            
            # Check if path is within allowed directories (basic safety check)
            # Prevent deletion from system directories
            system_dirs = ["/bin", "/sbin", "/usr", "/etc", "/var", "/sys", "/proc"]
            target_str = str(target_path).lower()
            
            for sys_dir in system_dirs:
                if target_str.startswith(sys_dir):
                    raise ValueError(f"Cannot cleanup system directory: {cleanup_config.target_dir}")
            
            return True
            
        except Exception as e:
            raise ValueError(f"Invalid cleanup configuration: {str(e)}")