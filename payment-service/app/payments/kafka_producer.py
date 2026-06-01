import json

from django.conf import settings
from confluent_kafka import Producer


producer = Producer({
    "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS
})


def delivery_report(err, msg):
    if err is not None:
        print(f"❌ Message delivery failed: {err}")
    else:
        print(
            f"✅ Message delivered to topic={msg.topic()} "
            f"partition={msg.partition()} offset={msg.offset()}"
        )


def publish_event(topic, event):
    event_json = json.dumps(event)

    producer.produce(
        topic=topic,
        value=event_json,
        callback=delivery_report
    )

    producer.flush()