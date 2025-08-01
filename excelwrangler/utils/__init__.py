"""
Utility modules for ExcelWrangler.
"""

from .logging import get_logger, get_performance_monitor, performance_monitor, log_operation
from .exceptions import (
    ExcelWranglerError,
    ConfigurationError,
    FileProcessingError,
    DataExtractionError,
    DataCleaningError,
    TableDetectionError,
    AnchorNotFoundError,
    InvalidRangeError,
    DataTypeDetectionError,
    ProfileNotFoundError,
    InsufficientDataError,
    PerformanceWarning,
    handle_exception
)
from .fuzzy_matching import get_fuzzy_matcher, FuzzyMatcher, reset_fuzzy_matcher

__all__ = [
    # Logging
    "get_logger",
    "get_performance_monitor", 
    "performance_monitor",
    "log_operation",
    
    # Exceptions
    "ExcelWranglerError",
    "ConfigurationError",
    "FileProcessingError",
    "DataExtractionError",
    "DataCleaningError",
    "TableDetectionError",
    "AnchorNotFoundError",
    "InvalidRangeError",
    "DataTypeDetectionError",
    "ProfileNotFoundError",
    "InsufficientDataError",
    "PerformanceWarning",
    "handle_exception",
    
    # Fuzzy Matching
    "get_fuzzy_matcher",
    "FuzzyMatcher",
    "reset_fuzzy_matcher"
]