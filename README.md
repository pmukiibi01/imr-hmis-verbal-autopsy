# Integrated Mortality Review (IMR) System

A comprehensive web-based platform for analyzing verbal autopsy data and HMIS aggregates to improve cause-of-death signals for district planning in Uganda.

## Overview

The Integrated Mortality Review (IMR) system combines verbal autopsy data with Health Management Information System (HMIS) aggregates to provide:

- **Ensemble Classification**: Advanced machine learning models for cause of death prediction
- **Spatial Smoothing**: Geographic analysis and spatial smoothing of mortality data
- **Small Area Estimation**: Statistical estimation for small geographic areas with limited data
- **Priority Hotspot Identification**: Automated identification of high-risk areas

## Features

### 🔬 Ensemble Classification
- Multiple machine learning algorithms (Random Forest, SVM, Neural Networks, Gradient Boosting, Logistic Regression)
- Weighted ensemble predictions for improved accuracy
- Cross-validation for model evaluation

### 🗺️ Spatial Analysis
- Spatial autocorrelation analysis using Moran's I statistic
- K-nearest neighbors spatial weights
- Local regression smoothing for spatial patterns

### 📊 Small Area Estimation
- Empirical Bayes shrinkage estimation
- Confidence intervals for mortality rates
- Population-based rate calculations

### 🎯 Priority Hotspot Identification
- Combined spatial and statistical analysis
- Priority scoring for targeted interventions
- District-level ranking and recommendations

## Technology Stack

- **Backend**: Python Flask with R integration via rpy2
- **R Packages**: caret, randomForest, sf, spdep, spatialreg, dplyr, ggplot2
- **Frontend**: Bootstrap 5, Plotly.js, Font Awesome
- **Containerization**: Docker and Docker Compose
- **Database**: In-memory processing with CSV data support

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Git (for cloning the repository)

### Installation

1. **Clone the repository** (if not already available):
   ```bash
   git clone <repository-url>
   cd imr-hmis
   ```

2. **Build and start the application**:
   ```bash
   docker-compose up --build
   ```

3. **Access the application**:
   - Main application: http://localhost:8000
   - RStudio (optional): http://localhost:8787 (username: rstudio, password: imr2024)

### Using the Application

1. **Load Sample Data**: Click "Load Sample Data" to populate the system with demonstration data
2. **Run Analyses**: Use the three analysis buttons to perform different types of analysis
3. **View Results**: Results are displayed in the results section below
4. **Download Data**: Use "Download Sample Data" to get sample datasets

## Data Structure

### Verbal Autopsy Data Format

The system expects verbal autopsy data with the following columns:

| Column | Type | Description |
|--------|------|-------------|
| case_id | String | Unique case identifier |
| age | Integer | Age in years |
| sex | String | Gender (M/F) |
| district | String | District name |
| symptoms | List | List of reported symptoms |
| duration_illness | Integer | Duration of illness in days |
| healthcare_seeking | String | Whether healthcare was sought (yes/no) |
| cause_of_death | String | Assigned cause of death |

### HMIS Data Format

HMIS aggregate data should include:

| Column | Type | Description |
|--------|------|-------------|
| district | String | District name |
| month | Integer | Month (1-12) |
| year | Integer | Year |
| total_deaths | Integer | Total deaths |
| maternal_deaths | Integer | Maternal deaths |
| under5_deaths | Integer | Under-5 deaths |
| facility_deaths | Integer | Facility-based deaths |
| community_deaths | Integer | Community deaths |

### Spatial Data Format

Geographic data should include:

| Column | Type | Description |
|--------|------|-------------|
| district | String | District name |
| lat | Float | Latitude |
| lon | Float | Longitude |

## API Endpoints

### Data Management
- `POST /api/load_sample_data` - Load sample data
- `GET /api/download_sample_data` - Download sample data files
- `GET /api/get_data_summary` - Get data summary statistics

### Analysis Endpoints
- `POST /api/ensemble_analysis` - Run ensemble classification
- `POST /api/spatial_analysis` - Run spatial smoothing analysis
- `POST /api/small_area_estimation` - Run small area estimation

## Sample Data

The system includes sample data for demonstration:

- **Verbal Autopsy**: 1,000 cases across 5 districts
- **HMIS Data**: 12 months of aggregate data per district
- **Spatial Data**: Geographic coordinates for 5 districts

### Download Sample Data

You can download sample data files in CSV format:
- `verbal_autopsy_sample.csv` - Verbal autopsy cases
- `hmis_sample.csv` - HMIS aggregate data
- `spatial_data_sample.csv` - Geographic coordinates

## Development

### Project Structure

```
imr-hmis/
├── app.py                 # Main Flask application
├── r_analysis.R          # R analysis functions
├── requirements.txt      # Python dependencies
├── Dockerfile           # Docker configuration
├── docker-compose.yml   # Docker Compose setup
├── templates/
│   └── index.html       # Web interface
├── static/
│   ├── css/            # Custom styles
│   └── js/             # JavaScript files
├── data/               # Data directory
├── output/             # Output directory
└── README.md           # This file
```

### Running Tests

```bash
# Run the application
docker-compose up

# Test the API endpoints
curl -X POST http://localhost:8000/api/load_sample_data
curl -X POST http://localhost:8000/api/ensemble_analysis
```

### Customizing Analysis

The R analysis functions can be customized by modifying `r_analysis.R`:

1. **Add new models** to the ensemble in `train_ensemble()`
2. **Modify spatial weights** in `spatial_smoothing()`
3. **Adjust shrinkage factors** in `small_area_estimation()`
4. **Update priority scoring** in `identify_hotspots()`

## Output and Results

### Ensemble Classification Results
- Model accuracy metrics
- Prediction probabilities
- Feature importance rankings

### Spatial Analysis Results
- Moran's I statistic and p-value
- Smoothed mortality rates
- Spatial lag values

### Small Area Estimation Results
- District-level mortality rates
- Confidence intervals
- Shrinkage factors

### Priority Hotspots
- Ranked list of high-priority districts
- Priority scores
- Recommended interventions

## Troubleshooting

### Common Issues

1. **R package installation fails**:
   - Ensure Docker has sufficient memory (4GB+)
   - Check internet connection for package downloads

2. **Analysis fails with errors**:
   - Verify data format matches expected structure
   - Check that all required columns are present

3. **Web interface not loading**:
   - Ensure port 8000 is not in use
   - Check Docker container logs: `docker-compose logs`

### Logs and Debugging

```bash
# View application logs
docker-compose logs imr-hmis

# Access container shell
docker-compose exec imr-hmis bash

# View R environment
docker-compose exec imr-hmis R
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For technical support or questions:
- Create an issue in the repository
- Contact the development team
- Check the troubleshooting section above

## Acknowledgments

- Uganda Ministry of Health
- District Health Information System (DHIS2)
- R statistical computing community
- Python Flask and rpy2 developers