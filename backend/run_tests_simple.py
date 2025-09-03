#!/usr/bin/env python3
"""
Simple test runner script for HODOS Marketing backend testing.
This script demonstrates various ways to run tests with different configurations.
"""

import subprocess
import sys
import os
from pathlib import Path


def run_command(cmd: list, description: str) -> bool:
    """Run a command and return success status."""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {' '.join(cmd)}")
    print(f"{'='*60}")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.stdout:
        print("STDOUT:")
        print(result.stdout)
    
    if result.stderr:
        print("STDERR:")
        print(result.stderr)
    
    success = result.returncode == 0
    print(f"\nResult: {'✅ SUCCESS' if success else '❌ FAILED'} (Exit code: {result.returncode})")
    return success


def main():
    """Run different test configurations."""
    # Change to backend directory
    backend_dir = Path(__file__).parent
    os.chdir(backend_dir)
    
    # Activate virtual environment
    venv_python = backend_dir / "venv" / "bin" / "python3"
    pytest_cmd = [str(venv_python), "-m", "pytest"]
    
    test_configs = [
        {
            "cmd": pytest_cmd + ["--version"],
            "desc": "Check pytest version"
        },
        {
            "cmd": pytest_cmd + ["--collect-only", "tests/test_simple_example.py"],
            "desc": "Collect tests without running"
        },
        {
            "cmd": pytest_cmd + ["tests/test_simple_example.py", "-v", "--tb=short", "--no-cov"],
            "desc": "Run simple tests with verbose output, no coverage"
        },
        {
            "cmd": pytest_cmd + ["tests/test_simple_example.py", "-m", "unit", "--no-cov"],
            "desc": "Run only unit tests"
        },
        {
            "cmd": pytest_cmd + ["tests/test_simple_example.py", "-m", "slow", "--no-cov"],
            "desc": "Run only slow tests"
        },
        {
            "cmd": pytest_cmd + ["tests/test_simple_example.py", "-k", "Calculator", "--no-cov"],
            "desc": "Run tests with 'Calculator' in name"
        },
        {
            "cmd": pytest_cmd + ["tests/test_simple_example.py", "--no-cov", "--tb=line"],
            "desc": "Run tests with minimal traceback"
        },
        {
            "cmd": pytest_cmd + ["tests/test_simple_example.py", "-x", "--no-cov"],
            "desc": "Stop on first failure"
        }
    ]
    
    print("🧪 HODOS Marketing Backend Test Runner")
    print(f"Working directory: {backend_dir}")
    print(f"Python executable: {venv_python}")
    
    success_count = 0
    total_count = len(test_configs)
    
    for config in test_configs:
        success = run_command(config["cmd"], config["desc"])
        if success:
            success_count += 1
    
    print(f"\n{'='*80}")
    print(f"📊 SUMMARY: {success_count}/{total_count} test configurations succeeded")
    print(f"{'='*80}")
    
    if success_count == total_count:
        print("🎉 All test configurations passed!")
        return 0
    else:
        print("⚠️ Some test configurations failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())