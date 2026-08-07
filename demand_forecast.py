import pandas as pd
from prophet import Prophet
import os

def forecast_demand(input_file, output_file):
    print(f"Reading {input_file}...")
    df = pd.read_csv(input_file)
    
    # 1. Build Timeseries of Active Units per Site
    print("Building timeseries...")
    # Convert dates to datetime
    df['Check-In Date'] = pd.to_datetime(df['Check-In Date'], errors='coerce')
    df['Check-Out Date'] = pd.to_datetime(df['Check-Out Date'], errors='coerce')
    
    # Filter rows with valid dates and sites
    ts_df = df.dropna(subset=['Check-In Date', 'Check-Out Date', 'Site ID'])
    
    if len(ts_df) == 0:
        print("No valid date/site combinations found. Cannot run forecast.")
        return
        
    # Find min and max dates across the whole dataset
    min_date = ts_df['Check-In Date'].min()
    max_date = ts_df['Check-Out Date'].max()
    date_range = pd.date_range(start=min_date, end=max_date, freq='D')
    
    # We will compute active counts per day per site
    # A piece of equipment is active from Check-In to Check-Out
    site_ts = []
    
    for site in ts_df['Site ID'].unique():
        site_data = ts_df[ts_df['Site ID'] == site]
        
        counts = []
        for d in date_range:
            active_count = ((site_data['Check-In Date'] <= d) & (site_data['Check-Out Date'] >= d)).sum()
            counts.append({'ds': d, 'y': active_count, 'Site_ID': site})
            
        site_ts.extend(counts)
        
    ts_all = pd.DataFrame(site_ts)
    
    # 2. Train Prophet and Forecast
    print("Training Prophet models per site...")
    forecast_results = []
    
    for site in ts_all['Site_ID'].unique():
        site_df = ts_all[ts_all['Site_ID'] == site][['ds', 'y']]
        
        # Initialize and fit
        m = Prophet(yearly_seasonality=False, daily_seasonality=False)
        m.fit(site_df)
        
        # Forecast 30 days
        future = m.make_future_dataframe(periods=30)
        forecast = m.predict(future)
        
        # Keep only the future 30 days
        future_forecast = forecast[forecast['ds'] > max_date].copy()
        future_forecast['Site_ID'] = site
        future_forecast = future_forecast[['ds', 'yhat', 'Site_ID']]
        
        forecast_results.append(future_forecast)
        
    final_forecast = pd.concat(forecast_results, ignore_index=True)
    final_forecast.rename(columns={'ds': 'Date', 'yhat': 'Forecasted_Demand'}, inplace=True)
    
    # Save
    print(f"Saving to {output_file}...")
    final_forecast.to_csv(output_file, index=False)
    print("Done.")

if __name__ == '__main__':
    input_f = 'golden_records.csv' # or from anywhere that has Check-in/out
    output_f = 'forecast.csv'
    forecast_demand(input_f, output_f)
