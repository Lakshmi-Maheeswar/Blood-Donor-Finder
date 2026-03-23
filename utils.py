import math
import requests
from flask_mail import Message

def haversine(lat1, lon1, lat2, lon2):
    # Radius of the Earth in km
    R = 6371.0
    
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi / 2.0)**2 + \
        math.cos(phi1) * math.cos(phi2) * \
        math.sin(delta_lambda / 2.0)**2
    
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    distance = R * c
    return distance

def get_coords(city_name):
    # Fallback coordinates for common cities (used when API is unreachable)
    fallback_coords = {
        'vijayawada': (16.5062, 80.6480),
        'hyderabad': (17.3850, 78.4867),
        'bangalore': (12.9716, 77.5946),
        'chennai': (13.0827, 80.2707),
        'mumbai': (19.0760, 72.8777),
        'delhi': (28.7041, 77.1025),
        'kolkata': (22.5726, 88.3639),
        'pune': (18.5204, 73.8567),
        'guntur': (16.3067, 80.4365),
        'visakhapatnam': (17.6868, 83.2185),
    }

    # Try the Nominatim API first
    url = f"https://nominatim.openstreetmap.org/search?q={city_name}&format=json&limit=1"
    headers = {'User-Agent': 'BloodDonorFinder/1.0'}
    try:
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200 and response.json():
            data = response.json()[0]
            return float(data['lat']), float(data['lon'])
    except Exception as e:
        print(f"Geocoding error: {e}")

    # Fallback to known coordinates
    coords = fallback_coords.get(city_name.strip().lower())
    if coords:
        print(f"Using fallback coordinates for {city_name}")
        return coords
    return None, None

def get_compatible_donors(blood_group):
    # Returns a list of blood groups that can donate to the given blood_group
    compatibility = {
        'A+': ['A+', 'A-', 'O+', 'O-'],
        'A-': ['A-', 'O-'],
        'B+': ['B+', 'B-', 'O+', 'O-'],
        'B-': ['B-', 'O-'],
        'AB+': ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'],
        'AB-': ['A-', 'B-', 'AB-', 'O-'],
        'O+': ['O+', 'O-'],
        'O-': ['O-']
    }
    return compatibility.get(blood_group, [])

def send_alert_email(mail, donor_email, requester_name, blood_group, city, hospital):
    msg = Message(
        subject="Urgent: Blood Donation Request Match!",
        recipients=[donor_email],
        body=f"Hello,\n\nA matching blood request has been posted by {requester_name} for blood group {blood_group} in {city} at {hospital}.\n\nPlease login to the Blood Donor Finder app to accept or decline the request.\n\nThank you!"
    )
    try:
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Email sending failed: {e}")
        return False
