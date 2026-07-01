"""
Reward Function for the Bioreactor Game

The reward function defines what "good" behavior looks like.
It guides the agent to:
1. Keep cells alive (survival)
2. Maintain stable production (productivity)
3. Avoid stressing the cells (stability)

Reward Structure:
- Per step rewards encourage continuous good behavior
- Terminal penalty discourages letting cells die
"""


def calculate_reward(cell_health, production_rate, previous_production, 
                     stress_level, terminal_death=False):
    """
    Calculate the reward for the current step.
    
    Args:
        cell_health: Current cell health (0-100)
        production_rate: Current production rate
        previous_production: Production rate from last step
        stress_level: Current stress level (0-100)
        terminal_death: True if cells just died (episode ending)
    
    Returns:
        float: The total reward for this step
    """
    reward = 0.0
    
    # === TERMINAL PENALTY ===
    # Big penalty for letting cells die - we want to avoid this!
    if terminal_death:
        reward -= 100.0
        return reward  # No other rewards if dead
    
    # === SURVIVAL REWARD ===
    # +1 just for keeping cells alive each step
    # This encourages the agent to at least not kill them
    if cell_health > 0:
        reward += 1.0
    
    # === PRODUCTION REWARDS ===
    # We want production to increase (or at least not decrease)
    production_change = production_rate - previous_production
    
    if production_change > 0:
        # Production went up - good!
        reward += 10.0
    elif production_change < -0.5:  # Small drops are okay, big drops are bad
        # Production dropped significantly - bad!
        reward -= 10.0
    
    # === STRESS PENALTY ===
    # High stress is bad - it leads to cell death
    if stress_level > 60:
        reward -= 5.0
    
    # === BONUS FOR EXCELLENT CONDITIONS ===
    # Extra reward for maintaining really healthy cells
    if cell_health > 80:
        reward += 2.0
    
    # Bonus for good production
    if production_rate > 12:
        reward += 1.0
    
    return reward


def explain_reward(cell_health, production_rate, previous_production,
                   stress_level, terminal_death=False):
    """
    Generate a human-readable explanation of the reward.
    Useful for debugging and understanding agent behavior.
    
    Returns:
        tuple: (total_reward, explanation_string)
    """
    components = []
    total = 0.0
    
    if terminal_death:
        return -100.0, "TERMINAL: Cells died (-100)"
    
    # Survival
    if cell_health > 0:
        total += 1.0
        components.append("Alive (+1)")
    
    # Production change
    production_change = production_rate - previous_production
    if production_change > 0:
        total += 10.0
        components.append(f"Production up (+10)")
    elif production_change < -0.5:
        total -= 10.0
        components.append(f"Production down (-10)")
    
    # Stress
    if stress_level > 60:
        total -= 5.0
        components.append("High stress (-5)")
    
    # Bonuses
    if cell_health > 80:
        total += 2.0
        components.append("Excellent health (+2)")
    
    if production_rate > 12:
        total += 1.0
        components.append("Good production (+1)")
    
    explanation = " | ".join(components) if components else "No special conditions"
    return total, explanation


# Test the reward function
if __name__ == "__main__":
    print("Testing reward function...\n")
    
    # Test case 1: Normal operation
    reward, explanation = explain_reward(
        cell_health=75,
        production_rate=11,
        previous_production=10,
        stress_level=30
    )
    print(f"Normal operation: reward={reward}, {explanation}")
    
    # Test case 2: Excellent conditions
    reward, explanation = explain_reward(
        cell_health=85,
        production_rate=13,
        previous_production=12,
        stress_level=20
    )
    print(f"Excellent conditions: reward={reward}, {explanation}")
    
    # Test case 3: Stressed cells
    reward, explanation = explain_reward(
        cell_health=60,
        production_rate=8,
        previous_production=10,
        stress_level=70
    )
    print(f"Stressed cells: reward={reward}, {explanation}")
    
    # Test case 4: Death
    reward, explanation = explain_reward(
        cell_health=0,
        production_rate=0,
        previous_production=5,
        stress_level=90,
        terminal_death=True
    )
    print(f"Cell death: reward={reward}, {explanation}")
    
    print("\nReward function test passed!")
