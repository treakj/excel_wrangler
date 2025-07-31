# 🚀 ExcelWrangler - Guia de Início Rápido

Este guia te ajudará a começar a usar o ExcelWrangler em menos de 5 minutos!

## 📦 Instalação

```bash
# Clone o repositório
git clone https://github.com/alexandrekenji/excelwrangler
cd excelwrangler

# Instale as dependências
pip install pandas numpy openpyxl pytest

# Instale em modo desenvolvimento
pip install -e .
```

## ⚡ Primeiro Uso

### 1. Importar os Componentes

```python
from excelwrangler import SmartTableFinder, FlexibleExtractor, IntelligentCleaner
```

### 2. Exemplo Básico - 3 Linhas de Código

```python
# Extrair dados usando âncora
extractor = FlexibleExtractor()
dados = extractor.extract(
    file_path='seu_relatorio.xlsx',
    anchor='Código',
    range_spec={'cols_after': 4, 'rows_take': 'until_blank'}
)

# Limpar dados com perfil brasileiro
cleaner = IntelligentCleaner(profile='brazilian')
dados_limpos = cleaner.auto_clean(dados)

# Pronto! Seus dados estão limpos
print(dados_limpos.head())
```

## 🎯 Casos de Uso Mais Comuns

### Caso 1: Relatório de Vendas Simples

```python
from excelwrangler import FlexibleExtractor, IntelligentCleaner

# 1. Extrair dados
extractor = FlexibleExtractor()
vendas = extractor.extract(
    file_path='vendas_marco.xlsx',
    anchor='Produto',  # Procura pela palavra "Produto"
    range_spec={
        'cols_after': 3,   # Incluir 3 colunas à direita
        'rows_take': 10    # Pegar 10 linhas
    }
)

# 2. Limpar automaticamente
cleaner = IntelligentCleaner()
vendas_limpas = cleaner.auto_clean(vendas)

# 3. Salvar resultado
vendas_limpas.to_excel('vendas_limpas.xlsx', index=False)
```

### Caso 2: Encontrar Tabelas Automaticamente

```python
from excelwrangler import SmartTableFinder

# Encontrar todas as tabelas no arquivo
finder = SmartTableFinder()
tabelas = finder.find_all_tables('relatorio_complexo.xlsx')

# Ver as tabelas encontradas
for i, tabela in enumerate(tabelas):
    print(f"Tabela {i+1}: {tabela.start_cell} até {tabela.end_cell}")
    print(f"Confiança: {tabela.confidence_score:.1%}")
```

### Caso 3: Múltiplos Arquivos

```python
import os
from excelwrangler import FlexibleExtractor, IntelligentCleaner

# Processar todos os arquivos de uma pasta
extractor = FlexibleExtractor()
cleaner = IntelligentCleaner(profile='brazilian')
todos_dados = []

for arquivo in os.listdir('./relatorios/'):
    if arquivo.endswith('.xlsx'):
        dados = extractor.extract(f'./relatorios/{arquivo}', anchor='Código')
        dados_limpos = cleaner.auto_clean(dados)
        dados_limpos['arquivo'] = arquivo
        todos_dados.append(dados_limpos)

# Consolidar tudo
import pandas as pd
consolidado = pd.concat(todos_dados, ignore_index=True)
consolidado.to_excel('consolidado.xlsx', index=False)
```

## 🔧 Configurações Mais Usadas

### Configurar Extração Flexível

```python
from excelwrangler import FlexibleExtractor

extractor = FlexibleExtractor(fuzzy_threshold=0.7)  # Busca mais flexível

# Configuração da extração
range_spec = {
    'cols_before': 1,           # Incluir 1 coluna antes da âncora
    'cols_after': 5,            # Incluir 5 colunas depois da âncora
    'rows_skip_after': 1,       # Pular 1 linha após encontrar a âncora
    'rows_take': 'until_blank'  # Parar quando encontrar linha vazia
}

dados = extractor.extract('arquivo.xlsx', anchor='Código', range_spec=range_spec)
```

### Personalizar Limpeza Brasileira

```python
from excelwrangler import IntelligentCleaner

cleaner = IntelligentCleaner(profile='brazilian')

# Regras customizadas
regras_custom = {
    'remove_summary_keywords': ['TOTAL', 'SUBTOTAL', 'SOMA', 'CONSOLIDADO'],
    'decimal_separator': ',',
    'thousands_separator': '.',
    'currency_symbols': ['R$', 'BRL']
}

dados_limpos = cleaner.auto_clean(dados, custom_rules=regras_custom)
```

## 🐛 Debug e Solução de Problemas

### Verificar Onde a Âncora Foi Encontrada

```python
from excelwrangler import FlexibleExtractor

extractor = FlexibleExtractor()

# Ver onde a âncora será encontrada antes de extrair
preview = extractor.preview_anchor_location(
    file_path='arquivo.xlsx',
    anchor='Código Produto'
)

if preview['found']:
    print(f"Âncora encontrada na célula: {preview['position']['excel_cell']}")
    print("Contexto:")
    print(preview['context'])
else:
    print("Âncora não encontrada!")
    # Tente com busca mais flexível
    extractor_flex = FlexibleExtractor(fuzzy_threshold=0.6)
    preview2 = extractor_flex.preview_anchor_location('arquivo.xlsx', 'Codigo')
```

### Testar Diferentes Âncoras

```python
# Lista de âncoras para tentar
ancoras_possiveis = ['Código', 'Codigo', 'COD', 'Item', 'Produto']

for ancora in ancoras_possiveis:
    try:
        dados = extractor.extract('arquivo.xlsx', anchor=ancora)
        print(f"✅ Sucesso com âncora: {ancora}")
        break
    except:
        print(f"❌ Falhou com âncora: {ancora}")
        continue
```

## 🧪 Testar a Instalação

```bash
# Executar exemplos
python examples/quickstart.py

# Executar testes
pytest tests/ -v

# Testar componente específico
python -c "from excelwrangler import SmartTableFinder; print('✅ Instalação OK!')"
```

## 📁 Estrutura de Arquivos Típica

```
seu_projeto/
├── relatorios/              # Pasta com arquivos Excel
│   ├── vendas_jan.xlsx
│   ├── vendas_fev.xlsx
│   └── vendas_mar.xlsx
├── processamento.py         # Seu script
└── resultados/              # Pasta para resultados
    ├── dados_limpos.xlsx
    └── consolidado.xlsx
```

## 🎁 Template de Script Básico

Copie este template para começar rapidamente:

```python
#!/usr/bin/env python3
"""
Script básico para processar relatórios Excel com ExcelWrangler
"""

from excelwrangler import FlexibleExtractor, IntelligentCleaner
import pandas as pd
from pathlib import Path

def processar_arquivo(arquivo_excel, ancora='Código'):
    """Processa um arquivo Excel e retorna dados limpos."""
    
    print(f"🔄 Processando: {arquivo_excel}")
    
    try:
        # 1. Extrair dados
        extractor = FlexibleExtractor(fuzzy_threshold=0.7)
        dados = extractor.extract(
            file_path=arquivo_excel,
            anchor=ancora,
            range_spec={
                'cols_after': 5,
                'rows_take': 'until_blank'
            }
        )
        
        # 2. Limpar dados
        cleaner = IntelligentCleaner(profile='brazilian')
        dados_limpos = cleaner.auto_clean(dados)
        
        print(f"✅ Sucesso: {dados_limpos.shape[0]} linhas, {dados_limpos.shape[1]} colunas")
        return dados_limpos
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        return None

def main():
    """Função principal."""
    
    # Configurações
    pasta_relatorios = Path('./relatorios')
    arquivo_saida = 'dados_processados.xlsx'
    
    # Processar todos os arquivos .xlsx da pasta
    todos_dados = []
    
    for arquivo in pasta_relatorios.glob('*.xlsx'):
        dados = processar_arquivo(str(arquivo))
        if dados is not None:
            dados['arquivo_origem'] = arquivo.name
            todos_dados.append(dados)
    
    # Consolidar e salvar
    if todos_dados:
        resultado_final = pd.concat(todos_dados, ignore_index=True)
        resultado_final.to_excel(arquivo_saida, index=False)
        print(f"\n🎉 Processamento concluído!")
        print(f"📊 Total de registros: {len(resultado_final)}")
        print(f"💾 Arquivo salvo: {arquivo_saida}")
    else:
        print("❌ Nenhum arquivo foi processado com sucesso")

if __name__ == "__main__":
    main()
```

## 🆘 Precisa de Ajuda?

### Problemas Comuns

| Problema | Solução |
|----------|---------|
| "Anchor not found" | Use `fuzzy_threshold=0.6` ou tente outras âncoras |
| Dados estranhos após limpeza | Ajuste `custom_rules` no `IntelligentCleaner` |
| Arquivo muito grande | Use pandas `chunksize` para processar em partes |
| Múltiplas tabelas na mesma planilha | Use `extract_multiple_tables()` |

### Onde Encontrar Mais Informações

- 📖 **Documentação completa**: [README.md](README.md)
- 🧪 **Exemplos avançados**: [examples/real_world_scenarios.py](examples/real_world_scenarios.py)
- 🔧 **Testes**: [tests/test_excelwrangler.py](tests/test_excelwrangler.py)
- 🐛 **Issues**: [GitHub Issues](https://github.com/alexandrekenji/excelwrangler/issues)

## 🎯 Próximos Passos

1. ✅ Teste o exemplo básico com seus dados
2. 📖 Leia o README.md completo
3. 🧪 Execute `python examples/quickstart.py`
4. 🔧 Adapte o template para suas necessidades
5. 🚀 Comece a automatizar seus relatórios!

---

**Parabéns! Você está pronto para dominar seus dados Excel! 🐍📊**