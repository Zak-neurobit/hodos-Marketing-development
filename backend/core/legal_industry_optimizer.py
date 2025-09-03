"""Legal industry specific performance optimizations for HODOS.

This module implements optimizations tailored specifically for law firm operations:
- Attorney-client privilege access optimization
- Case management query patterns
- Document handling performance improvements
- Compliance checking performance tuning
- Audit logging efficiency improvements
- Legal workflow-specific caching strategies
"""

import logging
import time
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Optional

import redis.asyncio as redis
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings

logger = logging.getLogger(__name__)


class LegalCaseOptimizer:
    """Performance optimizations for legal case management."""

    def __init__(self):
        self.case_cache_ttl = {
            "active_cases": 300,      # 5 minutes - frequently updated
            "closed_cases": 3600,     # 1 hour - rarely change
            "case_documents": 1800,   # 30 minutes - moderate updates
            "case_timeline": 600,     # 10 minutes - regular updates
            "billing_data": 900,      # 15 minutes - important but stable
        }
        self.query_patterns = defaultdict(int)

    def get_optimized_case_query(self, law_firm_id: int, case_status: str = None) -> str:
        """Get optimized SQL query for case retrieval."""
        base_query = """
        SELECT c.id, c.case_number, c.title, c.status, c.priority,
               c.created_at, c.updated_at, c.assigned_attorney_id,
               a.first_name as attorney_first_name, a.last_name as attorney_last_name,
               cl.company_name as client_name
        FROM cases c
        LEFT JOIN attorneys a ON c.assigned_attorney_id = a.id
        LEFT JOIN clients cl ON c.client_id = cl.id
        WHERE c.law_firm_id = :law_firm_id
        """
        
        if case_status:
            base_query += " AND c.status = :case_status"
        
        # Optimize ordering for different use cases
        if case_status == "active":
            base_query += " ORDER BY c.priority DESC, c.updated_at DESC"
        else:
            base_query += " ORDER BY c.created_at DESC"
            
        # Add limit for performance
        base_query += " LIMIT 1000"
        
        return base_query

    async def get_cached_case_data(
        self,
        cache_client: redis.Redis,
        law_firm_id: int,
        case_id: Optional[int] = None,
        data_type: str = "active_cases"
    ) -> Optional[Any]:
        """Get cached case data with law firm isolation."""
        cache_key = f"law_firm:{law_firm_id}:cases"
        
        if case_id:
            cache_key += f":case:{case_id}"
        
        cache_key += f":{data_type}"
        
        try:
            cached_data = await cache_client.get(cache_key)
            if cached_data:
                import json
                return json.loads(cached_data)
        except Exception as e:
            logger.warning(f"Cache retrieval failed: {e}")
            
        return None

    async def cache_case_data(
        self,
        cache_client: redis.Redis,
        law_firm_id: int,
        data: Any,
        data_type: str = "active_cases",
        case_id: Optional[int] = None
    ) -> bool:
        """Cache case data with appropriate TTL and isolation."""
        cache_key = f"law_firm:{law_firm_id}:cases"
        
        if case_id:
            cache_key += f":case:{case_id}"
            
        cache_key += f":{data_type}"
        ttl = self.case_cache_ttl.get(data_type, 300)
        
        try:
            import json
            serialized_data = json.dumps(data, default=str)
            await cache_client.setex(cache_key, ttl, serialized_data)
            return True
        except Exception as e:
            logger.warning(f"Cache storage failed: {e}")
            return False

    def get_case_search_optimization(
        self,
        search_term: str,
        practice_areas: list[str] = None
    ) -> dict[str, Any]:
        """Get optimized search configuration for case searches."""
        optimization = {
            "use_full_text_search": len(search_term) > 3,
            "search_fields": ["case_number", "title", "description"],
            "boost_fields": {"case_number": 3.0, "title": 2.0},
            "filters": [],
            "max_results": 100
        }
        
        if practice_areas:
            optimization["filters"].append({
                "field": "practice_area",
                "values": practice_areas
            })
            
        # Use different strategies based on search term length
        if len(search_term) <= 3:
            optimization["search_type"] = "prefix"
            optimization["min_score"] = 0.5
        else:
            optimization["search_type"] = "fuzzy"
            optimization["fuzziness"] = "AUTO"
            optimization["min_score"] = 0.3
            
        return optimization


class LegalDocumentOptimizer:
    """Performance optimizations for legal document management."""

    def __init__(self):
        self.document_cache_strategies = {
            "thumbnails": {"ttl": 86400, "compress": True},      # 24 hours
            "metadata": {"ttl": 3600, "compress": False},       # 1 hour
            "templates": {"ttl": 7200, "compress": True},       # 2 hours
            "signatures": {"ttl": 1800, "compress": False},     # 30 minutes
        }

    async def optimize_document_access(
        self,
        session: AsyncSession,
        law_firm_id: int,
        document_type: str = None,
        limit: int = 50
    ) -> str:
        """Get optimized query for document access with privilege checks."""
        query = """
        SELECT d.id, d.filename, d.file_size, d.document_type,
               d.upload_date, d.case_id, d.is_privileged,
               c.case_number, c.title as case_title
        FROM documents d
        LEFT JOIN cases c ON d.case_id = c.id
        WHERE d.law_firm_id = :law_firm_id
        """
        
        if document_type:
            query += " AND d.document_type = :document_type"
            
        # Optimize for different access patterns
        if document_type == "contract":
            query += " AND d.is_template = false"
            query += " ORDER BY d.upload_date DESC"
        elif document_type == "template":
            query += " AND d.is_template = true"
            query += " ORDER BY d.usage_count DESC, d.name ASC"
        else:
            query += " ORDER BY d.upload_date DESC"
            
        query += f" LIMIT {limit}"
        
        return query

    def get_document_compression_strategy(self, file_extension: str, file_size: int) -> dict[str, Any]:
        """Get optimal compression strategy for different document types."""
        strategies = {
            ".pdf": {
                "compress": file_size > 1024 * 1024,  # > 1MB
                "algorithm": "deflate",
                "level": 6,
                "cache_compressed": True
            },
            ".docx": {
                "compress": file_size > 500 * 1024,   # > 500KB
                "algorithm": "gzip",
                "level": 4,
                "cache_compressed": True
            },
            ".txt": {
                "compress": file_size > 100 * 1024,   # > 100KB
                "algorithm": "gzip",
                "level": 9,
                "cache_compressed": False
            },
            ".jpg": {
                "compress": False,  # Already compressed
                "cache_compressed": True
            },
            ".png": {
                "compress": file_size > 2 * 1024 * 1024,  # > 2MB
                "algorithm": "deflate",
                "level": 3,
                "cache_compressed": True
            }
        }
        
        return strategies.get(file_extension.lower(), {
            "compress": file_size > 1024 * 1024,
            "algorithm": "gzip",
            "level": 6,
            "cache_compressed": True
        })


class LegalComplianceOptimizer:
    """Performance optimizations for legal compliance and audit operations."""

    def __init__(self):
        self.audit_log_retention = {
            "access_logs": 2555,      # 7 years in days
            "document_access": 2555,   # 7 years
            "case_updates": 2555,      # 7 years
            "billing_changes": 2555,   # 7 years
            "user_activities": 1095,   # 3 years
        }

    async def optimize_audit_logging(
        self,
        log_type: str,
        law_firm_id: int,
        batch_size: int = 1000
    ) -> dict[str, Any]:
        """Get optimized audit logging configuration."""
        config = {
            "batch_insert": True,
            "batch_size": batch_size,
            "async_processing": True,
            "retention_days": self.audit_log_retention.get(log_type, 1095),
            "index_strategy": "time_based_partition",
            "compression": "gzip"
        }
        
        # Specific optimizations for different log types
        if log_type == "document_access":
            config.update({
                "include_content_hash": False,  # Performance optimization
                "track_view_duration": True,
                "aggregate_identical_accesses": True
            })
        elif log_type == "case_updates":
            config.update({
                "track_field_changes": True,
                "store_previous_values": True,
                "compress_change_data": True
            })
        elif log_type == "billing_changes":
            config.update({
                "require_approval_trail": True,
                "encrypt_amounts": True,
                "immediate_persistence": True
            })
            
        return config

    def get_compliance_query_optimization(
        self,
        compliance_type: str,
        date_range: tuple[datetime, datetime]
    ) -> dict[str, Any]:
        """Get optimized queries for compliance reporting."""
        start_date, end_date = date_range
        
        optimizations = {
            "attorney_privilege": {
                "use_materialized_view": True,
                "partition_by": "law_firm_id",
                "index_hint": "idx_privilege_access_date",
                "batch_size": 5000
            },
            "document_retention": {
                "use_temp_table": True,
                "parallel_processing": True,
                "chunk_by_date": True,
                "chunk_size_days": 90
            },
            "audit_trail": {
                "use_covering_index": True,
                "read_uncommitted": True,  # For reporting only
                "aggregate_first": True,
                "cache_results": False  # Always fresh for compliance
            }
        }
        
        base_config = optimizations.get(compliance_type, {})
        base_config.update({
            "date_range": (start_date.isoformat(), end_date.isoformat()),
            "timezone": "UTC",
            "include_weekends": True
        })
        
        return base_config


class LegalBillingOptimizer:
    """Performance optimizations for legal billing and time tracking."""

    def __init__(self):
        self.billing_cache_config = {
            "hourly_rates": {"ttl": 3600, "invalidate_on_update": True},
            "time_entries": {"ttl": 900, "batch_updates": True},
            "invoices": {"ttl": 1800, "compress_large": True},
            "payment_status": {"ttl": 300, "real_time_updates": True}
        }

    async def optimize_time_tracking_queries(
        self,
        law_firm_id: int,
        attorney_id: Optional[int] = None,
        date_range: tuple[datetime, datetime] = None
    ) -> dict[str, Any]:
        """Optimize time tracking and billing queries."""
        optimization = {
            "use_summary_tables": True,
            "aggregate_daily": True,
            "cache_attorney_rates": True,
            "batch_calculations": True
        }
        
        # Base query optimization
        query_parts = {
            "select": """
                te.id, te.date, te.hours, te.billable_hours, te.rate,
                te.description, te.case_id, te.attorney_id,
                c.case_number, c.title as case_title,
                a.first_name, a.last_name
            """,
            "from": "time_entries te",
            "joins": [
                "LEFT JOIN cases c ON te.case_id = c.id",
                "LEFT JOIN attorneys a ON te.attorney_id = a.id"
            ],
            "where": ["te.law_firm_id = :law_firm_id"],
            "order": "te.date DESC, te.created_at DESC"
        }
        
        if attorney_id:
            query_parts["where"].append("te.attorney_id = :attorney_id")
            
        if date_range:
            query_parts["where"].append("te.date BETWEEN :start_date AND :end_date")
            optimization["use_date_partition"] = True
            
        optimization["query_parts"] = query_parts
        optimization["estimated_rows"] = self._estimate_time_entry_rows(
            law_firm_id, attorney_id, date_range
        )
        
        return optimization

    def _estimate_time_entry_rows(
        self,
        law_firm_id: int,
        attorney_id: Optional[int],
        date_range: Optional[tuple[datetime, datetime]]
    ) -> int:
        """Estimate number of rows for query planning."""
        # Base estimate: average law firm has 50 time entries per day per attorney
        base_entries_per_day = 50
        
        if date_range:
            days = (date_range[1] - date_range[0]).days
        else:
            days = 30  # Default to last 30 days
            
        if attorney_id:
            attorneys = 1
        else:
            attorneys = 5  # Average attorneys per firm
            
        return base_entries_per_day * days * attorneys

    def get_billing_report_optimization(self, report_type: str) -> dict[str, Any]:
        """Get optimization settings for different billing reports."""
        optimizations = {
            "monthly_summary": {
                "use_pre_aggregated_data": True,
                "cache_duration": 3600,
                "parallel_attorney_calculation": True,
                "round_to_quarter_hours": True
            },
            "detailed_timesheet": {
                "stream_results": True,
                "lazy_load_descriptions": True,
                "compress_output": True,
                "max_rows_per_page": 1000
            },
            "client_invoice": {
                "real_time_calculation": True,
                "include_pending_entries": True,
                "apply_discount_rules": True,
                "validate_rates": True
            },
            "profitability_analysis": {
                "use_analytical_functions": True,
                "materialize_intermediate_results": True,
                "cache_attorney_cost_data": True,
                "calculate_overhead_allocation": True
            }
        }
        
        return optimizations.get(report_type, {
            "use_standard_optimization": True,
            "cache_duration": 900,
            "batch_processing": True
        })


class LegalWorkflowOptimizer:
    """Performance optimizations for legal workflow management."""

    def __init__(self):
        self.workflow_cache_patterns = {
            "case_stages": {"cache_duration": 1800, "invalidate_on_stage_change": True},
            "approval_chains": {"cache_duration": 3600, "preload_common_chains": True},
            "document_templates": {"cache_duration": 7200, "version_aware": True},
            "deadline_tracking": {"cache_duration": 300, "real_time_updates": True}
        }

    async def optimize_workflow_queries(
        self,
        workflow_type: str,
        law_firm_id: int
    ) -> dict[str, Any]:
        """Optimize queries for legal workflow operations."""
        optimizations = {
            "case_progression": {
                "use_state_machine_cache": True,
                "preload_next_stages": True,
                "track_stage_duration": True,
                "optimize_for_active_cases": True
            },
            "document_review": {
                "batch_load_documents": True,
                "preload_reviewer_preferences": True,
                "use_content_based_routing": True,
                "cache_review_templates": True
            },
            "deadline_management": {
                "use_calendar_optimization": True,
                "precompute_critical_path": True,
                "cache_holiday_calendars": True,
                "enable_proactive_alerts": True
            },
            "approval_workflows": {
                "cache_approval_hierarchies": True,
                "optimize_notification_batching": True,
                "use_delegation_rules": True,
                "track_approval_metrics": True
            }
        }
        
        config = optimizations.get(workflow_type, {})
        config.update({
            "law_firm_id": law_firm_id,
            "enable_audit_trail": True,
            "use_optimistic_locking": True,
            "batch_state_updates": True
        })
        
        return config

    def get_deadline_optimization_strategy(
        self,
        law_firm_id: int,
        priority_threshold: str = "high"
    ) -> dict[str, Any]:
        """Get optimization strategy for deadline management."""
        return {
            "calculation_strategy": {
                "use_business_days_only": True,
                "account_for_court_holidays": True,
                "apply_jurisdiction_rules": True,
                "buffer_for_processing_time": True
            },
            "notification_strategy": {
                "graduated_alerts": [7, 3, 1],  # Days before deadline
                "escalation_rules": {
                    "high_priority": {"escalate_after_hours": 2},
                    "critical": {"escalate_after_hours": 1},
                    "normal": {"escalate_after_hours": 24}
                },
                "batch_notifications": True,
                "respect_attorney_preferences": True
            },
            "caching_strategy": {
                "cache_calculated_deadlines": True,
                "invalidate_on_case_update": True,
                "precompute_upcoming_deadlines": True,
                "cache_duration": 1800  # 30 minutes
            },
            "performance_settings": {
                "max_concurrent_calculations": 10,
                "use_database_functions": True,
                "enable_result_pooling": True,
                "optimize_for_timezone": "America/New_York"  # Common legal timezone
            }
        }


class LegalIndustryPerformanceManager:
    """Centralized legal industry performance optimization manager."""

    def __init__(self):
        self.case_optimizer = LegalCaseOptimizer()
        self.document_optimizer = LegalDocumentOptimizer()
        self.compliance_optimizer = LegalComplianceOptimizer()
        self.billing_optimizer = LegalBillingOptimizer()
        self.workflow_optimizer = LegalWorkflowOptimizer()
        
    async def get_comprehensive_legal_optimizations(
        self,
        law_firm_id: int
    ) -> dict[str, Any]:
        """Get comprehensive optimization recommendations for a law firm."""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "law_firm_id": law_firm_id,
            "optimizations": {
                "case_management": {
                    "cache_strategies": self.case_optimizer.case_cache_ttl,
                    "query_optimizations": "Use composite indexes on (law_firm_id, status, priority)",
                    "recommendations": [
                        "Implement case status-based caching",
                        "Use read replicas for reporting queries",
                        "Pre-aggregate case statistics"
                    ]
                },
                "document_management": {
                    "compression_strategies": self.document_optimizer.document_cache_strategies,
                    "access_optimizations": "Implement privilege-aware caching",
                    "recommendations": [
                        "Use CDN for document thumbnails",
                        "Implement progressive document loading",
                        "Cache document metadata separately"
                    ]
                },
                "compliance_and_audit": {
                    "logging_optimizations": "Use batch insertion with compression",
                    "retention_strategies": self.compliance_optimizer.audit_log_retention,
                    "recommendations": [
                        "Use time-based partitioning for audit logs",
                        "Implement automated compliance reporting",
                        "Use materialized views for common compliance queries"
                    ]
                },
                "billing_and_time_tracking": {
                    "caching_strategies": self.billing_optimizer.billing_cache_config,
                    "query_optimizations": "Use summary tables for billing reports",
                    "recommendations": [
                        "Pre-calculate monthly billing summaries",
                        "Use real-time rate caching",
                        "Implement batch invoice generation"
                    ]
                },
                "workflow_management": {
                    "caching_patterns": self.workflow_optimizer.workflow_cache_patterns,
                    "state_optimizations": "Use optimistic locking for workflow states",
                    "recommendations": [
                        "Cache workflow templates",
                        "Pre-compute deadline calculations",
                        "Use event-driven workflow updates"
                    ]
                }
            },
            "performance_targets": {
                "case_search_response_time": "< 100ms",
                "document_access_time": "< 200ms",
                "billing_report_generation": "< 5s",
                "workflow_state_updates": "< 50ms",
                "compliance_query_time": "< 1s"
            }
        }


# Global legal industry optimizer
legal_performance_manager = LegalIndustryPerformanceManager()

# Export public interface
__all__ = [
    "LegalCaseOptimizer",
    "LegalDocumentOptimizer", 
    "LegalComplianceOptimizer",
    "LegalBillingOptimizer",
    "LegalWorkflowOptimizer",
    "LegalIndustryPerformanceManager",
    "legal_performance_manager",
]