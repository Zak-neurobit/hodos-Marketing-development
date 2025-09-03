#!/bin/bash

# Redis Sentinel Client Reconfiguration Script
# HODOS Marketing Platform - Enterprise Redis High Availability
# Handles automatic client configuration updates during failover events

set -euo pipefail

# =============================================================================
# CONFIGURATION
# =============================================================================

# SCRIPT_NAME="redis-client-reconfig"  # Used for identification in logs
LOG_FILE="/var/log/redis/client-reconfig.log"
CONFIG_DIR="/opt/hodos/config"
BACKEND_CONFIG_FILE="$CONFIG_DIR/redis-backend.conf"
NGINX_CONFIG_FILE="$CONFIG_DIR/nginx-redis.conf"
HAPROXY_CONFIG_FILE="$CONFIG_DIR/haproxy-redis.conf"

# Application restart commands
BACKEND_RESTART_CMD="docker-compose -f docker-compose.swarm.yml restart hodos-backend-blue hodos-backend-green"
NGINX_RELOAD_CMD="docker-compose -f docker-compose.swarm.yml exec nginx nginx -s reload"
HAPROXY_RELOAD_CMD="docker-compose -f docker-compose.swarm.yml restart haproxy"

# Notification settings
HODOS_API_URL="${HODOS_API_URL:-http://backend:8001}"
ENABLE_NOTIFICATIONS="${ENABLE_CLIENT_RECONFIG_NOTIFICATIONS:-true}"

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
	local timestamp
	timestamp=$(date '+%Y-%m-%d %H:%M:%S')
	echo -e "${GREEN}[$timestamp] [INFO] $message${NC}"
	echo "[$timestamp] [INFO] $message" >>"$LOG_FILE"
}

warn() {
	local message="$1"
	local timestamp
	timestamp=$(date '+%Y-%m-%d %H:%M:%S')
	echo -e "${YELLOW}[$timestamp] [WARN] $message${NC}" >&2
	echo "[$timestamp] [WARN] $message" >>"$LOG_FILE"
}

error() {
	local message="$1"
	local timestamp
	timestamp=$(date '+%Y-%m-%d %H:%M:%S')
	echo -e "${RED}[$timestamp] [ERROR] $message${NC}" >&2
	echo "[$timestamp] [ERROR] $message" >>"$LOG_FILE"
}

# =============================================================================
# CONFIGURATION UPDATE FUNCTIONS
# =============================================================================

update_backend_config() {
	local new_master_ip="$1"
	local new_master_port="$2"

	log "Updating backend Redis configuration: $new_master_ip:$new_master_port"

	# Create configuration directory if it doesn't exist
	mkdir -p "$CONFIG_DIR"

	# Update backend configuration
	cat >"$BACKEND_CONFIG_FILE" <<EOF
# Redis Configuration - Updated by Sentinel
# Generated: $(date -u +%Y-%m-%dT%H:%M:%SZ)

REDIS_HOST=$new_master_ip
REDIS_PORT=$new_master_port
REDIS_URL=redis://:${REDIS_PASSWORD}@$new_master_ip:$new_master_port
REDIS_SENTINEL_HOSTS=${REDIS_SENTINEL_HOSTS:-redis-sentinel:26379}

# Connection pool settings
REDIS_MAX_CONNECTIONS=100
REDIS_CONNECTION_POOL_MAX_CONNECTIONS=50
REDIS_CONNECTION_TIMEOUT=5
REDIS_SOCKET_KEEPALIVE=true
REDIS_SOCKET_KEEPALIVE_OPTIONS={}

# Failover settings
REDIS_RETRY_ON_TIMEOUT=true
REDIS_HEALTH_CHECK_INTERVAL=30
EOF

	log "Backend Redis configuration updated successfully"
}

update_nginx_config() {
	local new_master_ip="$1"
	local new_master_port="$2"

	log "Updating Nginx Redis upstream configuration"

	# Update Nginx upstream configuration for Redis-based sessions
	cat >"$NGINX_CONFIG_FILE" <<EOF
# Nginx Redis Upstream Configuration - Updated by Sentinel
# Generated: $(date -u +%Y-%m-%dT%H:%M:%SZ)

upstream redis_backend {
    server $new_master_ip:$new_master_port max_fails=3 fail_timeout=30s weight=1;
    
    # Backup servers (if needed)
    # server redis-slave-1:6379 backup;
    # server redis-slave-2:6379 backup;
    
    # Connection keepalive
    keepalive 32;
    keepalive_requests 1000;
    keepalive_timeout 60s;
}

# Redis session storage configuration
upstream redis_sessions {
    server $new_master_ip:$new_master_port;
    keepalive 16;
}
EOF

	log "Nginx Redis configuration updated successfully"
}

update_haproxy_config() {
	local new_master_ip="$1"
	local new_master_port="$2"

	log "Updating HAProxy Redis backend configuration"

	# Update HAProxy backend configuration for Redis
	cat >"$HAPROXY_CONFIG_FILE" <<EOF
# HAProxy Redis Backend Configuration - Updated by Sentinel
# Generated: $(date -u +%Y-%m-%dT%H:%M:%SZ)

backend redis_master
    mode tcp
    balance roundrobin
    
    # Health check for Redis
    option tcp-check
    tcp-check connect
    tcp-check send AUTH\ ${REDIS_PASSWORD}\\r\\n
    tcp-check expect string +OK
    tcp-check send PING\\r\\n
    tcp-check expect string +PONG
    tcp-check send QUIT\\r\\n
    tcp-check expect string +OK
    
    # Master server
    server redis-master $new_master_ip:$new_master_port check inter 5s rise 2 fall 3
    
    # Connection settings
    timeout connect 5s
    timeout server 30s
    
    # Logging
    capture request header User-Agent len 64
    capture request header Host len 32

# Redis read-only backend (for read replicas)
backend redis_readonly
    mode tcp
    balance roundrobin
    
    # Include read replicas here
    # server redis-replica-1 redis-read-replica:5433 check
    # server redis-replica-2 redis-read-replica:5434 check
EOF

	log "HAProxy Redis configuration updated successfully"
}

# =============================================================================
# SERVICE RESTART FUNCTIONS
# =============================================================================

restart_backend_services() {
	log "Restarting backend services to apply new Redis configuration"

	# Update environment variables for running containers
	if command -v docker >/dev/null 2>&1; then
		# Update backend containers with new Redis configuration
		local containers
		containers=$(docker ps --format "{{.Names}}" | grep "hodos-backend" || true)

		for container in $containers; do
			if [[ -n $container ]]; then
				log "Updating Redis configuration for container: $container"

				# Send configuration update signal to container
				docker exec "$container" /bin/sh -c "
                    echo 'Redis master changed: $1:$2' > /tmp/redis-failover-notice
                    kill -HUP 1 2>/dev/null || true
                " || warn "Failed to update container: $container"
			fi
		done

		# Restart backend services
		if eval "$BACKEND_RESTART_CMD" >/dev/null 2>&1; then
			log "Backend services restarted successfully"
		else
			error "Failed to restart backend services"
		fi
	else
		warn "Docker not available for service restart"
	fi
}

reload_nginx() {
	log "Reloading Nginx configuration"

	if eval "$NGINX_RELOAD_CMD" >/dev/null 2>&1; then
		log "Nginx configuration reloaded successfully"
	else
		error "Failed to reload Nginx configuration"
	fi
}

reload_haproxy() {
	log "Reloading HAProxy configuration"

	if eval "$HAPROXY_RELOAD_CMD" >/dev/null 2>&1; then
		log "HAProxy configuration reloaded successfully"
	else
		error "Failed to reload HAProxy configuration"
	fi
}

# =============================================================================
# HEALTH CHECK FUNCTIONS
# =============================================================================

test_redis_connectivity() {
	local redis_host="$1"
	local redis_port="$2"

	log "Testing connectivity to new Redis master: $redis_host:$redis_port"

	if command -v redis-cli >/dev/null 2>&1; then
		if redis-cli -h "$redis_host" -p "$redis_port" -a "$REDIS_PASSWORD" ping >/dev/null 2>&1; then
			log "Redis connectivity test passed"
			return 0
		else
			error "Redis connectivity test failed"
			return 1
		fi
	else
		warn "redis-cli not available for connectivity testing"
		return 1
	fi
}

test_backend_redis_connection() {
	log "Testing backend application Redis connection"

	# Test backend Redis connectivity through health endpoint
	if command -v curl >/dev/null 2>&1; then
		if curl -sf "$HODOS_API_URL/health/redis" >/dev/null 2>&1; then
			log "Backend Redis connection test passed"
			return 0
		else
			warn "Backend Redis connection test failed"
			return 1
		fi
	else
		warn "curl not available for backend testing"
		return 1
	fi
}

# =============================================================================
# NOTIFICATION FUNCTIONS
# =============================================================================

send_reconfig_notification() {
	local old_master="$1"
	local new_master="$2"
	local status="$3"

	if [[ $ENABLE_NOTIFICATIONS != "true" ]]; then
		return 0
	fi

	log "Sending client reconfiguration notification"

	local payload
	payload=$(
		cat <<EOF
{
    "source": "redis-client-reconfig",
    "event_type": "redis_client_reconfiguration",
    "severity": "info",
    "title": "Redis Client Reconfiguration $status",
    "description": "Redis clients reconfigured from $old_master to $new_master",
    "details": {
        "old_master": "$old_master",
        "new_master": "$new_master",
        "status": "$status",
        "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
        "hostname": "$(hostname)"
    },
    "tags": [
        "redis",
        "client-reconfig",
        "failover",
        "$status"
    ]
}
EOF
	)

	if curl -X POST \
		-H "Content-Type: application/json" \
		-d "$payload" \
		"$HODOS_API_URL/api/v1/alerts" \
		--max-time 10 \
		--silent >/dev/null 2>&1; then
		log "Client reconfiguration notification sent successfully"
	else
		warn "Failed to send client reconfiguration notification"
	fi
}

# =============================================================================
# MAIN RECONFIGURATION LOGIC
# =============================================================================

perform_client_reconfiguration() {
	local master_name="$1"
	local old_master_ip="$2"
	local old_master_port="$3"
	local new_master_ip="$4"
	local new_master_port="$5"

	local old_master="$old_master_ip:$old_master_port"
	local new_master="$new_master_ip:$new_master_port"

	log "Starting Redis client reconfiguration"
	log "Master: $master_name"
	log "Old master: $old_master"
	log "New master: $new_master"

	# Test connectivity to new master before reconfiguration
	if ! test_redis_connectivity "$new_master_ip" "$new_master_port"; then
		error "Cannot connect to new Redis master. Aborting reconfiguration."
		send_reconfig_notification "$old_master" "$new_master" "failed"
		exit 1
	fi

	# Update configuration files
	log "Updating configuration files..."
	update_backend_config "$new_master_ip" "$new_master_port"
	update_nginx_config "$new_master_ip" "$new_master_port"
	update_haproxy_config "$new_master_ip" "$new_master_port"

	# Restart/reload services
	log "Restarting services with new configuration..."
	restart_backend_services "$new_master_ip" "$new_master_port"
	reload_nginx
	reload_haproxy

	# Wait for services to stabilize
	log "Waiting for services to stabilize..."
	sleep 10

	# Test backend connectivity
	if test_backend_redis_connection; then
		log "Client reconfiguration completed successfully"
		send_reconfig_notification "$old_master" "$new_master" "success"
	else
		error "Backend Redis connection failed after reconfiguration"
		send_reconfig_notification "$old_master" "$new_master" "partial"
		exit 1
	fi

	# Log final status
	log "Redis client reconfiguration completed"
	log "All services now connected to: $new_master"

	# Update audit log
	echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) | CLIENT_RECONFIG | $master_name | $old_master -> $new_master | SUCCESS" >>"$LOG_FILE.audit"
}

# =============================================================================
# SCRIPT EXECUTION
# =============================================================================

# Create log file if it doesn't exist
mkdir -p "$(dirname "$LOG_FILE")"
touch "$LOG_FILE"
touch "$LOG_FILE.audit"

# Parse command line arguments from Redis Sentinel
# Arguments: <master-name> <role> <state> <from-ip> <from-port> <to-ip> <to-port>
if [[ $# -lt 7 ]]; then
	error "Insufficient arguments provided"
	error "Usage: $0 <master-name> <role> <state> <from-ip> <from-port> <to-ip> <to-port>"
	exit 1
fi

MASTER_NAME="$1"
ROLE="$2"      # Should be "master"
STATE="$3"     # Should be "start" or "end"
FROM_IP="$4"   # Old master IP
FROM_PORT="$5" # Old master port
TO_IP="$6"     # New master IP
TO_PORT="$7"   # New master port

# Validate arguments
if [[ -z $MASTER_NAME || -z $ROLE || -z $STATE || -z $FROM_IP || -z $FROM_PORT || -z $TO_IP || -z $TO_PORT ]]; then
	error "One or more required arguments are empty"
	exit 1
fi

# Only process master role changes
if [[ $ROLE != "master" ]]; then
	log "Ignoring non-master role change: $ROLE"
	exit 0
fi

# Only process state changes that require reconfiguration
if [[ $STATE != "start" && $STATE != "end" ]]; then
	log "Ignoring state change: $STATE"
	exit 0
fi

# Log script execution start
log "Redis client reconfiguration script started"
log "Arguments: master=$MASTER_NAME role=$ROLE state=$STATE from=$FROM_IP:$FROM_PORT to=$TO_IP:$TO_PORT"

# Perform client reconfiguration
perform_client_reconfiguration "$MASTER_NAME" "$FROM_IP" "$FROM_PORT" "$TO_IP" "$TO_PORT"

# Log script execution completion
log "Redis client reconfiguration script completed successfully"

exit 0
