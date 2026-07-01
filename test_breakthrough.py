"""
Test Breakthrough - Verify Innovation Logic in Safety Shield
"""

import torch
import numpy as np
from safety_shield import SafetyShield

def test_innovation():
    shield = SafetyShield()
    
    # 1. MOCK STATE: Normal operating conditions
    # Mapping: [X, S, P, DO, pH, T, lac, str, feed, phase]
    state = np.array([
        0.5, 0.5, 0.1, 0.5, 0.33, 0.5, 0.1, 0.1, 0.13, 0.0
    ], dtype=np.float32)
    
    # 2. PROPOSED ACTION: Unnatural high feed rate
    # d_feed = 1.0 (very large, will exceed Envelope 0-1.0)
    proposed_action = (1.0, 0, 0, 0, 0)
    
    # 3. MOCK Q-VALUES: High Confidence
    # Action index 0 has much higher Q than others
    q_values = torch.zeros((1, 27))
    q_list = np.linspace(0.1, 1.0, 27)
    q_list[0] = 100.0 # Huge gap for index 0
    q_values[0] = torch.FloatTensor(q_list)
    
    print("\nSCENARIO 1: Unnatural Action + High AI Confidence")
    action, status, reason = shield.validate_action(state, proposed_action, 0, q_values)
    print(f"Status: {status} | Reason: {reason}")
    assert status == "BREAKTHROUGH"

    # 4. MOCK Q-VALUES: Low Confidence
    q_values_low = torch.ones((1, 27)) * 50.0 # All q-values same
    print("\nSCENARIO 2: Unnatural Action + LOW AI Confidence")
    action, status, reason = shield.validate_action(state, proposed_action, 0, q_values_low)
    print(f"Status: {status} | Reason: {reason}")
    assert status == "OVERRIDDEN"

    # 5. SCENARIO 3: Redline Violation (pH too low)
    state_bad_ph = state.copy()
    state_bad_ph[4] = -1.0 # pH < 6.5
    print("\nSCENARIO 3: Redline Violation (pH < 6.5)")
    action, status, reason = shield.validate_action(state_bad_ph, (0.01, 0, 0, 0, 0))
    print(f"Status: {status} | Reason: {reason}")
    assert status == "OVERRIDDEN" and "pH" in reason

    print("\n[SUCCESS] Safety Shield Breakthrough Logic Verified!")

if __name__ == "__main__":
    test_innovation()
