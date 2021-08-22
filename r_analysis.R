# Integrated Mortality Review (IMR) R Analysis Script
# This script contains the core R functions for ensemble classification,
# spatial smoothing, and small area estimation

# Load required libraries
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

# Function to prepare data for classification
prepare_data <- function(data) {
  # Convert categorical variables
  data$sex <- as.factor(data$sex)
  data$healthcare_seeking <- as.factor(data$healthcare_seeking)
  
  # Create symptom features (simplified)
  data$fever <- ifelse(grepl("fever", data$symptoms), 1, 0)
  data$diarrhea <- ifelse(grepl("diarrhea", data$symptoms), 1, 0)
  data$cough <- ifelse(grepl("cough", data$symptoms), 1, 0)
  data$headache <- ifelse(grepl("headache", data$symptoms), 1, 0)
  data$chest_pain <- ifelse(grepl("chest_pain", data$symptoms), 1, 0)
  
  return(data)
}

# Function to train ensemble models
train_ensemble <- function(data) {
  # Prepare data
  data <- prepare_data(data)
  
  # Select features
  features <- c("age", "sex", "duration_illness", "healthcare_seeking", 
                "fever", "diarrhea", "cough", "headache", "chest_pain")
  X <- data[, features]
  y <- as.factor(data$cause_of_death)
  
  # Set up training control
  ctrl <- trainControl(method = "cv", number = 5, classProbs = TRUE, 
                      summaryFunction = multiClassSummary)
  
  # Train multiple models
  models <- list()
  
  # Random Forest
  models$rf <- train(X, y, method = "rf", trControl = ctrl, 
                     metric = "Accuracy", tuneLength = 3)
  
  # SVM
  models$svm <- train(X, y, method = "svmRadial", trControl = ctrl,
                      metric = "Accuracy", tuneLength = 3)
  
  # Neural Network
  models$nnet <- train(X, y, method = "nnet", trControl = ctrl,
                       metric = "Accuracy", trace = FALSE, tuneLength = 3)
  
  # Gradient Boosting
  models$gbm <- train(X, y, method = "gbm", trControl = ctrl,
                      metric = "Accuracy", verbose = FALSE, tuneLength = 3)
  
  # Logistic Regression
  models$glm <- train(X, y, method = "glm", trControl = ctrl,
                     metric = "Accuracy")
  
  return(models)
}

# Function to make ensemble predictions
predict_ensemble <- function(models, new_data) {
  new_data <- prepare_data(new_data)
  features <- c("age", "sex", "duration_illness", "healthcare_seeking", 
                "fever", "diarrhea", "cough", "headache", "chest_pain")
  X_new <- new_data[, features]
  
  # Get predictions from each model
  pred_rf <- predict(models$rf, X_new, type = "prob")
  pred_svm <- predict(models$svm, X_new, type = "prob")
  pred_nnet <- predict(models$nnet, X_new, type = "prob")
  pred_gbm <- predict(models$gbm, X_new, type = "prob")
  pred_glm <- predict(models$glm, X_new, type = "prob")
  
  # Ensemble prediction (weighted average)
  weights <- c(0.25, 0.2, 0.2, 0.2, 0.15)  # Weights for each model
  ensemble_pred <- weights[1] * pred_rf + weights[2] * pred_svm + 
                   weights[3] * pred_nnet + weights[4] * pred_gbm + 
                   weights[5] * pred_glm
  
  # Get final predictions
  final_pred <- colnames(ensemble_pred)[apply(ensemble_pred, 1, which.max)]
  
  return(list(
    probabilities = ensemble_pred,
    predictions = final_pred
  ))
}

# Function for spatial smoothing
spatial_smoothing <- function(data, spatial_data) {
  # Create spatial weights matrix
  coords <- cbind(spatial_data$lon, spatial_data$lat)
  
  # Create k-nearest neighbors
  knn <- knearneigh(coords, k = min(3, nrow(spatial_data) - 1))
  nb <- knn2nb(knn)
  w <- nb2listw(nb, style = "W")
  
  # Calculate spatial lag
  data$spatial_lag <- lag.listw(w, data$total_deaths, zero.policy = TRUE)
  
  # Spatial smoothing using local regression
  if (sum(!is.na(data$spatial_lag)) > 0) {
    data$smoothed_deaths <- predict(loess(total_deaths ~ spatial_lag, 
                                        data = data, na.action = na.exclude))
  } else {
    data$smoothed_deaths <- data$total_deaths
  }
  
  # Calculate spatial autocorrelation
  moran_test <- moran.test(data$total_deaths, w, zero.policy = TRUE)
  
  return(list(
    smoothed_data = data,
    moran_statistic = moran_test$statistic,
    moran_pvalue = moran_test$p.value
  ))
}

# Function for small area estimation
small_area_estimation <- function(data) {
  # Group by district and calculate rates
  district_rates <- data %>%
    group_by(district) %>%
    summarise(
      total_deaths = sum(total_deaths, na.rm = TRUE),
      maternal_deaths = sum(maternal_deaths, na.rm = TRUE),
      under5_deaths = sum(under5_deaths, na.rm = TRUE),
      facility_deaths = sum(facility_deaths, na.rm = TRUE),
      community_deaths = sum(community_deaths, na.rm = TRUE),
      n_months = n(),
      .groups = 'drop'
    ) %>%
    mutate(
      population = n_months * 1000,  # Assume 1000 people per month
      death_rate = total_deaths / population * 1000,
      maternal_rate = maternal_deaths / population * 1000,
      under5_rate = under5_deaths / population * 1000
    )
  
  # Apply shrinkage estimation (Empirical Bayes)
  overall_rate <- mean(district_rates$death_rate, na.rm = TRUE)
  overall_var <- var(district_rates$death_rate, na.rm = TRUE)
  
  district_rates$shrinkage_factor <- overall_var / (overall_var + district_rates$death_rate / district_rates$population)
  district_rates$shrinkage_factor[is.na(district_rates$shrinkage_factor)] <- 0
  
  district_rates$estimated_rate <- district_rates$death_rate * (1 - district_rates$shrinkage_factor) + 
                                  overall_rate * district_rates$shrinkage_factor
  
  # Calculate confidence intervals
  district_rates$se_rate <- sqrt(district_rates$death_rate / district_rates$population)
  district_rates$ci_lower <- district_rates$estimated_rate - 1.96 * district_rates$se_rate
  district_rates$ci_upper <- district_rates$estimated_rate + 1.96 * district_rates$se_rate
  
  return(district_rates)
}

# Function to create priority hotspots
identify_hotspots <- function(spatial_results, small_area_results) {
  # Combine spatial and small area results
  hotspots <- merge(spatial_results$smoothed_data, small_area_results, by = "district")
  
  # Identify priority areas (high rates, high spatial clustering)
  hotspots$priority_score <- scale(hotspots$estimated_rate) + 
                           scale(hotspots$smoothed_deaths) + 
                           scale(hotspots$spatial_lag)
  
  # Rank districts by priority
  hotspots <- hotspots[order(hotspots$priority_score, decreasing = TRUE), ]
  
  return(hotspots)
}

# Function to generate summary statistics
generate_summary_stats <- function(va_data, hmis_data, analysis_results) {
  summary_stats <- list(
    verbal_autopsy = list(
      total_cases = nrow(va_data),
      age_distribution = summary(va_data$age),
      sex_distribution = table(va_data$sex),
      cause_distribution = table(va_data$cause_of_death),
      healthcare_seeking_rate = mean(va_data$healthcare_seeking == "yes", na.rm = TRUE)
    ),
    hmis = list(
      total_records = nrow(hmis_data),
      districts = length(unique(hmis_data$district)),
      total_deaths = sum(hmis_data$total_deaths, na.rm = TRUE),
      maternal_deaths = sum(hmis_data$maternal_deaths, na.rm = TRUE),
      under5_deaths = sum(hmis_data$under5_deaths, na.rm = TRUE)
    ),
    analysis = analysis_results
  )
  
  return(summary_stats)
}

# Main analysis function
run_imr_analysis <- function(va_data, hmis_data, spatial_data) {
  cat("Starting Integrated Mortality Review Analysis...\n")
  
  # 1. Ensemble Classification
  cat("Training ensemble models...\n")
  ensemble_models <- train_ensemble(va_data)
  ensemble_predictions <- predict_ensemble(ensemble_models, va_data)
  
  # 2. Spatial Analysis
  cat("Performing spatial smoothing...\n")
  district_data <- hmis_data %>%
    group_by(district) %>%
    summarise(
      total_deaths = sum(total_deaths, na.rm = TRUE),
      maternal_deaths = sum(maternal_deaths, na.rm = TRUE),
      under5_deaths = sum(under5_deaths, na.rm = TRUE),
      .groups = 'drop'
    )
  
  spatial_merged <- merge(district_data, spatial_data, by = "district")
  spatial_results <- spatial_smoothing(spatial_merged, spatial_data)
  
  # 3. Small Area Estimation
  cat("Performing small area estimation...\n")
  small_area_results <- small_area_estimation(hmis_data)
  
  # 4. Identify Hotspots
  cat("Identifying priority hotspots...\n")
  hotspots <- identify_hotspots(spatial_results, small_area_results)
  
  # 5. Generate Summary
  cat("Generating summary statistics...\n")
  summary_stats <- generate_summary_stats(va_data, hmis_data, list(
    ensemble_accuracy = max(ensemble_models$rf$results$Accuracy),
    spatial_autocorrelation = spatial_results$moran_statistic,
    hotspots_identified = nrow(hotspots)
  ))
  
  return(list(
    ensemble_models = ensemble_models,
    ensemble_predictions = ensemble_predictions,
    spatial_results = spatial_results,
    small_area_results = small_area_results,
    hotspots = hotspots,
    summary_stats = summary_stats
  ))
}

cat("IMR R Analysis Script Loaded Successfully\n")