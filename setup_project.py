import os
import subprocess
import sys
from config import POSTGRES_CONFIG, INFLUXDB_CONFIG

user = POSTGRES_CONFIG["user"]
password = POSTGRES_CONFIG["password"]
database = INFLUXDB_CONFIG["database"]

def run_command(command):
    # Run a system command and print the output.
    try:
        print(f"Running: {command}")
        subprocess.run(command, shell=True, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        sys.exit(1)

def install_python_dependencies():
    # Install Python dependencies.
    print("Installing Python dependencies...")
    dependencies = [
        "Flask",
        "Flask-SQLAlchemy",
        "Flask-Mail",
        "Flask-APScheduler",
        "psycopg2-binary",
        "python-dotenv",
        "paho-mqtt"
    ]
    subprocess.run([sys.executable, "-m", "pip", "install"] + dependencies, check=True)
    print("Dependencies installed successfully.")

def setup_postgresql():
    # Install and configure PostgreSQL.
    print("Installing PostgreSQL...")
    run_command("sudo apt update")
    run_command("sudo apt install -y postgresql postgresql-contrib")

    print("Starting PostgreSQL service...")
    run_command("sudo systemctl start postgresql")
    run_command("sudo systemctl enable postgresql")

    print("Setting up PostgreSQL user and database...")
    postgres_commands = f"""
    sudo -u postgres psql -c "CREATE USER {user} WITH PASSWORD '{password}';"
    sudo -u postgres psql -c "CREATE DATABASE smart_home;"
    sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE smart_home TO {user};"
    """
    run_command(postgres_commands)

def setup_influxdb():
    # Install and configure InfluxDB.
    print("Installing InfluxDB...")
    run_command("wget -qO- https://repos.influxdata.com/influxdb.key | sudo apt-key add -")
    run_command('echo "deb https://repos.influxdata.com/ubuntu focal stable" | sudo tee /etc/apt/sources.list.d/influxdb.list')
    run_command("sudo apt update")
    run_command("sudo apt install -y influxdb")

    print("Starting InfluxDB service...")
    run_command("sudo systemctl start influxdb")
    run_command("sudo systemctl enable influxdb")

    print("Creating InfluxDB database...")
    run_command(f"influx -execute 'CREATE DATABASE {database}'")

def setup_mosquitto():
    # Install and configure Mosquitto MQTT server.
    print("Installing Mosquitto MQTT server...")
    run_command("sudo apt update")
    run_command("sudo apt install -y mosquitto mosquitto-clients")

    print("Starting Mosquitto service...")
    run_command("sudo systemctl start mosquitto")
    run_command("sudo systemctl enable mosquitto")

def main():
    # Main function to run the setup process.
    print("Starting project setup...")

    # Check if script is run as root (required for package installation)
    if os.geteuid() != 0:
        print("Please run this script as root or using sudo.")
        sys.exit(1)

    # Install Python dependencies
    install_python_dependencies()

    # Setup PostgreSQL
    setup_postgresql()

    # Setup InfluxDB
    setup_influxdb()

    # Setup Mosquitto MQTT
    setup_mosquitto()

if _name_ == "_main_":
    main()