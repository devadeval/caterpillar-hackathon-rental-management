import os
from clean_data import clean_data
from anomaly_detection import detect_anomalies
from alert_engine import build_alert_engine
from demand_forecast import forecast_demand

def main():
    raw_data_file = 'Smart_Rental_Tracking_Raw_Data.xlsx'
    golden_records_file = 'golden_records.csv'
    anomalies_file = 'anomalies_report.csv'
    alerts_file = 'alerts.csv'
    forecast_file = 'forecast.csv'

    print("=== Step 1: Data Cleaning (Record Linkage) ===")
    clean_data(raw_data_file, golden_records_file)
    
    print("\n=== Step 2: Anomaly Detection ===")
    # Pass golden records into anomaly detection
    detect_anomalies(golden_records_file, anomalies_file)
    
    print("\n=== Step 3: Alert Engine ===")
    # Build alert engine on top of anomaly report to include both sets of flags
    build_alert_engine(anomalies_file, alerts_file)
    
    print("\n=== Step 4: Demand Forecasting ===")
    # Forecast demand based on the cleaned records
    forecast_demand(golden_records_file, forecast_file)
    
    print("\n=== Pipeline Complete ===")
    print(f"Outputs generated: {golden_records_file}, {anomalies_file}, {alerts_file}, {forecast_file}")

if __name__ == '__main__':
    main()
