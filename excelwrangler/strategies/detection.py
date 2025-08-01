"""
Table detection strategies using Strategy pattern.
"""

from abc import ABC, abstractmethod
from typing import List, Tuple, Optional, Dict, Any
import pandas as pd
import numpy as np
from dataclasses import dataclass

from ..config.settings import ProfileConfig
from ..utils.logging import get_logger, performance_monitor, log_operation
from ..utils.exceptions import TableDetectionError, InsufficientDataError, handle_exception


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
    def shape(self) -> Tuple[int, int]:
        """Return table shape (rows, cols)."""
        return (self.end_row - self.start_row + 1, self.end_col - self.start_col + 1)
    
    @property
    def area(self) -> int:
        """Return table area (total cells)."""
        return self.shape[0] * self.shape[1]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'start_row': self.start_row,
            'start_col': self.start_col,
            'end_row': self.end_row,
            'end_col': self.end_col,
            'confidence_score': self.confidence_score,
            'header_detected': self.header_detected,
            'data_types_detected': self.data_types_detected,
            'shape': self.shape,
            'area': self.area
        }


class DetectionStrategy(ABC):
    """Abstract base class for table detection strategies."""
    
    def __init__(self, profile_config: ProfileConfig):
        """
        Initialize detection strategy.
        
        Args:
            profile_config: Profile configuration to use
        """
        self.profile_config = profile_config
        self.logger = get_logger("detection")
    
    @abstractmethod
    def find_tables(self, df: pd.DataFrame, **kwargs) -> List[TableCandidate]:
        """Find all tables in the DataFrame."""
        pass
    
    @abstractmethod
    def calculate_confidence_score(self, table_area: pd.DataFrame) -> float:
        """Calculate confidence score for a table area."""
        pass


class HeuristicDetectionStrategy(DetectionStrategy):
    """Table detection using heuristic rules and patterns."""
    
    @performance_monitor("heuristic_table_detection")
    @log_operation("Heuristic table detection")
    @handle_exception
    def find_tables(self, df: pd.DataFrame, **kwargs) -> List[TableCandidate]:
        """Find tables using heuristic analysis."""
        if df.empty:
            return []
        
        extraction_config = self.profile_config.extraction
        min_rows = kwargs.get('min_rows', extraction_config.min_table_rows)
        min_cols = kwargs.get('min_cols', extraction_config.min_table_cols)
        
        candidates = []
        
        # Scan for potential table starting points
        max_search_rows = min(len(df), extraction_config.max_search_area_rows)
        max_search_cols = min(len(df.columns), extraction_config.max_search_area_cols)
        
        for start_row in range(max_search_rows - min_rows + 1):
            for start_col in range(max_search_cols - min_cols + 1):
                candidate = self._analyze_potential_table(
                    df, start_row, start_col, max_search_rows - 1, max_search_cols - 1,
                    min_rows, min_cols
                )
                
                if candidate and candidate.confidence_score > 0.3:
                    candidates.append(candidate)
        
        # Remove overlapping candidates
        candidates = self._remove_overlaps(candidates)
        
        # Sort by confidence score
        candidates.sort(key=lambda x: x.confidence_score, reverse=True)
        
        self.logger.info(f"Found {len(candidates)} table candidates")
        return candidates
    
    def _analyze_potential_table(
        self, 
        df: pd.DataFrame,
        start_row: int, 
        start_col: int,
        max_row: int, 
        max_col: int,
        min_rows: int, 
        min_cols: int
    ) -> Optional[TableCandidate]:
        """Analyze a potential table starting at the given position."""
        
        # Find table boundaries
        table_bounds = self._find_table_boundaries(
            df, start_row, start_col, max_row, max_col
        )
        
        if not table_bounds:
            return None
        
        end_row, end_col = table_bounds
        
        # Check minimum size requirements
        if (end_row - start_row + 1) < min_rows or (end_col - start_col + 1) < min_cols:
            return None
        
        # Extract table area
        table_area = df.iloc[start_row:end_row+1, start_col:end_col+1]
        
        # Calculate confidence score
        confidence = self.calculate_confidence_score(table_area)
        
        if confidence < 0.3:
            return None
        
        # Detect headers and data types
        header_detected = self._detect_headers(table_area)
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
    
    def _find_table_boundaries(
        self, 
        df: pd.DataFrame,
        start_row: int, 
        start_col: int,
        max_row: int, 
        max_col: int
    ) -> Optional[Tuple[int, int]]:
        """Find the actual boundaries of a table."""
        
        # Find end row (stop at mostly empty rows)
        end_row = start_row
        empty_row_count = 0
        max_empty_rows = self.profile_config.cleaning.max_consecutive_empty_rows
        
        for row in range(start_row, max_row + 1):
            row_data = df.iloc[row, start_col:max_col+1]
            non_empty = row_data.count()
            
            if non_empty == 0:
                empty_row_count += 1
                if empty_row_count >= max_empty_rows:
                    break
            else:
                empty_row_count = 0
                end_row = row
        
        # Find end column (stop at mostly empty columns)
        end_col = start_col
        empty_col_count = 0
        max_empty_cols = self.profile_config.cleaning.max_consecutive_empty_cols
        
        for col in range(start_col, max_col + 1):
            col_data = df.iloc[start_row:end_row+1, col]
            non_empty = col_data.count()
            
            if non_empty == 0:
                empty_col_count += 1
                if empty_col_count >= max_empty_cols:
                    break
            else:
                empty_col_count = 0
                end_col = col
        
        # Ensure minimum size
        min_rows = self.profile_config.extraction.min_table_rows
        min_cols = self.profile_config.extraction.min_table_cols
        
        if (end_row - start_row + 1) < min_rows or (end_col - start_col + 1) < min_cols:
            return None
        
        return end_row, end_col
    
    @performance_monitor("calculate_confidence_score")
    def calculate_confidence_score(self, table_area: pd.DataFrame) -> float:
        """Calculate confidence score using multiple heuristics."""
        if table_area.empty:
            return 0.0
        
        score = 0.0
        
        # Data density score (40% of total)
        density_score = self._calculate_density_score(table_area)
        score += 0.4 * density_score
        
        # Header detection score (25% of total)
        header_score = 0.25 if self._detect_headers(table_area) else 0.0
        score += header_score
        
        # Data type consistency score (20% of total)
        consistency_score = self._calculate_type_consistency_score(table_area)
        score += 0.2 * consistency_score
        
        # Structure regularity score (15% of total)
        structure_score = self._calculate_structure_score(table_area)
        score += 0.15 * structure_score
        
        return min(score, 1.0)
    
    def _calculate_density_score(self, table_area: pd.DataFrame) -> float:
        """Calculate data density score."""
        total_cells = table_area.size
        non_empty_cells = table_area.count().sum()
        density = non_empty_cells / total_cells if total_cells > 0 else 0
        
        min_density = self.profile_config.extraction.min_data_density
        return min(density / min_density, 1.0)
    
    def _detect_headers(self, table_area: pd.DataFrame) -> bool:
        """Detect if the first row contains headers."""
        if len(table_area) == 0:
            return False
        
        first_row = table_area.iloc[0]
        header_keywords = self.profile_config.header_keywords
        
        # Check for header keywords
        header_count = 0
        for value in first_row:
            if pd.isna(value):
                continue
            value_str = str(value).lower().strip()
            if any(keyword in value_str for keyword in header_keywords):
                header_count += 1
        
        non_null_count = first_row.count()
        if non_null_count == 0:
            return False
        
        # If more than 30% contain header keywords
        if header_count / non_null_count > 0.3:
            return True
        
        # Check data type patterns (headers are usually text, data is mixed)
        if len(table_area) > 1:
            first_row_types = [type(val).__name__ for val in first_row if not pd.isna(val)]
            second_row_types = [type(val).__name__ for val in table_area.iloc[1] if not pd.isna(val)]
            
            if first_row_types and second_row_types:
                first_str_ratio = sum(1 for t in first_row_types if t == 'str') / len(first_row_types)
                second_num_ratio = sum(1 for t in second_row_types if t in ['int', 'float']) / len(second_row_types)
                
                if first_str_ratio > 0.5 and second_num_ratio > 0.3:
                    return True
        
        return False
    
    def _analyze_data_types(self, table_area: pd.DataFrame, has_headers: bool) -> Dict[str, str]:
        """Analyze data types for each column."""
        data_types = {}
        start_row = 1 if has_headers else 0
        
        for col_idx in range(len(table_area.columns)):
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
        
        # Check for date patterns
        if any(re.search(pattern, value_str) for pattern in self.profile_config.date_patterns):
            return 'date'
        
        # Check for number patterns
        if any(re.match(pattern, value_str) for pattern in self.profile_config.number_patterns):
            return 'number'
        
        # Check for regular numbers
        try:
            float(value)
            return 'number'
        except ValueError:
            pass
        
        return 'text'
    
    def _calculate_type_consistency_score(self, table_area: pd.DataFrame) -> float:
        """Calculate data type consistency score."""
        if len(table_area) <= 1:
            return 0.5
        
        consistency_scores = []
        
        for col_idx in range(len(table_area.columns)):
            col_data = table_area.iloc[:, col_idx].dropna()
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
        
        avg_length = np.mean(row_lengths)
        if avg_length == 0:
            return 0.0
        
        variance = np.var(row_lengths)
        consistency = 1.0 - min(variance / avg_length, 1.0)
        
        return consistency
    
    def _remove_overlaps(self, candidates: List[TableCandidate]) -> List[TableCandidate]:
        """Remove overlapping table candidates."""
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
        min_area = min(table1.area, table2.area)
        overlap_percentage = overlap_area / min_area if min_area > 0 else 0
        
        # Consider overlapping if they share more than 50% of the smaller table
        return overlap_percentage > 0.5


class DensityBasedDetectionStrategy(DetectionStrategy):
    """Table detection based on data density analysis."""
    
    @performance_monitor("density_based_detection")
    @log_operation("Density-based table detection")
    @handle_exception
    def find_tables(self, df: pd.DataFrame, **kwargs) -> List[TableCandidate]:
        """Find tables using density-based analysis."""
        if df.empty:
            return []
        
        # Create density map
        density_map = self._create_density_map(df)
        
        # Find high-density regions
        candidates = self._find_high_density_regions(df, density_map, **kwargs)
        
        # Calculate confidence scores
        for candidate in candidates:
            table_area = df.iloc[
                candidate.start_row:candidate.end_row+1,
                candidate.start_col:candidate.end_col+1
            ]
            candidate.confidence_score = self.calculate_confidence_score(table_area)
        
        # Filter by confidence and remove overlaps
        candidates = [c for c in candidates if c.confidence_score > 0.3]
        candidates = self._remove_overlaps(candidates)
        candidates.sort(key=lambda x: x.confidence_score, reverse=True)
        
        self.logger.info(f"Found {len(candidates)} density-based table candidates")
        return candidates
    
    def calculate_confidence_score(self, table_area: pd.DataFrame) -> float:
        """Calculate confidence score based on density patterns."""
        if table_area.empty:
            return 0.0
        
        # Simple density-based scoring
        total_cells = table_area.size
        non_empty_cells = table_area.count().sum()
        density = non_empty_cells / total_cells if total_cells > 0 else 0
        
        min_density = self.profile_config.extraction.min_data_density
        return min(density / min_density, 1.0)
    
    def _create_density_map(self, df: pd.DataFrame, window_size: int = 5) -> np.ndarray:
        """Create a density map of the DataFrame."""
        rows, cols = df.shape
        density_map = np.zeros((rows, cols))
        
        for i in range(rows):
            for j in range(cols):
                # Calculate density in window around this cell
                start_row = max(0, i - window_size // 2)
                end_row = min(rows, i + window_size // 2 + 1)
                start_col = max(0, j - window_size // 2)
                end_col = min(cols, j + window_size // 2 + 1)
                
                window = df.iloc[start_row:end_row, start_col:end_col]
                window_density = window.count().sum() / window.size if window.size > 0 else 0
                density_map[i, j] = window_density
        
        return density_map
    
    def _find_high_density_regions(
        self, 
        df: pd.DataFrame, 
        density_map: np.ndarray, 
        **kwargs
    ) -> List[TableCandidate]:
        """Find regions with high data density."""
        min_density = self.profile_config.extraction.min_data_density
        min_rows = kwargs.get('min_rows', self.profile_config.extraction.min_table_rows)
        min_cols = kwargs.get('min_cols', self.profile_config.extraction.min_table_cols)
        
        candidates = []
        
        # Find connected high-density regions
        high_density_mask = density_map >= min_density
        
        # Simple region growing algorithm
        visited = np.zeros_like(high_density_mask, dtype=bool)
        
        for i in range(high_density_mask.shape[0]):
            for j in range(high_density_mask.shape[1]):
                if high_density_mask[i, j] and not visited[i, j]:
                    region = self._grow_region(high_density_mask, visited, i, j)
                    
                    if region:
                        start_row, start_col, end_row, end_col = region
                        if (end_row - start_row + 1) >= min_rows and (end_col - start_col + 1) >= min_cols:
                            candidates.append(TableCandidate(
                                start_row=start_row,
                                start_col=start_col,
                                end_row=end_row,
                                end_col=end_col,
                                confidence_score=0.0  # Will be calculated later
                            ))
        
        return candidates
    
    def _grow_region(
        self, 
        mask: np.ndarray, 
        visited: np.ndarray, 
        start_i: int, 
        start_j: int
    ) -> Optional[Tuple[int, int, int, int]]:
        """Grow a connected region from a starting point."""
        if visited[start_i, start_j] or not mask[start_i, start_j]:
            return None
        
        # Simple flood fill to find connected region
        stack = [(start_i, start_j)]
        region_cells = []
        
        while stack:
            i, j = stack.pop()
            
            if (i < 0 or i >= mask.shape[0] or j < 0 or j >= mask.shape[1] or
                visited[i, j] or not mask[i, j]):
                continue
            
            visited[i, j] = True
            region_cells.append((i, j))
            
            # Add neighbors
            for di, dj in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                stack.append((i + di, j + dj))
        
        if not region_cells:
            return None
        
        # Find bounding box
        rows, cols = zip(*region_cells)
        return min(rows), min(cols), max(rows), max(cols)
    
    def _remove_overlaps(self, candidates: List[TableCandidate]) -> List[TableCandidate]:
        """Remove overlapping candidates (reuse from HeuristicDetectionStrategy)."""
        # This is the same logic as in HeuristicDetectionStrategy
        # In a real implementation, you might want to extract this to a common utility
        if not candidates:
            return candidates
        
        sorted_candidates = sorted(candidates, key=lambda x: x.confidence_score, reverse=True)
        result = []
        
        for candidate in sorted_candidates:
            overlaps = False
            for accepted in result:
                if self._tables_overlap(candidate, accepted):
                    overlaps = True
                    break
            
            if not overlaps:
                result.append(candidate)
        
        return result
    
    def _tables_overlap(self, table1: TableCandidate, table2: TableCandidate) -> bool:
        """Check if two tables overlap (same as HeuristicDetectionStrategy)."""
        overlap_start_row = max(table1.start_row, table2.start_row)
        overlap_end_row = min(table1.end_row, table2.end_row)
        overlap_start_col = max(table1.start_col, table2.start_col)
        overlap_end_col = min(table1.end_col, table2.end_col)
        
        if overlap_start_row > overlap_end_row or overlap_start_col > overlap_end_col:
            return False
        
        overlap_area = (overlap_end_row - overlap_start_row + 1) * (overlap_end_col - overlap_start_col + 1)
        min_area = min(table1.area, table2.area)
        overlap_percentage = overlap_area / min_area if min_area > 0 else 0
        
        return overlap_percentage > 0.5


class DetectionStrategyFactory:
    """Factory for creating detection strategies."""
    
    _strategies = {
        'heuristic': HeuristicDetectionStrategy,
        'density_based': DensityBasedDetectionStrategy
    }
    
    @classmethod
    def create_strategy(
        cls, 
        strategy_name: str, 
        profile_config: ProfileConfig
    ) -> DetectionStrategy:
        """
        Create a detection strategy.
        
        Args:
            strategy_name: Name of the strategy
            profile_config: Profile configuration
            
        Returns:
            DetectionStrategy instance
        """
        strategy_class = cls._strategies.get(strategy_name.lower())
        
        if not strategy_class:
            # Default to heuristic strategy
            strategy_class = HeuristicDetectionStrategy
        
        return strategy_class(profile_config)
    
    @classmethod
    def register_strategy(cls, name: str, strategy_class: type):
        """Register a new detection strategy."""
        cls._strategies[name.lower()] = strategy_class
    
    @classmethod
    def get_available_strategies(cls) -> List[str]:
        """Get list of available strategy names."""
        return list(cls._strategies.keys())