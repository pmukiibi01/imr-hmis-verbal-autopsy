#!/usr/bin/env python3
"""
Tests for the IMR Flask application
"""

import unittest
import json
import sys
import os

# Add the parent directory to the path so we can import the app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, IMRAnalyzer

class TestIMRApp(unittest.TestCase):
    """Test cases for the IMR Flask application"""
    
    def setUp(self):
        """Set up test client"""
        self.app = app.test_client()
        self.app.testing = True
        
    def test_index_page(self):
        """Test that the index page loads"""
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Integrated Mortality Review', response.data)
        
    def test_load_sample_data(self):
        """Test loading sample data"""
        response = self.app.post('/api/load_sample_data')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertIn('va_cases', data)
        self.assertIn('hmis_records', data)
        
    def test_get_data_summary(self):
        """Test getting data summary"""
        # First load sample data
        self.app.post('/api/load_sample_data')
        
        # Then get summary
        response = self.app.get('/api/get_data_summary')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('verbal_autopsy', data)
        self.assertIn('hmis', data)
        
    def test_ensemble_analysis(self):
        """Test ensemble classification analysis"""
        # Load sample data first
        self.app.post('/api/load_sample_data')
        
        response = self.app.post('/api/ensemble_analysis')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        # Note: This might fail if R is not properly set up, which is expected in test environment
        self.assertIn('status', data)
        
    def test_spatial_analysis(self):
        """Test spatial smoothing analysis"""
        # Load sample data first
        self.app.post('/api/load_sample_data')
        
        response = self.app.post('/api/spatial_analysis')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('status', data)
        
    def test_small_area_estimation(self):
        """Test small area estimation"""
        # Load sample data first
        self.app.post('/api/load_sample_data')
        
        response = self.app.post('/api/small_area_estimation')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('status', data)
        
    def test_download_sample_data(self):
        """Test downloading sample data"""
        # Load sample data first
        self.app.post('/api/load_sample_data')
        
        response = self.app.get('/api/download_sample_data')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Content-Type'], 'application/zip')
        
    def test_analyzer_initialization(self):
        """Test IMRAnalyzer initialization"""
        analyzer = IMRAnalyzer()
        self.assertIsNotNone(analyzer)
        self.assertIsNone(analyzer.verbal_autopsy_data)
        self.assertIsNone(analyzer.hmis_data)
        self.assertIsNone(analyzer.spatial_data)
        
    def test_analyzer_load_sample_data(self):
        """Test loading sample data in analyzer"""
        analyzer = IMRAnalyzer()
        success = analyzer.load_sample_data()
        
        self.assertTrue(success)
        self.assertIsNotNone(analyzer.verbal_autopsy_data)
        self.assertIsNotNone(analyzer.hmis_data)
        self.assertIsNotNone(analyzer.spatial_data)
        
        # Check data structure
        self.assertGreater(len(analyzer.verbal_autopsy_data), 0)
        self.assertGreater(len(analyzer.hmis_data), 0)
        self.assertGreater(len(analyzer.spatial_data), 0)
        
        # Check required columns
        va_columns = ['case_id', 'age', 'sex', 'district', 'symptoms', 'duration_illness', 'healthcare_seeking', 'cause_of_death']
        for col in va_columns:
            self.assertIn(col, analyzer.verbal_autopsy_data.columns)
            
        hmis_columns = ['district', 'month', 'year', 'total_deaths', 'maternal_deaths', 'under5_deaths', 'facility_deaths', 'community_deaths']
        for col in hmis_columns:
            self.assertIn(col, analyzer.hmis_data.columns)
            
        spatial_columns = ['district', 'lat', 'lon']
        for col in spatial_columns:
            self.assertIn(col, analyzer.spatial_data.columns)

if __name__ == '__main__':
    unittest.main()