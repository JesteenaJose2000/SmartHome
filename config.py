# PostgreSQL Configuration
POSTGRES_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "admin",
}

# InfluxDB Configuration
INFLUXDB_CONFIG = {
    "host": "localhost",
    "port": 8086,
    "username": "admin",
    "password": "admin",
    "database": "smarthome_database",
    "retention_policy": "autogen",
}

# MQTT Configuration
MQTT_CONFIG = {
    "broker": "localhost",
    "port": 1883,
    "topic": "sensor/data",
}

