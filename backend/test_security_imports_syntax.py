#!/usr/bin/env python3
"""Security modules syntax validation test.

Tests that all security modules have valid Python syntax and can be parsed
without runtime dependency issues.
"""

import ast
import sys
from pathlib import Path


def validate_python_syntax(file_path: Path) -> tuple[bool, str]:
    """Validate that a Python file has correct syntax."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Parse the AST to check syntax
        ast.parse(content, filename=str(file_path))
        return True, "Valid syntax"
    
    except SyntaxError as e:
        return False, f"Syntax error: {e}"
    except Exception as e:
        return False, f"Parse error: {e}"


def main():
    """Test all security module syntax."""
    backend_dir = Path(__file__).parent
    core_dir = backend_dir / "core"
    
    security_modules = [
        "security_config.py",
        "jwt_auth.py", 
        "enterprise_session_manager.py",
        "enterprise_rbac.py",
        "input_validation.py",
        "legal_compliance_middleware.py",
        "enterprise_security_orchestrator.py",
    ]
    
    print("🔒 HODOS Security Modules Syntax Validation")
    print("=" * 50)
    
    all_valid = True
    
    for module_name in security_modules:
        module_path = core_dir / module_name
        
        if not module_path.exists():
            print(f"❌ {module_name}: File not found")
            all_valid = False
            continue
        
        is_valid, message = validate_python_syntax(module_path)
        
        if is_valid:
            print(f"✅ {module_name}: {message}")
        else:
            print(f"❌ {module_name}: {message}")
            all_valid = False
    
    print("\n" + "=" * 50)
    
    if all_valid:
        print("🎉 All security modules have valid Python syntax!")
        return 0
    else:
        print("⚠️ Some security modules have syntax issues.")
        return 1


if __name__ == "__main__":
    sys.exit(main())