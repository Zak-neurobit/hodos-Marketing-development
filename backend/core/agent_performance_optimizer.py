"""Agent system performance optimization for HODOS production deployment.

This module implements enterprise-grade AI agent performance optimizations including:
- Parallel agent execution with intelligent load balancing
- LLM response caching and optimization
- Agent memory usage optimization
- Queue-based task distribution
- Performance monitoring and alerting
- Legal industry specific agent optimizations
"""

import asyncio
import logging
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Callable
import json
import hashlib

import redis.asyncio as redis
from openai import AsyncOpenAI

from .config import settings

logger = logging.getLogger(__name__)


class AgentPerformanceOptimizer:
    """Advanced AI agent performance optimization system."""

    def __init__(self):
        self.agent_metrics = defaultdict(lambda: {
            "total_executions": 0,
            "total_time": 0.0,
            "average_time": 0.0,
            "success_count": 0,
            "error_count": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "memory_usage": 0,
            "last_execution": None
        })
        
        self.active_agents = {}
        self.agent_queue = asyncio.Queue(maxsize=1000)
        self.response_cache: Optional[redis.Redis] = None
        self.llm_client = None
        self.worker_pool = None
        self.optimization_enabled = False
        
    async def initialize(self) -> None:
        """Initialize the agent performance optimizer."""
        # Initialize Redis cache for LLM responses
        if settings.REDIS_URL:
            try:
                self.response_cache = redis.from_url(
                    settings.REDIS_URL, 
                    decode_responses=True
                )
                await self.response_cache.ping()
                logger.info("Agent response cache initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize response cache: {e}")
        
        # Initialize OpenAI client if available
        if settings.OPENAI_API_KEY:
            self.llm_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            logger.info("OpenAI client initialized for agent optimization")
            
        # Initialize worker pool for CPU-intensive tasks
        self.worker_pool = ThreadPoolExecutor(
            max_workers=min(32, (2 * (len(settings.get("AGENT_TYPES", [])) or 4)) + 4),
            thread_name_prefix="agent_worker"
        )
        
        # Start background optimization tasks
        asyncio.create_task(self._agent_queue_processor())
        asyncio.create_task(self._periodic_optimization())
        
        self.optimization_enabled = True
        logger.info("Agent performance optimizer initialized successfully")

    async def optimize_agent_execution(
        self,
        agent_name: str,
        task_function: Callable,
        *args,
        priority: int = 1,
        cache_ttl: int = 600,
        **kwargs
    ) -> Any:
        """Execute agent task with performance optimizations."""
        start_time = time.time()
        execution_id = f"{agent_name}_{int(time.time() * 1000)}"
        
        try:
            # Track active agent
            self.active_agents[execution_id] = {
                "agent_name": agent_name,
                "start_time": start_time,
                "status": "initializing"
            }
            
            # Check cache first
            cache_key = self._generate_cache_key(agent_name, args, kwargs)
            cached_result = await self._get_cached_result(cache_key)
            
            if cached_result is not None:
                self.agent_metrics[agent_name]["cache_hits"] += 1
                self._update_agent_metrics(agent_name, time.time() - start_time, True)
                return cached_result
            
            self.agent_metrics[agent_name]["cache_misses"] += 1
            
            # Execute with optimization
            self.active_agents[execution_id]["status"] = "executing"
            result = await self._execute_optimized_task(
                agent_name, task_function, args, kwargs, priority
            )
            
            # Cache result
            await self._cache_result(cache_key, result, cache_ttl)
            
            # Update metrics
            execution_time = time.time() - start_time
            self._update_agent_metrics(agent_name, execution_time, True)
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            self._update_agent_metrics(agent_name, execution_time, False)
            logger.error(f"Agent {agent_name} execution failed: {e}")
            raise
        finally:
            self.active_agents.pop(execution_id, None)

    async def _execute_optimized_task(
        self,
        agent_name: str,
        task_function: Callable,
        args: tuple,
        kwargs: dict,
        priority: int
    ) -> Any:
        """Execute task with intelligent optimization strategies."""
        # Determine execution strategy based on agent type and load
        if self._should_use_parallel_execution(agent_name):
            return await self._execute_parallel(task_function, args, kwargs)
        elif self._should_queue_task(agent_name, priority):
            return await self._execute_queued(agent_name, task_function, args, kwargs, priority)
        else:
            return await self._execute_direct(task_function, args, kwargs)

    def _should_use_parallel_execution(self, agent_name: str) -> bool:
        """Determine if agent should use parallel execution."""
        # Use parallel execution for computationally intensive agents
        parallel_agents = [
            "marketing_analyst_agent",
            "performance_analyst_agent",
            "seo_optimizer_agent",
            "content_generator_agent"
        ]
        return agent_name in parallel_agents and len(self.active_agents) > 3

    def _should_queue_task(self, agent_name: str, priority: int) -> bool:
        """Determine if task should be queued."""
        # Queue tasks when system is under high load
        active_count = len(self.active_agents)
        return active_count > 10 or (active_count > 5 and priority > 2)

    async def _execute_parallel(self, task_function: Callable, args: tuple, kwargs: dict) -> Any:
        """Execute task using parallel processing."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.worker_pool,
            lambda: asyncio.run(task_function(*args, **kwargs))
        )

    async def _execute_queued(
        self,
        agent_name: str,
        task_function: Callable,
        args: tuple,
        kwargs: dict,
        priority: int
    ) -> Any:
        """Execute task through priority queue."""
        future = asyncio.Future()
        task_item = {
            "agent_name": agent_name,
            "function": task_function,
            "args": args,
            "kwargs": kwargs,
            "priority": priority,
            "future": future,
            "queued_at": time.time()
        }
        
        await self.agent_queue.put(task_item)
        return await future

    async def _execute_direct(self, task_function: Callable, args: tuple, kwargs: dict) -> Any:
        """Execute task directly."""
        return await task_function(*args, **kwargs)

    async def _agent_queue_processor(self) -> None:
        """Background processor for agent task queue."""
        while self.optimization_enabled:
            try:
                # Get task with timeout
                task_item = await asyncio.wait_for(self.agent_queue.get(), timeout=1.0)
                
                # Execute task
                try:
                    result = await task_item["function"](*task_item["args"], **task_item["kwargs"])
                    task_item["future"].set_result(result)
                except Exception as e:
                    task_item["future"].set_exception(e)
                
                # Mark task done
                self.agent_queue.task_done()
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Queue processor error: {e}")
                await asyncio.sleep(1)

    async def optimize_llm_requests(
        self,
        messages: List[Dict[str, str]],
        model: str = None,
        temperature: float = 0.7,
        max_tokens: int = None,
        cache_ttl: int = 3600
    ) -> str:
        """Optimize LLM requests with caching and batching."""
        if not self.llm_client:
            raise ValueError("OpenAI client not initialized")
            
        model = model or settings.OPENAI_MODEL
        
        # Generate cache key
        cache_key = self._generate_llm_cache_key(messages, model, temperature, max_tokens)
        
        # Check cache
        cached_response = await self._get_cached_result(cache_key)
        if cached_response:
            return cached_response
        
        # Make LLM request with optimization
        try:
            response = await self.llm_client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=False  # Disable streaming for caching
            )
            
            result = response.choices[0].message.content
            
            # Cache response
            await self._cache_result(cache_key, result, cache_ttl)
            
            return result
            
        except Exception as e:
            logger.error(f"LLM request failed: {e}")
            raise

    def _generate_cache_key(self, agent_name: str, args: tuple, kwargs: dict) -> str:
        """Generate cache key for agent execution."""
        # Create deterministic key from inputs
        key_data = {
            "agent": agent_name,
            "args": [str(arg) for arg in args],
            "kwargs": {k: str(v) for k, v in sorted(kwargs.items())}
        }
        
        key_string = json.dumps(key_data, sort_keys=True)
        key_hash = hashlib.md5(key_string.encode()).hexdigest()
        
        return f"agent_cache:{agent_name}:{key_hash}"

    def _generate_llm_cache_key(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: Optional[int]
    ) -> str:
        """Generate cache key for LLM requests."""
        key_data = {
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": messages
        }
        
        key_string = json.dumps(key_data, sort_keys=True)
        key_hash = hashlib.md5(key_string.encode()).hexdigest()
        
        return f"llm_cache:{model}:{key_hash}"

    async def _get_cached_result(self, cache_key: str) -> Optional[Any]:
        """Retrieve cached result."""
        if not self.response_cache:
            return None
            
        try:
            cached_data = await self.response_cache.get(cache_key)
            if cached_data:
                return json.loads(cached_data)
        except Exception as e:
            logger.warning(f"Failed to get cached result: {e}")
            
        return None

    async def _cache_result(self, cache_key: str, result: Any, ttl: int) -> bool:
        """Cache execution result."""
        if not self.response_cache:
            return False
            
        try:
            serialized_result = json.dumps(result, default=str)
            await self.response_cache.setex(cache_key, ttl, serialized_result)
            return True
        except Exception as e:
            logger.warning(f"Failed to cache result: {e}")
            return False

    def _update_agent_metrics(self, agent_name: str, execution_time: float, success: bool) -> None:
        """Update agent performance metrics."""
        metrics = self.agent_metrics[agent_name]
        
        metrics["total_executions"] += 1
        metrics["total_time"] += execution_time
        metrics["average_time"] = metrics["total_time"] / metrics["total_executions"]
        metrics["last_execution"] = datetime.utcnow().isoformat()
        
        if success:
            metrics["success_count"] += 1
        else:
            metrics["error_count"] += 1

    async def _periodic_optimization(self) -> None:
        """Periodic optimization tasks."""
        while self.optimization_enabled:
            try:
                await asyncio.sleep(300)  # Run every 5 minutes
                
                # Cleanup expired cache entries
                await self._cleanup_cache()
                
                # Analyze and optimize agent performance
                await self._analyze_agent_performance()
                
                # Memory cleanup
                await self._memory_cleanup()
                
            except Exception as e:
                logger.error(f"Periodic optimization error: {e}")

    async def _cleanup_cache(self) -> None:
        """Cleanup expired cache entries."""
        if not self.response_cache:
            return
            
        try:
            # Redis handles TTL automatically, but we can clean up memory cache
            logger.debug("Cache cleanup completed")
        except Exception as e:
            logger.error(f"Cache cleanup error: {e}")

    async def _analyze_agent_performance(self) -> None:
        """Analyze agent performance and suggest optimizations."""
        for agent_name, metrics in self.agent_metrics.items():
            if metrics["total_executions"] < 10:
                continue
                
            success_rate = metrics["success_count"] / metrics["total_executions"]
            cache_hit_rate = metrics["cache_hits"] / (metrics["cache_hits"] + metrics["cache_misses"])
            
            # Log performance insights
            if success_rate < 0.9:
                logger.warning(f"Agent {agent_name} has low success rate: {success_rate:.2%}")
                
            if cache_hit_rate < 0.3:
                logger.info(f"Agent {agent_name} has low cache hit rate: {cache_hit_rate:.2%}")
                
            if metrics["average_time"] > 10.0:
                logger.warning(f"Agent {agent_name} has high average execution time: {metrics['average_time']:.2f}s")

    async def _memory_cleanup(self) -> None:
        """Perform memory cleanup for agent metrics."""
        # Keep only recent metrics for agents that haven't run in a while
        cutoff_time = datetime.utcnow() - timedelta(hours=1)
        
        agents_to_clean = []
        for agent_name, metrics in self.agent_metrics.items():
            if metrics["last_execution"]:
                last_exec = datetime.fromisoformat(metrics["last_execution"])
                if last_exec < cutoff_time:
                    agents_to_clean.append(agent_name)
        
        for agent_name in agents_to_clean:
            # Reset metrics but keep essential stats
            metrics = self.agent_metrics[agent_name]
            self.agent_metrics[agent_name] = {
                "total_executions": 0,
                "total_time": 0.0,
                "average_time": metrics["average_time"],  # Keep average
                "success_count": 0,
                "error_count": 0,
                "cache_hits": 0,
                "cache_misses": 0,
                "memory_usage": 0,
                "last_execution": metrics["last_execution"]
            }

    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get comprehensive agent performance metrics."""
        total_executions = sum(m["total_executions"] for m in self.agent_metrics.values())
        total_errors = sum(m["error_count"] for m in self.agent_metrics.values())
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "system_stats": {
                "active_agents": len(self.active_agents),
                "queue_size": self.agent_queue.qsize(),
                "total_executions": total_executions,
                "overall_success_rate": 1 - (total_errors / max(total_executions, 1)),
                "optimization_enabled": self.optimization_enabled
            },
            "agent_metrics": dict(self.agent_metrics),
            "top_performers": self._get_top_performing_agents(),
            "recommendations": self._generate_optimization_recommendations()
        }

    def _get_top_performing_agents(self) -> List[Dict[str, Any]]:
        """Get top performing agents by various metrics."""
        agents_by_performance = []
        
        for agent_name, metrics in self.agent_metrics.items():
            if metrics["total_executions"] > 5:
                success_rate = metrics["success_count"] / metrics["total_executions"]
                cache_hit_rate = metrics["cache_hits"] / max(
                    metrics["cache_hits"] + metrics["cache_misses"], 1
                )
                
                agents_by_performance.append({
                    "agent_name": agent_name,
                    "success_rate": success_rate,
                    "average_time": metrics["average_time"],
                    "cache_hit_rate": cache_hit_rate,
                    "total_executions": metrics["total_executions"]
                })
        
        # Sort by success rate and cache efficiency
        agents_by_performance.sort(
            key=lambda x: (x["success_rate"], x["cache_hit_rate"], -x["average_time"]),
            reverse=True
        )
        
        return agents_by_performance[:10]

    def _generate_optimization_recommendations(self) -> List[str]:
        """Generate optimization recommendations."""
        recommendations = []
        
        # Analyze queue usage
        if self.agent_queue.qsize() > 50:
            recommendations.append("High queue utilization - consider scaling agent workers")
        
        # Analyze cache effectiveness
        total_hits = sum(m["cache_hits"] for m in self.agent_metrics.values())
        total_requests = sum(m["cache_hits"] + m["cache_misses"] for m in self.agent_metrics.values())
        
        if total_requests > 100:
            cache_hit_rate = total_hits / total_requests
            if cache_hit_rate < 0.4:
                recommendations.append("Low overall cache hit rate - review caching strategy")
        
        # Analyze execution times
        slow_agents = [
            name for name, metrics in self.agent_metrics.items()
            if metrics["average_time"] > 15.0 and metrics["total_executions"] > 5
        ]
        
        if slow_agents:
            recommendations.append(f"Slow agents detected: {', '.join(slow_agents[:3])} - consider optimization")
        
        if not recommendations:
            recommendations.append("Agent system performance is optimal")
            
        return recommendations

    async def shutdown(self) -> None:
        """Shutdown the optimizer gracefully."""
        self.optimization_enabled = False
        
        # Wait for queue to empty
        await self.agent_queue.join()
        
        # Shutdown worker pool
        if self.worker_pool:
            self.worker_pool.shutdown(wait=True)
            
        # Close Redis connection
        if self.response_cache:
            await self.response_cache.close()
            
        logger.info("Agent performance optimizer shut down successfully")


class LegalAgentOptimizer:
    """Legal industry specific agent optimizations."""
    
    def __init__(self, performance_optimizer: AgentPerformanceOptimizer):
        self.optimizer = performance_optimizer
        
    async def optimize_case_analysis_agent(self, case_data: Dict[str, Any], **kwargs) -> Any:
        """Optimize case analysis with legal-specific caching."""
        return await self.optimizer.optimize_agent_execution(
            "case_analysis_agent",
            self._dummy_case_analysis,
            case_data,
            priority=1,
            cache_ttl=1800,  # 30 minutes for case analysis
            **kwargs
        )
    
    async def optimize_document_review_agent(self, document_data: Dict[str, Any], **kwargs) -> Any:
        """Optimize document review with extended caching."""
        return await self.optimizer.optimize_agent_execution(
            "document_review_agent",
            self._dummy_document_review,
            document_data,
            priority=2,
            cache_ttl=3600,  # 1 hour for document review
            **kwargs
        )
    
    async def optimize_legal_research_agent(self, research_query: str, **kwargs) -> Any:
        """Optimize legal research with long-term caching."""
        return await self.optimizer.optimize_agent_execution(
            "legal_research_agent",
            self._dummy_legal_research,
            research_query,
            priority=2,
            cache_ttl=7200,  # 2 hours for legal research
            **kwargs
        )
    
    async def _dummy_case_analysis(self, case_data: Dict[str, Any]) -> Dict[str, Any]:
        """Placeholder for case analysis logic."""
        return {"analysis": "case_analysis_result", "confidence": 0.95}
    
    async def _dummy_document_review(self, document_data: Dict[str, Any]) -> Dict[str, Any]:
        """Placeholder for document review logic."""
        return {"review": "document_review_result", "issues_found": 2}
    
    async def _dummy_legal_research(self, research_query: str) -> Dict[str, Any]:
        """Placeholder for legal research logic."""
        return {"research": "legal_research_result", "sources": 5}


# Global instances
agent_performance_optimizer = AgentPerformanceOptimizer()
legal_agent_optimizer = LegalAgentOptimizer(agent_performance_optimizer)

# Export public interface
__all__ = [
    "AgentPerformanceOptimizer",
    "LegalAgentOptimizer",
    "agent_performance_optimizer",
    "legal_agent_optimizer",
]