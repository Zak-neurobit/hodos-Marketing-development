"""Add comprehensive law firm database schema.

Revision ID: 20250102_add_law_firm_schema
Revises: 20250110_add_gohighlevel_tables
Create Date: 2025-01-02 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "20250102_add_law_firm_schema"
down_revision = "20250110_add_gohighlevel_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create law firm multi-tenant database schema."""
    # Create enums first
    firm_size_enum = postgresql.ENUM(
        "solo",
        "small",
        "medium",
        "large",
        "enterprise",
        name="firmsize",
        create_type=False,
    )
    firm_size_enum.create(op.get_bind(), checkfirst=True)

    practice_area_enum = postgresql.ENUM(
        "personal_injury",
        "family_law",
        "criminal_defense",
        "corporate",
        "real_estate",
        "estate_planning",
        "immigration",
        "employment",
        "bankruptcy",
        "intellectual_property",
        "litigation",
        "tax_law",
        "environmental",
        "healthcare",
        "insurance_defense",
        "workers_compensation",
        "medical_malpractice",
        "class_action",
        "appeals",
        "other",
        name="practicearea",
        create_type=False,
    )
    practice_area_enum.create(op.get_bind(), checkfirst=True)

    matter_status_enum = postgresql.ENUM(
        "prospective",
        "active",
        "pending",
        "on_hold",
        "closed_won",
        "closed_lost",
        "dismissed",
        "settled",
        "referred_out",
        "declined",
        name="matterstatus",
        create_type=False,
    )
    matter_status_enum.create(op.get_bind(), checkfirst=True)

    matter_type_enum = postgresql.ENUM(
        "litigation",
        "transactional",
        "advisory",
        "compliance",
        "investigation",
        "negotiation",
        name="mattertype",
        create_type=False,
    )
    matter_type_enum.create(op.get_bind(), checkfirst=True)

    user_role_enum = postgresql.ENUM(
        "managing_partner",
        "partner",
        "senior_associate",
        "associate",
        "of_counsel",
        "paralegal",
        "legal_assistant",
        "secretary",
        "office_manager",
        "it_admin",
        "billing_admin",
        "marketing_admin",
        "receptionist",
        "intern",
        name="userrole",
        create_type=False,
    )
    user_role_enum.create(op.get_bind(), checkfirst=True)

    client_type_enum = postgresql.ENUM(
        "individual",
        "business",
        "government",
        "non_profit",
        "insurance_company",
        "corporation",
        "partnership",
        "llc",
        "trust",
        "estate",
        name="clienttype",
        create_type=False,
    )
    client_type_enum.create(op.get_bind(), checkfirst=True)

    lead_source_enum = postgresql.ENUM(
        "referral_attorney",
        "referral_client",
        "website",
        "google_ads",
        "facebook_ads",
        "seo",
        "local_seo",
        "directory",
        "yellow_pages",
        "television",
        "radio",
        "print",
        "billboard",
        "networking",
        "cold_call",
        "walk_in",
        "repeat_client",
        "other",
        name="leadsource",
        create_type=False,
    )
    lead_source_enum.create(op.get_bind(), checkfirst=True)

    document_privilege_enum = postgresql.ENUM(
        "attorney_client",
        "work_product",
        "confidential",
        "privileged_confidential",
        "public",
        "restricted",
        name="documentprivilege",
        create_type=False,
    )
    document_privilege_enum.create(op.get_bind(), checkfirst=True)

    billing_type_enum = postgresql.ENUM(
        "hourly",
        "flat_fee",
        "contingency",
        "retainer",
        "hybrid",
        "pro_bono",
        "subscription",
        name="billingtype",
        create_type=False,
    )
    billing_type_enum.create(op.get_bind(), checkfirst=True)

    # Create law_firms table
    op.create_table(
        "law_firms",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False, index=True),
        sa.Column("legal_name", sa.String(255), nullable=False),
        sa.Column("tax_id", sa.String(50)),
        sa.Column("bar_number", sa.String(50)),
        sa.Column("size", firm_size_enum, nullable=False, default="small"),
        sa.Column(
            "practice_areas",
            postgresql.ARRAY(practice_area_enum),
            nullable=False,
        ),
        sa.Column("phone", sa.String(20)),
        sa.Column("email", sa.String(255), index=True),
        sa.Column("website", sa.String(255)),
        sa.Column("subscription_tier", sa.String(50), default="basic"),
        sa.Column("billing_contact_id", postgresql.UUID(as_uuid=True)),
        sa.Column("payment_terms", sa.Integer, default=30),
        sa.Column("data_retention_years", sa.Integer, default=7),
        sa.Column("ethical_wall_enabled", sa.Boolean, default=True),
        sa.Column("conflict_checking_enabled", sa.Boolean, default=True),
        sa.Column("trust_accounting_enabled", sa.Boolean, default=False),
        sa.Column("marketing_budget", sa.DECIMAL(15, 2)),
        sa.Column("preferred_lead_sources", postgresql.ARRAY(lead_source_enum)),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("is_active", sa.Boolean, default=True),
    )

    # Create firm_locations table
    op.create_table(
        "firm_locations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("firm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("is_primary", sa.Boolean, default=False),
        sa.Column("address_line1", sa.String(255), nullable=False),
        sa.Column("address_line2", sa.String(255)),
        sa.Column("city", sa.String(100), nullable=False),
        sa.Column("state", sa.String(50), nullable=False),
        sa.Column("postal_code", sa.String(20), nullable=False),
        sa.Column("country", sa.String(100), default="United States"),
        sa.Column("phone", sa.String(20)),
        sa.Column("fax", sa.String(20)),
        sa.Column("email", sa.String(255)),
        sa.Column("latitude", sa.DECIMAL(10, 8)),
        sa.Column("longitude", sa.DECIMAL(11, 8)),
        sa.Column("timezone", sa.String(50)),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("practice_areas", postgresql.ARRAY(practice_area_enum)),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["firm_id"], ["law_firms.id"]),
    )

    # Create firm_users table
    op.create_table(
        "firm_users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("firm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("location_id", postgresql.UUID(as_uuid=True)),
        sa.Column("email", sa.String(255), nullable=False, index=True),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("middle_name", sa.String(100)),
        sa.Column("suffix", sa.String(20)),
        sa.Column("role", user_role_enum, nullable=False),
        sa.Column("title", sa.String(100)),
        sa.Column("practice_areas", postgresql.ARRAY(practice_area_enum)),
        sa.Column("bar_number", sa.String(50)),
        sa.Column("bar_states", postgresql.ARRAY(sa.String(2))),
        sa.Column("bar_admission_date", sa.Date),
        sa.Column("is_attorney", sa.Boolean, default=False),
        sa.Column("hire_date", sa.Date),
        sa.Column("salary", sa.DECIMAL(12, 2)),
        sa.Column("hourly_rate", sa.DECIMAL(8, 2)),
        sa.Column("billable_hour_target", sa.Integer),
        sa.Column("phone", sa.String(20)),
        sa.Column("mobile", sa.String(20)),
        sa.Column("emergency_contact", sa.JSON),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("last_login", sa.DateTime),
        sa.Column("permissions", sa.JSON),
        sa.Column("can_manage_campaigns", sa.Boolean, default=False),
        sa.Column("can_view_analytics", sa.Boolean, default=False),
        sa.Column("can_approve_marketing_spend", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["firm_id"], ["law_firms.id"]),
        sa.ForeignKeyConstraint(["location_id"], ["firm_locations.id"]),
    )

    # Create legal_campaigns table
    op.create_table(
        "legal_campaigns",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("firm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("campaign_type", sa.String(50), nullable=False),
        sa.Column(
            "practice_areas",
            postgresql.ARRAY(practice_area_enum),
            nullable=False,
        ),
        sa.Column("target_locations", postgresql.ARRAY(sa.String(100))),
        sa.Column("target_demographics", sa.JSON),
        sa.Column("status", sa.String(20), default="draft"),
        sa.Column("start_date", sa.Date),
        sa.Column("end_date", sa.Date),
        sa.Column("total_budget", sa.DECIMAL(12, 2)),
        sa.Column("daily_budget", sa.DECIMAL(10, 2)),
        sa.Column("spent_amount", sa.DECIMAL(12, 2), default=0),
        sa.Column("impressions", sa.Integer, default=0),
        sa.Column("clicks", sa.Integer, default=0),
        sa.Column("leads_generated", sa.Integer, default=0),
        sa.Column("consultations_scheduled", sa.Integer, default=0),
        sa.Column("clients_retained", sa.Integer, default=0),
        sa.Column("cases_signed", sa.Integer, default=0),
        sa.Column("total_case_value", sa.DECIMAL(15, 2), default=0),
        sa.Column("average_case_value", sa.DECIMAL(12, 2), default=0),
        sa.Column("cost_per_case", sa.DECIMAL(10, 2)),
        sa.Column("utm_parameters", sa.JSON),
        sa.Column("tracking_phone", sa.String(20)),
        sa.Column("landing_page_url", sa.String(500)),
        sa.Column("google_ads_campaign_id", sa.String(50)),
        sa.Column("facebook_campaign_id", sa.String(50)),
        sa.Column("platform_data", sa.JSON),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["firm_id"], ["law_firms.id"]),
    )

    # Create clients table
    op.create_table(
        "clients",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("firm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("client_number", sa.String(50), nullable=False),
        sa.Column(
            "client_type",
            client_type_enum,
            nullable=False,
            default="individual",
        ),
        sa.Column("first_name", sa.String(100)),
        sa.Column("last_name", sa.String(100)),
        sa.Column("middle_name", sa.String(100)),
        sa.Column("suffix", sa.String(20)),
        sa.Column("date_of_birth", sa.Date),
        sa.Column("ssn_last_four", sa.String(4)),
        sa.Column("business_name", sa.String(255)),
        sa.Column("business_type", sa.String(50)),
        sa.Column("tax_id", sa.String(50)),
        sa.Column("duns_number", sa.String(20)),
        sa.Column("email", sa.String(255), index=True),
        sa.Column("phone", sa.String(20)),
        sa.Column("mobile", sa.String(20)),
        sa.Column("fax", sa.String(20)),
        sa.Column("preferred_contact", sa.String(20), default="email"),
        sa.Column("address_line1", sa.String(255)),
        sa.Column("address_line2", sa.String(255)),
        sa.Column("city", sa.String(100)),
        sa.Column("state", sa.String(50)),
        sa.Column("postal_code", sa.String(20)),
        sa.Column("country", sa.String(100), default="United States"),
        sa.Column("lead_source", lead_source_enum),
        sa.Column("referral_source", sa.String(255)),
        sa.Column("campaign_id", postgresql.UUID(as_uuid=True)),
        sa.Column("lead_created_date", sa.DateTime),
        sa.Column("first_contact_date", sa.DateTime),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("status_notes", sa.Text),
        sa.Column("estimated_case_value", sa.DECIMAL(15, 2)),
        sa.Column("credit_score", sa.Integer),
        sa.Column("annual_income", sa.DECIMAL(12, 2)),
        sa.Column("language_preference", sa.String(10), default="en"),
        sa.Column("communication_preferences", sa.JSON),
        sa.Column("intake_date", sa.DateTime),
        sa.Column("intake_notes", sa.Text),
        sa.Column("conflict_checked", sa.Boolean, default=False),
        sa.Column("conflict_check_date", sa.DateTime),
        sa.Column("conflict_check_results", sa.JSON),
        sa.Column("utm_source", sa.String(100)),
        sa.Column("utm_medium", sa.String(100)),
        sa.Column("utm_campaign", sa.String(100)),
        sa.Column("utm_content", sa.String(100)),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["firm_id"], ["law_firms.id"]),
        sa.ForeignKeyConstraint(["campaign_id"], ["legal_campaigns.id"]),
    )

    # Create matters table
    op.create_table(
        "matters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("firm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("client_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("matter_number", sa.String(50), nullable=False),
        sa.Column("matter_name", sa.String(255), nullable=False),
        sa.Column("practice_area", practice_area_enum, nullable=False),
        sa.Column("matter_type", matter_type_enum, nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("case_summary", sa.Text),
        sa.Column("status", matter_status_enum, nullable=False, default="prospective"),
        sa.Column("opened_date", sa.Date, nullable=False),
        sa.Column("statute_limitations", sa.Date),
        sa.Column("closed_date", sa.Date),
        sa.Column("estimated_value", sa.DECIMAL(15, 2)),
        sa.Column("actual_value", sa.DECIMAL(15, 2)),
        sa.Column("billing_type", billing_type_enum, nullable=False, default="hourly"),
        sa.Column("contingency_percentage", sa.DECIMAL(5, 2)),
        sa.Column("hourly_rate", sa.DECIMAL(8, 2)),
        sa.Column("flat_fee_amount", sa.DECIMAL(12, 2)),
        sa.Column("retainer_amount", sa.DECIMAL(12, 2)),
        sa.Column("settlement_amount", sa.DECIMAL(15, 2)),
        sa.Column("judgment_amount", sa.DECIMAL(15, 2)),
        sa.Column("fees_collected", sa.DECIMAL(12, 2)),
        sa.Column("costs_incurred", sa.DECIMAL(12, 2)),
        sa.Column("court_name", sa.String(255)),
        sa.Column("court_address", sa.Text),
        sa.Column("case_number", sa.String(100)),
        sa.Column("judge_name", sa.String(255)),
        sa.Column("jurisdiction", sa.String(100)),
        sa.Column("opposing_parties", sa.JSON),
        sa.Column("opposing_counsel", sa.JSON),
        sa.Column("lead_source", lead_source_enum),
        sa.Column("campaign_id", postgresql.UUID(as_uuid=True)),
        sa.Column("estimated_marketing_cost", sa.DECIMAL(10, 2)),
        sa.Column("priority_level", sa.Integer, default=3),
        sa.Column("case_complexity", sa.String(20)),
        sa.Column("estimated_hours", sa.Integer),
        sa.Column("ethical_wall_exempt", sa.Boolean, default=False),
        sa.Column("conflict_waiver_signed", sa.Boolean, default=False),
        sa.Column("internal_notes", sa.Text),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["firm_id"], ["law_firms.id"]),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.ForeignKeyConstraint(["campaign_id"], ["legal_campaigns.id"]),
    )

    # Create matter_attorneys table
    op.create_table(
        "matter_attorneys",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("matter_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("attorney_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", sa.String(50), nullable=False),
        sa.Column("is_primary", sa.Boolean, default=False),
        sa.Column(
            "assigned_date",
            sa.Date,
            nullable=False,
            server_default=sa.func.current_date(),
        ),
        sa.Column("unassigned_date", sa.Date),
        sa.Column("hourly_rate_override", sa.DECIMAL(8, 2)),
        sa.Column("can_make_decisions", sa.Boolean, default=False),
        sa.Column("can_settle", sa.Boolean, default=False),
        sa.Column("can_incur_costs", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["matter_id"], ["matters.id"]),
        sa.ForeignKeyConstraint(["attorney_id"], ["firm_users.id"]),
    )

    # Create time_entries table
    op.create_table(
        "time_entries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("firm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("matter_id", postgresql.UUID(as_uuid=True)),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("entry_date", sa.Date, nullable=False),
        sa.Column("start_time", sa.DateTime),
        sa.Column("end_time", sa.DateTime),
        sa.Column("hours", sa.DECIMAL(4, 2), nullable=False),
        sa.Column("hourly_rate", sa.DECIMAL(8, 2), nullable=False),
        sa.Column("is_billable", sa.Boolean, default=True),
        sa.Column("billed_amount", sa.DECIMAL(10, 2)),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("task_category", sa.String(100)),
        sa.Column("is_approved", sa.Boolean, default=False),
        sa.Column("approved_by", postgresql.UUID(as_uuid=True)),
        sa.Column("approved_date", sa.DateTime),
        sa.Column("invoice_id", postgresql.UUID(as_uuid=True)),
        sa.Column("is_invoiced", sa.Boolean, default=False),
        sa.Column("invoice_date", sa.Date),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["firm_id"], ["law_firms.id"]),
        sa.ForeignKeyConstraint(["matter_id"], ["matters.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["firm_users.id"]),
        sa.ForeignKeyConstraint(["approved_by"], ["firm_users.id"]),
    )

    # Create documents table
    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("firm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("matter_id", postgresql.UUID(as_uuid=True)),
        sa.Column("client_id", postgresql.UUID(as_uuid=True)),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("document_type", sa.String(100)),
        sa.Column("file_path", sa.String(500)),
        sa.Column("file_size", sa.Integer),
        sa.Column("file_extension", sa.String(10)),
        sa.Column("mime_type", sa.String(100)),
        sa.Column("checksum", sa.String(64)),
        sa.Column(
            "privilege_level",
            document_privilege_enum,
            nullable=False,
            default="confidential",
        ),
        sa.Column("is_work_product", sa.Boolean, default=False),
        sa.Column("ethical_wall_restricted", sa.Boolean, default=False),
        sa.Column("restricted_users", postgresql.ARRAY(postgresql.UUID(as_uuid=True))),
        sa.Column("allowed_roles", postgresql.ARRAY(user_role_enum)),
        sa.Column("version", sa.String(20), default="1.0"),
        sa.Column("is_final", sa.Boolean, default=False),
        sa.Column("retention_date", sa.Date),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reviewed_by", postgresql.UUID(as_uuid=True)),
        sa.Column("approved_by", postgresql.UUID(as_uuid=True)),
        sa.Column("document_date", sa.Date),
        sa.Column("received_date", sa.Date),
        sa.Column("served_date", sa.Date),
        sa.Column("deadline_date", sa.Date),
        sa.Column("court_filing_number", sa.String(100)),
        sa.Column("exhibit_number", sa.String(20)),
        sa.Column("tags", postgresql.ARRAY(sa.String(50))),
        sa.Column("practice_area", practice_area_enum),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["firm_id"], ["law_firms.id"]),
        sa.ForeignKeyConstraint(["matter_id"], ["matters.id"]),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.ForeignKeyConstraint(["created_by"], ["firm_users.id"]),
        sa.ForeignKeyConstraint(["reviewed_by"], ["firm_users.id"]),
        sa.ForeignKeyConstraint(["approved_by"], ["firm_users.id"]),
    )

    # Create conflict_checks table
    op.create_table(
        "conflict_checks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("firm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("matter_id", postgresql.UUID(as_uuid=True)),
        sa.Column("client_id", postgresql.UUID(as_uuid=True)),
        sa.Column("check_type", sa.String(50), nullable=False),
        sa.Column("performed_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("check_date", sa.DateTime, server_default=sa.func.now()),
        sa.Column("search_terms", postgresql.ARRAY(sa.String(255))),
        sa.Column("opposing_parties", postgresql.ARRAY(sa.String(255))),
        sa.Column("related_entities", postgresql.ARRAY(sa.String(255))),
        sa.Column("conflicts_found", sa.Boolean, default=False),
        sa.Column("potential_conflicts", sa.JSON),
        sa.Column("resolution_notes", sa.Text),
        sa.Column("status", sa.String(20), default="pending"),
        sa.Column("approved_by", postgresql.UUID(as_uuid=True)),
        sa.Column("approval_date", sa.DateTime),
        sa.Column("waiver_obtained", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["firm_id"], ["law_firms.id"]),
        sa.ForeignKeyConstraint(["matter_id"], ["matters.id"]),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.ForeignKeyConstraint(["performed_by"], ["firm_users.id"]),
        sa.ForeignKeyConstraint(["approved_by"], ["firm_users.id"]),
    )

    # Create ethical_walls table
    op.create_table(
        "ethical_walls",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("firm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("affected_matters", postgresql.ARRAY(postgresql.UUID(as_uuid=True))),
        sa.Column("affected_clients", postgresql.ARRAY(postgresql.UUID(as_uuid=True))),
        sa.Column(
            "restricted_users",
            postgresql.ARRAY(postgresql.UUID(as_uuid=True)),
            nullable=False,
        ),
        sa.Column(
            "wall_administrators",
            postgresql.ARRAY(postgresql.UUID(as_uuid=True)),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date),
        sa.Column("breach_monitoring_enabled", sa.Boolean, default=True),
        sa.Column("access_log_retention_days", sa.Integer, default=2555),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["firm_id"], ["law_firms.id"]),
        sa.ForeignKeyConstraint(["created_by"], ["firm_users.id"]),
    )

    # Create compliance_logs table
    op.create_table(
        "compliance_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("firm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("entity_type", sa.String(50), nullable=False),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True)),
        sa.Column("user_id", postgresql.UUID(as_uuid=True)),
        sa.Column("user_ip_address", sa.String(45)),
        sa.Column("user_agent", sa.String(500)),
        sa.Column("action_performed", sa.String(255), nullable=False),
        sa.Column("before_values", sa.JSON),
        sa.Column("after_values", sa.JSON),
        sa.Column("session_id", sa.String(255)),
        sa.Column("request_id", sa.String(255)),
        sa.Column("requires_retention", sa.Boolean, default=True),
        sa.Column("retention_until", sa.Date),
        sa.Column("is_sensitive", sa.Boolean, default=False),
        sa.Column("timestamp", sa.DateTime, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["firm_id"], ["law_firms.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["firm_users.id"]),
    )

    # Add foreign key constraint for billing_contact_id after firm_users table is created
    op.create_foreign_key(
        "fk_law_firms_billing_contact_id",
        "law_firms",
        "firm_users",
        ["billing_contact_id"],
        ["id"],
    )

    # Create indexes for performance optimization
    _create_indexes()

    # Add constraints
    _add_constraints()


def _create_indexes() -> None:
    """Create performance indexes."""
    # Law firms indexes
    op.create_index(
        "ix_law_firms_practice_areas",
        "law_firms",
        ["practice_areas"],
        postgresql_using="gin",
    )
    op.create_index("ix_law_firms_name_active", "law_firms", ["name", "is_active"])

    # Firm locations indexes
    op.create_index(
        "ix_firm_locations_firm_active",
        "firm_locations",
        ["firm_id", "is_active"],
    )
    op.create_index(
        "ix_firm_locations_geo", "firm_locations", ["latitude", "longitude"]
    )
    op.create_index(
        "ix_firm_locations_practice_areas",
        "firm_locations",
        ["practice_areas"],
        postgresql_using="gin",
    )

    # Firm users indexes
    op.create_index("ix_firm_users_firm_role", "firm_users", ["firm_id", "role"])
    op.create_index("ix_firm_users_email_active", "firm_users", ["email", "is_active"])
    op.create_index(
        "ix_firm_users_bar_states",
        "firm_users",
        ["bar_states"],
        postgresql_using="gin",
    )
    op.create_index(
        "ix_firm_users_practice_areas",
        "firm_users",
        ["practice_areas"],
        postgresql_using="gin",
    )

    # Clients indexes
    op.create_index("ix_clients_firm_active", "clients", ["firm_id", "is_active"])
    op.create_index("ix_clients_client_number", "clients", ["firm_id", "client_number"])
    op.create_index(
        "ix_clients_lead_source",
        "clients",
        ["lead_source", "lead_created_date"],
    )
    op.create_index("ix_clients_campaign_id", "clients", ["campaign_id"])

    # Matters indexes
    op.create_index("ix_matters_firm_status", "matters", ["firm_id", "status"])
    op.create_index(
        "ix_matters_practice_area",
        "matters",
        ["practice_area", "opened_date"],
    )
    op.create_index("ix_matters_client_id", "matters", ["client_id"])
    op.create_index("ix_matters_campaign_id", "matters", ["campaign_id"])
    op.create_index(
        "ix_matters_statute_limitations",
        "matters",
        ["statute_limitations"],
    )
    op.create_index("ix_matters_matter_number", "matters", ["firm_id", "matter_number"])

    # Matter attorneys indexes
    op.create_index("ix_matter_attorneys_matter_id", "matter_attorneys", ["matter_id"])
    op.create_index(
        "ix_matter_attorneys_attorney_id",
        "matter_attorneys",
        ["attorney_id"],
    )

    # Time entries indexes
    op.create_index(
        "ix_time_entries_matter_date",
        "time_entries",
        ["matter_id", "entry_date"],
    )
    op.create_index(
        "ix_time_entries_user_date", "time_entries", ["user_id", "entry_date"]
    )
    op.create_index(
        "ix_time_entries_firm_billable",
        "time_entries",
        ["firm_id", "is_billable", "entry_date"],
    )
    op.create_index(
        "ix_time_entries_invoice_status",
        "time_entries",
        ["is_invoiced", "invoice_date"],
    )

    # Documents indexes
    op.create_index("ix_documents_matter_id", "documents", ["matter_id"])
    op.create_index("ix_documents_privilege_level", "documents", ["privilege_level"])
    op.create_index("ix_documents_retention_date", "documents", ["retention_date"])
    op.create_index("ix_documents_tags", "documents", ["tags"], postgresql_using="gin")
    op.create_index("ix_documents_firm_type", "documents", ["firm_id", "document_type"])

    # Legal campaigns indexes
    op.create_index(
        "ix_legal_campaigns_firm_status",
        "legal_campaigns",
        ["firm_id", "status"],
    )
    op.create_index(
        "ix_legal_campaigns_practice_areas",
        "legal_campaigns",
        ["practice_areas"],
        postgresql_using="gin",
    )
    op.create_index(
        "ix_legal_campaigns_dates",
        "legal_campaigns",
        ["start_date", "end_date"],
    )

    # Conflict checks indexes
    op.create_index(
        "ix_conflict_checks_firm_date",
        "conflict_checks",
        ["firm_id", "check_date"],
    )
    op.create_index("ix_conflict_checks_matter_id", "conflict_checks", ["matter_id"])
    op.create_index("ix_conflict_checks_status", "conflict_checks", ["status"])
    op.create_index(
        "ix_conflict_checks_search_terms",
        "conflict_checks",
        ["search_terms"],
        postgresql_using="gin",
    )

    # Ethical walls indexes
    op.create_index(
        "ix_ethical_walls_firm_active",
        "ethical_walls",
        ["firm_id", "is_active"],
    )
    op.create_index(
        "ix_ethical_walls_restricted_users",
        "ethical_walls",
        ["restricted_users"],
        postgresql_using="gin",
    )
    op.create_index(
        "ix_ethical_walls_affected_matters",
        "ethical_walls",
        ["affected_matters"],
        postgresql_using="gin",
    )

    # Compliance logs indexes
    op.create_index(
        "ix_compliance_logs_firm_timestamp",
        "compliance_logs",
        ["firm_id", "timestamp"],
    )
    op.create_index(
        "ix_compliance_logs_user_timestamp", "compliance_logs", ["user_id", "timestamp"]
    )
    op.create_index(
        "ix_compliance_logs_entity",
        "compliance_logs",
        ["entity_type", "entity_id"],
    )
    op.create_index("ix_compliance_logs_event_type", "compliance_logs", ["event_type"])
    op.create_index(
        "ix_compliance_logs_retention",
        "compliance_logs",
        ["retention_until"],
    )

    # Performance indexes for common queries
    op.execute(
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_matters_performance ON matters (firm_id, status, practice_area, opened_date DESC)",
    )
    op.execute(
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clients_conversion ON clients (firm_id, lead_source, lead_created_date, campaign_id)"
    )
    op.execute(
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_time_entries_billing ON time_entries (matter_id, is_billable, entry_date DESC)",
    )
    op.execute(
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_documents_security ON documents (firm_id, privilege_level, ethical_wall_restricted)"
    )

    # Full-text search indexes
    op.execute(
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clients_search ON clients USING gin(to_tsvector('english', coalesce(first_name,'') || ' ' || coalesce(last_name,'') || ' ' || coalesce(business_name,'')))",
    )
    op.execute(
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_matters_search ON matters USING gin(to_tsvector('english', matter_name || ' ' || coalesce(description,'')))"
    )

    # Partial indexes for active records
    op.execute(
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_active_matters ON matters (firm_id, practice_area) WHERE status IN ('active', 'pending')",
    )
    op.execute(
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_active_clients ON clients (firm_id, client_type) WHERE is_active = true"
    )

    # Campaign performance indexes
    op.execute(
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_campaign_performance ON legal_campaigns (firm_id, status, start_date DESC) WHERE status = 'active'",
    )
    op.execute(
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_campaign_roi ON legal_campaigns (firm_id, total_case_value DESC) WHERE total_case_value IS NOT NULL"
    )


def _add_constraints() -> None:
    """Add database constraints."""
    # Law firms constraints
    op.create_check_constraint(
        "valid_retention_years",
        "law_firms",
        "data_retention_years >= 1 AND data_retention_years <= 50",
    )

    # Firm locations unique constraint
    op.create_unique_constraint(
        "unique_firm_location_name",
        "firm_locations",
        ["firm_id", "name"],
    )

    # Firm users unique constraint
    op.create_unique_constraint(
        "unique_firm_user_email",
        "firm_users",
        ["firm_id", "email"],
    )

    # Clients unique constraint
    op.create_unique_constraint(
        "unique_firm_client_number",
        "clients",
        ["firm_id", "client_number"],
    )

    # Matters constraints
    op.create_unique_constraint(
        "unique_firm_matter_number",
        "matters",
        ["firm_id", "matter_number"],
    )
    op.create_check_constraint(
        "valid_priority_level", "matters", "priority_level >= 1 AND priority_level <= 5"
    )
    op.create_check_constraint(
        "valid_contingency",
        "matters",
        "contingency_percentage IS NULL OR (contingency_percentage >= 0 AND contingency_percentage <= 100)",
    )

    # Matter attorneys unique constraint
    op.create_unique_constraint(
        "unique_matter_attorney",
        "matter_attorneys",
        ["matter_id", "attorney_id"],
    )

    # Time entries constraints
    op.create_check_constraint(
        "valid_hours",
        "time_entries",
        "hours > 0 AND hours <= 24",
    )
    op.create_check_constraint("valid_rate", "time_entries", "hourly_rate >= 0")

    # Legal campaigns constraints
    op.create_check_constraint(
        "valid_total_budget",
        "legal_campaigns",
        "total_budget >= 0",
    )
    op.create_check_constraint(
        "valid_daily_budget", "legal_campaigns", "daily_budget >= 0"
    )


def downgrade() -> None:
    """Drop law firm database schema."""
    # Drop tables in reverse order due to foreign key constraints
    op.drop_table("compliance_logs")
    op.drop_table("ethical_walls")
    op.drop_table("conflict_checks")
    op.drop_table("documents")
    op.drop_table("time_entries")
    op.drop_table("matter_attorneys")
    op.drop_table("matters")
    op.drop_table("clients")
    op.drop_table("legal_campaigns")
    op.drop_table("firm_users")
    op.drop_table("firm_locations")
    op.drop_table("law_firms")

    # Drop enums
    op.execute("DROP TYPE IF EXISTS billingtype")
    op.execute("DROP TYPE IF EXISTS documentprivilege")
    op.execute("DROP TYPE IF EXISTS leadsource")
    op.execute("DROP TYPE IF EXISTS clienttype")
    op.execute("DROP TYPE IF EXISTS userrole")
    op.execute("DROP TYPE IF EXISTS mattertype")
    op.execute("DROP TYPE IF EXISTS matterstatus")
    op.execute("DROP TYPE IF EXISTS practicearea")
    op.execute("DROP TYPE IF EXISTS firmsize")
