# WHY: json converts Python dictionaries into text Kafka can send.
import json

# WHY: settings lets us read KAFKA_BOOTSTRAP_SERVERS from Django settings.py.
from django.conf import settings

# WHY: Producer is the Kafka tool that sends messages.
from confluent_kafka import Producer


# WHY: This creates one Kafka producer connected to our Kafka container.
producer = Producer({
    "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS
})


def delivery_report(err, msg):
    # WHY: Kafka tells us if sending failed.
    if err is not None:
        print(f"❌ Message delivery failed: {err}")
    else:
        print(
            f"✅ Message delivered to topic={msg.topic()} "
            f"partition={msg.partition()} offset={msg.offset()}"
        )


def publish_event(topic, event):
    # WHY: Kafka messages must be bytes/text, not raw Python dictionaries.
    event_json = json.dumps(event)

    # WHY: produce sends the event into the selected Kafka topic.
    producer.produce(
        topic=topic,
        value=event_json,
        callback=delivery_report
    )

    # WHY: flush waits until Kafka confirms the message was sent.
    # Without this, the program may exit before the message is delivered.
    producer.flush()