# ExcelWrangler 🐍📊

> **Transforme qualquer relatório Excel bagunçado em dados limpos com 5 linhas de código Python**

ExcelWrangler é uma biblioteca Python especializada em automatizar a extração de dados de relatórios Excel mal-formatados, comum em empresas brasileiras e latino-americanas que utilizam sistemas legados (SAP, TOTVS, etc.).

## 🚀 Instalação

```bash
# Instalar via pip (quando publicado)
pip install excelwrangler

# Ou instalar em modo desenvolvimento
git clone https://github.com/alexandrekenji/excelwrangler
cd excelwrangler
pip install -e .
```

## ⚡ Uso Rápido

```python
from excelwrangler import SmartTableFinder, FlexibleExtractor, IntelligentCleaner

# 1. Encontrar tabelas automaticamente
finder = SmartTableFinder()
tables = finder.find_all_tables('relatorio_vendas.xlsx')
print(f"Encontradas {len(tables)} tabelas")

# 2. Extrair dados usando âncora
extractor = FlexibleExtractor()
data = extractor.extract(
    file_path='relatorio_vendas.xlsx',
    anchor='Código Produto',
    range_spec={
        'cols_after': 4,
        'rows_take': 'until_blank'
    }
)

# 3. Limpar dados com perfil brasileiro
cleaner = IntelligentCleaner(profile='brazilian')
clean_data = cleaner.auto_clean(data)

print(clean_data.head())
```

## 🎯 Principais Recursos

### 🔍 SmartTableFinder
Encontra tabelas automaticamente usando heurísticas inteligentes:
- ✅ Detecta densidade de dados e padrões de cabeçalho
- ✅ Calcula score de confiança para cada tabela
- ✅ Identifica formatos brasileiros (datas dd/mm/yyyy, números 1.234,56)
- ✅ Remove sobreposições e prioriza melhores candidatos

### 🎣 FlexibleExtractor
Extrai dados usando posicionamento flexível baseado em âncoras:
- ✅ Busca fuzzy para âncoras (tolera pequenas diferenças)
- ✅ Múltiplas estratégias de parada (`until_blank`, `until_keyword`)
- ✅ Suporte a múltiplas âncoras para tabelas complexas
- ✅ Preview de localização para debugging

### 🧹 IntelligentCleaner
Limpa dados com consciência regional brasileira:
- ✅ Converte formatos brasileiros automaticamente
- ✅ Remove linhas de total/subtotal
- ✅ Trata células mescladas
- ✅ Normaliza nomes de colunas (remove acentos)

## 📋 Exemplos Detalhados

### Exemplo 1: Relatório de Vendas Básico

```python
from excelwrangler import FlexibleExtractor, IntelligentCleaner

# Extrair dados de vendas
extractor = FlexibleExtractor()
vendas = extractor.extract(
    file_path='vendas_janeiro.xlsx',
    sheet='Relatório',
    anchor='Código',
    range_spec={
        'cols_before': 0,    # Incluir coluna da âncora
        'cols_after': 5,     # Incluir 5 colunas à direita
        'rows_skip_after': 0, # Não pular linhas após âncora
        'rows_take': 'until_blank'  # Parar em linha vazia
    }
)

# Limpar dados
cleaner = IntelligentCleaner()
vendas_limpas = cleaner.auto_clean(vendas)

print(vendas_limpas.dtypes)
print(vendas_limpas.head())
```

### Exemplo 2: Múltiplas Tabelas no Mesmo Arquivo

```python
from excelwrangler import FlexibleExtractor

extractor = FlexibleExtractor()

# Configurar múltiplas extrações
configs = [
    {
        'name': 'vendas',
        'anchor': 'Código Produto',
        'range_spec': {'cols_after': 4, 'rows_take': 10}
    },
    {
        'name': 'clientes', 
        'anchor': 'CNPJ',
        'range_spec': {'cols_after': 3, 'rows_take': 'until_blank'}
    }
]

# Extrair todas as tabelas
resultados = extractor.extract_multiple_tables(
    file_path='relatorio_completo.xlsx',
    table_configs=configs
)

vendas_df = resultados['vendas']
clientes_df = resultados['clientes']
```

### Exemplo 3: Detecção Automática + Limpeza

```python
from excelwrangler import SmartTableFinder, FlexibleExtractor, IntelligentCleaner

# Pipeline completo
def processar_relatorio(arquivo):
    # 1. Encontrar tabelas
    finder = SmartTableFinder(min_rows=5, min_cols=3)
    tabelas = finder.find_all_tables(arquivo)
    
    if not tabelas:
        print("Nenhuma tabela encontrada!")
        return None
    
    # 2. Usar a tabela com maior confiança
    melhor_tabela = tabelas[0]
    print(f"Tabela encontrada: {melhor_tabela.start_cell} a {melhor_tabela.end_cell}")
    print(f"Confiança: {melhor_tabela.confidence_score:.2%}")
    
    # 3. Extrair usando coordenadas da tabela
    extractor = FlexibleExtractor()
    # Aqui você usaria as coordenadas da tabela encontrada
    # Por simplicidade, usando uma âncora conhecida
    dados = extractor.extract(arquivo, anchor="Código")
    
    # 4. Limpar dados
    cleaner = IntelligentCleaner(profile='brazilian')
    dados_limpos = cleaner.auto_clean(dados)
    
    return dados_limpos

# Usar a função
df_final = processar_relatorio('relatorio_mensal.xlsx')
```

### Exemplo 4: Formatação Brasileira Específica

```python
from excelwrangler.profiles.brazilian import BrazilianProfile
from excelwrangler import IntelligentCleaner
import pandas as pd

# Dados com formatação brasileira
dados_brutos = pd.DataFrame({
    'Valores': ['R$ 1.234,56', '2.500,00', '(123,45)'],
    'Datas': ['15/03/2024', '01/04/2024', '31-12-2023'],
    'Descrições': ['Código do Produto', 'Situação Atual', 'Observações Gerais']
})

# Limpar com regras brasileiras
cleaner = IntelligentCleaner(profile='brazilian')

# Regras customizadas
regras_customizadas = {
    'remove_summary_keywords': ['TOTAL', 'SOMA', 'SUBTOTAL', 'CONSOLIDADO'],
    'decimal_separator': ',',
    'thousands_separator': '.',
    'currency_symbols': ['R$', 'BRL', 'REAIS']
}

dados_limpos = cleaner.auto_clean(dados_brutos, custom_rules=regras_customizadas)
print(dados_limpos)
```

### Exemplo 5: Debug e Inspeção

```python
from excelwrangler import FlexibleExtractor

extractor = FlexibleExtractor()

# Verificar onde a âncora será encontrada
preview = extractor.preview_anchor_location(
    file_path='relatorio.xlsx',
    anchor='Código Produto'
)

if preview['found']:
    print(f"Âncora encontrada em: {preview['position']['excel_cell']}")
    print("Contexto ao redor:")
    print(preview['context'])
else:
    print(f"Âncora não encontrada: {preview['message']}")

# Testar com busca fuzzy
extractor_fuzzy = FlexibleExtractor(fuzzy_threshold=0.7)
preview_fuzzy = extractor_fuzzy.preview_anchor_location(
    file_path='relatorio.xlsx',
    anchor='Codigo Produto'  # Sem acento
)
```

## 🔧 Configurações Avançadas

### Personalizar Perfil Brasileiro

```python
from excelwrangler.profiles.brazilian import BrazilianProfile

# Verificar regras padrão
regras = BrazilianProfile.get_cleaning_rules()
print(regras)

# Normalizar valores manualmente
valor_br = "R$ 1.234.567,89"
valor_num = BrazilianProfile.normalize_number(valor_br)
print(valor_num)  # 1234567.89

data_br = "31/12/2024"
data_iso = BrazilianProfile.normalize_date(data_br)
print(data_iso)  # 2024-12-31
```

### Configurar SmartTableFinder

```python
from excelwrangler import SmartTableFinder

# Configuração personalizada
finder = SmartTableFinder(
    min_rows=3,           # Mínimo 3 linhas
    min_cols=2,           # Mínimo 2 colunas  
    min_density=0.6,      # 60% de células preenchidas
    header_keywords=['codigo', 'nome', 'valor', 'data']
)

# Usar hints para melhorar detecção
hints = {
    'search_areas': [{
        'start_row': 5,
        'end_row': 50,
        'start_col': 0, 
        'end_col': 10
    }]
}

tables = finder.find_all_tables('arquivo.xlsx', hints=hints)
```

## 📊 Casos de Uso Reais

### Consolidar Relatórios de Múltiplas Filiais

```python
import os
from pathlib import Path
from excelwrangler import FlexibleExtractor, IntelligentCleaner
import pandas as pd

def consolidar_relatorios_filiais(pasta_relatorios):
    todos_dados = []
    cleaner = IntelligentCleaner()
    extractor = FlexibleExtractor()
    
    for arquivo in Path(pasta_relatorios).glob("*.xlsx"):
        try:
            print(f"Processando: {arquivo.name}")
            
            # Extrair dados
            dados = extractor.extract(
                file_path=str(arquivo),
                anchor="Código",
                range_spec={'cols_after': 5, 'rows_take': 'until_blank'}
            )
            
            # Limpar dados
            dados_limpos = cleaner.auto_clean(dados)
            
            # Adicionar identificação da filial
            dados_limpos['arquivo_origem'] = arquivo.stem
            
            todos_dados.append(dados_limpos)
            
        except Exception as e:
            print(f"Erro processando {arquivo.name}: {e}")
            continue
    
    # Consolidar tudo
    if todos_dados:
        consolidado = pd.concat(todos_dados, ignore_index=True)
        consolidado.to_excel('consolidado_todas_filiais.xlsx', index=False)
        return consolidado
    
    return None

# Usar a função
df_consolidado = consolidar_relatorios_filiais('./relatorios_mensais/')
```

## 🚨 Tratamento de Erros

```python
from excelwrangler import FlexibleExtractor, IntelligentCleaner

def extrair_com_fallback(arquivo, ancoras_alternativas):
    extractor = FlexibleExtractor(fuzzy_threshold=0.7)
    
    for ancora in ancoras_alternativas:
        try:
            dados = extractor.extract(arquivo, anchor=ancora)
            print(f"Sucesso com âncora: {ancora}")
            return dados
        except ValueError as e:
            print(f"Falha com âncora '{ancora}': {e}")
            continue
    
    print("Nenhuma âncora funcionou!")
    return None

# Tentar múltiplas âncoras
ancoras = ["Código Produto", "Codigo", "COD", "Item"]
dados = extrair_com_fallback('relatorio.xlsx', ancoras)

if dados is not None:
    cleaner = IntelligentCleaner()
    dados_limpos = cleaner.auto_clean(dados)
```

## 🧪 Executar Testes

```bash
# Instalar dependências de desenvolvimento
pip install -e ".[dev]"

# Executar todos os testes
pytest tests/ -v

# Executar com cobertura
pytest tests/ --cov=excelwrangler --cov-report=html

# Executar teste específico
pytest tests/test_excelwrangler.py::TestBrazilianProfile::test_normalize_number_basic -v
```

## 📈 Performance

ExcelWrangler é otimizado para:
- **Arquivos pequenos (< 10MB)**: Processamento em < 5 segundos
- **Arquivos médios (10-100MB)**: Processamento eficiente com pandas
- **Arquivos grandes (> 100MB)**: Use processamento por chunks

```python
# Para arquivos muito grandes
import pandas as pd

def processar_arquivo_grande(arquivo):
    # Processar em chunks se necessário
    chunk_size = 1000
    
    for chunk in pd.read_excel(arquivo, chunksize=chunk_size):
        # Processar cada chunk
        yield chunk
```

## 🤝 Contribuindo

Contribuições são bem-vindas! Veja nosso [guia de contribuição](CONTRIBUTING.md).

## 📄 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 🆘 Suporte

- 📖 Documentação: [https://excelwrangler.readthedocs.io](https://excelwrangler.readthedocs.io)
- 🐛 Issues: [GitHub Issues](https://github.com/alexandrekenji/excelwrangler/issues)
- 💬 Discussões: [GitHub Discussions](https://github.com/alexandrekenji/excelwrangler/discussions)

## 🗺️ Roadmap

- [ ] v0.1.0: MVP com funcionalidades básicas ✅
- [ ] v0.2.0: Templates YAML/JSON configuráveis
- [ ] v0.3.0: Processamento em lote com paralelização
- [ ] v0.4.0: Interface CLI para não-programadores
- [ ] v1.0.0: API estável com documentação completa

---

**ExcelWrangler** - Domine seus dados Excel! 🐍📊