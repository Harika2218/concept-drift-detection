# app.py
# Flask web application for drift detection dashboard

from flask import Flask, render_template, jsonify, request
from drift_detection import ConceptDriftDetector
from database import DriftDatabase
from alert_system import AlertSystem
import pandas as pd
import json
from datetime import datetime

app = Flask(__name__, template_folder='../templates', static_folder='../static')

# Initialize components
detector = ConceptDriftDetector()
db = DriftDatabase()
alert_system = AlertSystem()

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('dashboard.html')

@app.route('/api/dashboard-stats')
def get_dashboard_stats():
    """API endpoint for dashboard statistics"""
    stats = db.get_dashboard_stats()
    return jsonify(stats)

@app.route('/api/students')
def get_all_students():
    """API endpoint to get all students with their status"""
    import sqlite3
    conn = sqlite3.connect(db.db_path)
    
    query = """
        SELECT 
            s.student_id,
            s.overall_accuracy,
            s.current_drift_score,
            s.current_severity,
            s.last_analysis_date,
            s.requires_intervention
        FROM student_summary s
        ORDER BY s.current_drift_score DESC
    """
    
    students = pd.read_sql_query(query, conn)
    conn.close()
    
    return jsonify(students.to_dict('records'))

@app.route('/api/student/<student_id>')
def get_student_details(student_id):
    """API endpoint for individual student details"""
    
    # Get student summary
    summary = db.get_student_summary(student_id)
    
    # Get alerts for this student
    alerts = db.get_student_alerts(student_id)
    
    # Get interaction data
    data = detector.load_student_data(student_id)
    
    # Calculate features
    features = detector.calculate_features(data)
    
    result = {
        'summary': summary,
        'alerts': alerts.to_dict('records') if len(alerts) > 0 else [],
        'features': features,
        'total_interactions': len(data),
        'recent_accuracy': data.tail(10)['correct'].mean() if len(data) >= 10 else data['correct'].mean()
    }
    
    return jsonify(result)

@app.route('/api/alerts')
def get_alerts():
    """API endpoint to get all alerts"""
    unreviewed_only = request.args.get('unreviewed', 'false').lower() == 'true'
    alerts = db.get_all_alerts(unreviewed_only=unreviewed_only)
    return jsonify(alerts.to_dict('records'))

@app.route('/api/analyze', methods=['POST'])
def run_analysis():
    """API endpoint to trigger drift analysis"""
    try:
        results = alert_system.run_full_analysis()
        return jsonify({
            'success': True,
            'message': f'Analyzed {len(results)} students',
            'results': len(results)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/mark-reviewed/<int:alert_id>', methods=['POST'])
def mark_reviewed(alert_id):
    """API endpoint to mark alert as reviewed"""
    try:
        data = request.get_json()
        notes = data.get('notes', '')
        db.mark_alert_reviewed(alert_id, notes)
        return jsonify({
            'success': True,
            'message': 'Alert marked as reviewed'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/student-chart/<student_id>')
def get_student_chart_data(student_id):
    """API endpoint for student performance chart data"""
    data = detector.load_student_data(student_id)
    
    if data is None or len(data) == 0:
        return jsonify({'error': 'No data found'}), 404
    
    # Calculate rolling accuracy
    data['rolling_accuracy'] = data['correct'].rolling(window=10, min_periods=1).mean()
    
    chart_data = {
        'labels': list(range(1, len(data) + 1)),
        'accuracy': data['rolling_accuracy'].tolist(),
        'time_taken': data['time_taken_seconds'].tolist(),
        'timestamps': data['timestamp'].astype(str).tolist()
    }
    
    return jsonify(chart_data)

if __name__ == '__main__':
    print("\n" + "="*60)
    print("  CONCEPT DRIFT DETECTION WEB DASHBOARD")
    print("="*60)
    print("\n🚀 Starting Flask server...")
    print("📊 Dashboard URL: http://127.0.0.1:5000")
    print("⚠️  Press Ctrl+C to stop the server\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)