"""
Strategy patterns for ExcelWrangler operations.
"""

from .cleaning import (
    CleaningStrategy,
    BrazilianCleaningStrategy,
    GenericCleaningStrategy,
    CleaningStrategyFactory
)

from .extraction import (
    ExtractionStrategy,
    AnchorBasedExtractionStrategy,
    TableDetectionExtractionStrategy,
    ExtractionStrategyFactory
)

from .detection import (
    DetectionStrategy,
    HeuristicDetectionStrategy,
    DensityBasedDetectionStrategy,
    DetectionStrategyFactory
)

__all__ = [
    # Cleaning strategies
    "CleaningStrategy",
    "BrazilianCleaningStrategy", 
    "GenericCleaningStrategy",
    "CleaningStrategyFactory",
    
    # Extraction strategies
    "ExtractionStrategy",
    "AnchorBasedExtractionStrategy",
    "TableDetectionExtractionStrategy", 
    "ExtractionStrategyFactory",
    
    # Detection strategies
    "DetectionStrategy",
    "HeuristicDetectionStrategy",
    "DensityBasedDetectionStrategy",
    "DetectionStrategyFactory"
]