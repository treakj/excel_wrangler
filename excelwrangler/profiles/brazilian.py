"""
Brazilian formatting profile with common patterns and rules.
"""

from typing import Dict, List, Any
import re


class BrazilianProfile:
    """Brazilian formatting conventions and cleaning rules."""
    
    # Common summary/total keywords in Brazilian reports
    SUMMARY_KEYWORDS = [
        'total', 'subtotal', 'soma', 'somatório', 'somatoria',
        'grand total', 'total geral', 'total final',
        'consolidado', 'resumo', 'sumarização', 'sumarizacao'
    ]
    
    # Date format patterns
    DATE_PATTERNS = [
        r'\d{1,2}/\d{1,2}/\d{4}',      # dd/mm/yyyy
        r'\d{1,2}/\d{1,2}/\d{2}',      # dd/mm/yy
        r'\d{1,2}-\d{1,2}-\d{4}',      # dd-mm-yyyy
        r'\d{1,2}-\d{1,2}-\d{2}',      # dd-mm-yy
        r'\d{1,2}\.\d{1,2}\.\d{4}',    # dd.mm.yyyy
    ]
    
    # Number format patterns
    NUMBER_PATTERNS = [
        r'^\d{1,3}(\.\d{3})*,\d{2}$',     # 1.234.567,89
        r'^\d+,\d{2}$',                    # 1234,89
        r'^-\d{1,3}(\.\d{3})*,\d{2}$',    # -1.234.567,89
        r'^-\d+,\d{2}$',                   # -1234,89
    ]
    
    # Currency symbols
    CURRENCY_SYMBOLS = ['R$', 'BRL', 'REAL', 'REAIS']
    
    # Common column name patterns
    COLUMN_MAPPINGS = {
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
    }
    
    @classmethod
    def get_cleaning_rules(cls) -> Dict[str, Any]:
        """Get standard cleaning rules for Brazilian data."""
        return {
            'remove_summary_keywords': cls.SUMMARY_KEYWORDS,
            'date_format': 'dd/mm/yyyy',
            'decimal_separator': ',',
            'thousands_separator': '.',
            'currency_symbols': cls.CURRENCY_SYMBOLS,
            'normalize_columns': True,
            'remove_accents': True,
            'convert_to_lowercase': False
        }
    
    @classmethod
    def normalize_number(cls, value: str) -> float:
        """Convert Brazilian number format to float."""
        if not isinstance(value, str):
            value = str(value)
        
        # Remove currency symbols
        for symbol in cls.CURRENCY_SYMBOLS:
            value = value.replace(symbol, '').strip()
        
        # Remove extra spaces
        value = value.strip()
        
        # Handle negative numbers in parentheses: (123,45) -> -123,45
        if value.startswith('(') and value.endswith(')'):
            value = '-' + value[1:-1]
        
        # Check if it matches Brazilian number pattern
        for pattern in cls.NUMBER_PATTERNS:
            if re.match(pattern, value):
                # Convert: 1.234.567,89 -> 1234567.89
                # Remove thousands separators (dots)
                parts = value.split(',')
                if len(parts) == 2:
                    integer_part = parts[0].replace('.', '')
                    decimal_part = parts[1]
                    return float(f"{integer_part}.{decimal_part}")
                else:
                    # No decimal part
                    return float(value.replace('.', ''))
        
        # If not Brazilian format, try standard conversion
        try:
            return float(value)
        except ValueError:
            raise ValueError(f"Cannot convert '{value}' to number")
    
    @classmethod
    def normalize_date(cls, value: str) -> str:
        """Normalize Brazilian date formats to ISO format."""
        if not isinstance(value, str):
            value = str(value)
        
        value = value.strip()
        
        # Pattern: dd/mm/yyyy or dd/mm/yy
        match = re.match(r'(\d{1,2})/(\d{1,2})/(\d{2,4})', value)
        if match:
            day, month, year = match.groups()
            if len(year) == 2:
                year = '20' + year if int(year) < 50 else '19' + year
            return f"{year.zfill(4)}-{month.zfill(2)}-{day.zfill(2)}"
        
        # Pattern: dd-mm-yyyy or dd-mm-yy
        match = re.match(r'(\d{1,2})-(\d{1,2})-(\d{2,4})', value)
        if match:
            day, month, year = match.groups()
            if len(year) == 2:
                year = '20' + year if int(year) < 50 else '19' + year
            return f"{year.zfill(4)}-{month.zfill(2)}-{day.zfill(2)}"
        
        # Pattern: dd.mm.yyyy
        match = re.match(r'(\d{1,2})\.(\d{1,2})\.(\d{4})', value)
        if match:
            day, month, year = match.groups()
            return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        
        return value  # Return original if no pattern matches
    
    @classmethod
    def normalize_column_name(cls, column_name: str) -> str:
        """Normalize column names according to Brazilian conventions."""
        if not isinstance(column_name, str):
            column_name = str(column_name)
        
        # Convert to lowercase
        normalized = column_name.lower().strip()
        
        # Remove extra spaces and replace with underscores
        normalized = re.sub(r'\s+', '_', normalized)
        
        # Remove accents if configured
        accent_map = {
            'á': 'a', 'à': 'a', 'ã': 'a', 'â': 'a', 'ä': 'a',
            'é': 'e', 'è': 'e', 'ê': 'e', 'ë': 'e',
            'í': 'i', 'ì': 'i', 'î': 'i', 'ï': 'i',
            'ó': 'o', 'ò': 'o', 'õ': 'o', 'ô': 'o', 'ö': 'o',
            'ú': 'u', 'ù': 'u', 'û': 'u', 'ü': 'u',
            'ç': 'c', 'ñ': 'n'
        }
        
        for accented, plain in accent_map.items():
            normalized = normalized.replace(accented, plain)
        
        # Apply specific mappings
        for original, replacement in cls.COLUMN_MAPPINGS.items():
            if original in normalized:
                normalized = normalized.replace(original, replacement)
        
        # Remove special characters except underscores
        normalized = re.sub(r'[^a-z0-9_]', '', normalized)
        
        # Remove leading/trailing underscores
        normalized = normalized.strip('_')
        
        # Ensure it doesn't start with a number
        if normalized and normalized[0].isdigit():
            normalized = 'col_' + normalized
        
        return normalized or 'unnamed_column'
    
    @classmethod
    def detect_data_type(cls, series) -> str:
        """Detect data type considering Brazilian formats."""
        non_null_values = series.dropna()
        
        if len(non_null_values) == 0:
            return 'empty'
        
        # Sample some values for type detection
        sample_size = min(10, len(non_null_values))
        sample_values = non_null_values.head(sample_size)
        
        date_count = 0
        number_count = 0
        text_count = 0
        
        for value in sample_values:
            value_str = str(value).strip()
            
            # Check for date patterns
            if any(re.search(pattern, value_str) for pattern in cls.DATE_PATTERNS):
                date_count += 1
            # Check for number patterns
            elif any(re.match(pattern, value_str) for pattern in cls.NUMBER_PATTERNS):
                number_count += 1
            # Check for regular numbers
            elif cls._is_numeric(value_str):
                number_count += 1
            else:
                text_count += 1
        
        # Determine predominant type
        total = date_count + number_count + text_count
        if total == 0:
            return 'text'
        
        date_ratio = date_count / total
        number_ratio = number_count / total
        
        if date_ratio > 0.6:
            return 'date'
        elif number_ratio > 0.6:
            return 'number'
        else:
            return 'text'
    
    @classmethod
    def _is_numeric(cls, value_str: str) -> bool:
        """Check if string represents a number (including Brazilian format)."""
        try:
            float(value_str)
            return True
        except ValueError:
            # Try Brazilian format conversion
            try:
                cls.normalize_number(value_str)
                return True
            except ValueError:
                return False
    
    @classmethod
    def get_common_stop_keywords(cls) -> List[str]:
        """Get common keywords that indicate end of data tables."""
        return [
            'observações', 'observacoes', 'obs', 'nota', 'notas',
            'fonte', 'elaboração', 'elaboracao', 'responsável', 'responsavel',
            'assinatura', 'aprovação', 'aprovacao', 'data de emissão', 'data de emissao',
            'página', 'pagina', 'folha', 'continua', 'fim', 'final'
        ]
    
    @classmethod
    def get_header_indicators(cls) -> List[str]:
        """Get words that commonly appear in table headers."""
        return [
            'código', 'codigo', 'nome', 'descrição', 'descricao',
            'data', 'valor', 'quantidade', 'qtd', 'qtde',
            'produto', 'cliente', 'fornecedor', 'vendedor',
            'período', 'periodo', 'mês', 'mes', 'ano',
            'situação', 'situacao', 'status', 'tipo',
            'categoria', 'grupo', 'setor', 'departamento'
        ]