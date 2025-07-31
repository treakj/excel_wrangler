"""
FlexibleExtractor - Extract data from Excel files using anchor-based positioning.
"""

from typing import Dict, Any, Optional, Union, List
import pandas as pd
import numpy as np
from dataclasses import dataclass
import re


@dataclass
class RangeSpec:
    """Specification for data extraction range relative to an anchor."""
    cols_before: int = 0
    cols_after: int = 0
    rows_skip_after: int = 0
    rows_take: Union[int, str] = 'until_blank'
    stop_column: Optional[str] = None


class FlexibleExtractor:
    """
    Extract data from Excel files using flexible anchor-based positioning.
    
    Supports fuzzy matching for anchors and multiple strategies for determining
    data boundaries.
    """
    
    def __init__(self, fuzzy_threshold: float = 0.8):
        """
        Initialize the FlexibleExtractor.
        
        Args:
            fuzzy_threshold: Threshold for fuzzy string matching (0.0 to 1.0)
        """
        self.fuzzy_threshold = fuzzy_threshold
    
    def extract(self,
                file_path: str,
                sheet: str = None,
                anchor: str = None,
                range_spec: Union[Dict, RangeSpec] = None,
                multiple_anchors: List[str] = None) -> pd.DataFrame:
        """
        Extract data from Excel file using anchor-based positioning.
        
        Args:
            file_path: Path to the Excel file
            sheet: Sheet name (None for first sheet)
            anchor: Anchor text to locate the data
            range_spec: Range specification for extraction
            multiple_anchors: List of anchors for complex tables
        
        Returns:
            Extracted DataFrame
        """
        # Read the Excel file
        if sheet:
            df = pd.read_excel(file_path, sheet_name=sheet, header=None)
        else:
            df = pd.read_excel(file_path, header=None)
        
        # Convert range_spec dict to RangeSpec object if needed
        if isinstance(range_spec, dict):
            range_spec = RangeSpec(**range_spec)
        elif range_spec is None:
            range_spec = RangeSpec()
        
        # Handle multiple anchors
        if multiple_anchors:
            return self._extract_with_multiple_anchors(df, multiple_anchors, range_spec)
        
        # Single anchor extraction
        if not anchor:
            raise ValueError("Either 'anchor' or 'multiple_anchors' must be provided")
        
        return self._extract_with_single_anchor(df, anchor, range_spec)
    
    def _extract_with_single_anchor(self, df: pd.DataFrame, anchor: str, range_spec: RangeSpec) -> pd.DataFrame:
        """Extract data using a single anchor point."""
        
        # Find the anchor position
        anchor_pos = self._find_anchor(df, anchor)
        if anchor_pos is None:
            raise ValueError(f"Anchor '{anchor}' not found in the sheet")
        
        anchor_row, anchor_col = anchor_pos
        
        # Calculate extraction boundaries
        start_col = max(0, anchor_col - range_spec.cols_before)
        end_col = min(len(df.columns) - 1, anchor_col + range_spec.cols_after)
        start_row = anchor_row + 1 + range_spec.rows_skip_after
        
        # Determine end row based on strategy
        end_row = self._determine_end_row(df, start_row, start_col, end_col, range_spec)
        
        if start_row > end_row:
            raise ValueError("Invalid range specification results in empty data")
        
        # Extract the data
        extracted_data = df.iloc[start_row:end_row+1, start_col:end_col+1].copy()
        
        # Reset column names to be sequential
        extracted_data.columns = range(len(extracted_data.columns))
        
        # Reset index
        extracted_data.reset_index(drop=True, inplace=True)
        
        return extracted_data
    
    def _extract_with_multiple_anchors(self, df: pd.DataFrame, anchors: List[str], range_spec: RangeSpec) -> pd.DataFrame:
        """Extract data using multiple anchor points for complex tables."""
        
        anchor_positions = []
        for anchor in anchors:
            pos = self._find_anchor(df, anchor)
            if pos:
                anchor_positions.append((anchor, pos))
        
        if not anchor_positions:
            raise ValueError("None of the specified anchors were found")
        
        # For multiple anchors, use the first one as the primary anchor
        # and adjust the range based on the positions of others
        primary_anchor, (anchor_row, anchor_col) = anchor_positions[0]
        
        # Calculate boundaries considering all anchors
        min_col = min(pos[1] for _, pos in anchor_positions) - range_spec.cols_before
        max_col = max(pos[1] for _, pos in anchor_positions) + range_spec.cols_after
        
        start_col = max(0, min_col)
        end_col = min(len(df.columns) - 1, max_col)
        start_row = anchor_row + 1 + range_spec.rows_skip_after
        
        # Determine end row
        end_row = self._determine_end_row(df, start_row, start_col, end_col, range_spec)
        
        # Extract the data
        extracted_data = df.iloc[start_row:end_row+1, start_col:end_col+1].copy()
        extracted_data.columns = range(len(extracted_data.columns))
        extracted_data.reset_index(drop=True, inplace=True)
        
        return extracted_data
    
    def _find_anchor(self, df: pd.DataFrame, anchor: str) -> Optional[tuple]:
        """
        Find the position of an anchor text in the dataframe.
        
        Uses exact match first, then fuzzy matching if needed.
        """
        # First try exact match (case-insensitive)
        for row_idx in range(len(df)):
            for col_idx in range(len(df.columns)):
                cell_value = df.iloc[row_idx, col_idx]
                if pd.isna(cell_value):
                    continue
                
                cell_str = str(cell_value).strip().lower()
                anchor_lower = anchor.lower().strip()
                
                if cell_str == anchor_lower:
                    return (row_idx, col_idx)
        
        # If exact match fails, try fuzzy matching
        return self._find_anchor_fuzzy(df, anchor)
    
    def _find_anchor_fuzzy(self, df: pd.DataFrame, anchor: str) -> Optional[tuple]:
        """Find anchor using fuzzy string matching."""
        
        best_match = None
        best_score = 0.0
        anchor_lower = anchor.lower().strip()
        
        for row_idx in range(len(df)):
            for col_idx in range(len(df.columns)):
                cell_value = df.iloc[row_idx, col_idx]
                if pd.isna(cell_value):
                    continue
                
                cell_str = str(cell_value).strip().lower()
                
                # Calculate similarity score
                score = self._calculate_similarity(anchor_lower, cell_str)
                
                if score > best_score and score >= self.fuzzy_threshold:
                    best_score = score
                    best_match = (row_idx, col_idx)
        
        return best_match
    
    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """Calculate similarity between two strings using Levenshtein distance."""
        
        if str1 == str2:
            return 1.0
        
        if not str1 or not str2:
            return 0.0
        
        # Simple Levenshtein distance implementation
        len1, len2 = len(str1), len(str2)
        
        # Create distance matrix
        matrix = [[0] * (len2 + 1) for _ in range(len1 + 1)]
        
        # Initialize first row and column
        for i in range(len1 + 1):
            matrix[i][0] = i
        for j in range(len2 + 1):
            matrix[0][j] = j
        
        # Fill the matrix
        for i in range(1, len1 + 1):
            for j in range(1, len2 + 1):
                cost = 0 if str1[i-1] == str2[j-1] else 1
                matrix[i][j] = min(
                    matrix[i-1][j] + 1,      # deletion
                    matrix[i][j-1] + 1,      # insertion
                    matrix[i-1][j-1] + cost  # substitution
                )
        
        # Calculate similarity score
        max_len = max(len1, len2)
        distance = matrix[len1][len2]
        similarity = 1.0 - (distance / max_len)
        
        return similarity
    
    def _determine_end_row(self, df: pd.DataFrame, start_row: int, start_col: int, 
                          end_col: int, range_spec: RangeSpec) -> int:
        """Determine the end row based on the range specification strategy."""
        
        if isinstance(range_spec.rows_take, int):
            # Fixed number of rows
            return min(len(df) - 1, start_row + range_spec.rows_take - 1)
        
        elif range_spec.rows_take == 'until_blank':
            return self._find_end_row_until_blank(df, start_row, start_col, end_col, range_spec.stop_column)
        
        elif range_spec.rows_take == 'until_keyword':
            # This would need additional parameters for keywords
            return self._find_end_row_until_keyword(df, start_row, start_col, end_col)
        
        elif range_spec.rows_take == 'until_formula':
            return self._find_end_row_until_formula(df, start_row, start_col, end_col)
        
        else:
            # Default to until blank
            return self._find_end_row_until_blank(df, start_row, start_col, end_col, range_spec.stop_column)
    
    def _find_end_row_until_blank(self, df: pd.DataFrame, start_row: int, 
                                 start_col: int, end_col: int, stop_column: str = None) -> int:
        """Find end row by stopping at blank rows."""
        
        # Determine which column to check for blanks
        check_col = start_col  # Default to first column
        
        if stop_column:
            # Find the column with the stop_column name
            for col_idx in range(start_col, end_col + 1):
                if col_idx < len(df.columns):
                    # Check if any cell in the header area contains the stop_column text
                    for header_row in range(max(0, start_row - 5), start_row):
                        if header_row < len(df):
                            cell_value = df.iloc[header_row, col_idx]
                            if not pd.isna(cell_value) and stop_column.lower() in str(cell_value).lower():
                                check_col = col_idx
                                break
        
        # Find the end row
        end_row = start_row
        consecutive_blanks = 0
        
        for row_idx in range(start_row, len(df)):
            # Check the specified column for blanks
            cell_value = df.iloc[row_idx, check_col] if check_col < len(df.columns) else None
            
            if pd.isna(cell_value) or str(cell_value).strip() == '':
                consecutive_blanks += 1
                if consecutive_blanks >= 2:  # Stop after 2 consecutive blank rows
                    break
            else:
                consecutive_blanks = 0
                end_row = row_idx
        
        return end_row
    
    def _find_end_row_until_keyword(self, df: pd.DataFrame, start_row: int, 
                                   start_col: int, end_col: int, 
                                   keywords: List[str] = None) -> int:
        """Find end row by stopping at specific keywords."""
        
        if not keywords:
            keywords = ['total', 'subtotal', 'soma', 'sum', 'grand total', 'total geral']
        
        keywords_lower = [kw.lower() for kw in keywords]
        
        for row_idx in range(start_row, len(df)):
            # Check all columns in the range for keywords
            for col_idx in range(start_col, min(end_col + 1, len(df.columns))):
                cell_value = df.iloc[row_idx, col_idx]
                if pd.isna(cell_value):
                    continue
                
                cell_str = str(cell_value).lower().strip()
                if any(keyword in cell_str for keyword in keywords_lower):
                    return max(start_row, row_idx - 1)  # Return row before the keyword
        
        return len(df) - 1  # If no keyword found, return last row
    
    def _find_end_row_until_formula(self, df: pd.DataFrame, start_row: int, 
                                   start_col: int, end_col: int) -> int:
        """Find end row by detecting Excel formulas (basic implementation)."""
        
        # This is a simplified implementation
        # In a real scenario, you'd need access to the actual Excel formulas
        # which pandas doesn't provide by default
        
        for row_idx in range(start_row, len(df)):
            for col_idx in range(start_col, min(end_col + 1, len(df.columns))):
                cell_value = df.iloc[row_idx, col_idx]
                if pd.isna(cell_value):
                    continue
                
                cell_str = str(cell_value).strip()
                # Look for formula-like patterns or calculated values
                if (cell_str.startswith('=') or 
                    re.match(r'^[A-Z]+\([^)]*\)$', cell_str) or  # Function-like pattern
                    'SUM' in cell_str.upper() or 
                    'TOTAL' in cell_str.upper()):
                    return max(start_row, row_idx - 1)
        
        return len(df) - 1
    
    def extract_multiple_tables(self, file_path: str, sheet: str = None, 
                               table_configs: List[Dict]) -> Dict[str, pd.DataFrame]:
        """
        Extract multiple tables from the same sheet using different configurations.
        
        Args:
            file_path: Path to the Excel file
            sheet: Sheet name
            table_configs: List of configuration dictionaries, each with:
                          - name: Name for the extracted table
                          - anchor: Anchor text
                          - range_spec: Range specification
        
        Returns:
            Dictionary mapping table names to DataFrames
        """
        results = {}
        
        # Read the Excel file once
        if sheet:
            df = pd.read_excel(file_path, sheet_name=sheet, header=None)
        else:
            df = pd.read_excel(file_path, header=None)
        
        for config in table_configs:
            try:
                table_name = config.get('name', f'table_{len(results)}')
                anchor = config['anchor']
                range_spec = config.get('range_spec', {})
                
                if isinstance(range_spec, dict):
                    range_spec = RangeSpec(**range_spec)
                
                extracted_table = self._extract_with_single_anchor(df, anchor, range_spec)
                results[table_name] = extracted_table
                
            except Exception as e:
                print(f"Warning: Failed to extract table '{config.get('name', 'unnamed')}': {e}")
                continue
        
        return results
    
    def preview_anchor_location(self, file_path: str, sheet: str = None, anchor: str = None) -> Dict[str, Any]:
        """
        Preview where an anchor would be found without extracting data.
        
        Useful for debugging and verification.
        """
        # Read the Excel file
        if sheet:
            df = pd.read_excel(file_path, sheet_name=sheet, header=None)
        else:
            df = pd.read_excel(file_path, header=None)
        
        anchor_pos = self._find_anchor(df, anchor)
        
        if anchor_pos is None:
            return {
                'found': False,
                'anchor': anchor,
                'message': f'Anchor "{anchor}" not found'
            }
        
        row, col = anchor_pos
        
        # Get surrounding context
        context_start_row = max(0, row - 2)
        context_end_row = min(len(df) - 1, row + 2)
        context_start_col = max(0, col - 2)
        context_end_col = min(len(df.columns) - 1, col + 2)
        
        context = df.iloc[context_start_row:context_end_row+1, context_start_col:context_end_col+1]
        
        return {
            'found': True,
            'anchor': anchor,
            'position': {
                'row': row,
                'col': col,
                'excel_cell': f"{chr(65 + col)}{row + 1}"
            },
            'context': context.to_dict(),
            'message': f'Anchor found at row {row + 1}, column {chr(65 + col)}'
        }