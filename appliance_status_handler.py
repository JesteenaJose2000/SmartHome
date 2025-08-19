from influxdb import InfluxDBClient
from datetime import datetime
import psycopg2
import time
from config import POSTGRES_CONFIG, INFLUXDB_CONFIG

last_processed_time = datetime.utcnow()
current_processed_time = datetime.utcnow()

def connect_postgres():
    try:
        conn = psycopg2.connect(**POSTGRES_CONFIG)
        return conn
    except Exception as e:
        raise ConnectionError(e)

def connect_influxdb():
    try:
        client = InfluxDBClient(**INFLUXDB_CONFIG)
        client.switch_database(INFLUXDB_CONFIG["database"])
        return client
    except Exception as e:
        raise ConnectionError(e)

def get_device_thresholds(device_id):
    query = "SELECT low_threshold, high_threshold FROM devices WHERE device_id = %s"
    conn = None
    try:
        conn = connect_postgres()
        with conn.cursor() as cursor:
            cursor.execute(query, (device_id,))
            result = cursor.fetchone()
            if result:
                return result[0], result[1]
            else:
                raise ValueError(f"Device ID {device_id} not found.")
    except Exception as e:
        raise RuntimeError(e)
    finally:
        if conn:
            conn.close()
            
def get_device_type_and_house(device_id):
    query = "SELECT device_name, house_id FROM devices WHERE device_id = %s"
    conn = None
    try:
        conn = connect_postgres()
        with conn.cursor() as cursor:
            cursor.execute(query, (device_id,))
            result = cursor.fetchone()
            if result:
                return result[0], result[1]
            else:
                raise ValueError(f"Device ID {device_id} not found.")
    except Exception as e:
        raise RuntimeError(e)
    finally:
        if conn:
            conn.close()

def get_last_status(device_id):
    query = f"""
    SELECT "status"
    FROM "appliance_status"
    WHERE "device_id" = '{device_id}'
    ORDER BY time DESC
    LIMIT 1
    """
    try:
        client = connect_influxdb()
        results = client.query(query)
        points = list(results.get_points())
        if points:
            return points[0]
        return None
    except Exception as e:
        raise RuntimeError(e)

def insert_appliance_status(device_id, house_id, appliance_type, status):
    data_point = [{
        "measurement": "appliance_status",
        "tags": {
            "device_id": device_id,
            "house_id": house_id,
            "appliance_type": appliance_type,
        },
        "fields": {
            "status": status,
        },
        "time": datetime.utcnow()
    }]

    try:
        client = connect_influxdb()
        client.write_points(data_point)
        print(f"Inserted status for device {device_id}: {status}")
    except Exception as e:
        raise RuntimeError(e)

def process_sensor_data():

    global last_processed_time
    query = query = f"""
    SELECT * FROM sensor_data 
    WHERE time > '{last_processed_time}' 
    ORDER BY time ASC
    """

    try:
        client = connect_influxdb()
        results = client.query(query)
        print(results)
        for point in results.get_points():
            print(f"Processing Point: {point}")
            sensor_id = point["sensor_id"]
            device_id = point["device_id"]
            sensor_type = point["sensor_type"]
            
            low, high = get_device_thresholds(device_id)
            
            # Process based on sensor type
            if sensor_type == "Temperature_Power_Monitoring_Sensor":
                temp = point["temperature"]
                if temp <= low:
                    status = "Turn on the Heater"
                elif temp >= high:
                    status = "Turn off the Heater"
                else:
                    status = "Heater temperature within normal range"
            
            elif sensor_type == "Power_Monitoring_Sensor":
                motion = point["power_status"]
                if motion == "off":
                    status = "Washing machine is off"
                elif motion == "on":
                    status = "Washing machine is on"
                else:
                    status = "Washing machine power status unknown"
            
            elif sensor_type == "Water_Level_Sensor":
                water_level = point["water_level"]
                if water_level <= low:
                    status = "Cistern tank is empty"
                elif water_level >= high:
                    status = "Cistern tank is full"
                else:
                    status = "Cistern tank water level within normal range"
            
            elif sensor_type == "DoorWindow_Sensor":
                door_sensor = point["door_status"]
                if door_sensor == "closed":
                    status = "Door is Close"
                elif door_sensor == "open":
                    status = "Door is Open"
                else:
                    status = "Door status unknown"
                    
            last_status = get_last_status(device_id)['status']
            if status != last_status:
                appliance_type, house_id = get_device_type_and_house(device_id)
                insert_appliance_status(device_id, house_id, appliance_type, status)
            last_processed_time = current_processed_time;

    except Exception as e:
        raise RuntimeError(e)

if __name__ == "__main__":
    while True: 
        current_processed_time = datetime.utcnow()
        process_sensor_data()
        time.sleep(30)
