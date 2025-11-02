import os
import logging
from datetime import datetime
from typing import Dict, Any
from pathlib import Path


def setup_logging(log_level: str = "INFO", logs_dir: str = "logs"):
    """Set up application logging configuration"""
    
    # Create logs directory if it doesn't exist
    Path(logs_dir).mkdir(exist_ok=True)
    
    # Configure logging format
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Set up file handler for application logs
    log_file = os.path.join(logs_dir, "application.log")
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()  # Also log to console
        ]
    )
    
    return logging.getLogger(__name__)


def create_job_log_file(job_id: int, logs_dir: str = "logs") -> str:
    """Create a log file for job execution"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = f"job_{job_id}_{timestamp}.log"
    log_path = os.path.join(logs_dir, log_filename)
    
    # Ensure logs directory exists
    Path(logs_dir).mkdir(exist_ok=True)
    
    return log_path


def write_job_log(log_path: str, content: str):
    """Write content to job log file"""
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{timestamp}] {content}\n")
    except Exception as e:
        logging.error(f"Failed to write to log file {log_path}: {e}")


def validate_directory_path(path: str, create_if_missing: bool = False) -> bool:
    """Validate if directory path exists and is accessible"""
    try:
        path_obj = Path(path)
        
        if not path_obj.exists():
            if create_if_missing:
                path_obj.mkdir(parents=True, exist_ok=True)
                return True
            return False
        
        return path_obj.is_dir()
    except Exception:
        return False


def validate_file_path(path: str) -> bool:
    """Validate if file path exists and is accessible"""
    try:
        path_obj = Path(path)
        return path_obj.exists() and path_obj.is_file()
    except Exception:
        return False


def get_file_size_mb(file_path: str) -> float:
    """Get file size in megabytes"""
    try:
        return os.path.getsize(file_path) / (1024 * 1024)
    except Exception:
        return 0.0


def sanitize_filename(filename: str) -> str:
    """Sanitize filename by removing invalid characters"""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename


def format_duration(seconds: float) -> str:
    """Format duration in seconds to human-readable string"""
    if seconds < 60:
        return f"{seconds:.2f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"


def safe_json_serialize(data: Any) -> Dict[str, Any]:
    """Safely serialize data to JSON-compatible format"""
    if isinstance(data, dict):
        return {k: safe_json_serialize(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [safe_json_serialize(item) for item in data]
    elif isinstance(data, (str, int, float, bool)) or data is None:
        return data
    elif isinstance(data, datetime):
        return data.isoformat()
    else:
        return str(data)