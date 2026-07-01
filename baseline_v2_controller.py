"""
Baseline V2 Controller - Industry-Style Rule-Based Control

This controller mimics a typical bioprocess control system:
- PID-like control for pH, DO, temperature
- Phase-aware feeding strategy
- Conservative stress management

This represents the "standard practice" that AI should beat.
"""

from bioreactor_v2_simulator import BioreactorV2Simulator


class BaselineV2Controller:
    """
    Industry-style rule-based controller for stirred-tank bioreactor.
    
    Uses threshold-based rules similar to what a bioprocess engineer
    might implement in a DCS (Distributed Control System).
    """
    
    def __init__(self):
        self.name = "Baseline V2 (Rule-Based)"
    
    def get_action(self, state):
        """
        Decide control actions based on current state.
        
        Args:
            state: Normalized state vector (12 values)
        
        Returns:
            tuple: 6 control deltas
        """
        # Denormalize state for easier reasoning
        VCD = state[0] * 20.0
        growth_rate = state[1] * 0.1
        death_rate = state[2] * 0.05
        product = state[3] * 10.0
        temperature = state[4] * 5.0 + 35.0
        pH = state[5] * 1.0 + 6.5
        DO = state[6] * 100.0
        CO2 = state[7] * 20.0
        glucose = state[8] * 10.0
        lactate = state[9] * 5.0
        stress = state[10] * 100.0
        phase = int(state[11] * 2.0)
        
        # Initialize action deltas
        d_airflow = 0
        d_O2 = 0
        d_RPM = 0
        d_feed = 0
        d_pH = 0
        d_temp = 0
        
        # === DO CONTROL ===
        # Target: 50% DO
        if DO < 40:
            d_airflow = 1   # Increase air
            d_O2 = 1        # Increase O2 enrichment
        elif DO > 70:
            d_airflow = -1  # Decrease air
            d_O2 = -1
        
        # === pH CONTROL ===
        # Target: 7.0
        if pH < 6.9:
            d_pH = 0.05     # Add base
        elif pH > 7.2:
            d_pH = -0.05    # Add acid
        
        # === TEMPERATURE CONTROL ===
        # Target: 37C
        if temperature < 36.5:
            d_temp = 0.2
        elif temperature > 37.5:
            d_temp = -0.2
        
        # === GLUCOSE FEEDING ===
        # Phase-aware strategy
        if phase == 0:  # Growth phase - feed to support growth
            if glucose < 3.0:
                d_feed = 0.1
            elif glucose > 6.0:
                d_feed = -0.1
        elif phase == 1:  # Production phase - moderate feeding
            if glucose < 2.0:
                d_feed = 0.1
            elif glucose > 4.0:
                d_feed = -0.1
        else:  # Decline phase - minimal feeding
            if glucose > 3.0:
                d_feed = -0.1
        
        # === STRESS MANAGEMENT ===
        # If stress is high, reduce agitation
        if stress > 50:
            d_RPM = -5
        elif stress < 20 and DO < 50:
            # Can increase agitation if stress is low and DO is low
            d_RPM = 5
        
        # === LACTATE MANAGEMENT ===
        # If lactate is high, reduce feeding
        if lactate > 3.0:
            d_feed = min(d_feed, 0)  # Don't increase feed
        
        return (d_airflow, d_O2, d_RPM, d_feed, d_pH, d_temp)


def run_baseline_v2_episode(env, controller, verbose=False):
    """Run one episode with baseline controller."""
    state = env.reset()
    total_reward = 0.0
    
    done = False
    while not done:
        action = controller.get_action(state)
        next_state, reward, done, info = env.step(action)
        total_reward += reward
        
        if verbose and info['step'] % 500 == 0:
            print(f"  Day {info['day']:.1f}: VCD={info['VCD']:.2f}, "
                  f"product={info['product']:.2f}, stress={info['stress']:.1f}")
        
        state = next_state
    
    return {
        'total_reward': total_reward,
        'final_product': info['product'],
        'final_VCD': info['VCD'],
        'survival_steps': info['step'],
        'terminal_death': info['terminal_death'],
        'cumulative_feed': info['cumulative_feed'],
        'cumulative_energy': info['cumulative_energy'],
    }


def evaluate_baseline_v2(num_episodes=10, verbose=True):
    """Evaluate baseline controller over multiple episodes."""
    env = BioreactorV2Simulator()
    controller = BaselineV2Controller()
    
    all_rewards = []
    all_products = []
    all_VCDs = []
    all_feeds = []
    all_energy = []
    
    for ep in range(num_episodes):
        stats = run_baseline_v2_episode(env, controller, verbose=False)
        all_rewards.append(stats['total_reward'])
        all_products.append(stats['final_product'])
        all_VCDs.append(stats['final_VCD'])
        all_feeds.append(stats['cumulative_feed'])
        all_energy.append(stats['cumulative_energy'])
        
        if verbose:
            status = "DIED" if stats['terminal_death'] else "SURVIVED"
            print(f"Episode {ep+1}: {status}, "
                  f"product={stats['final_product']:.2f}, "
                  f"reward={stats['total_reward']:.1f}")
    
    avg_stats = {
        'avg_reward': sum(all_rewards) / len(all_rewards),
        'avg_product': sum(all_products) / len(all_products),
        'avg_VCD': sum(all_VCDs) / len(all_VCDs),
        'avg_feed': sum(all_feeds) / len(all_feeds),
        'avg_energy': sum(all_energy) / len(all_energy),
        'num_episodes': num_episodes,
    }
    
    if verbose:
        print(f"\n=== BASELINE V2 SUMMARY ({num_episodes} episodes) ===")
        print(f"Average Reward: {avg_stats['avg_reward']:.1f}")
        print(f"Average Product: {avg_stats['avg_product']:.2f} g/L")
        print(f"Average Feed Used: {avg_stats['avg_feed']:.1f}")
        print(f"Average Energy: {avg_stats['avg_energy']:.1f}")
    
    return avg_stats


if __name__ == "__main__":
    print("Evaluating Baseline V2 Controller...\n")
    evaluate_baseline_v2(num_episodes=5, verbose=True)
