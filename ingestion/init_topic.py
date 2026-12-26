"""Wait for broker metadata and create the raw topic without spawning two JVMs."""
import os
import time

from confluent_kafka import KafkaError, KafkaException
from confluent_kafka.admin import AdminClient, NewTopic

from wq.contracts import TOPIC_PARTITIONS


def main():
    name = os.environ["WQ_TOPIC_RAW"]
    admin = AdminClient({"bootstrap.servers": os.environ["WQ_KAFKA_BOOTSTRAP"]})
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            topic = admin.list_topics(timeout=8).topics.get(name)
            if topic is None:
                spec = NewTopic(name, num_partitions=TOPIC_PARTITIONS, replication_factor=1,
                                config={"retention.ms": "604800000"})
                admin.create_topics([spec], request_timeout=10)[name].result()
            elif len(topic.partitions) >= TOPIC_PARTITIONS and all(p.leader >= 0 for p in topic.partitions.values()):
                print(name, len(topic.partitions), "partitions ready")
                return
        except KafkaException as error:
            if error.args[0].code() not in (KafkaError.TOPIC_ALREADY_EXISTS, KafkaError._TRANSPORT,
                                            KafkaError._TIMED_OUT, KafkaError.NOT_CONTROLLER,
                                            KafkaError.BROKER_NOT_AVAILABLE, KafkaError.REQUEST_TIMED_OUT):
                raise
        time.sleep(.5)
    raise TimeoutError(f"{name} did not become ready")


if __name__ == "__main__":
    main()
