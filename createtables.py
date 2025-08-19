import psycopg2
from psycopg2 import sql
from config import POSTGRES_CONFIG

# Database connection setup
def get_db_connection():
    return psycopg2.connect(**POSTGRES_CONFIG)

# SQL commands for creating tables
create_tables = [
    """
    CREATE TABLE IF NOT EXISTS users (
        user_id SERIAL PRIMARY KEY,
        first_name VARCHAR(50) NOT NULL,
        last_name VARCHAR(50) NOT NULL,
        email VARCHAR(100) UNIQUE NOT NULL,
        phone_number VARCHAR(15) NOT NULL,
        registration_date DATE NOT NULL,
        password VARCHAR(255) NOT NULL,
        role VARCHAR(20) NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS houses (
        house_id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(user_id),
        city VARCHAR(100) NOT NULL,
        house_number VARCHAR(50) NOT NULL UNIQUE,
        CONSTRAINT unique_city_house_number UNIQUE (city, house_number)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS residents (
        resident_id SERIAL PRIMARY KEY,
        house_id INTEGER NOT NULL REFERENCES houses(house_id),
        first_name VARCHAR(50) NOT NULL,
        last_name VARCHAR(50) NOT NULL,
        email VARCHAR(100) UNIQUE NOT NULL,
        password VARCHAR(255) NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS devices (
        device_id SERIAL PRIMARY KEY,
        house_id INTEGER NOT NULL REFERENCES houses(house_id),
        device_name VARCHAR(100) NOT NULL,
        high_threshold INTEGER,
        low_threshold INTEGER
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS sensor_metadata (
        sensor_id SERIAL PRIMARY KEY,
        device_id INTEGER NOT NULL REFERENCES devices(device_id),
        sensor_type VARCHAR(50),
        location VARCHAR(100),
        manufacturer VARCHAR(100),
        model VARCHAR(50),
        installation_date DATE,
        house_id INTEGER NOT NULL REFERENCES houses(house_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS calendar (
        calendar_id SERIAL PRIMARY KEY,
        resident_id INTEGER NOT NULL REFERENCES residents(resident_id),
        event_title VARCHAR(100) NOT NULL,
        event_date DATE NOT NULL,
        event_time TIME NOT NULL,
        event_description TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS government_letters (
        letter_id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(user_id),
        letter_type VARCHAR(50) NOT NULL,
        letter_content TEXT NOT NULL,
        received_at TIMESTAMP NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS notification_preferences (
        preference_id SERIAL PRIMARY KEY,
        resident_id INTEGER NOT NULL REFERENCES residents(resident_id),
        device_id INTEGER NOT NULL REFERENCES devices(device_id),
        frequency VARCHAR(50) NOT NULL,
        last_notification_time TIME NOT NULL
    );
    """
]

# Function to create tables
def create_tables_in_db():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        for command in create_tables:
            cur.execute(command)
            print(f"Table created successfully:\n{command.strip()}")

        conn.commit()
        cur.close()
        conn.close()
        print("All tables created successfully.")
    except Exception as e:
        print(f"Error occurred: {e}")

# Execute table creation
if __name__ == "__main__":
    create_tables_in_db()
