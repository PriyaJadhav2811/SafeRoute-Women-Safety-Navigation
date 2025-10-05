from flask import Flask, render_template, request, jsonify
import pandas as pd
import numpy as np
from datetime import datetime
import os

# Create Flask application
app = Flask(__name__)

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
    """Calculate safety score for a route"""
    data = request.get_json()
    start_lat = data.get('start_lat')
    start_lon = data.get('start_lon')
    end_lat = data.get('end_lat')
    end_lon = data.get('end_lon')
    
    # Simple safety calculation (we'll improve this later)
    safety_score = np.random.uniform(0.4, 0.9)  # Temporary random score
    
    return jsonify({
        'safety_score': round(safety_score, 2),
        'recommendation': 'safe' if safety_score > 0.7 else 'medium' if safety_score > 0.5 else 'caution'
    })

# NEW ROUTES ADDED FOR REPORT AND EMERGENCY FEATURES

@app.route('/api/submit-report', methods=['POST'])
def submit_report():
    """Handle incident report submission"""
    try:
        data = request.get_json()
        
        # Get current timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        report_id = f"RPT{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Log the report (in a real app, save to database)
        print(f"📝 New incident report received:")
        print(f"   ID: {report_id}")
        print(f"   Type: {data.get('incident_type', 'Unknown')}")
        print(f"   Severity: {data.get('severity', 'Unknown')}")
        print(f"   Location: {data.get('location', 'Unknown')}")
        print(f"   Date: {data.get('incident_date', 'Unknown')}")
        print(f"   Time: {data.get('incident_time', 'Unknown')}")
        print(f"   Anonymous: {data.get('anonymous', True)}")
        print(f"   Description: {data.get('description', 'No description')[:50]}...")
        
        return jsonify({
            'status': 'success',
            'message': 'Thank you! Your incident report has been submitted successfully. Your report helps keep our community safer.',
            'report_id': report_id,
            'timestamp': timestamp
        })
        
    except Exception as e:
        print(f"❌ Error submitting report: {str(e)}")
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
        # Mock statistics (in a real app, calculate from database)
        stats = {
            'total_reports': 127,
            'areas_improved': 23,
            'users_helped': 8500,
            'response_time': '< 5 minutes',
            'safety_score': 8.7,
            'active_users': 1250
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
    else:
        print("📊 Dataset: No dataset loaded")
        
    print("🌐 Server starting at: http://localhost:5000")
    print("📱 Available pages:")
    print("   • Home: http://localhost:5000/")
    print("   • Map: http://localhost:5000/map")
    print("   • Report: http://localhost:5000/report")
    print("   • Emergency: http://localhost:5000/emergency")
    print("🔧 Debug mode: ON")
    
    app.run(debug=True, port=5000)
