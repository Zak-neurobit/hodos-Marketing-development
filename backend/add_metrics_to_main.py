"""Script to add metrics endpoint integration to main.py."""

import re


def add_metrics_import():
    """Add metrics import to main.py if not already present."""
    main_file = "/Users/williamvasquez/Documents/HODOS Marketing/backend/main.py"

    # Read the current file
    with open(main_file) as f:
        content = f.read()

    # Check if metrics import already exists
    if "from api import metrics" in content or "import metrics" in content:
        print("Metrics import already exists in main.py")
        return

    # Find the import section and add metrics
    import_pattern = r"(from api import \([^)]+)\)"

    def add_metrics_to_imports(match):
        imports = match.group(1)
        # Add metrics to the imports if not already there
        if "metrics" not in imports:
            # Find a good place to insert (alphabetically)
            lines = imports.split("\n")
            inserted = False
            for i, line in enumerate(lines):
                line_clean = line.strip().rstrip(",")
                if line_clean > "metrics" and not inserted:
                    lines.insert(i, "    metrics,")
                    inserted = True
                    break
            if not inserted:
                # Add at the end
                lines.append("    metrics,")
            imports = "\n".join(lines)
        return imports + ")"

    # Replace the imports
    new_content = re.sub(
        import_pattern,
        add_metrics_to_imports,
        content,
        flags=re.DOTALL,
    )

    # Write back to file
    with open(main_file, "w") as f:
        f.write(new_content)

    print("Added metrics import to main.py")


def add_metrics_router():
    """Add metrics router to the FastAPI app if not already present."""
    main_file = "/Users/williamvasquez/Documents/HODOS Marketing/backend/main.py"

    # Read the current file
    with open(main_file) as f:
        content = f.read()

    # Check if metrics router already exists
    if "app.include_router(metrics.router)" in content:
        print("Metrics router already exists in main.py")
        return

    # Find where other routers are included and add metrics
    router_pattern = r"(app\.include_router\([^)]+\.router[^)]*\))"
    routers = re.findall(router_pattern, content)

    if routers:
        # Add after the first router
        first_router = routers[0]
        metrics_router = "app.include_router(metrics.router)"
        new_content = content.replace(
            first_router,
            first_router + "\n    " + metrics_router,
        )

        # Write back to file
        with open(main_file, "w") as f:
            f.write(new_content)

        print("Added metrics router to main.py")
    else:
        print("Could not find existing routers to add metrics router after")


def main():
    """Main function to add metrics integration."""
    print("Adding metrics integration to main.py...")

    try:
        add_metrics_import()
        add_metrics_router()
        print("Successfully added metrics integration to main.py")

        print("\nMetrics endpoints will be available at:")
        print("- /metrics/ - Prometheus metrics endpoint")
        print("- /metrics/health - Metrics system health")
        print("- /metrics/summary - High-level metrics summary")
        print("- /metrics/agents - Agent metrics details")
        print("- /metrics/business-metrics - Business metrics summary")
        print("- /metrics/system-metrics - System health metrics")

    except Exception as e:
        print(f"Error adding metrics integration: {e}")


if __name__ == "__main__":
    main()
