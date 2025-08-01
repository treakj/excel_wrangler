"""
Cleaning strategies using Strategy pattern.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np
import re

from ..config.manager import get_config
from ..config.settings import ProfileConfig
from ..utils.logging import get_logger, performance_monitor, log_operation
from ..utils.exceptions import DataCleaningError, DataTypeDetectionError, handle_exception


class CleaningStrategy(ABC):
    """Abstract base class for data cleaning strategies."""
    
    def __init__(self, profile_config: ProfileConfig):
        """
        Initialize cleaning strategy.
        
        Args:
            profile_config: Profile configuration to use
        """
        self.profile_config = profile_config
        self.logger = get_logger("cleaning")
    
    @abstractmethod
    def clean_dataframe(self, df: pd.DataFrame, custom_rules: Dict[str, Any] = None) -> pd.DataFrame:
        """Clean the entire DataFrame."""
        pass
    
    @abstractmethod
    def normalize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize column names."""
        pass
    
    @abstractmethod
    def detect_and_convert_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect and convert data types."""
        pass
    
    @abstractmethod
    def remove_summary_rows(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove summary/total rows."""
        pass
    
    @abstractmethod
    def handle_merged_cells(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle merged cells."""
        pass


class BrazilianCleaningStrategy(CleaningStrategy):
    """Cleaning strategy optimized for Brazilian Excel reports."""
    
    @performance_monitor("brazilian_clean_dataframe")
    @log_operation("Brazilian DataFrame cleaning")
    @handle_exception
    def clean_dataframe(self, df: pd.DataFrame, custom_rules: Dict[str, Any] = None) -> pd.DataFrame:
        """Clean DataFrame using Brazilian-specific rules."""
        if df.empty:
            return df.copy()
        
        # Get cleaning configuration
        cleaning_config = self.profile_config.cleaning
        rules = custom_rules or {}
        
        # Create a copy to avoid modifying original
        cleaned_df = df.copy()
        
        # Step 1: Remove summary/total rows
        if rules.get('remove_summary_rows', True):
            cleaned_df = self.remove_summary_rows(cleaned_df)
        
        # Step 2: Handle merged cells
        if rules.get('handle_merged_cells', True):
            cleaned_df = self.handle_merged_cells(cleaned_df)
        
        # Step 3: Normalize column names
        if rules.get('normalize_columns', cleaning_config.normalize_columns):
            cleaned_df = self.normalize_column_names(cleaned_df)
        
        # Step 4: Detect and convert data types
        if rules.get('convert_types', True):
            cleaned_df = self.detect_and_convert_types(cleaned_df)
        
        # Step 5: Remove empty rows and columns
        if rules.get('remove_empty', True):
            cleaned_df = self._remove_empty_rows_cols(cleaned_df)
        
        # Step 6: Handle duplicate headers
        if rules.get('remove_duplicate_headers', True):
            cleaned_df = self._handle_duplicate_headers(cleaned_df)
        
        self.logger.info(f"Cleaning completed: {df.shape} -> {cleaned_df.shape}")
        return cleaned_df
    
    @performance_monitor("normalize_column_names")
    def normalize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize column names using Brazilian conventions."""
        if df.empty:
            return df
        
        # Check if first row contains headers
        if self._is_header_row(df.iloc[0] if len(df) > 0 else None):
            # Use first row as column names
            new_columns = []
            for col_val in df.iloc[0]:
                if pd.isna(col_val):
                    new_columns.append('unnamed_column')
                else:
                    normalized = self._normalize_column_name(str(col_val))
                    new_columns.append(normalized)
            
            df.columns = new_columns
            df = df.iloc[1:].reset_index(drop=True)
        else:
            # Generate generic column names
            new_columns = [f'col_{i}' for i in range(len(df.columns))]
            df.columns = new_columns
        
        # Handle duplicate column names
        df = self._handle_duplicate_column_names(df)
        return df
    
    @performance_monitor("detect_and_convert_types")
    def detect_and_convert_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect and convert data types using Brazilian patterns."""
        if df.empty:
            return df
        
        converted_df = df.copy()
        
        for col in converted_df.columns:
            try:
                series = converted_df[col]
                data_type = self._detect_data_type(series)
                
                if data_type == 'number':
                    converted_df[col] = self._convert_to_numeric(series)
                elif data_type == 'date':
                    converted_df[col] = self._convert_to_date(series)
                # Text columns are left as-is
                
            except Exception as e:
                self.logger.warning(f"Failed to convert column '{col}': {e}")
                continue
        
        return converted_df
    
    def remove_summary_rows(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove rows containing Brazilian summary keywords."""
        if df.empty:
            return df
        
        keywords = self.profile_config.cleaning.remove_summary_keywords
        keywords_lower = [kw.lower() for kw in keywords]
        
        # Use vectorized operations for better performance
        mask = pd.Series([False] * len(df))
        
        for col in df.columns:
            col_str = df[col].astype(str).str.lower()
            for keyword in keywords_lower:
                mask |= col_str.str.contains(keyword, na=False, regex=False)
        
        # Remove rows where mask is True
        cleaned_df = df[~mask].reset_index(drop=True)
        
        removed_count = len(df) - len(cleaned_df)
        if removed_count > 0:
            self.logger.info(f"Removed {removed_count} summary rows")
        
        return cleaned_df
    
    @performance_monitor("handle_merged_cells")
    def handle_merged_cells(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle merged cells using smart forward fill."""
        if df.empty:
            return df
        
        filled_df = df.copy()
        max_fill = self.profile_config.cleaning.smart_forward_fill_limit
        
        for col in filled_df.columns:
            filled_df[col] = self._smart_forward_fill(filled_df[col], max_fill)
        
        return filled_df
    
    def _smart_forward_fill(self, series: pd.Series, max_consecutive: int = 10) -> pd.Series:
        """Smart forward fill that doesn't fill too many consecutive NaNs."""
        result = series.copy()
        consecutive_na_count = 0
        last_valid_value = None
        
        for i in range(len(series)):
            if pd.isna(series.iloc[i]):
                consecutive_na_count += 1
                if consecutive_na_count <= max_consecutive and last_valid_value is not None:
                    result.iloc[i] = last_valid_value
            else:
                consecutive_na_count = 0
                last_valid_value = series.iloc[i]
        
        return result
    
    def _is_header_row(self, row_data: pd.Series) -> bool:
        """Determine if a row looks like headers."""
        if row_data is None or row_data.empty:
            return False
        
        header_keywords = self.profile_config.header_keywords
        non_null_values = row_data.dropna()
        
        if len(non_null_values) == 0:
            return False
        
        # Count header-like words
        header_like_count = 0
        for value in non_null_values:
            value_str = str(value).lower().strip()
            if any(keyword in value_str for keyword in header_keywords):
                header_like_count += 1
        
        # If more than 30% look like headers, consider it a header row
        return header_like_count / len(non_null_values) > 0.3
    
    def _normalize_column_name(self, column_name: str) -> str:
        """Normalize a single column name."""
        if not isinstance(column_name, str):
            column_name = str(column_name)
        
        # Convert to lowercase
        normalized = column_name.lower().strip()
        
        # Replace spaces with underscores
        normalized = re.sub(r'\s+', '_', normalized)
        
        # Remove accents
        if self.profile_config.cleaning.remove_accents:
            accent_map = {
                'á': 'a', 'à': 'a', 'ã': 'a', 'â': 'a', 'ä': 'a',
                'é': 'e', 'è': 'e', 'ê': 'e', 'ë': 'e',
                'í': 'i', 'ì': 'i', 'î': 'i', 'ï': 'i',
                'ó': 'o', 'ò': 'o', 'õ': 'o', 'ô': 'o', 'ö': 'o',
                'ú': 'u', 'ù': 'u', 'û': 'u', 'ü': 'u',
                'ç': 'c', 'ñ': 'n'
            }
            for accented, plain in accent_map.items():
                normalized = normalized.replace(accented, plain)
        
        # Apply column mappings
        for original, replacement in self.profile_config.column_mappings.items():
            if original in normalized:
                normalized = normalized.replace(original, replacement)
        
        # Remove special characters except underscores
        normalized = re.sub(r'[^a-z0-9_]', '', normalized)
        normalized = normalized.strip('_')
        
        # Ensure it doesn't start with a number
        if normalized and normalized[0].isdigit():
            normalized = 'col_' + normalized
        
        return normalized or 'unnamed_column'
    
    def _handle_duplicate_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle duplicate column names by adding suffixes."""
        columns = list(df.columns)
        seen = {}
        new_columns = []
        
        for col in columns:
            if col in seen:
                seen[col] += 1
                new_columns.append(f"{col}_{seen[col]}")
            else:
                seen[col] = 0
                new_columns.append(col)
        
        df.columns = new_columns
        return df
    
    def _detect_data_type(self, series: pd.Series) -> str:
        """Detect data type using Brazilian patterns."""
        non_null_values = series.dropna()
        
        if len(non_null_values) == 0:
            return 'empty'
        
        # Sample values for detection
        sample_size = min(10, len(non_null_values))
        sample_values = non_null_values.head(sample_size)
        
        date_count = 0
        number_count = 0
        
        for value in sample_values:
            value_str = str(value).strip()
            
            # Check for Brazilian date patterns
            if any(re.search(pattern, value_str) for pattern in self.profile_config.date_patterns):
                date_count += 1
            # Check for Brazilian number patterns
            elif any(re.match(pattern, value_str) for pattern in self.profile_config.number_patterns):
                number_count += 1
            # Check for regular numbers
            elif self._is_numeric(value_str):
                number_count += 1
        
        total = len(sample_values)
        date_ratio = date_count / total
        number_ratio = number_count / total
        
        if date_ratio > 0.6:
            return 'date'
        elif number_ratio > 0.6:
            return 'number'
        else:
            return 'text'
    
    def _is_numeric(self, value_str: str) -> bool:
        """Check if string represents a number."""
        try:
            float(value_str)
            return True
        except ValueError:
            # Try Brazilian format conversion
            try:
                self._normalize_brazilian_number(value_str)
                return True
            except ValueError:
                return False
    
    def _convert_to_numeric(self, series: pd.Series) -> pd.Series:
        """Convert series to numeric using Brazilian format rules."""
        result = series.copy()
        
        for i in range(len(series)):
            if pd.isna(series.iloc[i]):
                continue
            
            try:
                value_str = str(series.iloc[i]).strip()
                if value_str == '' or value_str.lower() in ['nan', 'null', 'none']:
                    result.iloc[i] = np.nan
                    continue
                
                numeric_value = self._normalize_brazilian_number(value_str)
                result.iloc[i] = numeric_value
                
            except (ValueError, TypeError):
                continue
        
        return pd.to_numeric(result, errors='coerce')
    
    def _normalize_brazilian_number(self, value: str) -> float:
        """Convert Brazilian number format to float."""
        if not isinstance(value, str):
            value = str(value)
        
        # Remove currency symbols
        for symbol in self.profile_config.cleaning.currency_symbols:
            value = value.replace(symbol, '').strip()
        
        # Handle negative numbers in parentheses
        if value.startswith('(') and value.endswith(')'):
            value = '-' + value[1:-1]
        
        # Check Brazilian number patterns
        for pattern in self.profile_config.number_patterns:
            if re.match(pattern, value):
                # Convert: 1.234.567,89 -> 1234567.89
                parts = value.split(',')
                if len(parts) == 2:
                    integer_part = parts[0].replace('.', '')
                    decimal_part = parts[1]
                    return float(f"{integer_part}.{decimal_part}")
                else:
                    return float(value.replace('.', ''))
        
        # Try standard conversion
        return float(value)
    
    def _convert_to_date(self, series: pd.Series) -> pd.Series:
        """Convert series to datetime using Brazilian format rules."""
        result = series.copy()
        
        for i in range(len(series)):
            if pd.isna(series.iloc[i]):
                continue
            
            try:
                value_str = str(series.iloc[i]).strip()
                if value_str == '' or value_str.lower() in ['nan', 'null', 'none']:
                    result.iloc[i] = np.nan
                    continue
                
                iso_date = self._normalize_brazilian_date(value_str)
                result.iloc[i] = iso_date
                
            except (ValueError, TypeError):
                continue
        
        return pd.to_datetime(result, errors='coerce')
    
    def _normalize_brazilian_date(self, value: str) -> str:
        """Normalize Brazilian date formats to ISO format."""
        if not isinstance(value, str):
            value = str(value)
        
        value = value.strip()
        
        # Pattern: dd/mm/yyyy or dd/mm/yy
        match = re.match(r'(\d{1,2})/(\d{1,2})/(\d{2,4})', value)
        if match:
            day, month, year = match.groups()
            if len(year) == 2:
                year = '20' + year if int(year) < 50 else '19' + year
            return f"{year.zfill(4)}-{month.zfill(2)}-{day.zfill(2)}"
        
        # Pattern: dd-mm-yyyy or dd-mm-yy
        match = re.match(r'(\d{1,2})-(\d{1,2})-(\d{2,4})', value)
        if match:
            day, month, year = match.groups()
            if len(year) == 2:
                year = '20' + year if int(year) < 50 else '19' + year
            return f"{year.zfill(4)}-{month.zfill(2)}-{day.zfill(2)}"
        
        # Pattern: dd.mm.yyyy
        match = re.match(r'(\d{1,2})\.(\d{1,2})\.(\d{4})', value)
        if match:
            day, month, year = match.groups()
            return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        
        return value
    
    def _remove_empty_rows_cols(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove completely empty rows and columns."""
        if df.empty:
            return df
        
        # Remove empty rows
        empty_rows = df.isnull().all(axis=1) | (df.astype(str).str.strip() == '').all(axis=1)
        df_clean = df[~empty_rows]
        
        # Remove empty columns
        empty_cols = df_clean.isnull().all(axis=0) | (df_clean.astype(str).str.strip() == '').all(axis=0)
        df_clean = df_clean.loc[:, ~empty_cols]
        
        return df_clean.reset_index(drop=True)
    
    def _handle_duplicate_headers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate header rows."""
        if df.empty or len(df) < 2:
            return df
        
        rows_to_remove = []
        column_names_lower = [str(col).lower().strip() for col in df.columns]
        
        for idx in range(len(df)):
            row_values_lower = [str(val).lower().strip() if not pd.isna(val) else '' 
                              for val in df.iloc[idx]]
            
            # Check if row matches column names
            matches = sum(1 for col, val in zip(column_names_lower, row_values_lower) 
                         if col and val and (col == val or col in val or val in col))
            
            if matches >= len([col for col in column_names_lower if col]) * 0.5:
                rows_to_remove.append(idx)
        
        if rows_to_remove:
            return df.drop(rows_to_remove).reset_index(drop=True)
        
        return df


class GenericCleaningStrategy(CleaningStrategy):
    """Generic cleaning strategy for international formats."""
    
    def clean_dataframe(self, df: pd.DataFrame, custom_rules: Dict[str, Any] = None) -> pd.DataFrame:
        """Clean DataFrame using generic rules."""
        # Implementation similar to Brazilian but with different patterns
        # This is a simplified version - in practice, you'd implement full generic logic
        return df
    
    def normalize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize column names using generic conventions."""
        return df
    
    def detect_and_convert_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect and convert data types using generic patterns."""
        return df
    
    def remove_summary_rows(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove summary rows using generic keywords."""
        return df
    
    def handle_merged_cells(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle merged cells."""
        return df


class CleaningStrategyFactory:
    """Factory for creating cleaning strategies."""
    
    _strategies = {
        'brazilian': BrazilianCleaningStrategy,
        'generic': GenericCleaningStrategy
    }
    
    @classmethod
    def create_strategy(cls, profile_name: str, profile_config: ProfileConfig) -> CleaningStrategy:
        """
        Create a cleaning strategy for the specified profile.
        
        Args:
            profile_name: Name of the profile
            profile_config: Profile configuration
            
        Returns:
            CleaningStrategy instance
        """
        strategy_class = cls._strategies.get(profile_name.lower())
        
        if not strategy_class:
            # Default to generic strategy
            strategy_class = GenericCleaningStrategy
        
        return strategy_class(profile_config)
    
    @classmethod
    def register_strategy(cls, name: str, strategy_class: type):
        """Register a new cleaning strategy."""
        cls._strategies[name.lower()] = strategy_class
    
    @classmethod
    def get_available_strategies(cls) -> List[str]:
        """Get list of available strategy names."""
        return list(cls._strategies.keys())