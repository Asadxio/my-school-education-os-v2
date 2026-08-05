import os
import json
import logging
from confluent_kafka import Producer, Consumer, KafkaException, KafkaError
from confluent_kafka.admin import AdminClient, NewTopic

logger = logging.getLogger(__name__)

KAFKA_BROKERS = os.getenv("KAFKA_BROKERS", "kafka:29092")

def ensure_topics_exist(topics: list[str]) -> None:
    try:
        admin = AdminClient({'bootstrap.servers': KAFKA_BROKERS})
        new_topics = [NewTopic(t, num_partitions=1, replication_factor=1) for t in topics]
        futures = admin.create_topics(new_topics)
        for topic, f in futures.items():
            try:
                f.result()
            except Exception:
                pass
    except Exception as e:
        logger.debug(f"Topic creation check: {e}")

class KafkaPublisher:
    def __init__(self):
        self.producer = Producer({
            'bootstrap.servers': KAFKA_BROKERS,
            'client.id': 'core_education_platform',
            'enable.idempotence': True,
            'acks': 'all'
        })

    def publish(self, topic: str, event_type: str, payload: dict) -> bool:
        try:
            # We serialize to string to publish
            value = json.dumps(payload).encode('utf-8')
            
            # Fire and wait
            self.producer.produce(
                topic, 
                key=payload.get("metadata", {}).get("event_id", "").encode('utf-8'),
                value=value
            )
            self.producer.flush()
            return True
        except Exception as e:
            logger.error(f"Failed to publish event to Kafka topic {topic}: {str(e)}")
            return False

class KafkaSubscriber:
    def __init__(self, group_id: str, topics: list[str]):
        ensure_topics_exist(topics)
        self.consumer = Consumer({
            'bootstrap.servers': KAFKA_BROKERS,
            'group.id': group_id,
            'auto.offset.reset': 'earliest',
            'enable.auto.commit': False  # We commit manually after idempotency check
        })
        self.consumer.subscribe(topics)

    def consume(self, handler_callback, timeout=1.0):
        msg = self.consumer.poll(timeout)
        if msg is None:
            return None
        if msg.error():
            err_code = msg.error().code()
            if err_code in (KafkaError._PARTITION_EOF, KafkaError._UNKNOWN_TOPIC, KafkaError._UNKNOWN_PARTITION, KafkaError.UNKNOWN_TOPIC_OR_PART):
                return None
            else:
                raise KafkaException(msg.error())
                
        try:
            payload = json.loads(msg.value().decode('utf-8'))
            handler_callback(payload)
            self.consumer.commit(asynchronous=False)
            return payload
        except Exception as e:
            logger.error(f"Failed to process message from topic {msg.topic()}: {str(e)}")
            # Dead letter queue logic would go here
            raise

    def close(self):
        if self.consumer:
            self.consumer.close()
