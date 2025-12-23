from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey
from datetime import datetime
from database import Base

class Organization(Base):
    __tablename__ = "organizations"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    address = Column(String(300))
    contact_phone = Column(String(20))
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Building(Base):
    __tablename__ = "buildings"
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey('organizations.id'))
    name = Column(String(200), nullable=False)
    address = Column(String(300))
    floors = Column(Integer)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Room(Base):
    __tablename__ = "rooms"
    id = Column(Integer, primary_key=True, index=True)
    building_id = Column(Integer, ForeignKey('buildings.id'))
    name = Column(String(200), nullable=False)
    room_type = Column(String(50))
    floor = Column(Integer)
    area = Column(Float)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    phone = Column(String(20))
    role = Column(String(20), nullable=False)  # 'admin' or 'responsible'
    specialization = Column(String(50))
    telegram_chat_id = Column(String(50))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Sensor(Base):
    __tablename__ = "sensors"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)
    room_id = Column(Integer, ForeignKey('rooms.id'))
    normal_min = Column(Float)
    normal_max = Column(Float)
    critical_min = Column(Float)
    critical_max = Column(Float)
    current_value = Column(Float)
    status = Column(String(20), default="normal")
    is_active = Column(Boolean, default=True)
    responsible_user_id = Column(Integer, ForeignKey('users.id'))
    created_at = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow)

class Device(Base):
    __tablename__ = "devices"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)
    room_id = Column(Integer, ForeignKey('rooms.id'))
    status = Column(String(20), default="off")
    power_rating = Column(Float)
    current_power = Column(Float, default=0)
    max_power = Column(Float)
    auto_shutdown = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    responsible_user_id = Column(Integer, ForeignKey('users.id'))

class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(Integer, ForeignKey('sensors.id'))
    value = Column(Float, nullable=False)
    severity = Column(String(20), default="normal")
    timestamp = Column(DateTime, default=datetime.utcnow)
    is_processed = Column(Boolean, default=False)
    message = Column(Text)

class NotificationRule(Base):
    __tablename__ = "notification_rules"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    sensor_type = Column(String(50))
    condition = Column(String(100))
    severity = Column(String(20))
    message_template = Column(Text)
    user_specialization = Column(String(50))
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=1)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey('events.id'))
    user_id = Column(Integer, ForeignKey('users.id'))
    message = Column(Text, nullable=False)
    status = Column(String(20), default="pending")
    notification_type = Column(String(20), default="telegram")
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_at = Column(DateTime)