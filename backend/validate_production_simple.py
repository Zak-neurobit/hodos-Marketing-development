#!/usr/bin/env python3
"""
HODOS Marketing Platform - Simplified Production Validation
Murphy's Law Infrastructure Validation for Law Firm Platform
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
from dataclasses import dataclass, asdict

@dataclass
class ValidationResult:
    test_name: str
    passed: bool
    metrics: Dict[str, Any]
    issues: List[str] 
    recommendations: List[str]
    severity: str

def validate_agent_inventory():
    """Validate agent count and specialization"""
    agent_path = Path("backend/agents")
    if not agent_path.exists():
        return ValidationResult(
            test_name="Agent Inventory",
            passed=False,
            metrics={},
            issues=["Agent directory not found"],
            recommendations=["Ensure backend/agents directory exists"],
            severity="CRITICAL"
        )
    
    agent_files = list(agent_path.glob("*.py"))
    actual_agents = [f for f in agent_files if not f.name.startswith("__") and f.name != "tracing_mixin.py"]
    
    law_firm_agents = [
        "law_firm_marketing_agent.py",
        "personal_injury_lead_agent.py", 
        "criminal_defense_emergency_agent.py",
        "divorce_family_law_lead_agent.py",
        "immigration_case_targeting_agent.py"
    ]
    
    found_law_agents = [f.name for f in actual_agents if f.name in law_firm_agents]
    
    issues = []
    recommendations = []
    
    if len(actual_agents) != 56:
        issues.append(f"Agent count mismatch: Found {len(actual_agents)} agents, claimed 56")
        recommendations.append("Update documentation or verify agent production readiness")
    
    if len(found_law_agents) < len(law_firm_agents):
        missing = set(law_firm_agents) - set(found_law_agents)
        issues.append(f"Missing critical law firm agents: {missing}")
        recommendations.append("Implement missing law firm specialized agents")
    
    # Memory estimation
    estimated_memory = len(actual_agents) * 50  # 50MB per agent
    
    metrics = {
        "total_agents": len(actual_agents),
        "claimed_agents": 56,
        "law_firm_agents_found": len(found_law_agents),
        "law_firm_agents_required": len(law_firm_agents), 
        "estimated_memory_mb": estimated_memory,
        "agent_files": [f.name for f in actual_agents]
    }
    
    passed = len(issues) == 0
    severity = "WARNING" if issues else "INFO"
    
    return ValidationResult(
        test_name="Agent Inventory Validation",
        passed=passed,
        metrics=metrics,
        issues=issues,
        recommendations=recommendations,
        severity=severity
    )

def validate_configuration():
    """Validate production configuration"""
    config_files = [
        "backend/core/config.py",
        "backend/core/config_secure.py",
        "docker-compose.production.yml",
        ".env.production"
    ]
    
    issues = []
    recommendations = []
    metrics = {}
    
    existing_configs = []
    for config_file in config_files:
        if Path(config_file).exists():
            existing_configs.append(config_file)
        else:
            if config_file == ".env.production":
                issues.append(f"Missing production environment file: {config_file}")
                recommendations.append("Create .env.production with production settings")
    
    metrics["config_files_found"] = existing_configs
    metrics["config_files_missing"] = [f for f in config_files if f not in existing_configs]
    
    # Check Docker Compose production configuration
    docker_compose_prod = Path("docker-compose.production.yml")
    if docker_compose_prod.exists():
        with open(docker_compose_prod) as f:
            content = f.read()
            
        # Basic production readiness checks
        prod_checks = {
            "postgres": "postgres:16-alpine" in content,
            "redis_persistence": "appendonly yes" in content,
            "resource_limits": "cpus:" in content and "memory:" in content,
            "health_checks": "healthcheck:" in content,
            "security_opts": "no-new-privileges:true" in content,
            "monitoring": "prometheus" in content and "grafana" in content
        }
        
        metrics["production_features"] = prod_checks
        
        missing_features = [feature for feature, present in prod_checks.items() if not present]
        if missing_features:
            issues.append(f"Missing production features: {missing_features}")
            recommendations.append("Ensure all production features are configured")
    
    passed = len([i for i in issues if "Missing production environment" in i]) == 0
    severity = "CRITICAL" if not passed else "WARNING" if issues else "INFO"
    
    return ValidationResult(
        test_name="Configuration Validation", 
        passed=passed,
        metrics=metrics,
        issues=issues,
        recommendations=recommendations,
        severity=severity
    )

def validate_legal_compliance():
    """Validate legal compliance requirements"""
    issues = []
    recommendations = []
    
    # Critical compliance requirements for law firms
    compliance_requirements = {
        "data_encryption": False,  # Need to verify database encryption
        "audit_logging": False,    # Need comprehensive audit trails
        "attorney_advertising_compliance": False,  # State-specific rules
        "hipaa_compliance": False,  # For medical malpractice cases
        "conflict_checking": False,  # Attorney-client privilege
        "ethical_walls": False     # Data segregation
    }
    
    # Check for basic security configurations
    config_path = Path("backend/core/config.py")
    if config_path.exists():
        with open(config_path) as f:
            config_content = f.read()
            
        if "PASSWORD_MIN_LENGTH" in config_content:
            compliance_requirements["password_policy"] = True
        if "SESSION_COOKIE_SECURE" in config_content:
            compliance_requirements["session_security"] = True
    
    # Critical legal compliance gaps
    critical_gaps = [
        "data_encryption",
        "audit_logging", 
        "attorney_advertising_compliance",
        "conflict_checking"
    ]
    
    for gap in critical_gaps:
        if not compliance_requirements.get(gap, False):
            issues.append(f"CRITICAL: {gap.replace('_', ' ').title()} not implemented")
            recommendations.append(f"Implement {gap.replace('_', ' ')} for legal compliance")
    
    # State-specific compliance warning
    issues.append("WARNING: State-specific attorney advertising rules not validated")
    recommendations.append("Implement state-by-state compliance validation for all 50 states")
    
    metrics = {
        "compliance_requirements": compliance_requirements,
        "critical_gaps": len([g for g in critical_gaps if not compliance_requirements.get(g, False)]),
        "states_requiring_validation": 50
    }
    
    passed = len([i for i in issues if "CRITICAL" in i]) == 0
    severity = "CRITICAL" if not passed else "WARNING"
    
    return ValidationResult(
        test_name="Legal Compliance Validation",
        passed=passed,
        metrics=metrics, 
        issues=issues,
        recommendations=recommendations,
        severity=severity
    )

def validate_scalability():
    """Validate platform scalability for 100+ law firms"""
    issues = []
    recommendations = []
    
    # Database connection pool analysis
    connection_pool_size = 20  # From config
    max_overflow = 40         # From config
    total_connections = connection_pool_size + max_overflow
    law_firm_count = 100
    
    connection_utilization = (law_firm_count / total_connections) * 100
    
    if connection_utilization > 80:
        issues.append("High database connection pool utilization - may cause bottlenecks")
        recommendations.append("Increase database connection pool size or implement connection pooling optimization")
    
    # Memory estimation for agents
    agent_path = Path("backend/agents")
    if agent_path.exists():
        agent_count = len([f for f in agent_path.glob("*.py") if not f.name.startswith("__")])
        estimated_memory = agent_count * 50  # 50MB per agent
        
        if estimated_memory > 4000:  # 4GB Docker limit
            issues.append(f"Agent memory usage ({estimated_memory}MB) may exceed container limits")
            recommendations.append("Implement agent lazy loading or memory optimization")
    else:
        agent_count = 0
        estimated_memory = 0
        issues.append("Cannot assess agent memory usage - agents directory not found")
    
    # Revenue projections
    expected_revenue_per_firm = 100000  # Annual
    platform_fee = 0.15  # 15%
    total_platform_revenue = expected_revenue_per_firm * platform_fee * law_firm_count
    
    metrics = {
        "law_firm_capacity": law_firm_count,
        "database_connections": total_connections,
        "connection_utilization_percent": round(connection_utilization, 2),
        "agent_count": agent_count,
        "estimated_memory_mb": estimated_memory,
        "projected_annual_revenue": total_platform_revenue,
        "revenue_per_firm": expected_revenue_per_firm
    }
    
    if total_platform_revenue < 1000000:  # $1M minimum
        issues.append("Projected platform revenue below $1M annually")
        recommendations.append("Optimize pricing model or increase law firm acquisition")
    
    passed = len([i for i in issues if "exceed" in i or "below" in i]) == 0
    severity = "WARNING" if issues else "INFO"
    
    return ValidationResult(
        test_name="Scalability Validation",
        passed=passed,
        metrics=metrics,
        issues=issues, 
        recommendations=recommendations,
        severity=severity
    )

def validate_security():
    """Validate security infrastructure"""
    issues = []
    recommendations = []
    
    # Security configuration checks
    security_features = {
        "docker_security": False,
        "database_encryption": False,
        "api_security": False,
        "network_security": False
    }
    
    # Check Docker Compose security
    docker_compose = Path("docker-compose.production.yml")
    if docker_compose.exists():
        with open(docker_compose) as f:
            content = f.read()
        
        docker_security_checks = [
            "no-new-privileges:true",
            "read_only: true", 
            "127.0.0.1:",  # Localhost binding
            "security_opt:"
        ]
        
        security_features["docker_security"] = all(check in content for check in docker_security_checks)
        
        if not security_features["docker_security"]:
            issues.append("CRITICAL: Docker security hardening incomplete")
            recommendations.append("Enable all Docker security options (read-only, no-new-privileges, localhost binding)")
    
    # API security validation
    config_path = Path("backend/core/config.py") 
    if config_path.exists():
        with open(config_path) as f:
            config_content = f.read()
            
        api_security_checks = [
            "SECRET_KEY",
            "RATE_LIMIT_ENABLED", 
            "SECURITY_HEADERS_ENABLED",
            "PASSWORD_MIN_LENGTH"
        ]
        
        security_features["api_security"] = all(check in config_content for check in api_security_checks)
    
    # Critical security gaps
    if not security_features["database_encryption"]:
        issues.append("CRITICAL: Database encryption at rest not verified for sensitive legal data")
        recommendations.append("Enable PostgreSQL transparent data encryption")
    
    if not security_features["api_security"]:
        issues.append("CRITICAL: API security configuration incomplete")
        recommendations.append("Ensure all API security features are enabled")
    
    metrics = {
        "security_features": security_features,
        "security_score": sum(security_features.values()) / len(security_features) * 100
    }
    
    passed = len([i for i in issues if "CRITICAL" in i]) == 0
    severity = "CRITICAL" if not passed else "WARNING" if issues else "INFO"
    
    return ValidationResult(
        test_name="Security Infrastructure",
        passed=passed,
        metrics=metrics,
        issues=issues,
        recommendations=recommendations, 
        severity=severity
    )

def generate_report():
    """Generate comprehensive validation report"""
    print("🔧 HODOS MARKETING PLATFORM - PRODUCTION VALIDATION")
    print("=" * 80)
    
    validations = [
        validate_agent_inventory(),
        validate_configuration(),
        validate_legal_compliance(), 
        validate_scalability(),
        validate_security()
    ]
    
    # Summary metrics
    total_tests = len(validations)
    passed_tests = sum(1 for v in validations if v.passed)
    critical_issues = [issue for v in validations for issue in v.issues if "CRITICAL" in issue]
    warnings = [issue for v in validations for issue in v.issues if "WARNING" in issue]
    
    production_ready = len(critical_issues) == 0
    overall_score = (passed_tests / total_tests) * 100
    
    # Generate summary
    summary = {
        "validation_timestamp": datetime.now().isoformat(),
        "production_ready": production_ready,
        "overall_score": round(overall_score, 1),
        "total_tests": total_tests,
        "passed_tests": passed_tests,
        "critical_issues_count": len(critical_issues),
        "warnings_count": len(warnings),
        "results": [asdict(v) for v in validations]
    }
    
    # Print results
    print(f"\n📊 OVERALL ASSESSMENT:")
    print(f"Production Ready: {'✅ YES' if production_ready else '❌ NO'}")
    print(f"Overall Score: {overall_score:.1f}%")
    print(f"Tests Passed: {passed_tests}/{total_tests}")
    
    print(f"\n🚨 CRITICAL ISSUES ({len(critical_issues)}):")
    for issue in critical_issues[:10]:
        print(f"  - {issue}")
    
    print(f"\n⚠️  WARNINGS ({len(warnings)}):")
    for warning in warnings[:10]:
        print(f"  - {warning}")
    
    # Detailed results
    print(f"\n📋 DETAILED VALIDATION RESULTS:")
    for validation in validations:
        status = "✅ PASS" if validation.passed else "❌ FAIL"
        print(f"\n{status} {validation.test_name}")
        
        if validation.metrics:
            key_metrics = list(validation.metrics.items())[:3]  # Show top 3 metrics
            for key, value in key_metrics:
                print(f"  📊 {key}: {value}")
        
        if validation.issues:
            for issue in validation.issues[:3]:  # Show first 3 issues
                print(f"  ⚠️  {issue}")
    
    # Save report
    output_file = Path("backend/production_validation_report.json")
    with open(output_file, "w") as f:
        json.dump(summary, f, indent=2)
    
    print(f"\n📄 Full report saved to: {output_file}")
    print("=" * 80)
    
    return production_ready

if __name__ == "__main__":
    generate_report()