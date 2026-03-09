# data_generator.py
# Generates realistic student interaction data for testing

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import sqlite3

def generate_student_data(student_id, num_questions=100, drift_type=None):
    """
    Generate interaction data for one student
    
    drift_type options:
    - None: Normal, consistent student
    - 'accuracy_decline': Student performance drops over time
    - 'speed_increase': Student starts rushing (guessing)
    - 'confusion': Student makes more mistakes in specific topics
    """
    
    interactions = []
    start_date = datetime.now() - timedelta(days=30)  # 30 days of data
    
    topics = ['Algebra', 'Geometry', 'Calculus', 'Statistics', 'Trigonometry']
    
    for i in range(num_questions):
        # Calculate timestamp (spread over 30 days)
        timestamp = start_date + timedelta(hours=i*7)  # ~7 hours between questions
        
        topic = random.choice(topics)
        question_id = f"Q_{i+1:03d}"
        
        # Generate behavior based on drift type
        if drift_type == 'accuracy_decline':
            # Start good (85% accuracy), end bad (40% accuracy)
            base_accuracy = 0.85 - (i / num_questions) * 0.45
            correct = random.random() < base_accuracy
            time_taken = random.randint(60, 120) if correct else random.randint(30, 90)
            retries = 0 if correct else random.randint(1, 3)
            
        elif drift_type == 'speed_increase':
            # Start normal, then start rushing (guessing)
            if i < num_questions * 0.6:
                # First 60%: Normal behavior
                correct = random.random() < 0.80
                time_taken = random.randint(80, 150)
                retries = 0 if correct else random.randint(0, 2)
            else:
                # Last 40%: Rushing/guessing
                correct = random.random() < 0.50  # Lower accuracy
                time_taken = random.randint(15, 40)  # Very fast
                retries = 0  # No retries (giving up quickly)
                
        elif drift_type == 'confusion':
            # Good at some topics, struggling with others over time
            if topic in ['Calculus', 'Trigonometry'] and i > num_questions * 0.5:
                # Struggling with advanced topics later
                correct = random.random() < 0.45
                time_taken = random.randint(120, 200)
                retries = random.randint(2, 5)
            else:
                # Good at basic topics
                correct = random.random() < 0.85
                time_taken = random.randint(60, 120)
                retries = 0 if correct else 1
                
        else:
            # Normal, consistent student
            correct = random.random() < 0.82
            time_taken = random.randint(70, 130)
            retries = 0 if correct else random.randint(0, 1)
        
        interaction = {
            'student_id': student_id,
            'question_id': question_id,
            'timestamp': timestamp,
            'correct': correct,
            'time_taken_seconds': time_taken,
            'retries': retries,
            'topic': topic
        }
        
        interactions.append(interaction)
    
    return pd.DataFrame(interactions)


def generate_all_students_data():
    """
    Generate data for multiple students with different behaviors
    """
    
    print("🎲 Generating student interaction data...\n")
    
    all_data = []
    
    # Student 1: Normal, consistent learner
    print("📚 Student 1: Normal learner (baseline)")
    student1 = generate_student_data('STU_001', num_questions=100, drift_type=None)
    all_data.append(student1)
    
    # Student 2: Accuracy decline (DRIFT!)
    print("📉 Student 2: Accuracy declining over time (DRIFT ALERT!)")
    student2 = generate_student_data('STU_002', num_questions=100, drift_type='accuracy_decline')
    all_data.append(student2)
    
    # Student 3: Speed increase / guessing (DRIFT!)
    print("⚡ Student 3: Started rushing/guessing (DRIFT ALERT!)")
    student3 = generate_student_data('STU_003', num_questions=100, drift_type='speed_increase')
    all_data.append(student3)
    
    # Student 4: Topic-specific confusion (DRIFT!)
    print("😵 Student 4: Confused on advanced topics (DRIFT ALERT!)")
    student4 = generate_student_data('STU_004', num_questions=100, drift_type='confusion')
    all_data.append(student4)
    
    # Student 5: Another normal student
    print("📚 Student 5: Normal learner (baseline)")
    student5 = generate_student_data('STU_005', num_questions=100, drift_type=None)
    all_data.append(student5)
    
    # Combine all student data
    final_data = pd.concat(all_data, ignore_index=True)
    
    print(f"\n✅ Generated {len(final_data)} total interactions")
    print(f"✅ {len(final_data['student_id'].unique())} students")
    print(f"✅ Date range: {final_data['timestamp'].min()} to {final_data['timestamp'].max()}")
    
    return final_data


def save_to_database(data, db_path='data/student_interactions.db'):
    """
    Save generated data to SQLite database
    """
    
    print(f"\n💾 Saving data to database: {db_path}")
    
    # Create connection
    conn = sqlite3.connect(db_path)
    
    # Save to database
    data.to_sql('interactions', conn, if_exists='replace', index=False)
    
    # Verify
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM interactions")
    count = cursor.fetchone()[0]
    
    print(f"✅ Saved {count} interactions to database")
    
    conn.close()
    
    return db_path


def display_sample_data(data):
    """
    Display sample of generated data
    """
    print("\n📊 SAMPLE DATA (first 10 rows):\n")
    print(data.head(10).to_string())
    
    print("\n\n📈 STATISTICS BY STUDENT:\n")
    stats = data.groupby('student_id').agg({
        'correct': 'mean',
        'time_taken_seconds': 'mean',
        'retries': 'mean'
    }).round(2)
    stats.columns = ['Avg Accuracy', 'Avg Time (sec)', 'Avg Retries']
    print(stats.to_string())


# MAIN EXECUTION
if __name__ == "__main__":
    print("=" * 60)
    print("  STUDENT DATA GENERATOR FOR CONCEPT DRIFT DETECTION")
    print("=" * 60)
    print()
    
    # Generate data
    student_data = generate_all_students_data()
    
    # Display sample
    display_sample_data(student_data)
    
    # Save to database
    save_to_database(student_data)
    
    print("\n" + "=" * 60)
    print("✅ DATA GENERATION COMPLETE!")
    print("=" * 60)
    print("\n📁 Database location: data/student_interactions.db")
    print("🚀 Ready for drift detection!\n")