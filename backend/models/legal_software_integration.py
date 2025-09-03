"""Legal Practice Management Software Integration Models

Comprehensive models for integrating with major legal practice management platforms:
- Clio integration with matter and client synchronization
- MyCase integration with case lifecycle management
- PracticePanther integration with workflow automation
- TimeSolv integration with time tracking and billing
- Universal legal software connector framework
- Court calendar integration with PACER and state systems
- Document management and privilege tracking
- Real-time synchronization and conflict resolution
"""

import uuid
from datetime import UTC, datetime
from enum import Enum
from typing import Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    DECIMAL,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import relationship

from core.database import Base


# Enums for Legal Software Integration
class LegalSoftwareType(str, Enum):
    """Types of legal practice management software"""
    CLIO = "clio"
    MYCASE = "mycase"
    PRACTICE_PANTHER = "practice_panther"  
    TIMESOLV = "timesolv"
    SMOKEBALL = "smokeball"
    ACTIONSTEP = "actionstep"
    ROCKET_MATTER = "rocket_matter"
    LEXIS_NEXIS_TIME_MATTERS = "lexis_nexis_time_matters"
    FILEVINE = "filevine"
    NEEDLES = "needles"
    CUSTOM_API = "custom_api"


class IntegrationStatus(str, Enum):
    """Integration connection status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    PENDING = "pending"
    EXPIRED = "expired"
    SYNCING = "syncing"
    PAUSED = "paused"


class SyncDirection(str, Enum):
    """Data synchronization direction"""
    BIDIRECTIONAL = "bidirectional"
    TO_LEGAL_SOFTWARE = "to_legal_software" 
    FROM_LEGAL_SOFTWARE = "from_legal_software"
    HODOS_MASTER = "hodos_master"
    LEGAL_SOFTWARE_MASTER = "legal_software_master"


class SyncFrequency(str, Enum):
    """Synchronization frequency options"""
    REAL_TIME = "real_time"
    EVERY_5_MINUTES = "every_5_minutes"
    EVERY_15_MINUTES = "every_15_minutes"
    HOURLY = "hourly"
    TWICE_DAILY = "twice_daily"
    DAILY = "daily"
    WEEKLY = "weekly"
    MANUAL = "manual"


class DataType(str, Enum):
    """Types of data that can be synchronized"""
    CLIENTS = "clients"
    MATTERS = "matters"
    CONTACTS = "contacts"
    TIME_ENTRIES = "time_entries"
    INVOICES = "invoices"
    DOCUMENTS = "documents"
    CALENDAR_EVENTS = "calendar_events"
    TASKS = "tasks"
    EXPENSES = "expenses"
    TRUST_ACCOUNTING = "trust_accounting"
    COURT_DATES = "court_dates"
    DEADLINES = "deadlines"
    BILLING_RATES = "billing_rates"
    CASE_NOTES = "case_notes"


class ConflictResolution(str, Enum):
    """How to resolve data conflicts"""
    MANUAL_REVIEW = "manual_review"
    HODOS_WINS = "hodos_wins" 
    LEGAL_SOFTWARE_WINS = "legal_software_wins"
    NEWEST_WINS = "newest_wins"
    MERGE_FIELDS = "merge_fields"
    CREATE_DUPLICATE = "create_duplicate"


class CourtSystem(str, Enum):
    """Court system integrations"""
    PACER_FEDERAL = "pacer_federal"
    STATE_ECOURT = "state_ecourt"
    LOCAL_MUNICIPAL = "local_municipal"
    BANKRUPTCY_COURT = "bankruptcy_court"
    APPELLATE_COURT = "appellate_court"
    ARBITRATION = "arbitration"


# Core Integration Models
class LegalSoftwareIntegration(Base):
    """Main integration configuration for legal practice management software"""
    
    __tablename__ = "legal_software_integrations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    
    # Integration identification
    software_type = Column(String(50), nullable=False)
    integration_name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Connection details
    api_base_url = Column(String(500))
    api_version = Column(String(20), default="v1")
    
    # Authentication configuration
    auth_type = Column(String(50), nullable=False)  # oauth2, api_key, basic_auth, custom
    client_id = Column(String(255))  # Encrypted
    client_secret = Column(String(255))  # Encrypted
    api_key = Column(String(255))  # Encrypted
    username = Column(String(255))  # For basic auth
    password_hash = Column(String(255))  # Encrypted password hash
    
    # OAuth tokens (encrypted in production)
    access_token = Column(Text)
    refresh_token = Column(Text)
    token_expires_at = Column(DateTime)
    scope = Column(String(500))
    
    # Connection status
    status = Column(String(50), default=IntegrationStatus.PENDING)
    last_connection_test = Column(DateTime)
    last_successful_sync = Column(DateTime)
    last_error = Column(Text)
    error_count = Column(Integer, default=0)
    
    # Rate limiting
    rate_limit_per_minute = Column(Integer, default=100)
    rate_limit_per_hour = Column(Integer, default=1000)
    rate_limit_per_day = Column(Integer, default=10000)
    current_requests_this_minute = Column(Integer, default=0)
    current_requests_this_hour = Column(Integer, default=0)
    current_requests_this_day = Column(Integer, default=0)
    last_rate_limit_reset = Column(DateTime, default=func.now)
    
    # Advanced configuration
    custom_headers = Column(JSON)
    custom_params = Column(JSON)
    timeout_seconds = Column(Integer, default=30)
    max_retries = Column(Integer, default=3)
    retry_delay_seconds = Column(Integer, default=5)
    
    # Webhook configuration
    webhook_url = Column(String(500))
    webhook_secret = Column(String(255))  # For webhook verification
    webhook_events = Column(ARRAY(String(100)))
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now)
    updated_at = Column(DateTime, default=func.now, onupdate=func.now)
    created_by = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))
    
    # Relationships
    firm = relationship("LawFirm")
    created_by_user = relationship("FirmUser")
    sync_configurations = relationship(
        "LegalSoftwareSyncConfig",
        back_populates="integration",
        cascade="all, delete-orphan"
    )
    sync_logs = relationship(
        "LegalSoftwareSyncLog", 
        back_populates="integration",
        cascade="all, delete-orphan"
    )
    field_mappings = relationship(
        "LegalSoftwareFieldMapping",
        back_populates="integration", 
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_legal_software_integrations_firm_type", "firm_id", "software_type"),
        Index("ix_legal_software_integrations_status", "status", "is_active"),
        UniqueConstraint("firm_id", "software_type", "integration_name", name="unique_firm_integration"),
    )


class LegalSoftwareSyncConfig(Base):
    """Synchronization configuration for specific data types"""
    
    __tablename__ = "legal_software_sync_configs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    integration_id = Column(UUID(as_uuid=True), ForeignKey("legal_software_integrations.id"), nullable=False)
    
    # Sync configuration
    data_type = Column(String(50), nullable=False)  # clients, matters, time_entries, etc.
    is_enabled = Column(Boolean, default=True)
    sync_direction = Column(String(50), default=SyncDirection.BIDIRECTIONAL)
    sync_frequency = Column(String(50), default=SyncFrequency.HOURLY)
    
    # Conflict resolution
    conflict_resolution = Column(String(50), default=ConflictResolution.MANUAL_REVIEW)
    auto_create_missing = Column(Boolean, default=True)
    auto_update_existing = Column(Boolean, default=True)
    preserve_local_changes = Column(Boolean, default=True)
    
    # Filtering and criteria
    sync_criteria = Column(JSON)  # Filters for what data to sync
    date_range_days = Column(Integer, default=365)  # How far back to sync
    batch_size = Column(Integer, default=100)  # Records per batch
    
    # Advanced options
    custom_mapping_rules = Column(JSON)
    validation_rules = Column(JSON)
    transformation_rules = Column(JSON)
    
    # Status tracking
    last_sync_at = Column(DateTime)
    next_sync_at = Column(DateTime)
    records_synced = Column(Integer, default=0)
    records_failed = Column(Integer, default=0)
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now)
    updated_at = Column(DateTime, default=func.now, onupdate=func.now)
    
    # Relationships
    integration = relationship("LegalSoftwareIntegration", back_populates="sync_configurations")
    
    __table_args__ = (
        Index("ix_legal_sync_configs_integration_type", "integration_id", "data_type"),
        Index("ix_legal_sync_configs_next_sync", "next_sync_at", "is_enabled"),
        UniqueConstraint("integration_id", "data_type", name="unique_integration_data_type"),
    )


class LegalSoftwareFieldMapping(Base):
    """Field mapping between HODOS and legal software systems"""
    
    __tablename__ = "legal_software_field_mappings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    integration_id = Column(UUID(as_uuid=True), ForeignKey("legal_software_integrations.id"), nullable=False)
    
    # Mapping configuration
    data_type = Column(String(50), nullable=False)  # clients, matters, etc.
    hodos_field = Column(String(255), nullable=False)
    legal_software_field = Column(String(255), nullable=False)
    
    # Field transformation
    field_type = Column(String(50))  # string, integer, decimal, date, boolean, json
    is_required = Column(Boolean, default=False)
    is_readonly = Column(Boolean, default=False)
    default_value = Column(String(500))
    
    # Transformation rules
    transformation_function = Column(String(100))  # Function to transform data
    validation_regex = Column(String(500))
    value_mapping = Column(JSON)  # Map values from one system to another
    
    # Sync direction for this specific field
    sync_direction = Column(String(50), default=SyncDirection.BIDIRECTIONAL)
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now)
    updated_at = Column(DateTime, default=func.now, onupdate=func.now)
    
    # Relationships
    integration = relationship("LegalSoftwareIntegration", back_populates="field_mappings")
    
    __table_args__ = (
        Index("ix_legal_field_mappings_integration_type", "integration_id", "data_type"),
        Index("ix_legal_field_mappings_hodos_field", "hodos_field"),
        UniqueConstraint("integration_id", "data_type", "hodos_field", name="unique_field_mapping"),
    )


class LegalSoftwareSyncLog(Base):
    """Detailed logging for synchronization activities"""
    
    __tablename__ = "legal_software_sync_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    integration_id = Column(UUID(as_uuid=True), ForeignKey("legal_software_integrations.id"), nullable=False)
    
    # Sync session information
    sync_session_id = Column(UUID(as_uuid=True), default=uuid.uuid4)
    data_type = Column(String(50), nullable=False)
    operation = Column(String(50), nullable=False)  # create, update, delete, read
    direction = Column(String(50), nullable=False)  # to_legal_software, from_legal_software
    
    # Record information
    hodos_record_id = Column(UUID(as_uuid=True))
    legal_software_record_id = Column(String(255))
    record_data = Column(JSON)
    
    # Status and results
    status = Column(String(50), nullable=False)  # success, error, warning, skipped
    error_message = Column(Text)
    error_details = Column(JSON)
    
    # API call information
    api_endpoint = Column(String(500))
    http_method = Column(String(10))
    request_data = Column(JSON)
    response_data = Column(JSON)
    response_code = Column(Integer)
    duration_ms = Column(Integer)
    
    # Conflict resolution
    conflicts_detected = Column(JSON)
    resolution_applied = Column(String(50))
    resolution_details = Column(JSON)
    
    # Metadata
    created_at = Column(DateTime, default=func.now)
    ip_address = Column(String(45))  # For audit trail
    user_agent = Column(String(500))
    
    # Relationships
    integration = relationship("LegalSoftwareIntegration", back_populates="sync_logs")
    
    __table_args__ = (
        Index("ix_legal_sync_logs_session", "sync_session_id", "created_at"),
        Index("ix_legal_sync_logs_integration_status", "integration_id", "status", "created_at"),
        Index("ix_legal_sync_logs_record", "hodos_record_id", "legal_software_record_id"),
        Index("ix_legal_sync_logs_data_type", "data_type", "operation", "created_at"),
    )


class CourtCalendarIntegration(Base):
    """Integration with court calendar systems and PACER"""
    
    __tablename__ = "court_calendar_integrations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    
    # Court system details
    court_system = Column(String(50), nullable=False)  # pacer_federal, state_ecourt, etc.
    court_name = Column(String(255), nullable=False)
    jurisdiction = Column(String(100))
    court_identifier = Column(String(100))  # PACER court code or state identifier
    
    # API/System connection
    api_base_url = Column(String(500))
    login_url = Column(String(500))
    
    # Authentication
    pacer_login = Column(String(255))  # Encrypted
    pacer_password = Column(String(255))  # Encrypted
    api_key = Column(String(255))  # Encrypted
    certificate_path = Column(String(500))  # For systems requiring certificates
    
    # Integration settings
    auto_sync_enabled = Column(Boolean, default=True)
    sync_frequency = Column(String(50), default=SyncFrequency.TWICE_DAILY)
    look_ahead_days = Column(Integer, default=180)  # How far ahead to sync
    look_back_days = Column(Integer, default=30)  # How far back to sync
    
    # Notification settings
    deadline_alert_days = Column(ARRAY(Integer), default=[30, 14, 7, 3, 1])  # Days before to alert
    notification_recipients = Column(ARRAY(UUID(as_uuid=True)))  # Firm users to notify
    
    # Status and metadata
    status = Column(String(50), default=IntegrationStatus.PENDING)
    last_sync_at = Column(DateTime)
    last_error = Column(Text)
    cases_monitored = Column(Integer, default=0)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now)
    updated_at = Column(DateTime, default=func.now, onupdate=func.now)
    
    # Relationships
    firm = relationship("LawFirm")
    court_cases = relationship(
        "CourtCase",
        back_populates="court_integration",
        cascade="all, delete-orphan"
    )
    calendar_entries = relationship(
        "CourtCalendarEntry",
        back_populates="court_integration",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_court_calendar_integrations_firm", "firm_id", "court_system"),
        Index("ix_court_calendar_integrations_status", "status", "is_active"),
        UniqueConstraint("firm_id", "court_system", "court_identifier", name="unique_firm_court"),
    )


class CourtCase(Base):
    """Court cases being monitored for calendar updates"""
    
    __tablename__ = "court_cases"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    court_integration_id = Column(UUID(as_uuid=True), ForeignKey("court_calendar_integrations.id"), nullable=False)
    matter_id = Column(UUID(as_uuid=True), ForeignKey("matters.id"))
    
    # Case identification
    case_number = Column(String(100), nullable=False)
    case_name = Column(String(500))
    judge_name = Column(String(255))
    
    # Case details
    case_type = Column(String(100))
    filing_date = Column(DateTime)
    status = Column(String(50))
    
    # PACER/Court system IDs
    pacer_case_id = Column(String(100))
    court_system_id = Column(String(100))
    docket_entry_count = Column(Integer, default=0)
    
    # Monitoring settings
    is_monitoring_active = Column(Boolean, default=True)
    monitor_docket_entries = Column(Boolean, default=True)
    monitor_deadlines = Column(Boolean, default=True)
    monitor_hearings = Column(Boolean, default=True)
    
    # Metadata
    last_checked = Column(DateTime)
    created_at = Column(DateTime, default=func.now)
    updated_at = Column(DateTime, default=func.now, onupdate=func.now)
    
    # Relationships
    court_integration = relationship("CourtCalendarIntegration", back_populates="court_cases")
    matter = relationship("Matter")
    calendar_entries = relationship(
        "CourtCalendarEntry",
        back_populates="court_case",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_court_cases_integration", "court_integration_id", "case_number"),
        Index("ix_court_cases_matter", "matter_id"),
        Index("ix_court_cases_monitoring", "is_monitoring_active", "last_checked"),
        UniqueConstraint("court_integration_id", "case_number", name="unique_court_case"),
    )


class CourtCalendarEntry(Base):
    """Individual court calendar entries, hearings, and deadlines"""
    
    __tablename__ = "court_calendar_entries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    court_integration_id = Column(UUID(as_uuid=True), ForeignKey("court_calendar_integrations.id"), nullable=False)
    court_case_id = Column(UUID(as_uuid=True), ForeignKey("court_cases.id"))
    
    # Entry identification
    entry_type = Column(String(50), nullable=False)  # hearing, deadline, filing_due, conference
    title = Column(String(500), nullable=False)
    description = Column(Text)
    
    # Timing
    scheduled_date = Column(DateTime, nullable=False)
    scheduled_time = Column(String(50))  # Time as string to handle "TBD" etc.
    estimated_duration_minutes = Column(Integer)
    
    # Location
    courtroom = Column(String(100))
    judge_name = Column(String(255))
    location_details = Column(Text)
    
    # Entry details
    docket_number = Column(String(100))
    filing_deadline = Column(DateTime)  # For deadline entries
    statute_of_limitations = Column(DateTime)  # Critical deadline tracking
    
    # Status and notifications
    status = Column(String(50), default="scheduled")  # scheduled, completed, cancelled, continued
    is_critical_deadline = Column(Boolean, default=False)
    notification_sent = Column(Boolean, default=False)
    alert_days_before = Column(ARRAY(Integer))
    
    # Integration data
    court_system_entry_id = Column(String(255))
    last_updated_from_court = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=func.now)
    updated_at = Column(DateTime, default=func.now, onupdate=func.now)
    
    # Relationships
    court_integration = relationship("CourtCalendarIntegration", back_populates="calendar_entries")
    court_case = relationship("CourtCase", back_populates="calendar_entries")
    
    __table_args__ = (
        Index("ix_court_calendar_entries_date", "scheduled_date", "entry_type"),
        Index("ix_court_calendar_entries_case", "court_case_id", "scheduled_date"),
        Index("ix_court_calendar_entries_critical", "is_critical_deadline", "scheduled_date"),
        Index("ix_court_calendar_entries_integration", "court_integration_id", "court_system_entry_id"),
        CheckConstraint("scheduled_date > '1900-01-01'", name="valid_scheduled_date"),
    )


class LegalSoftwareDataMap(Base):
    """Master data mapping for universal legal software connector"""
    
    __tablename__ = "legal_software_data_maps"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Software identification
    software_type = Column(String(50), nullable=False)
    software_version = Column(String(20))
    api_version = Column(String(20))
    
    # Data mapping
    data_type = Column(String(50), nullable=False)  # clients, matters, time_entries, etc.
    hodos_schema = Column(JSON, nullable=False)  # HODOS data structure
    software_schema = Column(JSON, nullable=False)  # External software structure
    field_mappings = Column(JSON, nullable=False)  # Field-to-field mappings
    
    # Transformation rules
    transformation_rules = Column(JSON)  # Data transformation logic
    validation_rules = Column(JSON)  # Validation requirements
    default_values = Column(JSON)  # Default values for missing fields
    
    # API configuration
    api_endpoints = Column(JSON)  # CRUD endpoints for this data type
    request_templates = Column(JSON)  # Request templates
    response_parsers = Column(JSON)  # Response parsing rules
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now)
    updated_at = Column(DateTime, default=func.now, onupdate=func.now)
    created_by = Column(String(255))  # Integration developer
    
    __table_args__ = (
        Index("ix_legal_data_maps_software", "software_type", "data_type"),
        Index("ix_legal_data_maps_active", "is_active", "software_type"),
        UniqueConstraint("software_type", "api_version", "data_type", name="unique_software_data_map"),
    )


# Performance optimization indexes
def create_legal_integration_indexes(bind):
    """Create performance indexes for legal software integrations"""
    indexes = [
        # Most common query patterns
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_legal_integrations_firm_active ON legal_software_integrations (firm_id, is_active, status)",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_legal_sync_next_run ON legal_software_sync_configs (next_sync_at, is_enabled) WHERE next_sync_at IS NOT NULL",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_legal_sync_logs_recent ON legal_software_sync_logs (integration_id, created_at DESC) WHERE created_at > NOW() - INTERVAL '30 days'",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_court_calendar_upcoming ON court_calendar_entries (court_integration_id, scheduled_date) WHERE scheduled_date > NOW()",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_court_deadlines_critical ON court_calendar_entries (scheduled_date, is_critical_deadline) WHERE is_critical_deadline = true AND scheduled_date > NOW()",
        
        # Full-text search indexes
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_court_cases_search ON court_cases USING gin(to_tsvector('english', case_number || ' ' || coalesce(case_name,'')))",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_court_calendar_search ON court_calendar_entries USING gin(to_tsvector('english', title || ' ' || coalesce(description,'')))",
        
        # JSON field indexes for configuration searches
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_legal_sync_criteria ON legal_software_sync_configs USING gin(sync_criteria)",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_legal_field_mappings_rules ON legal_software_field_mappings USING gin(value_mapping)",
    ]
    
    for index_sql in indexes:
        try:
            bind.execute(index_sql)
        except Exception as e:
            print(f"Warning: Could not create legal integration index: {e}")