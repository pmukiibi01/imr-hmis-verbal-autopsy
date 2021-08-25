#!/usr/bin/env python3
"""
Tests for data processing functionality
"""

import unittest
import pandas as pd
import numpy as np
import sys
import os

# Add the parent directory to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import IMRAnalyzer

class TestDataProcessing(unittest.TestCase):
    """Test cases for data processing functionality"""
    
    def setUp(self):
        """Set up test data"""
        self.analyzer = IMRAnalyzer()
        self.analyzer.load_sample_data()
        
    def test_verbal_autopsy_data_structure(self):
        """Test verbal autopsy data structure"""
        va_data = self.analyzer.verbal_autopsy_data
        
        # Check data types
        self.assertEqual(va_data['age'].dtype, 'int64')
        self.assertEqual(va_data['sex'].dtype, 'object')
        self.assertEqual(va_data['district'].dtype, 'object')
        self.assertEqual(va_data['duration_illness'].dtype, 'int64')
        self.assertEqual(va_data['healthcare_seeking'].dtype, 'object')
        self.assertEqual(va_data['cause_of_death'].dtype, 'object')
        
        # Check value ranges
        self.assertTrue(va_data['age'].min() >= 0)
        self.assertTrue(va_data['age'].max() <= 100)
        self.assertTrue(va_data['duration_illness'].min() >= 1)
        self.assertTrue(va_data['duration_illness'].max() <= 30)
        
        # Check categorical values
        self.assertTrue(set(va_data['sex'].unique()).issubset({'M', 'F'}))
        self.assertTrue(set(va_data['healthcare_seeking'].unique()).issubset({'yes', 'no'}))
        
    def test_hmis_data_structure(self):
        """Test HMIS data structure"""
        hmis_data = self.analyzer.hmis_data
        
        # Check data types
        self.assertEqual(hmis_data['month'].dtype, 'int64')
        self.assertEqual(hmis_data['year'].dtype, 'int64')
        self.assertEqual(hmis_data['total_deaths'].dtype, 'int64')
        
        # Check value ranges
        self.assertTrue(hmis_data['month'].min() >= 1)
        self.assertTrue(hmis_data['month'].max() <= 12)
        self.assertTrue(hmis_data['year'].min() >= 2020)
        self.assertTrue(hmis_data['total_deaths'].min() >= 0)
        
    def test_spatial_data_structure(self):
        """Test spatial data structure"""
        spatial_data = self.analyzer.spatial_data
        
        # Check data types
        self.assertEqual(spatial_data['lat'].dtype, 'float64')
        self.assertEqual(spatial_data['lon'].dtype, 'float64')
        
        # Check coordinate ranges (Uganda bounds)
        self.assertTrue(spatial_data['lat'].min() >= -2.0)
        self.assertTrue(spatial_data['lat'].max() <= 5.0)
        self.assertTrue(spatial_data['lon'].min() >= 29.0)
        self.assertTrue(spatial_data['lon'].max() <= 35.0)
        
    def test_district_consistency(self):
        """Test that districts are consistent across datasets"""
        va_districts = set(self.analyzer.verbal_autopsy_data['district'].unique())
        hmis_districts = set(self.analyzer.hmis_data['district'].unique())
        spatial_districts = set(self.analyzer.spatial_data['district'].unique())
        
        # All datasets should have the same districts
        self.assertEqual(va_districts, hmis_districts)
        self.assertEqual(hmis_districts, spatial_districts)
        
    def test_data_completeness(self):
        """Test that data is complete (no missing values in key fields)"""
        va_data = self.analyzer.verbal_autopsy_data
        hmis_data = self.analyzer.hmis_data
        spatial_data = self.analyzer.spatial_data
        
        # Check for missing values in key fields
        key_va_fields = ['case_id', 'age', 'sex', 'district', 'cause_of_death']
        for field in key_va_fields:
            self.assertEqual(va_data[field].isnull().sum(), 0, f"Missing values in {field}")
            
        key_hmis_fields = ['district', 'month', 'year', 'total_deaths']
        for field in key_hmis_fields:
            self.assertEqual(hmis_data[field].isnull().sum(), 0, f"Missing values in {field}")
            
        key_spatial_fields = ['district', 'lat', 'lon']
        for field in key_spatial_fields:
            self.assertEqual(spatial_data[field].isnull().sum(), 0, f"Missing values in {field}")
            
    def test_symptoms_processing(self):
        """Test symptoms data processing"""
        va_data = self.analyzer.verbal_autopsy_data
        
        # Check that symptoms is a list
        self.assertTrue(isinstance(va_data['symptoms'].iloc[0], list))
        
        # Check that symptoms contain expected values
        all_symptoms = []
        for symptoms_list in va_data['symptoms']:
            all_symptoms.extend(symptoms_list)
        
        expected_symptoms = {'fever', 'diarrhea', 'cough', 'headache', 'chest_pain'}
        actual_symptoms = set(all_symptoms)
        self.assertTrue(actual_symptoms.issubset(expected_symptoms))
        
    def test_cause_of_death_distribution(self):
        """Test cause of death distribution"""
        va_data = self.analyzer.verbal_autopsy_data
        
        # Check that all causes are from expected set
        expected_causes = {'malaria', 'pneumonia', 'diarrhea', 'maternal', 'injury', 'other'}
        actual_causes = set(va_data['cause_of_death'].unique())
        self.assertTrue(actual_causes.issubset(expected_causes))
        
        # Check that distribution is reasonable (no single cause dominates)
        cause_counts = va_data['cause_of_death'].value_counts()
        max_proportion = cause_counts.max() / len(va_data)
        self.assertLess(max_proportion, 0.5)  # No single cause should be >50%
        
    def test_hmis_aggregation(self):
        """Test HMIS data aggregation"""
        hmis_data = self.analyzer.hmis_data
        
        # Test that total deaths equals sum of components
        for _, row in hmis_data.iterrows():
            total = row['maternal_deaths'] + row['under5_deaths'] + row['facility_deaths'] + row['community_deaths']
            # Allow some flexibility due to random generation
            self.assertLessEqual(abs(total - row['total_deaths']), 10)
            
    def test_spatial_coordinates(self):
        """Test spatial coordinates are valid"""
        spatial_data = self.analyzer.spatial_data
        
        # Check that coordinates are within Uganda
        uganda_bounds = {
            'lat_min': -2.0, 'lat_max': 5.0,
            'lon_min': 29.0, 'lon_max': 35.0
        }
        
        for _, row in spatial_data.iterrows():
            self.assertGreaterEqual(row['lat'], uganda_bounds['lat_min'])
            self.assertLessEqual(row['lat'], uganda_bounds['lat_max'])
            self.assertGreaterEqual(row['lon'], uganda_bounds['lon_min'])
            self.assertLessEqual(row['lon'], uganda_bounds['lon_max'])

if __name__ == '__main__':
    unittest.main()