# Advanced Audit Logging System Documentation

## Overview

The HODOS Marketing Platform includes a comprehensive audit logging system designed for security, compliance, and debugging. This system tracks all user actions, API calls, security events, and system operations with configurable retention policies and intelligent event classification.

## Features

### Core Capabilities
- **Automatic Request/Response Logging**: All API calls are automatically logged via middleware
- **Event Classification**: Smart categorization of events based on API endpoints and actions
- **Severity Levels**: Events are classified by severity (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- **Retention Policies**: Configurable retention periods based on event severity
- **Performance Tracking**: Duration tracking for all API operations
- **Security Monitoring**: Automatic detection of suspicious activity patterns
- **Compliance Support**: Export capabilities for regulatory compliance
- **Real-time Buffering**: High-performance event buffering with async flushing

### Event Types

The system tracks the following event categories:

#### Authentication Events
- `auth.login`: User login attempts
- `auth.logout`: User logout actions
- `auth.failed`: Failed authentication attempts
- `auth.password_change`: Password modifications
- `auth.mfa_enabled/disabled`: MFA configuration changes

#### User Management
- `user.created/updated/deleted`: User lifecycle events
- `user.role_changed`: Permission modifications
- `user.activated/deactivated`: Account status changes

#### Data Operations
- `data.read/created/updated/deleted`: CRUD operations
- `data.exported/imported`: Bulk data operations

#### Campaign Management
- `campaign.created/updated/deleted`: Campaign lifecycle
- `campaign.started/paused/completed`: Campaign state changes

#### Financial Events
- `payment.processed/failed`: Payment transactions
- `subscription.created/updated/cancelled`: Subscription changes
- `refund.processed`: Refund operations

#### System Events
- `system.config_changed`: Configuration modifications
- `system.error`: System-level errors
- `system.maintenance`: Maintenance operations

## API Endpoints

### Search Audit Events
```http
GET /api/v1/audit/events
```

Query Parameters:
- `workspace_id`: Filter by workspace
- `user_id`: Filter by user
- `event_types[]`: Filter by event types
- `severities[]`: Filter by severity levels
- `start_date`: Start date for search
- `end_date`: End date for search
- `limit`: Maximum results (default: 100, max: 1000)
- `offset`: Pagination offset

### Get Event Statistics
```http
GET /api/v1/audit/statistics
```

Returns aggregated statistics including:
- Event counts by type, severity, and outcome
- Top users and actions
- Error rates and average durations

### Get User Activity
```http
GET /api/v1/audit/user/{user_id}/activity
```

Retrieves detailed activity log for a specific user.

### Detect Suspicious Activity
```http
GET /api/v1/audit/suspicious-activity
```

Analyzes recent events to detect patterns like:
- Multiple failed authentication attempts
- Rate limit abuse
- Unusual access patterns

### Export Audit Log
```http
GET /api/v1/audit/export?format=json|csv
```

Exports audit log data for compliance purposes.

## Implementation Details

### Middleware Integration

The audit middleware automatically logs all requests:

```python
# Automatically applied to all routes
app.add_middleware(AuditMiddleware)
```

### Manual Event Logging

For custom events, use the audit logger directly:

```python
from core.audit_logger import audit_logger, AuditEventType, AuditSeverity

# Log a custom event
await audit_logger.log_event(
    event_type=AuditEventType.DATA_UPDATED,
    action="update_user_profile",
    user_id=str(user.id),
    workspace_id=workspace_id,
    resource_type="user",
    resource_id=str(user.id),
    metadata={
        "fields_updated": ["email", "name"],
        "ip_address": request.client.host
    }
)
```

### Context Manager Usage

For operations with automatic timing:

```python
from core.audit_logger import audit_context, AuditEventType

async with audit_context(
    event_type=AuditEventType.DATA_EXPORTED,
    action="export_campaign_data",
    user_id=str(user.id),
    workspace_id=workspace_id
):
    # Perform export operation
    data = await export_campaigns()
    # Duration is automatically tracked
```

## Storage Architecture

### Redis Storage
- Events are stored in Redis with TTL based on severity
- Indexed by workspace, user, event type, and timestamp
- Buffered writes for high performance

### Database Backup
- Critical events are persisted to PostgreSQL
- Archive table for long-term retention
- Compliance reports stored separately

## Retention Policies

Default retention periods by severity:
- DEBUG: 7 days
- INFO: 30 days
- WARNING: 90 days
- ERROR: 180 days
- CRITICAL: 365 days

## Security Considerations

### Data Sanitization
- Sensitive fields are automatically redacted
- Passwords, tokens, and API keys are never logged
- Credit card and personal data are masked

### Access Control
- Users can only view their own audit events
- Workspace owners can view all workspace events
- Superusers have full access

### Compliance Features
- GDPR-compliant data export
- Configurable retention policies
- Audit trail for audit log access

## Performance Optimization

### Buffering Strategy
- Events are buffered in memory (default: 100 events)
- Automatic flush every 5 seconds
- Critical events are flushed immediately

### Query Optimization
- Redis indexes for fast filtering
- Time-series data structure for efficient range queries
- Pagination for large result sets

## Monitoring and Alerts

### Suspicious Activity Detection
- Configurable thresholds for anomaly detection
- Automatic alerts for security events
- Integration with monitoring systems

### Health Checks
- Buffer size monitoring
- Flush performance metrics
- Storage capacity tracking

## Best Practices

1. **Use Appropriate Event Types**: Choose the most specific event type for accurate classification
2. **Include Metadata**: Add relevant context in metadata fields
3. **Set Correct Severity**: Use severity levels to control retention and alerting
4. **Monitor Performance**: Track audit system metrics to ensure it doesn't impact API performance
5. **Regular Exports**: Schedule regular exports for compliance requirements
6. **Review Suspicious Activity**: Regularly check suspicious activity reports

## Integration with CrewAI

The audit logging system integrates with CrewAI agents to:
- Track agent actions and decisions
- Monitor automated campaign operations
- Audit AI-generated content
- Log optimization decisions

## Troubleshooting

### Common Issues

1. **Missing Events**: Check Redis connection and buffer settings
2. **Performance Impact**: Adjust buffer size and flush interval
3. **Storage Growth**: Review retention policies and cleanup schedules
4. **Export Failures**: Verify workspace permissions and date ranges

### Debug Mode

Enable debug logging for the audit system:
```python
# In settings
AUDIT_DEBUG = True
AUDIT_LOG_LEVEL = "DEBUG"
```

## Future Enhancements

- Elasticsearch integration for advanced search
- Machine learning for anomaly detection
- Real-time alerting via webhooks
- Custom retention policies per workspace
- Blockchain integration for immutable audit trails