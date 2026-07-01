"""
Reward Function V3 - Kinetics-Aware Bioprocess Reward

Designed for the mechanistic V3 simulator:
- Rewards product formation (Luedeking-Piret output)
- Penalizes stress and waste (lactate)
- Penalizes inefficient resource usage
- Capped penalties to prevent Q-value explosion

All rewards are kept in [-10, +5] range per step for DQN stability.
"""


def calculate_reward_v3(X, previous_X, P, previous_P, S, DO,
                        stress, lactate, pH, process_phase,
                        feed_rate, agitation, terminal_death=False):
    """
    Calculate reward for one simulation step.

    Args:
        X: Current biomass (g/L)
        previous_X: Previous biomass
        P: Current product (g/L)
        previous_P: Previous product
        S: Substrate (g/L)
        DO: Dissolved oxygen (%)
        stress: Stress index (0-100)
        lactate: Lactate (g/L)
        pH: Current pH
        process_phase: 0=growth, 1=production, 2=decline
        feed_rate: Current feed rate
        agitation: Current RPM
        terminal_death: True if culture died

    Returns:
        float: Reward value
    """
    if terminal_death:
        return -50.0

    reward = 0.0

    # ==========================================================
    # POSITIVE REWARDS
    # ==========================================================

    # 1. Survival bonus (alive with decent biomass)
    if X > 0.5:
        reward += 1.0
        if X > 5.0:
            reward += 0.5
        if X > 10.0:
            reward += 0.5

    # 2. Product formation (main goal)
    dP = P - previous_P
    if dP > 0:
        phase_mult = [1.0, 3.0, 1.5][process_phase]
        reward += min(dP * 20.0 * phase_mult, 3.0)   # Capped at 3

    # 3. Biomass growth (especially in growth phase)
    dX = X - previous_X
    if process_phase == 0 and dX > 0:
        reward += min(dX * 2.0, 1.0)

    # 4. Good conditions bonus
    if 6.8 <= pH <= 7.3:
        reward += 0.1           # pH in range
    if 30 < DO < 80:
        reward += 0.1           # DO in range
    if stress < 20:
        reward += 0.1           # Low stress

    # ==========================================================
    # NEGATIVE REWARDS (all capped)
    # ==========================================================

    # 5. Stress penalty
    if stress > 40:
        reward -= min((stress - 40) * 0.02, 1.0)

    # 6. Lactate penalty (metabolic waste)
    if lactate > 2.0:
        reward -= min((lactate - 2.0) * 0.3, 1.5)

    # 7. Substrate waste (overfeeding)
    if S > 8.0:
        reward -= min((S - 8.0) * 0.1, 0.5)

    # 8. Low oxygen penalty
    if DO < 20:
        reward -= min((20 - DO) * 0.05, 1.0)

    # 9. Efficiency: penalize high feed + high agitation
    if feed_rate > 0.8:
        reward -= min((feed_rate - 0.8) * 0.2, 0.3)
    if agitation > 300:
        reward -= min((agitation - 300) * 0.003, 0.3)

    return reward


def explain_reward_v3(X, previous_X, P, previous_P, S, DO,
                      stress, lactate, pH, process_phase,
                      feed_rate, agitation, terminal_death=False):
    """Generate human-readable reward breakdown."""
    components = []

    if terminal_death:
        return -50.0, ["TERMINAL: Culture dead (-50)"]

    total = 0.0

    if X > 0.5:
        total += 1.0
        components.append("Alive +1")
        if X > 5:  total += 0.5
        if X > 10: total += 0.5

    dP = P - previous_P
    if dP > 0:
        pm = [1.0, 3.0, 1.5][process_phase]
        v = min(dP * 20.0 * pm, 3.0)
        total += v
        components.append(f"Product +{v:.2f}")

    dX = X - previous_X
    if process_phase == 0 and dX > 0:
        v = min(dX * 2.0, 1.0)
        total += v
        components.append(f"Growth +{v:.2f}")

    if 6.8 <= pH <= 7.3: total += 0.1
    if 30 < DO < 80:     total += 0.1
    if stress < 20:      total += 0.1

    if stress > 40:
        v = -min((stress - 40) * 0.02, 1.0)
        total += v
        components.append(f"Stress {v:.2f}")

    if lactate > 2.0:
        v = -min((lactate - 2.0) * 0.3, 1.5)
        total += v
        components.append(f"Lactate {v:.2f}")

    if DO < 20:
        v = -min((20 - DO) * 0.05, 1.0)
        total += v
        components.append(f"Low DO {v:.2f}")

    return total, components


if __name__ == "__main__":
    print("Testing V3 reward...\n")

    r, c = explain_reward_v3(
        X=8.0, previous_X=7.9, P=2.0, previous_P=1.95,
        S=4.0, DO=50, stress=15, lactate=1.0, pH=7.0,
        process_phase=1, feed_rate=0.3, agitation=200
    )
    print(f"Healthy production: {r:.2f}  {c}")

    r, c = explain_reward_v3(
        X=0, previous_X=0.5, P=0, previous_P=0,
        S=0, DO=5, stress=90, lactate=6, pH=6.5,
        process_phase=2, feed_rate=0, agitation=100,
        terminal_death=True
    )
    print(f"Death: {r:.2f}  {c}")
