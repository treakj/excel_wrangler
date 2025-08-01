"""
ExcelWrangler - Python library for automating data extraction from messy Excel reports.

Designed specifically for Brazilian and Latin American enterprise Excel files
exported from legacy systems (SAP, TOTVS, etc.).
"""

# Import v2 (refactored) components as the main interface
from .core.finder_v2 import SmartTableFinder
from .core.extractor_v2 import FlexibleExtractor
from .core.cleaner_v2 import IntelligentCleaner

# Import configuration and utilities
from .config.manager import get_config, load_config, reload_config
from .utils.logging import get_logger, get_performance_monitor
from .utils.exceptions import ExcelWranglerError

# Import strategy factories for advanced usage
from .strategies.cleaning import CleaningStrategyFactory
from .strategies.extraction import ExtractionStrategyFactory
from .strategies.detection import DetectionStrategyFactory

__version__ = "2.0.0"
__all__ = [
    # Main components
    "SmartTableFinder",
    "FlexibleExtractor",
    "IntelligentCleaner",
    
    # Configuration
    "get_config",
    "load_config",
    "reload_config",
    
    # Utilities
    "get_logger",
    "get_performance_monitor",
    "ExcelWranglerError",
    
    # Strategy factories
    "CleaningStrategyFactory",
    "ExtractionStrategyFactory",
    "DetectionStrategyFactory"
]