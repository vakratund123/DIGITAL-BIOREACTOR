"""
Baseline Controller - A Simple Rule-Based Agent

This controller uses hand-coded rules to control the bioreactor.
It's not smart, but it's predictable and should keep cells alive.

The AI agent needs to beat this baseline to prove it learned something.

Rules:
- If oxygen too low, add oxygen
- If oxygen too high, reduce oxygen
- If food too low, add food
- If food too high, reduce food
- If stressed, reduce mixing
"""

from bioreactor_simulator import BioreactorSimulator


class BaselineController:
    """
    A simple rule-based controller for the bioreactor.
    
    This controller reacts to threshold violations with fixed responses.
    It's not optimal, but it's a reasonable baseline for comparison.
    """
    
    def __init__(self):
        """Initialize the baseline controller."""
        self.name = "Baseline (Rule-Based)"
    
    def get_action(self, state):
        """
        Decide what action to take based on current state.
        
        Args:
            state: numpy array [cell_health, cell_count, production_rate,
                               oxygen_level, food_level, mixing_speed, stress_level]
        
        Returns:
            tuple: (delta_oxygen, delta_food, delta_mixing)
        """
        # Unpack state - we only care about some variables
        cell_health = state[0]
        cell_count = state[1]
        production_rate = state[2]
        oxygen_level = state[3]
        food_level = state[4]
        mixing_speed = state[5]
        stress_level = state[6]
        
        # Start with no changes
        delta_oxygen = 0.0
        delta_food = 0.0
        delta_mixing = 0.0
        
        # === OXYGEN CONTROL ===
        # Keep oxygen in the "good" range (40-80)
        if oxygen_level < 40:
            delta_oxygen = +5.0  # Add oxygen
        elif oxygen_level > 80:
            delta_oxygen = -5.0  # Reduce oxygen
        
        # === FOOD CONTROL ===
        # Keep food in the "good" range (30-70)
        if food_level < 30:
            delta_food = +5.0  # Add food
        elif food_level > 70:
            delta_food = -5.0  # Reduce food
        
        # === MIXING CONTROL ===
        # If stressed, slow down mixing
        # (High mixing causes stress per the environment rules)
        if stress_level > 60:
            delta_mixing = -5.0  # Slow down
        elif stress_level < 20 and mixing_speed < 50:
            # If very calm, can speed up mixing a bit for better oxygen distribution
            delta_mixing = +2.0
        
        return (delta_oxygen, delta_food, delta_mixing)


def run_baseline_episode(env, controller, verbose=False):
    """
    Run one episode with the baseline controller.
    
    Args:
        env: BioreactorSimulator instance
        controller: BaselineController instance
        verbose: If True, print step-by-step info
    
    Returns:
        dict: Episode statistics
    """
    state = env.reset()
    total_reward = 0.0
    total_production = 0.0
    steps = 0
    
    done = False
    while not done:
        # Get action from controller
        action = controller.get_action(state)
        
        # Take step in environment
        next_state, reward, done, info = env.step(action)
        
        # Accumulate stats
        total_reward += reward
        total_production += info['production_rate']
        steps += 1
        
        # Verbose logging
        if verbose and steps % 100 == 0:
            print(f"  Step {steps}: health={info['cell_health']:.1f}, "
                  f"production={info['production_rate']:.2f}, "
                  f"stress={info['stress_level']:.1f}, "
                  f"reward={reward:.1f}")
        
        state = next_state
    
    # Calculate final stats
    avg_production = total_production / steps if steps > 0 else 0
    
    return {
        'total_reward': total_reward,
        'survival_time': steps,
        'avg_production': avg_production,
        'final_health': info['cell_health'],
        'terminal_death': info['terminal_death']
    }


def evaluate_baseline(num_episodes=10, verbose=True):
    """
    Evaluate the baseline controller over multiple episodes.
    
    Args:
        num_episodes: Number of episodes to run
        verbose: If True, print results
    
    Returns:
        dict: Average performance metrics
    """
    env = BioreactorSimulator()
    controller = BaselineController()
    
    all_rewards = []
    all_survival = []
    all_production = []
    
    for ep in range(num_episodes):
        stats = run_baseline_episode(env, controller, verbose=False)
        all_rewards.append(stats['total_reward'])
        all_survival.append(stats['survival_time'])
        all_production.append(stats['avg_production'])
        
        if verbose:
            status = "DIED" if stats['terminal_death'] else "SURVIVED"
            print(f"Episode {ep+1}: {status}, "
                  f"steps={stats['survival_time']}, "
                  f"reward={stats['total_reward']:.1f}, "
                  f"avg_prod={stats['avg_production']:.2f}")
    
    # Compute averages
    avg_stats = {
        'avg_reward': sum(all_rewards) / len(all_rewards),
        'avg_survival': sum(all_survival) / len(all_survival),
        'avg_production': sum(all_production) / len(all_production),
        'num_episodes': num_episodes
    }
    
    if verbose:
        print(f"\n=== BASELINE SUMMARY ({num_episodes} episodes) ===")
        print(f"Average Reward: {avg_stats['avg_reward']:.1f}")
        print(f"Average Survival: {avg_stats['avg_survival']:.0f} steps")
        print(f"Average Production: {avg_stats['avg_production']:.2f}")
    
    return avg_stats


# Test if run directly
if __name__ == "__main__":
    print("Evaluating Baseline Controller...\n")
    evaluate_baseline(num_episodes=5, verbose=True)
