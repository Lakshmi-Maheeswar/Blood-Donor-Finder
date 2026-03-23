from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'donor' or 'requester'
    blood_group = db.Column(db.String(5), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    is_available = db.Column(db.Boolean, default=True)
    last_donation_date = db.Column(db.DateTime, nullable=True)
    badge_count = db.Column(db.Integer, default=0)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class BloodRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    requester_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    blood_group = db.Column(db.String(5), nullable=False)
    urgency = db.Column(db.String(20), nullable=False)  # 'Low', 'Medium', 'High'
    city = db.Column(db.String(100), nullable=False)
    hospital = db.Column(db.String(200), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='Open')  # 'Open', 'Fulfilled', 'Canceled'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    requester = db.relationship('User', backref=db.backref('blood_requests', lazy=True))

class DonationHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    request_id = db.Column(db.Integer, db.ForeignKey('blood_request.id'), nullable=False)
    donation_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    donor = db.relationship('User', backref=db.backref('donations', lazy=True))
    request = db.relationship('BloodRequest', backref=db.backref('donations', lazy=True))
