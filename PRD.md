

## PRD: ExcelWrangler - Biblioteca Python para Automação de Extração de Dados de Relatórios Excel

### 1. Visão do Produto

ExcelWrangler é uma biblioteca Python de código aberto que serve como camada de abstração inteligente sobre pandas e openpyxl, especificamente projetada para automatizar a extração de dados de relatórios Excel empresariais mal-formatados comuns no contexto brasileiro e latino-americano.

### 2. Declaração do Problema

**Problema Principal**: Empresas brasileiras perdem milhares de horas mensais em trabalho manual repetitivo para extrair dados de relatórios Excel exportados de sistemas legados (SAP, TOTVS, etc.) que não foram projetados para processamento automatizado.

**Problemas Específicos**:
- Relatórios com layouts dinâmicos que quebram scripts baseados em posições fixas
- Células mescladas usadas para agrupamento visual que corrompem a estrutura tabular
- Múltiplos níveis de cabeçalhos e rodapés que precisam ser removidos
- Dados em formato "wide" com datas como colunas que precisam ser pivotados
- Falta de padronização entre diferentes departamentos/filiais

### 3. Proposta de Valor Única

"Transforme qualquer relatório Excel bagunçado em dados limpos com 5 linhas de código Python, economizando 90% do tempo de preparação de dados."

### 4. Personas e Casos de Uso

**Persona Principal: Analista de BI/Dados Brasileiro**
- *Contexto*: Maria trabalha em uma empresa de varejo com 50 lojas
- *Dor*: Recebe 50 relatórios mensais de vendas em Excel, cada um com pequenas variações
- *Necessidade*: Consolidar tudo em um único DataFrame para alimentar o Power BI
- *Valor*: Reduz processo de 2 dias para 2 horas

**Persona Secundária: Engenheiro de Dados em Startup**
- *Contexto*: João precisa criar pipelines para clientes que usam ERPs antigos
- *Dor*: Cada cliente tem formato diferente, mas padrões similares
- *Necessidade*: Biblioteca configurável que se adapte a múltiplos formatos
- *Valor*: Reutiliza 80% do código entre clientes

### 5. Requisitos Funcionais Detalhados

#### 5.1 SmartTableFinder (Novo)
```python
# Descobre automaticamente todas as tabelas em uma planilha
finder = SmartTableFinder()
tables = finder.find_all_tables('relatorio.xlsx', sheet='Vendas')
# Retorna: [(start_cell, end_cell, confidence_score), ...]
```

**Requisitos**:
- RF-5.1.1: Detectar tabelas usando heurísticas (densidade de dados, padrões de cabeçalho)
- RF-5.1.2: Calcular score de confiança para cada tabela encontrada
- RF-5.1.3: Suportar hints do usuário para melhorar detecção

#### 5.2 FlexibleExtractor (Evolution do SmartExtractor)
```python
extractor = FlexibleExtractor()
df = extractor.extract(
    file='vendas.xlsx',
    sheet='Jan2024',
    anchor='Código Produto',
    range_spec={
        'cols_before': 1,      # Nome da loja
        'cols_after': 12,      # Meses do ano
        'rows_skip_after': 1,  # Pular linha de subtítulo
        'rows_take': 'until_blank',  # Até encontrar vazio
        'stop_column': 'Código Produto'  # Coluna para verificar vazio
    }
)
```

**Requisitos**:
- RF-5.2.1: Busca fuzzy para âncora (tolerar pequenas diferenças)
- RF-5.2.2: Múltiplas estratégias de parada (blank, keyword, formula)
- RF-5.2.3: Suporte a âncoras múltiplas para tabelas complexas
- RF-5.2.4: Preservar informações de fórmulas como metadados

#### 5.3 IntelligentCleaner
```python
cleaner = IntelligentCleaner()
df_clean = cleaner.auto_clean(df, 
    profile='brazilian_financial',  # Perfil pré-configurado
    custom_rules={
        'remove_summary_keywords': ['Total', 'Subtotal', 'SOMA'],
        'date_format': 'dd/mm/yyyy',
        'decimal_separator': ',',
        'thousands_separator': '.'
    }
)
```

**Requisitos**:
- RF-5.3.1: Perfis pré-configurados para casos comuns brasileiros
- RF-5.3.2: Detecção automática de tipos de dados considerando formato brasileiro
- RF-5.3.3: Limpeza inteligente de células mescladas mantendo hierarquia
- RF-5.3.4: Normalização automática de nomes de colunas (acentos, espaços)

#### 5.4 SmartReshaper
```python
reshaper = SmartReshaper()
df_long = reshaper.auto_reshape(df_clean,
    detect_date_columns=True,  # Detecta colunas que são datas
    preserve_hierarchies=True,  # Mantém relacionamentos de células mescladas
    output_format='tidy'       # Formato "tidy data"
)
```

**Requisitos**:
- RF-5.4.1: Detecção automática de colunas que deveriam ser linhas
- RF-5.4.2: Preservação de hierarquias durante unpivot
- RF-5.4.3: Suporte a múltiplos níveis de unpivot

#### 5.5 RobustBatchProcessor
```python
processor = RobustBatchProcessor()
results = processor.process_directory(
    path='./relatorios_2024/',
    pattern='*.xlsx',
    template='vendas_config.yml',  # Configuração reutilizável
    parallel=True,  # Processamento paralelo
    on_error='log_and_continue'
)

# Relatório detalhado do processamento
print(results.summary())
# Arquivos processados: 47/50
# Erros: 3 (detalhes em results.errors)
# Tempo total: 4min 32s
# Linhas extraídas: 15,432
```

**Requisitos**:
- RF-5.5.1: Templates de configuração em YAML/JSON
- RF-5.5.2: Processamento paralelo com controle de memória
- RF-5.5.3: Logging detalhado e relatórios de processamento
- RF-5.5.4: Modo "dry-run" para validar antes de processar
- RF-5.5.5: Checkpoint e recuperação para processos longos

### 6. Requisitos Não-Funcionais

#### Performance
- Processar arquivo de 10MB em menos de 5 segundos
- Suportar arquivos até 500MB com modo streaming
- Processamento paralelo deve escalar linearmente até 4 cores

#### Confiabilidade
- Taxa de sucesso >95% para formatos comuns de relatórios brasileiros
- Recuperação graceful de erros com mensagens claras em português
- Validação automática de dados extraídos

#### Usabilidade
- Instalação simples via pip
- Documentação bilíngue (PT/EN) com exemplos reais
- Jupyter notebooks com casos de uso completos
- CLI para usuários não-programadores

#### Compatibilidade
- Python 3.8+
- Windows/Linux/macOS
- Funcionar em ambientes corporativos restritivos

### 7. Arquitetura Técnica

```
excelwrangler/
├── core/
│   ├── finder.py       # Detecção automática de tabelas
│   ├── extractor.py    # Extração flexível
│   ├── cleaner.py      # Limpeza inteligente
│   └── reshaper.py     # Remodelagem de dados
├── profiles/
│   ├── brazilian.py    # Perfis para formatos BR
│   └── latam.py        # Perfis para LATAM
├── batch/
│   ├── processor.py    # Processamento em lote
│   └── parallel.py     # Paralelização
├── templates/          # Templates pré-configurados
├── cli/               # Interface de linha de comando
└── utils/
    ├── validators.py   # Validação de dados
    └── reporters.py    # Geração de relatórios
```

### 8. Roadmap

**v0.1.0 (MVP - 2 meses)**
- FlexibleExtractor básico
- IntelligentCleaner com perfil brasileiro
- Documentação inicial

**v0.2.0 (3 meses)**
- SmartTableFinder
- Templates reutilizáveis
- CLI básico

**v0.3.0 (4 meses)**
- RobustBatchProcessor com paralelização
- Mais perfis regionais
- Integração com pandas-profiling

**v1.0.0 (6 meses)**
- API estável
- Documentação completa
- 90%+ cobertura de testes
- Casos de uso empresariais documentados

### 9. Métricas de Sucesso

**Adoção**:
- 1,000 downloads/mês em 6 meses
- 100 estrelas no GitHub em 1 ano
- 5 contribuidores ativos

**Impacto**:
- Redução de 80% no tempo de preparação de dados (medido via surveys)
- 90% de taxa de sucesso em relatórios brasileiros comuns
- 10+ empresas usando em produção

### 10. Diferenciação

**vs openpyxl/pandas direto**: 
- 90% menos código para casos comuns
- Tratamento automático de idiossincrasias brasileiras

**vs Ferramentas ETL**: 
- Gratuito e open source
- Programático e versionável
- Integração nativa com ecosystem Python

**vs Julia/R**: 
- Melhor integração com stack Python empresarial
- Documentação focada em contexto brasileiro
- Menor curva de aprendizado

### 11. Exemplo Completo de Uso

```python
from excelwrangler import ExcelWrangler

# Configuração uma única vez
ew = ExcelWrangler(profile='brazilian_enterprise')

# Processar pasta inteira de relatórios
resultados = ew.process_folder(
    './relatorios_vendas_2024/',
    output='vendas_consolidadas.parquet'
)

# Verificar qualidade dos dados
print(resultados.quality_report())

# Exportar para múltiplos formatos
resultados.to_excel('limpo.xlsx')
resultados.to_powerbi('para_dashboard.pbix')
```

Este PRD posiciona ExcelWrangler como uma solução específica e valiosa que complementa o ecossistema existente ao invés de competir com ele, focando em agregar valor real para o contexto empresarial brasileiro.