#!/usr/bin/env python3
"""
Script to fix all remaining "backend." import prefixes
"""

import os
import re
from pathlib import Path

def fix_imports_in_file(file_path):
    """Fix imports in a single file."""
    with open(file_path, 'r') as f:
        content = f.read()
    
    # Pattern to match "from backend." imports
    pattern = r'from backend\.([\w\.]+) import'
    replacement = r'from \1 import'
    
    # Replace all occurrences
    new_content = re.sub(pattern, replacement, content)
    
    # Also fix "import backend."
    pattern2 = r'import backend\.([\w\.]+)'
    replacement2 = r'import \1'
    new_content = re.sub(pattern2, replacement2, new_content)
    
    if new_content != content:
        with open(file_path, 'w') as f:
            f.write(new_content)
        return True
    return False

def main():
    backend_dir = Path('/Users/williamvasquez/Documents/HODOS Marketing/backend')
    
    # Skip these files/directories
    skip_patterns = [
        'migrate_remaining_crewai.py',
        '__pycache__',
        '.git',
        'venv',
        'fix_all_imports.py'
    ]
    
    fixed_files = []
    
    for py_file in backend_dir.rglob('*.py'):
        # Skip if matches skip pattern
        if any(pattern in str(py_file) for pattern in skip_patterns):
            continue
            
        if fix_imports_in_file(py_file):
            fixed_files.append(py_file)
            print(f"Fixed: {py_file.relative_to(backend_dir)}")
    
    print(f"\nTotal files fixed: {len(fixed_files)}")
    return len(fixed_files)

if __name__ == "__main__":
    main()