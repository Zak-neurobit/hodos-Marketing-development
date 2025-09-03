#!/usr/bin/env python3
"""Security scanning script for OWASP A06 vulnerability detection.

Scans Python dependencies for known vulnerabilities using multiple sources.
"""

import argparse
import json
import shutil
import subprocess  # nosec B404 - subprocess usage is validated and secure
import sys
from datetime import datetime, timezone
from pathlib import Path


class SecurityScanner:
    """Security scanner for dependency vulnerabilities."""

    def __init__(self, requirements_file: str = "requirements.txt"):
        """Initialize scanner with requirements file."""
        self.requirements_file = Path(requirements_file)
        self.results = {
            "scan_date": datetime.now(timezone.utc).isoformat(),
            "requirements_file": str(self.requirements_file),
            "vulnerabilities": [],
            "summary": {
                "total_packages": 0,
                "vulnerable_packages": 0,
                "high_severity": 0,
                "medium_severity": 0,
                "low_severity": 0,
            },
        }

    def check_tools_installed(self) -> dict[str, bool]:
        """Check if required security tools are installed."""
        tools = {}

        # Check for pip-audit using shutil.which for security
        pip_audit_path = shutil.which("pip-audit")
        if pip_audit_path:
            try:
                subprocess.run(  # nosec B603 - full path used
                    [pip_audit_path, "--version"],
                    capture_output=True,
                    check=True,
                    timeout=30,
                )
                tools["pip-audit"] = True
            except (
                subprocess.CalledProcessError,
                subprocess.TimeoutExpired,
            ):
                tools["pip-audit"] = False
        else:
            tools["pip-audit"] = False

        # Check for safety using shutil.which for security
        safety_path = shutil.which("safety")
        if safety_path:
            try:
                subprocess.run(  # nosec B603 - full path used
                    [safety_path, "--version"],
                    capture_output=True,
                    check=True,
                    timeout=30,
                )
                tools["safety"] = True
            except (
                subprocess.CalledProcessError,
                subprocess.TimeoutExpired,
            ):
                tools["safety"] = False
        else:
            tools["safety"] = False

        return tools

    def install_missing_tools(self, tools: dict[str, bool]) -> bool:
        """Install missing security tools."""
        missing_tools = [tool for tool, installed in tools.items() if not installed]

        if not missing_tools:
            return True

        print(f"Installing missing security tools: {', '.join(missing_tools)}")

        # Use full path to pip for security
        pip_path = shutil.which("pip")
        if not pip_path:
            print("✗ pip not found in PATH")
            return False

        for tool in missing_tools:
            try:
                subprocess.run(  # nosec B603 - full path used
                    [pip_path, "install", tool],
                    check=True,
                    capture_output=True,
                    timeout=120,
                )
                print(f"✓ Installed {tool}")
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
                print(f"✗ Failed to install {tool}: {e}")
                return False

        return True

    def scan_with_pip_audit(self) -> list[dict]:
        """Scan dependencies using pip-audit."""
        print("Running pip-audit scan...")
        vulnerabilities = []

        # Get full path to pip-audit for security
        pip_audit_path = shutil.which("pip-audit")
        if not pip_audit_path:
            print("✗ pip-audit not found in PATH")
            return []

        try:
            # Run pip-audit with JSON output
            result = subprocess.run(  # nosec B603 - full path used with validated input
                [
                    pip_audit_path,
                    "--format",
                    "json",
                    "--requirement",
                    str(self.requirements_file),
                ],
                capture_output=True,
                text=True,
                timeout=300,
                check=False,
            )

            if result.returncode == 0:
                # No vulnerabilities found
                print("✓ pip-audit: No vulnerabilities found")
                return []

            # Parse JSON output
            try:
                audit_data = json.loads(result.stdout)
                for vuln in audit_data.get("vulnerabilities", []):
                    vulnerabilities.append(
                        {
                            "tool": "pip-audit",
                            "package": vuln.get("package", "unknown"),
                            "installed_version": vuln.get(
                                "installed_version",
                                "unknown",
                            ),
                            "vulnerable_spec": vuln.get("vulnerable_spec", "unknown"),
                            "id": vuln.get("id", "unknown"),
                            "description": vuln.get("description", "No description"),
                            "severity": self._normalize_severity(
                                vuln.get("severity", "unknown"),
                            ),
                            "fix_versions": vuln.get("fix_versions", []),
                        },
                    )
            except json.JSONDecodeError:
                print("✗ pip-audit: Failed to parse JSON output")

        except subprocess.TimeoutExpired:
            print("✗ pip-audit: Scan timed out")
        except subprocess.CalledProcessError as e:
            print(f"✗ pip-audit: Scan failed with return code {e.returncode}")
            # Try to parse stderr for vulnerabilities
            if e.stdout:
                try:
                    audit_data = json.loads(e.stdout)
                    for vuln in audit_data.get("vulnerabilities", []):
                        vulnerabilities.append(
                            {
                                "tool": "pip-audit",
                                "package": vuln.get("package", "unknown"),
                                "installed_version": vuln.get(
                                    "installed_version",
                                    "unknown",
                                ),
                                "vulnerable_spec": vuln.get(
                                    "vulnerable_spec",
                                    "unknown",
                                ),
                                "id": vuln.get("id", "unknown"),
                                "description": vuln.get(
                                    "description",
                                    "No description",
                                ),
                                "severity": self._normalize_severity(
                                    vuln.get("severity", "unknown"),
                                ),
                                "fix_versions": vuln.get("fix_versions", []),
                            },
                        )
                except json.JSONDecodeError:
                    pass

        if vulnerabilities:
            print(f"✗ pip-audit: Found {len(vulnerabilities)} vulnerabilities")

        return vulnerabilities

    def scan_with_safety(self) -> list[dict]:
        """Scan dependencies using safety."""
        print("Running safety scan...")
        vulnerabilities = []

        # Get full path to safety for security
        safety_path = shutil.which("safety")
        if not safety_path:
            print("✗ safety not found in PATH")
            return []

        try:
            # Run safety check with JSON output
            result = subprocess.run(  # nosec B603 - full path used with validated input
                [
                    safety_path,
                    "check",
                    "--requirement",
                    str(self.requirements_file),
                    "--json",
                ],
                capture_output=True,
                text=True,
                timeout=300,
                check=False,
            )

            if result.returncode == 0:
                print("✓ safety: No vulnerabilities found")
                return []

            # Parse JSON output
            try:
                safety_data = json.loads(result.stdout)
                for vuln in safety_data:
                    vulnerabilities.append(
                        {
                            "tool": "safety",
                            "package": vuln.get("package_name", "unknown"),
                            "installed_version": vuln.get(
                                "installed_version",
                                "unknown",
                            ),
                            "vulnerable_spec": vuln.get("vulnerable_spec", "unknown"),
                            "id": vuln.get("vulnerability_id", "unknown"),
                            "description": vuln.get("advisory", "No description"),
                            "severity": self._estimate_severity_from_description(
                                vuln.get("advisory", ""),
                            ),
                            "fix_versions": [],  # Safety doesn't provide fix versions
                        },
                    )
            except json.JSONDecodeError:
                # Try parsing plain text output
                lines = result.stdout.strip().split("\n")
                for line in lines:
                    if "vulnerability" in line.lower():
                        vulnerabilities.append(
                            {
                                "tool": "safety",
                                "package": "unknown",
                                "installed_version": "unknown",
                                "vulnerable_spec": "unknown",
                                "id": "unknown",
                                "description": line.strip(),
                                "severity": "medium",
                                "fix_versions": [],
                            },
                        )

        except subprocess.TimeoutExpired:
            print("✗ safety: Scan timed out")
        except subprocess.CalledProcessError as e:
            print(f"✗ safety: Scan failed with return code {e.returncode}")
            # Safety returns non-zero when vulnerabilities are found
            if e.stdout:
                try:
                    safety_data = json.loads(e.stdout)
                    for vuln in safety_data:
                        vulnerabilities.append(
                            {
                                "tool": "safety",
                                "package": vuln.get("package_name", "unknown"),
                                "installed_version": vuln.get(
                                    "installed_version",
                                    "unknown",
                                ),
                                "vulnerable_spec": vuln.get(
                                    "vulnerable_spec",
                                    "unknown",
                                ),
                                "id": vuln.get("vulnerability_id", "unknown"),
                                "description": vuln.get("advisory", "No description"),
                                "severity": self._estimate_severity_from_description(
                                    vuln.get("advisory", ""),
                                ),
                                "fix_versions": [],
                            },
                        )
                except json.JSONDecodeError:
                    pass

        if vulnerabilities:
            print(f"✗ safety: Found {len(vulnerabilities)} vulnerabilities")

        return vulnerabilities

    def _normalize_severity(self, severity: str) -> str:
        """Normalize severity levels across tools."""
        severity_lower = severity.lower()

        if severity_lower in ["critical", "high"]:
            return "high"
        elif severity_lower in ["medium", "moderate"]:
            return "medium"
        elif severity_lower in ["low", "minor"]:
            return "low"
        else:
            return "medium"  # Default to medium for unknown severities

    def _estimate_severity_from_description(self, description: str) -> str:
        """Estimate severity from vulnerability description."""
        desc_lower = description.lower()

        high_keywords = [
            "remote code execution",
            "rce",
            "arbitrary code",
            "code injection",
            "sql injection",
            "command injection",
            "privilege escalation",
            "authentication bypass",
            "critical",
        ]

        medium_keywords = [
            "cross-site scripting",
            "xss",
            "csrf",
            "directory traversal",
            "information disclosure",
            "denial of service",
            "dos",
        ]

        for keyword in high_keywords:
            if keyword in desc_lower:
                return "high"

        for keyword in medium_keywords:
            if keyword in desc_lower:
                return "medium"

        return "low"

    def deduplicate_vulnerabilities(self, vulnerabilities: list[dict]) -> list[dict]:
        """Remove duplicate vulnerabilities from different tools."""
        seen = set()
        unique_vulns = []

        for vuln in vulnerabilities:
            # Create a unique key based on package and vulnerability ID
            key = f"{vuln['package']}:{vuln['id']}"

            if key not in seen:
                seen.add(key)
                unique_vulns.append(vuln)
            else:
                # If duplicate, merge information from both tools
                for existing in unique_vulns:
                    if f"{existing['package']}:{existing['id']}" == key:
                        existing["tool"] += f", {vuln['tool']}"
                        break

        return unique_vulns

    def generate_summary(self, vulnerabilities: list[dict]) -> None:
        """Generate summary statistics."""
        packages = {vuln["package"] for vuln in vulnerabilities}

        self.results["summary"]["total_packages"] = len(packages)
        self.results["summary"]["vulnerable_packages"] = len(packages)

        for vuln in vulnerabilities:
            severity = vuln["severity"]
            if severity == "high":
                self.results["summary"]["high_severity"] += 1
            elif severity == "medium":
                self.results["summary"]["medium_severity"] += 1
            else:
                self.results["summary"]["low_severity"] += 1

    def run_scan(self) -> dict:
        """Run complete security scan."""
        print(f"Starting security scan of {self.requirements_file}")
        print("=" * 60)

        # Check if requirements file exists
        if not self.requirements_file.exists():
            print(f"✗ Requirements file not found: {self.requirements_file}")
            return self.results

        # Check and install tools
        tools = self.check_tools_installed()
        print(f"Available tools: {tools}")

        if not any(tools.values()):
            print("Installing security scanning tools...")
            if not self.install_missing_tools(tools):
                print("✗ Failed to install required tools")
                return self.results

        # Run scans
        all_vulnerabilities = []

        if tools.get("pip-audit", False) or "pip-audit" in [
            tool for tool, installed in tools.items() if not installed
        ]:
            pip_audit_vulns = self.scan_with_pip_audit()
            all_vulnerabilities.extend(pip_audit_vulns)

        if tools.get("safety", False) or "safety" in [
            tool for tool, installed in tools.items() if not installed
        ]:
            safety_vulns = self.scan_with_safety()
            all_vulnerabilities.extend(safety_vulns)

        # Deduplicate and process results
        unique_vulnerabilities = self.deduplicate_vulnerabilities(all_vulnerabilities)
        self.results["vulnerabilities"] = unique_vulnerabilities
        self.generate_summary(unique_vulnerabilities)

        return self.results

    def save_results(self, output_file: str) -> None:
        """Save scan results to JSON file."""
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(self.results, f, indent=2)
        print(f"✓ Results saved to {output_file}")

    def print_report(self) -> None:
        """Print human-readable security report."""
        print("\n" + "=" * 60)
        print("SECURITY SCAN REPORT")
        print("=" * 60)

        summary = self.results["summary"]
        print(f"Scanned file: {self.results['requirements_file']}")
        print(f"Scan date: {self.results['scan_date']}")
        print(f"Vulnerable packages: {summary['vulnerable_packages']}")
        print(f"Total vulnerabilities: {len(self.results['vulnerabilities'])}")
        print(f"  - High severity: {summary['high_severity']}")
        print(f"  - Medium severity: {summary['medium_severity']}")
        print(f"  - Low severity: {summary['low_severity']}")

        if self.results["vulnerabilities"]:
            print("\nVULNERABILITIES FOUND:")
            print("-" * 60)

            for vuln in self.results["vulnerabilities"]:
                print(f"Package: {vuln['package']} (v{vuln['installed_version']})")
                print(f"ID: {vuln['id']} | Severity: {vuln['severity'].upper()}")
                print(f"Description: {vuln['description'][:100]}...")
                if vuln["fix_versions"]:
                    print(f"Fix available in: {', '.join(vuln['fix_versions'])}")
                print(f"Detected by: {vuln['tool']}")
                print("-" * 40)
        else:
            print("\n✓ No vulnerabilities found!")

        print("\nRECOMMENDATIONS:")
        print("-" * 60)
        if summary["high_severity"] > 0:
            print("🚨 URGENT: Address high-severity vulnerabilities immediately")
        if summary["medium_severity"] > 0:
            print("⚠️  Update packages with medium-severity vulnerabilities")
        if summary["low_severity"] > 0:
            print("ℹ️  Consider updating packages with low-severity vulnerabilities")

        print("\n📋 REMEDIATION STEPS:")
        print("1. Update vulnerable packages to safe versions")
        print("2. Review and test updated dependencies")
        print("3. Run this scan regularly (weekly recommended)")
        print("4. Consider using dependabot or similar automated tools")


def main():
    """Main entry point for the security scanner."""
    parser = argparse.ArgumentParser(
        description="Scan Python dependencies for vulnerabilities",
    )
    parser.add_argument(
        "-r",
        "--requirements",
        default="requirements.txt",
        help="Path to requirements file (default: requirements.txt)",
    )
    parser.add_argument("-o", "--output", help="Output file for JSON results")
    parser.add_argument(
        "--install-tools",
        action="store_true",
        help="Install missing security tools automatically",
    )

    args = parser.parse_args()

    # Initialize scanner
    scanner = SecurityScanner(args.requirements)

    # Run scan
    results = scanner.run_scan()

    # Print report
    scanner.print_report()

    # Save results if requested
    if args.output:
        scanner.save_results(args.output)

    # Exit with appropriate code
    summary = results["summary"]
    if summary["high_severity"] > 0:
        print(
            f"\n🚨 CRITICAL: {summary['high_severity']} high-severity vulnerabilities found!",
        )
        sys.exit(2)
    elif summary["medium_severity"] > 0 or summary["low_severity"] > 0:
        print(
            f"\n⚠️  WARNING: {summary['medium_severity'] + summary['low_severity']} vulnerabilities found",
        )
        sys.exit(1)
    else:
        print("\n✅ SUCCESS: No vulnerabilities detected")
        sys.exit(0)


if __name__ == "__main__":
    main()
