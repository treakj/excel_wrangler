"""
ExcelWrangler v2.0 - Improved Quickstart Example

This example demonstrates the new architecture with:
- High-performance fuzzy matching using RapidFuzz
- Strategy pattern for flexible data processing
- Comprehensive logging and error handling
- Flexible configuration system
- Improved performance monitoring
"""

import pandas as pd
from pathlib import Path
import logging

# Import the improved ExcelWrangler components
from excelwrangler import (
    SmartTableFinder,
    FlexibleExtractor, 
    IntelligentCleaner,
    get_config,
    get_logger,
    get_performance_monitor
)

# Configure logging to see the improvements in action
logging.basicConfig(level=logging.INFO)

def demonstrate_improved_performance():
    """Demonstrate the performance improvements."""
    print("🚀 ExcelWrangler v2.0 - Performance Improvements Demo")
    print("=" * 60)
    
    # Get performance monitor
    perf_monitor = get_performance_monitor("demo")
    
    # Load configuration (will use excelwrangler.yaml if available)
    config = get_config()
    print(f"📋 Using profile: {config.default_profile}")
    print(f"🔍 Fuzzy matching engine: {config.get_profile().extraction.fuzzy_engine}")
    print()

def demonstrate_new_architecture():
    """Demonstrate the new strategy-based architecture."""
    print("🏗️  New Architecture Demo")
    print("=" * 30)
    
    # Initialize components with different strategies
    finder = SmartTableFinder(
        profile="brazilian",
        strategy="heuristic"  # or "density_based"
    )
    
    extractor = FlexibleExtractor(
        profile="brazilian", 
        strategy="anchor_based"  # or "table_detection"
    )
    
    cleaner = IntelligentCleaner(profile="brazilian")
    
    print(f"📊 Table Finder: {finder}")
    print(f"📤 Data Extractor: {extractor}")
    print(f"🧹 Data Cleaner: {cleaner}")
    print()
    
    # Show available strategies
    print("Available strategies:")
    print(f"  Detection: {SmartTableFinder.get_available_strategies()}")
    print(f"  Extraction: {FlexibleExtractor.get_available_strategies()}")
    print(f"  Profiles: {SmartTableFinder.get_available_profiles()}")
    print()

def demonstrate_error_handling():
    """Demonstrate improved error handling."""
    print("🛡️  Error Handling Demo")
    print("=" * 25)
    
    try:
        # Try to process a non-existent file
        extractor = FlexibleExtractor()
        result = extractor.extract("non_existent_file.xlsx", anchor="Test")
        
    except Exception as e:
        print(f"✅ Caught error: {type(e).__name__}")
        print(f"📝 Error message: {e}")
        
        # Show error details if it's an ExcelWrangler error
        if hasattr(e, 'to_dict'):
            error_details = e.to_dict()
            print(f"🔍 Error code: {error_details.get('error_code')}")
            if error_details.get('suggestions'):
                print("💡 Suggestions:")
                for suggestion in error_details['suggestions']:
                    print(f"   - {suggestion}")
        print()

def demonstrate_configuration_flexibility():
    """Demonstrate the flexible configuration system."""
    print("⚙️  Configuration System Demo")
    print("=" * 35)
    
    config = get_config()
    
    # Show current configuration
    print("Current configuration:")
    print(f"  Default profile: {config.default_profile}")
    print(f"  Available profiles: {list(config.profiles.keys())}")
    print(f"  Logging level: {config.logging.level}")
    print(f"  Performance logging: {config.logging.performance_logging}")
    print()
    
    # Show profile-specific settings
    brazilian_profile = config.get_profile("brazilian")
    print("Brazilian profile settings:")
    print(f"  Fuzzy threshold: {brazilian_profile.extraction.fuzzy_threshold}")
    print(f"  Min table rows: {brazilian_profile.extraction.min_table_rows}")
    print(f"  Currency symbols: {brazilian_profile.cleaning.currency_symbols}")
    print(f"  Date format: {brazilian_profile.cleaning.date_format}")
    print()

def create_sample_data():
    """Create sample Brazilian Excel-like data for demonstration."""
    print("📊 Creating Sample Data")
    print("=" * 25)
    
    # Create sample data that mimics a Brazilian report
    sample_data = {
        'A': [None, 'EMPRESA BRASILEIRA LTDA', 'CNPJ: 12.345.678/0001-90', None,
              'RELATÓRIO DE VENDAS - MARÇO 2024', None, None,
              'Código', 'P001', 'P002', 'P003', None, 'TOTAL GERAL'],
        'B': [None, 'Rua das Flores, 123', 'São Paulo - SP', None,
              'Emitido em: 31/03/2024', None, None,
              'Produto', 'Notebook Dell', 'Mouse Logitech', 'Teclado HP', None, ''],
        'C': [None, None, None, None, None, None, None,
              'Quantidade', '5', '15', '8', None, '28'],
        'D': [None, None, None, None, None, None, None,
              'Valor Unit.', 'R$ 2.500,00', 'R$ 89,90', 'R$ 245,50', None, ''],
        'E': [None, None, None, None, None, None, None,
              'Valor Total', 'R$ 12.500,00', 'R$ 1.348,50', 'R$ 1.964,00', None, 'R$ 15.812,50']
    }
    
    df = pd.DataFrame(sample_data)
    
    # Save to Excel file
    sample_file = Path("sample_brazilian_report.xlsx")
    df.to_excel(sample_file, index=False, header=False)
    
    print(f"✅ Created sample file: {sample_file}")
    print(f"📏 Data shape: {df.shape}")
    print()
    
    return sample_file

def demonstrate_full_pipeline(sample_file: Path):
    """Demonstrate the complete improved pipeline."""
    print("🔄 Full Pipeline Demo")
    print("=" * 22)
    
    try:
        # Step 1: Find tables with improved detection
        print("1️⃣  Finding tables...")
        finder = SmartTableFinder(profile="brazilian", strategy="heuristic")
        
        with get_performance_monitor("demo").measure_time("table_detection"):
            tables = finder.find_all_tables(sample_file)
        
        print(f"   Found {len(tables)} table candidates")
        if tables:
            best_table = tables[0]
            print(f"   Best table: {best_table.shape} (confidence: {best_table.confidence_score:.3f})")
        print()
        
        # Step 2: Extract data with high-performance fuzzy matching
        print("2️⃣  Extracting data...")
        extractor = FlexibleExtractor(profile="brazilian", strategy="anchor_based")
        
        with get_performance_monitor("demo").measure_time("data_extraction"):
            extracted_df = extractor.extract(
                sample_file,
                anchor="Código",  # This will use RapidFuzz for fuzzy matching
                range_spec={
                    'cols_before': 0,
                    'cols_after': 4,
                    'rows_skip_after': 0,
                    'rows_take': 'until_blank'
                }
            )
        
        print(f"   Extracted data shape: {extracted_df.shape}")
        print()
        
        # Step 3: Clean data with strategy-based cleaning
        print("3️⃣  Cleaning data...")
        cleaner = IntelligentCleaner(profile="brazilian")
        
        with get_performance_monitor("demo").measure_time("data_cleaning"):
            cleaned_df = cleaner.auto_clean(extracted_df)
        
        print(f"   Cleaned data shape: {cleaned_df.shape}")
        
        # Show cleaning summary
        summary = cleaner.get_cleaning_summary(extracted_df, cleaned_df)
        print(f"   Rows removed: {summary['rows_removed']}")
        print(f"   Data types detected: {summary['data_types_detected']}")
        print()
        
        # Step 4: Display results
        print("4️⃣  Results:")
        print("   Cleaned data preview:")
        print(cleaned_df.head().to_string(index=False))
        print()
        
        return cleaned_df
        
    except Exception as e:
        print(f"❌ Pipeline failed: {e}")
        return None

def demonstrate_advanced_features():
    """Demonstrate advanced features of v2.0."""
    print("🎯 Advanced Features Demo")
    print("=" * 28)
    
    # Strategy switching
    print("🔄 Strategy Switching:")
    finder = SmartTableFinder(strategy="heuristic")
    print(f"   Current strategy: {finder.strategy_name}")
    
    finder.switch_strategy("density_based")
    print(f"   Switched to: {finder.strategy_name}")
    print()
    
    # Profile switching
    print("🌍 Profile Switching:")
    cleaner = IntelligentCleaner(profile="brazilian")
    print(f"   Current profile: {cleaner.profile_name}")
    
    cleaner.switch_profile("generic")
    print(f"   Switched to: {cleaner.profile_name}")
    print()
    
    # Configuration info
    print("📋 Component Information:")
    extractor = FlexibleExtractor()
    info = extractor.get_extraction_info()
    print(f"   Fuzzy engine: {info['fuzzy_engine']}")
    print(f"   Fuzzy threshold: {info['fuzzy_threshold']}")
    print()

def main():
    """Main demonstration function."""
    print("🎉 ExcelWrangler v2.0 - Complete Demonstration")
    print("=" * 50)
    print()
    
    # Demonstrate improvements
    demonstrate_improved_performance()
    demonstrate_new_architecture()
    demonstrate_error_handling()
    demonstrate_configuration_flexibility()
    
    # Create sample data and run full pipeline
    sample_file = create_sample_data()
    
    try:
        result = demonstrate_full_pipeline(sample_file)
        
        if result is not None:
            demonstrate_advanced_features()
            
            print("✅ All demonstrations completed successfully!")
            print()
            print("🚀 Key Improvements in v2.0:")
            print("   • Up to 100x faster fuzzy matching with RapidFuzz")
            print("   • Strategy pattern for flexible processing")
            print("   • Comprehensive error handling with suggestions")
            print("   • YAML-based configuration system")
            print("   • Performance monitoring and logging")
            print("   • Memory-efficient DataFrame operations")
            print("   • Extensible architecture with Factory patterns")
        
    finally:
        # Cleanup
        if sample_file.exists():
            sample_file.unlink()
            print(f"🧹 Cleaned up: {sample_file}")

if __name__ == "__main__":
    main()