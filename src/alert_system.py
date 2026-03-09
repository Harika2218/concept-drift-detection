# alert_system.py
# Alert generation and notification system

from drift_detection import ConceptDriftDetector
from database import DriftDatabase
from datetime import datetime

class AlertSystem:
    """
    Manages alerts and notifications for drift detection
    """
    
    def __init__(self):
        self.detector = ConceptDriftDetector()
        self.db = DriftDatabase()
    
    def run_full_analysis(self):
        """
        Run complete drift analysis and save alerts
        """
        print("\n" + "="*60)
        print("  RUNNING FULL DRIFT ANALYSIS")
        print("="*60 + "\n")
        
        # Analyze all students
        results = self.detector.analyze_all_students()
        
        # Save alerts and update summaries
        print("\n💾 Saving alerts to database...")
        for result in results:
            # Save alert
            self.db.save_drift_alert(result['student_id'], result)
            
            # Update student summary
            self.db.update_student_summary(result['student_id'], result)
        
        print(f"✅ Saved {len(results)} student analyses\n")
        
        # Display dashboard
        self.db.display_dashboard()
        
        return results
    
    def generate_instructor_report(self):
        """
        Generate comprehensive report for instructors
        """
        print("\n" + "="*60)
        print("  INSTRUCTOR REPORT")
        print("="*60 + "\n")
        
        # Get all unreviewed alerts
        alerts = self.db.get_all_alerts(unreviewed_only=True)
        
        if len(alerts) == 0:
            print("✅ No unreviewed alerts\n")
            return
        
        print(f"🔔 {len(alerts)} Unreviewed Alert(s):\n")
        
        for _, alert in alerts.iterrows():
            print(f"  Student: {alert['student_id']}")
            print(f"  Severity: {alert['severity']}")
            print(f"  Drift Score: {alert['drift_score']:.0f}/100")
            print(f"  Date: {alert['timestamp']}")
            print(f"  ---")
        
        print()


# MAIN EXECUTION
if __name__ == "__main__":
    print("\n" + "="*60)
    print("  ALERT SYSTEM")
    print("="*60 + "\n")
    
    # Initialize alert system
    alert_system = AlertSystem()
    
    # Run full analysis
    alert_system.run_full_analysis()
    
    # Generate report
    alert_system.generate_instructor_report()
    
    print("✅ Alert system complete!\n")