"""
ExcelWrangler - Real World Scenarios

This file contains examples of real-world scenarios that ExcelWrangler
is designed to handle, including common patterns found in Brazilian
enterprise Excel reports.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys
from datetime import datetime, timedelta
import random

# Add the parent directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from excelwrangler import SmartTableFinder, FlexibleExtractor, IntelligentCleaner


def scenario_1_sap_export_report():
    """
    Scenario 1: SAP Export Report
    
    Typical characteristics:
    - Multiple header rows with company info
    - Merged cells for grouping
    - Mixed data types
    - Summary rows with totals
    - Brazilian date/number formats
    """
    
    print("\n" + "="*70)
    print("🏢 CENÁRIO 1: Relatório Exportado do SAP")
    print("="*70)
    
    # Create realistic SAP-style report
    sap_data = {
        'A': ['', 'RELATÓRIO SAP - MÓDULO FI/CO', 'Sistema: PRD001', '',
              'Período: 01/03/2024 a 31/03/2024', 'Usuário: ANALISTA01', '',
              'Centro de Custo', 'CC001', 'CC001', 'CC001', '', 'CC002', 'CC002', 'CC002', '',
              'TOTAL POR CENTRO:', '', 'TOTAL GERAL:', ''],
        'B': ['', 'Empresa: BRASIL FOODS LTDA', 'CNPJ: 12.345.678/0001-90', '',
              'Data de Execução: 01/04/2024 09:30:15', '', '',
              'Descrição', 'VENDAS NACIONAIS', 'VENDAS NACIONAIS', 'VENDAS NACIONAIS', '',
              'VENDAS INTERNACIONAIS', 'VENDAS INTERNACIONAIS', 'VENDAS INTERNACIONAIS', '',
              '', '', '', ''],
        'C': ['', '', '', '', '', '', '',
              'Conta Contábil', '110001', '110002', '110003', '', '210001', '210002', '210003', '',
              '', '', '', ''],
        'D': ['', '', '', '', '', '', '',
              'Janeiro', 'R$ 150.000,00', 'R$ 85.230,50', 'R$ 32.100,00', '', 
              'R$ 95.000,00', 'R$ 67.500,25', 'R$ 28.900,00', '',
              'R$ 458.730,75', '', 'R$ 458.730,75', ''],
        'E': ['', '', '', '', '', '', '',
              'Fevereiro', 'R$ 165.500,00', 'R$ 92.100,75', 'R$ 28.650,00', '',
              'R$ 105.200,00', 'R$ 71.300,50', 'R$ 31.200,00', '',
              'R$ 493.950,25', '', 'R$ 493.950,25', ''],
        'F': ['', '', '', '', '', '', '',
              'Março', 'R$ 178.900,00', 'R$ 98.500,25', 'R$ 41.200,00', '',
              'R$ 112.000,00', 'R$ 79.800,75', 'R$ 35.100,00', '',
              'R$ 545.500,00', '', 'R$ 545.500,00', '']
    }
    
    # Save to Excel with merged cells simulation
    df_sap = pd.DataFrame(sap_data)
    sap_file = Path(__file__).parent / 'sap_export_sample.xlsx'
    df_sap.to_excel(sap_file, index=False, header=False)
    
    print(f"📄 Arquivo SAP criado: {sap_file}")
    
    try:
        # Extract using multiple strategies
        extractor = FlexibleExtractor(fuzzy_threshold=0.7)
        
        # Strategy 1: Extract by Centro de Custo
        print("\n🎯 Estratégia 1: Buscar por 'Centro de Custo'...")
        
        try:
            data = extractor.extract(
                file_path=str(sap_file),
                anchor='Centro de Custo',
                range_spec={
                    'cols_after': 5,
                    'rows_take': 'until_keyword'  # Stop at summary keywords
                }
            )
            
            print(f"✅ Extração bem-sucedida: {data.shape}")
            print("📊 Primeiras linhas:")
            print(data.head(8))
            
            # Clean the data
            cleaner = IntelligentCleaner(profile='brazilian')
            clean_data = cleaner.auto_clean(data, custom_rules={
                'remove_summary_keywords': ['TOTAL', 'SOMA', 'SUBTOTAL', 'CONSOLIDADO']
            })
            
            print(f"\n🧹 Dados limpos: {clean_data.shape}")
            print("📊 Dados após limpeza:")
            print(clean_data.head())
            
        except Exception as e:
            print(f"❌ Erro na extração: {e}")
    
    finally:
        if sap_file.exists():
            sap_file.unlink()


def scenario_2_totvs_financial_report():
    """
    Scenario 2: TOTVS Financial Report
    
    Characteristics:
    - Multiple tables in one sheet
    - Different anchor points
    - Hierarchical data structure
    - Brazilian currency formatting
    """
    
    print("\n" + "="*70)
    print("💰 CENÁRIO 2: Relatório Financeiro TOTVS")
    print("="*70)
    
    # Create TOTVS-style financial report
    totvs_data = {}
    
    # Generate realistic financial data
    rows = 25
    for col_idx, col_name in enumerate(['A', 'B', 'C', 'D', 'E', 'F']):
        totvs_data[col_name] = [''] * rows
    
    # Header section
    totvs_data['A'][0:6] = ['', 'TOTVS PROTHEUS - RELATÓRIO FINANCEIRO', 
                           'Empresa: 01 - MATRIZ PRINCIPAL', '',
                           'DRE - Demonstração do Resultado do Exercício', '']
    
    # Revenue section
    totvs_data['A'][6:12] = ['RECEITA OPERACIONAL BRUTA', 'Vendas Nacionais', 'Vendas Exportação', 
                            'Serviços Prestados', 'Outras Receitas', '']
    totvs_data['B'][6:12] = ['', 'R$ 2.850.000,00', 'R$ 450.000,00', 
                            'R$ 125.000,00', 'R$ 75.000,00', '']
    totvs_data['C'][6:12] = ['Mar/2024', 'R$ 2.650.000,00', 'R$ 420.000,00',
                            'R$ 110.000,00', 'R$ 65.000,00', '']
    
    # Costs section  
    totvs_data['A'][12:18] = ['CUSTOS E DESPESAS', 'Custo dos Produtos Vendidos', 'Despesas Administrativas',
                             'Despesas Comerciais', 'Despesas Financeiras', '']
    totvs_data['B'][12:18] = ['', '(R$ 1.200.000,00)', '(R$ 350.000,00)',
                             '(R$ 280.000,00)', '(R$ 95.000,00)', '']
    totvs_data['C'][12:18] = ['', '(R$ 1.150.000,00)', '(R$ 325.000,00)',
                             '(R$ 260.000,00)', '(R$ 88.000,00)', '']
    
    # Result section
    totvs_data['A'][18:24] = ['RESULTADO', 'Lucro Bruto', 'Lucro Operacional',
                             'Lucro Líquido', 'EBITDA', '']
    totvs_data['B'][18:24] = ['', 'R$ 1.650.000,00', 'R$ 1.075.000,00',
                             'R$ 980.000,00', 'R$ 1.285.000,00', '']
    totvs_data['C'][18:24] = ['', 'R$ 1.500.000,00', 'R$ 985.000,00',
                             'R$ 897.000,00', 'R$ 1.195.000,00', '']
    
    df_totvs = pd.DataFrame(totvs_data)
    totvs_file = Path(__file__).parent / 'totvs_financial_sample.xlsx'
    df_totvs.to_excel(totvs_file, index=False, header=False)
    
    print(f"📄 Arquivo TOTVS criado: {totvs_file}")
    
    try:
        extractor = FlexibleExtractor()
        
        # Extract multiple sections
        sections = [
            {'name': 'receitas', 'anchor': 'RECEITA OPERACIONAL'},
            {'name': 'custos', 'anchor': 'CUSTOS E DESPESAS'},
            {'name': 'resultado', 'anchor': 'RESULTADO'}
        ]
        
        results = {}
        
        for section in sections:
            try:
                print(f"\n🎯 Extraindo seção: {section['name']}")
                
                data = extractor.extract(
                    file_path=str(totvs_file),
                    anchor=section['anchor'],
                    range_spec={
                        'cols_after': 3,
                        'rows_skip_after': 1,
                        'rows_take': 5
                    }
                )
                
                # Clean each section
                cleaner = IntelligentCleaner(profile='brazilian')
                clean_data = cleaner.auto_clean(data)
                
                results[section['name']] = clean_data
                
                print(f"✅ Seção '{section['name']}' extraída: {clean_data.shape}")
                print(clean_data.head(3))
                
            except Exception as e:
                print(f"❌ Erro extraindo '{section['name']}': {e}")
        
        # Combine all sections if needed
        if results:
            print(f"\n📊 Total de seções extraídas: {len(results)}")
            
            # Save each section to separate sheets
            output_file = Path(__file__).parent / 'totvs_extracted_sections.xlsx'
            with pd.ExcelWriter(output_file) as writer:
                for name, data in results.items():
                    data.to_excel(writer, sheet_name=name, index=False)
            
            print(f"💾 Seções salvas em: {output_file}")
    
    finally:
        if totvs_file.exists():
            totvs_file.unlink()


def scenario_3_inventory_consolidation():
    """
    Scenario 3: Multi-Store Inventory Consolidation
    
    Characteristics:
    - Multiple files from different stores
    - Slightly different formats
    - Need for consolidation
    - Store identification
    """
    
    print("\n" + "="*70)
    print("🏪 CENÁRIO 3: Consolidação de Estoques Multi-Lojas")
    print("="*70)
    
    stores = ['LOJA_CENTRO', 'LOJA_NORTE', 'LOJA_SUL']
    all_data = []
    files_created = []
    
    # Create files for different stores
    for store_idx, store_name in enumerate(stores):
        print(f"📋 Criando relatório para {store_name}...")
        
        # Generate different product lists for each store
        products = [
            ['P001', 'Notebook Dell', '15', '2.500,00'],
            ['P002', 'Mouse Logitech', '25', '89,90'],
            ['P003', 'Teclado Mecânico', '12', '245,50'],
            ['P004', 'Monitor Samsung', '8', '1.200,00'],
            ['P005', 'Webcam Full HD', '20', '150,00']
        ]
        
        # Simulate different layouts per store
        if store_idx == 0:  # Centro - standard format
            data = {
                'A': ['', f'INVENTÁRIO - {store_name}', 'Data: 31/03/2024', '',
                      'Código', 'P001', 'P002', 'P003', 'P004', 'P005'],
                'B': ['', 'Rua das Flores, 123', '', '',
                      'Produto', 'Notebook Dell', 'Mouse Logitech', 'Teclado Mecânico', 
                      'Monitor Samsung', 'Webcam Full HD'],
                'C': ['', '', '', '',
                      'Estoque', '15', '25', '12', '8', '20'],
                'D': ['', '', '', '',
                      'Preço Unit.', 'R$ 2.500,00', 'R$ 89,90', 'R$ 245,50', 
                      'R$ 1.200,00', 'R$ 150,00']
            }
        
        elif store_idx == 1:  # Norte - slightly different
            data = {
                'A': ['', '', f'CONTROLE DE ESTOQUE - {store_name}', '',
                      'Cód', 'P001', 'P002', 'P003'],  # Fewer products
                'B': ['', '', 'Av. Paulista, 500', '',
                      'Descrição', 'Notebook Dell', 'Mouse Logitech', 'Teclado Mecânico'],
                'C': ['', '', '', '',
                      'Qtd', '10', '30', '8'],  # Different quantities
                'D': ['', '', '', '',
                      'Valor', '2.500,00', '89,90', '245,50']  # No R$ symbol
            }
        
        else:  # Sul - different anchor
            data = {
                'A': ['', f'REL. ESTOQUE {store_name}', '', 'Emissão: 31/03/24',
                      'Item', 'P001', 'P002', 'P003', 'P004'],
                'B': ['', 'Shopping Sul, Loja 45', '', '',
                      'Nome', 'Notebook Dell', 'Mouse Logitech', 'Teclado Mecânico', 'Monitor Samsung'],
                'C': ['', '', '', '',
                      'Quantidade', '18', '22', '15', '5'],
                'D': ['', '', '', '',
                      'Preço', 'R$ 2.500,00', 'R$ 89,90', 'R$ 245,50', 'R$ 1.200,00']
            }
        
        df = pd.DataFrame(data)
        file_path = Path(__file__).parent / f'{store_name.lower()}_inventory.xlsx'
        df.to_excel(file_path, index=False, header=False)
        files_created.append(file_path)
        
        print(f"   ✅ Arquivo criado: {file_path}")
    
    # Now consolidate all files
    print(f"\n🔄 Consolidando {len(files_created)} arquivos...")
    
    try:
        consolidated_data = []
        extractor = FlexibleExtractor(fuzzy_threshold=0.6)  # More flexible
        cleaner = IntelligentCleaner(profile='brazilian')
        
        for file_path in files_created:
            store_name = file_path.stem.replace('_inventory', '').upper()
            
            try:
                print(f"   🎯 Processando {store_name}...")
                
                # Try different possible anchors
                possible_anchors = ['Código', 'Cód', 'Item']
                extracted_data = None
                
                for anchor in possible_anchors:
                    try:
                        extracted_data = extractor.extract(
                            file_path=str(file_path),
                            anchor=anchor,
                            range_spec={
                                'cols_after': 3,
                                'rows_take': 'until_blank'
                            }
                        )
                        print(f"      ✅ Sucesso com âncora '{anchor}'")
                        break
                    except:
                        continue
                
                if extracted_data is not None:
                    # Clean the data
                    clean_data = cleaner.auto_clean(extracted_data)
                    
                    # Add store identification
                    clean_data['loja'] = store_name
                    clean_data['data_processamento'] = datetime.now().strftime('%Y-%m-%d')
                    
                    consolidated_data.append(clean_data)
                    print(f"      ✅ {len(clean_data)} produtos processados")
                else:
                    print(f"      ❌ Não foi possível extrair dados")
            
            except Exception as e:
                print(f"      ❌ Erro processando {store_name}: {e}")
                continue
        
        # Combine all data
        if consolidated_data:
            final_consolidated = pd.concat(consolidated_data, ignore_index=True)
            
            print(f"\n📊 Consolidação concluída:")
            print(f"   Total de registros: {len(final_consolidated)}")
            print(f"   Colunas: {list(final_consolidated.columns)}")
            print(f"   Lojas processadas: {final_consolidated['loja'].nunique()}")
            
            # Save consolidated data
            output_file = Path(__file__).parent / 'consolidated_inventory.xlsx'
            final_consolidated.to_excel(output_file, index=False)
            
            print(f"\n💾 Dados consolidados salvos em: {output_file}")
            print("\n📈 Primeiras linhas do resultado:")
            print(final_consolidated.head())
            
            return final_consolidated
        
        else:
            print("❌ Nenhum dado foi consolidado")
            return None
    
    finally:
        # Clean up created files
        for file_path in files_created:
            if file_path.exists():
                file_path.unlink()


def scenario_4_complex_pivot_data():
    """
    Scenario 4: Complex Pivot Data with Date Columns
    
    Characteristics:
    - Wide format with dates as columns
    - Need to unpivot to long format
    - Multiple measure columns
    - Hierarchical row headers
    """
    
    print("\n" + "="*70)
    print("📊 CENÁRIO 4: Dados Pivot Complexos com Colunas de Data")
    print("="*70)
    
    # Create complex pivot-style data
    pivot_data = {
        'A': ['', 'VENDAS POR REGIÃO E PERÍODO', 'Período: Q1 2024', '',
              'Região', 'NORTE', 'NORTE', 'SUL', 'SUL', 'CENTRO-OESTE', 'CENTRO-OESTE'],
        'B': ['', '', '', '',
              'Produto', 'Eletrônicos', 'Eletrodomésticos', 'Eletrônicos', 'Eletrodomésticos',
              'Eletrônicos', 'Eletrodomésticos'],
        'C': ['', '', '', '',
              'Jan/2024', '150.000,00', '85.000,00', '200.000,00', '120.000,00',
              '180.000,00', '95.000,00'],
        'D': ['', '', '', '',
              'Fev/2024', '165.000,00', '92.000,00', '215.000,00', '135.000,00',
              '195.000,00', '105.000,00'],
        'E': ['', '', '', '',
              'Mar/2024', '180.000,00', '98.000,00', '230.000,00', '140.000,00',
              '210.000,00', '115.000,00'],
        'F': ['', '', '', '',
              'Total Q1', '495.000,00', '275.000,00', '645.000,00', '395.000,00',
              '585.000,00', '315.000,00']
    }
    
    df_pivot = pd.DataFrame(pivot_data)
    pivot_file = Path(__file__).parent / 'complex_pivot_sample.xlsx'
    df_pivot.to_excel(pivot_file, index=False, header=False)
    
    print(f"📄 Arquivo pivot criado: {pivot_file}")
    
    try:
        # Extract the pivot data
        extractor = FlexibleExtractor()
        
        print("🎯 Extraindo dados pivot...")
        
        pivot_data = extractor.extract(
            file_path=str(pivot_file),
            anchor='Região',
            range_spec={
                'cols_after': 5,
                'rows_take': 'until_blank'
            }
        )
        
        print(f"✅ Dados extraídos: {pivot_data.shape}")
        print("📊 Dados originais (formato wide):")
        print(pivot_data)
        
        # Clean the data first
        cleaner = IntelligentCleaner(profile='brazilian')
        clean_pivot = cleaner.auto_clean(pivot_data)
        
        print(f"\n🧹 Dados limpos: {clean_pivot.shape}")
        print("📊 Dados após limpeza:")
        print(clean_pivot)
        
        # Transform to long format (unpivot)
        # This is a simplified transformation - in practice, you'd use SmartReshaper
        print("\n🔄 Transformando para formato long...")
        
        # Assuming columns are: Região, Produto, Jan/2024, Fev/2024, Mar/2024, Total Q1
        if len(clean_pivot.columns) >= 6:
            # Identify date columns (columns 2-4 in this case)
            date_columns = clean_pivot.columns[2:5]  # Exclude total column
            id_columns = clean_pivot.columns[0:2]    # Região, Produto
            
            # Melt the dataframe
            long_format = pd.melt(
                clean_pivot,
                id_vars=list(id_columns),
                value_vars=list(date_columns),
                var_name='periodo',
                value_name='valor'
            )
            
            # Clean the melted data
            long_format_clean = cleaner.auto_clean(long_format)
            
            print(f"✅ Formato long criado: {long_format_clean.shape}")
            print("📊 Dados em formato long:")
            print(long_format_clean.head(10))
            
            # Save the transformed data
            output_file = Path(__file__).parent / 'pivot_transformed_long.xlsx'
            long_format_clean.to_excel(output_file, index=False)
            
            print(f"\n💾 Dados transformados salvos em: {output_file}")
            
            return long_format_clean
        
        else:
            print("❌ Estrutura de dados não conforme esperado para transformação")
    
    finally:
        if pivot_file.exists():
            pivot_file.unlink()


def main():
    """Run all real-world scenarios"""
    
    print("🌎 ExcelWrangler - Cenários do Mundo Real")
    print("="*70)
    print("Exemplos baseados em situações reais encontradas em")
    print("empresas brasileiras usando sistemas como SAP, TOTVS, etc.")
    
    scenarios = [
        scenario_1_sap_export_report,
        scenario_2_totvs_financial_report,
        scenario_3_inventory_consolidation,
        scenario_4_complex_pivot_data
    ]
    
    results = {}
    
    for i, scenario_func in enumerate(scenarios, 1):
        try:
            print(f"\n{'='*70}")
            print(f"Executando cenário {i} de {len(scenarios)}...")
            
            result = scenario_func()
            results[scenario_func.__name__] = result
            
            print(f"✅ Cenário {i} concluído com sucesso!")
            
        except Exception as e:
            print(f"❌ Erro no cenário {i}: {e}")
            results[scenario_func.__name__] = None
    
    # Summary
    print("\n" + "="*70)
    print("📋 RESUMO DOS CENÁRIOS")
    print("="*70)
    
    successful = sum(1 for result in results.values() if result is not None)
    total = len(results)
    
    print(f"✅ Cenários executados com sucesso: {successful}/{total}")
    
    for name, result in results.items():
        status = "✅ Sucesso" if result is not None else "❌ Falha"
        scenario_name = name.replace('scenario_', '').replace('_', ' ').title()
        print(f"   {scenario_name}: {status}")
    
    print(f"\n💡 Arquivos gerados salvos na pasta: {Path(__file__).parent}")
    print("📖 Consulte o README.md para mais exemplos e documentação")


if __name__ == "__main__":
    main()