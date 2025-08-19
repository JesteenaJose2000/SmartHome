import psycopg2
from influxdb import InfluxDBClient
import paho.mqtt.client as mqtt
import random
import time
import json
from datetime import datetime
from config import POSTGRES_CONFIG, INFLUXDB_CONFIG, MQTT_CONFIG

def connect_postgres():
    try:
        conn = psycopg2.connect(**POSTGRES_CONFIG)
        return conn
    except Exception as e:
        raise ConnectionError(f"PostgreSQL Connection Error: {e}")


def connect_influxdb():
    try:
        client = InfluxDBClient(
            host=INFLUXDB_CONFIG["host"],
            port=INFLUXDB_CONFIG["port"],
            username=INFLUXDB_CONFIG["username"],
            password=INFLUXDB_CONFIG["password"],
            database=INFLUXDB_CONFIG["database"]
        )
        client.create_database(INFLUXDB_CONFIG["database"])  # Ensure database exists
        return client
    except Exception as e:
        raise ConnectionError(f"InfluxDB Connection Error: {e}")

def on_message(client, userdata, msg):
    payload = msg.payload.decode()
    print(f"Message received on topic {msg.topic}: {payload}")  # Debug log
    try:
        sensor_data = json.loads(payload)
        validate_data(sensor_data, ["sensor_id", "device_id", "sensor_type", "timestamp"])
        insert_influx(sensor_data)
    except (json.JSONDecodeError, ValueError) as e:
        print(f"Data validation error: {e}")
    except Exception as e:
        print(f"Error processing MQTT message: {e}")


def validate_data(data, required_fields):
    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing field: {field}")


def insert_influx(data):
    """Insert sensor data into InfluxDB based on device and sensor type."""
    print(data)
    json_body = {
        "measurement": "sensor_data",
        "tags": {
            "sensor_id": data["sensor_id"],
            "device_id": data["device_id"],
            "sensor_type": data["sensor_type"]
        },
        "time": datetime.utcnow(),
        "fields": {}
    }

    # Add device-specific fields
    if data["sensor_type"] == "Temperature_Power_Monitoring_Sensor":
        json_body["fields"].update({
            "temperature": data.get("temperature", 0),
            "power_status": data.get("power_status", "off"),
            "electricity": data.get("electricity", 0),
            "operational_mode": data.get("operational_mode", "off")
        })
    elif data["sensor_type"] == "Power_Monitoring_Sensor":
        json_body["fields"].update({
            "washing_mode": data.get("washing_mode", "Normal"),
            "power_status": data.get("power_status", "off"),
            "electricity": data.get("electricity", 0),
            "duration_of_use": data.get("duration_of_use", 0)
        })
    elif data["sensor_type"] == "DoorWindow_Sensor":
        json_body["fields"].update({
            "door_status": data.get("door_status", "closed"),
            "electricity": data.get("electricity", 0)
        })
    elif data["sensor_type"] == "Water_Level_Sensor":
        json_body["fields"].update({
            "water_level": data.get("water_level", 0),
            "electricity": data.get("electricity", 0),
            "tank_location": data.get("tank_location", "Unknown"),
            "flow_rate": data.get("flow_rate", 0)
        })

    try:
        influx_client.write_points(
            [json_body],  # Pass data as a list
            database=INFLUXDB_CONFIG["database"],
            retention_policy=INFLUXDB_CONFIG["retention_policy"]
        )
    except Exception as e:
        print(f"Error inserting into InfluxDB: {e}")


def generate_dummy_data():
    """Generate dummy sensor data and publish to MQTT."""
    pg_cursor.execute("SELECT sensor_id, sensor_type, device_id FROM sensor_metadata")
    sensors = pg_cursor.fetchall()

    for sensor in sensors:
        sensor_id, sensor_type, device_id = sensor
        data = {
            "sensor_id": sensor_id,
            "device_id": device_id,
            "sensor_type": sensor_type,
            "timestamp": int(time.time() * 1e9)  # Nanoseconds
        }
        # Generate data specific to the sensor type
        if sensor_type == "Temperature_Power_Monitoring_Sensor":
            data["temperature"] = round(random.uniform(15, 35), 2)
            data["power_status"] = random.choice(["on", "off"])
            data["electricity"] = round(random.uniform(0.5, 2.0), 2)
            data["operational_mode"] = random.choice(["auto", "manual"])
        elif sensor_type == "Power_Monitoring_Sensor":
            data["washing_mode"] = random.choice(["Normal", "Delicate", "Heavy"])
            data["power_status"] = random.choice(["on", "off"])
            data["electricity"] = round(random.uniform(0.5, 2.0), 2)
            data["duration_of_use"] = random.randint(10, 120)
        elif sensor_type == "DoorWindow_Sensor":
            data["door_status"] = random.choice(["open", "closed"])
            data["electricity"] = round(random.uniform(0.1, 0.5), 2)
        elif sensor_type == "Water_Level_Sensor":
            data["water_level"] = round(random.uniform(0, 5000), 2)
            data["electricity"] = round(random.uniform(0.5, 1.5), 2)
            data["tank_location"] = random.choice(["Roof", "Ground Floor"])
            data["flow_rate"] = round(random.uniform(0.5, 5.0), 2)

        # Debug log for data being published
        print(f"Publishing to MQTT: {data}")
        client.publish(TOPIC, json.dumps(data))

# MQTT Client Setup
client = mqtt.Client()
client.on_message = on_message
client.connect(MQTT_CONFIG["broker"], MQTT_CONFIG["port"])
client.subscribe(MQTT_CONFIG["topic"])

# Start MQTT Loop in Background
client.loop_start()

# Generate Data Continuously
try:
    pg_conn = connect_postgres()
    pg_cursor = pg_conn.cursor()
    influx_client = connect_influxdb()

    while True:
        generate_dummy_data()
        time.sleep(30)
except KeyboardInterrupt:
    print("Stopping...")
    client.loop_stop()
    pg_cursor.close()
    pg_conn.close()
    influx_client.close()

