#!/usr/bin/env python3
"""
Simple health check script for Redis Sentinel Health Monitor
Used by Docker healthcheck
"""

import sys
import os
import redis
from redis.sentinel import Sentinel
import logging

def health_check():
    """Perform basic health check"""
    try:
        # Get configuration
        redis_password = os.getenv('REDIS_PASSWORD')
        sentinel_hosts_str = os.getenv('SENTINEL_HOSTS', 'redis-sentinel-1:26379,redis-sentinel-2:26380,redis-sentinel-3:26381')
        master_name = os.getenv('MASTER_NAME', 'hodos-redis-master')
        
        # Parse sentinel hosts
        sentinel_hosts = []
        for host_port in sentinel_hosts_str.split(','):
            host, port = host_port.strip().split(':')
            sentinel_hosts.append((host, int(port)))
        
        # Try to connect to at least one sentinel
        for host, port in sentinel_hosts:
            try:
                sentinel = Sentinel([(host, port)], sentinel_kwargs={'password': redis_password, 'socket_timeout': 3})
                master_info = sentinel.discover_master(master_name)
                if master_info:
                    print(f"Health check passed: Master discovered at {master_info[0]}:{master_info[1]}")
                    return True
            except Exception:
                continue
        
        print("Health check failed: No sentinels reachable")
        return False
        
    except Exception as e:
        print(f"Health check error: {e}")
        return False

if __name__ == '__main__':
    if health_check():
        sys.exit(0)
    else:
        sys.exit(1)