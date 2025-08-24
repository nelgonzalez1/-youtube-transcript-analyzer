"""
Internationalization utilities for YouTube Research Automation Tool
"""

import json
import os
from typing import Dict, Any
from pathlib import Path


class I18n:
    """Handles internationalization and localization"""
    
    def __init__(self, language: str = 'en', locales_path: str = None):
        """
        Initialize i18n with specified language
        
        Args:
            language: Language code (e.g., 'en', 'es')
            locales_path: Path to locales directory
        """
        self.language = language
        self.locales_path = locales_path or self._get_default_locales_path()
        self.translations = self._load_translations()
    
    def _get_default_locales_path(self) -> str:
        """Get default path to locales directory"""
        current_dir = Path(__file__).parent.parent.parent
        return str(current_dir / 'locales')
    
    def _load_translations(self) -> Dict[str, Any]:
        """Load translations for the specified language"""
        try:
            locale_file = os.path.join(self.locales_path, f'{self.language}.json')
            with open(locale_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            # Fallback to English if specified language not found
            try:
                locale_file = os.path.join(self.locales_path, 'en.json')
                with open(locale_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except FileNotFoundError:
                # Return empty dict if no translations available
                return {}
    
    def t(self, key: str, **kwargs) -> str:
        """
        Translate a key with optional formatting parameters
        
        Args:
            key: Translation key in dot notation (e.g., 'processing.batch_start')
            **kwargs: Format parameters for string interpolation
            
        Returns:
            Translated and formatted string
        """
        keys = key.split('.')
        value = self.translations
        
        # Navigate through nested dictionary
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                # Return key if translation not found
                return key
        
        # Apply formatting if parameters provided
        if kwargs and isinstance(value, str):
            try:
                return value.format(**kwargs)
            except KeyError:
                return value
        
        return value if isinstance(value, str) else key
    
    def get_language(self) -> str:
        """Get current language code"""
        return self.language
    
    def set_language(self, language: str):
        """
        Change language and reload translations
        
        Args:
            language: New language code
        """
        self.language = language
        self.translations = self._load_translations()
    
    def get_available_languages(self) -> list:
        """Get list of available language codes"""
        try:
            files = os.listdir(self.locales_path)
            return [f.replace('.json', '') for f in files if f.endswith('.json')]
        except OSError:
            return ['en']