"""
Extraction strategies using Strategy pattern.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple, Union
import pandas as pd
from dataclasses import dataclass

from ..config.settings import ProfileConfig
from ..utils.logging import get_logger, performance_monitor, log_operation
from ..utils.exceptions import (
    DataExtractionError, 
    AnchorNotFoundError, 
    InvalidRangeError,
    handle_exception
)
from ..utils.fuzzy_matching import get_fuzzy_matcher


@dataclass
class ExtractionRange:
    """Specification for data extraction range."""
    cols_before: int = 0
    cols_after: int = 0
    rows_skip_after: int = 0
    rows_take: Union[int, str] = 'until_blank'
    stop_column: Optional[str] = None


class ExtractionStrategy(ABC):
    """Abstract base class for data extraction strategies."""
    
    def __init__(self, profile_config: ProfileConfig):
        """
        Initialize extraction strategy.
        
        Args:
            profile_config: Profile configuration to use
        """
        self.profile_config = profile_config
        self.logger = get_logger("extraction")
        self.fuzzy_matcher = get_fuzzy_matcher()
    
    @abstractmethod
    def extract_data(
        self, 
        df: pd.DataFrame, 
        extraction_params: Dict[str, Any]
    ) -> pd.DataFrame:
        """Extract data from DataFrame based on parameters."""
        pass
    
    @abstractmethod
    def find_anchor_position(
        self, 
        df: pd.DataFrame, 
        anchor: str
    ) -> Optional[Tuple[int, int]]:
        """Find the position of an anchor in the DataFrame."""
        pass


class AnchorBasedExtractionStrategy(ExtractionStrategy):
    """Extraction strategy based on anchor text positioning."""
    
    @performance_monitor("anchor_based_extraction")
    @log_operation("Anchor-based data extraction")
    @handle_exception
    def extract_data(
        self, 
        df: pd.DataFrame, 
        extraction_params: Dict[str, Any]
    ) -> pd.DataFrame:
        """Extract data using anchor-based positioning."""
        anchor = extraction_params.get('anchor')
        if not anchor:
            raise DataExtractionError(
                "Anchor is required for anchor-based extraction",
                error_code="MISSING_ANCHOR",
                suggestions=["Provide an anchor text to locate the data"]
            )
        
        # Convert range specification
        range_spec = extraction_params.get('range_spec', {})
        if isinstance(range_spec, dict):
            range_spec = ExtractionRange(**range_spec)
        elif range_spec is None:
            range_spec = ExtractionRange()
        
        # Find anchor position
        anchor_pos = self.find_anchor_position(df, anchor)
        if anchor_pos is None:
            raise AnchorNotFoundError(anchor)
        
        anchor_row, anchor_col = anchor_pos
        
        # Calculate extraction boundaries
        start_col = max(0, anchor_col - range_spec.cols_before)
        end_col = min(len(df.columns) - 1, anchor_col + range_spec.cols_after)
        start_row = anchor_row + 1 + range_spec.rows_skip_after
        
        # Determine end row
        end_row = self._determine_end_row(df, start_row, start_col, end_col, range_spec)
        
        if start_row > end_row:
            raise InvalidRangeError(
                range_spec.__dict__,
                "Range specification results in empty data"
            )
        
        # Extract the data
        extracted_data = df.iloc[start_row:end_row+1, start_col:end_col+1].copy()
        
        # Reset column names and index
        extracted_data.columns = range(len(extracted_data.columns))
        extracted_data.reset_index(drop=True, inplace=True)
        
        self.logger.info(
            f"Extracted data: anchor='{anchor}' at ({anchor_row}, {anchor_col}), "
            f"range=({start_row}:{end_row+1}, {start_col}:{end_col+1}), "
            f"shape={extracted_data.shape}"
        )
        
        return extracted_data
    
    @performance_monitor("find_anchor_position")
    def find_anchor_position(
        self, 
        df: pd.DataFrame, 
        anchor: str
    ) -> Optional[Tuple[int, int]]:
        """Find anchor position using exact and fuzzy matching."""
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
    
    def _find_anchor_fuzzy(
        self, 
        df: pd.DataFrame, 
        anchor: str
    ) -> Optional[Tuple[int, int]]:
        """Find anchor using fuzzy matching."""
        threshold = self.profile_config.extraction.fuzzy_threshold
        best_match = None
        best_score = 0.0
        
        for row_idx in range(len(df)):
            for col_idx in range(len(df.columns)):
                cell_value = df.iloc[row_idx, col_idx]
                if pd.isna(cell_value):
                    continue
                
                cell_str = str(cell_value).strip()
                if not cell_str:
                    continue
                
                score = self.fuzzy_matcher.similarity(anchor, cell_str)
                
                if score >= threshold and score > best_score:
                    best_score = score
                    best_match = (row_idx, col_idx)
        
        if best_match:
            self.logger.info(f"Found fuzzy match for '{anchor}' with score {best_score:.3f}")
        
        return best_match
    
    def _determine_end_row(
        self, 
        df: pd.DataFrame, 
        start_row: int, 
        start_col: int,
        end_col: int, 
        range_spec: ExtractionRange
    ) -> int:
        """Determine the end row based on the range specification."""
        if isinstance(range_spec.rows_take, int):
            # Fixed number of rows
            return min(len(df) - 1, start_row + range_spec.rows_take - 1)
        
        elif range_spec.rows_take == 'until_blank':
            return self._find_end_row_until_blank(df, start_row, start_col, end_col, range_spec.stop_column)
        
        elif range_spec.rows_take == 'until_keyword':
            return self._find_end_row_until_keyword(df, start_row, start_col, end_col)
        
        else:
            # Default to until blank
            return self._find_end_row_until_blank(df, start_row, start_col, end_col, range_spec.stop_column)
    
    def _find_end_row_until_blank(
        self, 
        df: pd.DataFrame, 
        start_row: int,
        start_col: int, 
        end_col: int, 
        stop_column: str = None
    ) -> int:
        """Find end row by stopping at blank rows."""
        # Determine which column to check for blanks
        check_col = start_col
        
        if stop_column:
            # Find column with stop_column name in header area
            for col_idx in range(start_col, end_col + 1):
                if col_idx < len(df.columns):
                    for header_row in range(max(0, start_row - 5), start_row):
                        if header_row < len(df):
                            cell_value = df.iloc[header_row, col_idx]
                            if not pd.isna(cell_value) and stop_column.lower() in str(cell_value).lower():
                                check_col = col_idx
                                break
        
        # Find end row
        end_row = start_row
        consecutive_blanks = 0
        max_consecutive = self.profile_config.cleaning.max_consecutive_empty_rows
        
        for row_idx in range(start_row, len(df)):
            cell_value = df.iloc[row_idx, check_col] if check_col < len(df.columns) else None
            
            if pd.isna(cell_value) or str(cell_value).strip() == '':
                consecutive_blanks += 1
                if consecutive_blanks >= max_consecutive:
                    break
            else:
                consecutive_blanks = 0
                end_row = row_idx
        
        return end_row
    
    def _find_end_row_until_keyword(
        self, 
        df: pd.DataFrame, 
        start_row: int,
        start_col: int, 
        end_col: int
    ) -> int:
        """Find end row by stopping at summary keywords."""
        keywords = self.profile_config.stop_keywords
        keywords_lower = [kw.lower() for kw in keywords]
        
        for row_idx in range(start_row, len(df)):
            for col_idx in range(start_col, min(end_col + 1, len(df.columns))):
                cell_value = df.iloc[row_idx, col_idx]
                if pd.isna(cell_value):
                    continue
                
                cell_str = str(cell_value).lower().strip()
                if any(keyword in cell_str for keyword in keywords_lower):
                    return max(start_row, row_idx - 1)
        
        return len(df) - 1


class TableDetectionExtractionStrategy(ExtractionStrategy):
    """Extraction strategy based on automatic table detection."""
    
    @performance_monitor("table_detection_extraction")
    @log_operation("Table detection-based extraction")
    @handle_exception
    def extract_data(
        self, 
        df: pd.DataFrame, 
        extraction_params: Dict[str, Any]
    ) -> pd.DataFrame:
        """Extract data using automatic table detection."""
        # This would integrate with the table detection logic
        # For now, implement a simplified version
        
        min_rows = extraction_params.get('min_rows', self.profile_config.extraction.min_table_rows)
        min_cols = extraction_params.get('min_cols', self.profile_config.extraction.min_table_cols)
        
        # Find the best table candidate
        table_bounds = self._find_best_table(df, min_rows, min_cols)
        
        if not table_bounds:
            raise DataExtractionError(
                "No suitable table found in the data",
                error_code="NO_TABLE_FOUND",
                suggestions=[
                    "Try lowering the minimum row/column requirements",
                    "Use anchor-based extraction instead",
                    "Check if the data is in a different sheet"
                ]
            )
        
        start_row, start_col, end_row, end_col = table_bounds
        
        # Extract the table
        extracted_data = df.iloc[start_row:end_row+1, start_col:end_col+1].copy()
        extracted_data.columns = range(len(extracted_data.columns))
        extracted_data.reset_index(drop=True, inplace=True)
        
        self.logger.info(f"Extracted table: bounds=({start_row}, {start_col}, {end_row}, {end_col}), shape={extracted_data.shape}")
        
        return extracted_data
    
    def find_anchor_position(
        self, 
        df: pd.DataFrame, 
        anchor: str
    ) -> Optional[Tuple[int, int]]:
        """Not applicable for table detection strategy."""
        return None
    
    def _find_best_table(
        self, 
        df: pd.DataFrame, 
        min_rows: int, 
        min_cols: int
    ) -> Optional[Tuple[int, int, int, int]]:
        """Find the best table in the DataFrame."""
        # Simplified table detection logic
        # In practice, this would use more sophisticated algorithms
        
        best_table = None
        best_score = 0.0
        
        # Scan for potential table areas
        for start_row in range(len(df) - min_rows + 1):
            for start_col in range(len(df.columns) - min_cols + 1):
                # Try different table sizes
                for end_row in range(start_row + min_rows - 1, len(df)):
                    for end_col in range(start_col + min_cols - 1, len(df.columns)):
                        
                        # Calculate table quality score
                        table_area = df.iloc[start_row:end_row+1, start_col:end_col+1]
                        score = self._calculate_table_score(table_area)
                        
                        if score > best_score:
                            best_score = score
                            best_table = (start_row, start_col, end_row, end_col)
        
        return best_table if best_score > 0.5 else None
    
    def _calculate_table_score(self, table_area: pd.DataFrame) -> float:
        """Calculate quality score for a table area."""
        if table_area.empty:
            return 0.0
        
        # Data density score
        total_cells = table_area.size
        non_empty_cells = table_area.count().sum()
        density = non_empty_cells / total_cells if total_cells > 0 else 0
        
        # Structure regularity score
        row_lengths = [table_area.iloc[i].count() for i in range(len(table_area))]
        if not row_lengths:
            return 0.0
        
        avg_length = sum(row_lengths) / len(row_lengths)
        variance = sum((length - avg_length) ** 2 for length in row_lengths) / len(row_lengths)
        regularity = 1.0 - min(variance / avg_length if avg_length > 0 else 1.0, 1.0)
        
        # Combined score
        return (density * 0.7) + (regularity * 0.3)


class ExtractionStrategyFactory:
    """Factory for creating extraction strategies."""
    
    _strategies = {
        'anchor_based': AnchorBasedExtractionStrategy,
        'table_detection': TableDetectionExtractionStrategy
    }
    
    @classmethod
    def create_strategy(
        cls, 
        strategy_name: str, 
        profile_config: ProfileConfig
    ) -> ExtractionStrategy:
        """
        Create an extraction strategy.
        
        Args:
            strategy_name: Name of the strategy
            profile_config: Profile configuration
            
        Returns:
            ExtractionStrategy instance
        """
        strategy_class = cls._strategies.get(strategy_name.lower())
        
        if not strategy_class:
            # Default to anchor-based strategy
            strategy_class = AnchorBasedExtractionStrategy
        
        return strategy_class(profile_config)
    
    @classmethod
    def register_strategy(cls, name: str, strategy_class: type):
        """Register a new extraction strategy."""
        cls._strategies[name.lower()] = strategy_class
    
    @classmethod
    def get_available_strategies(cls) -> List[str]:
        """Get list of available strategy names."""
        return list(cls._strategies.keys())