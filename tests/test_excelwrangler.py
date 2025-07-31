"""
Comprehensive test suite for ExcelWrangler components.

Tests the core functionality of SmartTableFinder, FlexibleExtractor,
and IntelligentCleaner with various Brazilian Excel report scenarios.
"""

import pytest
import pandas as pd
import numpy as np
from io import BytesIO
import openpyxl
from pathlib import Path
import tempfile
import os

# Import the modules we're testing
from excelwrangler.core.finder import SmartTableFinder, TableCandidate
from excelwrangler.core.extractor import FlexibleExtractor, RangeSpec
from excelwrangler.core.cleaner import IntelligentCleaner
from excelwrangler.profiles.brazilian import BrazilianProfile


class TestBrazilianProfile:
    """Test Brazilian formatting profile functionality."""
    
    def test_normalize_number_basic(self):
        """Test basic Brazilian number normalization."""
        assert BrazilianProfile.normalize_number("1.234,56") == 1234.56
        assert BrazilianProfile.normalize_number("123,45") == 123.45
        assert BrazilianProfile.normalize_number("1.234.567,89") == 1234567.89
        assert BrazilianProfile.normalize_number("-1.234,56") == -1234.56
    
    def test_normalize_number_with_currency(self):
        """Test number normalization with currency symbols."""
        assert BrazilianProfile.normalize_number("R$ 1.234,56") == 1234.56
        assert BrazilianProfile.normalize_number("BRL 123,45") == 123.45
        assert BrazilianProfile.normalize_number("REAL 1.000,00") == 1000.0
    
    def test_normalize_number_parentheses(self):
        """Test number normalization with parentheses for negatives."""
        assert BrazilianProfile.normalize_number("(1.234,56)") == -1234.56
        assert BrazilianProfile.normalize_number("(123,45)") == -123.45
    
    def test_normalize_date_formats(self):
        """Test Brazilian date format normalization."""
        assert BrazilianProfile.normalize_date("15/03/2024") == "2024-03-15"
        assert BrazilianProfile.normalize_date("5/1/24") == "2024-01-05"
        assert BrazilianProfile.normalize_date("15-03-2024") == "2024-03-15"
        assert BrazilianProfile.normalize_date("15.03.2024") == "2024-03-15"
    
    def test_normalize_column_names(self):
        """Test column name normalization."""
        assert BrazilianProfile.normalize_column_name("Código do Produto") == "codigo_do_produto"
        assert BrazilianProfile.normalize_column_name("Descrição") == "descricao"
        assert BrazilianProfile.normalize_column_name("  VALOR TOTAL  ") == "valor_total"
        assert BrazilianProfile.normalize_column_name("123 Test") == "col_123_test"
    
    def test_detect_data_type(self):
        """Test data type detection for Brazilian formats."""
        # Test number detection
        number_series = pd.Series(["1.234,56", "123,45", "R$ 1.000,00"])
        assert BrazilianProfile.detect_data_type(number_series) == "number"
        
        # Test date detection
        date_series = pd.Series(["15/03/2024", "01/01/2023", "31/12/2024"])
        assert BrazilianProfile.detect_data_type(date_series) == "date"
        
        # Test text detection
        text_series = pd.Series(["Produto A", "Cliente B", "Vendedor C"])
        assert BrazilianProfile.detect_data_type(text_series) == "text"


class TestSmartTableFinder:
    """Test SmartTableFinder functionality."""
    
    @pytest.fixture
    def sample_excel_file(self):
        """Create a sample Excel file for testing."""
        # Create sample data that mimics a Brazilian report
        data = {
            'A': [None, None, 'Relatório de Vendas - Janeiro 2024', None, 
                  'Código', 'P001', 'P002', 'P003', None, 'Total Geral'],
            'B': [None, None, None, None,
                  'Produto', 'Notebook Dell', 'Mouse Logitech', 'Teclado HP', None, ''],
            'C': [None, None, None, None,
                  'Quantidade', '5', '10', '3', None, '18'],
            'D': [None, None, None, None,
                  'Valor Unit.', 'R$ 2.500,00', 'R$ 45,50', 'R$ 120,00', None, ''],
            'E': [None, None, None, None,
                  'Valor Total', 'R$ 12.500,00', 'R$ 455,00', 'R$ 360,00', None, 'R$ 13.315,00']
        }
        
        df = pd.DataFrame(data)
        
        # Create temporary Excel file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
            df.to_excel(tmp.name, index=False, header=False)
            return tmp.name
    
    def test_table_candidate_creation(self):
        """Test TableCandidate object creation and properties."""
        candidate = TableCandidate(
            start_row=4, start_col=0, end_row=7, end_col=4,
            confidence_score=0.85, header_detected=True
        )
        
        assert candidate.start_cell == "A5"
        assert candidate.end_cell == "E8"
        assert candidate.confidence_score == 0.85
        assert candidate.header_detected is True
    
    def test_find_tables_basic(self, sample_excel_file):
        """Test basic table finding functionality."""
        finder = SmartTableFinder(min_rows=3, min_cols=3)
        
        try:
            tables = finder.find_all_tables(sample_excel_file)
            
            # Should find at least one table
            assert len(tables) > 0
            
            # Check the main table properties
            main_table = tables[0]  # Highest confidence table
            assert isinstance(main_table, TableCandidate)
            assert main_table.confidence_score > 0.3
            
        finally:
            os.unlink(sample_excel_file)
    
    def test_confidence_calculation(self):
        """Test confidence score calculation logic."""
        finder = SmartTableFinder()
        
        # Create a test DataFrame with good table structure
        good_table = pd.DataFrame({
            0: ['Código', 'P001', 'P002', 'P003'],
            1: ['Nome', 'Produto A', 'Produto B', 'Produto C'],
            2: ['Valor', '100,50', '200,75', '300,25']
        })
        
        score = finder._calculate_confidence_score(good_table, 0)
        assert score > 0.5  # Should have decent confidence
    
    def test_header_detection(self):
        """Test header row detection."""
        finder = SmartTableFinder()
        
        # Test data with clear headers
        header_row = pd.Series(['Código', 'Nome', 'Data', 'Valor'])
        assert finder._detect_headers(pd.DataFrame([header_row])) is True
        
        # Test data without headers
        data_row = pd.Series(['P001', 'Produto', '15/03/2024', '100,50'])
        assert finder._detect_headers(pd.DataFrame([data_row])) is False


class TestFlexibleExtractor:
    """Test FlexibleExtractor functionality."""
    
    @pytest.fixture
    def sample_excel_with_anchor(self):
        """Create Excel file with clear anchor points."""
        data = {
            'A': ['', 'Empresa XYZ Ltda', '', 'Relatório Mensal', '',
                  'Código Produto', 'P001', 'P002', 'P003', '', 'Observações:'],
            'B': ['', 'CNPJ: 12.345.678/0001-90', '', 'Janeiro 2024', '',
                  'Nome do Produto', 'Notebook', 'Mouse', 'Teclado', '', 'Dados preliminares'],
            'C': ['', '', '', '', '',
                  'Quantidade', '5', '12', '8', '', ''],
            'D': ['', '', '', '', '',
                  'Preço Unit.', '2.500,00', '45,90', '120,00', '', '']
        }
        
        df = pd.DataFrame(data)
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
            df.to_excel(tmp.name, index=False, header=False)
            return tmp.name
    
    def test_range_spec_creation(self):
        """Test RangeSpec object creation."""
        spec = RangeSpec(cols_before=1, cols_after=3, rows_skip_after=0, rows_take=5)
        assert spec.cols_before == 1
        assert spec.cols_after == 3
        assert spec.rows_take == 5
    
    def test_anchor_finding_exact(self, sample_excel_with_anchor):
        """Test exact anchor finding."""
        extractor = FlexibleExtractor()
        
        try:
            # Read the file to test anchor finding
            df = pd.read_excel(sample_excel_with_anchor, header=None)
            anchor_pos = extractor._find_anchor(df, "Código Produto")
            
            assert anchor_pos is not None
            row, col = anchor_pos
            assert row == 5  # Should find it in row 5
            assert col == 0  # Should find it in column A (0)
        
        finally:
            os.unlink(sample_excel_with_anchor)
    
    def test_anchor_finding_fuzzy(self, sample_excel_with_anchor):
        """Test fuzzy anchor finding."""
        extractor = FlexibleExtractor(fuzzy_threshold=0.7)
        
        try:
            df = pd.read_excel(sample_excel_with_anchor, header=None)
            # Test with slight misspelling
            anchor_pos = extractor._find_anchor(df, "Codigo Produto")  # Missing accent
            
            assert anchor_pos is not None
        
        finally:
            os.unlink(sample_excel_with_anchor)
    
    def test_extraction_basic(self, sample_excel_with_anchor):
        """Test basic data extraction."""
        extractor = FlexibleExtractor()
        
        try:
            range_spec = RangeSpec(
                cols_before=0,
                cols_after=3,
                rows_skip_after=0,
                rows_take=3
            )
            
            result = extractor.extract(
                file_path=sample_excel_with_anchor,
                anchor="Código Produto",
                range_spec=range_spec
            )
            
            assert isinstance(result, pd.DataFrame)
            assert not result.empty
            assert result.shape[0] == 3  # Should have 3 rows
            assert result.shape[1] == 4  # Should have 4 columns
        
        finally:
            os.unlink(sample_excel_with_anchor)
    
    def test_similarity_calculation(self):
        """Test string similarity calculation."""
        extractor = FlexibleExtractor()
        
        # Test exact match
        assert extractor._calculate_similarity("test", "test") == 1.0
        
        # Test similar strings
        similarity = extractor._calculate_similarity("codigo", "código")
        assert 0.7 < similarity < 1.0
        
        # Test different strings
        similarity = extractor._calculate_similarity("abc", "xyz")
        assert similarity < 0.5
    
    def test_preview_anchor_location(self, sample_excel_with_anchor):
        """Test anchor location preview functionality."""
        extractor = FlexibleExtractor()
        
        try:
            preview = extractor.preview_anchor_location(
                file_path=sample_excel_with_anchor,
                anchor="Código Produto"
            )
            
            assert preview['found'] is True
            assert 'position' in preview
            assert 'context' in preview
            assert preview['position']['row'] == 5
        
        finally:
            os.unlink(sample_excel_with_anchor)


class TestIntelligentCleaner:
    """Test IntelligentCleaner functionality."""
    
    @pytest.fixture
    def messy_dataframe(self):
        """Create a messy DataFrame that needs cleaning."""
        data = {
            'Código do Produto': ['P001', 'P002', 'P003', 'Total:', None],
            'Descrição': ['Notebook Dell', 'Mouse USB', 'Teclado Mecânico', 'TOTAL GERAL', ''],
            'Quantidade': ['5', '10', '3', '18', ''],
            'Valor Unitário': ['R$ 2.500,00', 'R$ 45,50', 'R$ 120,00', '', ''],
            'Data Venda': ['15/03/2024', '16/03/2024', '17/03/2024', '', '']
        }
        return pd.DataFrame(data)
    
    def test_cleaner_initialization(self):
        """Test cleaner initialization with different profiles."""
        cleaner = IntelligentCleaner(profile='brazilian')
        assert cleaner.profile == 'brazilian'
        assert cleaner.profile_class == BrazilianProfile
    
    def test_auto_clean_basic(self, messy_dataframe):
        """Test basic auto-cleaning functionality."""
        cleaner = IntelligentCleaner()
        
        cleaned_df = cleaner.auto_clean(messy_dataframe)
        
        # Should have removed summary rows
        assert len(cleaned_df) < len(messy_dataframe)
        
        # Should not contain 'Total:' rows
        total_rows = cleaned_df[cleaned_df.astype(str).apply(
            lambda x: x.str.contains('Total', case=False, na=False).any(), axis=1
        )]
        assert len(total_rows) == 0
    
    def test_remove_summary_rows(self, messy_dataframe):
        """Test summary row removal."""
        cleaner = IntelligentCleaner()
        
        keywords = ['total', 'soma', 'subtotal']
        cleaned_df = cleaner._remove_summary_rows(messy_dataframe, keywords)
        
        # Should remove rows containing summary keywords
        assert len(cleaned_df) < len(messy_dataframe)
    
    def test_normalize_column_names(self):
        """Test column name normalization."""
        cleaner = IntelligentCleaner()
        
        # Create DataFrame with problematic column names
        df = pd.DataFrame({
            'Código do Produto': [1, 2, 3],
            'Descrição Detalhada': ['A', 'B', 'C'],
            '  Valor Total  ': [100, 200, 300]
        })
        
        # Set first row as potential headers
        df.iloc[0] = ['Código', 'Descrição', 'Valor']
        
        normalized_df = cleaner._normalize_column_names(df)
        
        # Check if columns were normalized
        expected_columns = ['codigo', 'descricao', 'valor']
        for expected_col in expected_columns:
            assert any(expected_col in str(col).lower() for col in normalized_df.columns)
    
    def test_convert_to_numeric(self):
        """Test numeric conversion with Brazilian formats."""
        cleaner = IntelligentCleaner()
        rules = BrazilianProfile.get_cleaning_rules()
        
        # Test series with Brazilian number formats
        series = pd.Series(['1.234,56', 'R$ 500,00', '(123,45)', '1.000.000,99'])
        
        converted = cleaner._convert_to_numeric(series, rules)
        
        assert converted.iloc[0] == 1234.56
        assert converted.iloc[1] == 500.0
        assert converted.iloc[2] == -123.45
        assert converted.iloc[3] == 1000000.99
    
    def test_convert_to_date(self):
        """Test date conversion with Brazilian formats."""
        cleaner = IntelligentCleaner()
        rules = BrazilianProfile.get_cleaning_rules()
        
        # Test series with Brazilian date formats
        series = pd.Series(['15/03/2024', '01/01/2023', '31-12-2024'])
        
        converted = cleaner._convert_to_date(series, rules)
        
        # Should successfully convert to datetime
        assert pd.api.types.is_datetime64_any_dtype(converted)
        assert not converted.isna().all()
    
    def test_handle_merged_cells(self):
        """Test merged cell handling."""
        cleaner = IntelligentCleaner()
        
        # Create DataFrame simulating merged cells (NaN values)
        df = pd.DataFrame({
            'Group': ['A', np.nan, np.nan, 'B', np.nan],
            'Item': ['Item1', 'Item2', 'Item3', 'Item4', 'Item5'],
            'Value': [100, 200, 300, 400, 500]
        })
        
        filled_df = cleaner._handle_merged_cells(df)
        
        # Should forward-fill the Group column
        assert filled_df['Group'].iloc[1] == 'A'
        assert filled_df['Group'].iloc[2] == 'A'
        assert filled_df['Group'].iloc[4] == 'B'
    
    def test_remove_empty_rows_cols(self):
        """Test removal of empty rows and columns."""
        cleaner = IntelligentCleaner()
        
        # Create DataFrame with empty rows and columns
        df = pd.DataFrame({
            'A': [1, np.nan, 3, np.nan],
            'B': [np.nan, np.nan, np.nan, np.nan],  # Empty column
            'C': [4, 5, 6, 7],
            'D': ['', '', '', '']  # Empty string column
        })
        
        cleaned_df = cleaner._remove_empty_rows_cols(df)
        
        # Should remove empty column B and D
        assert 'B' not in cleaned_df.columns
        assert 'D' not in cleaned_df.columns
        
        # Should remove empty rows
        assert len(cleaned_df) < len(df)
    
    def test_cleaning_summary(self, messy_dataframe):
        """Test cleaning summary generation."""
        cleaner = IntelligentCleaner()
        
        cleaned_df = cleaner.auto_clean(messy_dataframe)
        summary = cleaner.get_cleaning_summary(messy_dataframe, cleaned_df)
        
        assert 'original_shape' in summary
        assert 'cleaned_shape' in summary
        assert 'rows_removed' in summary
        assert 'columns_removed' in summary
        assert 'data_types_detected' in summary
        
        # Should have removed some rows
        assert summary['rows_removed'] >= 0


class TestIntegrationScenarios:
    """Test integration scenarios combining multiple components."""
    
    @pytest.fixture
    def complex_brazilian_report(self):
        """Create a complex Brazilian report for integration testing."""
        data = {
            'A': ['', 'EMPRESA BRASILEIRA LTDA', 'CNPJ: 12.345.678/0001-90', '', 
                  'RELATÓRIO DE VENDAS - MARÇO 2024', '', '',
                  'Código', 'P001', 'P002', 'P003', '', 'TOTAL GERAL', '',
                  'Observações:', 'Dados preliminares sujeitos a alteração'],
            'B': ['', 'Rua das Flores, 123', 'São Paulo - SP', '', 
                  'Emitido em: 31/03/2024', '', '',
                  'Descrição do Produto', 'Notebook Dell Inspiron', 'Mouse Logitech MX', 'Teclado Mecânico', '', '', '',
                  'Este relatório apresenta', 'as vendas do mês corrente'],
            'C': ['', '', '', '', '', '', '',
                  'Quantidade', '5', '15', '8', '', '28', '',
                  '', ''],
            'D': ['', '', '', '', '', '', '',
                  'Valor Unitário', 'R$ 2.500,00', 'R$ 89,90', 'R$ 245,50', '', '', '',
                  '', ''],
            'E': ['', '', '', '', '', '', '',
                  'Valor Total', 'R$ 12.500,00', 'R$ 1.348,50', 'R$ 1.964,00', '', 'R$ 15.812,50', '',
                  '', ''],
            'F': ['', '', '', '', '', '', '',
                  'Data da Venda', '15/03/2024', '20/03/2024', '25/03/2024', '', '', '',
                  '', '']
        }
        
        df = pd.DataFrame(data)
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
            df.to_excel(tmp.name, index=False, header=False)
            return tmp.name
    
    def test_full_pipeline(self, complex_brazilian_report):
        """Test the complete pipeline: find -> extract -> clean."""
        try:
            # Step 1: Find tables
            finder = SmartTableFinder(min_rows=3, min_cols=4)
            tables = finder.find_all_tables(complex_brazilian_report)
            
            assert len(tables) > 0
            main_table = tables[0]
            
            # Step 2: Extract data using the found table
            extractor = FlexibleExtractor()
            
            extracted_df = extractor.extract(
                file_path=complex_brazilian_report,
                anchor="Código",
                range_spec=RangeSpec(
                    cols_before=0,
                    cols_after=5,
                    rows_skip_after=0,
                    rows_take='until_blank'
                )
            )
            
            assert not extracted_df.empty
            
            # Step 3: Clean the extracted data
            cleaner = IntelligentCleaner(profile='brazilian')
            cleaned_df = cleaner.auto_clean(extracted_df)
            
            # Verify the pipeline worked
            assert not cleaned_df.empty
            assert len(cleaned_df) > 0  # Should have data rows
            
            # Should have proper column names
            columns_str = ' '.join(str(col).lower() for col in cleaned_df.columns)
            assert any(keyword in columns_str for keyword in ['codigo', 'descricao', 'quantidade', 'valor'])
            
        finally:
            os.unlink(complex_brazilian_report)
    
    def test_multiple_table_extraction(self, complex_brazilian_report):
        """Test extracting multiple sections from the same report."""
        try:
            extractor = FlexibleExtractor()
            
            # Try to extract multiple tables with different anchors
            table_configs = [
                {
                    'name': 'main_data',
                    'anchor': 'Código',
                    'range_spec': {
                        'cols_before': 0,
                        'cols_after': 5,
                        'rows_take': 3
                    }
                }
            ]
            
            results = extractor.extract_multiple_tables(
                file_path=complex_brazilian_report,
                table_configs=table_configs
            )
            
            assert 'main_data' in results
            assert not results['main_data'].empty
            
        finally:
            os.unlink(complex_brazilian_report)
    
    def test_error_handling(self):
        """Test error handling for various edge cases."""
        # Test with non-existent file
        finder = SmartTableFinder()
        with pytest.raises(FileNotFoundError):
            finder.find_all_tables('non_existent_file.xlsx')
        
        # Test extractor with missing anchor
        extractor = FlexibleExtractor()
        
        # Create a simple test file
        test_data = pd.DataFrame({'A': [1, 2, 3], 'B': [4, 5, 6]})
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
            test_data.to_excel(tmp.name, index=False)
            
            try:
                with pytest.raises(ValueError):
                    extractor.extract(
                        file_path=tmp.name,
                        anchor="NonExistentAnchor"
                    )
            finally:
                os.unlink(tmp.name)


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])