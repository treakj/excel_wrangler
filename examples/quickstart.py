"""
ExcelWrangler - Quickstart Example

This example demonstrates the basic usage of ExcelWrangler components
to extract and clean data from a typical Brazilian Excel report.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys
import os

# Add the parent directory to Python path so we can import excelwrangler
sys.path.insert(0, str(Path(__file__).parent.parent))

from excelwrangler import SmartTableFinder, FlexibleExtractor, IntelligentCleaner
from excelwrangler.profiles.brazilian import BrazilianProfile


def create_sample_excel_file():
    """Create a sample Excel file that mimics a typical Brazilian report."""
    
    # Sample data that represents a messy Brazilian sales report
    data = {
        'A': [
            '', 'EMPRESA BRASILEIRA LTDA', 'CNPJ: 12.345.678/0001-90', '',
            'RELATÓRIO DE VENDAS - MARÇO 2024', '', 'Emitido em: 31/03/2024', '',
            'Código', 'P001', 'P002', 'P003', 'P004', '',
            'TOTAL GERAL', '', 'Observações:', 'Dados sujeitos a alteração'
        ],
        'B': [
            '', 'Rua das Flores, 123 - São Paulo/SP', '', '',
            '', '', '', '',
            'Descrição do Produto', 'Notebook Dell Inspiron 15', 'Mouse Logitech MX Master', 
            'Teclado Mecânico Razer', 'Monitor Samsung 24"', '',
            '', '', 'Este relatório apresenta', 'as vendas consolidadas do mês'
        ],
        'C': [
            '', '', '', '', '', '', '', '',
            'Quantidade', '5', '12', '8', '3', '',
            '28', '', '', ''
        ],
        'D': [
            '', '', '', '', '', '', '', '',
            'Valor Unitário', 'R$ 2.500,00', 'R$ 189,90', 'R$ 245,50', 'R$ 1.200,00', '',
            '', '', '', ''
        ],
        'E': [
            '', '', '', '', '', '', '', '',
            'Valor Total', 'R$ 12.500,00', 'R$ 2.278,80', 'R$ 1.964,00', 'R$ 3.600,00', '',
            'R$ 20.342,80', '', '', ''
        ],
        'F': [
            '', '', '', '', '', '', '', '',
            'Data da Venda', '15/03/2024', '20/03/2024', '25/03/2024', '28/03/2024', '',
            '', '', '', ''
        ]
    }
    
    df = pd.DataFrame(data)
    
    # Save to Excel file
    sample_file = Path(__file__).parent / 'sample_brazilian_report.xlsx'
    df.to_excel(sample_file, index=False, header=False)
    
    print(f"📄 Arquivo de exemplo criado: {sample_file}")
    return sample_file


def example_1_basic_extraction():
    """Example 1: Basic data extraction using FlexibleExtractor"""
    
    print("\n" + "="*60)
    print("🎯 EXEMPLO 1: Extração Básica de Dados")
    print("="*60)
    
    # Create sample file
    sample_file = create_sample_excel_file()
    
    # Initialize extractor
    extractor = FlexibleExtractor()
    
    # Extract data using anchor
    print("🔍 Extraindo dados usando âncora 'Código'...")
    
    try:
        data = extractor.extract(
            file_path=str(sample_file),
            anchor='Código',
            range_spec={
                'cols_before': 0,      # Include anchor column
                'cols_after': 5,       # Include 5 columns to the right
                'rows_skip_after': 0,  # Don't skip rows after anchor
                'rows_take': 'until_blank'  # Stop at blank row
            }
        )
        
        print(f"✅ Dados extraídos com sucesso!")
        print(f"   Dimensões: {data.shape[0]} linhas x {data.shape[1]} colunas")
        print("\n📊 Primeiras linhas dos dados brutos:")
        print(data.head())
        
        return data
        
    except Exception as e:
        print(f"❌ Erro na extração: {e}")
        return None
    
    finally:
        # Clean up
        if sample_file.exists():
            sample_file.unlink()


def example_2_smart_table_finder():
    """Example 2: Automatic table detection using SmartTableFinder"""
    
    print("\n" + "="*60)
    print("🔍 EXEMPLO 2: Detecção Automática de Tabelas")
    print("="*60)
    
    # Create sample file
    sample_file = create_sample_excel_file()
    
    try:
        # Initialize table finder
        finder = SmartTableFinder(
            min_rows=3,
            min_cols=3,
            min_density=0.5
        )
        
        print("🔍 Procurando tabelas automaticamente...")
        
        # Find all tables
        tables = finder.find_all_tables(str(sample_file))
        
        print(f"✅ Encontradas {len(tables)} tabelas!")
        
        for i, table in enumerate(tables):
            print(f"\n📋 Tabela {i+1}:")
            print(f"   Posição: {table.start_cell} até {table.end_cell}")
            print(f"   Confiança: {table.confidence_score:.1%}")
            print(f"   Cabeçalho detectado: {'Sim' if table.header_detected else 'Não'}")
            print(f"   Tipos de dados: {list(table.data_types_detected.values())}")
        
        return tables
        
    except Exception as e:
        print(f"❌ Erro na detecção: {e}")
        return None
    
    finally:
        # Clean up
        if sample_file.exists():
            sample_file.unlink()


def example_3_intelligent_cleaning():
    """Example 3: Data cleaning with Brazilian profile"""
    
    print("\n" + "="*60)
    print("🧹 EXEMPLO 3: Limpeza Inteligente de Dados")
    print("="*60)
    
    # Create messy data that needs cleaning
    messy_data = pd.DataFrame({
        'Código do Produto': ['P001', 'P002', 'P003', 'TOTAL GERAL', ''],
        'Descrição': ['Notebook', 'Mouse', 'Teclado', 'SOMA DOS PRODUTOS', ''],
        'Quantidade': ['5', '12', '8', '25', ''],
        'Valor Unitário': ['R$ 2.500,00', 'R$ 189,90', 'R$ 245,50', '', ''],
        'Valor Total': ['R$ 12.500,00', 'R$ 2.278,80', 'R$ 1.964,00', 'R$ 16.742,80', ''],
        'Data Venda': ['15/03/2024', '20/03/2024', '25/03/2024', '', '']
    })
    
    print("📊 Dados originais (bagunçados):")
    print(messy_data)
    print(f"   Dimensões: {messy_data.shape}")
    print(f"   Tipos de dados: {messy_data.dtypes.to_dict()}")
    
    # Initialize cleaner with Brazilian profile
    cleaner = IntelligentCleaner(profile='brazilian')
    
    print("\n🧹 Aplicando limpeza inteligente...")
    
    # Clean the data
    clean_data = cleaner.auto_clean(messy_data)
    
    print("\n✅ Dados limpos:")
    print(clean_data)
    print(f"   Dimensões: {clean_data.shape}")
    print(f"   Tipos de dados: {clean_data.dtypes.to_dict()}")
    
    # Generate cleaning summary
    summary = cleaner.get_cleaning_summary(messy_data, clean_data)
    
    print("\n📈 Resumo da limpeza:")
    print(f"   Linhas removidas: {summary['rows_removed']}")
    print(f"   Colunas removidas: {summary['columns_removed']}")
    print(f"   Tipos detectados: {summary['data_types_detected']}")
    
    return clean_data


def example_4_brazilian_formatting():
    """Example 4: Brazilian number and date formatting"""
    
    print("\n" + "="*60)
    print("🇧🇷 EXEMPLO 4: Formatação Brasileira")
    print("="*60)
    
    # Test Brazilian number formats
    print("💰 Convertendo números brasileiros:")
    brazilian_numbers = [
        'R$ 1.234,56',
        '10.500,00',
        '(2.345,67)',  # Negative in parentheses
        'BRL 999.999,99'
    ]
    
    for br_number in brazilian_numbers:
        converted = BrazilianProfile.normalize_number(br_number)
        print(f"   {br_number:>15} → {converted:>12.2f}")
    
    # Test Brazilian date formats
    print("\n📅 Convertendo datas brasileiras:")
    brazilian_dates = [
        '15/03/2024',
        '1/4/24',
        '31-12-2023',
        '25.06.2024'
    ]
    
    for br_date in brazilian_dates:
        try:
            converted = BrazilianProfile.normalize_date(br_date)
            print(f"   {br_date:>12} → {converted}")
        except:
            print(f"   {br_date:>12} → (erro na conversão)")
    
    # Test column name normalization
    print("\n🏷️  Normalizando nomes de colunas:")
    column_names = [
        'Código do Produto',
        'Descrição Detalhada',
        '  VALOR TOTAL  ',
        'Situação Atual',
        'Data de Atualização'
    ]
    
    for col_name in column_names:
        normalized = BrazilianProfile.normalize_column_name(col_name)
        print(f"   {col_name:>25} → {normalized}")


def example_5_complete_pipeline():
    """Example 5: Complete pipeline from detection to cleaning"""
    
    print("\n" + "="*60)
    print("🔄 EXEMPLO 5: Pipeline Completo")
    print("="*60)
    
    # Create sample file
    sample_file = create_sample_excel_file()
    
    try:
        print("1️⃣ Detectando tabelas...")
        
        # Step 1: Find tables
        finder = SmartTableFinder()
        tables = finder.find_all_tables(str(sample_file))
        
        if not tables:
            print("❌ Nenhuma tabela encontrada!")
            return
        
        best_table = tables[0]
        print(f"   ✅ Melhor tabela: {best_table.start_cell}-{best_table.end_cell} (confiança: {best_table.confidence_score:.1%})")
        
        print("\n2️⃣ Extraindo dados...")
        
        # Step 2: Extract data
        extractor = FlexibleExtractor()
        raw_data = extractor.extract(
            file_path=str(sample_file),
            anchor='Código',
            range_spec={'cols_after': 5, 'rows_take': 'until_blank'}
        )
        
        print(f"   ✅ Dados extraídos: {raw_data.shape[0]} linhas x {raw_data.shape[1]} colunas")
        
        print("\n3️⃣ Limpando dados...")
        
        # Step 3: Clean data
        cleaner = IntelligentCleaner(profile='brazilian')
        clean_data = cleaner.auto_clean(raw_data)
        
        print(f"   ✅ Dados limpos: {clean_data.shape[0]} linhas x {clean_data.shape[1]} colunas")
        
        print("\n📊 Resultado final:")
        print(clean_data.head())
        
        # Export to Excel
        output_file = Path(__file__).parent / 'output_clean_data.xlsx'
        clean_data.to_excel(output_file, index=False)
        print(f"\n💾 Dados salvos em: {output_file}")
        
        return clean_data
        
    except Exception as e:
        print(f"❌ Erro no pipeline: {e}")
        return None
    
    finally:
        # Clean up
        if sample_file.exists():
            sample_file.unlink()


def main():
    """Run all examples"""
    
    print("🐍📊 ExcelWrangler - Exemplos de Uso")
    print("="*60)
    print("Este script demonstra como usar o ExcelWrangler para")
    print("extrair e limpar dados de relatórios Excel brasileiros.")
    
    try:
        # Run all examples
        example_1_basic_extraction()
        example_2_smart_table_finder()
        example_3_intelligent_cleaning()
        example_4_brazilian_formatting()
        example_5_complete_pipeline()
        
        print("\n" + "="*60)
        print("✅ Todos os exemplos executados com sucesso!")
        print("="*60)
        print("\n💡 Próximos passos:")
        print("   1. Teste com seus próprios arquivos Excel")
        print("   2. Ajuste os parâmetros conforme necessário")
        print("   3. Explore a documentação para funcionalidades avançadas")
        print("\n📖 Documentação: README.md")
        print("🧪 Testes: execute 'pytest tests/' para ver mais exemplos")
        
    except Exception as e:
        print(f"\n❌ Erro durante execução dos exemplos: {e}")
        print("💡 Verifique se todas as dependências estão instaladas:")
        print("   pip install pandas numpy openpyxl")


if __name__ == "__main__":
    main()