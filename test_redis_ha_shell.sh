#!/bin/bash

# Redis HA Test Script - Shell-based testing without Python dependencies
# Tests Redis configuration, performance, and HA readiness

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test counters
TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0

log() {
    echo -e "${BLUE}[$(date +'%H:%M:%S')]${NC} $1"
}

success() {
    echo -e "${GREEN}✅${NC} $1"
    ((TESTS_PASSED++))
}

warning() {
    echo -e "${YELLOW}⚠️${NC} $1"
}

error() {
    echo -e "${RED}❌${NC} $1"
    ((TESTS_FAILED++))
}

test_redis_connectivity() {
    log "Testing Redis connectivity..."
    ((TESTS_RUN++))
    
    if redis-cli ping > /dev/null 2>&1; then
        local redis_info=$(redis-cli info server | grep redis_version | cut -d: -f2 | tr -d '\r')
        success "Redis is reachable (version: $redis_info)"
        return 0
    else
        error "Redis is not reachable"
        return 1
    fi
}

test_redis_config() {
    log "Analyzing Redis configuration..."
    ((TESTS_RUN++))
    
    local role=$(redis-cli info replication | grep "role:" | cut -d: -f2 | tr -d '\r')
    local slaves=$(redis-cli info replication | grep "connected_slaves:" | cut -d: -f2 | tr -d '\r')
    local memory=$(redis-cli info memory | grep "used_memory_human:" | cut -d: -f2 | tr -d '\r')
    local clients=$(redis-cli info clients | grep "connected_clients:" | cut -d: -f2 | tr -d '\r')
    
    echo "📊 Current Redis Configuration:"
    echo "   Role: $role"
    echo "   Connected slaves: $slaves"
    echo "   Memory usage: $memory"
    echo "   Connected clients: $clients"
    
    if [[ "$role" == "master" ]]; then
        success "Redis is configured as master (suitable for HA)"
        return 0
    else
        warning "Redis role is '$role' - may need reconfiguration for HA master"
        return 1
    fi
}

test_redis_performance() {
    log "Testing Redis performance..."
    ((TESTS_RUN++))
    
    local test_key="perf_test_$(date +%s)"
    local num_ops=100
    
    # Test write performance
    log "Running write performance test ($num_ops operations)..."
    local start_time=$(date +%s.%N)
    
    for i in $(seq 1 $num_ops); do
        redis-cli set "${test_key}_${i}" "value_${i}" > /dev/null
    done
    
    local end_time=$(date +%s.%N)
    local write_duration=$(echo "$end_time - $start_time" | bc)
    local write_ops_per_sec=$(echo "scale=2; $num_ops / $write_duration" | bc)
    
    # Test read performance
    log "Running read performance test ($num_ops operations)..."
    start_time=$(date +%s.%N)
    
    for i in $(seq 1 $num_ops); do
        redis-cli get "${test_key}_${i}" > /dev/null
    done
    
    end_time=$(date +%s.%N)
    local read_duration=$(echo "$end_time - $start_time" | bc)
    local read_ops_per_sec=$(echo "scale=2; $num_ops / $read_duration" | bc)
    
    # Cleanup
    redis-cli --eval - 0 <<< "for i=1,$num_ops do redis.call('del', '${test_key}_' .. i) end" > /dev/null || {
        for i in $(seq 1 $num_ops); do
            redis-cli del "${test_key}_${i}" > /dev/null
        done
    }
    
    echo "📈 Performance Results:"
    echo "   Write: ${write_ops_per_sec} ops/sec (${write_duration}s total)"
    echo "   Read: ${read_ops_per_sec} ops/sec (${read_duration}s total)"
    
    local min_performance=50
    if (( $(echo "$write_ops_per_sec > $min_performance" | bc -l) )); then
        success "Performance is acceptable (${write_ops_per_sec} write ops/sec)"
        return 0
    else
        warning "Performance may be low (${write_ops_per_sec} write ops/sec)"
        return 1
    fi
}

test_redis_persistence() {
    log "Testing Redis persistence configuration..."
    ((TESTS_RUN++))
    
    local save_config=$(redis-cli config get save | tail -1)
    local aof_config=$(redis-cli config get appendonly | tail -1)
    
    echo "📀 Persistence Configuration:"
    echo "   RDB snapshots: $save_config"
    echo "   AOF enabled: $aof_config"
    
    if [[ "$save_config" != "" || "$aof_config" == "yes" ]]; then
        success "Persistence is configured"
        return 0
    else
        warning "No persistence configured - data may be lost on restart"
        return 1
    fi
}

test_redis_memory() {
    log "Testing Redis memory configuration..."
    ((TESTS_RUN++))
    
    local maxmemory=$(redis-cli config get maxmemory | tail -1)
    local policy=$(redis-cli config get maxmemory-policy | tail -1)
    local used_memory=$(redis-cli info memory | grep "used_memory:" | cut -d: -f2 | tr -d '\r')
    
    echo "💾 Memory Configuration:"
    echo "   Max memory: ${maxmemory:-unlimited}"
    echo "   Policy: $policy"
    echo "   Used memory: $used_memory bytes"
    
    if [[ "$maxmemory" != "0" ]]; then
        success "Memory limit is configured ($maxmemory bytes)"
        return 0
    else
        warning "No memory limit set - may cause OOM issues"
        return 1
    fi
}

check_redis_ha_config() {
    log "Checking Redis HA configuration files..."
    ((TESTS_RUN++))
    
    local config_dir="docker/redis-sentinel"
    local configs=(
        "redis-master.conf"
        "redis-slave-1.conf" 
        "redis-slave-2.conf"
        "sentinel-1.conf"
        "sentinel-2.conf"
        "sentinel-3.conf"
    )
    
    local missing_configs=()
    
    for config in "${configs[@]}"; do
        if [[ -f "$config_dir/$config" ]]; then
            echo "   ✅ $config"
        else
            echo "   ❌ $config (missing)"
            missing_configs+=("$config")
        fi
    done
    
    if [[ ${#missing_configs[@]} -eq 0 ]]; then
        success "All HA configuration files are present"
        return 0
    else
        error "Missing configuration files: ${missing_configs[*]}"
        return 1
    fi
}

check_docker_compose_config() {
    log "Validating Docker Compose configuration..."
    ((TESTS_RUN++))
    
    if docker-compose -f docker-compose.redis-ha.yml config > /dev/null 2>&1; then
        success "Docker Compose configuration is valid"
        return 0
    else
        error "Docker Compose configuration has errors"
        return 1
    fi
}

test_failover_simulation() {
    log "Simulating Redis failover scenario..."
    ((TESTS_RUN++))
    
    # This is a simplified failover test using redis-cli
    local test_key="failover_test_$(date +%s)"
    local test_value="pre_failover_data"
    
    # Set test data
    redis-cli set "$test_key" "$test_value" > /dev/null
    
    # Verify data exists
    local retrieved_value=$(redis-cli get "$test_key")
    
    if [[ "$retrieved_value" == "$test_value" ]]; then
        success "Data persistence verified before failover"
        
        # Cleanup
        redis-cli del "$test_key" > /dev/null
        
        warning "Manual failover testing requires HA cluster to be running"
        warning "Use 'docker stop hodos-redis-master' to test actual failover"
        return 0
    else
        error "Data persistence test failed"
        return 1
    fi
}

generate_recommendations() {
    log "Generating Redis HA recommendations..."
    
    echo ""
    echo "🎯 REDIS HA DEPLOYMENT RECOMMENDATIONS:"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    
    echo ""
    echo "1. CONFIGURATION READINESS:"
    if [[ $TESTS_FAILED -eq 0 ]]; then
        echo "   ✅ System is ready for Redis HA deployment"
    else
        echo "   ❌ Address the following issues before HA deployment:"
        echo "   - Fix failed tests listed above"
        echo "   - Ensure Redis is properly configured"
        echo "   - Verify all configuration files are present"
    fi
    
    echo ""
    echo "2. DEPLOYMENT STEPS:"
    echo "   a. Stop current Redis instance:"
    echo "      brew services stop redis"
    echo ""
    echo "   b. Create required directories:"
    echo "      sudo mkdir -p /opt/hodos-marketing/data/redis-ha/{master,slave-1,slave-2}"
    echo "      sudo mkdir -p /opt/hodos-marketing/logs/redis-ha/{sentinel-1,sentinel-2,sentinel-3,monitor}"
    echo "      sudo chown -R \$(whoami) /opt/hodos-marketing/"
    echo ""
    echo "   c. Deploy Redis HA cluster:"
    echo "      docker-compose -f docker-compose.redis-ha.yml up -d"
    echo ""
    echo "   d. Validate deployment:"
    echo "      python3 scripts/test_redis_ha.py --test all"
    
    echo ""
    echo "3. FAILOVER TESTING:"
    echo "   a. Test master failure:"
    echo "      docker stop hodos-redis-master"
    echo ""
    echo "   b. Verify sentinel promotion:"
    echo "      redis-cli -p 26379 sentinel masters"
    echo ""
    echo "   c. Test application connectivity:"
    echo "      python3 scripts/test_redis_ha.py --test failover"
    echo ""
    echo "   d. Restore master:"
    echo "      docker start hodos-redis-master"
    
    echo ""
    echo "4. MONITORING SETUP:"
    echo "   - Configure Prometheus Redis exporter"
    echo "   - Set up Grafana dashboards for Redis metrics"
    echo "   - Configure alerting for Redis failures"
    echo "   - Test notification webhooks"
    
    echo ""
    echo "5. PRODUCTION CONSIDERATIONS:"
    echo "   - Use dedicated hosts for each Redis instance"
    echo "   - Configure proper network security"
    echo "   - Set up regular backups"
    echo "   - Document maintenance procedures"
    echo "   - Plan disaster recovery scenarios"
    
    echo ""
    echo "6. ESTIMATED FAILOVER TIMES:"
    echo "   - Detection time: 10-30 seconds"
    echo "   - Election time: 5-15 seconds"
    echo "   - Total failover: 15-45 seconds"
    echo "   - Application reconnect: 5-10 seconds"
}

main() {
    echo "🚀 Redis High Availability Readiness Test"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "Date: $(date)"
    echo "Host: $(hostname)"
    echo ""
    
    # Run all tests
    test_redis_connectivity
    test_redis_config
    test_redis_performance
    test_redis_persistence
    test_redis_memory
    check_redis_ha_config
    check_docker_compose_config
    test_failover_simulation
    
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "📊 TEST SUMMARY:"
    echo "   Tests run: $TESTS_RUN"
    echo "   Tests passed: $TESTS_PASSED"
    echo "   Tests failed: $TESTS_FAILED"
    echo ""
    
    if [[ $TESTS_FAILED -eq 0 ]]; then
        echo -e "${GREEN}🎉 ALL TESTS PASSED - SYSTEM READY FOR HA DEPLOYMENT${NC}"
    else
        echo -e "${RED}⚠️  SOME TESTS FAILED - ADDRESS ISSUES BEFORE HA DEPLOYMENT${NC}"
    fi
    
    # Generate recommendations
    generate_recommendations
    
    # Save report
    local report_file="redis_ha_assessment_$(date +%Y%m%d_%H%M%S).txt"
    {
        echo "Redis HA Assessment Report"
        echo "=========================="
        echo "Date: $(date)"
        echo "Tests run: $TESTS_RUN"
        echo "Tests passed: $TESTS_PASSED" 
        echo "Tests failed: $TESTS_FAILED"
        echo ""
        echo "Status: $([[ $TESTS_FAILED -eq 0 ]] && echo "READY" || echo "NOT READY")"
    } > "$report_file"
    
    echo ""
    echo "💾 Assessment report saved to: $report_file"
    
    # Exit with appropriate code
    exit $([[ $TESTS_FAILED -eq 0 ]] && echo 0 || echo 1)
}

# Check dependencies
if ! command -v redis-cli &> /dev/null; then
    echo -e "${RED}❌ redis-cli is required but not installed${NC}"
    echo "Install with: brew install redis"
    exit 1
fi

if ! command -v bc &> /dev/null; then
    echo -e "${RED}❌ bc is required but not installed${NC}"
    echo "Install with: brew install bc"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ docker-compose is required but not installed${NC}"
    echo "Install with: brew install docker-compose"
    exit 1
fi

# Run main function
main "$@"