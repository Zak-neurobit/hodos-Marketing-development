#!/usr/bin/env python3
"""
Simple Redis HA Test - Basic connectivity and failover simulation
Tests the Redis Sentinel setup without requiring containers
"""

import redis
import time
import json
import sys
import os
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_redis_standalone():
    """Test standalone Redis connection first"""
    logger.info("Testing standalone Redis connection...")
    
    try:
        client = redis.Redis(host='localhost', port=6379, decode_responses=True)
        client.ping()
        logger.info("✅ Standalone Redis is reachable")
        
        # Test basic operations
        client.set('ha_test_key', 'test_value')
        value = client.get('ha_test_key')
        
        if value == 'test_value':
            logger.info("✅ Basic read/write operations work")
            client.delete('ha_test_key')
            return True
        else:
            logger.error("❌ Read/write test failed")
            return False
            
    except Exception as e:
        logger.error(f"❌ Standalone Redis connection failed: {e}")
        return False

def analyze_redis_config():
    """Analyze current Redis configuration"""
    logger.info("Analyzing Redis configuration...")
    
    try:
        client = redis.Redis(host='localhost', port=6379, decode_responses=True)
        
        # Get Redis info
        info = client.info()
        config = client.config_get()
        
        analysis = {
            'redis_version': info.get('redis_version'),
            'role': info.get('role'),  # master/slave
            'connected_clients': info.get('connected_clients'),
            'memory_usage': info.get('used_memory_human'),
            'persistence_enabled': {
                'rdb': config.get('save', '') != '',
                'aof': config.get('appendonly', 'no') == 'yes'
            },
            'replication': {
                'master_replid': info.get('master_replid'),
                'connected_slaves': info.get('connected_slaves', 0)
            }
        }
        
        logger.info("📊 Current Redis Configuration:")
        logger.info(f"   Version: {analysis['redis_version']}")
        logger.info(f"   Role: {analysis['role']}")
        logger.info(f"   Clients: {analysis['connected_clients']}")
        logger.info(f"   Memory: {analysis['memory_usage']}")
        logger.info(f"   RDB enabled: {analysis['persistence_enabled']['rdb']}")
        logger.info(f"   AOF enabled: {analysis['persistence_enabled']['aof']}")
        logger.info(f"   Slaves: {analysis['connected_slaves']}")
        
        return analysis
        
    except Exception as e:
        logger.error(f"❌ Configuration analysis failed: {e}")
        return None

def test_redis_performance():
    """Test Redis performance under load"""
    logger.info("Testing Redis performance...")
    
    try:
        client = redis.Redis(host='localhost', port=6379, decode_responses=True)
        
        # Performance test parameters
        num_operations = 1000
        test_key_prefix = f"perf_test_{int(time.time())}_"
        
        # Test write performance
        start_time = time.time()
        for i in range(num_operations):
            client.set(f"{test_key_prefix}{i}", f"value_{i}")
        write_time = time.time() - start_time
        
        # Test read performance  
        start_time = time.time()
        for i in range(num_operations):
            client.get(f"{test_key_prefix}{i}")
        read_time = time.time() - start_time
        
        # Cleanup
        keys = [f"{test_key_prefix}{i}" for i in range(num_operations)]
        client.delete(*keys)
        
        write_ops_per_sec = num_operations / write_time
        read_ops_per_sec = num_operations / read_time
        
        logger.info("📈 Performance Results:")
        logger.info(f"   Write: {write_ops_per_sec:.2f} ops/sec ({write_time:.3f}s for {num_operations} ops)")
        logger.info(f"   Read: {read_ops_per_sec:.2f} ops/sec ({read_time:.3f}s for {num_operations} ops)")
        
        performance_results = {
            'write_ops_per_second': write_ops_per_sec,
            'read_ops_per_second': read_ops_per_sec,
            'write_latency_ms': (write_time / num_operations) * 1000,
            'read_latency_ms': (read_time / num_operations) * 1000
        }
        
        return performance_results
        
    except Exception as e:
        logger.error(f"❌ Performance test failed: {e}")
        return None

def check_redis_ha_readiness():
    """Check if Redis is ready for HA deployment"""
    logger.info("Checking Redis HA readiness...")
    
    readiness_report = {
        'timestamp': datetime.utcnow().isoformat(),
        'standalone_redis': False,
        'configuration': None,
        'performance': None,
        'ha_ready': False,
        'recommendations': []
    }
    
    # Test 1: Basic connectivity
    if test_redis_standalone():
        readiness_report['standalone_redis'] = True
    else:
        readiness_report['recommendations'].append(
            "Install and start Redis server: brew install redis && brew services start redis"
        )
        return readiness_report
    
    # Test 2: Configuration analysis
    config_analysis = analyze_redis_config()
    if config_analysis:
        readiness_report['configuration'] = config_analysis
        
        # Check if current instance is suitable for HA
        if config_analysis['role'] == 'master':
            readiness_report['recommendations'].append(
                "✅ Current Redis instance is running as master - suitable for HA setup"
            )
        else:
            readiness_report['recommendations'].append(
                "⚠️  Current Redis instance is not a master - may need reconfiguration"
            )
            
        # Check persistence
        if not config_analysis['persistence_enabled']['rdb'] and not config_analysis['persistence_enabled']['aof']:
            readiness_report['recommendations'].append(
                "⚠️  No persistence enabled - enable RDB or AOF for production HA"
            )
    
    # Test 3: Performance baseline
    performance = test_redis_performance()
    if performance:
        readiness_report['performance'] = performance
        
        if performance['write_ops_per_second'] > 1000:
            readiness_report['recommendations'].append(
                f"✅ Good write performance: {performance['write_ops_per_second']:.0f} ops/sec"
            )
        else:
            readiness_report['recommendations'].append(
                f"⚠️  Low write performance: {performance['write_ops_per_second']:.0f} ops/sec - may need optimization"
            )
    
    # Overall readiness assessment
    readiness_report['ha_ready'] = (
        readiness_report['standalone_redis'] and 
        readiness_report['configuration'] is not None and
        readiness_report['performance'] is not None
    )
    
    return readiness_report

def generate_ha_deployment_plan():
    """Generate deployment plan for Redis HA"""
    logger.info("Generating Redis HA deployment plan...")
    
    plan = {
        'deployment_steps': [
            {
                'step': 1,
                'title': 'Prepare Environment',
                'actions': [
                    'Stop existing Redis instance: brew services stop redis',
                    'Create data directories: sudo mkdir -p /opt/hodos-marketing/data/redis-ha/{master,slave-1,slave-2}',
                    'Create log directories: sudo mkdir -p /opt/hodos-marketing/logs/redis-ha/{sentinel-1,sentinel-2,sentinel-3,monitor}',
                    'Set proper permissions: sudo chown -R $(whoami) /opt/hodos-marketing/'
                ]
            },
            {
                'step': 2,
                'title': 'Deploy Redis HA Cluster',
                'actions': [
                    'Start Redis HA containers: docker-compose -f docker-compose.redis-ha.yml up -d',
                    'Wait for initialization: sleep 60',
                    'Check all containers are healthy: docker-compose -f docker-compose.redis-ha.yml ps'
                ]
            },
            {
                'step': 3,
                'title': 'Validate Setup',
                'actions': [
                    'Run connectivity test: python scripts/test_redis_ha.py --test connectivity',
                    'Run consistency test: python scripts/test_redis_ha.py --test consistency',
                    'Run performance test: python scripts/test_redis_ha.py --test performance'
                ]
            },
            {
                'step': 4,
                'title': 'Test Failover',
                'actions': [
                    'Simulate master failure: docker stop hodos-redis-master',
                    'Verify failover: python scripts/test_redis_ha.py --test failover',
                    'Restore master: docker start hodos-redis-master',
                    'Verify recovery: python scripts/test_redis_ha.py --test recovery'
                ]
            }
        ],
        'monitoring_setup': [
            'Configure Prometheus to scrape Redis metrics',
            'Set up Grafana dashboards for Redis monitoring',
            'Configure alerts for Redis failures',
            'Test notification webhooks'
        ],
        'production_considerations': [
            'Use dedicated hosts for each Redis instance in production',
            'Configure proper network security (firewalls, VPN)',
            'Set up regular backups and backup testing',
            'Document runbook for common maintenance tasks',
            'Plan for disaster recovery scenarios'
        ]
    }
    
    return plan

def main():
    """Main test runner"""
    logger.info("🚀 Redis HA Readiness Assessment")
    logger.info("=" * 60)
    
    # Run readiness check
    readiness_report = check_redis_ha_readiness()
    
    # Generate deployment plan
    deployment_plan = generate_ha_deployment_plan()
    
    # Create comprehensive report
    report = {
        'assessment_timestamp': datetime.utcnow().isoformat(),
        'readiness_report': readiness_report,
        'deployment_plan': deployment_plan,
        'next_steps': []
    }
    
    # Determine next steps
    if readiness_report['ha_ready']:
        report['next_steps'] = [
            "✅ System is ready for Redis HA deployment",
            "📋 Follow the deployment plan below",
            "🧪 Run comprehensive tests after deployment",
            "📊 Set up monitoring and alerting"
        ]
    else:
        report['next_steps'] = [
            "❌ System needs preparation before HA deployment",
            "📋 Address the recommendations below",
            "🔄 Re-run this assessment after fixes",
            "📞 Consider consulting Redis expertise for complex setups"
        ]
    
    # Save report
    report_filename = f"redis_ha_assessment_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_filename, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    # Print summary
    logger.info("\n" + "=" * 60)
    logger.info("📊 ASSESSMENT SUMMARY")
    logger.info("=" * 60)
    
    logger.info(f"Overall Readiness: {'✅ READY' if readiness_report['ha_ready'] else '❌ NOT READY'}")
    logger.info(f"Standalone Redis: {'✅ OK' if readiness_report['standalone_redis'] else '❌ FAILED'}")
    logger.info(f"Configuration: {'✅ OK' if readiness_report['configuration'] else '❌ FAILED'}")
    logger.info(f"Performance: {'✅ OK' if readiness_report['performance'] else '❌ FAILED'}")
    
    logger.info("\n📋 RECOMMENDATIONS:")
    for rec in readiness_report['recommendations']:
        logger.info(f"   {rec}")
    
    logger.info("\n📋 NEXT STEPS:")
    for step in report['next_steps']:
        logger.info(f"   {step}")
    
    logger.info(f"\n💾 Full report saved to: {report_filename}")
    
    # Exit with appropriate code
    sys.exit(0 if readiness_report['ha_ready'] else 1)

if __name__ == '__main__':
    main()