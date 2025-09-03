"""
Redis Sentinel Client Wrapper for High Availability
HODOS Marketing Platform - Production Ready Redis HA Implementation
"""

import logging
import time
import threading
from typing import Optional, Dict, Any, List, Union, Callable
from contextlib import contextmanager
import redis
from redis.sentinel import Sentinel
from redis.exceptions import ConnectionError, TimeoutError, RedisError
from redis.connection import Connection
import json
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta

from backend.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

@dataclass
class SentinelConfig:
    """Sentinel configuration dataclass"""
    sentinels: List[tuple]
    master_name: str
    password: Optional[str] = None
    socket_timeout: float = 0.5
    socket_connect_timeout: float = 0.5
    socket_keepalive: bool = True
    socket_keepalive_options: Optional[Dict] = None
    connection_pool_kwargs: Optional[Dict] = None
    sentinel_kwargs: Optional[Dict] = None

@dataclass
class FailoverEvent:
    """Failover event tracking"""
    timestamp: datetime
    old_master: str
    new_master: str
    reason: str
    duration_ms: int
    success: bool

class RedisSentinelClient:
    """Production-ready Redis Sentinel client with automatic failover"""
    
    def __init__(self, 
                 sentinel_hosts: List[str] = None,
                 master_name: str = "hodos-redis-master",
                 password: str = None,
                 socket_timeout: float = 0.5,
                 socket_connect_timeout: float = 0.5,
                 connection_pool_class=None,
                 **kwargs):
        
        # Default sentinel hosts
        if sentinel_hosts is None:
            sentinel_hosts = [
                f"redis-sentinel-1:26379",
                f"redis-sentinel-2:26380", 
                f"redis-sentinel-3:26381"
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
        self.password = password or settings.REDIS_PASSWORD
        
        # Connection configuration
        self.sentinel_kwargs = {
            'password': self.password,
            'socket_timeout': socket_timeout,
            'socket_connect_timeout': socket_connect_timeout,
            'socket_keepalive': True,
            'socket_keepalive_options': {},
            **kwargs.get('sentinel_kwargs', {})
        }
        
        self.connection_kwargs = {
            'password': self.password,
            'socket_timeout': socket_timeout,
            'socket_connect_timeout': socket_connect_timeout,
            'socket_keepalive': True,
            'socket_keepalive_options': {},
            'retry_on_timeout': True,
            'health_check_interval': 30,
            **kwargs.get('connection_kwargs', {})
        }
        
        # Initialize Sentinel
        self._sentinel = None
        self._master_client = None
        self._slave_client = None
        self._lock = threading.RLock()
        
        # Monitoring
        self._failover_events: List[FailoverEvent] = []
        self._connection_errors = 0
        self._last_failover = None
        self._health_check_enabled = True
        self._health_check_thread = None
        
        self._initialize_sentinel()
        self._start_health_monitor()
    
    def _initialize_sentinel(self):
        """Initialize Sentinel connection"""
        try:
            with self._lock:
                logger.info(f"Initializing Redis Sentinel with hosts: {self.sentinel_list}")
                self._sentinel = Sentinel(
                    self.sentinel_list,
                    sentinel_kwargs=self.sentinel_kwargs
                )
                
                # Test sentinel connection
                master_info = self._sentinel.discover_master(self.master_name)
                logger.info(f"Discovered master: {master_info}")
                
                # Initialize connections
                self._master_client = self._sentinel.master_for(
                    self.master_name,
                    **self.connection_kwargs
                )
                
                self._slave_client = self._sentinel.slave_for(
                    self.master_name,
                    **self.connection_kwargs
                )
                
                # Test connections
                self._master_client.ping()
                logger.info("Redis Sentinel initialization successful")
                
        except Exception as e:
            logger.error(f"Failed to initialize Redis Sentinel: {e}")
            raise
    
    def _start_health_monitor(self):
        """Start health monitoring thread"""
        if self._health_check_thread is None or not self._health_check_thread.is_alive():
            self._health_check_thread = threading.Thread(
                target=self._health_monitor,
                daemon=True
            )
            self._health_check_thread.start()
            logger.info("Health monitoring thread started")
    
    def _health_monitor(self):
        """Background health monitoring"""
        while self._health_check_enabled:
            try:
                self._perform_health_check()
                time.sleep(30)  # Check every 30 seconds
            except Exception as e:
                logger.error(f"Health monitor error: {e}")
                time.sleep(5)  # Shorter delay on error
    
    def _perform_health_check(self):
        """Perform health check on current master"""
        try:
            with self._lock:
                if self._master_client:
                    start_time = time.time()
                    self._master_client.ping()
                    response_time = (time.time() - start_time) * 1000
                    
                    if response_time > 1000:  # Alert on high latency
                        logger.warning(f"High Redis latency detected: {response_time:.2f}ms")
                    
                    # Reset error counter on successful ping
                    self._connection_errors = 0
                    
        except (ConnectionError, TimeoutError) as e:
            self._connection_errors += 1
            logger.warning(f"Redis health check failed (#{self._connection_errors}): {e}")
            
            if self._connection_errors >= 3:
                logger.error("Multiple health check failures, attempting reconnection")
                self._handle_connection_failure()
    
    def _handle_connection_failure(self):
        """Handle connection failures and attempt failover"""
        try:
            with self._lock:
                old_master = self.get_master_info()
                start_time = time.time()
                
                logger.info("Attempting to rediscover master due to connection failures")
                
                # Reinitialize sentinel
                self._initialize_sentinel()
                
                new_master = self.get_master_info()
                duration_ms = int((time.time() - start_time) * 1000)
                
                # Log failover event
                failover_event = FailoverEvent(
                    timestamp=datetime.utcnow(),
                    old_master=f"{old_master['ip']}:{old_master['port']}" if old_master else "unknown",
                    new_master=f"{new_master['ip']}:{new_master['port']}" if new_master else "unknown",
                    reason="connection_failure",
                    duration_ms=duration_ms,
                    success=True
                )
                
                self._failover_events.append(failover_event)
                self._last_failover = datetime.utcnow()
                
                logger.info(f"Failover completed in {duration_ms}ms: {failover_event.old_master} -> {failover_event.new_master}")
                
        except Exception as e:
            logger.error(f"Failover handling failed: {e}")
            # Log failed failover
            failover_event = FailoverEvent(
                timestamp=datetime.utcnow(),
                old_master="unknown",
                new_master="unknown", 
                reason="connection_failure",
                duration_ms=0,
                success=False
            )
            self._failover_events.append(failover_event)
    
    @contextmanager
    def get_master_connection(self):
        """Get master connection with automatic failover"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with self._lock:
                    if self._master_client is None:
                        self._initialize_sentinel()
                    yield self._master_client
                    return
            except (ConnectionError, TimeoutError) as e:
                logger.warning(f"Master connection failed (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    self._handle_connection_failure()
                    time.sleep(0.1 * (attempt + 1))  # Exponential backoff
                else:
                    raise
    
    @contextmanager
    def get_slave_connection(self):
        """Get slave connection for read operations"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with self._lock:
                    if self._slave_client is None:
                        self._initialize_sentinel()
                    yield self._slave_client
                    return
            except (ConnectionError, TimeoutError) as e:
                logger.warning(f"Slave connection failed (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    # Fallback to master for reads
                    with self.get_master_connection() as master:
                        yield master
                        return
                else:
                    raise
    
    # High-level Redis operations with automatic failover
    
    def set(self, key: str, value: Union[str, bytes, int, float], ex: int = None, **kwargs) -> bool:
        """Set a key-value pair with automatic failover"""
        with self.get_master_connection() as conn:
            return conn.set(key, value, ex=ex, **kwargs)
    
    def get(self, key: str) -> Optional[bytes]:
        """Get a value by key, preferring slave for reads"""
        try:
            with self.get_slave_connection() as conn:
                return conn.get(key)
        except:
            # Fallback to master
            with self.get_master_connection() as conn:
                return conn.get(key)
    
    def delete(self, *keys) -> int:
        """Delete one or more keys"""
        with self.get_master_connection() as conn:
            return conn.delete(*keys)
    
    def exists(self, *keys) -> int:
        """Check if keys exist"""
        with self.get_slave_connection() as conn:
            return conn.exists(*keys)
    
    def expire(self, key: str, time: int) -> bool:
        """Set expiration time for a key"""
        with self.get_master_connection() as conn:
            return conn.expire(key, time)
    
    def hset(self, name: str, mapping: Dict[str, Any]) -> int:
        """Set hash field values"""
        with self.get_master_connection() as conn:
            return conn.hset(name, mapping=mapping)
    
    def hget(self, name: str, key: str) -> Optional[bytes]:
        """Get hash field value"""
        with self.get_slave_connection() as conn:
            return conn.hget(name, key)
    
    def hgetall(self, name: str) -> Dict[bytes, bytes]:
        """Get all hash field values"""
        with self.get_slave_connection() as conn:
            return conn.hgetall(name)
    
    def lpush(self, name: str, *values) -> int:
        """Push values to list"""
        with self.get_master_connection() as conn:
            return conn.lpush(name, *values)
    
    def rpop(self, name: str) -> Optional[bytes]:
        """Pop value from list"""
        with self.get_master_connection() as conn:
            return conn.rpop(name)
    
    def sadd(self, name: str, *values) -> int:
        """Add members to set"""
        with self.get_master_connection() as conn:
            return conn.sadd(name, *values)
    
    def smembers(self, name: str) -> set:
        """Get set members"""
        with self.get_slave_connection() as conn:
            return conn.smembers(name)
    
    def publish(self, channel: str, message: str) -> int:
        """Publish message to channel"""
        with self.get_master_connection() as conn:
            return conn.publish(channel, message)
    
    def ping(self) -> bool:
        """Ping master connection"""
        try:
            with self.get_master_connection() as conn:
                return conn.ping()
        except:
            return False
    
    # JSON operations for complex data
    
    def set_json(self, key: str, value: Any, ex: int = None) -> bool:
        """Set JSON value with automatic serialization"""
        json_value = json.dumps(value, default=str)
        return self.set(key, json_value, ex=ex)
    
    def get_json(self, key: str, default=None) -> Any:
        """Get JSON value with automatic deserialization"""
        value = self.get(key)
        if value is None:
            return default
        try:
            return json.loads(value.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return default
    
    # Cache operations
    
    def cache_get_or_set(self, key: str, func: Callable, timeout: int = 3600) -> Any:
        """Get cached value or set with function result"""
        cached = self.get_json(key)
        if cached is not None:
            return cached
        
        # Generate new value
        result = func()
        self.set_json(key, result, ex=timeout)
        return result
    
    # Monitoring and diagnostics
    
    def get_master_info(self) -> Optional[Dict[str, Any]]:
        """Get current master information"""
        try:
            with self._lock:
                if self._sentinel:
                    master_info = self._sentinel.discover_master(self.master_name)
                    return {
                        'ip': master_info[0],
                        'port': master_info[1],
                        'discovered_at': datetime.utcnow().isoformat()
                    }
        except Exception as e:
            logger.error(f"Failed to get master info: {e}")
        return None
    
    def get_slave_info(self) -> List[Dict[str, Any]]:
        """Get current slave information"""
        try:
            with self._lock:
                if self._sentinel:
                    slaves = self._sentinel.discover_slaves(self.master_name)
                    return [
                        {
                            'ip': slave[0],
                            'port': slave[1],
                            'discovered_at': datetime.utcnow().isoformat()
                        }
                        for slave in slaves
                    ]
        except Exception as e:
            logger.error(f"Failed to get slave info: {e}")
        return []
    
    def get_sentinel_info(self) -> List[Dict[str, Any]]:
        """Get sentinel information"""
        sentinel_info = []
        for host, port in self.sentinel_list:
            try:
                sentinel_conn = redis.Redis(host=host, port=port, password=self.password)
                info = sentinel_conn.ping()
                sentinel_info.append({
                    'host': host,
                    'port': port,
                    'status': 'healthy' if info else 'unhealthy',
                    'checked_at': datetime.utcnow().isoformat()
                })
            except Exception as e:
                sentinel_info.append({
                    'host': host,
                    'port': port,
                    'status': 'error',
                    'error': str(e),
                    'checked_at': datetime.utcnow().isoformat()
                })
        return sentinel_info
    
    def get_failover_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent failover events"""
        recent_events = sorted(
            self._failover_events,
            key=lambda x: x.timestamp,
            reverse=True
        )[:limit]
        
        return [asdict(event) for event in recent_events]
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get comprehensive health status"""
        return {
            'master': self.get_master_info(),
            'slaves': self.get_slave_info(),
            'sentinels': self.get_sentinel_info(),
            'connection_errors': self._connection_errors,
            'last_failover': self._last_failover.isoformat() if self._last_failover else None,
            'failover_count': len(self._failover_events),
            'status': 'healthy' if self.ping() else 'unhealthy',
            'checked_at': datetime.utcnow().isoformat()
        }
    
    def close(self):
        """Close all connections and stop monitoring"""
        self._health_check_enabled = False
        if self._health_check_thread and self._health_check_thread.is_alive():
            self._health_check_thread.join(timeout=5)
        
        with self._lock:
            if self._master_client:
                try:
                    self._master_client.close()
                except:
                    pass
            if self._slave_client:
                try:
                    self._slave_client.close()
                except:
                    pass
        
        logger.info("Redis Sentinel client closed")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Global sentinel client instance
_sentinel_client: Optional[RedisSentinelClient] = None

def get_redis_sentinel() -> RedisSentinelClient:
    """Get global Redis Sentinel client instance"""
    global _sentinel_client
    
    if _sentinel_client is None:
        sentinel_hosts = getattr(settings, 'REDIS_SENTINEL_HOSTS', [
            'redis-sentinel-1:26379',
            'redis-sentinel-2:26380', 
            'redis-sentinel-3:26381'
        ])
        
        _sentinel_client = RedisSentinelClient(
            sentinel_hosts=sentinel_hosts,
            master_name=getattr(settings, 'REDIS_MASTER_NAME', 'hodos-redis-master'),
            password=settings.REDIS_PASSWORD
        )
    
    return _sentinel_client

def close_redis_sentinel():
    """Close global Redis Sentinel client"""
    global _sentinel_client
    if _sentinel_client:
        _sentinel_client.close()
        _sentinel_client = None