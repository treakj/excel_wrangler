"""
Configuration manager for loading and managing ExcelWrangler settings.
"""

import os
import yaml
from pathlib import Path
from typing import Optional, Dict, Any
from .settings import ExcelWranglerConfig


class ConfigManager:
    """Manages configuration loading and caching."""
    
    _instance: Optional['ConfigManager'] = None
    _config: Optional[ExcelWranglerConfig] = None
    
    def __new__(cls) -> 'ConfigManager':
        """Singleton pattern implementation."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize the config manager."""
        if not hasattr(self, '_initialized'):
            self._initialized = True
            self._config_paths = [
                Path.cwd() / "excelwrangler.yaml",
                Path.cwd() / "excelwrangler.yml", 
                Path.home() / ".excelwrangler" / "config.yaml",
                Path.home() / ".excelwrangler" / "config.yml",
            ]
    
    def load_config(self, config_path: Optional[str] = None) -> ExcelWranglerConfig:
        """
        Load configuration from file or use defaults.
        
        Args:
            config_path: Optional path to configuration file
            
        Returns:
            ExcelWranglerConfig instance
        """
        if self._config is not None:
            return self._config
        
        config_data = {}
        
        if config_path:
            # Load from specified path
            config_data = self._load_yaml_file(Path(config_path))
        else:
            # Try default paths
            for path in self._config_paths:
                if path.exists():
                    config_data = self._load_yaml_file(path)
                    break
        
        # Create config with loaded data or defaults
        self._config = ExcelWranglerConfig(**config_data)
        return self._config
    
    def _load_yaml_file(self, path: Path) -> Dict[str, Any]:
        """Load YAML configuration file."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            raise ValueError(f"Failed to load configuration from {path}: {e}")
    
    def save_config(self, config: ExcelWranglerConfig, path: Optional[str] = None) -> None:
        """
        Save configuration to file.
        
        Args:
            config: Configuration to save
            path: Optional path to save to (defaults to first default path)
        """
        if path:
            save_path = Path(path)
        else:
            save_path = self._config_paths[0]
        
        # Ensure directory exists
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert to dict and save
        config_dict = config.dict()
        
        try:
            with open(save_path, 'w', encoding='utf-8') as f:
                yaml.dump(config_dict, f, default_flow_style=False, allow_unicode=True)
        except Exception as e:
            raise ValueError(f"Failed to save configuration to {save_path}: {e}")
    
    def get_config(self) -> ExcelWranglerConfig:
        """Get current configuration, loading if necessary."""
        if self._config is None:
            return self.load_config()
        return self._config
    
    def reload_config(self, config_path: Optional[str] = None) -> ExcelWranglerConfig:
        """Reload configuration from file."""
        self._config = None
        return self.load_config(config_path)
    
    def create_default_config_file(self, path: Optional[str] = None) -> Path:
        """
        Create a default configuration file.
        
        Args:
            path: Optional path to create config file at
            
        Returns:
            Path to created config file
        """
        if path:
            config_path = Path(path)
        else:
            config_path = self._config_paths[0]
        
        # Create default config
        default_config = ExcelWranglerConfig()
        
        # Save to file
        self.save_config(default_config, str(config_path))
        
        return config_path
    
    @classmethod
    def reset(cls):
        """Reset singleton instance (mainly for testing)."""
        cls._instance = None
        cls._config = None


# Global config manager instance
config_manager = ConfigManager()


def get_config() -> ExcelWranglerConfig:
    """Get the global configuration."""
    return config_manager.get_config()


def load_config(config_path: Optional[str] = None) -> ExcelWranglerConfig:
    """Load configuration from file."""
    return config_manager.load_config(config_path)


def reload_config(config_path: Optional[str] = None) -> ExcelWranglerConfig:
    """Reload configuration from file."""
    return config_manager.reload_config(config_path)