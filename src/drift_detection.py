# drift_detection.py
# Core AI-based concept drift detection algorithm

import pandas as pd
import numpy as np
from scipy import stats
from sklearn.ensemble import IsolationForest
import sqlite3
from datetime import datetime
import pickle
import os

class ConceptDriftDetector:
    """
    AI-based Concept Drift Detection System
    Detects behavioral changes in student learning patterns
    """
    
    def __init__(self, db_path='data/student_interactions.db'):
        self.db_path = db_path
        self.drift_threshold = 50  # Drift score threshold (0-100)
        self.anomaly_model = None
        
    def load_student_data(self, student_id):
        """Load all interactions for a specific student"""
        conn = sqlite3.connect(self.db_path)
        query = f"""
            SELECT * FROM interactions 
            WHERE student_id = '{student_id}' 
            ORDER BY timestamp
        """
        data = pd.read_sql_query(query, conn)
        conn.close()
        
        if len(data) == 0:
            print(f"⚠️  No data found for {student_id}")
            return None
            
        data['timestamp'] = pd.to_datetime(data['timestamp'])
        return data
    
    def calculate_features(self, data, window_size=10):
        """
        Extract learning behavior features from interaction data
        """
        if len(data) < window_size:
            return None
            
        features = {}
        
        # Overall metrics
        features['overall_accuracy'] = data['correct'].mean()
        features['overall_avg_time'] = data['time_taken_seconds'].mean()
        features['overall_avg_retries'] = data['retries'].mean()
        
        # Recent performance (last N questions)
        recent_data = data.tail(window_size)
        features['recent_accuracy'] = recent_data['correct'].mean()
        features['recent_avg_time'] = recent_data['time_taken_seconds'].mean()
        features['recent_avg_retries'] = recent_data['retries'].mean()
        
        # Historical baseline (first N questions)
        baseline_data = data.head(window_size)
        features['baseline_accuracy'] = baseline_data['correct'].mean()
        features['baseline_avg_time'] = baseline_data['time_taken_seconds'].mean()
        features['baseline_avg_retries'] = baseline_data['retries'].mean()
        
        # Trend analysis (first half vs second half)
        midpoint = len(data) // 2
        first_half = data.iloc[:midpoint]
        second_half = data.iloc[midpoint:]
        
        features['accuracy_trend'] = second_half['correct'].mean() - first_half['correct'].mean()
        features['time_trend'] = second_half['time_taken_seconds'].mean() - first_half['time_taken_seconds'].mean()
        features['retry_trend'] = second_half['retries'].mean() - first_half['retries'].mean()
        
        # Speed-accuracy correlation
        features['speed_accuracy_correlation'] = data['time_taken_seconds'].corr(data['correct'])
        
        # Consistency (standard deviation)
        features['accuracy_std'] = data['correct'].std()
        features['time_std'] = data['time_taken_seconds'].std()
        
        return features
    
    def detect_drift_rule_based(self, features):
        """
        Rule-based drift detection using thresholds
        Simple but effective approach
        """
        drift_score = 0
        alerts = []
        drift_indicators = {}
        
        # Rule 1: Significant accuracy decline
        accuracy_drop = features['baseline_accuracy'] - features['recent_accuracy']
        if accuracy_drop > 0.20:  # 20% drop
            drift_score += 35
            alerts.append(f"⚠️  Accuracy dropped by {accuracy_drop*100:.1f}%")
            drift_indicators['accuracy_decline'] = True
        
        # Rule 2: Solving too quickly (possible guessing)
        time_decrease = (features['baseline_avg_time'] - features['recent_avg_time']) / features['baseline_avg_time']
        if time_decrease > 0.50 and features['recent_accuracy'] < 0.60:  # 50% faster + low accuracy
            drift_score += 25
            alerts.append("⚡ Solving too quickly - possible guessing behavior")
            drift_indicators['speed_guessing'] = True
        
        # Rule 3: Negative accuracy trend
        if features['accuracy_trend'] < -0.15:  # Declining trend
            drift_score += 20
            alerts.append(f"📉 Performance declining over time (trend: {features['accuracy_trend']:.2f})")
            drift_indicators['negative_trend'] = True
        
        # Rule 4: Increased retry rate
        retry_increase = features['recent_avg_retries'] - features['baseline_avg_retries']
        if retry_increase > 1.5:
            drift_score += 15
            alerts.append(f"🔄 Retry rate increased significantly (+{retry_increase:.1f})")
            drift_indicators['increased_retries'] = True
        
        # Rule 5: Low speed-accuracy correlation (inconsistent behavior)
        if abs(features['speed_accuracy_correlation']) < 0.1:
            drift_score += 10
            alerts.append("🎲 Inconsistent problem-solving patterns detected")
            drift_indicators['inconsistent_behavior'] = True
        
        # Rule 6: High variability in performance
        if features['accuracy_std'] > 0.4:
            drift_score += 10
            alerts.append("📊 High performance variability detected")
            drift_indicators['high_variability'] = True
        
        # Cap drift score at 100
        drift_score = min(drift_score, 100)
        
        # Determine severity
        if drift_score >= 70:
            severity = "CRITICAL"
        elif drift_score >= 50:
            severity = "HIGH"
        elif drift_score >= 30:
            severity = "MEDIUM"
        else:
            severity = "LOW"
        
        return {
            'drift_score': drift_score,
            'severity': severity,
            'alerts': alerts,
            'drift_indicators': drift_indicators,
            'features': features
        }
    
    def detect_drift_statistical(self, data, window_size=20):
        """
        Statistical drift detection using hypothesis testing
        More sophisticated approach
        """
        if len(data) < window_size * 2:
            return None
        
        # Split into baseline and recent windows
        baseline = data.head(window_size)
        recent = data.tail(window_size)
        
        # Perform t-test on accuracy
        baseline_accuracy = baseline['correct'].values
        recent_accuracy = recent['correct'].values
        
        t_stat, p_value = stats.ttest_ind(baseline_accuracy, recent_accuracy)
        
        # Check for statistical significance
        if p_value < 0.05:  # Statistically significant difference
            mean_baseline = baseline_accuracy.mean()
            mean_recent = recent_accuracy.mean()
            
            if mean_recent < mean_baseline:
                return {
                    'drift_detected': True,
                    'direction': 'DECLINE',
                    'p_value': p_value,
                    'baseline_mean': mean_baseline,
                    'recent_mean': mean_recent,
                    'difference': mean_baseline - mean_recent
                }
            else:
                return {
                    'drift_detected': True,
                    'direction': 'IMPROVEMENT',
                    'p_value': p_value,
                    'baseline_mean': mean_baseline,
                    'recent_mean': mean_recent,
                    'difference': mean_recent - mean_baseline
                }
        else:
            return {
                'drift_detected': False,
                'direction': 'STABLE',
                'p_value': p_value
            }
    
    def train_anomaly_detector(self, training_data):
        """
        Train ML-based anomaly detection model
        Uses Isolation Forest algorithm
        """
        # Extract features for training
        feature_vectors = []
        
        for _, row in training_data.iterrows():
            vector = [
                float(row['correct']),
                row['time_taken_seconds'],
                row['retries']
            ]
            feature_vectors.append(vector)
        
        X = np.array(feature_vectors)
        
        # Train Isolation Forest
        self.anomaly_model = IsolationForest(
            contamination=0.1,  # Expect 10% anomalies
            random_state=42
        )
        self.anomaly_model.fit(X)
        
        print("✅ Anomaly detection model trained")
        
        return self.anomaly_model
    
    def detect_drift_ml(self, data):
        """
        ML-based drift detection using trained anomaly detector
        """
        if self.anomaly_model is None:
            # Train on first half of data
            midpoint = len(data) // 2
            self.train_anomaly_detector(data.iloc[:midpoint])
        
        # Test on recent data
        recent_data = data.tail(20)
        
        anomaly_count = 0
        anomaly_scores = []
        
        for _, row in recent_data.iterrows():
            vector = [[
                float(row['correct']),
                row['time_taken_seconds'],
                row['retries']
            ]]
            
            prediction = self.anomaly_model.predict(vector)
            score = self.anomaly_model.score_samples(vector)[0]
            
            if prediction[0] == -1:  # Anomaly detected
                anomaly_count += 1
            
            anomaly_scores.append(score)
        
        anomaly_ratio = anomaly_count / len(recent_data)
        avg_anomaly_score = np.mean(anomaly_scores)
        
        return {
            'anomaly_detected': anomaly_ratio > 0.3,  # 30% threshold
            'anomaly_ratio': anomaly_ratio,
            'anomaly_count': anomaly_count,
            'avg_anomaly_score': avg_anomaly_score,
            'total_checked': len(recent_data)
        }
    
    def analyze_student(self, student_id, use_ml=True):
        """
        Complete drift analysis for a student
        Combines multiple detection methods
        """
        print(f"\n{'='*60}")
        print(f"  ANALYZING STUDENT: {student_id}")
        print(f"{'='*60}\n")
        
        # Load data
        data = self.load_student_data(student_id)
        if data is None:
            return None
        
        print(f"📊 Total interactions: {len(data)}")
        print(f"📅 Date range: {data['timestamp'].min()} to {data['timestamp'].max()}\n")
        
        # Calculate features
        features = self.calculate_features(data)
        if features is None:
            print("⚠️  Not enough data for analysis")
            return None
        
        # Rule-based detection
        print("🔍 Running rule-based drift detection...")
        rule_result = self.detect_drift_rule_based(features)
        
        # Statistical detection
        print("📈 Running statistical drift detection...")
        stat_result = self.detect_drift_statistical(data)
        
        # ML-based detection (optional)
        ml_result = None
        if use_ml:
            print("🤖 Running ML-based anomaly detection...")
            ml_result = self.detect_drift_ml(data)
        
        # Compile final report
        final_result = {
            'student_id': student_id,
            'timestamp': datetime.now(),
            'rule_based': rule_result,
            'statistical': stat_result,
            'ml_based': ml_result,
            'total_interactions': len(data)
        }
        
        # Display results
        self.display_results(final_result)
        
        return final_result
    
    def display_results(self, result):
        """
        Display drift detection results in readable format
        """
        print("\n" + "="*60)
        print("  DRIFT DETECTION RESULTS")
        print("="*60)
        
        rule_result = result['rule_based']
        
        print(f"\n🎯 DRIFT SCORE: {rule_result['drift_score']}/100")
        print(f"⚠️  SEVERITY: {rule_result['severity']}")
        
        if rule_result['alerts']:
            print(f"\n🚨 ALERTS ({len(rule_result['alerts'])}):")
            for alert in rule_result['alerts']:
                print(f"   {alert}")
        else:
            print("\n✅ No significant drift detected")
        
        # Statistical results
        stat_result = result['statistical']
        if stat_result and stat_result['drift_detected']:
            print(f"\n📊 STATISTICAL ANALYSIS:")
            print(f"   Direction: {stat_result['direction']}")
            print(f"   P-value: {stat_result['p_value']:.4f}")
            print(f"   Difference: {stat_result['difference']*100:.1f}%")
        
        # ML results
        ml_result = result['ml_based']
        if ml_result and ml_result['anomaly_detected']:
            print(f"\n🤖 ML ANOMALY DETECTION:")
            print(f"   Anomalies detected: {ml_result['anomaly_count']}/{ml_result['total_checked']}")
            print(f"   Anomaly ratio: {ml_result['anomaly_ratio']*100:.1f}%")
        
        # Recommendation
        print(f"\n💡 RECOMMENDATION:")
        if rule_result['drift_score'] >= 50:
            print("   ⚠️  IMMEDIATE INTERVENTION REQUIRED")
            print("   → Schedule meeting with student")
            print("   → Review recent assignments")
            print("   → Provide additional support")
        elif rule_result['drift_score'] >= 30:
            print("   ⚡ MONITOR CLOSELY")
            print("   → Check in with student")
            print("   → Watch for continued decline")
        else:
            print("   ✅ CONTINUE NORMAL MONITORING")
        
        print("\n" + "="*60 + "\n")
    
    def analyze_all_students(self):
        """
        Analyze all students in the database
        """
        conn = sqlite3.connect(self.db_path)
        query = "SELECT DISTINCT student_id FROM interactions"
        students = pd.read_sql_query(query, conn)
        conn.close()
        
        results = []
        
        print("\n" + "="*60)
        print("  ANALYZING ALL STUDENTS")
        print("="*60)
        
        for student_id in students['student_id']:
            result = self.analyze_student(student_id, use_ml=True)
            if result:
                results.append(result)
        
        # Summary
        print("\n" + "="*60)
        print("  SUMMARY OF ALL STUDENTS")
        print("="*60 + "\n")
        
        critical_students = []
        high_risk_students = []
        
        for result in results:
            score = result['rule_based']['drift_score']
            student_id = result['student_id']
            
            if score >= 70:
                critical_students.append(student_id)
            elif score >= 50:
                high_risk_students.append(student_id)
        
        print(f"🚨 CRITICAL ({len(critical_students)}): {', '.join(critical_students) if critical_students else 'None'}")
        print(f"⚠️  HIGH RISK ({len(high_risk_students)}): {', '.join(high_risk_students) if high_risk_students else 'None'}")
        print(f"✅ STABLE: {len(results) - len(critical_students) - len(high_risk_students)} students")
        
        return results


# MAIN EXECUTION
if __name__ == "__main__":
    print("\n" + "="*60)
    print("  AI-BASED CONCEPT DRIFT DETECTION SYSTEM")
    print("="*60)
    
    # Initialize detector
    detector = ConceptDriftDetector()
    
    # Analyze all students
    results = detector.analyze_all_students()
    
    print("\n✅ Analysis complete!")
    print("🚀 Drift detection engine ready!\n")