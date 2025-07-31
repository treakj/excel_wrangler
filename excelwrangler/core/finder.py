"""
SmartTableFinder - Automatically discover tables in Excel sheets using heuristics.
"""

from typing import List, Tuple, Optional, Dict, Any
import pandas as pd
import numpy as np
from dataclasses import dataclass


@dataclass
class TableCandidate:
    """Represents a potential table found in the worksheet."""
    start_row: int
    start_col: int
    end_row: int
    end_col: int
    confidence_score: float
    header_detected: bool = False
    data_types_detected: Dict[str, str] = None
    
    def __post_init__(self):
        if self.data_types_detected is None:
            self.data_types_detected = {}
    
    @property
    def start_cell(self) -> str:
        """Return start cell in Excel notation (e.g., 'A1')."""
        return f"{self._col_to_excel(self.start_col)}{self.start_row + 1}"
    
    @property
    def end_cell(self) -> str:
        """Return end cell in Excel notation (e.g., 'Z10')."""
        return f"{self._col_to_excel(self.end_col)}{self.end_row + 1}"
    
    def _col_to_excel(self, col_num: int) -> str:
        """Convert column number to Excel column letter(s)."""
        result = ""
        while col_num >= 0:
            result = chr(65 + (col_num % 26)) + result
            col_num = col_num // 26 - 1
            if col_num < 0:
                break
        return result


class SmartTableFinder:
    """
    Automatically discovers tables in Excel worksheets using heuristics.
    
    Uses data density, header patterns, and data type consistency to identify
    potential tables and assign confidence scores.
    """
    
    def __init__(self, 
                 min_rows: int = 3,
                 min_cols: int = 2,
                 min_density: float = 0.6,
                 header_keywords: List[str] = None):
        """
        Initialize the SmartTableFinder.
        
        Args:
            min_rows: Minimum number of rows for a valid table
            min_cols: Minimum number of columns for a valid table
            min_density: Minimum data density (non-empty cells / total cells)
            header_keywords: Keywords that indicate header rows
        """
        self.min_rows = min_rows
        self.min_cols = min_cols
        self.min_density = min_density
        self.header_keywords = header_keywords or [
            'nome', 'código', 'data', 'valor', 'produto', 'cliente',
            'name', 'code', 'date', 'value', 'product', 'customer',
            'total', 'quantidade', 'quantity', 'descrição', 'description'
        ]
    
    def find_all_tables(self, 
                       file_path: str, 
                       sheet_name: str = None,
                       hints: Dict[str, Any] = None) -> List[TableCandidate]:
        """
        Find all potential tables in the specified worksheet.
        
        Args:
            file_path: Path to the Excel file
            sheet_name: Name of the sheet to analyze (None for first sheet)
            hints: Optional hints to improve detection
        
        Returns:
            List of TableCandidate objects sorted by confidence score
        """
        # Read the Excel file
        if sheet_name:
            df = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
        else:
            df = pd.read_excel(file_path, header=None)
        
        candidates = []
        
        # Apply hints if provided
        search_areas = self._get_search_areas(df, hints)
        
        for area in search_areas:
            area_candidates = self._find_tables_in_area(df, area)
            candidates.extend(area_candidates)
        
        # Remove overlapping candidates, keeping the highest confidence
        candidates = self._remove_overlaps(candidates)
        
        # Sort by confidence score descending
        candidates.sort(key=lambda x: x.confidence_score, reverse=True)
        
        return candidates
    
    def _get_search_areas(self, df: pd.DataFrame, hints: Dict[str, Any] = None) -> List[Dict]:
        """Get areas to search for tables based on hints or full sheet."""
        if hints and 'search_areas' in hints:
            return hints['search_areas']
        
        # Default: search the entire sheet
        return [{
            'start_row': 0,
            'end_row': len(df) - 1,
            'start_col': 0,
            'end_col': len(df.columns) - 1
        }]
    
    def _find_tables_in_area(self, df: pd.DataFrame, area: Dict) -> List[TableCandidate]:
        """Find table candidates within a specific area of the sheet."""
        candidates = []
        
        start_row = area['start_row']
        end_row = min(area['end_row'], len(df) - 1)
        start_col = area['start_col']
        end_col = min(area['end_col'], len(df.columns) - 1)
        
        # Scan for potential table starting points
        for row in range(start_row, end_row - self.min_rows + 2):
            for col in range(start_col, end_col - self.min_cols + 2):
                candidate = self._analyze_potential_table(df, row, col, end_row, end_col)
                if candidate and candidate.confidence_score > 0.3:
                    candidates.append(candidate)
        
        return candidates
    
    def _analyze_potential_table(self, df: pd.DataFrame, 
                                start_row: int, start_col: int,
                                max_row: int, max_col: int) -> Optional[TableCandidate]:
        """Analyze a potential table starting at the given position."""
        
        # Find the actual boundaries of the data
        table_bounds = self._find_table_boundaries(df, start_row, start_col, max_row, max_col)
        
        if not table_bounds:
            return None
        
        end_row, end_col = table_bounds
        
        # Check minimum size requirements
        if (end_row - start_row + 1) < self.min_rows or (end_col - start_col + 1) < self.min_cols:
            return None
        
        # Extract the potential table area
        table_area = df.iloc[start_row:end_row+1, start_col:end_col+1]
        
        # Calculate confidence score
        confidence = self._calculate_confidence_score(table_area, start_row)
        
        if confidence < 0.3:
            return None
        
        # Detect if first row looks like headers
        header_detected = self._detect_headers(table_area)
        
        # Analyze data types
        data_types = self._analyze_data_types(table_area, header_detected)
        
        return TableCandidate(
            start_row=start_row,
            start_col=start_col,
            end_row=end_row,
            end_col=end_col,
            confidence_score=confidence,
            header_detected=header_detected,
            data_types_detected=data_types
        )
    
    def _find_table_boundaries(self, df: pd.DataFrame, 
                              start_row: int, start_col: int,
                              max_row: int, max_col: int) -> Optional[Tuple[int, int]]:
        """Find the actual boundaries of a table starting from a given position."""
        
        # Find end row (stop when we hit mostly empty rows)
        end_row = start_row
        empty_row_count = 0
        
        for row in range(start_row, max_row + 1):
            row_data = df.iloc[row, start_col:max_col+1]
            non_empty = row_data.count()
            
            if non_empty == 0:
                empty_row_count += 1
                if empty_row_count >= 2:  # Stop after 2 consecutive empty rows
                    break
            else:
                empty_row_count = 0
                end_row = row
        
        # Find end column (stop when we hit mostly empty columns)
        end_col = start_col
        empty_col_count = 0
        
        for col in range(start_col, max_col + 1):
            col_data = df.iloc[start_row:end_row+1, col]
            non_empty = col_data.count()
            
            if non_empty == 0:
                empty_col_count += 1
                if empty_col_count >= 2:  # Stop after 2 consecutive empty columns
                    break
            else:
                empty_col_count = 0
                end_col = col
        
        # Ensure minimum size
        if (end_row - start_row + 1) < self.min_rows or (end_col - start_col + 1) < self.min_cols:
            return None
        
        return end_row, end_col
    
    def _calculate_confidence_score(self, table_area: pd.DataFrame, start_row: int) -> float:
        """Calculate confidence score for a potential table."""
        score = 0.0
        
        # Data density score (40% of total)
        total_cells = table_area.size
        non_empty_cells = table_area.count().sum()
        density = non_empty_cells / total_cells if total_cells > 0 else 0
        score += 0.4 * min(density / self.min_density, 1.0)
        
        # Header detection score (25% of total)
        if self._detect_headers(table_area):
            score += 0.25
        
        # Data type consistency score (20% of total)
        consistency_score = self._calculate_type_consistency(table_area)
        score += 0.2 * consistency_score
        
        # Structure score (15% of total) - regular rectangular shape
        structure_score = self._calculate_structure_score(table_area)
        score += 0.15 * structure_score
        
        return min(score, 1.0)
    
    def _detect_headers(self, table_area: pd.DataFrame) -> bool:
        """Detect if the first row contains headers."""
        if len(table_area) == 0:
            return False
        
        first_row = table_area.iloc[0]
        
        # Check for header keywords
        for value in first_row:
            if pd.isna(value):
                continue
            value_str = str(value).lower().strip()
            if any(keyword in value_str for keyword in self.header_keywords):
                return True
        
        # Check if first row has different data types than subsequent rows
        if len(table_area) > 1:
            first_row_types = [type(val).__name__ for val in first_row if not pd.isna(val)]
            second_row_types = [type(val).__name__ for val in table_area.iloc[1] if not pd.isna(val)]
            
            # If first row is mostly strings and second row has numbers, likely headers
            first_str_ratio = sum(1 for t in first_row_types if t == 'str') / len(first_row_types) if first_row_types else 0
            second_num_ratio = sum(1 for t in second_row_types if t in ['int', 'float']) / len(second_row_types) if second_row_types else 0
            
            if first_str_ratio > 0.5 and second_num_ratio > 0.3:
                return True
        
        return False
    
    def _analyze_data_types(self, table_area: pd.DataFrame, has_headers: bool) -> Dict[str, str]:
        """Analyze data types for each column."""
        data_types = {}
        start_row = 1 if has_headers else 0
        
        for col_idx, col in enumerate(table_area.columns):
            col_data = table_area.iloc[start_row:, col_idx].dropna()
            
            if len(col_data) == 0:
                data_types[f'col_{col_idx}'] = 'empty'
                continue
            
            # Determine predominant type
            type_counts = {}
            for value in col_data:
                value_type = self._classify_value_type(value)
                type_counts[value_type] = type_counts.get(value_type, 0) + 1
            
            if type_counts:
                predominant_type = max(type_counts, key=type_counts.get)
                data_types[f'col_{col_idx}'] = predominant_type
        
        return data_types
    
    def _classify_value_type(self, value) -> str:
        """Classify a single value's type."""
        if pd.isna(value):
            return 'empty'
        
        value_str = str(value).strip()
        
        # Check for Brazilian date patterns
        if self._is_brazilian_date(value_str):
            return 'date'
        
        # Check for Brazilian decimal numbers
        if self._is_brazilian_number(value_str):
            return 'number'
        
        # Check for regular numbers
        try:
            float(value)
            return 'number'
        except ValueError:
            pass
        
        return 'text'
    
    def _is_brazilian_date(self, value_str: str) -> bool:
        """Check if string matches Brazilian date patterns."""
        import re
        date_patterns = [
            r'^\d{1,2}/\d{1,2}/\d{4}$',  # dd/mm/yyyy
            r'^\d{1,2}/\d{1,2}/\d{2}$',  # dd/mm/yy
            r'^\d{1,2}-\d{1,2}-\d{4}$',  # dd-mm-yyyy
        ]
        return any(re.match(pattern, value_str) for pattern in date_patterns)
    
    def _is_brazilian_number(self, value_str: str) -> bool:
        """Check if string matches Brazilian number format (comma as decimal)."""
        import re
        # Pattern for Brazilian numbers: 1.234.567,89
        pattern = r'^\d{1,3}(\.\d{3})*,\d{2}$'
        return bool(re.match(pattern, value_str))
    
    def _calculate_type_consistency(self, table_area: pd.DataFrame) -> float:
        """Calculate how consistent data types are within columns."""
        if len(table_area) <= 1:
            return 0.5
        
        consistency_scores = []
        
        for col in range(len(table_area.columns)):
            col_data = table_area.iloc[:, col].dropna()
            if len(col_data) == 0:
                continue
            
            types = [self._classify_value_type(val) for val in col_data]
            type_counts = {}
            for t in types:
                type_counts[t] = type_counts.get(t, 0) + 1
            
            if type_counts:
                max_count = max(type_counts.values())
                consistency = max_count / len(types)
                consistency_scores.append(consistency)
        
        return np.mean(consistency_scores) if consistency_scores else 0.5
    
    def _calculate_structure_score(self, table_area: pd.DataFrame) -> float:
        """Calculate structural regularity score."""
        if table_area.empty:
            return 0.0
        
        # Check row length consistency
        row_lengths = []
        for idx in range(len(table_area)):
            row_data = table_area.iloc[idx]
            non_empty = row_data.count()
            row_lengths.append(non_empty)
        
        if not row_lengths:
            return 0.0
        
        # Calculate consistency of row lengths
        avg_length = np.mean(row_lengths)
        if avg_length == 0:
            return 0.0
        
        variance = np.var(row_lengths)
        consistency = 1.0 - min(variance / avg_length, 1.0)
        
        return consistency
    
    def _remove_overlaps(self, candidates: List[TableCandidate]) -> List[TableCandidate]:
        """Remove overlapping table candidates, keeping the highest confidence ones."""
        if not candidates:
            return candidates
        
        # Sort by confidence score descending
        sorted_candidates = sorted(candidates, key=lambda x: x.confidence_score, reverse=True)
        result = []
        
        for candidate in sorted_candidates:
            # Check if this candidate overlaps significantly with any accepted candidate
            overlaps = False
            for accepted in result:
                if self._tables_overlap(candidate, accepted):
                    overlaps = True
                    break
            
            if not overlaps:
                result.append(candidate)
        
        return result
    
    def _tables_overlap(self, table1: TableCandidate, table2: TableCandidate) -> bool:
        """Check if two table candidates overlap significantly."""
        # Calculate overlap area
        overlap_start_row = max(table1.start_row, table2.start_row)
        overlap_end_row = min(table1.end_row, table2.end_row)
        overlap_start_col = max(table1.start_col, table2.start_col)
        overlap_end_col = min(table1.end_col, table2.end_col)
        
        if overlap_start_row > overlap_end_row or overlap_start_col > overlap_end_col:
            return False  # No overlap
        
        # Calculate overlap percentage
        overlap_area = (overlap_end_row - overlap_start_row + 1) * (overlap_end_col - overlap_start_col + 1)
        table1_area = (table1.end_row - table1.start_row + 1) * (table1.end_col - table1.start_col + 1)
        table2_area = (table2.end_row - table2.start_row + 1) * (table2.end_col - table2.start_col + 1)
        
        min_area = min(table1_area, table2_area)
        overlap_percentage = overlap_area / min_area if min_area > 0 else 0
        
        # Consider tables overlapping if they share more than 50% of the smaller table
        return overlap_percentage > 0.5