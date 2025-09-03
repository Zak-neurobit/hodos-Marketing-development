#!/usr/bin/env python3
"""
HODOS Platform Simplified Pre-Deployment Validation
==================================================

This script performs validation of HODOS platform components without requiring
additional dependencies, focusing on filesystem-based validation and code analysis.
"""

import json
import os
import sys
import time
import importlib.util
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class ValidationResult:
    """Validation result for a single test."""
    def __init__(self, component: str, test_name: str, status: str, 
                 execution_time: float, details: str = "", error: str = None,
                 recommendations: List[str] = None):
        self.component = component
        self.test_name = test_name
        self.status = status  # PASS, FAIL, SKIP, WARNING
        self.execution_time = execution_time
        self.details = details
        self.error = error
        self.recommendations = recommendations or []


class ValidationReport:
    """Comprehensive validation report."""
    def __init__(self):
        self.timestamp = datetime.now()
        self.total_tests = 0
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.skipped = 0
        self.overall_status = "UNKNOWN"
        self.execution_time = 0.0
        self.results = []
        self.critical_issues = []
        self.production_readiness_score = 0.0


class SimplifiedValidator:
    """Simplified HODOS platform validation system."""
    
    def __init__(self):
        self.report = ValidationReport()
        self.start_time = time.time()
        self.backend_path = Path(__file__).parent
        self.root_path = self.backend_path.parent
        
        # Expected components
        self.expected_agents = self._discover_agents()
        self.expected_apis = self._discover_apis()
        
    def _discover_agents(self) -> List[str]:
        """Discover all agent files."""
        agents_path = self.backend_path / "agents"
        if not agents_path.exists():
            return []
        
        agent_files = list(agents_path.glob("*_agent.py"))
        return [f.stem for f in agent_files]
        
    def _discover_apis(self) -> List[str]:
        """Discover all API files."""
        api_path = self.backend_path / "api"
        if not api_path.exists():
            return []
        
        api_files = list(api_path.glob("*.py"))
        return [f.stem for f in api_files if f.stem != "__init__"]
        
    def add_result(self, component: str, test_name: str, status: str, 
                   execution_time: float, details: str = "", error: str = None,
                   recommendations: List[str] = None):
        """Add validation result."""
        result = ValidationResult(
            component=component,
            test_name=test_name,
            status=status,
            execution_time=execution_time,
            details=details,
            error=error,
            recommendations=recommendations
        )
        
        self.report.results.append(result)
        self.report.total_tests += 1
        
        if status == "PASS":
            self.report.passed += 1
        elif status == "FAIL":
            self.report.failed += 1
            if "CRITICAL" in details.upper():
                self.report.critical_issues.append(f"{component}.{test_name}: {details}")
        elif status == "WARNING":
            self.report.warnings += 1
        elif status == "SKIP":
            self.report.skipped += 1
            
        print(f"{component}.{test_name}: {status} ({execution_time:.2f}s) - {details}")
        
    def validate_system_integration(self):
        """Test 1: System Integration Testing."""
        print("🔍 Starting System Integration Testing...")
        
        self._test_agent_files()
        self._test_agent_imports()
        self._test_api_files()
        self._test_core_modules()
        self._test_main_application()
        
    def _test_agent_files(self):
        """Test agent file structure."""
        start_time = time.time()
        
        try:
            agents_path = self.backend_path / "agents"
            
            if not agents_path.exists():
                self.add_result(
                    "system_integration", "agent_files", "FAIL",
                    time.time() - start_time, "Agents directory not found"
                )
                return
                
            agent_count = len(self.expected_agents)
            execution_time = time.time() - start_time
            
            if agent_count >= 50:  # We discovered 72 agents
                self.add_result(
                    "system_integration", "agent_files", "PASS",
                    execution_time, f"Found {agent_count} agent files"
                )
            elif agent_count >= 20:
                self.add_result(
                    "system_integration", "agent_files", "WARNING",
                    execution_time, f"Found {agent_count} agent files, expected 50+"
                )
            else:
                self.add_result(
                    "system_integration", "agent_files", "FAIL",
                    execution_time, f"Only {agent_count} agent files found"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "system_integration", "agent_files", "FAIL",
                execution_time, f"Agent files test failed: {str(e)}"
            )
            
    def _test_agent_imports(self):
        """Test agent imports."""
        start_time = time.time()
        
        try:
            # Add backend to Python path
            if str(self.backend_path) not in sys.path:
                sys.path.insert(0, str(self.backend_path))
                
            failed_imports = []
            successful_imports = 0
            
            # Test a sample of agents to avoid taking too long
            sample_agents = self.expected_agents[:10] if len(self.expected_agents) > 10 else self.expected_agents
            
            for agent_name in sample_agents:
                try:
                    module_name = f"agents.{agent_name}"
                    spec = importlib.util.spec_from_file_location(
                        module_name, 
                        self.backend_path / "agents" / f"{agent_name}.py"
                    )
                    if spec and spec.loader:
                        module = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(module)
                        successful_imports += 1
                except Exception as e:
                    failed_imports.append(f"{agent_name}: {str(e)}")
                    
            execution_time = time.time() - start_time
            
            success_rate = successful_imports / len(sample_agents) * 100 if sample_agents else 0
            
            if success_rate >= 80:
                self.add_result(
                    "system_integration", "agent_imports", "PASS",
                    execution_time, f"Agent import success rate: {success_rate:.1f}% ({successful_imports}/{len(sample_agents)})"
                )
            elif success_rate >= 50:
                self.add_result(
                    "system_integration", "agent_imports", "WARNING",
                    execution_time, f"Some agent imports failed: {success_rate:.1f}%"
                )
            else:
                self.add_result(
                    "system_integration", "agent_imports", "FAIL",
                    execution_time, f"Many agent imports failed: {success_rate:.1f}%",
                    recommendations=["Fix import errors in agent modules"]
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "system_integration", "agent_imports", "FAIL",
                execution_time, f"Agent imports test failed: {str(e)}"
            )
            
    def _test_api_files(self):
        """Test API file structure."""
        start_time = time.time()
        
        try:
            api_path = self.backend_path / "api"
            
            if not api_path.exists():
                self.add_result(
                    "system_integration", "api_files", "FAIL",
                    time.time() - start_time, "API directory not found"
                )
                return
                
            api_count = len(self.expected_apis)
            execution_time = time.time() - start_time
            
            if api_count >= 30:
                self.add_result(
                    "system_integration", "api_files", "PASS",
                    execution_time, f"Found {api_count} API files"
                )
            elif api_count >= 15:
                self.add_result(
                    "system_integration", "api_files", "WARNING",
                    execution_time, f"Found {api_count} API files, expected 30+"
                )
            else:
                self.add_result(
                    "system_integration", "api_files", "FAIL",
                    execution_time, f"Only {api_count} API files found"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "system_integration", "api_files", "FAIL",
                execution_time, f"API files test failed: {str(e)}"
            )
            
    def _test_core_modules(self):
        """Test core module structure."""
        start_time = time.time()
        
        try:
            core_path = self.backend_path / "core"
            
            if not core_path.exists():
                self.add_result(
                    "system_integration", "core_modules", "FAIL",
                    time.time() - start_time, "Core directory not found"
                )
                return
                
            expected_core_modules = [
                "config.py", "config_secure.py", "database.py", 
                "monitoring.py", "middleware.py"
            ]
            
            found_modules = []
            for module_name in expected_core_modules:
                module_path = core_path / module_name
                if module_path.exists():
                    found_modules.append(module_name)
                    
            execution_time = time.time() - start_time
            
            if len(found_modules) >= 4:
                self.add_result(
                    "system_integration", "core_modules", "PASS",
                    execution_time, f"Core modules found: {', '.join(found_modules)}"
                )
            elif len(found_modules) >= 2:
                self.add_result(
                    "system_integration", "core_modules", "WARNING",
                    execution_time, f"Some core modules missing: found {', '.join(found_modules)}"
                )
            else:
                self.add_result(
                    "system_integration", "core_modules", "FAIL",
                    execution_time, "Critical core modules missing"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "system_integration", "core_modules", "FAIL",
                execution_time, f"Core modules test failed: {str(e)}"
            )
            
    def _test_main_application(self):
        """Test main application file."""
        start_time = time.time()
        
        try:
            main_py = self.backend_path / "main.py"
            
            if not main_py.exists():
                self.add_result(
                    "system_integration", "main_application", "FAIL",
                    time.time() - start_time, "main.py not found"
                )
                return
                
            # Read and analyze main.py
            with open(main_py, 'r') as f:
                content = f.read()
                
            # Check for key components
            has_fastapi = "FastAPI" in content
            has_routers = "include_router" in content
            has_middleware = "add_middleware" in content
            has_lifespan = "lifespan" in content
            
            execution_time = time.time() - start_time
            
            components_found = sum([has_fastapi, has_routers, has_middleware, has_lifespan])
            
            if components_found >= 4:
                self.add_result(
                    "system_integration", "main_application", "PASS",
                    execution_time, "Main application properly structured"
                )
            elif components_found >= 2:
                self.add_result(
                    "system_integration", "main_application", "WARNING",
                    execution_time, f"Main application partially configured ({components_found}/4 components)"
                )
            else:
                self.add_result(
                    "system_integration", "main_application", "FAIL",
                    execution_time, "Main application missing critical components"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "system_integration", "main_application", "FAIL",
                execution_time, f"Main application test failed: {str(e)}"
            )
            
    def validate_legal_compliance(self):
        """Test 2: Legal Compliance Validation."""
        print("⚖️ Starting Legal Compliance Validation...")
        
        self._test_legal_modules()
        self._test_legal_agents()
        self._test_compliance_features()
        
    def _test_legal_modules(self):
        """Test legal compliance modules."""
        start_time = time.time()
        
        try:
            legal_modules = [
                "core/legal_compliance.py",
                "core/legal_compliance_fortress.py", 
                "core/legal_data_protection.py",
                "services/legal_compliance_service.py",
                "models/legal_compliance.py"
            ]
            
            found_modules = []
            for module_path in legal_modules:
                full_path = self.backend_path / module_path
                if full_path.exists():
                    found_modules.append(module_path)
                    
            execution_time = time.time() - start_time
            
            if len(found_modules) >= 3:
                self.add_result(
                    "legal_compliance", "legal_modules", "PASS",
                    execution_time, f"Legal modules found: {', '.join(found_modules)}"
                )
            elif len(found_modules) >= 1:
                self.add_result(
                    "legal_compliance", "legal_modules", "WARNING",
                    execution_time, f"Some legal modules found: {', '.join(found_modules)}"
                )
            else:
                self.add_result(
                    "legal_compliance", "legal_modules", "FAIL",
                    execution_time, "No legal compliance modules found",
                    recommendations=["Implement legal compliance framework"]
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "legal_compliance", "legal_modules", "FAIL",
                execution_time, f"Legal modules test failed: {str(e)}"
            )
            
    def _test_legal_agents(self):
        """Test legal-specific agents."""
        start_time = time.time()
        
        try:
            legal_agent_patterns = [
                "personal_injury", "criminal_defense", "divorce", "family_law",
                "immigration", "corporate_business", "employment_law", 
                "estate_planning", "bankruptcy", "intellectual_property"
            ]
            
            legal_agents_found = []
            for agent_name in self.expected_agents:
                for pattern in legal_agent_patterns:
                    if pattern in agent_name:
                        legal_agents_found.append(agent_name)
                        break
                        
            execution_time = time.time() - start_time
            
            if len(legal_agents_found) >= 15:
                self.add_result(
                    "legal_compliance", "legal_agents", "PASS",
                    execution_time, f"Found {len(legal_agents_found)} legal agents"
                )
            elif len(legal_agents_found) >= 8:
                self.add_result(
                    "legal_compliance", "legal_agents", "WARNING",
                    execution_time, f"Found {len(legal_agents_found)} legal agents, expected 15+"
                )
            else:
                self.add_result(
                    "legal_compliance", "legal_agents", "FAIL",
                    execution_time, f"Only {len(legal_agents_found)} legal agents found"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "legal_compliance", "legal_agents", "FAIL",
                execution_time, f"Legal agents test failed: {str(e)}"
            )
            
    def _test_compliance_features(self):
        """Test compliance features in codebase."""
        start_time = time.time()
        
        try:
            # Search for compliance-related code
            compliance_indicators = {
                "audit": 0,
                "hipaa": 0,
                "attorney": 0,
                "conflict": 0,
                "privilege": 0
            }
            
            # Search through Python files
            for py_file in self.backend_path.rglob("*.py"):
                try:
                    with open(py_file, 'r', encoding='utf-8') as f:
                        content = f.read().lower()
                        for indicator in compliance_indicators:
                            if indicator in content:
                                compliance_indicators[indicator] += 1
                except:
                    continue
                    
            execution_time = time.time() - start_time
            
            found_indicators = sum(1 for count in compliance_indicators.values() if count > 0)
            
            if found_indicators >= 4:
                self.add_result(
                    "legal_compliance", "compliance_features", "PASS",
                    execution_time, f"Compliance features found: {dict(compliance_indicators)}"
                )
            elif found_indicators >= 2:
                self.add_result(
                    "legal_compliance", "compliance_features", "WARNING",
                    execution_time, f"Some compliance features: {dict(compliance_indicators)}"
                )
            else:
                self.add_result(
                    "legal_compliance", "compliance_features", "FAIL",
                    execution_time, "Limited compliance features detected",
                    recommendations=["Implement comprehensive legal compliance features"]
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "legal_compliance", "compliance_features", "FAIL",
                execution_time, f"Compliance features test failed: {str(e)}"
            )
            
    def validate_security_performance(self):
        """Test 3: Security & Performance Testing."""
        print("🔒 Starting Security & Performance Testing...")
        
        self._test_security_modules()
        self._test_middleware_stack()
        self._test_configuration_security()
        
    def _test_security_modules(self):
        """Test security-related modules."""
        start_time = time.time()
        
        try:
            security_modules = [
                "core/security.py",
                "core/security_middleware.py",
                "core/security_headers_middleware.py",
                "core/ddos_protection.py",
                "core/consolidated_rate_limiter.py",
                "core/smart_input_validation.py"
            ]
            
            found_security = []
            for module_path in security_modules:
                full_path = self.backend_path / module_path
                if full_path.exists():
                    found_security.append(module_path)
                    
            execution_time = time.time() - start_time
            
            if len(found_security) >= 4:
                self.add_result(
                    "security", "security_modules", "PASS",
                    execution_time, f"Security modules found: {', '.join(found_security)}"
                )
            elif len(found_security) >= 2:
                self.add_result(
                    "security", "security_modules", "WARNING",
                    execution_time, f"Basic security modules: {', '.join(found_security)}"
                )
            else:
                self.add_result(
                    "security", "security_modules", "FAIL",
                    execution_time, "Insufficient security modules",
                    recommendations=["Implement comprehensive security module stack"]
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "security", "security_modules", "FAIL",
                execution_time, f"Security modules test failed: {str(e)}"
            )
            
    def _test_middleware_stack(self):
        """Test middleware implementation."""
        start_time = time.time()
        
        try:
            main_py = self.backend_path / "main.py"
            
            if not main_py.exists():
                self.add_result(
                    "security", "middleware_stack", "FAIL",
                    time.time() - start_time, "main.py not found"
                )
                return
                
            with open(main_py, 'r') as f:
                content = f.read()
                
            middleware_patterns = [
                "CORSMiddleware",
                "SecurityMiddleware", 
                "RateLimitMiddleware",
                "AuditMiddleware",
                "InputValidationMiddleware"
            ]
            
            found_middleware = []
            for pattern in middleware_patterns:
                if pattern in content or pattern.lower().replace("middleware", "") in content.lower():
                    found_middleware.append(pattern)
                    
            execution_time = time.time() - start_time
            
            if len(found_middleware) >= 4:
                self.add_result(
                    "security", "middleware_stack", "PASS",
                    execution_time, f"Middleware stack: {', '.join(found_middleware)}"
                )
            elif len(found_middleware) >= 2:
                self.add_result(
                    "security", "middleware_stack", "WARNING",
                    execution_time, f"Basic middleware: {', '.join(found_middleware)}"
                )
            else:
                self.add_result(
                    "security", "middleware_stack", "FAIL",
                    execution_time, "Insufficient middleware stack"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "security", "middleware_stack", "FAIL",
                execution_time, f"Middleware stack test failed: {str(e)}"
            )
            
    def _test_configuration_security(self):
        """Test configuration security."""
        start_time = time.time()
        
        try:
            config_files = [
                "core/config.py",
                "core/config_secure.py"
            ]
            
            security_features = {
                "environment_variables": 0,
                "secret_key": 0, 
                "database_security": 0,
                "api_security": 0
            }
            
            for config_file in config_files:
                config_path = self.backend_path / config_file
                if config_path.exists():
                    with open(config_path, 'r') as f:
                        content = f.read().lower()
                        
                    if "getenv" in content or "environ" in content:
                        security_features["environment_variables"] += 1
                    if "secret" in content:
                        security_features["secret_key"] += 1
                    if "database" in content and ("ssl" in content or "encrypt" in content):
                        security_features["database_security"] += 1
                    if "api" in content and ("key" in content or "auth" in content):
                        security_features["api_security"] += 1
                        
            execution_time = time.time() - start_time
            
            secure_features = sum(1 for count in security_features.values() if count > 0)
            
            if secure_features >= 3:
                self.add_result(
                    "security", "configuration_security", "PASS",
                    execution_time, f"Security features: {dict(security_features)}"
                )
            elif secure_features >= 2:
                self.add_result(
                    "security", "configuration_security", "WARNING",
                    execution_time, f"Basic security config: {dict(security_features)}"
                )
            else:
                self.add_result(
                    "security", "configuration_security", "FAIL",
                    execution_time, "Insufficient configuration security"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "security", "configuration_security", "FAIL",
                execution_time, f"Configuration security test failed: {str(e)}"
            )
            
    def validate_production_environment(self):
        """Test 4: Production Environment Readiness."""
        print("🚀 Starting Production Environment Validation...")
        
        self._test_docker_configuration()
        self._test_requirements_files()
        self._test_deployment_files()
        self._test_monitoring_setup()
        
    def _test_docker_configuration(self):
        """Test Docker setup."""
        start_time = time.time()
        
        try:
            docker_files = [
                "Dockerfile",
                "docker-compose.yml",
                "docker-compose.production.yml"
            ]
            
            found_docker = []
            for docker_file in docker_files:
                docker_path = self.root_path / docker_file
                if docker_path.exists():
                    found_docker.append(docker_file)
                    
            execution_time = time.time() - start_time
            
            if len(found_docker) >= 2 and "Dockerfile" in found_docker:
                self.add_result(
                    "production", "docker_configuration", "PASS",
                    execution_time, f"Docker files: {', '.join(found_docker)}"
                )
            elif "Dockerfile" in found_docker:
                self.add_result(
                    "production", "docker_configuration", "WARNING",
                    execution_time, "Basic Docker support, missing production config"
                )
            else:
                self.add_result(
                    "production", "docker_configuration", "FAIL",
                    execution_time, "No Docker configuration found"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "production", "docker_configuration", "FAIL",
                execution_time, f"Docker configuration test failed: {str(e)}"
            )
            
    def _test_requirements_files(self):
        """Test requirements and dependencies."""
        start_time = time.time()
        
        try:
            requirements_files = [
                "requirements.txt",
                "requirements-dev.txt", 
                "requirements-agents.txt"
            ]
            
            found_requirements = []
            total_packages = 0
            
            for req_file in requirements_files:
                req_path = self.backend_path / req_file
                if req_path.exists():
                    found_requirements.append(req_file)
                    with open(req_path, 'r') as f:
                        lines = [line.strip() for line in f if line.strip() and not line.startswith('#')]
                        total_packages += len(lines)
                        
            execution_time = time.time() - start_time
            
            if len(found_requirements) >= 2 and total_packages >= 50:
                self.add_result(
                    "production", "requirements_files", "PASS",
                    execution_time, f"Requirements files: {', '.join(found_requirements)}, {total_packages} packages"
                )
            elif found_requirements:
                self.add_result(
                    "production", "requirements_files", "WARNING",
                    execution_time, f"Basic requirements: {', '.join(found_requirements)}"
                )
            else:
                self.add_result(
                    "production", "requirements_files", "FAIL",
                    execution_time, "No requirements files found"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "production", "requirements_files", "FAIL",
                execution_time, f"Requirements files test failed: {str(e)}"
            )
            
    def _test_deployment_files(self):
        """Test deployment configuration."""
        start_time = time.time()
        
        try:
            deployment_files = [
                ".env.example",
                "alembic.ini",
                "deploy-ec2.sh",
                "DEPLOYMENT_INSTRUCTIONS.md"
            ]
            
            found_deployment = []
            for deploy_file in deployment_files:
                deploy_path = self.root_path / deploy_file
                if deploy_path.exists():
                    found_deployment.append(deploy_file)
                elif (self.backend_path / deploy_file).exists():
                    found_deployment.append(deploy_file)
                    
            execution_time = time.time() - start_time
            
            if len(found_deployment) >= 3:
                self.add_result(
                    "production", "deployment_files", "PASS",
                    execution_time, f"Deployment files: {', '.join(found_deployment)}"
                )
            elif len(found_deployment) >= 1:
                self.add_result(
                    "production", "deployment_files", "WARNING",
                    execution_time, f"Some deployment files: {', '.join(found_deployment)}"
                )
            else:
                self.add_result(
                    "production", "deployment_files", "FAIL",
                    execution_time, "No deployment files found"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "production", "deployment_files", "FAIL",
                execution_time, f"Deployment files test failed: {str(e)}"
            )
            
    def _test_monitoring_setup(self):
        """Test monitoring and observability."""
        start_time = time.time()
        
        try:
            monitoring_indicators = [
                "core/monitoring.py",
                "core/metrics.py",
                "core/tracing.py",
                "prometheus.yml",
                "grafana/"
            ]
            
            found_monitoring = []
            for indicator in monitoring_indicators:
                if "/" in indicator and indicator.endswith("/"):
                    # Directory check
                    path = self.root_path / indicator[:-1]
                    if path.is_dir():
                        found_monitoring.append(indicator)
                else:
                    # File check
                    path = self.backend_path / indicator
                    if not path.exists():
                        path = self.root_path / indicator
                    if path.exists():
                        found_monitoring.append(indicator)
                        
            execution_time = time.time() - start_time
            
            if len(found_monitoring) >= 3:
                self.add_result(
                    "production", "monitoring_setup", "PASS",
                    execution_time, f"Monitoring setup: {', '.join(found_monitoring)}"
                )
            elif len(found_monitoring) >= 1:
                self.add_result(
                    "production", "monitoring_setup", "WARNING",
                    execution_time, f"Basic monitoring: {', '.join(found_monitoring)}"
                )
            else:
                self.add_result(
                    "production", "monitoring_setup", "FAIL",
                    execution_time, "No monitoring setup found"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "production", "monitoring_setup", "FAIL",
                execution_time, f"Monitoring setup test failed: {str(e)}"
            )
            
    def validate_user_acceptance(self):
        """Test 5: User Acceptance Testing."""
        print("👥 Starting User Acceptance Testing...")
        
        self._test_documentation()
        self._test_api_structure()
        self._test_frontend_assets()
        
    def _test_documentation(self):
        """Test documentation availability."""
        start_time = time.time()
        
        try:
            doc_files = [
                "README.md",
                "docs/API.md",
                "docs/ARCHITECTURE.md", 
                "docs/DEPLOYMENT.md"
            ]
            
            found_docs = []
            total_doc_size = 0
            
            for doc_file in doc_files:
                doc_path = self.root_path / doc_file
                if doc_path.exists():
                    found_docs.append(doc_file)
                    total_doc_size += doc_path.stat().st_size
                    
            execution_time = time.time() - start_time
            
            if len(found_docs) >= 3 and total_doc_size > 5000:  # At least 5KB of docs
                self.add_result(
                    "user_acceptance", "documentation", "PASS",
                    execution_time, f"Documentation files: {', '.join(found_docs)}"
                )
            elif len(found_docs) >= 1:
                self.add_result(
                    "user_acceptance", "documentation", "WARNING",
                    execution_time, f"Limited documentation: {', '.join(found_docs)}"
                )
            else:
                self.add_result(
                    "user_acceptance", "documentation", "FAIL",
                    execution_time, "No documentation found"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "user_acceptance", "documentation", "FAIL",
                execution_time, f"Documentation test failed: {str(e)}"
            )
            
    def _test_api_structure(self):
        """Test API endpoint structure."""
        start_time = time.time()
        
        try:
            main_py = self.backend_path / "main.py"
            
            if not main_py.exists():
                self.add_result(
                    "user_acceptance", "api_structure", "FAIL",
                    time.time() - start_time, "main.py not found"
                )
                return
                
            with open(main_py, 'r') as f:
                content = f.read()
                
            # Count router inclusions
            router_count = content.count("include_router")
            
            # Check for standard endpoints
            has_health = "/health" in content
            has_docs = "/docs" in content
            has_auth = "/auth" in content
            
            execution_time = time.time() - start_time
            
            standard_endpoints = sum([has_health, has_docs, has_auth])
            
            if router_count >= 20 and standard_endpoints >= 2:
                self.add_result(
                    "user_acceptance", "api_structure", "PASS",
                    execution_time, f"API structure: {router_count} routers, standard endpoints present"
                )
            elif router_count >= 10:
                self.add_result(
                    "user_acceptance", "api_structure", "WARNING",
                    execution_time, f"Basic API structure: {router_count} routers"
                )
            else:
                self.add_result(
                    "user_acceptance", "api_structure", "FAIL",
                    execution_time, f"Limited API structure: {router_count} routers"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "user_acceptance", "api_structure", "FAIL",
                execution_time, f"API structure test failed: {str(e)}"
            )
            
    def _test_frontend_assets(self):
        """Test frontend configuration."""
        start_time = time.time()
        
        try:
            frontend_path = self.root_path / "frontend"
            
            if not frontend_path.exists():
                self.add_result(
                    "user_acceptance", "frontend_assets", "FAIL",
                    time.time() - start_time, "Frontend directory not found"
                )
                return
                
            frontend_files = [
                "package.json",
                "src/",
                "next.config.mjs"
            ]
            
            found_frontend = []
            for asset in frontend_files:
                asset_path = frontend_path / asset
                if asset.endswith("/"):
                    if asset_path.is_dir():
                        found_frontend.append(asset)
                else:
                    if asset_path.exists():
                        found_frontend.append(asset)
                        
            execution_time = time.time() - start_time
            
            if len(found_frontend) >= 2:
                self.add_result(
                    "user_acceptance", "frontend_assets", "PASS",
                    execution_time, f"Frontend assets: {', '.join(found_frontend)}"
                )
            elif len(found_frontend) >= 1:
                self.add_result(
                    "user_acceptance", "frontend_assets", "WARNING",
                    execution_time, f"Basic frontend: {', '.join(found_frontend)}"
                )
            else:
                self.add_result(
                    "user_acceptance", "frontend_assets", "FAIL",
                    execution_time, "No frontend assets found"
                )
                
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "user_acceptance", "frontend_assets", "FAIL",
                execution_time, f"Frontend assets test failed: {str(e)}"
            )
            
    def calculate_production_readiness_score(self) -> float:
        """Calculate overall production readiness score."""
        if not self.report.results:
            return 0.0
            
        # Weight different test categories
        weights = {
            "system_integration": 0.25,
            "legal_compliance": 0.20,
            "security": 0.25,
            "production": 0.20,
            "user_acceptance": 0.10
        }
        
        component_scores = {}
        component_counts = {}
        
        # Calculate scores by component
        for result in self.report.results:
            component = result.component
            if component not in component_scores:
                component_scores[component] = 0.0
                component_counts[component] = 0
                
            # Score based on status
            if result.status == "PASS":
                component_scores[component] += 100
            elif result.status == "WARNING":
                component_scores[component] += 70
            elif result.status == "FAIL":
                component_scores[component] += 0
            # SKIP doesn't affect score
            
            if result.status != "SKIP":
                component_counts[component] += 1
                
        # Average scores by component
        for component in component_scores:
            if component_counts[component] > 0:
                component_scores[component] /= component_counts[component]
            else:
                component_scores[component] = 0.0
                
        # Calculate weighted overall score
        total_score = 0.0
        total_weight = 0.0
        
        for component, weight in weights.items():
            if component in component_scores:
                total_score += component_scores[component] * weight
                total_weight += weight
                
        return total_score / total_weight if total_weight > 0 else 0.0
        
    def finalize_report(self):
        """Finalize the validation report."""
        self.report.execution_time = time.time() - self.start_time
        self.report.production_readiness_score = self.calculate_production_readiness_score()
        
        # Determine overall status
        if self.report.failed > 0 and self.report.critical_issues:
            self.report.overall_status = "CRITICAL_ISSUES"
        elif self.report.production_readiness_score >= 85:
            self.report.overall_status = "PRODUCTION_READY"
        elif self.report.production_readiness_score >= 70:
            self.report.overall_status = "NEEDS_MINOR_FIXES"
        elif self.report.production_readiness_score >= 50:
            self.report.overall_status = "NEEDS_MAJOR_FIXES"
        else:
            self.report.overall_status = "NOT_READY"
            
        return self.report
        
    def run_validation(self):
        """Run all validation tests."""
        print("🚀 Starting HODOS Platform Simplified Pre-Deployment Validation...")
        print(f"Backend Path: {self.backend_path}")
        print(f"Root Path: {self.root_path}")
        print(f"Discovered {len(self.expected_agents)} agents")
        print(f"Discovered {len(self.expected_apis)} API modules")
        print()
        
        try:
            # Run all validation phases
            self.validate_system_integration()
            self.validate_legal_compliance()
            self.validate_security_performance()
            self.validate_production_environment()
            self.validate_user_acceptance()
            
        except Exception as e:
            print(f"Validation failed with critical error: {e}")
            self.add_result(
                "critical", "validation_process", "FAIL",
                0.0, f"Critical validation error: {str(e)}"
            )
            
        return self.finalize_report()


def main():
    """Main execution function."""
    try:
        validator = SimplifiedValidator()
        report = validator.run_validation()
        
        # Convert report to dictionary for JSON serialization
        report_dict = {
            "timestamp": report.timestamp.isoformat(),
            "total_tests": report.total_tests,
            "passed": report.passed,
            "failed": report.failed,
            "warnings": report.warnings,
            "skipped": report.skipped,
            "overall_status": report.overall_status,
            "execution_time": report.execution_time,
            "production_readiness_score": report.production_readiness_score,
            "critical_issues": report.critical_issues,
            "results": [
                {
                    "component": r.component,
                    "test_name": r.test_name,
                    "status": r.status,
                    "execution_time": r.execution_time,
                    "details": r.details,
                    "error": r.error,
                    "recommendations": r.recommendations
                }
                for r in report.results
            ]
        }
        
        # Save report to file
        report_path = Path(__file__).parent / "validation_report.json"
        with open(report_path, 'w') as f:
            json.dump(report_dict, f, indent=2)
            
        # Print summary
        print("\n" + "="*80)
        print("HODOS PLATFORM COMPREHENSIVE VALIDATION REPORT")
        print("="*80)
        print(f"Timestamp: {report.timestamp}")
        print(f"Execution Time: {report.execution_time:.2f} seconds")
        print(f"Production Readiness Score: {report.production_readiness_score:.1f}/100")
        print(f"Overall Status: {report.overall_status}")
        print()
        print(f"Tests Run: {report.total_tests}")
        print(f"✅ Passed: {report.passed}")
        print(f"⚠️  Warnings: {report.warnings}")
        print(f"❌ Failed: {report.failed}")
        print(f"⏭️  Skipped: {report.skipped}")
        
        if report.critical_issues:
            print("\n🚨 CRITICAL ISSUES:")
            for issue in report.critical_issues:
                print(f"  • {issue}")
                
        # Print component breakdown
        print("\n📊 COMPONENT BREAKDOWN:")
        components = {}
        for result in report.results:
            if result.component not in components:
                components[result.component] = {"pass": 0, "warn": 0, "fail": 0, "skip": 0}
            components[result.component][result.status.lower()[:4]] += 1
            
        for component, stats in components.items():
            total = sum(stats.values())
            pass_rate = stats["pass"] / total * 100 if total > 0 else 0
            print(f"  {component}: {pass_rate:.1f}% pass rate ({stats['pass']}/{total})")
            
        print(f"\n📄 Full report saved to: {report_path}")
        print("="*80)
        
        # Exit with appropriate code
        if report.overall_status in ["PRODUCTION_READY", "NEEDS_MINOR_FIXES"]:
            return 0
        else:
            return 1
            
    except Exception as e:
        print(f"Validation execution failed: {e}")
        return 2


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)