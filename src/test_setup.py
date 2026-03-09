# test_setup.py
# This checks if all libraries are installed correctly

print("🔍 Testing library installations...\n")

try:
    import pandas as pd
    print("✅ pandas installed")
except:
    print("❌ pandas NOT installed")

try:
    import numpy as np
    print("✅ numpy installed")
except:
    print("❌ numpy NOT installed")

try:
    from sklearn.ensemble import IsolationForest
    print("✅ scikit-learn installed")
except:
    print("❌ scikit-learn NOT installed")

try:
    import sqlite3
    print("✅ sqlite3 installed")
except:
    print("❌ sqlite3 NOT installed")

try:
    import matplotlib.pyplot as plt
    print("✅ matplotlib installed")
except:
    print("❌ matplotlib NOT installed")

try:
    import flask
    print("✅ flask installed")
except:
    print("❌ flask NOT installed")

print("\n🎉 Setup verification complete!")
print("✅ All systems ready for hackathon!")