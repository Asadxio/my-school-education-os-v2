"""
Production event queue implementations for the Billing domain.

Providers:
  AsyncioQueue  — in-memory asyncio queue (dev/test)
  RedisQueue    — Redis Streams (real redis-py async API)
  KafkaQueue    — Apache Kafka via confluent-kafka-python
  RabbitMQQueue — RabbitMQ via aio-pika
  SQSQueue      — AWS SQS via boto3 async wrapper

Factory:
  get_event_queue(provider) -> IEventQueue
"""

import abc
import asyncio
import json
import logging
import os
import uuid
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


# ── Interface ─────────────────────────────────────────────────────────────────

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


# ── 1. AsyncioQueue — In-memory (dev / test) ──────────────────────────────────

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
                payload = await asyncio.wait_for(q.get(), timeout=1.0)
                for handler in self._handlers.get(topic, []):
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
                logger.error(f"[AsyncioQueue] Worker error in topic '{topic}': {e}")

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


# ── 2. RedisQueue — Redis Streams ─────────────────────────────────────────────

class RedisQueue(IEventQueue):
    """
    Production Redis Streams queue using redis-py (async).
    Requires REDIS_URL env var (e.g. redis://localhost:6379/0).
    """

    def __init__(self):
        self._redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
        self._handlers: Dict[str, List[Callable]] = {}
        self._tasks: List[asyncio.Task] = []
        self._running = False
        self._redis: Optional[Any] = None
        self._consumer_group = "billing-consumer-group"
        self._consumer_name = f"worker-{uuid.uuid4().hex[:8]}"

    async def _get_redis(self):
        if self._redis is None:
            import redis.asyncio as aioredis  # type: ignore
            self._redis = await aioredis.from_url(
                self._redis_url, encoding="utf-8", decode_responses=True
            )
        return self._redis

    async def publish(self, topic: str, payload: Dict[str, Any]) -> None:
        r = await self._get_redis()
        await r.xadd(topic, {"data": json.dumps(payload)})
        logger.info(f"[RedisQueue] Published to stream '{topic}'")

    async def subscribe(self, topic: str, handler: Callable) -> None:
        if topic not in self._handlers:
            self._handlers[topic] = []
        self._handlers[topic].append(handler)

    async def _ensure_consumer_group(self, topic: str):
        r = await self._get_redis()
        try:
            await r.xgroup_create(topic, self._consumer_group, id="$", mkstream=True)
        except Exception:
            pass  # Group already exists

    async def _worker(self, topic: str):
        r = await self._get_redis()
        await self._ensure_consumer_group(topic)
        while self._running:
            try:
                messages = await r.xreadgroup(
                    self._consumer_group, self._consumer_name,
                    {topic: ">"}, count=10, block=1000
                )
                for stream, entries in (messages or []):
                    for msg_id, fields in entries:
                        try:
                            payload = json.loads(fields.get("data", "{}"))
                            for handler in self._handlers.get(topic, []):
                                await handler(payload)
                            await r.xack(topic, self._consumer_group, msg_id)
                        except Exception as e:
                            logger.error(f"[RedisQueue] Error processing message {msg_id}: {e}")
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"[RedisQueue] Stream error for '{topic}': {e}")
                await asyncio.sleep(2)

    async def start(self) -> None:
        self._running = True
        for topic in self._handlers:
            task = asyncio.create_task(self._worker(topic))
            self._tasks.append(task)
        logger.info("[RedisQueue] Consumer workers started.")

    async def stop(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        if self._redis:
            await self._redis.aclose()
        logger.info("[RedisQueue] Consumer workers stopped.")


# ── 3. KafkaQueue — Apache Kafka ──────────────────────────────────────────────

class KafkaQueue(IEventQueue):
    """
    Production Kafka queue using confluent-kafka-python.
    Requires KAFKA_BROKERS env var (e.g. kafka:29092).
    """

    def __init__(self):
        self._brokers = os.environ.get("KAFKA_BROKERS", "localhost:9092")
        self._handlers: Dict[str, List[Callable]] = {}
        self._tasks: List[asyncio.Task] = []
        self._running = False
        self._group_id = os.environ.get("KAFKA_CONSUMER_GROUP", "billing-service")

    async def publish(self, topic: str, payload: Dict[str, Any]) -> None:
        from confluent_kafka import Producer  # type: ignore

        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()

        def _delivery_report(err, msg):
            if err:
                loop.call_soon_threadsafe(future.set_exception, Exception(str(err)))
            else:
                loop.call_soon_threadsafe(future.set_result, msg)

        def _produce():
            p = Producer({"bootstrap.servers": self._brokers})
            p.produce(topic, json.dumps(payload).encode(), callback=_delivery_report)
            p.flush(timeout=10)

        await loop.run_in_executor(None, _produce)
        try:
            await asyncio.wait_for(future, timeout=15)
            logger.info(f"[KafkaQueue] Published to topic '{topic}'")
        except asyncio.TimeoutError:
            logger.error(f"[KafkaQueue] Publish to '{topic}' timed out")

    async def subscribe(self, topic: str, handler: Callable) -> None:
        if topic not in self._handlers:
            self._handlers[topic] = []
        self._handlers[topic].append(handler)

    async def _worker(self, topics: List[str]):
        from confluent_kafka import Consumer, KafkaException  # type: ignore
        import threading

        loop = asyncio.get_running_loop()

        def _consume_blocking():
            c = Consumer({
                "bootstrap.servers": self._brokers,
                "group.id": self._group_id,
                "auto.offset.reset": "latest",
                "enable.auto.commit": True,
            })
            c.subscribe(topics)
            while self._running:
                msg = c.poll(timeout=1.0)
                if msg is None:
                    continue
                if msg.error():
                    logger.error(f"[KafkaQueue] Consumer error: {msg.error()}")
                    continue
                try:
                    payload = json.loads(msg.value().decode())
                    topic = msg.topic()
                    for handler in self._handlers.get(topic, []):
                        asyncio.run_coroutine_threadsafe(handler(payload), loop)
                except Exception as e:
                    logger.error(f"[KafkaQueue] Message processing error: {e}")
            c.close()

        await loop.run_in_executor(None, _consume_blocking)

    async def start(self) -> None:
        self._running = True
        topics = list(self._handlers.keys())
        if topics:
            task = asyncio.create_task(self._worker(topics))
            self._tasks.append(task)
        logger.info(f"[KafkaQueue] Consumer started for topics: {list(self._handlers.keys())}")

    async def stop(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        logger.info("[KafkaQueue] Consumer stopped.")


# ── 4. RabbitMQQueue — RabbitMQ via aio-pika ─────────────────────────────────

class RabbitMQQueue(IEventQueue):
    """
    Production RabbitMQ queue using aio-pika (asyncio-native AMQP client).
    Requires RABBITMQ_URL env var (e.g. amqp://guest:guest@localhost:5672/).
    """

    def __init__(self):
        self._url = os.environ.get("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
        self._handlers: Dict[str, List[Callable]] = {}
        self._tasks: List[asyncio.Task] = []
        self._running = False
        self._connection: Optional[Any] = None
        self._channel: Optional[Any] = None

    async def _connect(self):
        import aio_pika  # type: ignore
        self._connection = await aio_pika.connect_robust(self._url)
        self._channel = await self._connection.channel()
        await self._channel.set_qos(prefetch_count=10)
        logger.info("[RabbitMQQueue] Connected to RabbitMQ.")

    async def publish(self, topic: str, payload: Dict[str, Any]) -> None:
        import aio_pika  # type: ignore
        if self._channel is None:
            await self._connect()
        exchange = await self._channel.declare_exchange(
            topic, aio_pika.ExchangeType.FANOUT, durable=True
        )
        await exchange.publish(
            aio_pika.Message(
                body=json.dumps(payload).encode(),
                content_type="application/json",
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key="",
        )
        logger.info(f"[RabbitMQQueue] Published to exchange '{topic}'")

    async def subscribe(self, topic: str, handler: Callable) -> None:
        if topic not in self._handlers:
            self._handlers[topic] = []
        self._handlers[topic].append(handler)

    async def _worker(self, topic: str):
        import aio_pika  # type: ignore
        if self._channel is None:
            await self._connect()
        exchange = await self._channel.declare_exchange(
            topic, aio_pika.ExchangeType.FANOUT, durable=True
        )
        queue = await self._channel.declare_queue(
            f"billing_{topic}_{uuid.uuid4().hex[:6]}", durable=False, auto_delete=True
        )
        await queue.bind(exchange)

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                if not self._running:
                    break
                async with message.process():
                    try:
                        payload = json.loads(message.body.decode())
                        for handler in self._handlers.get(topic, []):
                            await handler(payload)
                    except asyncio.CancelledError:
                        break
                    except Exception as e:
                        logger.error(f"[RabbitMQQueue] Message error on '{topic}': {e}")

    async def start(self) -> None:
        self._running = True
        if self._handlers:
            await self._connect()
        for topic in self._handlers:
            task = asyncio.create_task(self._worker(topic))
            self._tasks.append(task)
        logger.info("[RabbitMQQueue] Consumer workers started.")

    async def stop(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        if self._connection:
            await self._connection.close()
        logger.info("[RabbitMQQueue] Consumer workers stopped.")


# ── 5. SQSQueue — AWS SQS via boto3 ──────────────────────────────────────────

class SQSQueue(IEventQueue):
    """
    Production AWS SQS queue using boto3 in async executor wrapper.
    Requires AWS credentials via environment variables or IAM role.
    Queue URLs are resolved by convention: {SQS_QUEUE_PREFIX}/{topic}
    Requires: SQS_QUEUE_PREFIX or SQS_QUEUE_URL env vars.
    """

    def __init__(self):
        self._region = os.environ.get("AWS_REGION", "ap-south-1")
        self._queue_prefix = os.environ.get("SQS_QUEUE_PREFIX", "")
        self._handlers: Dict[str, List[Callable]] = {}
        self._tasks: List[asyncio.Task] = []
        self._running = False
        self._client: Optional[Any] = None

    def _get_client(self):
        if self._client is None:
            import boto3  # type: ignore
            self._client = boto3.client("sqs", region_name=self._region)
        return self._client

    def _queue_url(self, topic: str) -> str:
        base = os.environ.get("SQS_QUEUE_URL", self._queue_prefix)
        if base.endswith("/"):
            return f"{base}{topic}"
        return f"{base}/{topic}" if base else topic

    async def publish(self, topic: str, payload: Dict[str, Any]) -> None:
        loop = asyncio.get_running_loop()

        def _send():
            sqs = self._get_client()
            sqs.send_message(
                QueueUrl=self._queue_url(topic),
                MessageBody=json.dumps(payload),
                MessageGroupId="billing" if topic.endswith(".fifo") else None,
            ) if not topic.endswith(".fifo") else sqs.send_message(
                QueueUrl=self._queue_url(topic),
                MessageBody=json.dumps(payload),
                MessageGroupId="billing",
                MessageDeduplicationId=uuid.uuid4().hex,
            )

        await loop.run_in_executor(None, _send)
        logger.info(f"[SQSQueue] Published to SQS queue '{topic}'")

    async def subscribe(self, topic: str, handler: Callable) -> None:
        if topic not in self._handlers:
            self._handlers[topic] = []
        self._handlers[topic].append(handler)

    async def _worker(self, topic: str):
        loop = asyncio.get_running_loop()
        queue_url = self._queue_url(topic)

        while self._running:
            try:
                def _receive():
                    sqs = self._get_client()
                    return sqs.receive_message(
                        QueueUrl=queue_url,
                        MaxNumberOfMessages=10,
                        WaitTimeSeconds=10,  # long-polling
                        VisibilityTimeout=30,
                    )

                response = await loop.run_in_executor(None, _receive)
                messages = response.get("Messages", [])

                for msg in messages:
                    try:
                        payload = json.loads(msg["Body"])
                        for handler in self._handlers.get(topic, []):
                            await handler(payload)

                        def _delete(receipt_handle=msg["ReceiptHandle"]):
                            self._get_client().delete_message(
                                QueueUrl=queue_url, ReceiptHandle=receipt_handle
                            )

                        await loop.run_in_executor(None, _delete)
                    except asyncio.CancelledError:
                        break
                    except Exception as e:
                        logger.error(f"[SQSQueue] Error processing SQS message: {e}")

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"[SQSQueue] Long-poll error for '{topic}': {e}")
                await asyncio.sleep(5)

    async def start(self) -> None:
        self._running = True
        for topic in self._handlers:
            task = asyncio.create_task(self._worker(topic))
            self._tasks.append(task)
        logger.info("[SQSQueue] Long-polling workers started.")

    async def stop(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        logger.info("[SQSQueue] Long-polling workers stopped.")


# ── Factory ───────────────────────────────────────────────────────────────────

def get_event_queue(provider: str = "asyncio") -> IEventQueue:
    """
    Factory — returns the appropriate event queue implementation.

    Args:
        provider: One of 'asyncio' (default/test), 'redis', 'kafka', 'rabbitmq', 'sqs'.
    """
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
