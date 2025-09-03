#!/usr/bin/env python3
"""Auto-update script for rate limiter imports (non-interactive version)."""

import os
import re
import shutil
from pathlib import Path
from typing import List, Tuple

# Import mappings
IMPORT_REPLACEMENTS = {
    "from core.consolidated_rate_limiter import": "from core.consolidated_rate_limiter import",
    "from core.consolidated_rate_limiter import": "from core.consolidated_rate_limiter import",
    "from core.consolidated_rate_limiter import": "from core.consolidated_rate_limiter import", 
    "from core.consolidated_rate_limiter import": "from core.consolidated_rate_limiter import",
    "from core.consolidated_rate_limiter import": "from core.consolidated_rate_limiter import",
}

CLASS_REPLACEMENTS = {
    "EnhancedRateLimiter": "ConsolidatedRateLimiter",
    "enhanced_rate_limiter": "rate_limiter",
    "adaptive_limiter": "rate_limiter",
    "RateLimitMiddleware": "rate_limit_middleware", 
    "WebSocketRateLimiter": "ConsolidatedRateLimiter",
    "websocket_limiter": "rate_limiter",
}

IGNORE_FILES = {
    "core/rate_limiter.py",
    "core/enhanced_rate_limiter.py",
    "middleware/rate_limit.py", 
    "agents/utils/rate_limiter.py",
    "core/adaptive_limiter.py",
    "core/consolidated_rate_limiter.py",
    "test_consolidated_rate_limiter.py",
    "update_rate_limiter_imports.py",
    "update_rate_limiter_auto.py",
}

def find_python_files(directory: str) -> List[Path]:
    """Find all Python files to update."""
    python_files = []
    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if not d.startswith(('__pycache__', '.', 'venv'))]
        
        for file in files:
            if file.endswith('.py'):
                file_path = Path(root) / file
                relative_path = file_path.relative_to(Path(directory).parent)
                
                if str(relative_path) not in IGNORE_FILES:
                    python_files.append(file_path)
    
    return python_files

def update_file(file_path: Path) -> Tuple[bool, List[str]]:
    """Update a file with new imports."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        return False, [f"Error reading: {e}"]
    
    original_content = content
    changes = []
    
    # Replace imports
    for old_import, new_import in IMPORT_REPLACEMENTS.items():
        if old_import in content:
            content = content.replace(old_import, new_import)
            changes.append(f"Updated import: {old_import}")
    
    # Replace names
    for old_name, new_name in CLASS_REPLACEMENTS.items():
        pattern = rf'\b{re.escape(old_name)}\b'
        if re.search(pattern, content):
            content = re.sub(pattern, new_name, content)
            changes.append(f"Updated name: {old_name} -> {new_name}")
    
    if content != original_content:
        try:
            # Create backup
            backup_path = file_path.with_suffix(file_path.suffix + '.bak')
            shutil.copy2(file_path, backup_path)
            
            # Write updated file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            return True, changes
        except Exception as e:
            return False, [f"Error writing: {e}"]
    
    return False, ["No changes needed"]

def main():
    """Main update function."""
    print("🔄 Auto-updating rate limiter imports...")
    
    python_files = find_python_files(".")
    updated_count = 0
    
    for file_path in python_files:
        # Check if file needs updating
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except:
            continue
        
        needs_update = any(old in content for old in IMPORT_REPLACEMENTS.keys())
        needs_update = needs_update or any(re.search(rf'\b{re.escape(old)}\b', content) 
                                         for old in CLASS_REPLACEMENTS.keys())
        
        if needs_update:
            success, changes = update_file(file_path)
            if success:
                rel_path = file_path.name
                print(f"✅ Updated {rel_path}")
                for change in changes:
                    print(f"   • {change}")
                updated_count += 1
    
    print(f"\n🎉 Updated {updated_count} files!")
    print("\n📝 Next steps:")
    print("1. Test the application")
    print("2. Remove old rate limiter files after testing")
    print("3. Run tests to verify functionality")

if __name__ == "__main__":
    main()