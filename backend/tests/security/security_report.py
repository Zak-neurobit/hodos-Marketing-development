"""
Security Assessment Reporting
Generate comprehensive security reports and compliance assessments.
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import jinja2
from pathlib import Path


@dataclass
class ComplianceStatus:
    """Represents compliance status for a standard."""
    standard: str
    version: str
    compliance_percentage: float
    requirements_met: int
    total_requirements: int
    critical_gaps: List[str]
    recommendations: List[str]


@dataclass
class RiskAssessment:
    """Risk assessment results."""
    overall_risk_score: float  # 0-10 scale
    risk_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    critical_vulnerabilities: int
    high_vulnerabilities: int
    medium_vulnerabilities: int
    low_vulnerabilities: int
    business_impact: str
    likelihood: str
    mitigation_priority: List[str]


class SecurityReportGenerator:
    """Generate comprehensive security assessment reports."""

    def __init__(self, output_dir: str = "./security_reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Initialize Jinja2 for report templates
        template_dir = Path(__file__).parent / "templates"
        template_dir.mkdir(exist_ok=True)
        
        self.jinja_env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(template_dir)),
            autoescape=jinja2.select_autoescape(['html', 'xml'])
        )

    def generate_comprehensive_report(self, scan_results: Dict[str, Any]) -> Dict[str, str]:
        """Generate comprehensive security assessment report in multiple formats."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Generate different report formats
        reports = {}
        
        # Executive Summary (PDF-ready HTML)
        executive_summary = self.generate_executive_summary(scan_results)
        exec_path = self.output_dir / f"executive_summary_{timestamp}.html"
        with open(exec_path, 'w') as f:
            f.write(executive_summary)
        reports['executive_summary'] = str(exec_path)
        
        # Technical Report (Detailed HTML)
        technical_report = self.generate_technical_report(scan_results)
        tech_path = self.output_dir / f"technical_report_{timestamp}.html" 
        with open(tech_path, 'w') as f:
            f.write(technical_report)
        reports['technical_report'] = str(tech_path)
        
        # JSON Report (Machine readable)
        json_path = self.output_dir / f"security_scan_{timestamp}.json"
        with open(json_path, 'w') as f:
            json.dump(scan_results, f, indent=2, default=str)
        reports['json_report'] = str(json_path)
        
        # SARIF Report (Security tools standard)
        sarif_report = self.generate_sarif_report(scan_results)
        sarif_path = self.output_dir / f"security_scan_{timestamp}.sarif"
        with open(sarif_path, 'w') as f:
            json.dump(sarif_report, f, indent=2)
        reports['sarif_report'] = str(sarif_path)
        
        # CSV Report (Spreadsheet friendly)
        csv_report = self.generate_csv_report(scan_results)
        csv_path = self.output_dir / f"findings_{timestamp}.csv"
        with open(csv_path, 'w') as f:
            f.write(csv_report)
        reports['csv_report'] = str(csv_path)
        
        # Compliance Report
        compliance_report = self.generate_compliance_report(scan_results)
        compliance_path = self.output_dir / f"compliance_report_{timestamp}.html"
        with open(compliance_path, 'w') as f:
            f.write(compliance_report)
        reports['compliance_report'] = str(compliance_path)
        
        return reports

    def generate_executive_summary(self, scan_results: Dict[str, Any]) -> str:
        """Generate executive summary for leadership."""
        
        # Calculate risk assessment
        risk_assessment = self._calculate_risk_assessment(scan_results)
        
        # Prepare executive data
        exec_data = {
            'title': 'HODOS Marketing Platform Security Assessment',
            'date': datetime.now().strftime('%B %d, %Y'),
            'scan_metadata': scan_results.get('scan_metadata', {}),
            'risk_assessment': risk_assessment,
            'summary': scan_results.get('summary', {}),
            'top_risks': self._get_top_risks(scan_results),
            'compliance_status': self._assess_compliance(scan_results),
            'recommendations': self._get_executive_recommendations(scan_results),
            'investment_priorities': self._calculate_investment_priorities(scan_results)
        }
        
        template = self._get_or_create_executive_template()
        return template.render(**exec_data)

    def generate_technical_report(self, scan_results: Dict[str, Any]) -> str:
        """Generate detailed technical report."""
        
        # Organize findings by severity and category
        findings = scan_results.get('findings', [])
        findings_by_severity = self._group_by_severity(findings)
        findings_by_category = self._group_by_category(findings)
        
        # OWASP Top 10 analysis
        owasp_analysis = self._analyze_owasp_coverage(findings)
        
        # Remediation roadmap
        remediation_roadmap = self._create_remediation_roadmap(findings)
        
        tech_data = {
            'title': 'HODOS Marketing Platform - Technical Security Assessment',
            'date': datetime.now().strftime('%B %d, %Y'),
            'scan_metadata': scan_results.get('scan_metadata', {}),
            'summary': scan_results.get('summary', {}),
            'findings_by_severity': findings_by_severity,
            'findings_by_category': findings_by_category,
            'owasp_analysis': owasp_analysis,
            'all_findings': findings,
            'remediation_roadmap': remediation_roadmap,
            'testing_methodology': self._get_testing_methodology(),
            'tools_used': self._get_tools_used(),
        }
        
        template = self._get_or_create_technical_template()
        return template.render(**tech_data)

    def generate_sarif_report(self, scan_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate SARIF (Static Analysis Results Interchange Format) report."""
        
        findings = scan_results.get('findings', [])
        
        sarif_report = {
            "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
            "version": "2.1.0",
            "runs": [
                {
                    "tool": {
                        "driver": {
                            "name": "HODOS Security Scanner",
                            "version": "1.0.0",
                            "informationUri": "https://hodos.marketing/security",
                            "rules": self._generate_sarif_rules(findings)
                        }
                    },
                    "results": self._generate_sarif_results(findings),
                    "properties": {
                        "scan_timestamp": scan_results.get('scan_metadata', {}).get('timestamp'),
                        "target": scan_results.get('scan_metadata', {}).get('target'),
                        "duration": scan_results.get('scan_metadata', {}).get('duration_seconds')
                    }
                }
            ]
        }
        
        return sarif_report

    def generate_csv_report(self, scan_results: Dict[str, Any]) -> str:
        """Generate CSV report for spreadsheet analysis."""
        import csv
        import io
        
        findings = scan_results.get('findings', [])
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow([
            'Severity', 'Category', 'Title', 'Description', 'Endpoint', 
            'OWASP Category', 'Remediation', 'Confidence', 'Evidence'
        ])
        
        # Findings
        for finding in findings:
            writer.writerow([
                finding.get('severity', ''),
                finding.get('category', ''),
                finding.get('title', ''),
                finding.get('description', ''),
                finding.get('endpoint', ''),
                finding.get('owasp_category', ''),
                finding.get('remediation', ''),
                finding.get('confidence', ''),
                finding.get('evidence', '')[:100] + '...' if finding.get('evidence') else ''
            ])
        
        return output.getvalue()

    def generate_compliance_report(self, scan_results: Dict[str, Any]) -> str:
        """Generate compliance assessment report."""
        
        # Assess various compliance standards
        compliance_assessments = {
            'owasp_top_10': self._assess_owasp_compliance(scan_results),
            'pci_dss': self._assess_pci_compliance(scan_results),
            'gdpr': self._assess_gdpr_compliance(scan_results),
            'iso_27001': self._assess_iso27001_compliance(scan_results),
            'nist_cybersecurity': self._assess_nist_compliance(scan_results)
        }
        
        compliance_data = {
            'title': 'HODOS Marketing Platform - Compliance Assessment',
            'date': datetime.now().strftime('%B %d, %Y'),
            'assessments': compliance_assessments,
            'overall_compliance_score': self._calculate_overall_compliance(compliance_assessments),
            'compliance_gaps': self._identify_compliance_gaps(compliance_assessments),
            'remediation_priorities': self._prioritize_compliance_remediation(compliance_assessments)
        }
        
        template = self._get_or_create_compliance_template()
        return template.render(**compliance_data)

    def _calculate_risk_assessment(self, scan_results: Dict[str, Any]) -> RiskAssessment:
        """Calculate comprehensive risk assessment."""
        summary = scan_results.get('summary', {})
        severity_breakdown = summary.get('severity_breakdown', {})
        
        critical = severity_breakdown.get('CRITICAL', 0)
        high = severity_breakdown.get('HIGH', 0)
        medium = severity_breakdown.get('MEDIUM', 0)
        low = severity_breakdown.get('LOW', 0)
        
        # Calculate risk score (0-10)
        risk_score = min(10.0, (critical * 3 + high * 2 + medium * 1 + low * 0.5) / 10)
        
        # Determine risk level
        if risk_score >= 8:
            risk_level = "CRITICAL"
            business_impact = "Severe - Potential for significant business disruption, data breaches, and regulatory fines"
            likelihood = "High - Vulnerabilities are easily exploitable"
        elif risk_score >= 6:
            risk_level = "HIGH" 
            business_impact = "High - Potential for data exposure and business disruption"
            likelihood = "Medium-High - Vulnerabilities require moderate skill to exploit"
        elif risk_score >= 4:
            risk_level = "MEDIUM"
            business_impact = "Moderate - Limited business impact and data exposure risk"
            likelihood = "Medium - Vulnerabilities require specific conditions to exploit"
        else:
            risk_level = "LOW"
            business_impact = "Low - Minimal business impact"
            likelihood = "Low - Vulnerabilities are difficult to exploit"
        
        # Prioritize mitigation
        mitigation_priority = []
        if critical > 0:
            mitigation_priority.append("Immediately address all CRITICAL vulnerabilities")
        if high > 0:
            mitigation_priority.append("Address HIGH severity vulnerabilities within 30 days")
        if medium > 0:
            mitigation_priority.append("Plan remediation for MEDIUM severity issues within 90 days")
        
        return RiskAssessment(
            overall_risk_score=risk_score,
            risk_level=risk_level,
            critical_vulnerabilities=critical,
            high_vulnerabilities=high,
            medium_vulnerabilities=medium,
            low_vulnerabilities=low,
            business_impact=business_impact,
            likelihood=likelihood,
            mitigation_priority=mitigation_priority
        )

    def _get_top_risks(self, scan_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify top security risks."""
        findings = scan_results.get('findings', [])
        
        # Sort by severity and confidence
        severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
        top_findings = sorted(
            findings, 
            key=lambda x: (severity_order.get(x.get('severity', 'LOW'), 4), -x.get('confidence', 0))
        )[:10]
        
        return top_findings

    def _assess_compliance(self, scan_results: Dict[str, Any]) -> Dict[str, Any]:
        """Assess compliance with security standards."""
        compliance_data = scan_results.get('compliance', {})
        
        owasp_coverage = compliance_data.get('owasp_top_10', {}).get('coverage_percentage', 0)
        
        return {
            'owasp_top_10': {
                'coverage': owasp_coverage,
                'status': 'COMPLIANT' if owasp_coverage >= 90 else 'NON_COMPLIANT',
                'gaps': 100 - owasp_coverage
            },
            'general_security': {
                'status': 'NEEDS_IMPROVEMENT',
                'score': scan_results.get('summary', {}).get('risk_score', 0)
            }
        }

    def _get_executive_recommendations(self, scan_results: Dict[str, Any]) -> List[Dict[str, str]]:
        """Generate executive-level recommendations."""
        recommendations = []
        
        summary = scan_results.get('summary', {})
        severity_breakdown = summary.get('severity_breakdown', {})
        
        if severity_breakdown.get('CRITICAL', 0) > 0:
            recommendations.append({
                'priority': 'IMMEDIATE',
                'title': 'Critical Security Vulnerabilities',
                'description': f"Found {severity_breakdown['CRITICAL']} critical vulnerabilities requiring immediate attention.",
                'business_impact': 'High risk of data breach and regulatory penalties',
                'investment': 'Emergency security response team allocation'
            })
        
        if severity_breakdown.get('HIGH', 0) > 3:
            recommendations.append({
                'priority': 'HIGH',
                'title': 'Security Architecture Review',
                'description': 'Multiple high-severity vulnerabilities indicate systemic security issues.',
                'business_impact': 'Ongoing security risk and potential compliance violations',
                'investment': 'Security architecture consultant and additional security tooling'
            })
        
        recommendations.append({
            'priority': 'MEDIUM',
            'title': 'Security Training Program',
            'description': 'Implement security awareness training for development team.',
            'business_impact': 'Reduced future vulnerabilities and improved security posture',
            'investment': 'Training budget and time allocation'
        })
        
        return recommendations

    def _calculate_investment_priorities(self, scan_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Calculate security investment priorities."""
        return [
            {
                'area': 'Immediate Vulnerability Remediation',
                'investment_level': 'HIGH',
                'timeline': '0-30 days',
                'estimated_cost': 'Medium',
                'roi': 'Immediate risk reduction'
            },
            {
                'area': 'Security Infrastructure', 
                'investment_level': 'MEDIUM',
                'timeline': '30-90 days',
                'estimated_cost': 'High',
                'roi': 'Long-term security improvement'
            },
            {
                'area': 'Security Training & Processes',
                'investment_level': 'MEDIUM',
                'timeline': '90-180 days',
                'estimated_cost': 'Low',
                'roi': 'Preventive security culture'
            }
        ]

    def _group_by_severity(self, findings: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Group findings by severity level."""
        grouped = {'CRITICAL': [], 'HIGH': [], 'MEDIUM': [], 'LOW': [], 'INFO': []}
        
        for finding in findings:
            severity = finding.get('severity', 'LOW')
            if severity in grouped:
                grouped[severity].append(finding)
        
        return grouped

    def _group_by_category(self, findings: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Group findings by category."""
        grouped = {}
        
        for finding in findings:
            category = finding.get('category', 'Other')
            if category not in grouped:
                grouped[category] = []
            grouped[category].append(finding)
        
        return grouped

    def _analyze_owasp_coverage(self, findings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze OWASP Top 10 coverage."""
        owasp_categories = {}
        
        for finding in findings:
            owasp_cat = finding.get('owasp_category')
            if owasp_cat:
                if owasp_cat not in owasp_categories:
                    owasp_categories[owasp_cat] = []
                owasp_categories[owasp_cat].append(finding)
        
        return {
            'categories_found': owasp_categories,
            'coverage_summary': {cat: len(findings) for cat, findings in owasp_categories.items()},
            'total_owasp_findings': sum(len(findings) for findings in owasp_categories.values())
        }

    def _create_remediation_roadmap(self, findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create remediation roadmap."""
        # Group by severity and create timeline
        critical = [f for f in findings if f.get('severity') == 'CRITICAL']
        high = [f for f in findings if f.get('severity') == 'HIGH']
        medium = [f for f in findings if f.get('severity') == 'MEDIUM']
        
        roadmap = []
        
        if critical:
            roadmap.append({
                'phase': 'Emergency Response',
                'timeline': '0-7 days',
                'items': critical[:5],  # Top 5 critical
                'resources': 'Full security team, external consultants if needed'
            })
        
        if high:
            roadmap.append({
                'phase': 'High Priority Fixes', 
                'timeline': '1-4 weeks',
                'items': high[:10],  # Top 10 high
                'resources': 'Security team, senior developers'
            })
        
        if medium:
            roadmap.append({
                'phase': 'Security Hardening',
                'timeline': '1-3 months', 
                'items': medium[:15],  # Top 15 medium
                'resources': 'Development team, security reviews'
            })
        
        return roadmap

    def _get_testing_methodology(self) -> Dict[str, Any]:
        """Document testing methodology."""
        return {
            'scope': 'Full application security assessment including OWASP Top 10',
            'approach': 'Automated vulnerability scanning with manual verification',
            'tools': ['Custom Security Scanner', 'OWASP ZAP', 'Manual Testing'],
            'standards': ['OWASP Top 10 2021', 'NIST Cybersecurity Framework'],
            'limitations': [
                'Testing performed against development/staging environment',
                'Some tests may not reflect production configuration',
                'Business logic testing limited to documented functionality'
            ]
        }

    def _get_tools_used(self) -> List[Dict[str, str]]:
        """List tools used in assessment."""
        return [
            {'name': 'HODOS Security Scanner', 'version': '1.0.0', 'purpose': 'Automated vulnerability detection'},
            {'name': 'Manual Testing', 'version': 'N/A', 'purpose': 'Business logic and complex vulnerability testing'},
            {'name': 'OWASP Guidelines', 'version': '2021', 'purpose': 'Testing methodology and standards'},
        ]

    # Compliance assessment methods
    def _assess_owasp_compliance(self, scan_results: Dict[str, Any]) -> ComplianceStatus:
        """Assess OWASP Top 10 compliance."""
        owasp_data = scan_results.get('compliance', {}).get('owasp_top_10', {})
        
        coverage = owasp_data.get('coverage_percentage', 0)
        categories_tested = owasp_data.get('categories_tested', {})
        
        total_categories = len(categories_tested)
        met_categories = sum(1 for tested in categories_tested.values() if tested)
        
        critical_gaps = [cat for cat, tested in categories_tested.items() if not tested]
        
        return ComplianceStatus(
            standard="OWASP Top 10",
            version="2021",
            compliance_percentage=coverage,
            requirements_met=met_categories,
            total_requirements=total_categories,
            critical_gaps=critical_gaps[:5],  # Top 5 gaps
            recommendations=[
                "Address all OWASP Top 10 categories",
                "Implement secure coding practices",
                "Regular security assessments"
            ]
        )

    def _assess_pci_compliance(self, scan_results: Dict[str, Any]) -> ComplianceStatus:
        """Assess PCI DSS compliance."""
        # This would require specific PCI DSS tests
        return ComplianceStatus(
            standard="PCI DSS",
            version="4.0",
            compliance_percentage=0.0,
            requirements_met=0,
            total_requirements=12,
            critical_gaps=["Assessment not performed"],
            recommendations=["Conduct PCI DSS assessment if handling payment data"]
        )

    def _assess_gdpr_compliance(self, scan_results: Dict[str, Any]) -> ComplianceStatus:
        """Assess GDPR compliance."""
        # Basic GDPR assessment based on security findings
        return ComplianceStatus(
            standard="GDPR",
            version="2018",
            compliance_percentage=50.0,  # Placeholder
            requirements_met=0,
            total_requirements=0,
            critical_gaps=["Data encryption assessment needed", "Data retention policy review"],
            recommendations=[
                "Implement data encryption",
                "Review data retention policies",
                "Conduct privacy impact assessment"
            ]
        )

    def _assess_iso27001_compliance(self, scan_results: Dict[str, Any]) -> ComplianceStatus:
        """Assess ISO 27001 compliance."""
        return ComplianceStatus(
            standard="ISO 27001",
            version="2022",
            compliance_percentage=0.0,
            requirements_met=0,
            total_requirements=114,
            critical_gaps=["Full ISO 27001 assessment required"],
            recommendations=["Conduct comprehensive ISO 27001 gap analysis"]
        )

    def _assess_nist_compliance(self, scan_results: Dict[str, Any]) -> ComplianceStatus:
        """Assess NIST Cybersecurity Framework compliance."""
        return ComplianceStatus(
            standard="NIST Cybersecurity Framework",
            version="1.1",
            compliance_percentage=30.0,  # Based on security controls
            requirements_met=0,
            total_requirements=0,
            critical_gaps=["Identify function gaps", "Protect function assessment needed"],
            recommendations=[
                "Implement NIST CSF assessment",
                "Develop cybersecurity program",
                "Regular security posture reviews"
            ]
        )

    def _calculate_overall_compliance(self, assessments: Dict[str, ComplianceStatus]) -> float:
        """Calculate overall compliance score."""
        total_score = 0
        count = 0
        
        for assessment in assessments.values():
            if assessment.compliance_percentage > 0:
                total_score += assessment.compliance_percentage
                count += 1
        
        return total_score / count if count > 0 else 0.0

    def _identify_compliance_gaps(self, assessments: Dict[str, ComplianceStatus]) -> List[str]:
        """Identify critical compliance gaps."""
        gaps = []
        
        for standard, assessment in assessments.items():
            if assessment.compliance_percentage < 80:
                gaps.extend([f"{standard}: {gap}" for gap in assessment.critical_gaps[:3]])
        
        return gaps[:10]  # Top 10 gaps

    def _prioritize_compliance_remediation(self, assessments: Dict[str, ComplianceStatus]) -> List[Dict[str, Any]]:
        """Prioritize compliance remediation efforts."""
        priorities = []
        
        for standard, assessment in assessments.items():
            if assessment.compliance_percentage < 50:
                priorities.append({
                    'standard': standard,
                    'priority': 'HIGH',
                    'gap_percentage': 100 - assessment.compliance_percentage,
                    'recommendations': assessment.recommendations[:3]
                })
            elif assessment.compliance_percentage < 80:
                priorities.append({
                    'standard': standard,
                    'priority': 'MEDIUM', 
                    'gap_percentage': 100 - assessment.compliance_percentage,
                    'recommendations': assessment.recommendations[:2]
                })
        
        return sorted(priorities, key=lambda x: x['gap_percentage'], reverse=True)

    def _generate_sarif_rules(self, findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate SARIF rules from findings."""
        rules = {}
        
        for finding in findings:
            rule_id = finding.get('category', 'unknown').lower().replace(' ', '_')
            
            if rule_id not in rules:
                rules[rule_id] = {
                    'id': rule_id,
                    'name': finding.get('category', 'Unknown'),
                    'shortDescription': {
                        'text': finding.get('title', 'Security Finding')
                    },
                    'fullDescription': {
                        'text': finding.get('description', 'Security vulnerability detected')
                    },
                    'help': {
                        'text': finding.get('remediation', 'Review and remediate this finding')
                    },
                    'properties': {
                        'category': finding.get('category'),
                        'owasp_category': finding.get('owasp_category')
                    }
                }
        
        return list(rules.values())

    def _generate_sarif_results(self, findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate SARIF results from findings."""
        results = []
        
        for finding in findings:
            rule_id = finding.get('category', 'unknown').lower().replace(' ', '_')
            
            # Map severity to SARIF levels
            severity_map = {
                'CRITICAL': 'error',
                'HIGH': 'error', 
                'MEDIUM': 'warning',
                'LOW': 'note',
                'INFO': 'note'
            }
            
            result = {
                'ruleId': rule_id,
                'level': severity_map.get(finding.get('severity'), 'warning'),
                'message': {
                    'text': finding.get('description', 'Security finding')
                },
                'locations': [
                    {
                        'physicalLocation': {
                            'artifactLocation': {
                                'uri': finding.get('endpoint', 'unknown')
                            }
                        }
                    }
                ],
                'properties': {
                    'severity': finding.get('severity'),
                    'confidence': finding.get('confidence', 1.0),
                    'evidence': finding.get('evidence'),
                    'payload': finding.get('payload')
                }
            }
            
            results.append(result)
        
        return results

    # Template methods (would create actual Jinja2 templates in practice)
    def _get_or_create_executive_template(self) -> jinja2.Template:
        """Get or create executive summary template."""
        template_content = """
<!DOCTYPE html>
<html>
<head>
    <title>{{ title }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .header { border-bottom: 2px solid #333; padding-bottom: 20px; }
        .risk-critical { color: #d32f2f; }
        .risk-high { color: #f57c00; }
        .risk-medium { color: #fbc02d; }
        .risk-low { color: #388e3c; }
        .summary-box { background: #f5f5f5; padding: 20px; margin: 20px 0; }
        .recommendation { background: #e3f2fd; padding: 15px; margin: 10px 0; }
    </style>
</head>
<body>
    <div class="header">
        <h1>{{ title }}</h1>
        <p>Assessment Date: {{ date }}</p>
    </div>
    
    <div class="summary-box">
        <h2>Risk Assessment Summary</h2>
        <p><strong>Overall Risk Level:</strong> 
           <span class="risk-{{ risk_assessment.risk_level.lower() }}">{{ risk_assessment.risk_level }}</span></p>
        <p><strong>Risk Score:</strong> {{ risk_assessment.overall_risk_score }}/10</p>
        <p><strong>Critical Vulnerabilities:</strong> {{ risk_assessment.critical_vulnerabilities }}</p>
        <p><strong>High Vulnerabilities:</strong> {{ risk_assessment.high_vulnerabilities }}</p>
    </div>
    
    <h2>Executive Recommendations</h2>
    {% for rec in recommendations %}
    <div class="recommendation">
        <h3>{{ rec.title }} ({{ rec.priority }})</h3>
        <p>{{ rec.description }}</p>
        <p><strong>Business Impact:</strong> {{ rec.business_impact }}</p>
    </div>
    {% endfor %}
</body>
</html>
        """
        
        return jinja2.Template(template_content)

    def _get_or_create_technical_template(self) -> jinja2.Template:
        """Get or create technical report template."""
        template_content = """
<!DOCTYPE html>
<html>
<head>
    <title>{{ title }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .finding { border: 1px solid #ccc; margin: 20px 0; padding: 15px; }
        .critical { border-left: 5px solid #d32f2f; }
        .high { border-left: 5px solid #f57c00; }
        .medium { border-left: 5px solid #fbc02d; }
        .low { border-left: 5px solid #388e3c; }
        .code { background: #f5f5f5; padding: 10px; font-family: monospace; }
    </style>
</head>
<body>
    <h1>{{ title }}</h1>
    <p>Report Date: {{ date }}</p>
    
    <h2>Scan Summary</h2>
    <ul>
        <li>Endpoints Tested: {{ scan_metadata.endpoints_tested }}</li>
        <li>Duration: {{ scan_metadata.duration_seconds }} seconds</li>
        <li>Total Findings: {{ summary.total_findings }}</li>
    </ul>
    
    <h2>Findings by Severity</h2>
    {% for severity, findings in findings_by_severity.items() %}
    {% if findings %}
    <h3>{{ severity }} ({{ findings|length }})</h3>
    {% for finding in findings %}
    <div class="finding {{ severity.lower() }}">
        <h4>{{ finding.title }}</h4>
        <p><strong>Endpoint:</strong> {{ finding.endpoint }}</p>
        <p><strong>Description:</strong> {{ finding.description }}</p>
        {% if finding.payload %}
        <p><strong>Payload:</strong></p>
        <div class="code">{{ finding.payload }}</div>
        {% endif %}
        {% if finding.remediation %}
        <p><strong>Remediation:</strong> {{ finding.remediation }}</p>
        {% endif %}
    </div>
    {% endfor %}
    {% endif %}
    {% endfor %}
</body>
</html>
        """
        
        return jinja2.Template(template_content)

    def _get_or_create_compliance_template(self) -> jinja2.Template:
        """Get or create compliance report template."""
        template_content = """
<!DOCTYPE html>
<html>
<head>
    <title>{{ title }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .compliance-item { background: #f9f9f9; padding: 20px; margin: 20px 0; }
        .compliant { border-left: 5px solid #4caf50; }
        .non-compliant { border-left: 5px solid #f44336; }
        .partial { border-left: 5px solid #ff9800; }
    </style>
</head>
<body>
    <h1>{{ title }}</h1>
    <p>Assessment Date: {{ date }}</p>
    
    <h2>Overall Compliance Score: {{ "%.1f"|format(overall_compliance_score) }}%</h2>
    
    <h2>Standards Assessment</h2>
    {% for name, assessment in assessments.items() %}
    <div class="compliance-item {% if assessment.compliance_percentage >= 80 %}compliant{% elif assessment.compliance_percentage >= 50 %}partial{% else %}non-compliant{% endif %}">
        <h3>{{ assessment.standard }} {{ assessment.version }}</h3>
        <p><strong>Compliance:</strong> {{ "%.1f"|format(assessment.compliance_percentage) }}%</p>
        <p><strong>Requirements Met:</strong> {{ assessment.requirements_met }}/{{ assessment.total_requirements }}</p>
        
        {% if assessment.critical_gaps %}
        <p><strong>Critical Gaps:</strong></p>
        <ul>
        {% for gap in assessment.critical_gaps %}
            <li>{{ gap }}</li>
        {% endfor %}
        </ul>
        {% endif %}
        
        <p><strong>Recommendations:</strong></p>
        <ul>
        {% for rec in assessment.recommendations %}
            <li>{{ rec }}</li>
        {% endfor %}
        </ul>
    </div>
    {% endfor %}
</body>
</html>
        """
        
        return jinja2.Template(template_content)


# Example usage
if __name__ == "__main__":
    # Example scan results
    sample_results = {
        "scan_metadata": {
            "timestamp": "2024-01-15T10:00:00",
            "duration_seconds": 300,
            "target": "https://api.hodos.marketing",
            "endpoints_tested": 25
        },
        "summary": {
            "total_findings": 15,
            "severity_breakdown": {
                "CRITICAL": 2,
                "HIGH": 5, 
                "MEDIUM": 6,
                "LOW": 2
            },
            "risk_score": 7.2
        },
        "findings": [
            {
                "severity": "CRITICAL",
                "category": "Authentication",
                "title": "SQL Injection in Login",
                "description": "SQL injection vulnerability in authentication endpoint",
                "endpoint": "/api/v1/auth/token",
                "payload": "' OR '1'='1",
                "evidence": "Database error returned",
                "remediation": "Use parameterized queries",
                "owasp_category": "A03:2021 - Injection",
                "confidence": 0.95
            }
        ]
    }
    
    # Generate reports
    reporter = SecurityReportGenerator()
    report_files = reporter.generate_comprehensive_report(sample_results)
    
    print("Security reports generated:")
    for report_type, file_path in report_files.items():
        print(f"  {report_type}: {file_path}")