#!/usr/bin/env python3
"""Script to replace all old rate limiter imports with the consolidated version.

This script:
1. Finds all files importing old rate limiter modules
2. Updates imports to use the consolidated rate limiter
3. Updates function calls and class references
4. Creates backups of modified files
"""

import os
import re
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

# Mapping of old imports to new consolidated imports
IMPORT_REPLACEMENTS = {
    # Old imports -> New imports
    "from core.consolidated_rate_limiter import": "from core.consolidated_rate_limiter import",
    "from core.consolidated_rate_limiter import": "from core.consolidated_rate_limiter import",
    "from core.consolidated_rate_limiter import": "from core.consolidated_rate_limiter import",
    "from core.consolidated_rate_limiter import": "from core.consolidated_rate_limiter import",
    "from core.consolidated_rate_limiter import": "from core.consolidated_rate_limiter import",
}

# Class/function name mappings
CLASS_REPLACEMENTS = {
    "EnhancedRateLimiter": "ConsolidatedRateLimiter",
    "enhanced_rate_limiter": "rate_limiter",
    "adaptive_limiter": "rate_limiter",
    "RateLimitMiddleware": "rate_limit_middleware",
    "WebSocketRateLimiter": "ConsolidatedRateLimiter",
    "websocket_limiter": "rate_limiter",
}

# Files to ignore (these contain the old implementations we're replacing)
IGNORE_FILES = {
    "core/rate_limiter.py",
    "core/enhanced_rate_limiter.py", 
    "middleware/rate_limit.py",
    "agents/utils/rate_limiter.py",
    "core/adaptive_limiter.py",
    "core/consolidated_rate_limiter.py",  # Don't modify the new file
    "test_consolidated_rate_limiter.py",  # Don't modify our test
    "update_rate_limiter_imports.py",     # Don't modify this script
}


def find_python_files(directory: str) -> List[Path]:
    """Find all Python files in the directory."""
    python_files = []
    for root, dirs, files in os.walk(directory):
        # Skip __pycache__ and venv directories
        dirs[:] = [d for d in dirs if not d.startswith(('__pycache__', '.', 'venv'))]
        
        for file in files:
            if file.endswith('.py'):
                file_path = Path(root) / file
                relative_path = file_path.relative_to(Path(directory).parent)
                
                # Skip ignored files
                if str(relative_path) not in IGNORE_FILES:
                    python_files.append(file_path)
    
    return python_files


def backup_file(file_path: Path) -> Path:
    """Create a backup of the file."""
    backup_path = file_path.with_suffix(file_path.suffix + '.bak')
    shutil.copy2(file_path, backup_path)
    return backup_path


def analyze_file(file_path: Path) -> Tuple[bool, List[str]]:
    """Analyze if file needs updates and what changes would be made."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        return False, [f"Error reading file: {e}"]
    
    changes = []
    needs_update = False
    
    # Check for old imports
    for old_import, new_import in IMPORT_REPLACEMENTS.items():
        if old_import in content:
            needs_update = True
            changes.append(f"Import: {old_import} -> {new_import}")
    
    # Check for old class/function names
    for old_name, new_name in CLASS_REPLACEMENTS.items():
        if re.search(rf'\b{re.escape(old_name)}\b', content):
            needs_update = True
            changes.append(f"Name: {old_name} -> {new_name}")
    
    return needs_update, changes


def update_file(file_path: Path) -> Tuple[bool, List[str]]:
    """Update a file with new imports and class names."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        return False, [f"Error reading file: {e}"]
    
    original_content = content
    changes_made = []
    
    # Replace imports
    for old_import, new_import in IMPORT_REPLACEMENTS.items():
        if old_import in content:
            content = content.replace(old_import, new_import)
            changes_made.append(f"Updated import: {old_import} -> {new_import}")
    
    # Replace class/function names (whole word matches only)
    for old_name, new_name in CLASS_REPLACEMENTS.items():
        pattern = rf'\b{re.escape(old_name)}\b'
        if re.search(pattern, content):
            content = re.sub(pattern, new_name, content)
            changes_made.append(f"Updated name: {old_name} -> {new_name}")
    
    # Handle special cases that might need manual attention
    special_cases = []
    
    # WebSocket rate limiter specific updates
    if "WebSocketRateLimiter" in original_content:
        special_cases.append("WARNING: WebSocket rate limiting functionality may need manual review")
    
    # Adaptive limiter specific functionality
    if "adaptive_limiter" in original_content and "get_adaptive_multiplier" in original_content:
        special_cases.append("WARNING: Adaptive rate limiting features not fully implemented in consolidated version")
    
    # Complex middleware usage
    if "RateLimitMiddleware" in original_content and "dispatch" in original_content:
        special_cases.append("WARNING: Custom middleware dispatch logic may need review")
    
    if special_cases:
        changes_made.extend(special_cases)
    
    # Write updated content if changes were made
    if content != original_content:
        try:
            # Create backup
            backup_path = backup_file(file_path)
            changes_made.append(f"Backup created: {backup_path}")
            
            # Write updated file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            return True, changes_made
        except Exception as e:
            return False, [f"Error writing file: {e}"]
    
    return False, ["No changes needed"]


def main():
    """Main function to update all rate limiter imports."""
    print("🔄 Starting rate limiter import consolidation...")
    print()
    
    backend_dir = "."
    python_files = find_python_files(backend_dir)
    
    print(f"📁 Found {len(python_files)} Python files to check")
    print()
    
    files_to_update = []
    analysis_results = {}
    
    # Analyze all files first
    print("🔍 Analyzing files...")
    for file_path in python_files:
        needs_update, changes = analyze_file(file_path)
        if needs_update:
            files_to_update.append(file_path)
            analysis_results[file_path] = changes
    
    print(f"📊 Analysis complete: {len(files_to_update)} files need updates")
    print()
    
    if not files_to_update:
        print("✅ No files need updating!")
        return
    
    # Show what will be changed
    print("📋 Files that will be updated:")
    for file_path in files_to_update:
        rel_path = file_path.relative_to(Path(backend_dir))
        print(f"  📄 {rel_path}")
        for change in analysis_results[file_path]:
            print(f"    • {change}")
        print()
    
    # Ask for confirmation
    response = input("❓ Proceed with updates? (y/N): ").strip().lower()
    if response not in ('y', 'yes'):
        print("❌ Update cancelled")
        return
    
    # Perform updates
    print("\n🚀 Updating files...")
    successful_updates = 0
    failed_updates = 0
    warnings = []
    
    for file_path in files_to_update:
        rel_path = file_path.relative_to(Path(backend_dir))
        print(f"  🔧 Updating {rel_path}...")
        
        success, changes = update_file(file_path)
        if success:
            successful_updates += 1
            for change in changes:
                if change.startswith("WARNING"):
                    warnings.append(f"{rel_path}: {change}")
                    print(f"    ⚠️  {change}")
                else:
                    print(f"    ✅ {change}")
        else:
            failed_updates += 1
            print(f"    ❌ Failed to update:")
            for change in changes:
                print(f"      {change}")
    
    print(f"\n📈 Update Summary:")
    print(f"  ✅ Successfully updated: {successful_updates} files")
    print(f"  ❌ Failed to update: {failed_updates} files")
    print(f"  ⚠️  Warnings: {len(warnings)}")
    
    if warnings:
        print("\n⚠️  Manual Review Required:")
        for warning in warnings:
            print(f"  {warning}")
    
    print(f"\n🎉 Rate limiter consolidation complete!")
    print("\n📝 Next steps:")
    print("  1. Test the application to ensure everything works")
    print("  2. Review files with warnings for manual updates")
    print("  3. Remove old rate limiter files once confirmed working:")
    for old_file in IGNORE_FILES:
        if old_file.endswith('.py') and 'consolidated' not in old_file and 'update_rate_limiter' not in old_file:
            print(f"     rm {old_file}")
    print("  4. Run tests to verify functionality")


if __name__ == "__main__":
    main()