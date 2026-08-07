import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

def build_alert_engine(input_file, output_file):
    print(f"Reading {input_file}...")
    df = pd.read_csv(input_file)
    
    # 1. Feature Engineering & Synthetic Label
    # We will synthesize a label "Is_Overdue" based on a heuristic if no true label exists.
    # Let's say if Rental Days > 21, it's considered overdue.
    print("Feature Engineering...")
    df['Rental Days'] = df['Rental Days'].fillna(df['Rental Days'].median())
    df['Engine Hours/Day'] = df['Engine Hours/Day'].fillna(df['Engine Hours/Day'].median())
    df['Idle Hours/Day'] = df['Idle Hours/Day'].fillna(df['Idle Hours/Day'].median())
    
    # Synthesize target
    df['Is_Overdue_Target'] = (df['Rental Days'] > 21).astype(int)
    
    # Features for model
    features = ['Rental Days', 'Engine Hours/Day', 'Idle Hours/Day']
    X = df[features]
    y = df['Is_Overdue_Target']
    
    # 2. Train LightGBM Risk Score Model
    print("Training LightGBM model...")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = lgb.LGBMClassifier(n_estimators=50, random_state=42)
    model.fit(X_train, y_train)
    
    preds = model.predict(X_test)
    acc = accuracy_score(y_test, preds)
    print(f"Model Accuracy on synthetic test set: {acc:.2f}")
    
    # Predict risk probabilities for all records
    df['Overdue_Risk_Prob'] = model.predict_proba(X)[:, 1]
    
    # 3. Decision Engine
    print("Running Decision Engine...")
    def decide_action(row):
        risk = row['Overdue_Risk_Prob']
        idle = row['Idle Hours/Day']
        engine = row['Engine Hours/Day']
        
        if risk > 0.6:
            # High risk of overrun
            if idle > 10:
                return "Return Early (High risk, high idle time)"
            elif engine > 10:
                return "Extend (High risk, high utilization)"
            else:
                return "Reassign (High risk, low utilization)"
        elif risk > 0.3:
            return "Monitor (Moderate risk)"
        else:
            return "No Action (Low risk)"
            
    df['Recommended_Action'] = df.apply(decide_action, axis=1)
    
    # Save
    print(f"Saving to {output_file}...")
    df.to_csv(output_file, index=False)
    print("Done.")

if __name__ == '__main__':
    input_f = 'anomalies_report.csv'
    output_f = 'alerts.csv'
    build_alert_engine(input_f, output_f)
