import pandas as pd
import recordlinkage
import re

def pre_process(column):
    if pd.isna(column):
        return None
    column = str(column).lower()
    column = re.sub('  +', ' ', column)
    column = re.sub('\n', ' ', column)
    column = column.strip().strip('"').strip("'")
    if not column:
        return None
    return column

def clean_data(input_file, output_file):
    print(f"Reading {input_file}...")
    df = pd.read_excel(input_file)
    df['row_id'] = range(len(df))
    
    # Preprocessing
    df['Clean_Equipment_ID'] = df['Equipment ID'].apply(pre_process)
    df['Clean_Type'] = df['Type'].apply(pre_process)
    df['Clean_Site_ID'] = df['Site ID'].apply(pre_process)

    print("Running Record Linkage (Fellegi-Sunter model via recordlinkage)...")
    # Indexation step (blocking on nothing for a small dataset, but let's block on first letter of type to speed up if needed, 
    # actually 300 rows is small enough for full index)
    indexer = recordlinkage.Index()
    indexer.full()
    candidate_links = indexer.index(df)

    # Comparison step
    compare = recordlinkage.Compare()
    compare.string('Clean_Equipment_ID', 'Clean_Equipment_ID', method='jarowinkler', threshold=0.85, label='Equipment_ID')
    compare.string('Clean_Type', 'Clean_Type', method='jarowinkler', threshold=0.85, label='Type')
    compare.exact('Clean_Site_ID', 'Clean_Site_ID', label='Site_ID')
    
    features = compare.compute(candidate_links, df)
    
    # Classification step using ECM (Expectation/Conditional Maximization) - unsupervised Fellegi-Sunter
    ecm = recordlinkage.ECMClassifier()
    # It requires features to have at least some variation, sometimes it fails if data is too small/clean.
    # We can also use a simple heuristic if ECM fails.
    try:
        ecm.fit_predict(features)
        matches = ecm.predict(features)
    except Exception as e:
        print("ECM failed (often due to small dataset), falling back to heuristic threshold...")
        matches = features[features.sum(axis=1) >= 2].index

    print(f"Found {len(matches)} matched pairs of duplicate records.")
    
    # Assign cluster IDs
    df['Cluster_ID'] = df['row_id']
    
    import networkx as nx
    G = nx.Graph()
    G.add_nodes_from(df['row_id'])
    G.add_edges_from(matches.tolist())
    
    cluster_mapping = {}
    for cluster_id, component in enumerate(nx.connected_components(G)):
        for node in component:
            cluster_mapping[node] = cluster_id
            
    df['Cluster_ID'] = df['row_id'].map(cluster_mapping)
    
    # Create golden records
    golden_ids = df.groupby('Cluster_ID')['Equipment ID'].first().to_dict()
    df['Golden_Equipment_ID'] = df['Cluster_ID'].map(golden_ids)
    
    golden_types = df.groupby('Cluster_ID')['Type'].first().to_dict()
    df['Golden_Type'] = df['Cluster_ID'].map(golden_types)

    # Drop temporary columns
    df.drop(columns=['row_id', 'Clean_Equipment_ID', 'Clean_Type', 'Clean_Site_ID', 'Cluster_ID'], inplace=True)
    
    print(f"Saving to {output_file}...")
    df.to_csv(output_file, index=False)
    print("Done.")

if __name__ == '__main__':
    input_f = 'Smart_Rental_Tracking_Raw_Data.xlsx'
    output_f = 'golden_records.csv'
    clean_data(input_f, output_f)
