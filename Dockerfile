FROM rocker/r-ver:4.3.2

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libcurl4-openssl-dev \
    libssl-dev \
    libxml2-dev \
    libgdal-dev \
    libproj-dev \
    libgeos-dev \
    libudunits2-dev \
    python3 \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /tmp/requirements.txt
RUN pip3 install -r /tmp/requirements.txt

# Install R packages
RUN R -e "install.packages(c('caret', 'randomForest', 'e1071', 'nnet', 'rpart', 'gbm', 'glmnet', 'ROCR', 'sf', 'sp', 'rgeos', 'rgdal', 'maptools', 'spdep', 'spatialreg', 'shiny', 'DT', 'plotly', 'leaflet', 'RColorBrewer', 'viridis', 'dplyr', 'tidyr', 'ggplot2', 'readr', 'jsonlite', 'httr', 'plumber'), repos='https://cran.rstudio.com/')"

# Set working directory
WORKDIR /app

# Copy application files
COPY . /app/

# Expose port
EXPOSE 8000

# Run the application
CMD ["python3", "app.py"]