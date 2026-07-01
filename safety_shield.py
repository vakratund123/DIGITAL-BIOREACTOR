"""
Safety Shield - Three-Tier Guardrail System for AI7 Bioreactor
Tier 1: Redlines (Lethal Limits)
Tier 2: Breakthrough Envelope (Qualified Innovation)
Tier 3: Audit & Override (Graceful Fallback)
"""

import numpy as np
from baseline_v3_controller import BaselineV3Controller

class SafetyShield:
    def __init__(self, agent_name="AI7_DQN_V3"):
        self.agent_name = agent_name
        self.baseline = BaselineV3Controller()
        
        # TIER 1: PHYSIOLOGICAL REDLINES (Non-negotiable)
        self.REDLINES = {
            'pH': (6.5, 7.5),
            'temperature': (34.0, 40.0),
            'DO': (10.0, 100.0),
            'biomass': (0.0, 100.0),
            'substrate': (0.0, 20.0),
        }
        
        # TIER 2: INNOVATION ENVELOPE (Breakthrough boundaries)
        # Based on historical 100_Batches_IndPenSim stats
        self.ENVELOPE = {
            'feed_rate': (0.0, 1.0),
            'agitation': (150, 350),
            'airflow': (0.8, 1.5),
        }

    def validate_action(self, state, proposed_action, action_idx=None, q_values=None):
        """
        Validate an AI action.
        proposed_action: (d_feed, d_agit, d_air, d_temp, d_base)
        state: normalized state vector from simulator
        
        Returns: (final_action, safety_status, reason)
        """
        # 1. DENORMALIZE FOR REDLINE CHECK
        # Mapping: 0:X, 1:S, 2:P, 3:DO, 4:pH, 5:T, 6:lac, 7:str, 8:feed, 9:phase
        X = state[0] * 20.0
        S = state[1] * 10.0
        P = state[2] * 10.0
        DO = state[3] * 100.0
        pH = state[4] * 1.5 + 6.5
        T = state[5] * 4.0 + 35.0
        
        if pH < self.REDLINES['pH'][0] or pH > self.REDLINES['pH'][1]:
            return self.fallback(state, f"REJECTED: pH={pH:.2f} Redline Violation")
        if T < self.REDLINES['temperature'][0] or T > self.REDLINES['temperature'][1]:
            return self.fallback(state, f"REJECTED: Temp={T:.1f} Redline Violation")
        if DO < self.REDLINES['DO'][0]:
            return self.fallback(state, f"REJECTED: Critical DO={DO:.1f}%")

        # 2. TIER 2 CHECK: Breakthrough Qualification
        # If action is "unnatural" (outside envelope), require high confidence
        is_unnatural = False
        d_feed, d_agit, d_air, d_temp, d_base = proposed_action
        
        # Current values
        curr_feed = state[8] * 1.5
        new_feed = curr_feed + d_feed
        
        # Check if new feed is outside "normal" commercial bounds
        if new_feed < self.ENVELOPE['feed_rate'][0] or new_feed > self.ENVELOPE['feed_rate'][1]:
            is_unnatural = True
            
        # Check if agitation/airflow deltas are unusually aggressive
        if abs(d_air) > 0.1 or abs(d_agit) > 20: 
            is_unnatural = True
            
        if is_unnatural:
            # Check AI confidence (Q-value gap)
            if q_values is not None:
                q_list = q_values.detach().cpu().numpy().flatten()
                best_q = np.max(q_list)
                mean_q = np.mean(q_list)
                confidence = (best_q - mean_q) / (np.std(q_list) + 1e-6)
                
                if confidence > 3.0: # 3-sigma confidence for breakthroughs
                    return proposed_action, "BREAKTHROUGH", "Unnatural action allowed due to high AI confidence"
                else:
                    return self.fallback(state, f"REJECTED: Unnatural Move (Conf={confidence:.1f}<3.0)")
            else:
                # No confidence data, be conservative
                return self.fallback(state, "REJECTED: Unnatural Move (Shadow Mode Only)")

        return proposed_action, "SAFE", "AI action within limits"

    def fallback(self, state, reason):
        """Reverts control to industrial baseline."""
        safe_action = self.baseline.get_action(state)
        return safe_action, "OVERRIDDEN", reason

if __name__ == "__main__":
    # Test Shield
    shield = SafetyShield()
    # Mock state: pH=6.0 (Critical)
    mock_state = np.zeros(10)
    mock_state[5] = 0.0 # Redline pH=6.5
    
    action, status, reason = shield.validate_action(mock_state, (0.05, 0, 0, 0, 0))
    print(f"Status: {status} | Reason: {reason}")
