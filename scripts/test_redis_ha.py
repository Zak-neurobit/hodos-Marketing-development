#!/usr/bin/env python3
"""
Redis High Availability Testing Suite
Comprehensive testing for Redis Sentinel failover, performance, and consistency
"""

import time
import threading
import statistics
import json
import random
import string
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import asyncio
import concurrent.futures
import redis
from redis.sentinel import Sentinel
from redis.exceptions import ConnectionError, TimeoutError
import logging
import argparse
import sys
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'redis_ha_test_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class RedisHATestSuite:
    """Comprehensive Redis High Availability test suite"""
    
    def __init__(self, 
                 sentinel_hosts: List[str] = None,
                 master_name: str = "hodos-redis-master",
                 password: str = None):
        
        # Default configuration
        if sentinel_hosts is None:
            sentinel_hosts = [
                "redis-sentinel-1:26379",
                "redis-sentinel-2:26380", 
                "redis-sentinel-3:26381"
            ]
        
        # Parse sentinel hosts
        self.sentinel_list = []
        for host_port in sentinel_hosts:
            if ':' in host_port:
                host, port = host_port.split(':')
                self.sentinel_list.append((host, int(port)))
            else:
                self.sentinel_list.append((host_port, 26379))
        
        self.master_name = master_name
        self.password = password or os.getenv('REDIS_PASSWORD')
        
        # Test configuration
        self.test_results = {}
        self.performance_metrics = {
            'latency_samples': [],
            'throughput_samples': [],
            'error_counts': {},
            'failover_times': [],
            'consistency_checks': []
        }
        
        # Initialize connections
        self.sentinel = None
        self.master_client = None
        self.slave_clients = []
        
        self._initialize_connections()
    
    def _initialize_connections(self):
        """Initialize Sentinel and Redis connections"""
        try:
            logger.info("Initializing test connections...")
            
            self.sentinel = Sentinel(
                self.sentinel_list,
                sentinel_kwargs={
                    'password': self.password,
                    'socket_timeout': 5,
                    'socket_connect_timeout': 5
                }
            )
            
            # Get master connection
            self.master_client = self.sentinel.master_for(
                self.master_name,
                password=self.password,
                socket_timeout=5
            )
            
            # Get slave connections
            slaves = self.sentinel.discover_slaves(self.master_name)
            for slave_host, slave_port in slaves:
                try:
                    slave_client = redis.Redis(
                        host=slave_host,
                        port=slave_port,
                        password=self.password,
                        socket_timeout=5
                    )
                    slave_client.ping()  # Test connection
                    self.slave_clients.append(slave_client)
                    logger.info(f"Connected to slave: {slave_host}:{slave_port}")
                except Exception as e:
                    logger.warning(f"Failed to connect to slave {slave_host}:{slave_port}: {e}")
            
            logger.info("Test connections initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize connections: {e}")
            raise
    
    def test_basic_connectivity(self) -> Dict[str, Any]:
        """Test basic connectivity to all Redis instances"""
        logger.info("Testing basic connectivity...")
        
        results = {
            'test_name': 'basic_connectivity',
            'start_time': datetime.utcnow().isoformat(),
            'master_status': 'unknown',
            'slave_status': [],
            'sentinel_status': [],
            'success': False
        }
        
        try:
            # Test master
            start_time = time.time()
            master_ping = self.master_client.ping()
            master_latency = (time.time() - start_time) * 1000
            
            results['master_status'] = {
                'reachable': master_ping,
                'latency_ms': round(master_latency, 2)
            }
            
            # Test slaves
            for i, slave_client in enumerate(self.slave_clients):
                try:
                    start_time = time.time()
                    slave_ping = slave_client.ping()
                    slave_latency = (time.time() - start_time) * 1000
                    
                    results['slave_status'].append({
                        'slave_id': i + 1,
                        'reachable': slave_ping,
                        'latency_ms': round(slave_latency, 2)
                    })
                except Exception as e:
                    results['slave_status'].append({
                        'slave_id': i + 1,
                        'reachable': False,
                        'error': str(e)
                    })
            
            # Test sentinels
            for i, (host, port) in enumerate(self.sentinel_list):
                try:
                    sentinel_client = redis.Redis(host=host, port=port, password=self.password, socket_timeout=3)
                    start_time = time.time()
                    sentinel_ping = sentinel_client.ping()
                    sentinel_latency = (time.time() - start_time) * 1000
                    
                    results['sentinel_status'].append({
                        'sentinel_id': i + 1,
                        'host': host,
                        'port': port,
                        'reachable': sentinel_ping,
                        'latency_ms': round(sentinel_latency, 2)
                    })
                except Exception as e:
                    results['sentinel_status'].append({
                        'sentinel_id': i + 1,
                        'host': host,
                        'port': port,
                        'reachable': False,
                        'error': str(e)
                    })
            
            # Determine overall success
            master_ok = results['master_status'].get('reachable', False)
            slaves_ok = sum(1 for s in results['slave_status'] if s.get('reachable', False)) >= 1
            sentinels_ok = sum(1 for s in results['sentinel_status'] if s.get('reachable', False)) >= 2
            
            results['success'] = master_ok and slaves_ok and sentinels_ok
            results['end_time'] = datetime.utcnow().isoformat()
            
            logger.info(f"Connectivity test completed: {'PASSED' if results['success'] else 'FAILED'}")
            return results
            
        except Exception as e:
            results['error'] = str(e)
            results['end_time'] = datetime.utcnow().isoformat()
            logger.error(f"Connectivity test error: {e}")
            return results
    
    def test_data_consistency(self, test_duration: int = 60) -> Dict[str, Any]:
        """Test data consistency between master and slaves"""
        logger.info(f"Testing data consistency for {test_duration} seconds...")
        
        results = {
            'test_name': 'data_consistency',
            'start_time': datetime.utcnow().isoformat(),
            'test_duration_seconds': test_duration,
            'operations_performed': 0,
            'consistency_checks': 0,
            'consistency_failures': 0,
            'success': False
        }
        
        test_key_prefix = f"ha_test_{int(time.time())}_"
        consistency_errors = []
        
        try:
            end_time = time.time() + test_duration
            operation_count = 0
            
            while time.time() < end_time:
                # Write to master
                test_key = f"{test_key_prefix}{operation_count}"
                test_value = f"test_value_{operation_count}_{random.randint(1000, 9999)}"
                
                self.master_client.set(test_key, test_value, ex=300)  # 5 min expiry
                operation_count += 1
                
                # Wait for replication
                time.sleep(0.1)
                
                # Check consistency on all slaves
                for i, slave_client in enumerate(self.slave_clients):
                    try:
                        slave_value = slave_client.get(test_key)
                        if slave_value is None:
                            consistency_errors.append({
                                'operation': operation_count,
                                'slave_id': i + 1,
                                'error': 'key_not_found',
                                'key': test_key
                            })
                        elif slave_value.decode('utf-8') != test_value:
                            consistency_errors.append({
                                'operation': operation_count,
                                'slave_id': i + 1,
                                'error': 'value_mismatch',
                                'key': test_key,
                                'expected': test_value,
                                'actual': slave_value.decode('utf-8')
                            })
                    except Exception as e:
                        consistency_errors.append({
                            'operation': operation_count,
                            'slave_id': i + 1,
                            'error': 'read_error',
                            'key': test_key,
                            'exception': str(e)
                        })
                
                if operation_count % 10 == 0:
                    logger.info(f"Consistency test: {operation_count} operations, {len(consistency_errors)} errors")
                
                time.sleep(0.5)  # Throttle operations
            
            # Cleanup test keys
            test_keys = [f"{test_key_prefix}{i}" for i in range(operation_count)]
            if test_keys:
                self.master_client.delete(*test_keys)
            
            results.update({
                'operations_performed': operation_count,
                'consistency_checks': operation_count * len(self.slave_clients),
                'consistency_failures': len(consistency_errors),
                'consistency_errors': consistency_errors[:10],  # First 10 errors
                'success': len(consistency_errors) == 0,
                'end_time': datetime.utcnow().isoformat()
            })
            
            logger.info(f"Consistency test completed: {operation_count} operations, "
                       f"{len(consistency_errors)} consistency failures")
            return results
            
        except Exception as e:
            results['error'] = str(e)
            results['end_time'] = datetime.utcnow().isoformat()
            logger.error(f"Consistency test error: {e}")
            return results
    
    def test_failover_simulation(self) -> Dict[str, Any]:
        """Simulate master failover and measure recovery time"""
        logger.info("Testing failover simulation...")
        
        results = {
            'test_name': 'failover_simulation',
            'start_time': datetime.utcnow().isoformat(),
            'original_master': None,
            'new_master': None,
            'failover_time_ms': None,
            'data_loss': False,
            'success': False
        }
        
        try:
            # Get current master info
            original_master = self.sentinel.discover_master(self.master_name)
            results['original_master'] = f"{original_master[0]}:{original_master[1]}"
            
            # Write test data before failover
            test_key = f"failover_test_{int(time.time())}"
            test_value = f"pre_failover_value_{random.randint(1000, 9999)}"
            self.master_client.set(test_key, test_value)
            
            logger.info(f"Current master: {results['original_master']}")
            logger.info("Initiating failover simulation...")
            
            # Simulate master failure by forcing failover
            # Note: In production, this would be done by stopping the master container
            start_failover_time = time.time()
            
            try:
                # Try to force failover through sentinel
                for sentinel_host, sentinel_port in self.sentinel_list:
                    try:
                        sentinel_client = redis.Redis(
                            host=sentinel_host, 
                            port=sentinel_port, 
                            password=self.password
                        )
                        sentinel_client.execute_command(
                            'SENTINEL', 'FAILOVER', self.master_name
                        )
                        break
                    except Exception:
                        continue
                
                # Wait for failover to complete
                max_wait_time = 60  # 60 seconds max
                wait_start = time.time()
                
                while time.time() - wait_start < max_wait_time:
                    try:
                        new_master = self.sentinel.discover_master(self.master_name)
                        new_master_addr = f"{new_master[0]}:{new_master[1]}"
                        
                        if new_master_addr != results['original_master']:
                            failover_time = (time.time() - start_failover_time) * 1000
                            results['new_master'] = new_master_addr
                            results['failover_time_ms'] = round(failover_time, 2)
                            logger.info(f"Failover completed in {failover_time:.2f}ms")
                            logger.info(f"New master: {new_master_addr}")
                            break
                    except Exception:
                        pass
                    
                    time.sleep(0.5)
                
                # Check if failover was successful
                if results['new_master'] is None:
                    results['error'] = 'Failover did not complete within timeout'
                    return results
                
                # Test new master connectivity
                new_master_client = self.sentinel.master_for(
                    self.master_name,
                    password=self.password
                )
                new_master_client.ping()
                
                # Check for data loss
                try:
                    recovered_value = new_master_client.get(test_key)
                    if recovered_value is None or recovered_value.decode('utf-8') != test_value:
                        results['data_loss'] = True
                    else:
                        results['data_loss'] = False
                        # Cleanup
                        new_master_client.delete(test_key)
                except Exception:
                    results['data_loss'] = True
                
                results['success'] = True
                
            except Exception as e:
                results['error'] = f"Failover simulation failed: {e}"
            
            results['end_time'] = datetime.utcnow().isoformat()
            
            logger.info(f"Failover simulation completed: {'PASSED' if results['success'] else 'FAILED'}")
            if results.get('failover_time_ms'):
                self.performance_metrics['failover_times'].append(results['failover_time_ms'])
            
            return results
            
        except Exception as e:
            results['error'] = str(e)
            results['end_time'] = datetime.utcnow().isoformat()
            logger.error(f"Failover simulation error: {e}")
            return results
    
    def test_performance_under_load(self, 
                                   duration: int = 60,
                                   concurrent_clients: int = 10,
                                   operations_per_second: int = 100) -> Dict[str, Any]:
        """Test performance under load"""
        logger.info(f"Testing performance under load: {concurrent_clients} clients, "
                   f"{operations_per_second} ops/sec for {duration} seconds")
        
        results = {
            'test_name': 'performance_under_load',
            'start_time': datetime.utcnow().isoformat(),
            'duration_seconds': duration,
            'concurrent_clients': concurrent_clients,
            'target_ops_per_second': operations_per_second,
            'total_operations': 0,
            'successful_operations': 0,
            'failed_operations': 0,
            'average_latency_ms': 0,
            'p95_latency_ms': 0,
            'p99_latency_ms': 0,
            'actual_ops_per_second': 0,
            'success': False
        }
        
        operation_latencies = []
        error_count = 0
        success_count = 0
        
        def worker_thread(worker_id: int, operations_per_worker: int):
            """Worker thread for load testing"""
            nonlocal error_count, success_count, operation_latencies
            
            try:
                # Create dedicated connection for this worker
                worker_client = self.sentinel.master_for(
                    self.master_name,
                    password=self.password
                )
                
                for i in range(operations_per_worker):
                    try:
                        start_time = time.time()
                        
                        # Mix of operations
                        operation_type = random.choice(['set', 'get', 'incr', 'hset', 'hget'])
                        key = f"load_test_{worker_id}_{i}"
                        
                        if operation_type == 'set':
                            worker_client.set(key, f"value_{i}", ex=300)
                        elif operation_type == 'get':
                            worker_client.get(f"load_test_{worker_id}_{max(0, i-10)}")
                        elif operation_type == 'incr':
                            worker_client.incr(f"counter_{worker_id}")
                        elif operation_type == 'hset':
                            worker_client.hset(f"hash_{worker_id}", f"field_{i}", f"value_{i}")
                        elif operation_type == 'hget':
                            worker_client.hget(f"hash_{worker_id}", f"field_{max(0, i-10)}")
                        
                        latency = (time.time() - start_time) * 1000
                        operation_latencies.append(latency)
                        success_count += 1
                        
                        # Throttle to target rate
                        time.sleep(1.0 / (operations_per_second / concurrent_clients))
                        
                    except Exception as e:
                        error_count += 1
                        logger.debug(f"Worker {worker_id} operation failed: {e}")
                        
            except Exception as e:
                logger.error(f"Worker {worker_id} failed: {e}")
        
        try:
            # Calculate operations per worker
            total_operations = operations_per_second * duration
            operations_per_worker = total_operations // concurrent_clients
            
            # Start worker threads
            threads = []
            start_time = time.time()
            
            for i in range(concurrent_clients):
                thread = threading.Thread(
                    target=worker_thread,
                    args=(i, operations_per_worker)
                )
                threads.append(thread)
                thread.start()
            
            # Wait for all threads to complete
            for thread in threads:
                thread.join()
            
            total_time = time.time() - start_time
            
            # Calculate results
            total_ops = success_count + error_count
            actual_ops_per_second = total_ops / total_time if total_time > 0 else 0
            
            results.update({
                'total_operations': total_ops,
                'successful_operations': success_count,
                'failed_operations': error_count,
                'actual_ops_per_second': round(actual_ops_per_second, 2),
                'success': error_count < (total_ops * 0.05)  # Less than 5% errors
            })
            
            if operation_latencies:
                results.update({
                    'average_latency_ms': round(statistics.mean(operation_latencies), 2),
                    'p95_latency_ms': round(
                        sorted(operation_latencies)[int(len(operation_latencies) * 0.95)], 2
                    ),
                    'p99_latency_ms': round(
                        sorted(operation_latencies)[int(len(operation_latencies) * 0.99)], 2
                    )
                })
                
                # Store performance metrics
                self.performance_metrics['latency_samples'].extend(operation_latencies)
                self.performance_metrics['throughput_samples'].append(actual_ops_per_second)
            
            results['end_time'] = datetime.utcnow().isoformat()
            
            logger.info(f"Performance test completed: {success_count}/{total_ops} operations successful, "
                       f"{actual_ops_per_second:.2f} ops/sec")
            
            return results
            
        except Exception as e:
            results['error'] = str(e)
            results['end_time'] = datetime.utcnow().isoformat()
            logger.error(f"Performance test error: {e}")
            return results
    
    def test_recovery_time(self) -> Dict[str, Any]:
        """Test recovery time after simulated failure"""
        logger.info("Testing recovery time measurement...")
        
        results = {
            'test_name': 'recovery_time',
            'start_time': datetime.utcnow().isoformat(),
            'detection_time_ms': None,
            'election_time_ms': None,
            'total_recovery_time_ms': None,
            'service_interruption_ms': None,
            'success': False
        }
        
        try:
            # Pre-test: ensure everything is working
            self.master_client.ping()
            
            # Start continuous monitoring
            recovery_start_time = time.time()
            service_interruption_start = None
            service_interruption_end = None
            detection_time = None
            
            # Simulate failure detection
            try:
                # This would typically be done by stopping a container
                # For testing, we'll simulate by forcing a sentinel failover
                logger.info("Simulating failure...")
                
                # Force failover
                for sentinel_host, sentinel_port in self.sentinel_list:
                    try:
                        sentinel_client = redis.Redis(
                            host=sentinel_host,
                            port=sentinel_port,
                            password=self.password
                        )
                        sentinel_client.execute_command('SENTINEL', 'FAILOVER', self.master_name)
                        break
                    except Exception:
                        continue
                
                # Monitor for service interruption
                interruption_detected = False
                while time.time() - recovery_start_time < 30:  # Max 30 seconds
                    try:
                        self.master_client.ping()
                        if interruption_detected and service_interruption_end is None:
                            service_interruption_end = time.time()
                            logger.info("Service restored")
                            break
                    except Exception:
                        if not interruption_detected:
                            service_interruption_start = time.time()
                            interruption_detected = True
                            logger.info("Service interruption detected")
                    
                    time.sleep(0.1)
                
                # Calculate metrics
                if service_interruption_start:
                    if service_interruption_end:
                        service_interruption_ms = (service_interruption_end - service_interruption_start) * 1000
                        total_recovery_time_ms = (service_interruption_end - recovery_start_time) * 1000
                        
                        results.update({
                            'service_interruption_ms': round(service_interruption_ms, 2),
                            'total_recovery_time_ms': round(total_recovery_time_ms, 2),
                            'success': service_interruption_ms < 10000  # Less than 10 seconds
                        })
                        
                        logger.info(f"Recovery completed: {service_interruption_ms:.2f}ms interruption, "
                                   f"{total_recovery_time_ms:.2f}ms total recovery")
                    else:
                        results['error'] = 'Service did not recover within timeout'
                else:
                    results['error'] = 'No service interruption detected'
            
            except Exception as e:
                results['error'] = f"Recovery test failed: {e}"
            
            results['end_time'] = datetime.utcnow().isoformat()
            return results
            
        except Exception as e:
            results['error'] = str(e)
            results['end_time'] = datetime.utcnow().isoformat()
            logger.error(f"Recovery test error: {e}")
            return results
    
    def run_comprehensive_test_suite(self) -> Dict[str, Any]:
        """Run all tests in sequence"""
        logger.info("Starting comprehensive Redis HA test suite...")
        
        suite_results = {
            'test_suite': 'redis_ha_comprehensive',
            'start_time': datetime.utcnow().isoformat(),
            'tests_run': 0,
            'tests_passed': 0,
            'tests_failed': 0,
            'overall_success': False,
            'individual_tests': {},
            'performance_summary': {}
        }
        
        # Define test sequence
        tests = [
            ('connectivity', lambda: self.test_basic_connectivity()),
            ('consistency', lambda: self.test_data_consistency(60)),
            ('performance', lambda: self.test_performance_under_load(60, 5, 50)),
            ('failover', lambda: self.test_failover_simulation()),
            ('recovery', lambda: self.test_recovery_time())
        ]
        
        for test_name, test_func in tests:
            try:
                logger.info(f"\n{'='*50}")
                logger.info(f"Running test: {test_name}")
                logger.info(f"{'='*50}")
                
                test_result = test_func()
                suite_results['individual_tests'][test_name] = test_result
                suite_results['tests_run'] += 1
                
                if test_result.get('success', False):
                    suite_results['tests_passed'] += 1
                    logger.info(f"✅ Test {test_name} PASSED")
                else:
                    suite_results['tests_failed'] += 1
                    logger.error(f"❌ Test {test_name} FAILED: {test_result.get('error', 'Unknown error')}")
                
                # Add delay between tests
                time.sleep(5)
                
            except Exception as e:
                logger.error(f"❌ Test {test_name} CRASHED: {e}")
                suite_results['tests_failed'] += 1
                suite_results['individual_tests'][test_name] = {
                    'test_name': test_name,
                    'success': False,
                    'error': f"Test crashed: {e}"
                }
        
        # Calculate overall results
        suite_results['overall_success'] = suite_results['tests_failed'] == 0
        
        # Performance summary
        if self.performance_metrics['latency_samples']:
            suite_results['performance_summary'] = {
                'average_latency_ms': round(statistics.mean(self.performance_metrics['latency_samples']), 2),
                'max_latency_ms': round(max(self.performance_metrics['latency_samples']), 2),
                'min_latency_ms': round(min(self.performance_metrics['latency_samples']), 2)
            }
        
        if self.performance_metrics['failover_times']:
            suite_results['performance_summary']['average_failover_time_ms'] = round(
                statistics.mean(self.performance_metrics['failover_times']), 2
            )
        
        suite_results['end_time'] = datetime.utcnow().isoformat()
        
        # Log final results
        logger.info(f"\n{'='*60}")
        logger.info("REDIS HA TEST SUITE RESULTS")
        logger.info(f"{'='*60}")
        logger.info(f"Tests run: {suite_results['tests_run']}")
        logger.info(f"Tests passed: {suite_results['tests_passed']}")
        logger.info(f"Tests failed: {suite_results['tests_failed']}")
        logger.info(f"Overall result: {'✅ PASSED' if suite_results['overall_success'] else '❌ FAILED'}")
        
        return suite_results
    
    def save_test_results(self, results: Dict[str, Any], filename: str = None):
        """Save test results to JSON file"""
        if filename is None:
            filename = f"redis_ha_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        try:
            with open(filename, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            logger.info(f"Test results saved to: {filename}")
        except Exception as e:
            logger.error(f"Failed to save test results: {e}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Redis HA Test Suite')
    parser.add_argument('--sentinel-hosts', nargs='+', 
                       default=['localhost:26379', 'localhost:26380', 'localhost:26381'],
                       help='Sentinel hosts (default: localhost:26379,26380,26381)')
    parser.add_argument('--master-name', default='hodos-redis-master',
                       help='Redis master name (default: hodos-redis-master)')
    parser.add_argument('--password', default=None,
                       help='Redis password (default: from REDIS_PASSWORD env var)')
    parser.add_argument('--test', choices=['connectivity', 'consistency', 'performance', 'failover', 'recovery', 'all'],
                       default='all', help='Specific test to run (default: all)')
    parser.add_argument('--save-results', action='store_true',
                       help='Save test results to JSON file')
    
    args = parser.parse_args()
    
    try:
        # Initialize test suite
        test_suite = RedisHATestSuite(
            sentinel_hosts=args.sentinel_hosts,
            master_name=args.master_name,
            password=args.password
        )
        
        # Run tests
        if args.test == 'all':
            results = test_suite.run_comprehensive_test_suite()
        elif args.test == 'connectivity':
            results = test_suite.test_basic_connectivity()
        elif args.test == 'consistency':
            results = test_suite.test_data_consistency()
        elif args.test == 'performance':
            results = test_suite.test_performance_under_load()
        elif args.test == 'failover':
            results = test_suite.test_failover_simulation()
        elif args.test == 'recovery':
            results = test_suite.test_recovery_time()
        
        # Save results if requested
        if args.save_results:
            test_suite.save_test_results(results)
        
        # Exit with appropriate code
        if isinstance(results, dict):
            success = results.get('success', False) or results.get('overall_success', False)
            sys.exit(0 if success else 1)
        else:
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("Test suite interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Test suite failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()