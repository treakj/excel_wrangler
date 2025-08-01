"""
FlexibleExtractor v2 - Refactored with Strategy pattern and high-performance fuzzy matching.
"""

from typing import Dict, Any, Optional, Union, List
import pandas as pd
from pathlib import Path

from ..config.manager import get_config
from ..strategies.extraction import ExtractionStrategyFactory, ExtractionRange
from ..utils.logging import get_logger, get_performance_monitor, log_operation
from ..utils.exceptions import (
    FileProcessingError, 
    DataExtractionError, 
    AnchorNotFoundError,
    ProfileNotFoundError,
    handle_exception
)


class FlexibleExtractor:
    """
    Extract data from Excel files using flexible, strategy-based positioning.
    
    Supports multiple extraction strategies including anchor-based positioning
    and automatic table detection with high-performance fuzzy matching.
    """
    
    def __init__(
        self, 
        profile: Optional[str] = None, 
        strategy: str = "anchor_based",
        config_path: Optional[str] = None
    ):
        """
        Initialize the FlexibleExtractor.
        
        Args:
            profile: Regional profile to use (None for default from config)
            strategy: Extraction strategy ('anchor_based', 'table_detection')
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
        self.strategy = ExtractionStrategyFactory.create_strategy(strategy, self.profile_config)
        
        self.logger = get_logger("extractor")
        self.performance_monitor = get_performance_monitor("extractor")
        
        self.logger.info(f"Initialized FlexibleExtractor with profile: {self.profile_name}, strategy: {strategy}")
    
    @log_operation("Extract data from Excel file")
    @handle_exception
    def extract(
        self,
        file_path: Union[str, Path],
        sheet: Optional[str] = None,
        anchor: Optional[str] = None,
        range_spec: Optional[Union[Dict, ExtractionRange]] = None,
        multiple_anchors: Optional[List[str]] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Extract data from Excel file using configured strategy.
        
        Args:
            file_path: Path to the Excel file
            sheet: Sheet name (None for first sheet)
            anchor: Anchor text to locate the data (for anchor-based strategy)
            range_spec: Range specification for extraction
            multiple_anchors: List of anchors for complex tables
            **kwargs: Additional parameters for extraction strategy
        
        Returns:
            Extracted DataFrame
        
        Raises:
            FileProcessingError: If file cannot be read
            DataExtractionError: If extraction fails
            AnchorNotFoundError: If anchor is not found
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
        
        with self.performance_monitor.measure_time("extract_data", file_path=str(file_path), sheet=sheet):
            try:
                # Read the Excel file
                df = self._read_excel_file(file_path, sheet)
                
                self.performance_monitor.log_dataframe_info(df, f"Loaded Excel data from {file_path.name}")
                
                # Prepare extraction parameters
                extraction_params = self._prepare_extraction_params(
                    anchor, range_spec, multiple_anchors, **kwargs
                )
                
                # Extract data using strategy
                extracted_df = self.strategy.extract_data(df, extraction_params)
                
                self.performance_monitor.log_dataframe_info(extracted_df, "Extracted data")
                
                self.logger.info(
                    f"Successfully extracted data: {extracted_df.shape} from {file_path.name}"
                )
                
                return extracted_df
                
            except Exception as e:
                if isinstance(e, (FileProcessingError, DataExtractionError, AnchorNotFoundError)):
                    raise
                
                raise DataExtractionError(
                    f"Failed to extract data from {file_path.name}: {str(e)}",
                    error_code="EXTRACTION_FAILED",
                    context={
                        "file_path": str(file_path),
                        "sheet": sheet,
                        "strategy": self.strategy_name
                    },
                    original_error=e
                )
    
    @log_operation("Extract multiple tables from Excel file")
    @handle_exception
    def extract_multiple_tables(
        self, 
        file_path: Union[str, Path], 
        sheet: Optional[str] = None,
        table_configs: Optional[List[Dict]] = None
    ) -> Dict[str, pd.DataFrame]:
        """
        Extract multiple tables from the same sheet using different configurations.
        
        Args:
            file_path: Path to the Excel file
            sheet: Sheet name
            table_configs: List of configuration dictionaries, each with:
                          - name: Name for the extracted table
                          - anchor: Anchor text (if using anchor-based strategy)
                          - range_spec: Range specification
                          - strategy: Optional strategy override
        
        Returns:
            Dictionary mapping table names to DataFrames
        """
        file_path = Path(file_path)
        results = {}
        
        if not table_configs:
            # If no configs provided, try to auto-detect tables
            return self._auto_detect_multiple_tables(file_path, sheet)
        
        with self.performance_monitor.measure_time("extract_multiple_tables", table_count=len(table_configs)):
            # Read the Excel file once
            df = self._read_excel_file(file_path, sheet)
            
            for config in table_configs:
                try:
                    table_name = config.get('name', f'table_{len(results)}')
                    
                    # Use strategy override if specified
                    strategy_name = config.get('strategy', self.strategy_name)
                    if strategy_name != self.strategy_name:
                        strategy = ExtractionStrategyFactory.create_strategy(strategy_name, self.profile_config)
                    else:
                        strategy = self.strategy
                    
                    # Prepare extraction parameters
                    extraction_params = self._prepare_extraction_params(
                        config.get('anchor'),
                        config.get('range_spec'),
                        config.get('multiple_anchors'),
                        **{k: v for k, v in config.items() if k not in ['name', 'anchor', 'range_spec', 'multiple_anchors', 'strategy']}
                    )
                    
                    # Extract table
                    extracted_table = strategy.extract_data(df, extraction_params)
                    results[table_name] = extracted_table
                    
                    self.logger.info(f"Extracted table '{table_name}': {extracted_table.shape}")
                    
                except Exception as e:
                    self.logger.warning(f"Failed to extract table '{config.get('name', 'unnamed')}': {e}")
                    continue
        
        return results
    
    @log_operation("Preview anchor location")
    def preview_anchor_location(
        self, 
        file_path: Union[str, Path], 
        sheet: Optional[str] = None, 
        anchor: str = None
    ) -> Dict[str, Any]:
        """
        Preview where an anchor would be found without extracting data.
        
        Useful for debugging and verification.
        
        Args:
            file_path: Path to the Excel file
            sheet: Sheet name
            anchor: Anchor text to locate
            
        Returns:
            Dictionary with anchor location information
        """
        file_path = Path(file_path)
        
        try:
            df = self._read_excel_file(file_path, sheet)
            
            if not anchor:
                return {
                    'found': False,
                    'message': 'No anchor provided'
                }
            
            # Find anchor position using current strategy
            anchor_pos = self.strategy.find_anchor_position(df, anchor)
            
            if anchor_pos is None:
                return {
                    'found': False,
                    'anchor': anchor,
                    'message': f'Anchor "{anchor}" not found',
                    'suggestions': [
                        "Check if the anchor text is spelled correctly",
                        "Try using fuzzy matching with a lower threshold",
                        "Use a more generic anchor text"
                    ]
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
                    'excel_cell': f"{self._col_to_excel(col)}{row + 1}"
                },
                'context': context.to_dict(),
                'message': f'Anchor found at row {row + 1}, column {self._col_to_excel(col)}',
                'strategy_used': self.strategy_name
            }
            
        except Exception as e:
            return {
                'found': False,
                'anchor': anchor,
                'error': str(e),
                'message': f'Error while searching for anchor: {str(e)}'
            }
    
    def _read_excel_file(self, file_path: Path, sheet: Optional[str]) -> pd.DataFrame:
        """Read Excel file with error handling."""
        try:
            if sheet:
                df = pd.read_excel(file_path, sheet_name=sheet, header=None)
            else:
                df = pd.read_excel(file_path, header=None)
            
            if df.empty:
                raise DataExtractionError(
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
    
    def _prepare_extraction_params(
        self,
        anchor: Optional[str],
        range_spec: Optional[Union[Dict, ExtractionRange]],
        multiple_anchors: Optional[List[str]],
        **kwargs
    ) -> Dict[str, Any]:
        """Prepare extraction parameters for strategy."""
        params = kwargs.copy()
        
        if anchor:
            params['anchor'] = anchor
        
        if multiple_anchors:
            params['multiple_anchors'] = multiple_anchors
        
        if range_spec:
            if isinstance(range_spec, dict):
                params['range_spec'] = ExtractionRange(**range_spec)
            else:
                params['range_spec'] = range_spec
        
        return params
    
    def _auto_detect_multiple_tables(
        self, 
        file_path: Path, 
        sheet: Optional[str]
    ) -> Dict[str, pd.DataFrame]:
        """Auto-detect multiple tables in the sheet."""
        # This would use table detection strategy
        # For now, return a simple implementation
        
        try:
            # Switch to table detection strategy temporarily
            detection_strategy = ExtractionStrategyFactory.create_strategy(
                "table_detection", self.profile_config
            )
            
            df = self._read_excel_file(file_path, sheet)
            
            # Extract using table detection
            main_table = detection_strategy.extract_data(df, {})
            
            return {'main_table': main_table}
            
        except Exception as e:
            self.logger.warning(f"Auto-detection failed: {e}")
            return {}
    
    def _col_to_excel(self, col_num: int) -> str:
        """Convert column number to Excel column letter(s)."""
        result = ""
        while col_num >= 0:
            result = chr(65 + (col_num % 26)) + result
            col_num = col_num // 26 - 1
            if col_num < 0:
                break
        return result
    
    def get_extraction_info(self) -> Dict[str, Any]:
        """
        Get information about the current extraction configuration.
        
        Returns:
            Dictionary with extraction information
        """
        return {
            'profile_name': self.profile_name,
            'strategy_name': self.strategy_name,
            'extraction_config': self.profile_config.extraction.dict(),
            'available_strategies': ExtractionStrategyFactory.get_available_strategies(),
            'fuzzy_threshold': self.profile_config.extraction.fuzzy_threshold,
            'fuzzy_engine': self.profile_config.extraction.fuzzy_engine
        }
    
    def switch_strategy(self, new_strategy: str) -> None:
        """
        Switch to a different extraction strategy.
        
        Args:
            new_strategy: Name of the new strategy to use
            
        Raises:
            DataExtractionError: If the strategy is not available
        """
        available_strategies = ExtractionStrategyFactory.get_available_strategies()
        
        if new_strategy not in available_strategies:
            raise DataExtractionError(
                f"Strategy '{new_strategy}' not available",
                error_code="STRATEGY_NOT_FOUND",
                context={"requested_strategy": new_strategy, "available_strategies": available_strategies},
                suggestions=[f"Use one of: {', '.join(available_strategies)}"]
            )
        
        self.strategy_name = new_strategy
        self.strategy = ExtractionStrategyFactory.create_strategy(new_strategy, self.profile_config)
        
        self.logger.info(f"Switched to extraction strategy: {new_strategy}")
    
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
        self.strategy = ExtractionStrategyFactory.create_strategy(self.strategy_name, self.profile_config)
        
        self.logger.info(f"Switched to profile: {new_profile}")
    
    @classmethod
    def get_available_profiles(cls) -> List[str]:
        """Get list of available extraction profiles."""
        config = get_config()
        return list(config.profiles.keys())
    
    @classmethod
    def get_available_strategies(cls) -> List[str]:
        """Get list of available extraction strategies."""
        return ExtractionStrategyFactory.get_available_strategies()
    
    def __repr__(self) -> str:
        """String representation of the extractor."""
        return f"FlexibleExtractor(profile='{self.profile_name}', strategy='{self.strategy_name}')"