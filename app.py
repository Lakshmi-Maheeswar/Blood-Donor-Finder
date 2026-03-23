import os
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv

from models import db, User, BloodRequest, DonationHistory
from forms import LoginForm, RegistrationForm, DonorProfileForm, BloodRequestForm
from utils import haversine, get_coords, get_compatible_donors, send_alert_email

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///blood_donor_finder.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Email configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_USERNAME')

from flask_mail import Mail
mail = Mail(app)

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid username or password', 'danger')
    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = RegistrationForm()
    if form.validate_on_submit():
        lat, lon = get_coords(form.city.data)
        user = User(
            username=form.username.data,
            email=form.email.data,
            role=form.role.data,
            blood_group=form.blood_group.data,
            city=form.city.data,
            latitude=lat,
            longitude=lon
        )
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
            flash('Registration successful!', 'success')
            return redirect(url_for('login'))
        except Exception:
            db.session.rollback()
            flash('Username or email already exists. Please try again.', 'danger')
    return render_template('register.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'donor':
        # Check auto-cooldown logic
        if current_user.last_donation_date:
            cooldown_period = timedelta(days=56)
            if datetime.now(timezone.utc) - current_user.last_donation_date.replace(tzinfo=timezone.utc) < cooldown_period:
                current_user.is_available = False
                db.session.commit()
        return render_template('donor_dashboard.html')
    else:
        requests = BloodRequest.query.filter_by(requester_id=current_user.id).all()
        return render_template('requester_dashboard.html', requests=requests)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if current_user.role != 'donor':
        return redirect(url_for('dashboard'))
    form = DonorProfileForm(obj=current_user)
    if form.validate_on_submit():
        if form.city.data != current_user.city:
            lat, lon = get_coords(form.city.data)
            current_user.latitude = lat
            current_user.longitude = lon
            current_user.city = form.city.data
        current_user.is_available = form.is_available.data
        db.session.commit()
        flash('Profile updated!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('profile.html', form=form)

@app.route('/post_request', methods=['GET', 'POST'])
@login_required
def post_request():
    if current_user.role != 'requester':
        return redirect(url_for('dashboard'))
    form = BloodRequestForm()
    if form.validate_on_submit():
        lat, lon = get_coords(form.city.data)
        new_request = BloodRequest(
            requester_id=current_user.id,
            blood_group=form.blood_group.data,
            urgency=form.urgency.data,
            city=form.city.data,
            hospital=form.hospital.data,
            latitude=lat,
            longitude=lon
        )
        db.session.add(new_request)
        db.session.commit()
        
        # Email matching donors within 50km
        compatible_groups = get_compatible_donors(form.blood_group.data)
        donors = User.query.filter(User.role == 'donor', User.blood_group.in_(compatible_groups), User.is_available == True).all()
        for donor in donors:
            if donor.latitude and donor.longitude and new_request.latitude and new_request.longitude:
                distance = haversine(new_request.latitude, new_request.longitude, donor.latitude, donor.longitude)
                if distance <= 50: # 50km radius
                    send_alert_email(mail, donor.email, current_user.username, form.blood_group.data, form.city.data, form.hospital.data)
        
        flash('Blood request posted and nearby donors notified!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('post_request.html', form=form)

@app.route('/search_donors/<int:request_id>')
@login_required
def search_donors(request_id):
    blood_request = BloodRequest.query.get_or_404(request_id)
    compatible_groups = get_compatible_donors(blood_request.blood_group)
    all_donors = User.query.filter(User.role == 'donor', User.blood_group.in_(compatible_groups), User.is_available == True).all()
    
    nearby_donors = []
    for donor in all_donors:
        if donor.latitude and donor.longitude and blood_request.latitude and blood_request.longitude:
            distance = haversine(blood_request.latitude, blood_request.longitude, donor.latitude, donor.longitude)
            if distance <= 100: # Search radius 100km
                donor_data = {
                    'id': donor.id,
                    'username': donor.username,
                    'blood_group': donor.blood_group,
                    'city': donor.city,
                    'lat': donor.latitude,
                    'lon': donor.longitude,
                    'distance': f"{distance:.2f} km"
                }
                nearby_donors.append(donor_data)
    
    return render_template('search_results.html', blood_request=blood_request, donors=nearby_donors)

@app.route('/mark_donated/<int:request_id>/<int:donor_id>', methods=['POST'])
@login_required
def mark_donated(request_id, donor_id):
    if current_user.role != 'requester':
        return jsonify({'error': 'Unauthorized'}), 403
    
    blood_request = BloodRequest.query.get_or_404(request_id)
    donor = User.query.get_or_404(donor_id)
    
    if blood_request.requester_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403

    # Update donation history
    donation = DonationHistory(donor_id=donor.id, request_id=blood_request.id)
    db.session.add(donation)
    
    # Update donor status for cooldown
    donor.last_donation_date = datetime.now(timezone.utc)
    donor.is_available = False
    donor.badge_count += 1
    
    # Close request
    blood_request.status = 'Fulfilled'
    
    db.session.commit()
    flash('Donation recorded. Cooldown started for donor.', 'success')
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)
