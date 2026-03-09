# database.py
# Database operations for drift detection system

import sqlite3
import pandas as pd
from datetime import datetime
import json

class DriftDatabase:
    """
    Manages database operations for the drift detection system
    """
    
    def __init__(self, db_path='data/student_interactions.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """
        Initialize database tables
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create drift_alerts table if not exists
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drift_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                timestamp DATETIME NOT NULL,
                drift_score REAL NOT NULL,
                severity TEXT NOT NULL,
                alerts TEXT,
                drift_indicators TEXT,
                reviewed BOOLEAN DEFAULT 0,
                notes TEXT
            )
        ''')
        
        # Create student_summary table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS student_summary (
                student_id TEXT PRIMARY KEY,
                total_interactions INTEGER,
                overall_accuracy REAL,
                last_analysis_date DATETIME,
                current_drift_score REAL,
                current_severity TEXT,
                requires_intervention BOOLEAN
            )
        ''')
        
        conn.commit()
        conn.close()
        
        print("✅ Database tables initialized")
    
    def save_drift_alert(self, student_id, drift_result):
        """
        Save drift detection alert to database
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        rule_result = drift_result['rule_based']
        
        # Convert alerts list to JSON string
        alerts_json = json.dumps(rule_result['alerts'])
        indicators_json = json.dumps(rule_result['drift_indicators'])
        
        cursor.execute('''
            INSERT INTO drift_alerts 
            (student_id, timestamp, drift_score, severity, alerts, drift_indicators)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            student_id,
            drift_result['timestamp'],
            rule_result['drift_score'],
            rule_result['severity'],
            alerts_json,
            indicators_json
        ))
        
        conn.commit()
        conn.close()
        
        print(f"✅ Alert saved for {student_id}")
    
    def update_student_summary(self, student_id, drift_result):
        """
        Update student summary table with latest analysis
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        rule_result = drift_result['rule_based']
        
        cursor.execute('''
            INSERT OR REPLACE INTO student_summary
            (student_id, total_interactions, overall_accuracy, last_analysis_date, 
             current_drift_score, current_severity, requires_intervention)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            student_id,
            drift_result['total_interactions'],
            rule_result['features']['overall_accuracy'],
            drift_result['timestamp'],
            rule_result['drift_score'],
            rule_result['severity'],
            1 if rule_result['drift_score'] >= 50 else 0
        ))
        
        conn.commit()
        conn.close()
    
    def get_all_alerts(self, unreviewed_only=False):
        """
        Retrieve all drift alerts
        """
        conn = sqlite3.connect(self.db_path)
        
        if unreviewed_only:
            query = "SELECT * FROM drift_alerts WHERE reviewed = 0 ORDER BY drift_score DESC"
        else:
            query = "SELECT * FROM drift_alerts ORDER BY timestamp DESC"
        
        alerts = pd.read_sql_query(query, conn)
        conn.close()
        
        return alerts
    
    def get_student_alerts(self, student_id):
        """
        Get all alerts for a specific student
        """
        conn = sqlite3.connect(self.db_path)
        query = f"""
            SELECT * FROM drift_alerts 
            WHERE student_id = '{student_id}' 
            ORDER BY timestamp DESC
        """
        alerts = pd.read_sql_query(query, conn)
        conn.close()
        
        return alerts
    
    def mark_alert_reviewed(self, alert_id, notes=""):
        """
        Mark an alert as reviewed by instructor
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE drift_alerts 
            SET reviewed = 1, notes = ?
            WHERE id = ?
        ''', (notes, alert_id))
        
        conn.commit()
        conn.close()
        
        print(f"✅ Alert {alert_id} marked as reviewed")
    
    def get_students_requiring_intervention(self):
        """
        Get list of students requiring immediate intervention
        """
        conn = sqlite3.connect(self.db_path)
        query = """
            SELECT * FROM student_summary 
            WHERE requires_intervention = 1 
            ORDER BY current_drift_score DESC
        """
        students = pd.read_sql_query(query, conn)
        conn.close()
        
        return students
    
    def get_student_summary(self, student_id):
        """
        Get summary for a specific student
        """
        conn = sqlite3.connect(self.db_path)
        query = f"""
            SELECT * FROM student_summary 
            WHERE student_id = '{student_id}'
        """
        summary = pd.read_sql_query(query, conn)
        conn.close()
        
        if len(summary) > 0:
            return summary.iloc[0].to_dict()
        return None
    
    def get_dashboard_stats(self):
        """
        Get statistics for instructor dashboard
        """
        conn = sqlite3.connect(self.db_path)
        
        # Total students
        total_students = pd.read_sql_query(
            "SELECT COUNT(DISTINCT student_id) as count FROM interactions", 
            conn
        ).iloc[0]['count']
        
        # Students with alerts
        students_with_alerts = pd.read_sql_query(
            "SELECT COUNT(DISTINCT student_id) as count FROM drift_alerts WHERE reviewed = 0", 
            conn
        ).iloc[0]['count']
        
        # Critical students
        critical_students = pd.read_sql_query(
            "SELECT COUNT(*) as count FROM student_summary WHERE current_severity = 'CRITICAL'", 
            conn
        ).iloc[0]['count']
        
        # High risk students
        high_risk_students = pd.read_sql_query(
            "SELECT COUNT(*) as count FROM student_summary WHERE current_severity = 'HIGH'", 
            conn
        ).iloc[0]['count']
        
        # Recent alerts (last 7 days)
        recent_alerts = pd.read_sql_query(
            """SELECT COUNT(*) as count FROM drift_alerts 
               WHERE datetime(timestamp) > datetime('now', '-7 days')""", 
            conn
        ).iloc[0]['count']
        
        conn.close()
        
        return {
            'total_students': total_students,
            'students_with_alerts': students_with_alerts,
            'critical_students': critical_students,
            'high_risk_students': high_risk_students,
            'recent_alerts': recent_alerts,
            'stable_students': total_students - critical_students - high_risk_students
        }
    
    def display_dashboard(self):
        """
        Display instructor dashboard
        """
        stats = self.get_dashboard_stats()
        
        print("\n" + "="*60)
        print("  INSTRUCTOR DASHBOARD")
        print("="*60 + "\n")
        
        print(f"👥 Total Students: {stats['total_students']}")
        print(f"🔔 Unreviewed Alerts: {stats['students_with_alerts']}")
        print(f"🚨 Critical: {stats['critical_students']}")
        print(f"⚠️  High Risk: {stats['high_risk_students']}")
        print(f"✅ Stable: {stats['stable_students']}")
        print(f"📅 Recent Alerts (7 days): {stats['recent_alerts']}")
        
        print("\n" + "="*60)
        
        # Show students requiring intervention
        intervention_students = self.get_students_requiring_intervention()
        
        if len(intervention_students) > 0:
            print("\n⚠️  STUDENTS REQUIRING INTERVENTION:\n")
            for _, student in intervention_students.iterrows():
                print(f"   {student['student_id']}: "
                      f"Score={student['current_drift_score']:.0f}, "
                      f"Severity={student['current_severity']}, "
                      f"Accuracy={student['overall_accuracy']*100:.1f}%")
        else:
            print("\n✅ No students currently require intervention")
        
        print("\n" + "="*60 + "\n")


# MAIN EXECUTION
if __name__ == "__main__":
    print("\n" + "="*60)
    print("  DATABASE OPERATIONS MODULE")
    print("="*60 + "\n")
    
    # Initialize database
    db = DriftDatabase()
    
    # Display dashboard
    db.display_dashboard()
    
    print("\n✅ Database module ready!\n")