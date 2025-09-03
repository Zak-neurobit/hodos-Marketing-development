#!/bin/bash

# HODOS Marketing Platform - Blue-Green Deployment Script
# Zero-downtime deployments for enterprise law firm platform
# Supports both Docker Swarm and Kubernetes environments

set -euo pipefail
IFS=$'\n\t'

# =============================================================================
# CONFIGURATION
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DEPLOYMENT_TYPE="${DEPLOYMENT_TYPE:-swarm}" # swarm or kubernetes
STACK_NAME="hodos-production"
NAMESPACE="hodos-production"
SERVICE_NAME="hodos-backend"
HEALTH_CHECK_TIMEOUT=300 # 5 minutes
HEALTH_CHECK_INTERVAL=10
ROLLBACK_ON_FAILURE=true

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

log() {
	echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

warn() {
	echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}" >&2
}

error() {
	echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}" >&2
}

fatal() {
	error "$1"
	exit 1
}

# =============================================================================
# DOCKER SWARM BLUE-GREEN DEPLOYMENT
# =============================================================================

swarm_get_current_deployment() {
	# Determine which deployment is currently active
	local blue_replicas=$(docker service inspect ${STACK_NAME}_hodos-backend-blue --format='{{.Spec.Mode.Replicated.Replicas}}' 2>/dev/null || echo "0")
	local green_replicas=$(docker service inspect ${STACK_NAME}_hodos-backend-green --format='{{.Spec.Mode.Replicated.Replicas}}' 2>/dev/null || echo "0")

	if [[ $blue_replicas -gt 0 && $green_replicas -eq 0 ]]; then
		echo "blue"
	elif [[ $green_replicas -gt 0 && $blue_replicas -eq 0 ]]; then
		echo "green"
	elif [[ $blue_replicas -gt 0 && $green_replicas -gt 0 ]]; then
		echo "both"
	else
		echo "none"
	fi
}

swarm_deploy_new_version() {
	local current_deployment=$1
	local new_deployment=$2
	local new_image=$3
	local target_replicas=${4:-6}

	log "Deploying new version to $new_deployment environment..."

	# Update the image and scale up the new deployment
	docker service update \
		--image "$new_image" \
		--replicas "$target_replicas" \
		--update-parallelism 2 \
		--update-delay 30s \
		--update-monitor 60s \
		--update-failure-action rollback \
		--update-max-failure-ratio 0.3 \
		"${STACK_NAME}_hodos-backend-${new_deployment}"

	log "Waiting for $new_deployment deployment to be ready..."
	swarm_wait_for_healthy_deployment "$new_deployment" "$target_replicas"
}

swarm_wait_for_healthy_deployment() {
	local deployment=$1
	local expected_replicas=$2
	local timeout=$HEALTH_CHECK_TIMEOUT
	local interval=$HEALTH_CHECK_INTERVAL

	while [[ $timeout -gt 0 ]]; do
		local running_replicas=$(docker service ls --filter "name=${STACK_NAME}_hodos-backend-${deployment}" --format "{{.Replicas}}" | cut -d'/' -f1)
		local desired_replicas=$(docker service ls --filter "name=${STACK_NAME}_hodos-backend-${deployment}" --format "{{.Replicas}}" | cut -d'/' -f2)

		if [[ $running_replicas == "$desired_replicas" && $running_replicas -eq $expected_replicas ]]; then
			log "$deployment deployment is healthy with $running_replicas/$desired_replicas replicas"

			# Additional health check - test actual HTTP endpoints
			if swarm_test_deployment_health "$deployment"; then
				log "$deployment deployment passed health checks"
				return 0
			else
				warn "$deployment deployment failed health checks, waiting..."
			fi
		else
			log "Waiting for $deployment deployment: $running_replicas/$desired_replicas replicas (target: $expected_replicas)"
		fi

		sleep "$interval"
		timeout=$((timeout - interval))
	done

	error "$deployment deployment failed to become healthy within $HEALTH_CHECK_TIMEOUT seconds"
	return 1
}

swarm_test_deployment_health() {
	local deployment=$1
	local health_checks_passed=0
	local total_checks=5

	log "Testing health of $deployment deployment..."

	# Get service endpoints
	local service_ips=$(docker service ps "${STACK_NAME}_hodos-backend-${deployment}" --filter "desired-state=running" --format "{{.Node}}" | head -3)

	for ip in $service_ips; do
		# Test health endpoint
		if timeout 10 curl -sf "http://${ip}:8001/health" >/dev/null 2>&1; then
			health_checks_passed=$((health_checks_passed + 1))
			log "Health check passed for node: $ip"
		else
			warn "Health check failed for node: $ip"
		fi

		if [[ $health_checks_passed -ge 3 ]]; then
			return 0 # At least 3 nodes are healthy
		fi
	done

	return 1
}

swarm_switch_traffic() {
	local old_deployment=$1
	local new_deployment=$2

	log "Switching traffic from $old_deployment to $new_deployment..."

	# Update HAProxy configuration or load balancer to point to new deployment
	# This would typically update the backend server configuration

	# For now, we'll update the service labels to switch traffic routing
	docker service update \
		--label-add "traefik.enable=false" \
		"${STACK_NAME}_hodos-backend-${old_deployment}" || true

	docker service update \
		--label-add "traefik.enable=true" \
		--label-add "traefik.http.routers.backend-${new_deployment}.rule=Host(\`api.hodos.marketing\`) && PathPrefix(\`/api\`)" \
		--label-add "traefik.http.services.backend-${new_deployment}.loadbalancer.server.port=8001" \
		"${STACK_NAME}_hodos-backend-${new_deployment}"

	# Wait for traffic switch to take effect
	sleep 30

	log "Traffic successfully switched to $new_deployment deployment"
}

swarm_scale_down_old_deployment() {
	local old_deployment=$1

	log "Scaling down old $old_deployment deployment..."

	docker service update \
		--replicas 0 \
		"${STACK_NAME}_hodos-backend-${old_deployment}"

	log "Old $old_deployment deployment scaled down"
}

swarm_rollback_deployment() {
	local failed_deployment=$1
	local stable_deployment=$2

	error "Rolling back failed $failed_deployment deployment to $stable_deployment"

	# Switch traffic back to stable deployment
	swarm_switch_traffic "$failed_deployment" "$stable_deployment"

	# Scale down failed deployment
	swarm_scale_down_old_deployment "$failed_deployment"

	# Ensure stable deployment is properly scaled
	docker service update --replicas 6 "${STACK_NAME}_hodos-backend-${stable_deployment}"

	fatal "Deployment rolled back to $stable_deployment due to health check failures"
}

# =============================================================================
# KUBERNETES BLUE-GREEN DEPLOYMENT
# =============================================================================

k8s_get_current_deployment() {
	# Check which deployment is currently receiving traffic
	local current_target=$(kubectl get service hodos-backend-service -n "$NAMESPACE" -o jsonpath='{.spec.selector.version}' 2>/dev/null || echo "blue")
	echo "$current_target"
}

k8s_deploy_new_version() {
	local current_deployment=$1
	local new_deployment=$2
	local new_image=$3

	log "Deploying new version to $new_deployment environment in Kubernetes..."

	# Update the deployment image
	kubectl set image deployment/hodos-backend-$new_deployment \
		backend="$new_image" \
		-n "$NAMESPACE"

	# Scale up the new deployment
	kubectl scale deployment hodos-backend-$new_deployment \
		--replicas=6 \
		-n "$NAMESPACE"

	log "Waiting for Kubernetes $new_deployment deployment to be ready..."
	kubectl rollout status deployment/hodos-backend-$new_deployment \
		-n "$NAMESPACE" \
		--timeout="${HEALTH_CHECK_TIMEOUT}s"

	# Additional health checks
	k8s_test_deployment_health "$new_deployment"
}

k8s_test_deployment_health() {
	local deployment=$1
	local health_checks_passed=0
	local total_checks=5

	log "Testing health of Kubernetes $deployment deployment..."

	# Get pod IPs
	local pod_ips=$(kubectl get pods -n "$NAMESPACE" -l app=hodos-backend,version="$deployment" -o jsonpath='{.items[*].status.podIP}')

	for ip in $pod_ips; do
		if timeout 10 curl -sf "http://${ip}:8001/health" >/dev/null 2>&1; then
			health_checks_passed=$((health_checks_passed + 1))
			log "Health check passed for pod: $ip"
		else
			warn "Health check failed for pod: $ip"
		fi

		if [[ $health_checks_passed -ge 3 ]]; then
			return 0
		fi
	done

	return 1
}

k8s_switch_traffic() {
	local old_deployment=$1
	local new_deployment=$2

	log "Switching Kubernetes service traffic from $old_deployment to $new_deployment..."

	# Update service selector to point to new deployment
	kubectl patch service hodos-backend-service \
		-n "$NAMESPACE" \
		-p '{"spec":{"selector":{"version":"'$new_deployment'"}}}'

	# Wait for service update to propagate
	sleep 30

	log "Traffic successfully switched to $new_deployment deployment"
}

k8s_scale_down_old_deployment() {
	local old_deployment=$1

	log "Scaling down old Kubernetes $old_deployment deployment..."

	kubectl scale deployment hodos-backend-$old_deployment \
		--replicas=0 \
		-n "$NAMESPACE"

	log "Old $old_deployment deployment scaled down"
}

k8s_rollback_deployment() {
	local failed_deployment=$1
	local stable_deployment=$2

	error "Rolling back failed Kubernetes $failed_deployment deployment to $stable_deployment"

	# Switch traffic back to stable deployment
	k8s_switch_traffic "$failed_deployment" "$stable_deployment"

	# Scale down failed deployment
	k8s_scale_down_old_deployment "$failed_deployment"

	# Ensure stable deployment is properly scaled
	kubectl scale deployment hodos-backend-$stable_deployment \
		--replicas=6 \
		-n "$NAMESPACE"

	fatal "Kubernetes deployment rolled back to $stable_deployment due to health check failures"
}

# =============================================================================
# MAIN DEPLOYMENT LOGIC
# =============================================================================

perform_blue_green_deployment() {
	local new_image=$1

	log "🚀 Starting Blue-Green deployment for HODOS Marketing Platform"
	log "Deployment type: $DEPLOYMENT_TYPE"
	log "New image: $new_image"
	log "============================================================"

	# Determine current deployment environment
	local current_deployment=""
	local new_deployment=""

	if [[ $DEPLOYMENT_TYPE == "swarm" ]]; then
		current_deployment=$(swarm_get_current_deployment)
	else
		current_deployment=$(k8s_get_current_deployment)
	fi

	log "Current active deployment: $current_deployment"

	# Determine target deployment
	if [[ $current_deployment == "blue" ]]; then
		new_deployment="green"
	elif [[ $current_deployment == "green" ]]; then
		new_deployment="blue"
	elif [[ $current_deployment == "none" ]]; then
		new_deployment="blue"
		current_deployment=""
	else
		fatal "Invalid deployment state: $current_deployment"
	fi

	log "Target deployment: $new_deployment"

	# Deploy new version
	if [[ $DEPLOYMENT_TYPE == "swarm" ]]; then
		if ! swarm_deploy_new_version "$current_deployment" "$new_deployment" "$new_image" 6; then
			if [[ $ROLLBACK_ON_FAILURE == "true" && -n $current_deployment ]]; then
				swarm_rollback_deployment "$new_deployment" "$current_deployment"
			else
				fatal "Deployment failed and rollback is disabled"
			fi
		fi
	else
		if ! k8s_deploy_new_version "$current_deployment" "$new_deployment" "$new_image"; then
			if [[ $ROLLBACK_ON_FAILURE == "true" && -n $current_deployment ]]; then
				k8s_rollback_deployment "$new_deployment" "$current_deployment"
			else
				fatal "Deployment failed and rollback is disabled"
			fi
		fi
	fi

	# Switch traffic to new deployment
	if [[ -n $current_deployment ]]; then
		if [[ $DEPLOYMENT_TYPE == "swarm" ]]; then
			swarm_switch_traffic "$current_deployment" "$new_deployment"
		else
			k8s_switch_traffic "$current_deployment" "$new_deployment"
		fi

		# Monitor new deployment under load
		log "Monitoring new deployment under production load for 60 seconds..."
		sleep 60

		# Final health check
		if [[ $DEPLOYMENT_TYPE == "swarm" ]]; then
			if ! swarm_test_deployment_health "$new_deployment"; then
				if [[ $ROLLBACK_ON_FAILURE == "true" ]]; then
					swarm_rollback_deployment "$new_deployment" "$current_deployment"
				else
					fatal "Post-deployment health checks failed"
				fi
			fi
		else
			if ! k8s_test_deployment_health "$new_deployment"; then
				if [[ $ROLLBACK_ON_FAILURE == "true" ]]; then
					k8s_rollback_deployment "$new_deployment" "$current_deployment"
				else
					fatal "Post-deployment health checks failed"
				fi
			fi
		fi

		# Scale down old deployment
		if [[ $DEPLOYMENT_TYPE == "swarm" ]]; then
			swarm_scale_down_old_deployment "$current_deployment"
		else
			k8s_scale_down_old_deployment "$current_deployment"
		fi
	fi

	log "============================================================"
	log "🎉 Blue-Green deployment completed successfully!"
	log "Active deployment: $new_deployment"
	log "New image: $new_image"
	log "============================================================"
}

# =============================================================================
# SCRIPT EXECUTION
# =============================================================================

show_usage() {
	cat <<EOF
Usage: $0 [OPTIONS] <new-image>

Blue-Green deployment script for HODOS Marketing Platform

OPTIONS:
    -t, --type TYPE         Deployment type: 'swarm' or 'kubernetes' (default: swarm)
    -s, --stack NAME        Stack name for Docker Swarm (default: hodos-production)
    -n, --namespace NAME    Namespace for Kubernetes (default: hodos-production)
    --no-rollback          Disable automatic rollback on failure
    --timeout SECONDS      Health check timeout in seconds (default: 300)
    -h, --help             Show this help message

EXAMPLES:
    # Deploy using Docker Swarm
    $0 -t swarm myregistry/hodos-backend:v2.1.0
    
    # Deploy using Kubernetes
    $0 -t kubernetes myregistry/hodos-backend:v2.1.0
    
    # Deploy with custom timeout
    $0 --timeout 600 myregistry/hodos-backend:v2.1.0

EOF
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
	case $1 in
	-t | --type)
		DEPLOYMENT_TYPE="$2"
		shift 2
		;;
	-s | --stack)
		STACK_NAME="$2"
		shift 2
		;;
	-n | --namespace)
		NAMESPACE="$2"
		shift 2
		;;
	--no-rollback)
		ROLLBACK_ON_FAILURE=false
		shift
		;;
	--timeout)
		HEALTH_CHECK_TIMEOUT="$2"
		shift 2
		;;
	-h | --help)
		show_usage
		exit 0
		;;
	-*)
		fatal "Unknown option: $1"
		;;
	*)
		if [[ -z ${NEW_IMAGE:-} ]]; then
			NEW_IMAGE="$1"
		else
			fatal "Too many arguments"
		fi
		shift
		;;
	esac
done

# Validate arguments
if [[ -z ${NEW_IMAGE:-} ]]; then
	error "New image is required"
	show_usage
	exit 1
fi

if [[ $DEPLOYMENT_TYPE != "swarm" && $DEPLOYMENT_TYPE != "kubernetes" ]]; then
	fatal "Deployment type must be 'swarm' or 'kubernetes'"
fi

# Check prerequisites
if [[ $DEPLOYMENT_TYPE == "swarm" ]]; then
	if ! command -v docker &>/dev/null; then
		fatal "Docker is not installed or not in PATH"
	fi

	if ! docker info | grep -q "Swarm: active"; then
		fatal "Docker Swarm is not active"
	fi
else
	if ! command -v kubectl &>/dev/null; then
		fatal "kubectl is not installed or not in PATH"
	fi

	if ! kubectl cluster-info &>/dev/null; then
		fatal "Cannot connect to Kubernetes cluster"
	fi
fi

# Execute deployment
perform_blue_green_deployment "$NEW_IMAGE"
