"""
Offline Replay Buffer - Convert Standardized CSV to RL Transitions

Processes multi-batch bioreactor data:
- Discretizes continuous historical actions to the 27-action V3 space
- Calculates retroactive rewards using reward_v3.py
- Normalizes state vectors to [0, 1] range
- Exports a serialized ReplayBuffer for CQL training
"""

import pandas as pd
import numpy as np
import os
import torch
import pickle
from ai_agent_v3 import DQNAgentV3
from reward_v3 import calculate_reward_v3

# Constants for state normalization (matching BioreactorV3Simulator._get_state)
STATE_SCALING = {
    'biomass': 20.0,
    'glucose': 10.0,
    'product': 10.0,
    'DO': 100.0,
    'pH_offset': 6.5,
    'pH_scale': 1.5,
    'temp_offset': 35.0,
    'temp_scale': 4.0,
    'lactate': 5.0,
    'stress': 100.0,
    'feed_rate': 1.5,
    'phase': 2.0
}

def get_action_index(d_feed, d_air, d_base):
    """
    Find the index of the discrete action closest to historical deltas.
    
    Args:
        d_feed: Change in feed rate (g/L/h)
        d_air: Change in airflow (vvm)
        d_base: Change in pH from base/acid
    """
    best_idx = 0
    min_dist = float('inf')
    
    for i, act in enumerate(DQNAgentV3.ACTION_SPACE):
        # act = (d_feed, d_agit, d_air, d_temp, d_base)
        dist = (
            (d_feed - act[0])**2 + 
            (d_air - act[2])**2 + 
            (d_base - act[4])**2
        )
        if dist < min_dist:
            min_dist = dist
            best_idx = i
            
    return best_idx

def extract_state(row):
    """Convert a CSV row to a normalized 10-dim state vector."""
    # Handle NaN values with defaults
    X = row.get('biomass', 0.5)
    S = row.get('glucose', 5.0)
    P = row.get('product', 0.0)
    DO = row.get('DO', 50.0)
    pH = row.get('pH', 7.0)
    T = row.get('temperature', 37.0)
    L = row.get('lactate', 0.0)
    stress = row.get('stress', 10.0)
    feed = row.get('feed_rate', 0.2)
    # Phase estimation based on growth rate / time if not present
    phase = row.get('process_phase', 0) 
    
    state = np.array([
        X / STATE_SCALING['biomass'],
        S / STATE_SCALING['glucose'],
        P / STATE_SCALING['product'],
        DO / STATE_SCALING['DO'],
        (pH - STATE_SCALING['pH_offset']) / STATE_SCALING['pH_scale'],
        (T - STATE_SCALING['temp_offset']) / STATE_SCALING['temp_scale'],
        L / STATE_SCALING['lactate'],
        stress / STATE_SCALING['stress'],
        feed / STATE_SCALING['feed_rate'],
        phase / STATE_SCALING['phase']
    ], dtype=np.float32)
    
    return np.nan_to_num(state)

def build_offline_buffer(csv_path, output_path="data/offline_buffer.pkl"):
    """
    Read standardized CSV and build RL transitions.
    """
    print(f"Building offline buffer from {csv_path}...")
    df = pd.read_csv(csv_path)
    
    transitions = []
    
    # Process by batch_id
    if 'batch_id' in df.columns:
        groups = df.groupby('batch_id')
    else:
        # Fallback to single batch
        groups = [("single", df)]
        
    for bid, batch in groups:
        batch = batch.sort_values('timestamp').reset_index(drop=True)
        n = len(batch)
        if n < 2: continue
        
        # We need process_phase for reward. If not present, we'll guesstimate
        if 'process_phase' not in batch.columns:
            # Simple heuristic: 0-30% growth, 30-80% production, 80%+ decline
            times = batch['timestamp']
            t_max = times.max()
            def get_phase(t):
                if t < 0.3 * t_max: return 0
                if t < 0.8 * t_max: return 1
                return 2
            batch['process_phase'] = times.apply(get_phase)
            
        for i in range(n - 1):
            row = batch.iloc[i]
            next_row = batch.iloc[i+1]
            
            # --- 1. State ---
            s = extract_state(row)
            ns = extract_state(next_row)
            
            # --- 2. Action ---
            # Compute deltas
            d_feed = next_row.get('feed_rate', 0) - row.get('feed_rate', 0)
            d_air = 0 # Airflow usually not in standardized yet, or use Aeration
            d_base = next_row.get('pH', 7) - row.get('pH', 7) # Simplified
            
            a_idx = get_action_index(d_feed, d_air, d_base)
            
            # --- 3. Reward ---
            r = calculate_reward_v3(
                X=next_row.get('biomass', 0),
                previous_X=row.get('biomass', 0),
                P=next_row.get('product', 0),
                previous_P=row.get('product', 0),
                S=next_row.get('glucose', 0),
                DO=next_row.get('DO', 50),
                stress=next_row.get('stress', 0),
                lactate=next_row.get('lactate', 0),
                pH=next_row.get('pH', 7),
                process_phase=int(row.get('process_phase', 0)),
                feed_rate=row.get('feed_rate', 0),
                agitation=float(row.get('agitation', 200))
            )
            
            done = 1.0 if (i == n - 2) else 0.0
            
            transitions.append((s, a_idx, r, ns, done))
            
    print(f"Extracted {len(transitions)} transitions from {len(groups)} batches")
    
    # Save as pickle
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'wb') as f:
        pickle.dump(transitions, f)
        
    print(f"Buffer saved to {output_path}")
    return transitions

if __name__ == "__main__":
    csv = "data/processed/100_Batches_IndPenSim_V3_standardized.csv"
    if os.path.exists(csv):
        build_offline_buffer(csv)
    else:
        print(f"Error: {csv} not found. Run main_agent.py first.")
