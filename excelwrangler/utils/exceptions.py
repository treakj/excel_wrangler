"""
Custom exceptions for ExcelWrangler with detailed error information.
"""

from typing import Any, Dict, Optional, List
import traceback


class ExcelWranglerError(Exception):
    """Base exception for all ExcelWrangler errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = None,
        context: Dict[str, Any] = None,
        suggestions: List[str] = None,
        original_error: Exception = None
    ):
        """
        Initialize ExcelWrangler error.
        
        Args:
            message: Human-readable error message
            error_code: Unique error code for programmatic handling
            context: Additional context information
            suggestions: List of suggestions to fix the error
            original_error: Original exception that caused this error
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.context = context or {}
        self.suggestions = suggestions or []
        self.original_error = original_error
        
        if original_error:
            self.context['original_error'] = str(original_error)
            self.context['original_traceback'] = traceback.format_exception(
                type(original_error), original_error, original_error.__traceback__
            )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for logging/serialization."""
        return {
            'error_type': self.__class__.__name__,
            'error_code': self.error_code,
            'message': self.message,
            'context': self.context,
            'suggestions': self.suggestions
        }
    
    def __str__(self) -> str:
        """String representation with context and suggestions."""
        result = f"{self.error_code}: {self.message}"
        
        if self.context:
            result += f"\nContext: {self.context}"
        
        if self.suggestions:
            result += f"\nSuggestions:\n" + "\n".join(f"  - {s}" for s in self.suggestions)
        
        return result


class ConfigurationError(ExcelWranglerError):
    """Error in configuration settings."""
    pass


class FileProcessingError(ExcelWranglerError):
    """Error processing Excel files."""
    pass


class DataExtractionError(ExcelWranglerError):
    """Error during data extraction."""
    pass


class DataCleaningError(ExcelWranglerError):
    """Error during data cleaning."""
    pass


class TableDetectionError(ExcelWranglerError):
    """Error during table detection."""
    pass


class AnchorNotFoundError(DataExtractionError):
    """Anchor text not found in the worksheet."""
    
    def __init__(self, anchor: str, sheet_name: str = None, **kwargs):
        message = f"Anchor '{anchor}' not found"
        if sheet_name:
            message += f" in sheet '{sheet_name}'"
        
        suggestions = [
            "Check if the anchor text is spelled correctly",
            "Try using fuzzy matching with a lower threshold",
            "Use a more generic anchor text",
            "Check if the data is in a different sheet"
        ]
        
        super().__init__(
            message=message,
            error_code="ANCHOR_NOT_FOUND",
            context={"anchor": anchor, "sheet_name": sheet_name},
            suggestions=suggestions,
            **kwargs
        )


class InvalidRangeError(DataExtractionError):
    """Invalid range specification for data extraction."""
    
    def __init__(self, range_spec: Dict[str, Any], reason: str = None, **kwargs):
        message = f"Invalid range specification: {range_spec}"
        if reason:
            message += f" - {reason}"
        
        suggestions = [
            "Check that cols_before and cols_after are non-negative",
            "Ensure rows_take is positive or a valid strategy",
            "Verify that the range doesn't exceed sheet boundaries"
        ]
        
        super().__init__(
            message=message,
            error_code="INVALID_RANGE",
            context={"range_spec": range_spec, "reason": reason},
            suggestions=suggestions,
            **kwargs
        )


class DataTypeDetectionError(DataCleaningError):
    """Error during data type detection."""
    
    def __init__(self, column: str, sample_values: List[Any] = None, **kwargs):
        message = f"Failed to detect data type for column '{column}'"
        
        context = {"column": column}
        if sample_values:
            context["sample_values"] = sample_values[:5]  # First 5 values
        
        suggestions = [
            "Check if the column contains mixed data types",
            "Verify that the data format matches the profile settings",
            "Consider manual type specification for this column"
        ]
        
        super().__init__(
            message=message,
            error_code="DATA_TYPE_DETECTION_FAILED",
            context=context,
            suggestions=suggestions,
            **kwargs
        )


class ProfileNotFoundError(ConfigurationError):
    """Requested profile not found."""
    
    def __init__(self, profile_name: str, available_profiles: List[str] = None, **kwargs):
        message = f"Profile '{profile_name}' not found"
        
        context = {"requested_profile": profile_name}
        if available_profiles:
            context["available_profiles"] = available_profiles
            message += f". Available profiles: {', '.join(available_profiles)}"
        
        suggestions = [
            "Check the profile name spelling",
            "Use one of the available profiles",
            "Create a custom profile configuration"
        ]
        
        super().__init__(
            message=message,
            error_code="PROFILE_NOT_FOUND",
            context=context,
            suggestions=suggestions,
            **kwargs
        )


class InsufficientDataError(TableDetectionError):
    """Not enough data to perform the operation."""
    
    def __init__(self, operation: str, required: Dict[str, Any], actual: Dict[str, Any], **kwargs):
        message = f"Insufficient data for {operation}"
        
        context = {
            "operation": operation,
            "required": required,
            "actual": actual
        }
        
        suggestions = [
            "Check if the file contains the expected data",
            "Verify that the correct sheet is being processed",
            "Adjust minimum requirements in configuration"
        ]
        
        super().__init__(
            message=message,
            error_code="INSUFFICIENT_DATA",
            context=context,
            suggestions=suggestions,
            **kwargs
        )


class PerformanceWarning(ExcelWranglerError):
    """Warning about performance issues."""
    
    def __init__(self, operation: str, duration: float, threshold: float, **kwargs):
        message = f"Operation '{operation}' took {duration:.2f}s (threshold: {threshold:.2f}s)"
        
        context = {
            "operation": operation,
            "duration": duration,
            "threshold": threshold
        }
        
        suggestions = [
            "Consider processing data in smaller chunks",
            "Enable parallel processing if available",
            "Check if the data can be pre-filtered"
        ]
        
        super().__init__(
            message=message,
            error_code="PERFORMANCE_WARNING",
            context=context,
            suggestions=suggestions,
            **kwargs
        )


def handle_exception(func):
    """Decorator to handle exceptions and convert them to ExcelWrangler errors."""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ExcelWranglerError:
            # Re-raise ExcelWrangler errors as-is
            raise
        except FileNotFoundError as e:
            raise FileProcessingError(
                message=f"File not found: {e.filename}",
                error_code="FILE_NOT_FOUND",
                context={"filename": e.filename},
                suggestions=[
                    "Check if the file path is correct",
                    "Verify that the file exists",
                    "Ensure you have read permissions"
                ],
                original_error=e
            )
        except PermissionError as e:
            raise FileProcessingError(
                message=f"Permission denied: {e.filename}",
                error_code="PERMISSION_DENIED",
                context={"filename": e.filename},
                suggestions=[
                    "Check file permissions",
                    "Close the file if it's open in another application",
                    "Run with appropriate privileges"
                ],
                original_error=e
            )
        except Exception as e:
            # Convert unexpected errors to generic ExcelWrangler errors
            raise ExcelWranglerError(
                message=f"Unexpected error in {func.__name__}: {str(e)}",
                error_code="UNEXPECTED_ERROR",
                context={"function": func.__name__},
                suggestions=[
                    "Check the input parameters",
                    "Verify the data format",
                    "Report this issue if it persists"
                ],
                original_error=e
            )
    
    return wrapper