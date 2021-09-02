#!/usr/bin/env python3
"""
Manual test script for IMR system
This script tests the core functionality without requiring Docker
"""

import sys
import os
import json

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all required modules can be imported"""
    print("Testing imports...")
    
    try:
        import pandas as pd
        print("✓ pandas imported successfully")
    except ImportError as e:
        print(f"✗ pandas import failed: {e}")
        return False
        
    try:
        import numpy as np
        print("✓ numpy imported successfully")
    except ImportError as e:
        print(f"✗ numpy import failed: {e}")
        return False
        
    try:
        from flask import Flask
        print("✓ Flask imported successfully")
    except ImportError as e:
        print(f"✗ Flask import failed: {e}")
        return False
        
    return True

def test_analyzer():
    """Test IMRAnalyzer class"""
    print("\nTesting IMRAnalyzer...")
    
    try:
        from app import IMRAnalyzer
        analyzer = IMRAnalyzer()
        print("✓ IMRAnalyzer created successfully")
        
        # Test loading sample data
        success = analyzer.load_sample_data()
        if success:
            print("✓ Sample data loaded successfully")
            print(f"  - Verbal autopsy cases: {len(analyzer.verbal_autopsy_data)}")
            print(f"  - HMIS records: {len(analyzer.hmis_data)}")
            print(f"  - Spatial data points: {len(analyzer.spatial_data)}")
        else:
            print("✗ Failed to load sample data")
            return False
            
        return True
        
    except Exception as e:
        print(f"✗ IMRAnalyzer test failed: {e}")
        return False

def test_data_structure():
    """Test data structure and content"""
    print("\nTesting data structure...")
    
    try:
        from app import IMRAnalyzer
        analyzer = IMRAnalyzer()
        analyzer.load_sample_data()
        
        # Test verbal autopsy data
        va_data = analyzer.verbal_autopsy_data
        required_va_columns = ['case_id', 'age', 'sex', 'district', 'symptoms', 'duration_illness', 'healthcare_seeking', 'cause_of_death']
        
        for col in required_va_columns:
            if col in va_data.columns:
                print(f"✓ VA column '{col}' present")
            else:
                print(f"✗ VA column '{col}' missing")
                return False
                
        # Test HMIS data
        hmis_data = analyzer.hmis_data
        required_hmis_columns = ['district', 'month', 'year', 'total_deaths', 'maternal_deaths', 'under5_deaths', 'facility_deaths', 'community_deaths']
        
        for col in required_hmis_columns:
            if col in hmis_data.columns:
                print(f"✓ HMIS column '{col}' present")
            else:
                print(f"✗ HMIS column '{col}' missing")
                return False
                
        # Test spatial data
        spatial_data = analyzer.spatial_data
        required_spatial_columns = ['district', 'lat', 'lon']
        
        for col in required_spatial_columns:
            if col in spatial_data.columns:
                print(f"✓ Spatial column '{col}' present")
            else:
                print(f"✗ Spatial column '{col}' missing")
                return False
                
        return True
        
    except Exception as e:
        print(f"✗ Data structure test failed: {e}")
        return False

def test_flask_app():
    """Test Flask application creation"""
    print("\nTesting Flask application...")
    
    try:
        from app import app
        print("✓ Flask app created successfully")
        
        # Test that app has required routes
        with app.test_client() as client:
            # Test index route
            response = client.get('/')
            if response.status_code == 200:
                print("✓ Index route working")
            else:
                print(f"✗ Index route failed: {response.status_code}")
                return False
                
            # Test API routes (these might fail without R, but should not crash)
            response = client.get('/api/get_data_summary')
            if response.status_code == 200:
                print("✓ Data summary API working")
            else:
                print(f"✗ Data summary API failed: {response.status_code}")
                
        return True
        
    except Exception as e:
        print(f"✗ Flask app test failed: {e}")
        return False

def test_file_structure():
    """Test that all required files exist"""
    print("\nTesting file structure...")
    
    required_files = [
        'app.py',
        'requirements.txt',
        'Dockerfile',
        'docker-compose.yml',
        'r_analysis.R',
        'README.md',
        '.gitignore',
        'templates/index.html',
        '.github/workflows/ci.yml'
    ]
    
    all_present = True
    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"✓ {file_path} exists")
        else:
            print(f"✗ {file_path} missing")
            all_present = False
            
    return all_present

def main():
    """Run all tests"""
    print("IMR System Manual Test Suite")
    print("=" * 40)
    
    tests = [
        ("File Structure", test_file_structure),
        ("Imports", test_imports),
        ("Analyzer", test_analyzer),
        ("Data Structure", test_data_structure),
        ("Flask App", test_flask_app)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            if test_func():
                print(f"✓ {test_name} PASSED")
                passed += 1
            else:
                print(f"✗ {test_name} FAILED")
        except Exception as e:
            print(f"✗ {test_name} FAILED with exception: {e}")
    
    print(f"\n{'='*40}")
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The IMR system is ready.")
        return 0
    else:
        print("❌ Some tests failed. Please check the output above.")
        return 1

if __name__ == '__main__':
    sys.exit(main())