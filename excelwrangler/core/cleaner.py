"""
IntelligentCleaner - Clean and normalize extracted data with regional awareness.
"""

from typing import Dict, Any, Optional, List, Union
import pandas as pd
import numpy as np
import re
from ..profiles.brazilian import BrazilianProfile


class IntelligentCleaner:
    """
    Intelligent data cleaner with support for regional formatting profiles.
    
    Automatically detects and converts data types, handles merged cells,
    and applies region-specific cleaning rules.
    """
    
    def __init__(self, profile: str = 'brazilian'):
        """
        Initialize the IntelligentCleaner.
        
        Args:
            profile: Regional profile to use ('brazilian', 'latam', 'generic')
        """
        self.profile = profile
        self._load_profile()
    
    def _load_profile(self):
        """Load the specified regional profile."""
        if self.profile == 'brazilian':
            self.profile_class = BrazilianProfile
        else:
            # For now, default to Brazilian profile
            # In the future, add other profiles like LATAM, generic, etc.
            self.profile_class = BrazilianProfile
    
    def auto_clean(self, 
                   df: pd.DataFrame, 
                   custom_rules: Dict[str, Any] = None) -> pd.DataFrame:
        """
        Automatically clean DataFrame using profile-specific rules.
        
        Args:
            df: DataFrame to clean
            custom_rules: Custom rules to override profile defaults
        
        Returns:
            Cleaned DataFrame
        """
        if df.empty:
            return df.copy()
        
        # Get cleaning rules
        rules = self.profile_class.get_cleaning_rules()
        if custom_rules:
            rules.update(custom_rules)
        
        # Make a copy to avoid modifying the original
        cleaned_df = df.copy()
        
        # Step 1: Remove summary/total rows
        if rules.get('remove_summary_keywords'):
            cleaned_df = self._remove_summary_rows(cleaned_df, rules['remove_summary_keywords'])
        
        # Step 2: Handle merged cells and fill forward
        cleaned_df = self._handle_merged_cells(cleaned_df)
        
        # Step 3: Normalize column names
        if rules.get('normalize_columns', True):
            cleaned_df = self._normalize_column_names(cleaned_df)
        
        # Step 4: Detect and convert data types
        cleaned_df = self._auto_convert_types(cleaned_df, rules)
        
        # Step 5: Remove completely empty rows/columns
        cleaned_df = self._remove_empty_rows_cols(cleaned_df)
        
        # Step 6: Handle duplicated headers
        cleaned_df = self._handle_duplicate_headers(cleaned_df)
        
        return cleaned_df
    
    def _remove_summary_rows(self, df: pd.DataFrame, keywords: List[str]) -> pd.DataFrame:
        """Remove rows that contain summary/total keywords."""
        if df.empty:
            return df
        
        keywords_lower = [kw.lower() for kw in keywords]
        rows_to_remove = []
        
        for idx in range(len(df)):
            row_values = df.iloc[idx].astype(str).str.lower()
            
            # Check if any cell in the row contains summary keywords
            for cell_value in row_values:
                if any(keyword in cell_value for keyword in keywords_lower):
                    rows_to_remove.append(idx)
                    break
        
        if rows_to_remove:
            return df.drop(rows_to_remove).reset_index(drop=True)
        
        return df
    
    def _handle_merged_cells(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle merged cells by forward-filling values."""
        if df.empty:
            return df
        
        # Forward fill each column to handle merged cells
        # This assumes that merged cells in Excel appear as NaN in pandas
        filled_df = df.copy()
        
        for col in filled_df.columns:
            # Forward fill within reasonable limits (not more than 10 consecutive NaNs)
            filled_df[col] = self._smart_forward_fill(filled_df[col])
        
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
    
    def _normalize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize column names using profile-specific rules."""
        if df.empty:
            return df
        
        # If the first row looks like headers, use it
        potential_headers = df.iloc[0] if len(df) > 0 else None
        
        if self._is_header_row(potential_headers):
            # Use the first row as column names
            new_columns = []
            for col_val in potential_headers:
                if pd.isna(col_val):
                    new_columns.append('unnamed_column')
                else:
                    normalized = self.profile_class.normalize_column_name(str(col_val))
                    new_columns.append(normalized)
            
            df.columns = new_columns
            # Remove the header row from data
            df = df.iloc[1:].reset_index(drop=True)
        else:
            # Generate column names
            new_columns = [f'col_{i}' for i in range(len(df.columns))]
            df.columns = new_columns
        
        # Handle duplicate column names
        df = self._handle_duplicate_column_names(df)
        
        return df
    
    def _is_header_row(self, row_data: pd.Series) -> bool:
        """Determine if a row looks like headers."""
        if row_data is None or row_data.empty:
            return False
        
        # Get header indicators from profile
        header_indicators = self.profile_class.get_header_indicators()
        
        non_null_values = row_data.dropna()
        if len(non_null_values) == 0:
            return False
        
        # Count how many cells contain header-like words
        header_like_count = 0
        for value in non_null_values:
            value_str = str(value).lower().strip()
            if any(indicator in value_str for indicator in header_indicators):
                header_like_count += 1
        
        # If more than 30% of non-null values look like headers, consider it a header row
        return header_like_count / len(non_null_values) > 0.3
    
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
    
    def _auto_convert_types(self, df: pd.DataFrame, rules: Dict[str, Any]) -> pd.DataFrame:
        """Automatically detect and convert data types."""
        if df.empty:
            return df
        
        converted_df = df.copy()
        
        for col in converted_df.columns:
            series = converted_df[col]
            data_type = self.profile_class.detect_data_type(series)
            
            if data_type == 'number':
                converted_df[col] = self._convert_to_numeric(series, rules)
            elif data_type == 'date':
                converted_df[col] = self._convert_to_date(series, rules)
            # Text columns are left as-is
        
        return converted_df
    
    def _convert_to_numeric(self, series: pd.Series, rules: Dict[str, Any]) -> pd.Series:
        """Convert series to numeric using profile-specific rules."""
        result = series.copy()
        
        for i in range(len(series)):
            if pd.isna(series.iloc[i]):
                continue
            
            try:
                value_str = str(series.iloc[i]).strip()
                if value_str == '' or value_str.lower() in ['nan', 'null', 'none']:
                    result.iloc[i] = np.nan
                    continue
                
                # Use profile-specific number normalization
                numeric_value = self.profile_class.normalize_number(value_str)
                result.iloc[i] = numeric_value
                
            except (ValueError, TypeError):
                # If conversion fails, keep original value
                continue
        
        # Convert to numeric, coercing errors to NaN
        return pd.to_numeric(result, errors='coerce')
    
    def _convert_to_date(self, series: pd.Series, rules: Dict[str, Any]) -> pd.Series:
        """Convert series to datetime using profile-specific rules."""
        result = series.copy()
        
        for i in range(len(series)):
            if pd.isna(series.iloc[i]):
                continue
            
            try:
                value_str = str(series.iloc[i]).strip()
                if value_str == '' or value_str.lower() in ['nan', 'null', 'none']:
                    result.iloc[i] = np.nan
                    continue
                
                # Use profile-specific date normalization
                iso_date = self.profile_class.normalize_date(value_str)
                result.iloc[i] = iso_date
                
            except (ValueError, TypeError):
                continue
        
        # Convert to datetime, coercing errors to NaT
        return pd.to_datetime(result, errors='coerce')
    
    def _remove_empty_rows_cols(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove completely empty rows and columns."""
        if df.empty:
            return df
        
        # Remove empty rows (all NaN or empty strings)
        df_clean = df.copy()
        
        # Identify rows that are completely empty
        empty_rows = df_clean.isnull().all(axis=1) | (df_clean.astype(str).str.strip() == '').all(axis=1)
        df_clean = df_clean[~empty_rows]
        
        # Identify columns that are completely empty
        empty_cols = df_clean.isnull().all(axis=0) | (df_clean.astype(str).str.strip() == '').all(axis=0)
        df_clean = df_clean.loc[:, ~empty_cols]
        
        return df_clean.reset_index(drop=True)
    
    def _handle_duplicate_headers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate header rows that sometimes appear in data."""
        if df.empty or len(df) < 2:
            return df
        
        # Check if any rows duplicate the column names
        rows_to_remove = []
        column_names_lower = [str(col).lower().strip() for col in df.columns]
        
        for idx in range(len(df)):
            row_values_lower = [str(val).lower().strip() if not pd.isna(val) else '' for val in df.iloc[idx]]
            
            # If row values match column names closely, it's likely a duplicate header
            matches = sum(1 for i, (col, val) in enumerate(zip(column_names_lower, row_values_lower)) 
                         if col and val and (col == val or col in val or val in col))
            
            if matches >= len([col for col in column_names_lower if col]) * 0.5:  # 50% match threshold
                rows_to_remove.append(idx)
        
        if rows_to_remove:
            return df.drop(rows_to_remove).reset_index(drop=True)
        
        return df
    
    def clean_specific_column(self, 
                             df: pd.DataFrame, 
                             column: Union[str, int], 
                             data_type: str,
                             custom_rules: Dict[str, Any] = None) -> pd.DataFrame:
        """
        Clean a specific column with explicit type conversion.
        
        Args:
            df: DataFrame containing the column
            column: Column name or index
            data_type: Target data type ('number', 'date', 'text')
            custom_rules: Custom rules for conversion
        
        Returns:
            DataFrame with the specified column cleaned
        """
        if df.empty:
            return df
        
        result_df = df.copy()
        rules = self.profile_class.get_cleaning_rules()
        if custom_rules:
            rules.update(custom_rules)
        
        if data_type == 'number':
            result_df[column] = self._convert_to_numeric(result_df[column], rules)
        elif data_type == 'date':
            result_df[column] = self._convert_to_date(result_df[column], rules)
        elif data_type == 'text':
            result_df[column] = result_df[column].astype(str)
        
        return result_df
    
    def get_cleaning_summary(self, original_df: pd.DataFrame, cleaned_df: pd.DataFrame) -> Dict[str, Any]:
        """
        Generate a summary of cleaning operations performed.
        
        Args:
            original_df: Original DataFrame before cleaning
            cleaned_df: DataFrame after cleaning
        
        Returns:
            Dictionary with cleaning statistics
        """
        summary = {
            'original_shape': original_df.shape,
            'cleaned_shape': cleaned_df.shape,
            'rows_removed': original_df.shape[0] - cleaned_df.shape[0],
            'columns_removed': original_df.shape[1] - cleaned_df.shape[1],
            'data_types_detected': {},
            'columns_renamed': 0
        }
        
        # Analyze data types in cleaned DataFrame
        for col in cleaned_df.columns:
            dtype = str(cleaned_df[col].dtype)
            if dtype not in summary['data_types_detected']:
                summary['data_types_detected'][dtype] = 0
            summary['data_types_detected'][dtype] += 1
        
        # Estimate columns renamed (simplified)
        if hasattr(cleaned_df.columns, '__iter__'):
            renamed_count = sum(1 for col in cleaned_df.columns if 'col_' in str(col) or '_' in str(col))
            summary['columns_renamed'] = renamed_count
        
        return summary