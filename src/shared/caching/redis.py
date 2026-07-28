import os
import json
import logging
import redis
from functools import wraps

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

try:
    redis_client = redis.Redis.from_url(
        REDIS_URL, 
        decode_responses=True, 
        socket_timeout=1.0, 
        socket_connect_timeout=1.0
    )
except Exception as e:
    logger.error(f"Failed to connect to Redis: {str(e)}")
    redis_client = None

import threading

class SingleFlight:
    def __init__(self):
        self._locks = {}
        self._lock = threading.Lock()
        
    def execute(self, key: str, func, *args, **kwargs):
        with self._lock:
            if key in self._locks:
                event, result_box = self._locks[key]
                is_leader = False
            else:
                event = threading.Event()
                result_box = {}
                self._locks[key] = (event, result_box)
                is_leader = True
                
        if is_leader:
            try:
                res = func(*args, **kwargs)
                result_box["value"] = res
            except Exception as e:
                result_box["error"] = e
            finally:
                event.set()
                with self._lock:
                    self._locks.pop(key, None)
            
            if "error" in result_box:
                raise result_box["error"]
            return result_box["value"]
        else:
            event.wait()
            if "error" in result_box:
                raise result_box["error"]
            return result_box.get("value")

single_flight = SingleFlight()

def evict_cache_by_pattern(pattern: str):
    """Evict keys matching a pattern (e.g. 'tenant_id:*')"""
    if redis_client:
        try:
            keys = redis_client.keys(pattern)
            if keys:
                redis_client.delete(*keys)
        except Exception as e:
            logger.error(f"Redis delete keys error: {e}")

def _resolve_model_class(model_cls):
    import typing
    if hasattr(model_cls, "__origin__"):
        origin = model_cls.__origin__
        if origin is typing.Union:
            args = [a for a in model_cls.__args__ if a is not type(None)]
            if args:
                return _resolve_model_class(args[0])
        elif origin in (list, typing.List):
            args = model_cls.__args__
            if args:
                cls, _ = _resolve_model_class(args[0])
                return cls, True
    return model_cls, False

def cache_response(ttl_seconds: int = 300):
    """
    Decorator for FastAPI endpoint responses.
    Caches the serialized response object in Redis.
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            if not redis_client:
                return await func(*args, **kwargs)

            from src.shared.auth.tenant import TenantContext
            tenant_id = TenantContext.get_tenant_id() or "unknown"
            cache_key = f"{tenant_id}:{func.__name__}:{json.dumps(kwargs, sort_keys=True)}"
            
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    logger.debug(f"Cache hit for {cache_key}")
                    model_cls = func.__annotations__.get('return')
                    if model_cls:
                        cls, is_list = _resolve_model_class(model_cls)
                        if cls and hasattr(cls, "model_validate"):
                            raw = json.loads(cached)
                            if is_list:
                                return [cls.model_validate(item) for item in raw]
                            return cls.model_validate(raw)
                    return json.loads(cached)
            except redis.RedisError as e:
                logger.error(f"Redis get failed: {str(e)}")

            result = await func(*args, **kwargs)

            try:
                if result:
                    if isinstance(result, list):
                        data_to_cache = [item.model_dump() if hasattr(item, "model_dump") else item for item in result]
                    else:
                        data_to_cache = result.model_dump() if hasattr(result, "model_dump") else result
                    redis_client.setex(cache_key, ttl_seconds, json.dumps(data_to_cache, default=str))
            except redis.RedisError as e:
                logger.error(f"Redis set failed: {str(e)}")

            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            if not redis_client:
                return func(*args, **kwargs)

            from src.shared.auth.tenant import TenantContext
            tenant_id = TenantContext.get_tenant_id() or "unknown"
            cache_key = f"{tenant_id}:{func.__name__}:{json.dumps(kwargs, sort_keys=True)}"
            
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    logger.debug(f"Cache hit for {cache_key}")
                    model_cls = func.__annotations__.get('return')
                    if model_cls:
                        cls, is_list = _resolve_model_class(model_cls)
                        if cls and hasattr(cls, "model_validate"):
                            raw = json.loads(cached)
                            if is_list:
                                return [cls.model_validate(item) for item in raw]
                            return cls.model_validate(raw)
                    return json.loads(cached)
            except redis.RedisError as e:
                logger.error(f"Redis get failed: {str(e)}")

            result = func(*args, **kwargs)

            try:
                if result:
                    if isinstance(result, list):
                        data_to_cache = [item.model_dump() if hasattr(item, "model_dump") else item for item in result]
                    else:
                        data_to_cache = result.model_dump() if hasattr(result, "model_dump") else result
                    redis_client.setex(cache_key, ttl_seconds, json.dumps(data_to_cache, default=str))
            except redis.RedisError as e:
                logger.error(f"Redis set failed: {str(e)}")

            return result

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator
