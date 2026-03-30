🩸 Blood Donor Finder
Introduction
Blood Donor Finder is a full-stack web application that connects blood requesters with nearby, compatible donors in real time. It automates donor discovery using location-based search, blood group compatibility matching, and instant email notifications to ensure critical blood requirements are met quickly and efficiently.

Tech Stack
Backend: Python, Flask
Database: SQLite, SQLAlchemy (ORM)
Authentication: Flask-Login, Werkzeug (password hashing)
Forms: Flask-WTF, WTForms
Email: Flask-Mail (Gmail SMTP)
Frontend: HTML, CSS, Jinja2 Templates
Maps: Leaflet.js
Geocoding: Nominatim (OpenStreetMap API)
Distance Calculation: Haversine Formula
Features
Role-based registration and dashboards (Donor / Requester)
Location-based donor search within 100 km radius
Interactive map visualization of nearby donors
Automated email alerts to compatible donors within 50 km
Blood group compatibility matching
56-day donation cooldown auto-enforcement
Donor badge/gamification system
Request lifecycle management (Post → Search → Fulfill)
Project Structure
project/
├── app.py           # Main Flask application with all routes
├── models.py        # Database models (User, BloodRequest, DonationHistory)
├── forms.py         # WTForms for login, registration, profile, blood request
├── utils.py         # Utility functions (haversine, geocoding, compatibility, email)
├── templates/       # Jinja2 HTML templates
├── static/          # CSS and static assets
├── instance/        # SQLite database file
└── .env             # Environment variables (not committed)

Setup & Installation

Clone the repository:
git clone https://github.com/Lakshmi-Maheeswar/Blood-Donor-Finder
cd project

Create and activate a virtual environment:
python -m venv venv
source venv/bin/activate

Install dependencies:
pip install flask flask-sqlalchemy flask-login flask-wtf flask-mail python-dotenv
Create a .env file with the following variables
SECRET_KEY=your-secret-key
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password

Run the application:
python app.py

Open http://localhost:5000 in your browser

Usage
Donors: Register → Set availability → Get notified via email when a matching request is posted nearby
Requesters: Register → Post a blood request → Search nearby donors on map → Mark donation as completed
