#!/usr/bin/env python3
"""
Integrated Mortality Review (IMR) System
A web service for analyzing verbal autopsy data and HMIS aggregates
"""

import os
import json
import pandas as pd
import numpy as np
from flask import Flask, render_template, request, jsonify, send_file
import rpy2.robjects as robjects
from rpy2.robjects import pandas2ri
from rpy2.robjects.packages import importr
import plotly.graph_objs as go
import plotly.utils
import folium
from werkzeug.utils import secure_filename
import tempfile
import zipfile

# Initialize Flask app
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Enable pandas conversion
pandas2ri.activate()

# Import R packages
base = importr('base')
utils = importr('utils')
caret = importr('caret')
randomForest = importr('randomForest')
sf = importr('sf')
sp = importr('sp')
spdep = importr('spdep')
shiny = importr('shiny')

# Set up R environment
robjects.r('''
library(caret)
library(randomForest)
library(e1071)
library(nnet)
library(rpart)
library(gbm)
library(glmnet)
library(ROCR)
library(sf)
library(sp)
library(rgeos)
library(rgdal)
library(maptools)
library(spdep)
library(spatialreg)
library(dplyr)
library(tidyr)
library(ggplot2)
library(readr)
library(jsonlite)
library(httr)
''')

class IMRAnalyzer:
    """Integrated Mortality Review Analyzer"""
    
    def __init__(self):
        self.models = {}
        self.spatial_data = None
        self.verbal_autopsy_data = None
        self.hmis_data = None
        
    def load_sample_data(self):
        """Load sample data for demonstration"""
        # Create sample verbal autopsy data
        np.random.seed(42)
        n_cases = 1000
        
        # Sample verbal autopsy data
        va_data = {
            'case_id': [f'VA_{i:04d}' for i in range(1, n_cases + 1)],
            'age': np.random.randint(0, 100, n_cases),
            'sex': np.random.choice(['M', 'F'], n_cases),
            'district': np.random.choice(['Kampala', 'Wakiso', 'Mukono', 'Jinja', 'Masaka'], n_cases),
            'symptoms': [np.random.choice(['fever', 'diarrhea', 'cough', 'headache', 'chest_pain'], 
                                        size=np.random.randint(1, 4), replace=False).tolist() 
                        for _ in range(n_cases)],
            'duration_illness': np.random.randint(1, 30, n_cases),
            'healthcare_seeking': np.random.choice(['yes', 'no'], n_cases, p=[0.7, 0.3]),
            'cause_of_death': np.random.choice(['malaria', 'pneumonia', 'diarrhea', 'maternal', 'injury', 'other'], 
                                             n_cases, p=[0.3, 0.2, 0.15, 0.1, 0.1, 0.15])
        }
        
        self.verbal_autopsy_data = pd.DataFrame(va_data)
        
        # Create sample HMIS data
        districts = ['Kampala', 'Wakiso', 'Mukono', 'Jinja', 'Masaka']
        hmis_data = []
        
        for district in districts:
            for month in range(1, 13):
                hmis_data.append({
                    'district': district,
                    'month': month,
                    'year': 2021,
                    'total_deaths': np.random.randint(50, 200),
                    'maternal_deaths': np.random.randint(2, 10),
                    'under5_deaths': np.random.randint(10, 30),
                    'facility_deaths': np.random.randint(20, 80),
                    'community_deaths': np.random.randint(30, 120)
                })
        
        self.hmis_data = pd.DataFrame(hmis_data)
        
        # Create spatial data (simplified coordinates)
        spatial_coords = {
            'Kampala': (0.3476, 32.5825),
            'Wakiso': (0.4000, 32.5000),
            'Mukono': (0.3500, 32.7500),
            'Jinja': (0.4244, 33.2042),
            'Masaka': (-0.3333, 31.7333)
        }
        
        self.spatial_data = pd.DataFrame([
            {'district': k, 'lat': v[0], 'lon': v[1]} 
            for k, v in spatial_coords.items()
        ])
        
        return True
    
    def ensemble_classification(self, data):
        """Perform ensemble classification for cause of death prediction"""
        try:
            # Convert pandas DataFrame to R
            r_data = pandas2ri.py2rpy(data)
            
            # R code for ensemble classification
            r_script = '''
            # Prepare data for classification
            prepare_data <- function(data) {
                # Convert categorical variables
                data$sex <- as.factor(data$sex)
                data$healthcare_seeking <- as.factor(data$healthcare_seeking)
                
                # Create symptom features (simplified)
                data$fever <- ifelse(grepl("fever", data$symptoms), 1, 0)
                data$diarrhea <- ifelse(grepl("diarrhea", data$symptoms), 1, 0)
                data$cough <- ifelse(grepl("cough", data$symptoms), 1, 0)
                
                return(data)
            }
            
            # Train ensemble models
            train_ensemble <- function(data) {
                # Prepare data
                data <- prepare_data(data)
                
                # Select features
                features <- c("age", "sex", "duration_illness", "healthcare_seeking", 
                            "fever", "diarrhea", "cough")
                X <- data[, features]
                y <- as.factor(data$cause_of_death)
                
                # Set up training control
                ctrl <- trainControl(method = "cv", number = 5, classProbs = TRUE)
                
                # Train multiple models
                models <- list()
                
                # Random Forest
                models$rf <- train(X, y, method = "rf", trControl = ctrl)
                
                # SVM
                models$svm <- train(X, y, method = "svmRadial", trControl = ctrl)
                
                # Neural Network
                models$nnet <- train(X, y, method = "nnet", trControl = ctrl, trace = FALSE)
                
                # Gradient Boosting
                models$gbm <- train(X, y, method = "gbm", trControl = ctrl, verbose = FALSE)
                
                return(models)
            }
            
            # Make predictions
            predict_ensemble <- function(models, new_data) {
                new_data <- prepare_data(new_data)
                features <- c("age", "sex", "duration_illness", "healthcare_seeking", 
                            "fever", "diarrhea", "cough")
                X_new <- new_data[, features]
                
                # Get predictions from each model
                pred_rf <- predict(models$rf, X_new, type = "prob")
                pred_svm <- predict(models$svm, X_new, type = "prob")
                pred_nnet <- predict(models$nnet, X_new, type = "prob")
                pred_gbm <- predict(models$gbm, X_new, type = "prob")
                
                # Ensemble prediction (average probabilities)
                ensemble_pred <- (pred_rf + pred_svm + pred_nnet + pred_gbm) / 4
                
                return(ensemble_pred)
            }
            '''
            
            # Execute R script
            robjects.r(r_script)
            
            # Train models
            models = robjects.r('train_ensemble')(r_data)
            
            # Make predictions
            predictions = robjects.r('predict_ensemble')(models, r_data)
            
            return {
                'models': models,
                'predictions': predictions,
                'status': 'success'
            }
            
        except Exception as e:
            return {'status': 'error', 'message': str(e)}
    
    def spatial_smoothing(self, data, spatial_data):
        """Perform spatial smoothing analysis"""
        try:
            # Convert to R objects
            r_data = pandas2ri.py2rpy(data)
            r_spatial = pandas2ri.py2rpy(spatial_data)
            
            # R code for spatial analysis
            r_script = '''
            # Spatial smoothing function
            spatial_smoothing <- function(data, spatial_data) {
                # Create spatial weights matrix
                coords <- cbind(spatial_data$lon, spatial_data$lat)
                nb <- knn2nb(knearneigh(coords, k = 3))
                w <- nb2listw(nb)
                
                # Calculate spatial lag
                data$spatial_lag <- lag.listw(w, data$total_deaths, zero.policy = TRUE)
                
                # Spatial smoothing using local regression
                data$smoothed_deaths <- predict(loess(total_deaths ~ spatial_lag, data = data))
                
                return(data)
            }
            '''
            
            robjects.r(r_script)
            result = robjects.r('spatial_smoothing')(r_data, r_spatial)
            
            return {
                'smoothed_data': result,
                'status': 'success'
            }
            
        except Exception as e:
            return {'status': 'error', 'message': str(e)}
    
    def small_area_estimation(self, data):
        """Perform small area estimation"""
        try:
            r_data = pandas2ri.py2rpy(data)
            
            r_script = '''
            # Small area estimation
            small_area_estimation <- function(data) {
                # Group by district and calculate rates
                district_rates <- data %>%
                    group_by(district) %>%
                    summarise(
                        total_deaths = sum(total_deaths),
                        population = n() * 1000,  # Assume 1000 people per case
                        death_rate = total_deaths / population * 1000
                    )
                
                # Apply shrinkage estimation
                district_rates$shrinkage_factor <- 0.3
                district_rates$estimated_rate <- district_rates$death_rate * (1 - district_rates$shrinkage_factor) + 
                                               mean(district_rates$death_rate) * district_rates$shrinkage_factor
                
                return(district_rates)
            }
            '''
            
            robjects.r(r_script)
            result = robjects.r('small_area_estimation')(r_data)
            
            return {
                'estimates': result,
                'status': 'success'
            }
            
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

# Initialize analyzer
analyzer = IMRAnalyzer()

@app.route('/')
def index():
    """Main dashboard"""
    return render_template('index.html')

@app.route('/api/load_sample_data', methods=['POST'])
def load_sample_data():
    """Load sample data"""
    try:
        success = analyzer.load_sample_data()
        if success:
            return jsonify({
                'status': 'success',
                'message': 'Sample data loaded successfully',
                'va_cases': len(analyzer.verbal_autopsy_data),
                'hmis_records': len(analyzer.hmis_data)
            })
        else:
            return jsonify({'status': 'error', 'message': 'Failed to load sample data'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/ensemble_analysis', methods=['POST'])
def ensemble_analysis():
    """Perform ensemble classification analysis"""
    try:
        if analyzer.verbal_autopsy_data is None:
            return jsonify({'status': 'error', 'message': 'No data loaded'})
        
        result = analyzer.ensemble_classification(analyzer.verbal_autopsy_data)
        return jsonify(result)
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/spatial_analysis', methods=['POST'])
def spatial_analysis():
    """Perform spatial smoothing analysis"""
    try:
        if analyzer.hmis_data is None or analyzer.spatial_data is None:
            return jsonify({'status': 'error', 'message': 'No spatial data loaded'})
        
        # Aggregate HMIS data by district
        district_data = analyzer.hmis_data.groupby('district').agg({
            'total_deaths': 'sum',
            'maternal_deaths': 'sum',
            'under5_deaths': 'sum'
        }).reset_index()
        
        # Merge with spatial data
        spatial_merged = district_data.merge(analyzer.spatial_data, on='district')
        
        result = analyzer.spatial_smoothing(spatial_merged, analyzer.spatial_data)
        return jsonify(result)
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/small_area_estimation', methods=['POST'])
def small_area_estimation():
    """Perform small area estimation"""
    try:
        if analyzer.hmis_data is None:
            return jsonify({'status': 'error', 'message': 'No data loaded'})
        
        result = analyzer.small_area_estimation(analyzer.hmis_data)
        return jsonify(result)
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/get_data_summary')
def get_data_summary():
    """Get summary of loaded data"""
    try:
        summary = {
            'verbal_autopsy': {
                'count': len(analyzer.verbal_autopsy_data) if analyzer.verbal_autopsy_data is not None else 0,
                'columns': list(analyzer.verbal_autopsy_data.columns) if analyzer.verbal_autopsy_data is not None else []
            },
            'hmis': {
                'count': len(analyzer.hmis_data) if analyzer.hmis_data is not None else 0,
                'columns': list(analyzer.hmis_data.columns) if analyzer.hmis_data is not None else []
            }
        }
        return jsonify(summary)
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/download_sample_data')
def download_sample_data():
    """Download sample data files"""
    try:
        if analyzer.verbal_autopsy_data is None or analyzer.hmis_data is None:
            analyzer.load_sample_data()
        
        # Create temporary zip file
        temp_dir = tempfile.mkdtemp()
        zip_path = os.path.join(temp_dir, 'imr_sample_data.zip')
        
        with zipfile.ZipFile(zip_path, 'w') as zip_file:
            # Add verbal autopsy data
            va_path = os.path.join(temp_dir, 'verbal_autopsy_sample.csv')
            analyzer.verbal_autopsy_data.to_csv(va_path, index=False)
            zip_file.write(va_path, 'verbal_autopsy_sample.csv')
            
            # Add HMIS data
            hmis_path = os.path.join(temp_dir, 'hmis_sample.csv')
            analyzer.hmis_data.to_csv(hmis_path, index=False)
            zip_file.write(hmis_path, 'hmis_sample.csv')
            
            # Add spatial data
            spatial_path = os.path.join(temp_dir, 'spatial_data_sample.csv')
            analyzer.spatial_data.to_csv(spatial_path, index=False)
            zip_file.write(spatial_path, 'spatial_data_sample.csv')
        
        return send_file(zip_path, as_attachment=True, download_name='imr_sample_data.zip')
        
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('data', exist_ok=True)
    os.makedirs('output', exist_ok=True)
    
    # Load sample data on startup
    analyzer.load_sample_data()
    
    app.run(host='0.0.0.0', port=8000, debug=True)