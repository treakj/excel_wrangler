"""
Configuration settings using Pydantic for validation and type safety.
"""

from typing import Dict, List, Any, Optional, Union
from pydantic import BaseModel, Field, validator
from enum import Enum


class LogLevel(str, Enum):
    """Logging levels."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class FuzzyMatchingEngine(str, Enum):
    """Available fuzzy matching engines."""
    RAPIDFUZZ = "rapidfuzz"
    LEVENSHTEIN = "levenshtein"
    BUILTIN = "builtin"


class CleaningConfig(BaseModel):
    """Configuration for data cleaning operations."""
    
    remove_summary_keywords: List[str] = Field(
        default_factory=lambda: [
            'total', 'subtotal', 'soma', 'somatório', 'somatoria',
            'grand total', 'total geral', 'total final',
            'consolidado', 'resumo', 'sumarização', 'sumarizacao'
        ],
        description="Keywords that indicate summary/total rows to remove"
    )
    
    date_format: str = Field(default="dd/mm/yyyy", description="Expected date format")
    decimal_separator: str = Field(default=",", description="Decimal separator character")
    thousands_separator: str = Field(default=".", description="Thousands separator character")
    
    currency_symbols: List[str] = Field(
        default_factory=lambda: ['R$', 'BRL', 'REAL', 'REAIS'],
        description="Currency symbols to remove from numbers"
    )
    
    normalize_columns: bool = Field(default=True, description="Whether to normalize column names")
    remove_accents: bool = Field(default=True, description="Whether to remove accents from column names")
    convert_to_lowercase: bool = Field(default=False, description="Whether to convert column names to lowercase")
    
    max_consecutive_empty_rows: int = Field(default=2, description="Max consecutive empty rows before stopping")
    max_consecutive_empty_cols: int = Field(default=2, description="Max consecutive empty columns before stopping")
    
    smart_forward_fill_limit: int = Field(default=10, description="Max consecutive NaNs to forward fill")


class ExtractionConfig(BaseModel):
    """Configuration for data extraction operations."""
    
    fuzzy_threshold: float = Field(default=0.8, ge=0.0, le=1.0, description="Fuzzy matching threshold")
    fuzzy_engine: FuzzyMatchingEngine = Field(default=FuzzyMatchingEngine.RAPIDFUZZ, description="Fuzzy matching engine")
    
    min_table_rows: int = Field(default=3, ge=1, description="Minimum rows for a valid table")
    min_table_cols: int = Field(default=2, ge=1, description="Minimum columns for a valid table")
    min_data_density: float = Field(default=0.6, ge=0.0, le=1.0, description="Minimum data density for table detection")
    
    header_detection_threshold: float = Field(default=0.3, ge=0.0, le=1.0, description="Threshold for header detection")
    type_consistency_threshold: float = Field(default=0.6, ge=0.0, le=1.0, description="Threshold for data type consistency")
    
    max_search_area_rows: int = Field(default=1000, description="Maximum rows to search for tables")
    max_search_area_cols: int = Field(default=100, description="Maximum columns to search for tables")


class ProfileConfig(BaseModel):
    """Configuration for regional profiles."""
    
    name: str = Field(description="Profile name")
    
    date_patterns: List[str] = Field(
        default_factory=lambda: [
            r'\d{1,2}/\d{1,2}/\d{4}',      # dd/mm/yyyy
            r'\d{1,2}/\d{1,2}/\d{2}',      # dd/mm/yy
            r'\d{1,2}-\d{1,2}-\d{4}',      # dd-mm-yyyy
            r'\d{1,2}-\d{1,2}-\d{2}',      # dd-mm-yy
            r'\d{1,2}\.\d{1,2}\.\d{4}',    # dd.mm.yyyy
        ],
        description="Regular expressions for date patterns"
    )
    
    number_patterns: List[str] = Field(
        default_factory=lambda: [
            r'^\d{1,3}(\.\d{3})*,\d{2}$',     # 1.234.567,89
            r'^\d+,\d{2}$',                    # 1234,89
            r'^-\d{1,3}(\.\d{3})*,\d{2}$',    # -1.234.567,89
            r'^-\d+,\d{2}$',                   # -1234,89
        ],
        description="Regular expressions for number patterns"
    )
    
    header_keywords: List[str] = Field(
        default_factory=lambda: [
            'código', 'codigo', 'nome', 'descrição', 'descricao',
            'data', 'valor', 'quantidade', 'qtd', 'qtde',
            'produto', 'cliente', 'fornecedor', 'vendedor',
            'período', 'periodo', 'mês', 'mes', 'ano',
            'situação', 'situacao', 'status', 'tipo',
            'categoria', 'grupo', 'setor', 'departamento'
        ],
        description="Keywords that commonly appear in headers"
    )
    
    stop_keywords: List[str] = Field(
        default_factory=lambda: [
            'observações', 'observacoes', 'obs', 'nota', 'notas',
            'fonte', 'elaboração', 'elaboracao', 'responsável', 'responsavel',
            'assinatura', 'aprovação', 'aprovacao', 'data de emissão', 'data de emissao',
            'página', 'pagina', 'folha', 'continua', 'fim', 'final'
        ],
        description="Keywords that indicate end of data tables"
    )
    
    column_mappings: Dict[str, str] = Field(
        default_factory=lambda: {
            'código': 'codigo',
            'descrição': 'descricao',
            'situação': 'situacao',
            'posição': 'posicao',
            'atualizacão': 'atualizacao',
            'informação': 'informacao',
            'operação': 'operacao',
            'comissão': 'comissao',
            'provisão': 'provisao',
            'participação': 'participacao'
        },
        description="Column name mappings for normalization"
    )
    
    cleaning: CleaningConfig = Field(default_factory=CleaningConfig)
    extraction: ExtractionConfig = Field(default_factory=ExtractionConfig)


class LoggingConfig(BaseModel):
    """Configuration for logging."""
    
    level: LogLevel = Field(default=LogLevel.INFO, description="Logging level")
    format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log message format"
    )
    
    file_path: Optional[str] = Field(default=None, description="Log file path (None for console only)")
    max_file_size: int = Field(default=10485760, description="Maximum log file size in bytes (10MB)")
    backup_count: int = Field(default=5, description="Number of backup log files to keep")
    
    performance_logging: bool = Field(default=True, description="Whether to log performance metrics")
    operation_logging: bool = Field(default=True, description="Whether to log operations")


class ExcelWranglerConfig(BaseModel):
    """Main configuration for ExcelWrangler."""
    
    version: str = Field(default="2.0.0", description="Configuration version")
    
    default_profile: str = Field(default="brazilian", description="Default profile to use")
    
    profiles: Dict[str, ProfileConfig] = Field(
        default_factory=lambda: {
            "brazilian": ProfileConfig(name="brazilian"),
            "generic": ProfileConfig(
                name="generic",
                date_patterns=[
                    r'\d{4}-\d{2}-\d{2}',      # yyyy-mm-dd
                    r'\d{2}/\d{2}/\d{4}',      # mm/dd/yyyy
                    r'\d{1,2}/\d{1,2}/\d{4}',  # m/d/yyyy
                ],
                number_patterns=[
                    r'^\d{1,3}(,\d{3})*\.\d{2}$',     # 1,234,567.89
                    r'^\d+\.\d{2}$',                   # 1234.89
                    r'^-\d{1,3}(,\d{3})*\.\d{2}$',    # -1,234,567.89
                    r'^-\d+\.\d{2}$',                  # -1234.89
                ],
                header_keywords=[
                    'code', 'name', 'description', 'date', 'value',
                    'quantity', 'product', 'customer', 'vendor',
                    'period', 'month', 'year', 'status', 'type',
                    'category', 'group', 'department'
                ],
                cleaning=CleaningConfig(
                    decimal_separator=".",
                    thousands_separator=",",
                    currency_symbols=['$', 'USD', 'EUR', '€']
                )
            )
        },
        description="Available profiles"
    )
    
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    
    performance: Dict[str, Any] = Field(
        default_factory=lambda: {
            "chunk_size": 10000,
            "max_memory_usage_mb": 1024,
            "enable_parallel_processing": True,
            "max_workers": 4
        },
        description="Performance-related settings"
    )
    
    @validator('profiles')
    def validate_default_profile_exists(cls, v, values):
        """Ensure the default profile exists in profiles."""
        default_profile = values.get('default_profile')
        if default_profile and default_profile not in v:
            raise ValueError(f"Default profile '{default_profile}' not found in profiles")
        return v
    
    def get_profile(self, profile_name: Optional[str] = None) -> ProfileConfig:
        """Get a profile by name, or the default profile."""
        profile_name = profile_name or self.default_profile
        if profile_name not in self.profiles:
            raise ValueError(f"Profile '{profile_name}' not found")
        return self.profiles[profile_name]