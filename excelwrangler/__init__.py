"""
ExcelWrangler - Python library for automating data extraction from messy Excel reports.

Designed specifically for Brazilian and Latin American enterprise Excel files
exported from legacy systems (SAP, TOTVS, etc.).
"""

from .core.finder import SmartTableFinder
from .core.extractor import FlexibleExtractor
from .core.cleaner import IntelligentCleaner

__version__ = "0.1.0"
__all__ = ["SmartTableFinder", "FlexibleExtractor", "IntelligentCleaner"]