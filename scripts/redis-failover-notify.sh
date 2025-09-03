#!/bin/bash

# Redis Sentinel Failover Notification Script
# HODOS Marketing Platform - Enterprise Redis High Availability
# Handles automatic notifications during Redis failover events

set -euo pipefail

# =============================================================================
# CONFIGURATION
# =============================================================================

SCRIPT_NAME="redis-failover-notify"
LOG_FILE="/var/log/redis/failover-notifications.log"
ALERT_API_URL="${HODOS_ALERT_API_URL:-http://backend:8001/api/v1/alerts}"
SLACK_WEBHOOK_URL="${SLACK_WEBHOOK_URL:-}"
EMAIL_RECIPIENTS="${ALERT_EMAIL_RECIPIENTS:-ops@hodos.marketing}"
REDIS_CLUSTER_NAME="hodos-redis-cluster"

# Notification channels
ENABLE_SLACK="${ENABLE_SLACK_ALERTS:-true}"
ENABLE_EMAIL="${ENABLE_EMAIL_ALERTS:-true}"
ENABLE_API="${ENABLE_API_ALERTS:-true}"
ENABLE_PAGERDUTY="${ENABLE_PAGERDUTY_ALERTS:-false}"

# Colors for console output
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m'

# =============================================================================
# LOGGING FUNCTIONS
# =============================================================================

log() {
    local message="$1"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${GREEN}[$timestamp] [INFO] $message${NC}"
    echo "[$timestamp] [INFO] $message" >> "$LOG_FILE"
}

warn() {
    local message="$1"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${YELLOW}[$timestamp] [WARN] $message${NC}" >&2
    echo "[$timestamp] [WARN] $message" >> "$LOG_FILE"
}

error() {
    local message="$1"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${RED}[$timestamp] [ERROR] $message${NC}" >&2
    echo "[$timestamp] [ERROR] $message" >> "$LOG_FILE"
}

# =============================================================================
# NOTIFICATION FUNCTIONS
# =============================================================================

send_slack_notification() {
    local event_type="$1"
    local master_name="$2"
    local master_ip="$3"
    local master_port="$4"
    local message="$5"
    
    if [[ "$ENABLE_SLACK" != "true" || -z "$SLACK_WEBHOOK_URL" ]]; then
        return 0
    fi
    
    local color="warning"
    local emoji=":warning:"
    
    case "$event_type" in
        "master-down")
            color="danger"
            emoji=":red_circle:"
            ;;
        "failover")
            color="warning" 
            emoji=":arrows_counterclockwise:"
            ;;
        "master-up"|"failover-end")
            color="good"
            emoji=":green_circle:"
            ;;
    esac
    
    local payload=$(cat <<EOF
{
    "channel": "#hodos-alerts",
    "username": "HODOS Redis Sentinel",
    "icon_emoji": "$emoji",
    "attachments": [
        {
            "color": "$color",
            "title": "Redis Failover Event - $REDIS_CLUSTER_NAME",
            "fields": [
                {
                    "title": "Event Type",
                    "value": "$event_type",
                    "short": true
                },
                {
                    "title": "Master",
                    "value": "$master_name",
                    "short": true
                },
                {
                    "title": "Address",
                    "value": "$master_ip:$master_port",
                    "short": true
                },
                {
                    "title": "Timestamp",
                    "value": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
                    "short": true
                },
                {
                    "title": "Message",
                    "value": "$message",
                    "short": false
                }
            ],
            "footer": "HODOS Marketing Platform",
            "ts": $(date +%s)
        }
    ]
}
EOF
    )
    
    if curl -X POST -H 'Content-type: application/json' \
        --data "$payload" \
        "$SLACK_WEBHOOK_URL" \
        --max-time 10 \
        --silent > /dev/null 2>&1; then
        log "Slack notification sent successfully"
    else
        error "Failed to send Slack notification"
    fi
}

send_email_notification() {
    local event_type="$1"
    local master_name="$2" 
    local master_ip="$3"
    local master_port="$4"
    local message="$5"
    
    if [[ "$ENABLE_EMAIL" != "true" ]]; then
        return 0
    fi
    
    local subject="[HODOS] Redis Failover Event: $event_type - $master_name"
    local priority="High"
    
    if [[ "$event_type" == "master-up" || "$event_type" == "failover-end" ]]; then
        priority="Normal"
    fi
    
    local email_body=$(cat <<EOF
HODOS Marketing Platform - Redis Failover Notification

Event Details:
==============
Event Type: $event_type
Master Name: $master_name
Master Address: $master_ip:$master_port
Cluster: $REDIS_CLUSTER_NAME
Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)
Priority: $priority

Message:
========
$message

System Information:
==================
Hostname: $(hostname)
Server IP: $(hostname -I | awk '{print $1}')
Sentinel Process: $(pgrep -f redis-sentinel || echo "Not found")

Recommended Actions:
===================
1. Verify new master is accepting connections
2. Check application connectivity to Redis
3. Monitor replication lag on slaves
4. Review Redis logs for any errors
5. Update monitoring dashboards

This is an automated notification from the HODOS Redis Sentinel system.
For support, contact: $EMAIL_RECIPIENTS

--
HODOS Marketing Platform Operations Team
EOF
    )
    
    # Send email using local mail command or SMTP
    if command -v mail >/dev/null 2>&1; then
        echo "$email_body" | mail -s "$subject" "$EMAIL_RECIPIENTS"
        log "Email notification sent to $EMAIL_RECIPIENTS"
    elif command -v sendmail >/dev/null 2>&1; then
        (
            echo "To: $EMAIL_RECIPIENTS"
            echo "Subject: $subject"
            echo "Priority: $priority"
            echo ""
            echo "$email_body"
        ) | sendmail "$EMAIL_RECIPIENTS"
        log "Email notification sent via sendmail"
    else
        warn "No mail system available for email notifications"
    fi
}

send_api_notification() {
    local event_type="$1"
    local master_name="$2"
    local master_ip="$3" 
    local master_port="$4"
    local message="$5"
    
    if [[ "$ENABLE_API" != "true" ]]; then
        return 0
    fi
    
    local severity="warning"
    case "$event_type" in
        "master-down")
            severity="critical"
            ;;
        "failover")
            severity="high"
            ;;
        "master-up"|"failover-end")
            severity="info"
            ;;
    esac
    
    local payload=$(cat <<EOF
{
    "source": "redis-sentinel",
    "event_type": "redis_failover",
    "severity": "$severity",
    "title": "Redis Failover Event: $event_type",
    "description": "$message",
    "details": {
        "event_type": "$event_type",
        "master_name": "$master_name",
        "master_ip": "$master_ip",
        "master_port": "$master_port",
        "cluster_name": "$REDIS_CLUSTER_NAME",
        "hostname": "$(hostname)",
        "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    },
    "tags": [
        "redis",
        "sentinel", 
        "failover",
        "$event_type",
        "$REDIS_CLUSTER_NAME"
    ]
}
EOF
    )
    
    if curl -X POST \
        -H "Content-Type: application/json" \
        -d "$payload" \
        "$ALERT_API_URL" \
        --max-time 10 \
        --silent > /dev/null 2>&1; then
        log "API notification sent successfully"
    else
        error "Failed to send API notification to $ALERT_API_URL"
    fi
}

send_pagerduty_notification() {
    local event_type="$1"
    local master_name="$2"
    local master_ip="$3"
    local master_port="$4" 
    local message="$5"
    
    if [[ "$ENABLE_PAGERDUTY" != "true" || -z "${PAGERDUTY_ROUTING_KEY:-}" ]]; then
        return 0
    fi
    
    local event_action="trigger"
    local severity="warning"
    
    case "$event_type" in
        "master-down")
            event_action="trigger"
            severity="critical"
            ;;
        "failover")
            event_action="trigger"
            severity="warning"
            ;;
        "master-up"|"failover-end")
            event_action="resolve"
            severity="info"
            ;;
    esac
    
    local dedup_key="redis-failover-$master_name"
    
    local payload=$(cat <<EOF
{
    "routing_key": "$PAGERDUTY_ROUTING_KEY",
    "event_action": "$event_action",
    "dedup_key": "$dedup_key",
    "payload": {
        "summary": "Redis Failover: $event_type - $master_name",
        "source": "$(hostname)",
        "severity": "$severity",
        "component": "redis-sentinel",
        "group": "$REDIS_CLUSTER_NAME",
        "class": "failover",
        "custom_details": {
            "event_type": "$event_type",
            "master_name": "$master_name", 
            "master_address": "$master_ip:$master_port",
            "cluster_name": "$REDIS_CLUSTER_NAME",
            "message": "$message",
            "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
        }
    }
}
EOF
    )
    
    if curl -X POST \
        -H "Content-Type: application/json" \
        -d "$payload" \
        "https://events.pagerduty.com/v2/enqueue" \
        --max-time 10 \
        --silent > /dev/null 2>&1; then
        log "PagerDuty notification sent successfully"
    else
        error "Failed to send PagerDuty notification"
    fi
}

# =============================================================================
# HEALTH CHECK FUNCTIONS
# =============================================================================

check_redis_connectivity() {
    local host="$1"
    local port="$2"
    
    if command -v redis-cli >/dev/null 2>&1; then
        if redis-cli -h "$host" -p "$port" -a "$REDIS_PASSWORD" ping >/dev/null 2>&1; then
            return 0
        fi
    fi
    return 1
}

get_redis_info() {
    local host="$1"
    local port="$2"
    
    if command -v redis-cli >/dev/null 2>&1; then
        redis-cli -h "$host" -p "$port" -a "$REDIS_PASSWORD" info server 2>/dev/null || echo "Unable to get Redis info"
    else
        echo "redis-cli not available"
    fi
}

# =============================================================================
# MAIN EVENT HANDLER
# =============================================================================

handle_failover_event() {
    local event_type="$1"
    local master_name="$2"
    local master_ip="$3"
    local master_port="$4"
    
    log "Processing Redis failover event: $event_type for $master_name ($master_ip:$master_port)"
    
    # Construct detailed message based on event type
    local message=""
    case "$event_type" in
        "+reset-master")
            message="Master $master_name has been reset. All previous state cleared."
            ;;
        "+slave")
            message="New slave detected for master $master_name at $master_ip:$master_port"
            ;;
        "+failover-state-select-slave")
            message="Failover in progress: Selecting new slave for master $master_name"
            ;;
        "+failover-state-send-slaveof-noone")
            message="Failover in progress: Promoting selected slave for master $master_name"
            ;;
        "+failover-end")
            message="Failover completed successfully for master $master_name. New master: $master_ip:$master_port"
            ;;
        "+switch-master")
            message="Master switch completed. New master for $master_name: $master_ip:$master_port"
            ;;
        "+sdown")
            message="Master $master_name is subjectively down (SDOWN). Address: $master_ip:$master_port"
            ;;
        "+odown")
            message="Master $master_name is objectively down (ODOWN). Failover will begin. Address: $master_ip:$master_port"
            ;;
        "-sdown")
            message="Master $master_name is no longer subjectively down. Address: $master_ip:$master_port"
            ;;
        "-odown")
            message="Master $master_name is no longer objectively down. Address: $master_ip:$master_port"
            ;;
        "*")
            message="Generic failover event for master $master_name at $master_ip:$master_port"
            ;;
    esac
    
    # Add connectivity check info
    if check_redis_connectivity "$master_ip" "$master_port"; then
        message="$message [Redis connectivity: OK]"
    else
        message="$message [Redis connectivity: FAILED]"
    fi
    
    # Send notifications through all enabled channels
    log "Sending notifications for event: $event_type"
    
    # Send to different notification channels in parallel
    (send_slack_notification "$event_type" "$master_name" "$master_ip" "$master_port" "$message" &)
    (send_email_notification "$event_type" "$master_name" "$master_ip" "$master_port" "$message" &)
    (send_api_notification "$event_type" "$master_name" "$master_ip" "$master_port" "$message" &)
    (send_pagerduty_notification "$event_type" "$master_name" "$master_ip" "$master_port" "$message" &)
    
    # Wait for all notifications to complete
    wait
    
    log "All notifications sent for event: $event_type"
    
    # Additional logging for audit trail
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) | $event_type | $master_name | $master_ip:$master_port | $message" >> "$LOG_FILE.audit"
}

# =============================================================================
# SCRIPT EXECUTION
# =============================================================================

# Create log file if it doesn't exist
mkdir -p "$(dirname "$LOG_FILE")"
touch "$LOG_FILE"
touch "$LOG_FILE.audit"

# Parse command line arguments from Redis Sentinel
# Arguments: <event-type> <master-name> <master-ip> <master-port>
if [[ $# -lt 4 ]]; then
    error "Insufficient arguments provided"
    error "Usage: $0 <event-type> <master-name> <master-ip> <master-port>"
    exit 1
fi

EVENT_TYPE="$1"
MASTER_NAME="$2" 
MASTER_IP="$3"
MASTER_PORT="$4"

# Validate arguments
if [[ -z "$EVENT_TYPE" || -z "$MASTER_NAME" || -z "$MASTER_IP" || -z "$MASTER_PORT" ]]; then
    error "One or more required arguments are empty"
    exit 1
fi

# Log script execution start
log "Redis failover notification script started"
log "Arguments: event_type=$EVENT_TYPE master_name=$MASTER_NAME master_ip=$MASTER_IP master_port=$MASTER_PORT"

# Handle the failover event
handle_failover_event "$EVENT_TYPE" "$MASTER_NAME" "$MASTER_IP" "$MASTER_PORT"

# Log script execution completion
log "Redis failover notification script completed successfully"

exit 0