"""
Logging and monitoring utilities for ExcelWrangler.
"""

import logging
import time
import functools
from typing import Any, Callable, Dict, Optional
from pathlib import Path
from logging.handlers import RotatingFileHandler
from contextlib import contextmanager

from ..config.manager import get_config


class ExcelWranglerLogger:
    """Custom logger for ExcelWrangler with performance monitoring."""
    
    _loggers: Dict[str, logging.Logger] = {}
    _initialized = False
    
    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """Get or create a logger with the specified name."""
        if name not in cls._loggers:
            cls._loggers[name] = cls._create_logger(name)
        return cls._loggers[name]
    
    @classmethod
    def _create_logger(cls, name: str) -> logging.Logger:
        """Create a new logger with proper configuration."""
        if not cls._initialized:
            cls._setup_logging()
            cls._initialized = True
        
        logger = logging.getLogger(f"excelwrangler.{name}")
        return logger
    
    @classmethod
    def _setup_logging(cls):
        """Setup logging configuration based on config."""
        config = get_config()
        log_config = config.logging
        
        # Create formatter
        formatter = logging.Formatter(log_config.format)
        
        # Get root logger for excelwrangler
        root_logger = logging.getLogger("excelwrangler")
        root_logger.setLevel(getattr(logging, log_config.level.value))
        
        # Clear existing handlers
        root_logger.handlers.clear()
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
        
        # File handler if specified
        if log_config.file_path:
            file_path = Path(log_config.file_path)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = RotatingFileHandler(
                file_path,
                maxBytes=log_config.max_file_size,
                backupCount=log_config.backup_count
            )
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)
        
        # Prevent propagation to avoid duplicate logs
        root_logger.propagate = False


class PerformanceMonitor:
    """Performance monitoring utilities."""
    
    def __init__(self, logger_name: str = "performance"):
        self.logger = ExcelWranglerLogger.get_logger(logger_name)
        self.config = get_config()
    
    @contextmanager
    def measure_time(self, operation_name: str, **kwargs):
        """Context manager to measure operation time."""
        start_time = time.time()
        start_memory = self._get_memory_usage()
        
        try:
            if self.config.logging.performance_logging:
                self.logger.info(f"Starting operation: {operation_name}")
            yield
        finally:
            end_time = time.time()
            end_memory = self._get_memory_usage()
            duration = end_time - start_time
            memory_delta = end_memory - start_memory if end_memory and start_memory else None
            
            if self.config.logging.performance_logging:
                log_msg = f"Operation '{operation_name}' completed in {duration:.3f}s"
                if memory_delta:
                    log_msg += f", memory delta: {memory_delta:.2f}MB"
                if kwargs:
                    log_msg += f", params: {kwargs}"
                self.logger.info(log_msg)
    
    def _get_memory_usage(self) -> Optional[float]:
        """Get current memory usage in MB."""
        try:
            import psutil
            process = psutil.Process()
            return process.memory_info().rss / 1024 / 1024
        except ImportError:
            return None
    
    def log_dataframe_info(self, df, name: str = "DataFrame"):
        """Log information about a DataFrame."""
        if self.config.logging.operation_logging:
            self.logger.info(
                f"{name} info: shape={df.shape}, "
                f"memory_usage={df.memory_usage(deep=True).sum() / 1024 / 1024:.2f}MB, "
                f"dtypes={dict(df.dtypes.value_counts())}"
            )


def performance_monitor(operation_name: str = None, logger_name: str = "performance"):
    """Decorator to monitor function performance."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            monitor = PerformanceMonitor(logger_name)
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            
            with monitor.measure_time(op_name, args_count=len(args), kwargs_keys=list(kwargs.keys())):
                return func(*args, **kwargs)
        
        return wrapper
    return decorator


def log_operation(message: str, logger_name: str = "operations"):
    """Decorator to log operation start and completion."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            logger = ExcelWranglerLogger.get_logger(logger_name)
            config = get_config()
            
            if config.logging.operation_logging:
                logger.info(f"{message} - Starting")
            
            try:
                result = func(*args, **kwargs)
                if config.logging.operation_logging:
                    logger.info(f"{message} - Completed successfully")
                return result
            except Exception as e:
                logger.error(f"{message} - Failed: {str(e)}")
                raise
        
        return wrapper
    return decorator


# Convenience functions for getting loggers
def get_logger(name: str) -> logging.Logger:
    """Get a logger for the specified component."""
    return ExcelWranglerLogger.get_logger(name)


def get_performance_monitor(logger_name: str = "performance") -> PerformanceMonitor:
    """Get a performance monitor instance."""
    return PerformanceMonitor(logger_name)