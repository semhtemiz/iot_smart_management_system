import os
import json
import time
import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
import logging

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Environment Variables
MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "+/+/+") # problem_id/takim_no/mesaj_tipi

INFLUXDB_URL = os.getenv("INFLUXDB_URL", "http://localhost:8086")
INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN", "iotgroup1-token-secret-key")
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG", "iotgroup1")
INFLUXDB_BUCKET = os.getenv("INFLUXDB_BUCKET", "iot_yeni_veri")

# Initialize InfluxDB Client
influx_client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
write_api = influx_client.write_api(write_options=SYNCHRONOUS)

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logging.info(f"Connected to MQTT Broker at {MQTT_BROKER}:{MQTT_PORT}")
        client.subscribe(MQTT_TOPIC)
        logging.info(f"Subscribed to topic: {MQTT_TOPIC}")
    else:
        logging.error(f"Failed to connect to MQTT Broker, return code {rc}")

def on_message(client, userdata, msg):
    try:
        topic = msg.topic
        payload = msg.payload.decode('utf-8')
        logging.info(f"Received message on topic {topic}: {payload}")

        # Parse Topic: problem_id / takim_no / mesaj_tipi
        topic_parts = topic.split('/')
        if len(topic_parts) != 3:
            logging.warning(f"Ignoring message. Topic format invalid: {topic}")
            return

        problem_id, takim_no, mesaj_tipi = topic_parts

        # Parse JSON Payload
        data = json.loads(payload)

        # Extract Timestamp if provided
        timestamp = data.pop("timestamp", None)

        # Create InfluxDB Point
        point = Point("iot_data") \
            .tag("problem_id", problem_id) \
            .tag("takim_no", takim_no) \
            .tag("mesaj_tipi", mesaj_tipi)

        if timestamp:
            point.time(int(timestamp), WritePrecision.S)

        # Dynamically add all fields from JSON
        for key, value in data.items():
            # InfluxDB can store floats, ints, strings, booleans. 
            # We try to ensure it's a valid type.
            if isinstance(value, (int, float, str, bool)):
                point.field(key, value)
            else:
                # If it's a nested object or array, we can convert it to string or ignore
                point.field(key, str(value))

        # Write to InfluxDB
        write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG, record=point)
        logging.info(f"Successfully wrote data to InfluxDB: {point.to_line_protocol()}")

    except json.JSONDecodeError:
        logging.error(f"Failed to parse JSON payload: {msg.payload}")
    except Exception as e:
        logging.error(f"Error processing message: {e}")

if __name__ == '__main__':
    # Add a small delay to allow Mosquitto and InfluxDB to start up
    time.sleep(5)
    
    mqtt_client = mqtt.Client()
    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message

    while True:
        try:
            mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
            break
        except ConnectionRefusedError:
            logging.warning("MQTT Broker not ready yet, retrying in 5 seconds...")
            time.sleep(5)

    mqtt_client.loop_forever()
