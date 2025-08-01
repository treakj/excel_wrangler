"""
IntelligentCleaner v2 - Refactored with Strategy pattern and improved architecture.
"""

from typing import Dict, Any, Optional
import pandas as pd

from ..config.manager import get_config
from ..strategies.cleaning import CleaningStrategyFactory
from ..utils.logging import get_logger, get_performance_monitor, log_operation
from ..utils.exceptions import DataCleaningError, ProfileNotFoundError, handle_exception


class IntelligentCleaner:
    """
    Intelligent data cleaner with strategy-based architecture.
    
    Uses configurable cleaning strategies for different regional profiles
    and provides comprehensive logging and error handling.
    """
    
    def __init__(self, profile: Optional[str] = None, config_path: Optional[str] = None):
        """
        Initialize the IntelligentCleaner.
        
        Args:
            profile: Regional profile to use (None for default from config)
            config_path: Optional path to configuration file
        """
        self.config = get_config() if config_path is None else get_config().load_config(config_path)
        self.profile_name = profile or self.config.default_profile
        
        # Validate profile exists
        if self.profile_name not in self.config.profiles:
            available_profiles = list(self.config.profiles.keys())
            raise ProfileNotFoundError(self.profile_name, available_profiles)
        
        self.profile_config = self.config.get_profile(self.profile_name)
        self.strategy = CleaningStrategyFactory.create_strategy(self.profile_name, self.profile_config)
        
        self.logger = get_logger("cleaner")
        self.performance_monitor = get_performance_monitor("cleaner")
        
        self.logger.info(f"Initialized IntelligentCleaner with profile: {self.profile_name}")
    
    @log_operation("Auto-clean DataFrame")
    @handle_exception
    def auto_clean(
        self, 
        df: pd.DataFrame, 
        custom_rules: Optional[Dict[str, Any]] = None
    ) -> pd.DataFrame:
        """
        Automatically clean DataFrame using profile-specific rules.
        
        Args:
            df: DataFrame to clean
            custom_rules: Custom rules to override profile defaults
        
        Returns:
            Cleaned DataFrame
        
        Raises:
            DataCleaningError: If cleaning fails
        """
        if df.empty:
            self.logger.warning("Received empty DataFrame for cleaning")
            return df.copy()
        
        self.performance_monitor.log_dataframe_info(df, "Input DataFrame")
        
        with self.performance_monitor.measure_time("auto_clean", shape=df.shape):
            try:
                cleaned_df = self.strategy.clean_dataframe(df, custom_rules)
                
                self.performance_monitor.log_dataframe_info(cleaned_df, "Cleaned DataFrame")
                
                # Log cleaning summary
                summary = self.get_cleaning_summary(df, cleaned_df)
                self.logger.info(f"Cleaning summary: {summary}")
                
                return cleaned_df
                
            except Exception as e:
                raise DataCleaningError(
                    f"Failed to clean DataFrame: {str(e)}",
                    error_code="CLEANING_FAILED",
                    context={
                        "original_shape": df.shape,
                        "profile": self.profile_name,
                        "custom_rules": custom_rules
                    },
                    suggestions=[
                        "Check if the DataFrame contains valid data",
                        "Try with a different profile",
                        "Verify custom rules are correctly formatted"
                    ],
                    original_error=e
                )
    
    @log_operation("Clean specific column")
    @handle_exception
    def clean_specific_column(
        self, 
        df: pd.DataFrame, 
        column: str, 
        data_type: str,
        custom_rules: Optional[Dict[str, Any]] = None
    ) -> pd.DataFrame:
        """
        Clean a specific column with explicit type conversion.
        
        Args:
            df: DataFrame containing the column
            column: Column name to clean
            data_type: Target data type ('number', 'date', 'text')
            custom_rules: Custom rules for conversion
        
        Returns:
            DataFrame with the specified column cleaned
        
        Raises:
            DataCleaningError: If column cleaning fails
        """
        if df.empty:
            return df.copy()
        
        if column not in df.columns:
            raise DataCleaningError(
                f"Column '{column}' not found in DataFrame",
                error_code="COLUMN_NOT_FOUND",
                context={"column": column, "available_columns": list(df.columns)},
                suggestions=[
                    "Check the column name spelling",
                    "Use one of the available columns",
                    "Clean column names first using normalize_column_names"
                ]
            )
        
        with self.performance_monitor.measure_time("clean_specific_column", column=column, data_type=data_type):
            try:
                result_df = df.copy()
                
                if data_type == 'number':
                    result_df[column] = self.strategy._convert_to_numeric(result_df[column])
                elif data_type == 'date':
                    result_df[column] = self.strategy._convert_to_date(result_df[column])
                elif data_type == 'text':
                    result_df[column] = result_df[column].astype(str)
                else:
                    raise DataCleaningError(
                        f"Unsupported data type: {data_type}",
                        error_code="UNSUPPORTED_DATA_TYPE",
                        context={"data_type": data_type},
                        suggestions=["Use 'number', 'date', or 'text' as data_type"]
                    )
                
                self.logger.info(f"Successfully cleaned column '{column}' as {data_type}")
                return result_df
                
            except Exception as e:
                raise DataCleaningError(
                    f"Failed to clean column '{column}': {str(e)}",
                    error_code="COLUMN_CLEANING_FAILED",
                    context={"column": column, "data_type": data_type},
                    original_error=e
                )
    
    def normalize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize column names using profile-specific rules.
        
        Args:
            df: DataFrame with columns to normalize
            
        Returns:
            DataFrame with normalized column names
        """
        if df.empty:
            return df.copy()
        
        with self.performance_monitor.measure_time("normalize_column_names"):
            return self.strategy.normalize_column_names(df)
    
    def detect_and_convert_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect and convert data types using profile-specific patterns.
        
        Args:
            df: DataFrame to analyze and convert
            
        Returns:
            DataFrame with converted data types
        """
        if df.empty:
            return df.copy()
        
        with self.performance_monitor.measure_time("detect_and_convert_types"):
            return self.strategy.detect_and_convert_types(df)
    
    def remove_summary_rows(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Remove summary/total rows using profile-specific keywords.
        
        Args:
            df: DataFrame to clean
            
        Returns:
            DataFrame with summary rows removed
        """
        if df.empty:
            return df.copy()
        
        with self.performance_monitor.measure_time("remove_summary_rows"):
            return self.strategy.remove_summary_rows(df)
    
    def handle_merged_cells(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Handle merged cells by forward-filling values intelligently.
        
        Args:
            df: DataFrame with potential merged cells
            
        Returns:
            DataFrame with merged cells handled
        """
        if df.empty:
            return df.copy()
        
        with self.performance_monitor.measure_time("handle_merged_cells"):
            return self.strategy.handle_merged_cells(df)
    
    def get_cleaning_summary(
        self, 
        original_df: pd.DataFrame, 
        cleaned_df: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Generate a comprehensive summary of cleaning operations.
        
        Args:
            original_df: Original DataFrame before cleaning
            cleaned_df: DataFrame after cleaning
        
        Returns:
            Dictionary with detailed cleaning statistics
        """
        summary = {
            'profile_used': self.profile_name,
            'original_shape': original_df.shape,
            'cleaned_shape': cleaned_df.shape,
            'rows_removed': original_df.shape[0] - cleaned_df.shape[0],
            'columns_removed': original_df.shape[1] - cleaned_df.shape[1],
            'data_types_detected': {},
            'memory_usage_reduction': 0.0,
            'cleaning_operations': []
        }
        
        # Analyze data types in cleaned DataFrame
        for col in cleaned_df.columns:
            dtype = str(cleaned_df[col].dtype)
            if dtype not in summary['data_types_detected']:
                summary['data_types_detected'][dtype] = 0
            summary['data_types_detected'][dtype] += 1
        
        # Calculate memory usage reduction
        try:
            original_memory = original_df.memory_usage(deep=True).sum()
            cleaned_memory = cleaned_df.memory_usage(deep=True).sum()
            summary['memory_usage_reduction'] = (original_memory - cleaned_memory) / original_memory * 100
        except Exception:
            summary['memory_usage_reduction'] = 0.0
        
        # Add operation details
        if summary['rows_removed'] > 0:
            summary['cleaning_operations'].append(f"Removed {summary['rows_removed']} rows")
        
        if summary['columns_removed'] > 0:
            summary['cleaning_operations'].append(f"Removed {summary['columns_removed']} columns")
        
        if summary['data_types_detected']:
            summary['cleaning_operations'].append("Detected and converted data types")
        
        return summary
    
    def get_profile_info(self) -> Dict[str, Any]:
        """
        Get information about the current profile configuration.
        
        Returns:
            Dictionary with profile information
        """
        return {
            'profile_name': self.profile_name,
            'cleaning_config': self.profile_config.cleaning.dict(),
            'extraction_config': self.profile_config.extraction.dict(),
            'available_strategies': CleaningStrategyFactory.get_available_strategies()
        }
    
    def switch_profile(self, new_profile: str) -> None:
        """
        Switch to a different cleaning profile.
        
        Args:
            new_profile: Name of the new profile to use
            
        Raises:
            ProfileNotFoundError: If the profile doesn't exist
        """
        if new_profile not in self.config.profiles:
            available_profiles = list(self.config.profiles.keys())
            raise ProfileNotFoundError(new_profile, available_profiles)
        
        self.profile_name = new_profile
        self.profile_config = self.config.get_profile(new_profile)
        self.strategy = CleaningStrategyFactory.create_strategy(new_profile, self.profile_config)
        
        self.logger.info(f"Switched to profile: {new_profile}")
    
    @classmethod
    def get_available_profiles(cls) -> list:
        """Get list of available cleaning profiles."""
        config = get_config()
        return list(config.profiles.keys())
    
    def __repr__(self) -> str:
        """String representation of the cleaner."""
        return f"IntelligentCleaner(profile='{self.profile_name}')"