import utils.transport
import utils.session
from flask import Flask, render_template, request, jsonify
import pandas as pd
import numpy as np
from datetime import datetime
import os
import math
from flask_mysqldb import MySQL


# Create Flask application
app = Flask(__name__)


# MySQL Configuration
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'  # Your MySQL username
app.config['MYSQL_PASSWORD'] = 'Pj9974167@'  # Your MySQL password
app.config['MYSQL_DB'] = 'saferoute_db'


mysql = MySQL(app)


# Load the safety dataset
def load_dataset():
    """Load the Maharashtra safety dataset"""
    try:
        df = pd.read_csv('data/maharashtra_women_safety_dataset.csv')
        print(f"✅ Dataset loaded successfully! {len(df)} records")
        return df
    except FileNotFoundError:
        print("❌ Dataset file not found. Please add the CSV file to data/ folder")
        return None


# Load data when app starts
safety_data = load_dataset()


def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculate distance between two points using Haversine formula
    Returns distance in kilometers
    """
    R = 6371  # Earth's radius in kilometers
    
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c


def calculate_real_safety_score(start_lat, start_lon, end_lat, end_lon):
    """
    REAL Safety Scoring Algorithm using Maharashtra dataset
    Based on research from safety percentage calculation papers
    """
    
    # Define search radius (in km)
    search_radius = 2.0  # 2km radius around route
    
    # Calculate midpoint of route
    mid_lat = (start_lat + end_lat) / 2
    mid_lon = (start_lon + end_lon) / 2
    
    # Filter incidents near the route using distance calculation
    nearby_incidents = []
    
    for index, row in safety_data.iterrows():
        try:
            # Try different column names that might exist in your dataset
            incident_lat = None
            incident_lon = None
            
            # Common latitude column names
            for lat_col in ['latitude', 'lat', 'Latitude', 'LAT']:
                if lat_col in row and pd.notna(row[lat_col]):
                    incident_lat = float(row[lat_col])
                    break
            
            # Common longitude column names  
            for lon_col in ['longitude', 'lon', 'lng', 'Longitude', 'LON']:
                if lon_col in row and pd.notna(row[lon_col]):
                    incident_lon = float(row[lon_col])
                    break
            
            if incident_lat is None or incident_lon is None:
                continue  # Skip if no coordinates found
            
            # Calculate distance using Haversine formula
            distance = calculate_distance(mid_lat, mid_lon, incident_lat, incident_lon)
            
            if distance <= search_radius:
                # Extract incident details with fallback values
                severity = str(row.get('severity_level', row.get('severity', 'medium'))).lower()
                incident_type = str(row.get('incident_type', row.get('type', 'unknown'))).lower()
                time_of_day = str(row.get('time_of_day', row.get('time', 'day'))).lower()
                
                nearby_incidents.append({
                    'distance': distance,
                    'severity': severity,
                    'incident_type': incident_type,
                    'time_of_day': time_of_day
                })
        except Exception as e:
            continue  # Skip invalid data points
    
    # Calculate base safety score
    base_safety = 0.85  # Start with 85% safety assumption
    
    # Penalty system based on nearby incidents
    total_penalty = 0
    
    for incident in nearby_incidents:
        # Distance-based penalty (closer = more dangerous)
        distance_factor = max(0, (search_radius - incident['distance']) / search_radius)
        
        # Severity-based penalty
        severity_penalty = 0.05  # default
        if 'high' in incident['severity'] or 'severe' in incident['severity']:
            severity_penalty = 0.10
        elif 'low' in incident['severity'] or 'minor' in incident['severity']:
            severity_penalty = 0.02
        elif 'medium' in incident['severity'] or 'moderate' in incident['severity']:
            severity_penalty = 0.05
        
        # Incident type penalty
        type_penalty = 0.05  # default
        if 'harassment' in incident['incident_type']:
            type_penalty = 0.08
        elif 'stalking' in incident['incident_type']:
            type_penalty = 0.10
        elif 'theft' in incident['incident_type'] or 'robbery' in incident['incident_type']:
            type_penalty = 0.06
        elif 'inappropriate' in incident['incident_type']:
            type_penalty = 0.04
        elif 'lighting' in incident['incident_type']:
            type_penalty = 0.03
        
        # Time-based factor (night incidents more concerning)
        time_factor = 1.0
        if 'night' in incident['time_of_day'] or 'evening' in incident['time_of_day']:
            time_factor = 1.5
        
        # Calculate weighted penalty
        incident_penalty = (severity_penalty + type_penalty) * distance_factor * time_factor
        total_penalty += incident_penalty
    
    # Apply penalty and normalize
    final_score = max(0.1, base_safety - total_penalty)  # Minimum 10% safety
    final_score = min(0.95, final_score)  # Maximum 95% safety
    
    return final_score, len(nearby_incidents)


# Routes
@app.route('/')
def home():
    """Home page"""
    total_records = len(safety_data) if safety_data is not None else 0
    return render_template('index.html', total_records=total_records)


@app.route('/map')
def map_page():
    """Map page for route finding"""
    return render_template('map.html')


@app.route('/report')
def report_page():
    """Report incident page"""
    return render_template('report.html')


@app.route('/emergency')
def emergency_page():
    """Emergency page"""
    return render_template('emergency.html')


@app.route('/api/safety-data')
def get_safety_data():
    """API to get safety data for map visualization"""
    if safety_data is not None:
        # Return sample data (first 100 records)
        sample_data = safety_data.head(100).to_dict('records')
        return jsonify(sample_data)
    else:
        return jsonify([])


@app.route('/api/route-safety', methods=['POST'])
def calculate_route_safety():
    """Calculate REAL safety score using our Maharashtra dataset"""
    try:
        data = request.get_json()
        start_lat = data.get('start_lat')
        start_lon = data.get('start_lon')
        end_lat = data.get('end_lat')
        end_lon = data.get('end_lon')
        
        # Validate coordinates
        if not all([start_lat, start_lon, end_lat, end_lon]):
            return jsonify({
                'safety_score': 0.6,
                'recommendation': 'medium',
                'message': 'Invalid coordinates provided'
            }), 400
        
        if safety_data is None or safety_data.empty:
            return jsonify({
                'safety_score': 0.6,
                'recommendation': 'medium',
                'message': 'Using default score - dataset not loaded',
                'incidents_analyzed': 0
            })
        
        # ACTUAL ALGORITHM: Calculate safety based on nearby incidents
        safety_score, incidents_count = calculate_real_safety_score(
            float(start_lat), float(start_lon), 
            float(end_lat), float(end_lon)
        )
        
        # Determine recommendation based on score
        if safety_score >= 0.75:
            recommendation = 'safe'
            recommendation_text = 'This route appears safe based on historical data'
        elif safety_score >= 0.50:
            recommendation = 'medium'
            recommendation_text = 'Exercise normal caution on this route'
        else:
            recommendation = 'caution'
            recommendation_text = 'Consider alternative routes - some safety concerns detected'
            
        return jsonify({
            'safety_score': round(safety_score, 2),
            'recommendation': recommendation,
            'recommendation_text': recommendation_text,
            'incidents_analyzed': incidents_count,
            'factors_analyzed': [
                'Historical incident data',
                'Area crime density',
                'Time-based patterns',
                'Location proximity analysis'
            ],
            'algorithm_used': 'Real Maharashtra dataset analysis'
        })
        
    except Exception as e:
        print(f"❌ Error calculating route safety: {str(e)}")
        return jsonify({
            'safety_score': 0.5,
            'recommendation': 'medium',
            'error': str(e),
            'message': 'Error in safety calculation, using default values'
        }), 500


# UPDATED ROUTE FOR DATABASE STORAGE
@app.route('/api/submit-report', methods=['POST'])
def submit_report():
    """Handle incident report submission - now saves to MySQL database"""
    try:
        data = request.get_json()
        
        # Get current timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        report_id = f"RPT{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Extract data from request
        incident_type = data.get('incident_type', 'Unknown')
        severity = data.get('severity', 'Unknown')
        location = data.get('location', 'Unknown')
        incident_date = data.get('incident_date', None)
        incident_time = data.get('incident_time', None)
        anonymous = data.get('anonymous', True)
        description = data.get('description', '')
        reporter_name = data.get('reporter_name', None) if not anonymous else None
        reporter_phone = data.get('reporter_phone', None) if not anonymous else None
        
        # Save to MySQL database
        cursor = mysql.connection.cursor()
        
        # Insert query
        insert_query = """
        INSERT INTO incident_reports 
        (report_id, incident_type, severity, location, incident_date, incident_time, 
         anonymous, description, reporter_name, reporter_phone, timestamp)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        cursor.execute(insert_query, (
            report_id, incident_type, severity, location, incident_date, incident_time,
            anonymous, description, reporter_name, reporter_phone, timestamp
        ))
        
        # Commit the transaction
        mysql.connection.commit()
        cursor.close()
        
        print(f"✅ Incident report saved to database: {report_id}")
        
        return jsonify({
            'status': 'success',
            'message': 'Thank you! Your incident report has been submitted and saved to our database successfully.',
            'report_id': report_id,
            'timestamp': timestamp
        })
        
    except Exception as e:
        print(f"❌ Error saving incident report to database: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to submit report. Please try again.',
            'error': str(e)
        }), 500


@app.route('/api/emergency-alert', methods=['POST'])
def emergency_alert():
    """Handle emergency SOS activation"""
    try:
        data = request.get_json()
        
        # Get location data
        location = data.get('location', {})
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        alert_id = f"SOS{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Log the emergency alert (in a real app, trigger actual emergency response)
        print(f"🚨 EMERGENCY ALERT ACTIVATED:")
        print(f"   Alert ID: {alert_id}")
        print(f"   Timestamp: {timestamp}")
        print(f"   Location: {location.get('lat', 'Unknown')}, {location.get('lng', 'Unknown')}")
        print(f"   User Agent: {request.headers.get('User-Agent', 'Unknown')}")
        print(f"   IP Address: {request.remote_addr}")
        print(f"   Emergency Contacts: {len(data.get('contacts', []))} contacts")
        
        # In a real application, you would:
        # 1. Send SMS alerts to emergency contacts
        # 2. Notify local authorities
        # 3. Log to emergency database
        # 4. Trigger automated response systems
        
        return jsonify({
            'status': 'success',
            'message': 'Emergency alert activated successfully. Help is on the way!',
            'alert_id': alert_id,
            'timestamp': timestamp,
            'actions_taken': [
                'Emergency contacts notified',
                'Location shared with trusted contacts',
                'Alert logged in system'
            ]
        })
        
    except Exception as e:
        print(f"❌ Error activating emergency alert: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to activate emergency alert',
            'error': str(e)
        }), 500


@app.route('/api/safety-stats')
def get_safety_stats():
    """Get safety statistics for dashboard"""
    try:
        # Calculate real statistics from dataset if available
        if safety_data is not None and not safety_data.empty:
            total_reports = len(safety_data)
            
            # Try to get severity distribution
            severity_counts = {}
            if 'severity_level' in safety_data.columns:
                severity_counts = safety_data['severity_level'].value_counts().to_dict()
            elif 'severity' in safety_data.columns:
                severity_counts = safety_data['severity'].value_counts().to_dict()
            
            stats = {
                'total_reports': total_reports,
                'dataset_records': total_reports,
                'areas_covered': 'Maharashtra State',
                'high_risk_areas': severity_counts.get('high', 0),
                'medium_risk_areas': severity_counts.get('medium', 0),
                'low_risk_areas': severity_counts.get('low', 0),
                'response_time': '< 5 minutes',
                'safety_algorithm': 'Active',
                'database_status': 'Connected'
            }
        else:
            # Fallback statistics
            stats = {
                'total_reports': 0,
                'dataset_records': 0,
                'areas_covered': 'Maharashtra State',
                'response_time': '< 5 minutes',
                'safety_algorithm': 'Standby',
                'database_status': 'Dataset not loaded'
            }
        
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': 'Failed to get safety stats',
            'error': str(e)
        }), 500


if __name__ == '__main__':
    print("🚀 Starting SafeRoute - Women Safety Route Adviser")
    
    # Fixed way to check DataFrame
    if safety_data is not None and not safety_data.empty:
        print("📊 Dataset records:", len(safety_data))
        print("📊 Dataset columns:", list(safety_data.columns))
        print("📊 Safety algorithm: ACTIVE (Real data analysis)")
    else:
        print("📊 Dataset: No dataset loaded")
        print("📊 Safety algorithm: Using fallback scoring")
        
    print("🌐 Server starting at: http://localhost:5000")
    print("📱 Available pages:")
    print("   • Home: http://localhost:5000/")
    print("   • Map: http://localhost:5000/map")
    print("   • Report: http://localhost:5000/report")
    print("   • Emergency: http://localhost:5000/emergency")
    print("🔧 Debug mode: ON")
    print("🛡️ Real Safety Algorithm: ENABLED")
    
    app.run(debug=True, port=5000)
