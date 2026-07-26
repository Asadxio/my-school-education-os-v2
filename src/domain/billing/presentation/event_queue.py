import abc
import asyncio
import logging
from typing import Dict, Any, Callable, List

logger = logging.getLogger(__name__)

class IEventQueue(abc.ABC):
    @abc.abstractmethod
    async def publish(self, topic: str, payload: Dict[str, Any]) -> None:
        """Publish event message payload to a specific topic."""
        pass

    @abc.abstractmethod
    async def subscribe(self, topic: str, handler: Callable[[Dict[str, Any]], Any]) -> None:
        """Register subscriber callback handler for a topic."""
        pass

    @abc.abstractmethod
    async def start(self) -> None:
        """Start the message consuming worker loops."""
        pass

    @abc.abstractmethod
    async def stop(self) -> None:
        """Gracefully shut down all consumer routines."""
        pass

class AsyncioQueue(IEventQueue):
    """In-memory Asyncio Queue implementation for development and testing."""
    def __init__(self):
        self._queues: Dict[str, asyncio.Queue] = {}
        self._handlers: Dict[str, List[Callable]] = {}
        self._tasks: List[asyncio.Task] = []
        self._running = False

    def _get_queue(self, topic: str) -> asyncio.Queue:
        if topic not in self._queues:
            self._queues[topic] = asyncio.Queue()
        return self._queues[topic]

    async def publish(self, topic: str, payload: Dict[str, Any]) -> None:
        q = self._get_queue(topic)
        await q.put(payload)
        logger.info(f"[AsyncioQueue] Published event to topic '{topic}'")

    async def subscribe(self, topic: str, handler: Callable[[Dict[str, Any]], Any]) -> None:
        if topic not in self._handlers:
            self._handlers[topic] = []
        self._handlers[topic].append(handler)

    async def _worker(self, topic: str):
        q = self._get_queue(topic)
        while self._running:
            try:
                # Wait with timeout to allow graceful stop checks
                payload = await asyncio.wait_for(q.get(), timeout=1.0)
                handlers = self._handlers.get(topic, [])
                for handler in handlers:
                    try:
                        await handler(payload)
                    except Exception as handler_err:
                        logger.error(f"[AsyncioQueue] Handler failed for topic '{topic}': {handler_err}")
                q.task_done()
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"[AsyncioQueue] Worker encountered error in topic '{topic}': {e}")

    async def start(self) -> None:
        self._running = True
        for topic in self._handlers:
            task = asyncio.create_task(self._worker(topic))
            self._tasks.append(task)
        logger.info("[AsyncioQueue] Background workers started.")

    async def stop(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        logger.info("[AsyncioQueue] Background workers gracefully stopped.")

class RedisQueue(IEventQueue):
    def __init__(self):
        self._handlers = {}
    async def publish(self, topic: str, payload: Dict[str, Any]):
        logger.info(f"[RedisQueue Mock] Publishing payload to Redis stream '{topic}': {payload}")
    async def subscribe(self, topic: str, handler: Callable):
        self._handlers[topic] = handler
    async def start(self):
        logger.info("[RedisQueue Mock] Started subscription consumer loops.")
    async def stop(self):
        logger.info("[RedisQueue Mock] Stopped subscription consumer loops.")

class KafkaQueue(IEventQueue):
    def __init__(self):
        self._handlers = {}
    async def publish(self, topic: str, payload: Dict[str, Any]):
        logger.info(f"[KafkaQueue Mock] Publishing payload to Kafka topic '{topic}': {payload}")
    async def subscribe(self, topic: str, handler: Callable):
        self._handlers[topic] = handler
    async def start(self):
        logger.info("[KafkaQueue Mock] Started Kafka consumer loop.")
    async def stop(self):
        logger.info("[KafkaQueue Mock] Stopped Kafka consumer loop.")

class RabbitMQQueue(IEventQueue):
    def __init__(self):
        self._handlers = {}
    async def publish(self, topic: str, payload: Dict[str, Any]):
        logger.info(f"[RabbitMQQueue Mock] Publishing payload to RabbitMQ exchange '{topic}': {payload}")
    async def subscribe(self, topic: str, handler: Callable):
        self._handlers[topic] = handler
    async def start(self):
        logger.info("[RabbitMQQueue Mock] Started RabbitMQ consumer loop.")
    async def stop(self):
        logger.info("[RabbitMQQueue Mock] Stopped RabbitMQ consumer loop.")

class SQSQueue(IEventQueue):
    def __init__(self):
        self._handlers = {}
    async def publish(self, topic: str, payload: Dict[str, Any]):
        logger.info(f"[SQSQueue Mock] Publishing payload to SQS Queue '{topic}': {payload}")
    async def subscribe(self, topic: str, handler: Callable):
        self._handlers[topic] = handler
    async def start(self):
        logger.info("[SQSQueue Mock] Started SQS long-polling worker.")
    async def stop(self):
        logger.info("[SQSQueue Mock] Stopped SQS long-polling worker.")

def get_event_queue(provider: str = "asyncio") -> IEventQueue:
    provider = provider.lower()
    if provider == "redis":
        return RedisQueue()
    elif provider == "kafka":
        return KafkaQueue()
    elif provider == "rabbitmq":
        return RabbitMQQueue()
    elif provider == "sqs":
        return SQSQueue()
    else:
        return AsyncioQueue()
