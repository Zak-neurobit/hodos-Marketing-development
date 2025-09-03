"""Script to integrate RBAC decorators to critical unprotected endpoints."""

import re
from pathlib import Path

# Critical endpoints that need immediate RBAC protection
CRITICAL_ENDPOINTS = {
    # Admin endpoints
    "api/admin.py": {
        "decorators_needed": "@admin_required",
        "patterns": [
            r"@router\.(get|post|put|delete|patch)\(['\"]\/admin",
            r"@router\.(get|post|put|delete|patch)\(['\"]\/system",
            r"@router\.(get|post|put|delete|patch)\(['\"]\/config",
        ],
    },
    # Billing endpoints
    "api/billing.py": {
        "decorators_needed": "@require_permission(Permission.MANAGE_BILLING)",
        "patterns": [
            r"@router\.(post|put|delete)\(['\"]\/subscription",
            r"@router\.(post|put|delete)\(['\"]\/payment",
            r"@router\.post\(['\"]\/cancel",
        ],
    },
    # User management
    "api/users.py": {
        "decorators_needed": "@require_permission(Permission.MANAGE_USERS)",
        "patterns": [
            r"@router\.delete\(['\"]\/users",
            r"@router\.put\(['\"]\/users.*\/role",
            r"@router\.post\(['\"]\/users.*\/suspend",
        ],
    },
    # Platform integrations
    "api/integrations.py": {
        "decorators_needed": "@require_permission(Permission.MANAGE_INTEGRATIONS)",
        "patterns": [
            r"@router\.(post|put|delete)\(['\"]\/.*\/credentials",
            r"@router\.(post|put|delete)\(['\"]\/.*\/api-key",
        ],
    },
    # ML Models
    "api/ml_endpoints.py": {
        "decorators_needed": "@require_permission(Permission.MANAGE_ML_MODELS)",
        "patterns": [
            r"@router\.post\(['\"]\/train",
            r"@router\.post\(['\"]\/deploy",
            r"@router\.delete\(['\"]\/model",
        ],
    },
    # Security settings
    "api/security.py": {
        "decorators_needed": "@admin_required",
        "patterns": [
            r"@router\.(post|put|delete)\(['\"]\/security",
            r"@router\.post\(['\"]\/.*\/reset",
            r"@router\.post\(['\"]\/.*\/revoke",
        ],
    },
}


def add_rbac_imports(file_content: str) -> str:
    """Add necessary RBAC imports if not present."""
    imports_to_add = []

    if "@admin_required" in str(CRITICAL_ENDPOINTS):
        if "from core.rbac import admin_required" not in file_content:
            imports_to_add.append("from core.rbac import admin_required")

    if "@require_permission" in str(CRITICAL_ENDPOINTS):
        if "from core.rbac import require_permission, Permission" not in file_content:
            imports_to_add.append(
                "from core.rbac import require_permission, Permission",
            )

    if "@require_role" in str(CRITICAL_ENDPOINTS):
        if "from core.rbac import require_role, Role" not in file_content:
            imports_to_add.append("from core.rbac import require_role, Role")

    if imports_to_add:
        # Add imports after the first import statement
        import_match = re.search(r"^import .*$", file_content, re.MULTILINE)
        if import_match:
            insert_pos = import_match.end()
            imports_str = "\n" + "\n".join(imports_to_add)
            file_content = (
                file_content[:insert_pos] + imports_str + file_content[insert_pos:]
            )

    return file_content


def add_rbac_decorator(
    file_content: str,
    pattern: str,
    decorator: str,
) -> tuple[str, int]:
    """Add RBAC decorator before matching endpoints."""
    changes_made = 0
    lines = file_content.split("\n")
    new_lines = []

    for i, line in enumerate(lines):
        # Check if line matches the pattern
        if re.search(pattern, line):
            # Check if previous line already has the decorator
            if i > 0 and decorator.split("(")[0] not in lines[i - 1]:
                # Get the indentation of the current line
                indent = len(line) - len(line.lstrip())
                # Add the decorator with the same indentation
                new_lines.append(" " * indent + decorator)
                changes_made += 1
        new_lines.append(line)

    return "\n".join(new_lines), changes_made


def integrate_rbac_for_file(file_path: Path, config: dict) -> tuple[bool, int]:
    """Integrate RBAC for a specific file."""
    try:
        if not file_path.exists():
            print(f"  ⚠️  File not found: {file_path}")
            return False, 0

        with open(file_path) as f:
            content = f.read()

        original_content = content
        total_changes = 0

        # Add imports
        content = add_rbac_imports(content)

        # Add decorators for each pattern
        decorator = config["decorators_needed"]
        for pattern in config["patterns"]:
            content, changes = add_rbac_decorator(content, pattern, decorator)
            total_changes += changes

        # Write back if changes were made
        if content != original_content:
            with open(file_path, "w") as f:
                f.write(content)
            print(f"  ✅ Added RBAC to {total_changes} endpoints in {file_path.name}")
            return True, total_changes
        else:
            print(f"  ℹ️  No changes needed for {file_path.name}")
            return False, 0

    except Exception as e:
        print(f"  ❌ Error processing {file_path}: {e}")
        return False, 0


def main():
    """Main function to integrate RBAC across critical endpoints."""
    print("\n🔒 RBAC Integration Script")
    print("=" * 50)

    backend_dir = Path(__file__).parent
    total_files_updated = 0
    total_endpoints_protected = 0

    for file_path_str, config in CRITICAL_ENDPOINTS.items():
        file_path = backend_dir / file_path_str
        print(f"\n📁 Processing: {file_path_str}")

        updated, changes = integrate_rbac_for_file(file_path, config)
        if updated:
            total_files_updated += 1
            total_endpoints_protected += changes

    print("\n" + "=" * 50)
    print("📊 RBAC Integration Summary:")
    print(f"  • Files updated: {total_files_updated}")
    print(f"  • Endpoints protected: {total_endpoints_protected}")

    if total_endpoints_protected > 0:
        print("\n✅ RBAC integration successful!")
        print("⚠️  Remember to:")
        print("  1. Test the updated endpoints")
        print("  2. Update API documentation")
        print("  3. Notify frontend team of authorization requirements")
    else:
        print("\n⚠️  No RBAC changes were made. Endpoints may already be protected.")

    # Create a summary report
    report_path = backend_dir / "RBAC_INTEGRATION_REPORT.md"
    with open(report_path, "w") as f:
        f.write("# RBAC Integration Report\n\n")
        f.write("## Summary\n")
        f.write(f"- Files updated: {total_files_updated}\n")
        f.write(f"- Endpoints protected: {total_endpoints_protected}\n\n")
        f.write("## Files Processed\n")
        for file_path_str in CRITICAL_ENDPOINTS:
            f.write(f"- {file_path_str}\n")
        f.write("\n## Next Steps\n")
        f.write("1. Run tests: `pytest tests/test_authorization.py -v`\n")
        f.write("2. Verify endpoints: `python verify_rbac.py`\n")
        f.write("3. Update documentation\n")

    print(f"\n📄 Report saved to: {report_path}")


if __name__ == "__main__":
    main()
