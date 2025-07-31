# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ExcelWrangler is a Python library designed to automate data extraction from poorly formatted Excel reports, particularly common in Brazilian and Latin American enterprises. The library serves as an intelligent abstraction layer over pandas and openpyxl to handle messy Excel files exported from legacy systems (SAP, TOTVS, etc.).

## Build System & Commands

This project uses Poetry for dependency management with pyproject.toml configuration:

```bash
# Install dependencies (when implemented)
poetry install

# Run tests (when test framework is added)
poetry run pytest

# Build package
poetry build

# Install in development mode
pip install -e .
```

Note: The project is currently in early planning phase with only pyproject.toml and PRD.md present.

## Planned Architecture

Based on the PRD.md, the project will follow this structure:

```
excelwrangler/
├── core/
│   ├── finder.py       # SmartTableFinder - automatic table detection
│   ├── extractor.py    # FlexibleExtractor - flexible data extraction 
│   ├── cleaner.py      # IntelligentCleaner - data cleaning with Brazilian formatting
│   └── reshaper.py     # SmartReshaper - data reshaping and normalization
├── profiles/
│   ├── brazilian.py    # Brazilian-specific formatting profiles
│   └── latam.py        # Latin American profiles
├── batch/
│   ├── processor.py    # RobustBatchProcessor - batch processing
│   └── parallel.py     # Parallel processing utilities
├── templates/          # Reusable YAML/JSON configuration templates
├── cli/               # Command-line interface
└── utils/
    ├── validators.py   # Data validation utilities
    └── reporters.py    # Processing report generation
```

## Key Design Principles

1. **Brazilian/LATAM Focus**: Handles specific formatting issues common in Brazilian Excel reports (decimal separators, date formats, merged cells)

2. **Template-Based Configuration**: Uses YAML/JSON templates for reusable extraction patterns across similar report types

3. **Intelligent Detection**: Automatically detects table boundaries, data types, and structure patterns rather than relying on fixed positions

4. **Batch Processing**: Built for processing multiple similar files with parallel execution and error recovery

## Core Components (Planned)

- **SmartTableFinder**: Discovers tables automatically using heuristics and confidence scoring
- **FlexibleExtractor**: Extracts data using anchor-based positioning with fuzzy matching
- **IntelligentCleaner**: Cleans data with Brazilian formatting awareness (comma decimal separator, merged cell handling)
- **SmartReshaper**: Converts wide-format data to tidy format, detecting date columns for unpivoting
- **RobustBatchProcessor**: Processes directories of files with parallel execution and detailed reporting

## Usage Examples

### Basic Usage
```python
from excelwrangler import SmartTableFinder, FlexibleExtractor, IntelligentCleaner

# Find tables automatically
finder = SmartTableFinder()
tables = finder.find_all_tables('report.xlsx')

# Extract data using anchor
extractor = FlexibleExtractor()
data = extractor.extract(
    file_path='report.xlsx',
    anchor='Código',
    range_spec={'cols_after': 4, 'rows_take': 'until_blank'}
)

# Clean with Brazilian profile
cleaner = IntelligentCleaner(profile='brazilian')
clean_data = cleaner.auto_clean(data)
```

### Testing
```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=excelwrangler

# Run examples
python examples/quickstart.py
python examples/real_world_scenarios.py
```

## Development Context

- Target Python 3.13+ (as specified in pyproject.toml)
- Uses Poetry for build system
- Focused on Windows/Linux/macOS compatibility for corporate environments
- Documentation should be bilingual (Portuguese/English)
- Performance target: 10MB files in <5 seconds, up to 500MB with streaming

## Available Documentation

- **README.md**: Comprehensive documentation with detailed examples
- **QUICKSTART.md**: 5-minute getting started guide
- **examples/quickstart.py**: Interactive examples with sample data creation
- **examples/real_world_scenarios.py**: Complex real-world scenarios (SAP, TOTVS, multi-store consolidation)
- **tests/test_excelwrangler.py**: Comprehensive test suite with 50+ test cases