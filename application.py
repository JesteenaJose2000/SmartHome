from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
import psycopg2
from config import POSTGRES_CONFIG, INFLUXDB_CONFIG


from psycopg2.extras import RealDictCursor

# Flask app configuration
app = Flask(__name__)

# Configure the database URI for SQLAlchemy to work with PostgreSQL
# app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://shilpauser:Apple1234@localhost/smart_home'
# app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize SQLAlchemy
db = SQLAlchemy(app)

scheduler = BackgroundScheduler()
scheduler.start()

# Database connection setup using psycopg2 for direct queries
def connect_postgres():
    try:
        conn = psycopg2.connect(**POSTGRES_CONFIG)
        return conn
    except Exception as e:
        raise ConnectionError(f"Error connecting to PostgreSQL: {e}")

# Define the User model for SQLAlchemy
class User(db.Model):
    __tablename__ = 'users'

    user_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone_number = db.Column(db.String(15), nullable=False)
    registration_date = db.Column(db.Date, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False) 
    
    house = db.relationship('House', back_populates='users')

    # def __repr__(self):
    #     return f"<User {self.first_name} {self.last_name}>"

    def _repr_(self):
        return f"<User {self.first_name} {self.last_name} - {self.role}>"

class House(db.Model):
    __tablename__ = 'houses'

    house_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    house_number = db.Column(db.String(50), nullable=False, unique=True)  # New field for house uniqueness

    # user = db.relationship('User', backref=db.backref('houses', lazy=True))
    users = db.relationship('User', back_populates='house')
    residents = db.relationship('Resident', back_populates='house')

    # def __repr__(self):
    #     return f"<House {self.house_id} in {self.city}>"
    def _repr_(self):
        return f"<House {self.house_id} in {self.city} (Number: {self.house_number})>"
        
class Resident(db.Model):
    __tablename__ = 'residents'

    resident_id = db.Column(db.Integer, primary_key=True)
    house_id = db.Column(db.Integer, db.ForeignKey('houses.house_id'), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

    house = db.relationship('House', backref=db.backref('residents', lazy=True))

    def __repr__(self):
        return f"<Resident {self.first_name} {self.last_name} (House ID: {self.house_id})>"
        
# Define the Device model for SQLAlchemy
class Device(db.Model):
    __tablename__ = 'devices'

    device_id = db.Column(db.Integer, primary_key=True)
    house_id = db.Column(db.Integer, db.ForeignKey('houses.house_id'), nullable=False)
    device_name = db.Column(db.String(100), nullable=False)
    high_threshold = db.Column(db.Integer, nullable=True)
    low_threshold = db.Column(db.Integer, nullable=True)

    def __repr__(self):
        return f"<Device {self.device_name}, House ID: {self.house_id}>"
    

# Define the SensorMetadata model
class SensorMetadata(db.Model):
    __tablename__ = 'sensor_metadata'
    sensor_id = db.Column(db.Integer, primary_key=True)
    sensor_type = db.Column(db.String(50))
    location = db.Column(db.String(100))
    manufacturer = db.Column(db.String(100))
    model = db.Column(db.String(50))
    installation_date = db.Column(db.Date)
    house_id = db.Column(db.Integer, db.ForeignKey('house.house_id'), nullable=False)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.device_id', ondelete='CASCADE', onupdate='CASCADE'))

    device = db.relationship('Device', backref=db.backref('sensor_metadata', lazy=True))

    def _repr_(self):
        return f"<Sensor {self.sensor_type}, Device ID: {self.device_id}>"

# Define the Calendar model
class Calendar(db.Model):
    __tablename__ = 'calendar'

    calendar_id = db.Column(db.Integer, primary_key=True)
    resident_id = db.Column(db.Integer, db.ForeignKey('residents.resident_id'), nullable=False)
    event_title = db.Column(db.String(100), nullable=False)
    event_date = db.Column(db.Date, nullable=False)
    event_time = db.Column(db.Time, nullable=False)
    event_description = db.Column(db.Text, nullable=True)

# Define the GovernmentLetters model
class GovernmentLetters(db.Model):
    __tablename__ = 'government_letters'

    letter_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    letter_type = db.Column(db.String(50), nullable=False)
    letter_content = db.Column(db.Text, nullable=False)
    received_at = db.Column(db.DateTime, nullable=False)

# Define the NotificationPreferences model
class NotificationPreferences(db.Model):
    __tablename__ = 'notification_preferences'

    preference_id = db.Column(db.Integer, primary_key=True)
    resident_id = db.Column(db.Integer, db.ForeignKey('residents.resident_id'), nullable=False)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.device_id', ondelete='CASCADE', onupdate='CASCADE'))
    frequency = db.Column(db.String(50), nullable=False)
    last_notification_time = db.Column(db.Time, nullable=False)

    resident = db.relationship('Resident', backref=db.backref('notification_preferences', lazy=True))  # Link to Resident
    device = db.relationship('Device', backref=db.backref('notification_preferences', lazy=True))  # Link to Device

    def _repr_(self):
        return (f"<NotificationPreferences ID: {self.preference_id}, "
                f"Resident ID: {self.resident_id}, Device ID: {self.device_id}, "
                f"Frequency: {self.frequency}>")

class GovernmentUser(db.Model):
    __tablename__ = 'government_users'  # Corrected typo and defined the table name explicitly

    government_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(100), unique=True, nullable=False)  # Username field
    email = db.Column(db.String(255), unique=True, nullable=False)    # Email field
    password = db.Column(db.String(255), nullable=False)              # Encrypted password
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())

    def __init__(self, username, email, password):
        self.username = username
        self.email = email
        self.password = password

    def __repr__(self):
        return f"<GovernmentUser(username={self.username}, email={self.email}, government_id={self.government_id})>"

    
# Create the database tables (if not already present)
with app.app_context():
    db.create_all()

# Route to insert user data into the 'users' table
'''@app.route('/users', methods=['POST'])
def add_user():
    data = request.get_json()

    # Validate incoming data
    if not data or not data.get('first_name') or not data.get('last_name') or not data.get('email'):
        return jsonify({'error': 'Invalid data'}), 400
    
    first_name = data['first_name']
    last_name = data['last_name']
    email = data['email']
    phone_number = data.get('phone_number', '')
    registration_date = data.get('registration_date', '')
    password = data.get('password', '')

    # Insert data into the 'users' table using SQLAlchemy
    new_user = User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone_number=phone_number,
        registration_date=registration_date,
       password=password
    )

    try:
        db.session.add(new_user)
        db.session.commit()
        return jsonify({'message': 'User created successfully!'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500 '''

@app.route('/users', methods=['POST'])
def add_user():
    data = request.get_json()

    # Validate incoming data
    required_fields = ['first_name', 'last_name', 'email', 'role']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    # Extract and sanitize data
    first_name = data['first_name']
    last_name = data['last_name']
    email = data['email']
    phone_number = data.get('phone_number', '')
    registration_date = data.get('registration_date', datetime.utcnow().date())  # Default to today's date
    password = data.get('password', '')
    role = data['role']

    # Ensure role is valid
    valid_roles = ['owner', 'resident']  # Define valid roles
    if role not in valid_roles:
        return jsonify({'error': f'Invalid role. Must be one of: {", ".join(valid_roles)}'}), 400

    # Insert data into the 'users' table using SQLAlchemy
    new_user = User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone_number=phone_number,
        registration_date=registration_date,
        password=password,
        role=role
    )

    try:
        db.session.add(new_user)
        db.session.commit()
        return jsonify({'message': 'User created successfully!'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# Route to retrieve all users from the 'users' table using psycopg2
@app.route('/users', methods=['GET'])
def get_users():
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute('SELECT * FROM users')
    users = cursor.fetchall()
    
    cursor.close()
    conn.close()

    return jsonify(users)
    
# Route to retrieve a user by their user_id
@app.route('/users/<int:user_id>', methods=['GET'])
def get_user_by_id(user_id):
    try:
        # Query the user by user_id using SQLAlchemy
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        # Return user data as JSON
        return jsonify({
            'user_id': user.user_id,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'phone_number': user.phone_number,
            'registration_date': str(user.registration_date),
            'password': user.password
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
        
'''@app.route('/houses', methods=['POST'])
def add_house():
    data = request.get_json()

    # Validate incoming data
    if not data or not data.get('user_id') or not data.get('city'):
        return jsonify({'error': 'Invalid data'}), 400

    user_id = data['user_id']
    city = data['city']

    # Check if the user_id exists in the 'users' table
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': f'User with ID {user_id} does not exist'}), 404

    # Insert data into the 'houses' table
    new_house = House(
        user_id=user_id,
        city=city
    )

    try:
        db.session.add(new_house)
        db.session.commit()
        return jsonify({'message': 'House added successfully!'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
        
@app.route('/houses', methods=['GET'])
def get_houses():
    user_id = request.args.get('user_id')  # Optional query parameter

    try:
        # Query houses, optionally filter by user_id
        if user_id:
            houses = House.query.filter_by(user_id=user_id).all()
        else:
            houses = House.query.all()

        # Convert query results to JSON format
        house_list = [
            {'house_id': house.house_id, 'user_id': house.user_id, 'city': house.city}
            for house in houses
        ]

        return jsonify(house_list), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500 '''

@app.route('/houses', methods=['POST'])
def add_house():
    data = request.get_json()

    # Validate incoming data
    required_fields = ['user_id', 'city', 'house_number']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    user_id = data['user_id']
    city = data['city']
    house_number = data['house_number']

    # Check if the user_id exists in the 'users' table
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': f'User with ID {user_id} does not exist'}), 404

    # Check if the house_number already exists
    existing_house = House.query.filter_by(house_number=house_number).first()
    if existing_house:
        return jsonify({'error': f'House number {house_number} already exists'}), 400

    # Insert data into the 'houses' table
    new_house = House(
        user_id=user_id,
        city=city,
        house_number=house_number
    )

    try:
        db.session.add(new_house)
        db.session.commit()
        return jsonify({'message': 'House added successfully!', 'house_id': new_house.house_id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
    
@app.route('/houses', methods=['GET'])
def get_houses():
    user_id = request.args.get('user_id')  # Optional query parameter

    try:
        # Query houses, optionally filter by user_id
        if user_id:
            houses = House.query.filter_by(user_id=user_id).all()
        else:
            houses = House.query.all()

        # Convert query results to JSON format
        house_list = [
            {
                'house_id': house.house_id,
                'user_id': house.user_id,
                'city': house.city,
                'house_number': house.house_number
            }
            for house in houses
        ]

        return jsonify(house_list), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

        
'''@app.route('/residents', methods=['POST'])
def add_resident():
    data = request.get_json()

    # Validate incoming data
    if not data or not data.get('house_id') or not data.get('first_name') or not data.get('last_name') or not data.get('email'):
        return jsonify({'error': 'Invalid data'}), 400

    house_id = data['house_id']
    first_name = data['first_name']
    last_name = data['last_name']
    email = data['email']

    # Check if the house_id exists in the 'houses' table
    house = House.query.get(house_id)
    if not house:
        return jsonify({'error': f'House with ID {house_id} does not exist'}), 404

    # Insert data into the 'residents' table
    new_resident = Resident(
        house_id=house_id,
        first_name=first_name,
        last_name=last_name,
        email=email
    )

    try:
        db.session.add(new_resident)
        db.session.commit()
        return jsonify({'message': 'Resident added successfully!'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
        
@app.route('/residents', methods=['GET'])
def get_residents():
    try:
        residents = Resident.query.all()
        residents_list = [{
            'resident_id': resident.resident_id,
            'house_id': resident.house_id,
            'first_name': resident.first_name,
            'last_name': resident.last_name,
            'email': resident.email
        } for resident in residents]

        return jsonify(residents_list), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
        
@app.route('/residents/house/<int:house_id>', methods=['GET'])
def get_residents_by_house(house_id):
    try:
        residents = Resident.query.filter_by(house_id=house_id).all()
        if not residents:
            return jsonify({'error': 'No residents found for this house'}), 404

        residents_list = [{
            'resident_id': resident.resident_id,
            'house_id': resident.house_id,
            'first_name': resident.first_name,
            'last_name': resident.last_name,
            'email': resident.email
        } for resident in residents]

        return jsonify(residents_list), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500 '''

@app.route('/residents', methods=['POST'])
def add_resident():
    data = request.get_json()

    # Validate incoming data
    required_fields = ['house_id', 'first_name', 'last_name', 'email', 'password']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    house_id = data['house_id']
    first_name = data['first_name']
    last_name = data['last_name']
    email = data['email']
    password = data['password']

    # Check if the house_id exists in the 'houses' table
    house = House.query.get(house_id)
    if not house:
        return jsonify({'error': f'House with ID {house_id} does not exist'}), 404

    # Check if the email is already in use
    if Resident.query.filter_by(email=email).first():
        return jsonify({'error': f'Email {email} is already registered'}), 400

    # Insert data into the 'residents' table
    new_resident = Resident(
        house_id=house_id,
        first_name=first_name,
        last_name=last_name,
        email=email,
        password=password  # Store password as-is
    )

    try:
        db.session.add(new_resident)
        db.session.commit()
        return jsonify({'message': 'Resident added successfully!'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
@app.route('/residents', methods=['GET'])
def get_residents():
    try:
        residents = Resident.query.all()
        residents_list = [{
            'resident_id': resident.resident_id,
            'house_id': resident.house_id,
            'first_name': resident.first_name,
            'last_name': resident.last_name,
            'email': resident.email
        } for resident in residents]

        return jsonify(residents_list), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
@app.route('/residents/house/<int:house_id>', methods=['GET'])
def get_residents_by_house(house_id):
    try:
        residents = Resident.query.filter_by(house_id=house_id).all()
        residents_list = [{
            'resident_id': resident.resident_id,
            'house_id': resident.house_id,
            'first_name': resident.first_name,
            'last_name': resident.last_name,
            'email': resident.email
        } for resident in residents]

        return jsonify(residents_list if residents else []), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
        
# Allowed device names (all lowercase for case-insensitive validation)
ALLOWED_DEVICE_NAMES = ['heater', 'washing machine', 'zibsee door', 'cistern tank']

# Route to add a new device
@app.route('/devices', methods=['POST'])
def add_device():
    data = request.get_json()

    # Normalize device name (convert to lowercase)
    device_name = data.get('device_name', '').lower()

    # Validate device name
    if device_name not in ALLOWED_DEVICE_NAMES:
        return jsonify({'error': 'Device is not configured with our database.'}), 400

    house_id = data.get('house_id')
    high_threshold = data.get('high_threshold')  # Optional
    low_threshold = data.get('low_threshold')    # Optional

    # Assign default thresholds based on the device name
    if device_name == 'washing machine' or device_name == 'zibsee door':
        high_threshold = high_threshold if high_threshold is not None else 1
        low_threshold = low_threshold if low_threshold is not None else 0
    elif device_name == 'cistern tank':
        high_threshold = high_threshold if high_threshold is not None else 5000
        low_threshold = low_threshold if low_threshold is not None else 0
    elif device_name == 'heater':
        high_threshold = high_threshold if high_threshold is not None else 35
        low_threshold = low_threshold if low_threshold is not None else 15

    # Validate low_threshold and high_threshold based on device type
    if device_name == 'heater':
        if low_threshold < 15:
            return jsonify({'error': 'For heater, low threshold cannot be less than 15.'}), 400
        if high_threshold > 35:
            return jsonify({'error': 'For heater, high threshold cannot be greater than 35.'}), 400
    elif device_name == 'cistern tank':
        if low_threshold < 0:
            return jsonify({'error': 'For cistern tank, low threshold cannot be less than 0.'}), 400
        if high_threshold > 5000:
            return jsonify({'error': 'For cistern tank, high threshold cannot be greater than 5000.'}), 400
    elif device_name == 'washing machine' or device_name == 'zibsee door':
        if low_threshold != 0:
            return jsonify({'error': 'For washing machine/zibsee door, low threshold must be 0.'}), 400
        if high_threshold != 1:
            return jsonify({'error': 'For washing machine/zibsee door, high threshold must be 1.'}), 400

    # Validate foreign key constraint for house_id
    house = House.query.get(house_id)
    if not house:
        return jsonify({'error': f'House with ID {house_id} does not exist.'}), 400

    # Create the new device entry
    new_device = Device(
        house_id=house_id,
        device_name=device_name,
        high_threshold=high_threshold,
        low_threshold=low_threshold
    )

    try:
        db.session.add(new_device)
        db.session.commit()
        return jsonify({'message': 'Device added successfully!'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# Route to retrieve all devices
@app.route('/devices', methods=['GET'])
def get_devices():
    devices = Device.query.all()
    results = [
        {
            'device_id': device.device_id,
            'house_id': device.house_id,
            'device_name': device.device_name,
            'high_threshold': device.high_threshold,
            'low_threshold': device.low_threshold
        } for device in devices
    ]
    return jsonify(results)


# API to retrieve the house_id when device_id is provided
@app.route('/devices/<int:device_id>/house', methods=['GET'])
def get_house_id_by_device_id(device_id):
    device = Device.query.get(device_id)
    if not device:
        return jsonify({'error': f'Device with ID {device_id} does not exist.'}), 404

    return jsonify({'house_id': device.house_id})


# API to retrieve high_threshold and low_threshold values for a device by device_id
@app.route('/devices/<int:device_id>/thresholds', methods=['GET'])
def get_thresholds_by_device_id(device_id):
    device = Device.query.get(device_id)
    if not device:
        return jsonify({'error': f'Device with ID {device_id} does not exist.'}), 404

    return jsonify({
        'high_threshold': device.high_threshold,
        'low_threshold': device.low_threshold
    })

# API to create new notification preferences
@app.route('/notification_preferences', methods=['POST'])
def create_notification_preference():
    data = request.get_json()

    # Check if the resident_id exists in the resident table
    resident = Resident.query.get(data['resident_id'])
    if not resident:
        return jsonify({"message": "Resident ID does not exist"}), 400

    # Check if the device_id exists in the devices table
    device = Devices.query.get(data['device_id'])
    if not device:
        return jsonify({"message": "Device ID does not exist"}), 400

    # Create a new notification preference
    new_preference = NotificationPreferences(
        resident_id=data['resident_id'],
        device_id=data['device_id'],
        frequency=data['frequency'],
        last_notification_time=data['last_notification_time']
    )

    db.session.add(new_preference)
    db.session.commit()

    return jsonify({"message": "Notification preference created successfully", "preference_id": new_preference.preference_id}), 201

# API to create sensor metadata
@app.route('/sensor_metadata', methods=['POST'])
def create_sensor():
    data = request.get_json()

    # Validate house_id
    house = House.query.get(data['house_id'])
    if not house:
        return jsonify({"message": "House ID does not exist"}), 400

    # Validate device_id if provided
    device_id = data.get('device_id')
    if device_id:
        device = Devices.query.get(device_id)
        if not device:
            return jsonify({"message": "Device ID does not exist"}), 400

    new_sensor = SensorMetadata(
        sensor_type=data['sensor_type'],
        location=data['location'],
        manufacturer=data['manufacturer'],
        model=data['model'],
        installation_date=data['installation_date'],
        house_id=data['house_id'],
        device_id=device_id
    )

    db.session.add(new_sensor)
    db.session.commit()

    return jsonify({"message": "Sensor metadata added successfully", "sensor_id": new_sensor.sensor_id}), 201

# Update APIs for validation
@app.route('/notification_preferences/<int:device_id>', methods=['PUT'])
def update_last_notification_time(device_id):
    data = request.get_json()

    # Validate device_id
    device = Devices.query.get(device_id)
    if not device:
        return jsonify({"message": "Device ID does not exist"}), 400

    preference = NotificationPreferences.query.filter_by(device_id=device_id).first()
    if not preference:
        return jsonify({"message": "Notification preference not found for this device ID"}), 404

    new_time = data.get('last_notification_time')
    if not new_time:
        return jsonify({"message": "New last_notification_time is required"}), 400

    preference.last_notification_time = new_time
    db.session.commit()

    return jsonify({"message": "Notification time updated successfully"}), 200

@app.route('/sensor_metadata/<int:sensor_id>', methods=['PUT'])
def update_sensor(sensor_id):
    data = request.get_json()

    sensor = SensorMetadata.query.get(sensor_id)
    if not sensor:
        return jsonify({"message": "Sensor not found"}), 404

    # Validate house_id if updated
    house_id = data.get('house_id')
    if house_id:
        house = House.query.get(house_id)
        if not house:
            return jsonify({"message": "House ID does not exist"}), 400

    # Validate device_id if updated
    device_id = data.get('device_id')
    if device_id:
        device = Devices.query.get(device_id)
        if not device:
            return jsonify({"message": "Device ID does not exist"}), 400

    sensor.sensor_type = data.get('sensor_type', sensor.sensor_type)
    sensor.location = data.get('location', sensor.location)
    sensor.manufacturer = data.get('manufacturer', sensor.manufacturer)
    sensor.model = data.get('model', sensor.model)
    sensor.installation_date = data.get('installation_date', sensor.installation_date)
    sensor.house_id = house_id or sensor.house_id
    sensor.device_id = device_id or sensor.device_id

    db.session.commit()

    return jsonify({"message": "Sensor metadata updated successfully"}), 200

'''# Government Letters Endpoints
@app.route('/government_letters', methods=['POST'])
def create_government_letter():
    data = request.get_json()

    # Check if the resident_id exists in the resident table
    resident = Resident.query.get(data['resident_id'])
    if not resident:
        return jsonify({"message": "Resident ID does not exist"}), 400

    # Create a new government letter
    new_letter = GovernmentLetters(
        resident_id=data['resident_id'],
        letter_type=data['letter_type'],
        letter_content=data['letter_content'],
        received_at=data['received_at']
    )

    db.session.add(new_letter)
    db.session.commit()

    return jsonify({"message": "Government letter created successfully", "letter_id": new_letter.letter_id}), 201

@app.route('/government_letters', methods=['GET'])
def get_all_government_letters():
    letters = GovernmentLetters.query.all()
    result = []
    for letter in letters:
        result.append({
            "letter_id": letter.letter_id,
            "resident_id": letter.resident_id,
            "letter_type": letter.letter_type,
            "letter_content": letter.letter_content,
            "received_at": str(letter.received_at)
        })
    return jsonify(result)

@app.route('/government_letters/<int:letter_id>', methods=['GET'])
def get_government_letter_by_id(letter_id):
    letter = GovernmentLetters.query.get(letter_id)
    if not letter:
        return jsonify({"message": "Letter not found"}), 404

    return jsonify({
        "letter_id": letter.letter_id,
        "resident_id": letter.resident_id,
        "letter_type": letter.letter_type,
        "letter_content": letter.letter_content,
        "received_at": str(letter.received_at)
    })

@app.route('/government_letters/<int:letter_id>', methods=['PUT'])
def update_government_letter(letter_id):
    data = request.get_json()

    letter = GovernmentLetters.query.get(letter_id)
    if not letter:
        return jsonify({"message": "Letter not found"}), 404

    letter.letter_type = data.get('letter_type', letter.letter_type)
    letter.letter_content = data.get('letter_content', letter.letter_content)
    letter.received_at = data.get('received_at', letter.received_at)

    db.session.commit()

    return jsonify({"message": "Letter updated successfully"}), 200

@app.route('/government_letters/<int:letter_id>', methods=['DELETE'])
def delete_government_letter(letter_id):
    letter = GovernmentLetters.query.get(letter_id)
    if not letter:
        return jsonify({"message": "Letter not found"}), 404

    db.session.delete(letter)
    db.session.commit()

    return jsonify({"message": "Letter deleted successfully"}), 200 '''

@app.route('/government_letters', methods=['GET'])
def get_all_government_letters():
    letters = GovernmentLetters.query.all()
    result = []
    for letter in letters:
        result.append({
            "letter_id": letter.letter_id,
            "user_id": letter.user_id,  # Corrected to user_id
            "letter_type": letter.letter_type,
            "letter_content": letter.letter_content,
            "received_at": str(letter.received_at)
        })
    return jsonify(result), 200

@app.route('/government_letters/<int:letter_id>', methods=['GET'])
def get_government_letter_by_id(letter_id):
    letter = GovernmentLetters.query.get(letter_id)
    if not letter:
        return jsonify({"message": "Letter not found"}), 404

    return jsonify({
        "letter_id": letter.letter_id,
        "user_id": letter.user_id,  # Corrected to user_id
        "letter_type": letter.letter_type,
        "letter_content": letter.letter_content,
        "received_at": str(letter.received_at)
    }), 200

@app.route('/government_letters/user/<int:user_id>', methods=['GET'])
def get_government_letters_by_user_id(user_id):
    try:
        # Query the database for government letters by user_id
        letters = GovernmentLetters.query.filter_by(user_id=user_id).all()

        if not letters:
            return jsonify({"message": f"No government letters found for user_id {user_id}"}), 404

        # Format the response
        result = []
        for letter in letters:
            result.append({
                "letter_id": letter.letter_id,
                "user_id": letter.user_id,
                "letter_type": letter.letter_type,
                "letter_content": letter.letter_content,
                "received_at": str(letter.received_at)
            })

        return jsonify({
            "message": f"Government letters retrieved for user_id {user_id}",
            "letters": result
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/government_letters/<int:letter_id>', methods=['DELETE'])
def delete_government_letter(letter_id):
    letter = GovernmentLetters.query.get(letter_id)
    if not letter:
        return jsonify({"message": "Letter not found"}), 404

    try:
        db.session.delete(letter)
        db.session.commit()
        return jsonify({"message": "Letter deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


def send_notification(event):
    # Logic for sending a notification (e.g., logging, API call, etc.)
    print(f"Notification: Reminder for event '{event.event_title}' scheduled at {event.event_time} on {event.event_date}.")


# Schedule a notification 10 minutes before the event
def schedule_notification(event):
    event_datetime = datetime.combine(event.event_date, event.event_time)
    notify_time = event_datetime - timedelta(minutes=10)
    if notify_time > datetime.now():
        scheduler.add_job(
            func=send_notification,
            trigger='date',
            run_date=notify_time,
            args=[event],
            id=f"notification_{event.calendar_id}",
            replace_existing=True
        )


# Calendar Endpoints
@app.route('/calendar', methods=['POST'])
def create_event():
    data = request.get_json()

    # Check if the resident_id exists in the resident table
    resident = Resident.query.get(data['resident_id'])
    if not resident:
        return jsonify({"message": "Resident ID does not exist"}), 400

    new_event = Calendar(
        resident_id=data['resident_id'],
        event_title=data['event_title'],
        event_date=datetime.strptime(data['event_date'], "%Y-%m-%d").date(),
        event_time=datetime.strptime(data['event_time'], "%H:%M:%S").time(),
        event_description=data['event_description']
    )

    db.session.add(new_event)
    db.session.commit()

    # Schedule notification for this event
    schedule_notification(new_event)

    return jsonify({"message": "Event created successfully", "calendar_id": new_event.calendar_id}), 201


@app.route('/calendar', methods=['GET'])
def get_all_events():
    events = Calendar.query.all()
    result = []
    for event in events:
        result.append({
            "calendar_id": event.calendar_id,
            "resident_id": event.resident_id,
            "event_title": event.event_title,
            "event_date": str(event.event_date),
            "event_time": str(event.event_time),
            "event_description": event.event_description
        })
    return jsonify(result)


@app.route('/calendar/<int:calendar_id>', methods=['GET'])
def get_event_by_id(calendar_id):
    event = Calendar.query.get(calendar_id)
    if not event:
        return jsonify({"message": "Event not found"}), 404

    return jsonify({
        "calendar_id": event.calendar_id,
        "resident_id": event.resident_id,
        "event_title": event.event_title,
        "event_date": str(event.event_date),
        "event_time": str(event.event_time),
        "event_description": event.event_description
    })


@app.route('/calendar/<int:calendar_id>', methods=['PUT'])
def update_event(calendar_id):
    data = request.get_json()

    event = Calendar.query.get(calendar_id)
    if not event:
        return jsonify({"message": "Event not found"}), 404

    event.event_title = data.get('event_title', event.event_title)
    event.event_date = datetime.strptime(data.get('event_date', event.event_date), "%Y-%m-%d").date()
    event.event_time = datetime.strptime(data.get('event_time', event.event_time), "%H:%M:%S").time()
    event.event_description = data.get('event_description', event.event_description)

    db.session.commit()

    # Reschedule notification for this event
    schedule_notification(event)

    return jsonify({"message": "Event updated successfully"}), 200


@app.route('/calendar/<int:calendar_id>', methods=['DELETE'])
def delete_event(calendar_id):
    event = Calendar.query.get(calendar_id)
    if not event:
        return jsonify({"message": "Event not found"}), 404

    # Remove the scheduled job if it exists
    job_id = f"notification_{calendar_id}"
    scheduler.remove_job(job_id) if scheduler.get_job(job_id) else None

    db.session.delete(event)
    db.session.commit()

    return jsonify({"message": "Event deleted successfully"}), 200

@app.route('/login/resident', methods=['POST'])
def login_resident():
    data = request.get_json()

    # Validate incoming data
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400

    email = data['email']
    password = data['password']

    # Check if a resident exists with the given email
    resident = Resident.query.filter_by(email=email).first()
    if not resident:
        return jsonify({'error': 'Invalid email or password'}), 401

    # Compare the provided password with the stored password
    if resident.password != password:  # Comparing plain text passwords
        return jsonify({'error': 'Invalid email or password'}), 401

    # If valid credentials, return a success message
    return jsonify({'message': 'Login successful', 'resident_id': resident.resident_id}), 200

@app.route('/login/owner', methods=['POST'])
def login_owner():
    data = request.get_json()

    # Validate incoming data
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400

    email = data['email']
    password = data['password']

    # Check if an owner exists with the given email
    owner =User.query.filter_by(email=email).first()
    if not owner:
        return jsonify({'error': 'Invalid email or password'}), 401

    # Compare the provided password with the stored password
    if owner.password != password:  # Comparing plain text passwords
        return jsonify({'error': 'Invalid email or password'}), 401

    # If valid credentials, return a success message
    return jsonify({'message': 'Login successful', 'owner_id': owner.owner_id}), 200

@app.route('/residents', methods=['POST'])
def get_residents():
    # Get login credentials from the request body
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400

    email = data['email']
    password = data['password']

    # Check if the government user exists in the database
    government_user = GovernmentUser.query.filter_by(email=email).first()
    if not government_user or government_user.password != password:
        return jsonify({'error': 'Invalid email or password'}), 401

    # Fetch all residents from the database
    residents = Resident.query.all()
    if not residents:
        return jsonify({'message': 'No residents found'}), 404

    # Return all residents' details
    residents_list = [
        {
            'resident_id': resident.resident_id,
            'first_name': resident.first_name,
            'last_name': resident.last_name,
            'email': resident.email,
            'house_id': resident.house_id
        }
        for resident in residents
    ]

    return jsonify(residents_list), 200

@app.route('/houses', methods=['POST'])
def get_houses():
    # Get login credentials from the request body
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400

    email = data['email']
    password = data['password']

    # Check if the government user exists in the database
    government_user = GovernmentUser.query.filter_by(email=email).first()
    if not government_user or government_user.password != password:
        return jsonify({'error': 'Invalid email or password'}), 401

    # Fetch all houses from the database
    houses = House.query.all()
    if not houses:
        return jsonify({'message': 'No houses found'}), 404

    # Return all houses' details
    houses_list = [
        {
            'house_id': house.house_id,
            'address': house.address,
            'city': house.city,
            'state': house.state,
            'postal_code': house.postal_code,
            'owner_id': house.owner_id
        }
        for house in houses
    ]

    return jsonify(houses_list), 200

@app.route('/government_letters', methods=['POST'])
def get_government_letters():
    # Get login credentials from the request body
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400

    email = data['email']
    password = data['password']

    # Check if the government user exists in the database
    government_user = GovernmentUser.query.filter_by(email=email).first()
    if not government_user or government_user.password != password:
        return jsonify({'error': 'Invalid email or password'}), 401

    # Fetch all government letters from the database
    letters = GovernmentLetters.query.all()
    if not letters:
        return jsonify({'message': 'No government letters found'}), 404

    # Return all government letter details
    letters_list = [
        {
            'letter_id': letter.letter_id,
            'resident_id': letter.resident_id,
            'letter_type': letter.letter_type,
            'letter_content': letter.letter_content,
            'received_at': letter.received_at
        }
        for letter in letters
    ]

    return jsonify(letters_list), 200

# API Endpoint to fetch users based on credentials
@app.route('/users', methods=['POST'])
def get_users():
    # Get login credentials from the request body
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400

    email = data['email']
    password = data['password']

    # Check if the government user exists and validates credentials
    government_user = GovernmentUser.query.filter_by(email=email).first()
    if not government_user or government_user.password != password:
        return jsonify({'error': 'Invalid email or password'}), 401

    # Fetch all users from the database
    users = User.query.all()
    if not users:
        return jsonify({'message': 'No users found'}), 404

    # Return all users' details
    users_list = [
        {
            'user_id': user.user_id,
            'username': user.username,
            'email': user.email,
            'created_at': user.created_at
        }
        for user in users
    ]

    return jsonify(users_list), 200

# Teardown function to close and remove the session at the end of each request
@app.teardown_appcontext
def shutdown_session(exception=None):
    db.session.remove()

if __name__ == '__main__':
    app.run(debug=True)

