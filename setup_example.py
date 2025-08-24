#!/usr/bin/env python3
"""
YouTube Content Analyzer - Setup Example
Creates a sample configuration file for first-time users
"""

import json
import shutil
from pathlib import Path

def create_sample_config():
    """Create sample configuration file"""
    config_template = Path("config/config_template.json")
    config_file = Path("config.json")
    
    if config_file.exists():
        print("⚠️  config.json already exists. Backup created as config.json.backup")
        shutil.copy(config_file, "config.json.backup")
    
    # Copy template to main directory
    shutil.copy(config_template, config_file)
    
    print("✅ Configuration file created: config.json")
    print("\n📝 Next steps:")
    print("1. Edit config.json and add your OpenAI API key")
    print("2. Customize focus_topics for your research area")
    print("3. Run: python main.py 'https://youtube.com/watch?v=VIDEO_ID'")
    
    print("\n🎯 Example usage:")
    print("  # Extract transcript only (no AI analysis)")
    print("  python main.py 'URL' --transcript-only")
    print("\n  # Full analysis with AI")
    print("  python main.py 'URL'")
    print("\n  # Process multiple videos")
    print("  python main.py 'URL1' 'URL2' 'URL3'")

if __name__ == "__main__":
    create_sample_config()