"""
Reward Function V2 - Business-Aware Bioprocess Reward (TUNED)

This reward function reflects real bioprocess economics:
- Product formation is the main goal (revenue)
- Stability and cell health enable production
- Resource usage has costs (feed, energy)
- Stress and waste hurt productivity

TUNING NOTES:
- Rewards are kept small to prevent Q-value explosion
- Positive rewards dominate when culture is healthy
- Penalties are modest to encourage exploration
"""


def calculate_reward_v2(VCD, previous_VCD, product, previous_product,
                        stress, lactate, process_phase,
                        glucose_feed, agitator_RPM, air_flow, pH,
                        terminal_death=False):
    """
    Calculate business-aware reward for current step.
    
    Returns a reward in range roughly [-5, +5] for normal steps.
    Terminal death is -50 (not -200) to avoid Q-value explosion.
    """
    reward = 0.0
    
    # === TERMINAL PENALTY ===
    if terminal_death:
        return -50.0  # Reduced from -200 to prevent Q-explosion
    
    # === SURVIVAL BONUS (Primary) ===
    # Main positive signal: staying alive with healthy VCD
    if VCD > 0.5:
        reward += 1.0  # Base survival reward
        
        # Extra bonus for good VCD
        if VCD > 3.0:
            reward += 0.5
        if VCD > 8.0:
            reward += 0.5
    
    # === PRODUCT FORMATION ===
    # Reward product increase (scaled by phase)
    product_increase = product - previous_product
    if product_increase > 0:
        phase_multiplier = [1.0, 3.0, 1.5][process_phase]
        reward += min(product_increase * 10.0 * phase_multiplier, 3.0)  # Capped
    
    # === VCD GROWTH (Growth Phase) ===
    if process_phase == 0:
        VCD_change = VCD - previous_VCD
        if VCD_change > 0:
            reward += min(VCD_change * 2.0, 1.0)  # Reward growth, capped
    
    # === STRESS PENALTY (Modest) ===
    if stress > 50:
        reward -= min((stress - 50) * 0.02, 1.0)  # Max -1.0
    
    # === LACTATE PENALTY (Modest) ===
    if lactate > 3.0:
        reward -= min((lactate - 3.0) * 0.2, 1.0)  # Max -1.0
    
    # === pH PENALTY (Small) ===
    pH_deviation = abs(pH - 7.0)
    if pH_deviation > 0.3:
        reward -= min(pH_deviation * 0.3, 0.5)  # Max -0.5
    
    # === EFFICIENCY BONUS ===
    # Bonus for keeping resource usage reasonable
    if glucose_feed < 0.4 and VCD > 3.0:
        reward += 0.2  # Efficient feeding
    if agitator_RPM < 250:
        reward += 0.1  # Efficient agitation
    
    return reward


def explain_reward_v2(VCD, previous_VCD, product, previous_product,
                      stress, lactate, process_phase,
                      glucose_feed, agitator_RPM, air_flow, pH,
                      terminal_death=False):
    """Generate human-readable reward breakdown."""
    components = []
    total = 0.0
    
    if terminal_death:
        return -50.0, ["TERMINAL: Culture died (-50)"]
    
    # Survival
    if VCD > 0.5:
        total += 1.0
        components.append("Alive (+1)")
        if VCD > 3.0:
            total += 0.5
        if VCD > 8.0:
            total += 0.5
    
    # Product
    product_increase = product - previous_product
    if product_increase > 0:
        phase_mult = [1.0, 3.0, 1.5][process_phase]
        val = min(product_increase * 10.0 * phase_mult, 3.0)
        total += val
        components.append(f"Product +{val:.2f}")
    
    # VCD growth
    if process_phase == 0:
        VCD_change = VCD - previous_VCD
        if VCD_change > 0:
            val = min(VCD_change * 2.0, 1.0)
            total += val
            components.append(f"VCD growth +{val:.2f}")
    
    # Stress
    if stress > 50:
        val = -min((stress - 50) * 0.02, 1.0)
        total += val
        components.append(f"Stress {val:.2f}")
    
    # Lactate
    if lactate > 3.0:
        val = -min((lactate - 3.0) * 0.2, 1.0)
        total += val
        components.append(f"Lactate {val:.2f}")
    
    # pH
    pH_deviation = abs(pH - 7.0)
    if pH_deviation > 0.3:
        val = -min(pH_deviation * 0.3, 0.5)
        total += val
        components.append(f"pH {val:.2f}")
    
    # Efficiency
    if glucose_feed < 0.4 and VCD > 3.0:
        total += 0.2
        components.append("Efficient feed +0.2")
    if agitator_RPM < 250:
        total += 0.1
        components.append("Efficient agit +0.1")
    
    return total, components


# Test
if __name__ == "__main__":
    print("Testing TUNED V2 reward function...\n")
    
    # Healthy production step
    reward, components = explain_reward_v2(
        VCD=10.0, previous_VCD=9.9,
        product=3.0, previous_product=2.95,
        stress=25, lactate=1.5, process_phase=1,
        glucose_feed=0.3, agitator_RPM=200, air_flow=1.0, pH=7.0
    )
    print(f"Healthy production: reward={reward:.2f}")
    print(f"  Components: {components}\n")
    
    # Low VCD struggling
    reward, components = explain_reward_v2(
        VCD=1.0, previous_VCD=1.1,
        product=0.5, previous_product=0.48,
        stress=55, lactate=3.5, process_phase=0,
        glucose_feed=0.5, agitator_RPM=300, air_flow=1.2, pH=6.8
    )
    print(f"Struggling culture: reward={reward:.2f}")
    print(f"  Components: {components}\n")
    
    # Death
    reward, components = explain_reward_v2(
        VCD=0, previous_VCD=0.3, product=0, previous_product=0,
        stress=80, lactate=5, process_phase=2,
        glucose_feed=0, agitator_RPM=100, air_flow=0.5, pH=6.5,
        terminal_death=True
    )
    print(f"Culture death: reward={reward:.2f}")
    print(f"  Components: {components}")
