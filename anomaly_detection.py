import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest

def detect_anomalies(input_file, output_file):
    print(f"Reading {input_file}...")
    df = pd.read_csv(input_file)
    
    # Initialize severity and reasons
    df['Anomaly_Severity'] = 'Normal'
    df['Anomaly_Reason'] = ''
    
    def add_anomaly(index, severity, reason):
        # Update severity if higher priority
        priority = {'Normal': 0, 'High': 1, 'Critical': 2}
        current_sev = df.at[index, 'Anomaly_Severity']
        if priority[severity] > priority[current_sev]:
            df.at[index, 'Anomaly_Severity'] = severity
        
        current_reason = df.at[index, 'Anomaly_Reason']
        if current_reason:
            df.at[index, 'Anomaly_Reason'] = f"{current_reason} | {reason}"
        else:
            df.at[index, 'Anomaly_Reason'] = reason

    # 1. Rule Checks (Critical)
    print("Running Rule Checks...")
    for index, row in df.iterrows():
        if pd.isna(row['Site ID']):
            add_anomaly(index, 'Critical', 'Missing Site ID')
        if pd.notna(row['Engine Hours/Day']) and row['Engine Hours/Day'] <= 0:
            add_anomaly(index, 'Critical', 'Zero or negative Engine Hours')

    # 2. Z-Score (High)
    print("Running Z-Score Analysis...")
    for col in ['Engine Hours/Day', 'Idle Hours/Day', 'Rental Days']:
        if col in df.columns:
            mean = df[col].mean()
            std = df[col].std()
            if std > 0:
                z_scores = (df[col] - mean) / std
                outliers = df.index[np.abs(z_scores) > 3].tolist()
                for idx in outliers:
                    add_anomaly(idx, 'High', f'Statistical outlier in {col} (Z={z_scores[idx]:.2f})')
                    
    # 3. Isolation Forest (Normal)
    print("Running Isolation Forest...")
    # Select numerical features for isolation forest, drop NaNs for training
    features = ['Engine Hours/Day', 'Idle Hours/Day', 'Rental Days']
    iso_df = df[features].copy()
    
    # Fill NaNs with median for isolation forest just to score them
    for col in features:
        if col in iso_df.columns:
            iso_df[col] = iso_df[col].fillna(iso_df[col].median())
            
    clf = IsolationForest(contamination=0.05, random_state=42)
    clf.fit(iso_df)
    
    # Predict (-1 is anomaly, 1 is normal)
    preds = clf.predict(iso_df)
    anomaly_indices = df.index[preds == -1].tolist()
    
    for idx in anomaly_indices:
        # Only flag if not already flagged as Critical or High to avoid clutter,
        # but the logic says "cheapest first" and "Isolation forest catches subtler anomalies".
        if df.at[idx, 'Anomaly_Severity'] == 'Normal':
            add_anomaly(idx, 'Normal', 'Flagged by Isolation Forest (multivariate anomaly)')
        elif df.at[idx, 'Anomaly_Severity'] in ['High', 'Critical']:
            # Append reason but don't lower severity
            df.at[idx, 'Anomaly_Reason'] += " | Also flagged by Isolation Forest"

    # Save
    print(f"Saving to {output_file}...")
    df.to_csv(output_file, index=False)
    print("Done.")

if __name__ == '__main__':
    input_f = 'golden_records.csv'
    output_f = 'anomalies_report.csv'
    detect_anomalies(input_f, output_f)
