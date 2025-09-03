"""Comprehensive API Endpoint Analysis Script for HODOS Backend.

This script discovers all FastAPI endpoints, analyzes their protection status,
and generates a detailed report for rate limiting integration.
"""

import json
import os
import re
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional


@dataclass
class EndpointInfo:
    """Information about a discovered endpoint."""

    method: str
    path: str
    function_name: str
    file_path: str
    line_number: int
    has_auth: bool = False
    has_rate_limiting: bool = False
    endpoint_type: str = "standard"
    estimated_cost: int = 1


class EndpointAnalyzer:
    """Analyzes FastAPI endpoints in the HODOS backend."""

    def __init__(self, backend_dir: str):
        self.backend_dir = Path(backend_dir)
        self.endpoints: list[EndpointInfo] = []
        self.files_with_routes: Set[str] = set()

        # Patterns for finding FastAPI decorators
        self.route_patterns = [
            r"@(app|router)\.(get|post|put|patch|delete|head|options)\s*\(",
            r"@(app|router)\.(websocket)\s*\(",
        ]

        # Patterns for authentication/authorization
        self.auth_patterns = [
            r"@require_auth",
            r"@require_api_key",
            r"@require_permission",
            r"Depends\(.*auth.*\)",
            r"Depends\(.*get_current_user.*\)",
            r"Authorization.*required",
        ]

        # Patterns for existing rate limiting
        self.rate_limit_patterns = [
            r"@rate_limit",
            r"@ratelimit",
            r"RateLimit",
            r"rate_limiter",
            r"@limiter\.limit",
            r"slowapi",
        ]

        # Endpoint cost mapping based on functionality
        self.endpoint_costs = {
            # High-cost AI/ML endpoints
            "ai": 5,
            "ml": 5,
            "predict": 5,
            "generate": 5,
            "train": 10,
            "optimize": 3,
            # Medium-cost analytics/reporting
            "analytics": 2,
            "report": 2,
            "insights": 2,
            "dashboard": 2,
            # Medium-cost admin operations
            "admin": 2,
            "bulk": 2,
            "batch": 3,
            "export": 2,
            "import": 2,
            # Low-cost or free endpoints
            "health": 0,
            "metrics": 0,
            "status": 0,
            "docs": 0,
            "openapi": 0,
        }

    def find_python_files(self) -> list[Path]:
        """Find all Python files in the backend directory."""
        python_files = []
        for file_path in self.backend_dir.rglob("*.py"):
            # Skip test files, __pycache__, and other non-relevant files
            if any(
                skip in str(file_path)
                for skip in [
                    "__pycache__",
                    ".pytest_cache",
                    "test_",
                    "_test.py",
                    "venv",
                    ".venv",
                    "node_modules",
                ]
            ):
                continue
            python_files.append(file_path)
        return python_files

    def extract_endpoints_from_file(self, file_path: Path) -> list[EndpointInfo]:
        """Extract all FastAPI endpoints from a Python file."""
        endpoints = []

        try:
            with open(file_path, encoding="utf-8", errors="ignore") as f:
                content = f.read()
                lines = content.split("\n")
        except Exception as e:
            print(f"Warning: Could not read {file_path}: {e}")
            return endpoints

        # Find all route decorators
        for line_num, line in enumerate(lines, 1):
            for pattern in self.route_patterns:
                match = re.search(pattern, line)
                if match:
                    match.group(1)
                    method = match.group(2).upper()

                    # Extract the path from the decorator
                    path = self._extract_path_from_decorator(line)

                    # Find the function name (next non-empty, non-comment line)
                    function_name = self._find_function_name(lines, line_num - 1)

                    # Determine endpoint type and cost
                    endpoint_type = self._classify_endpoint(path, function_name)
                    cost = self._calculate_endpoint_cost(path, function_name)

                    # Check for authentication
                    has_auth = self._check_authentication(
                        content,
                        function_name,
                        line_num,
                    )

                    # Check for existing rate limiting
                    has_rate_limiting = self._check_rate_limiting(
                        content,
                        function_name,
                        line_num,
                    )

                    endpoint = EndpointInfo(
                        method=method,
                        path=path,
                        function_name=function_name,
                        file_path=str(file_path.relative_to(self.backend_dir)),
                        line_number=line_num,
                        has_auth=has_auth,
                        has_rate_limiting=has_rate_limiting,
                        endpoint_type=endpoint_type,
                        estimated_cost=cost,
                    )
                    endpoints.append(endpoint)

        if endpoints:
            self.files_with_routes.add(str(file_path.relative_to(self.backend_dir)))

        return endpoints

    def _extract_path_from_decorator(self, line: str) -> str:
        """Extract the path from a FastAPI route decorator."""
        # Look for string literals in the decorator
        path_match = re.search(r'["\'](.*?)["\']', line)
        if path_match:
            return path_match.group(1)

        # If no explicit path, it might be using default "/"
        if "()" in line:
            return "/"

        return "/unknown"

    def _find_function_name(self, lines: list[str], decorator_line_idx: int) -> str:
        """Find the function name that follows the decorator."""
        for i in range(
            decorator_line_idx + 1, min(len(lines), decorator_line_idx + 10)
        ):
            line = lines[i].strip()
            if line and not line.startswith("#") and not line.startswith("@"):
                func_match = re.search(r"def\s+(\w+)", line)
                if func_match:
                    return func_match.group(1)
                elif "async def" in line:
                    func_match = re.search(r"async\s+def\s+(\w+)", line)
                    if func_match:
                        return func_match.group(1)
        return "unknown_function"

    def _classify_endpoint(self, path: str, function_name: str) -> str:
        """Classify the endpoint type based on path and function name."""
        path_lower = path.lower()
        function_name.lower()

        if any(keyword in path_lower for keyword in ["ai", "ml", "predict", "train"]):
            return "ai_ml"
        elif any(keyword in path_lower for keyword in ["admin", "manage"]):
            return "admin"
        elif any(
            keyword in path_lower for keyword in ["analytics", "report", "insight"]
        ):
            return "analytics"
        elif any(keyword in path_lower for keyword in ["health", "status", "metrics"]):
            return "system"
        elif any(keyword in path_lower for keyword in ["auth", "login", "token"]):
            return "auth"
        else:
            return "standard"

    def _calculate_endpoint_cost(self, path: str, function_name: str) -> int:
        """Calculate the estimated cost/weight of an endpoint."""
        path_lower = path.lower()
        func_lower = function_name.lower()

        # Check path and function for cost keywords
        for keyword, cost in self.endpoint_costs.items():
            if keyword in path_lower or keyword in func_lower:
                return cost

        # Default cost for standard endpoints
        return 1

    def _check_authentication(
        self,
        content: str,
        function_name: str,
        line_num: int,
    ) -> bool:
        """Check if an endpoint has authentication requirements."""
        # Look around the function definition for auth patterns
        lines = content.split("\n")
        search_range = range(max(0, line_num - 10), min(len(lines), line_num + 20))

        for i in search_range:
            line = lines[i]
            for pattern in self.auth_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    return True
        return False

    def _check_rate_limiting(
        self,
        content: str,
        function_name: str,
        line_num: int,
    ) -> bool:
        """Check if an endpoint has explicit rate limiting."""
        lines = content.split("\n")
        search_range = range(max(0, line_num - 10), min(len(lines), line_num + 20))

        for i in search_range:
            line = lines[i]
            for pattern in self.rate_limit_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    return True
        return False

    def analyze_all_endpoints(self) -> dict:
        """Analyze all endpoints in the backend and return comprehensive results."""
        print(f"Analyzing endpoints in {self.backend_dir}...")

        python_files = self.find_python_files()
        print(f"Found {len(python_files)} Python files to analyze")

        total_endpoints = 0
        for file_path in python_files:
            file_endpoints = self.extract_endpoints_from_file(file_path)
            self.endpoints.extend(file_endpoints)
            total_endpoints += len(file_endpoints)

            if file_endpoints:
                print(
                    f"  {file_path.relative_to(self.backend_dir)}: {len(file_endpoints)} endpoints",
                )

        # Generate comprehensive statistics
        stats = self._generate_statistics()

        return {
            "summary": stats,
            "endpoints": [asdict(ep) for ep in self.endpoints],
            "files_with_routes": sorted(self.files_with_routes),
            "analysis_metadata": {
                "total_files_scanned": len(python_files),
                "files_with_routes": len(self.files_with_routes),
                "backend_directory": str(self.backend_dir),
            },
        }

    def _generate_statistics(self) -> dict:
        """Generate comprehensive statistics about the discovered endpoints."""
        total_endpoints = len(self.endpoints)

        if total_endpoints == 0:
            return {"total_endpoints": 0}

        # Count by method
        method_counts = defaultdict(int)
        for ep in self.endpoints:
            method_counts[ep.method] += 1

        # Count by type
        type_counts = defaultdict(int)
        for ep in self.endpoints:
            type_counts[ep.endpoint_type] += 1

        # Count by cost
        cost_distribution = defaultdict(int)
        for ep in self.endpoints:
            cost_distribution[ep.estimated_cost] += 1

        # Authentication stats
        auth_protected = sum(1 for ep in self.endpoints if ep.has_auth)
        auth_unprotected = total_endpoints - auth_protected

        # Rate limiting stats
        rate_limited = sum(1 for ep in self.endpoints if ep.has_rate_limiting)
        not_rate_limited = total_endpoints - rate_limited

        # Directory distribution
        dir_counts = defaultdict(int)
        for ep in self.endpoints:
            directory = str(Path(ep.file_path).parent)
            dir_counts[directory] += 1

        return {
            "total_endpoints": total_endpoints,
            "method_distribution": dict(method_counts),
            "type_distribution": dict(type_counts),
            "cost_distribution": dict(cost_distribution),
            "authentication": {
                "protected": auth_protected,
                "unprotected": auth_unprotected,
                "protection_rate": f"{(auth_protected / total_endpoints) * 100:.1f}%"
                if total_endpoints > 0
                else "0%",
            },
            "rate_limiting": {
                "explicitly_limited": rate_limited,
                "not_explicitly_limited": not_rate_limited,
                "explicit_limiting_rate": f"{(rate_limited / total_endpoints) * 100:.1f}%"
                if total_endpoints > 0
                else "0%",
            },
            "directory_distribution": dict(sorted(dir_counts.items())),
            "high_cost_endpoints": len(
                [ep for ep in self.endpoints if ep.estimated_cost >= 5],
            ),
            "free_endpoints": len(
                [ep for ep in self.endpoints if ep.estimated_cost == 0]
            ),
        }

    def generate_report(self, output_file: str | None = None) -> str:
        """Generate a comprehensive human-readable report."""
        results = self.analyze_all_endpoints()
        stats = results["summary"]

        report_lines = [
            "=" * 80,
            "HODOS Backend API Endpoint Analysis Report",
            "=" * 80,
            "",
            f"Analysis Date: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Backend Directory: {self.backend_dir}",
            "",
            "EXECUTIVE SUMMARY",
            "-" * 40,
            f"Total API Endpoints Discovered: {stats['total_endpoints']}",
            f"Files with Routes: {results['analysis_metadata']['files_with_routes']}",
            f"Total Files Scanned: {results['analysis_metadata']['total_files_scanned']}",
            "",
        ]

        if stats["total_endpoints"] == 0:
            report_lines.extend(
                [
                    "⚠️  No endpoints found. This might indicate:",
                    "   - FastAPI decorators are not being used",
                    "   - Different decorator patterns are in use",
                    "   - Files are not readable or accessible",
                    "",
                ],
            )
        else:
            # Method distribution
            report_lines.extend(
                [
                    "HTTP METHOD DISTRIBUTION",
                    "-" * 40,
                ],
            )
            for method, count in sorted(stats["method_distribution"].items()):
                percentage = (count / stats["total_endpoints"]) * 100
                report_lines.append(
                    f"{method:>8}: {count:>4} endpoints ({percentage:>5.1f}%)",
                )
            report_lines.append("")

            # Endpoint types
            report_lines.extend(
                [
                    "ENDPOINT TYPE CLASSIFICATION",
                    "-" * 40,
                ],
            )
            for ep_type, count in sorted(stats["type_distribution"].items()):
                percentage = (count / stats["total_endpoints"]) * 100
                report_lines.append(
                    f"{ep_type:>12}: {count:>4} endpoints ({percentage:>5.1f}%)",
                )
            report_lines.append("")

            # Security analysis
            report_lines.extend(
                [
                    "SECURITY ANALYSIS",
                    "-" * 40,
                    f"Authentication Protection: {stats['authentication']['protection_rate']}",
                    f"  - Protected endpoints: {stats['authentication']['protected']}",
                    f"  - Unprotected endpoints: {stats['authentication']['unprotected']}",
                    "",
                    f"Rate Limiting Analysis: {stats['rate_limiting']['explicit_limiting_rate']} explicitly protected",
                    f"  - Explicitly rate limited: {stats['rate_limiting']['explicitly_limited']}",
                    f"  - Not explicitly rate limited: {stats['rate_limiting']['not_explicitly_limited']}",
                    "",
                    "📋 NOTE: Global middleware may provide additional protection",
                    "         beyond explicit endpoint decorators.",
                    "",
                ],
            )

            # Cost analysis
            report_lines.extend(
                [
                    "ENDPOINT COST ANALYSIS",
                    "-" * 40,
                    f"High-cost endpoints (≥5x): {stats['high_cost_endpoints']}",
                    f"Free endpoints (0x): {stats['free_endpoints']}",
                    "",
                    "Cost Distribution:",
                ],
            )
            for cost, count in sorted(stats["cost_distribution"].items()):
                cost_label = f"{cost}x cost" if cost > 0 else "Free"
                percentage = (count / stats["total_endpoints"]) * 100
                report_lines.append(
                    f"  {cost_label:>10}: {count:>4} endpoints ({percentage:>5.1f}%)",
                )
            report_lines.append("")

            # Directory distribution
            report_lines.extend(
                [
                    "DIRECTORY DISTRIBUTION",
                    "-" * 40,
                ],
            )
            for directory, count in sorted(
                stats["directory_distribution"].items(),
                key=lambda x: x[1],
                reverse=True,
            ):
                percentage = (count / stats["total_endpoints"]) * 100
                report_lines.append(
                    f"{directory:>20}: {count:>4} endpoints ({percentage:>5.1f}%)",
                )
            report_lines.append("")

        # Middleware analysis
        report_lines.extend(
            [
                "RATE LIMITING MIDDLEWARE STATUS",
                "-" * 40,
            ],
        )

        # Check if main.py has middleware setup
        main_py_path = self.backend_dir / "main.py"
        middleware_status = self._check_middleware_setup(main_py_path)

        report_lines.extend(
            [
                f"Global Rate Limiting Middleware: {middleware_status['has_global_middleware']}",
                f"Consolidated Rate Limiter Import: {middleware_status['has_consolidated_import']}",
                f"Middleware Configuration: {middleware_status['middleware_type']}",
                "",
            ],
        )

        if middleware_status["has_global_middleware"] == "✅ ENABLED":
            report_lines.extend(
                [
                    "✅ CONCLUSION: Global rate limiting middleware is active",
                    "   All endpoints are automatically protected by the middleware",
                    "   No additional endpoint-specific protection needed",
                    "",
                ],
            )
        else:
            report_lines.extend(
                [
                    "⚠️  CONCLUSION: No global rate limiting middleware detected",
                    "   Individual endpoint protection may be needed",
                    "   Consider implementing global middleware for comprehensive coverage",
                    "",
                ],
            )

        # Recommendations
        if stats["total_endpoints"] > 0:
            report_lines.extend(
                [
                    "RECOMMENDATIONS",
                    "-" * 40,
                ],
            )

            if middleware_status["has_global_middleware"] != "✅ ENABLED":
                report_lines.extend(
                    [
                        "1. 🔧 IMPLEMENT GLOBAL MIDDLEWARE",
                        "   - Add consolidated rate limiter middleware to main.py",
                        "   - This will protect all endpoints automatically",
                        "   - More efficient than individual endpoint protection",
                        "",
                    ],
                )

            if stats["high_cost_endpoints"] > 0:
                report_lines.extend(
                    [
                        f"2. ⚡ MONITOR HIGH-COST ENDPOINTS ({stats['high_cost_endpoints']} found)",
                        "   - AI/ML endpoints should have higher rate limits",
                        "   - Consider implementing request queuing for expensive operations",
                        "   - Monitor usage patterns and adjust limits accordingly",
                        "",
                    ],
                )

            if stats["authentication"]["unprotected"] > 0:
                report_lines.extend(
                    [
                        f"3. 🔒 REVIEW AUTHENTICATION ({stats['authentication']['unprotected']} unprotected)",
                        "   - Verify that public endpoints are intentionally public",
                        "   - Consider adding authentication to sensitive endpoints",
                        "   - Use appropriate authentication methods for different endpoint types",
                        "",
                    ],
                )

        report_lines.extend(
            [
                "=" * 80,
                "End of Report",
                "=" * 80,
            ],
        )

        report_text = "\n".join(report_lines)

        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(report_text)
            print(f"Report saved to: {output_file}")

        return report_text

    def _check_middleware_setup(self, main_py_path: Path) -> dict[str, str]:
        """Check if rate limiting middleware is properly set up in main.py."""
        if not main_py_path.exists():
            return {
                "has_global_middleware": "❌ NO main.py",
                "has_consolidated_import": "❌ NO main.py",
                "middleware_type": "None - main.py not found",
            }

        try:
            with open(main_py_path, encoding="utf-8") as f:
                content = f.read()
        except Exception:
            return {
                "has_global_middleware": "❌ UNREADABLE",
                "has_consolidated_import": "❌ UNREADABLE",
                "middleware_type": "Cannot read main.py",
            }

        has_consolidated_import = bool(
            re.search(r"from core\.consolidated_rate_limiter import", content),
        )
        has_middleware_setup = bool(re.search(r"rate_limit_middleware", content))
        has_app_middleware = bool(
            re.search(r"app\.middleware.*rate_limit_middleware", content),
        )

        if has_consolidated_import and has_middleware_setup and has_app_middleware:
            return {
                "has_global_middleware": "✅ ENABLED",
                "has_consolidated_import": "✅ YES",
                "middleware_type": "Global HTTP Middleware (Consolidated Rate Limiter)",
            }
        elif has_middleware_setup:
            return {
                "has_global_middleware": "⚠️  PARTIAL",
                "has_consolidated_import": "✅ YES"
                if has_consolidated_import
                else "❌ NO",
                "middleware_type": "Middleware referenced but setup unclear",
            }
        else:
            return {
                "has_global_middleware": "❌ NO",
                "has_consolidated_import": "✅ YES"
                if has_consolidated_import
                else "❌ NO",
                "middleware_type": "No middleware setup detected",
            }


def main():
    """Main function to run the endpoint analysis."""
    backend_dir = os.path.dirname(os.path.abspath(__file__))

    print("🔍 Starting HODOS Backend API Endpoint Analysis...")
    print(f"📁 Backend directory: {backend_dir}")

    analyzer = EndpointAnalyzer(backend_dir)

    # Generate comprehensive report
    report_file = os.path.join(backend_dir, "endpoint_analysis_report.txt")
    analyzer.generate_report(report_file)

    # Also save JSON data for programmatic use
    results = analyzer.analyze_all_endpoints()
    json_file = os.path.join(backend_dir, "endpoint_analysis_data.json")
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print("📊 Analysis complete!")
    print(f"📄 Report saved to: {report_file}")
    print(f"📊 JSON data saved to: {json_file}")
    print()
    print("=" * 50)
    print("QUICK SUMMARY")
    print("=" * 50)
    print(f"Total Endpoints: {results['summary']['total_endpoints']}")
    print(f"Files with Routes: {len(results['files_with_routes'])}")

    if results["summary"]["total_endpoints"] > 0:
        auth_stats = results["summary"]["authentication"]
        rate_stats = results["summary"]["rate_limiting"]
        print(f"Authentication: {auth_stats['protection_rate']} protected")
        print(
            f"Rate Limiting: {rate_stats['explicit_limiting_rate']} explicitly limited",
        )

    return results


if __name__ == "__main__":
    main()
