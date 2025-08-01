"""
SmartTableFinder v2 - Refactored with Strategy pattern and improved table detection.
"""

from typing import List, Optional, Dict, Any, Union
import pandas as pd
from pathlib import Path

from ..config.manager import get_config
from ..strategies.detection import DetectionStrategyFactory, TableCandidate
from ..utils.logging import get_logger, get_performance_monitor, log_operation
from ..utils.exceptions import (
    FileProcessingError,
    TableDetectionError,
    InsufficientDataError,
    ProfileNotFoundError,
    handle_exception
)


class SmartTableFinder:
    """
    Automatically discovers tables in Excel worksheets using advanced heuristics.
    
    Uses configurable detection strategies with data density analysis,
    header pattern recognition, and data type consistency checks.
    """
    
    def __init__(
        self,
        profile: Optional[str] = None,
        strategy: str = "heuristic",
        config_path: Optional[str] = None
    ):
        """
        Initialize the SmartTableFinder.
        
        Args:
            profile: Regional profile to use (None for default from config)
            strategy: Detection strategy ('heuristic', 'density_based')
            config_path: Optional path to configuration file
        """
        self.config = get_config() if config_path is None else get_config().load_config(config_path)
        self.profile_name = profile or self.config.default_profile
        
        # Validate profile exists
        if self.profile_name not in self.config.profiles:
            available_profiles = list(self.config.profiles.keys())
            raise ProfileNotFoundError(self.profile_name, available_profiles)
        
        self.profile_config = self.config.get_profile(self.profile_name)
        self.strategy_name = strategy
        self.strategy = DetectionStrategyFactory.create_strategy(strategy, self.profile_config)
        
        self.logger = get_logger("finder")
        self.performance_monitor = get_performance_monitor("finder")
        
        self.logger.info(f"Initialized SmartTableFinder with profile: {self.profile_name}, strategy: {strategy}")
    
    @log_operation("Find all tables in Excel file")
    @handle_exception
    def find_all_tables(
        self,
        file_path: Union[str, Path],
        sheet_name: Optional[str] = None,
        hints: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[TableCandidate]:
        """
        Find all potential tables in the specified worksheet.
        
        Args:
            file_path: Path to the Excel file
            sheet_name: Name of the sheet to analyze (None for first sheet)
            hints: Optional hints to improve detection (search areas, etc.)
            **kwargs: Additional parameters for detection strategy
        
        Returns:
            List of TableCandidate objects sorted by confidence score
        
        Raises:
            FileProcessingError: If file cannot be read
            TableDetectionError: If detection fails
            InsufficientDataError: If not enough data for analysis
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileProcessingError(
                f"File not found: {file_path}",
                error_code="FILE_NOT_FOUND",
                context={"file_path": str(file_path)},
                suggestions=[
                    "Check if the file path is correct",
                    "Verify that the file exists",
                    "Ensure you have read permissions"
                ]
            )
        
        with self.performance_monitor.measure_time("find_all_tables", file_path=str(file_path), sheet=sheet_name):
            try:
                # Read the Excel file
                df = self._read_excel_file(file_path, sheet_name)
                
                self.performance_monitor.log_dataframe_info(df, f"Loaded Excel data from {file_path.name}")
                
                # Check if we have sufficient data
                extraction_config = self.profile_config.extraction
                min_rows = kwargs.get('min_rows', extraction_config.min_table_rows)
                min_cols = kwargs.get('min_cols', extraction_config.min_table_cols)
                
                if df.shape[0] < min_rows or df.shape[1] < min_cols:
                    raise InsufficientDataError(
                        "table detection",
                        required={"min_rows": min_rows, "min_cols": min_cols},
                        actual={"rows": df.shape[0], "cols": df.shape[1]}
                    )
                
                # Apply hints if provided
                detection_params = self._prepare_detection_params(hints, **kwargs)
                
                # Find tables using strategy
                candidates = self.strategy.find_tables(df, **detection_params)
                
                self.logger.info(
                    f"Found {len(candidates)} table candidates in {file_path.name}"
                    + (f" (sheet: {sheet_name})" if sheet_name else "")
                )
                
                # Log candidate details
                for i, candidate in enumerate(candidates[:3]):  # Log top 3 candidates
                    self.logger.debug(
                        f"Candidate {i+1}: {candidate.shape} at "
                        f"({candidate.start_row}, {candidate.start_col}) "
                        f"confidence={candidate.confidence_score:.3f}"
                    )
                
                return candidates
                
            except Exception as e:
                if isinstance(e, (FileProcessingError, TableDetectionError, InsufficientDataError)):
                    raise
                
                raise TableDetectionError(
                    f"Failed to detect tables in {file_path.name}: {str(e)}",
                    error_code="DETECTION_FAILED",
                    context={
                        "file_path": str(file_path),
                        "sheet_name": sheet_name,
                        "strategy": self.strategy_name
                    },
                    original_error=e
                )
    
    @log_operation("Find best table in Excel file")
    def find_best_table(
        self,
        file_path: Union[str, Path],
        sheet_name: Optional[str] = None,
        hints: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Optional[TableCandidate]:
        """
        Find the best table candidate in the worksheet.
        
        Args:
            file_path: Path to the Excel file
            sheet_name: Name of the sheet to analyze
            hints: Optional hints to improve detection
            **kwargs: Additional parameters for detection strategy
        
        Returns:
            Best TableCandidate or None if no suitable table found
        """
        candidates = self.find_all_tables(file_path, sheet_name, hints, **kwargs)
        
        if not candidates:
            return None
        
        best_candidate = candidates[0]  # Already sorted by confidence
        
        self.logger.info(
            f"Best table candidate: {best_candidate.shape} "
            f"confidence={best_candidate.confidence_score:.3f}"
        )
        
        return best_candidate
    
    @log_operation("Extract best table data")
    def extract_best_table(
        self,
        file_path: Union[str, Path],
        sheet_name: Optional[str] = None,
        hints: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Optional[pd.DataFrame]:
        """
        Find and extract the best table from the worksheet.
        
        Args:
            file_path: Path to the Excel file
            sheet_name: Name of the sheet to analyze
            hints: Optional hints to improve detection
            **kwargs: Additional parameters for detection strategy
        
        Returns:
            Extracted DataFrame or None if no suitable table found
        """
        best_candidate = self.find_best_table(file_path, sheet_name, hints, **kwargs)
        
        if not best_candidate:
            return None
        
        # Read file and extract table data
        df = self._read_excel_file(file_path, sheet_name)
        
        extracted_data = df.iloc[
            best_candidate.start_row:best_candidate.end_row+1,
            best_candidate.start_col:best_candidate.end_col+1
        ].copy()
        
        # Reset column names and index
        extracted_data.columns = range(len(extracted_data.columns))
        extracted_data.reset_index(drop=True, inplace=True)
        
        self.performance_monitor.log_dataframe_info(extracted_data, "Extracted best table")
        
        return extracted_data
    
    @log_operation("Analyze table structure")
    def analyze_table_structure(
        self,
        file_path: Union[str, Path],
        sheet_name: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Analyze the structure of tables in the worksheet.
        
        Args:
            file_path: Path to the Excel file
            sheet_name: Name of the sheet to analyze
            **kwargs: Additional parameters for analysis
        
        Returns:
            Dictionary with detailed structure analysis
        """
        candidates = self.find_all_tables(file_path, sheet_name, **kwargs)
        
        analysis = {
            'file_path': str(file_path),
            'sheet_name': sheet_name,
            'total_candidates': len(candidates),
            'detection_strategy': self.strategy_name,
            'profile_used': self.profile_name,
            'candidates': []
        }
        
        for i, candidate in enumerate(candidates):
            candidate_info = candidate.to_dict()
            candidate_info['rank'] = i + 1
            analysis['candidates'].append(candidate_info)
        
        # Add summary statistics
        if candidates:
            confidence_scores = [c.confidence_score for c in candidates]
            analysis['summary'] = {
                'best_confidence': max(confidence_scores),
                'avg_confidence': sum(confidence_scores) / len(confidence_scores),
                'total_table_area': sum(c.area for c in candidates),
                'size_distribution': self._analyze_size_distribution(candidates)
            }
        else:
            analysis['summary'] = {
                'best_confidence': 0.0,
                'avg_confidence': 0.0,
                'total_table_area': 0,
                'size_distribution': {}
            }
        
        return analysis
    
    def _read_excel_file(self, file_path: Path, sheet_name: Optional[str]) -> pd.DataFrame:
        """Read Excel file with error handling."""
        try:
            if sheet_name:
                df = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
            else:
                df = pd.read_excel(file_path, header=None)
            
            if df.empty:
                raise TableDetectionError(
                    f"Excel file {file_path.name} is empty or contains no data",
                    error_code="EMPTY_FILE",
                    suggestions=[
                        "Check if the file contains data",
                        "Verify the correct sheet is being accessed"
                    ]
                )
            
            return df
            
        except FileNotFoundError:
            raise FileProcessingError(
                f"File not found: {file_path}",
                error_code="FILE_NOT_FOUND"
            )
        except PermissionError:
            raise FileProcessingError(
                f"Permission denied: {file_path}",
                error_code="PERMISSION_DENIED"
            )
        except Exception as e:
            raise FileProcessingError(
                f"Failed to read Excel file {file_path.name}: {str(e)}",
                error_code="FILE_READ_ERROR",
                original_error=e
            )
    
    def _prepare_detection_params(
        self,
        hints: Optional[Dict[str, Any]],
        **kwargs
    ) -> Dict[str, Any]:
        """Prepare detection parameters for strategy."""
        params = kwargs.copy()
        
        if hints:
            params.update(hints)
        
        # Set defaults from config if not provided
        extraction_config = self.profile_config.extraction
        
        params.setdefault('min_rows', extraction_config.min_table_rows)
        params.setdefault('min_cols', extraction_config.min_table_cols)
        params.setdefault('min_density', extraction_config.min_data_density)
        
        return params
    
    def _analyze_size_distribution(self, candidates: List[TableCandidate]) -> Dict[str, int]:
        """Analyze size distribution of table candidates."""
        size_ranges = {
            'small': 0,    # < 50 cells
            'medium': 0,   # 50-200 cells
            'large': 0,    # 200-1000 cells
            'xlarge': 0    # > 1000 cells
        }
        
        for candidate in candidates:
            area = candidate.area
            if area < 50:
                size_ranges['small'] += 1
            elif area < 200:
                size_ranges['medium'] += 1
            elif area < 1000:
                size_ranges['large'] += 1
            else:
                size_ranges['xlarge'] += 1
        
        return size_ranges
    
    def get_detection_info(self) -> Dict[str, Any]:
        """
        Get information about the current detection configuration.
        
        Returns:
            Dictionary with detection information
        """
        return {
            'profile_name': self.profile_name,
            'strategy_name': self.strategy_name,
            'extraction_config': self.profile_config.extraction.dict(),
            'available_strategies': DetectionStrategyFactory.get_available_strategies(),
            'header_keywords': self.profile_config.header_keywords,
            'stop_keywords': self.profile_config.stop_keywords
        }
    
    def switch_strategy(self, new_strategy: str) -> None:
        """
        Switch to a different detection strategy.
        
        Args:
            new_strategy: Name of the new strategy to use
            
        Raises:
            TableDetectionError: If the strategy is not available
        """
        available_strategies = DetectionStrategyFactory.get_available_strategies()
        
        if new_strategy not in available_strategies:
            raise TableDetectionError(
                f"Strategy '{new_strategy}' not available",
                error_code="STRATEGY_NOT_FOUND",
                context={"requested_strategy": new_strategy, "available_strategies": available_strategies},
                suggestions=[f"Use one of: {', '.join(available_strategies)}"]
            )
        
        self.strategy_name = new_strategy
        self.strategy = DetectionStrategyFactory.create_strategy(new_strategy, self.profile_config)
        
        self.logger.info(f"Switched to detection strategy: {new_strategy}")
    
    def switch_profile(self, new_profile: str) -> None:
        """
        Switch to a different profile.
        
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
        self.strategy = DetectionStrategyFactory.create_strategy(self.strategy_name, self.profile_config)
        
        self.logger.info(f"Switched to profile: {new_profile}")
    
    @classmethod
    def get_available_profiles(cls) -> List[str]:
        """Get list of available detection profiles."""
        config = get_config()
        return list(config.profiles.keys())
    
    @classmethod
    def get_available_strategies(cls) -> List[str]:
        """Get list of available detection strategies."""
        return DetectionStrategyFactory.get_available_strategies()
    
    def __repr__(self) -> str:
        """String representation of the finder."""
        return f"SmartTableFinder(profile='{self.profile_name}', strategy='{self.strategy_name}')"