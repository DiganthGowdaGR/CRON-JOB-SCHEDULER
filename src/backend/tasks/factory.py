from typing import Dict, Type
from ..models import TaskType
from .base import BaseTaskHandler


class TaskHandlerFactory:
    """Factory class for creating task handlers"""
    
    _handlers: Dict[TaskType, Type[BaseTaskHandler]] = {}
    
    @classmethod
    def register_handler(cls, task_type: TaskType, handler_class: Type[BaseTaskHandler]):
        """Register a task handler for a specific task type"""
        cls._handlers[task_type] = handler_class
    
    @classmethod
    def create_handler(cls, task_type: TaskType) -> BaseTaskHandler:
        """Create a task handler instance for the given task type"""
        if task_type not in cls._handlers:
            raise ValueError(f"No handler registered for task type: {task_type}")
        
        handler_class = cls._handlers[task_type]
        return handler_class()
    
    @classmethod
    def get_registered_types(cls) -> list[TaskType]:
        """Get list of all registered task types"""
        return list(cls._handlers.keys())
    
    @classmethod
    def is_supported(cls, task_type: TaskType) -> bool:
        """Check if a task type is supported"""
        return task_type in cls._handlers


def validate_task_config(task_type: TaskType, config: Dict) -> bool:
    """Validate configuration for a specific task type"""
    try:
        handler = TaskHandlerFactory.create_handler(task_type)
        return handler.validate_config(config)
    except Exception as e:
        raise ValueError(f"Configuration validation failed for {task_type}: {str(e)}")


# Import and register all task handlers
def register_all_handlers():
    """Register all available task handlers"""
    from .healthcheck import HealthcheckHandler
    from .email import EmailHandler
    from .script import ScriptHandler
    from .fetch import FetchHandler
    from .cleanup import CleanupHandler
    
    TaskHandlerFactory.register_handler(TaskType.HEALTHCHECK, HealthcheckHandler)
    TaskHandlerFactory.register_handler(TaskType.EMAIL_SEND, EmailHandler)
    TaskHandlerFactory.register_handler(TaskType.RUN_SCRIPT, ScriptHandler)
    TaskHandlerFactory.register_handler(TaskType.FETCH_API, FetchHandler)
    TaskHandlerFactory.register_handler(TaskType.CLEANUP, CleanupHandler)