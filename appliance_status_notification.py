from flask import Flask, jsonify, request
from flask_socketio import SocketIO, emit
from datetime import datetime, timedelta
import psycopg2
from influxdb import InfluxDBClient
from config import POSTGRES_CONFIG, INFLUXDB_CONFIG

# Flask app
app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*") 

notifications = []

def connect_postgres():
    try:
        conn = psycopg2.connect(**POSTGRES_CONFIG)
        return conn
    except Exception as e:
        raise ConnectionError(f"Error connecting to PostgreSQL: {e}")


def connect_influxdb():
    try:
        client = InfluxDBClient(**INFLUXDB_CONFIG)
        client.switch_database(INFLUXDB_CONFIG["database"])
        return client
    except Exception as e:
        raise ConnectionError(e)


def send_notification(resident_id, device_id, status):
    """
    Send a notification to the frontend via WebSocket and store it in memory.
    """
    notification = {
        "resident_id": resident_id,
        "device_id": device_id,
        "status": status,
        "timestamp": datetime.utcnow().isoformat()
    }
    notifications.append(notification)
    print(f"Notification sent: {notification}")

    # Emit the notification to connected WebSocket clients
    socketio.emit("new_notification", notification)


@app.route("/notifications", methods=["GET"])
def get_notifications():
    """
    API endpoint to fetch notifications.
    """
    return jsonify(notifications)


@app.route("/clear_notifications", methods=["POST"])
def clear_notifications():
    """
    API endpoint to clear all notifications.
    """
    global notifications
    notifications.clear()
    return jsonify({"message": "All notifications cleared"}), 200


def fetch_preferences():
    """
    Fetch all notification preferences for devices.
    """
    query = """
    SELECT *
    FROM Notification_Preferences
    """
    conn = None
    try:
        conn = connect_postgres()
        with conn.cursor() as cursor:
            cursor.execute(query)
            preferences = cursor.fetchall()
            return preferences
    except Exception as e:
        raise RuntimeError(f"Error fetching preferences: {e}")
    finally:
        if conn:
            conn.close()


def fetch_last_status(device_id):
    """
    Fetch the latest status for a specific device from the InfluxDB appliance_status measurement.
    """
    query = f"""
    SELECT status, time
    FROM appliance_status
    WHERE device_id = '{device_id}'
    ORDER BY time DESC
    LIMIT 1
    """
    try:
        client = connect_influxdb()
        result = client.query(query)
        points = list(result.get_points())
        if points:
            return {"status": points[0]["status"], "time": points[0]["time"]}
        else:
            return None
    except Exception as e:
        raise RuntimeError(f"Error fetching last status from InfluxDB: {e}")


def notification_worker():
    """
    Check notification preferences and send notifications based on the frequency.
    """
    preferences = fetch_preferences()
    for preference in preferences:
        preference_id, resident_id, device_id, frequency, last_notification_time = preference

        # Convert frequency to a timedelta
        if frequency.lower() == "hourly":
            interval = timedelta(hours=1)
        elif frequency.lower() == "daily":
            interval = timedelta(days=1)
        elif frequency.lower() == "weekly":
            interval = timedelta(weeks=1)
        elif frequency.lower() == "monthly":
            interval = timedelta(days=30)
        else:
            print(f"Unknown frequency: {frequency} for preference ID {preference_id}")
            continue

        # If sufficient time has passed, send a notification
        if not last_notification_time or (datetime.utcnow() - last_notification_time).total_seconds() >= interval.total_seconds():
            status = fetch_last_status(device_id)
            if status:
                send_notification(resident_id, device_id, status["status"])
                update_last_notification_time(preference_id)


def update_last_notification_time(preference_id):
    """
    Update the last notification time for a specific preference in PostgreSQL.
    """
    query = """
    UPDATE notification_preferences
    SET last_notification_time = %s
    WHERE preference_id = %s;
    """
    conn = None
    try:
        conn = connect_postgres()
        with conn.cursor() as cursor:
            current_time = datetime.utcnow()
            cursor.execute(query, (current_time, preference_id))
            conn.commit()
            print(f"Updated last notification time for preference ID {preference_id} to {current_time}")
    except Exception as e:
        raise RuntimeError(f"Error updating last notification time: {e}")
    finally:
        if conn:
            conn.close()


# Schedule the notification worker
from apscheduler.schedulers.background import BackgroundScheduler
scheduler = BackgroundScheduler()
scheduler.add_job(notification_worker, "interval", minutes=1)
scheduler.start()

if __name__ == "__main__":
    socketio.run(app, debug=True)

