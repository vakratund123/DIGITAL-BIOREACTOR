"""
Baseline V3 Controller - PID-style Controller for Mechanistic Bioreactor

Industry-standard control logic:
- Maintain DO near 50% via airflow/agitation
- Maintain pH near 7.0 via base addition
- Phase-aware glucose feeding
- Conservative stress management
"""

from bioreactor_v3_simulator import BioreactorV3Simulator


class BaselineV3Controller:
    """Rule-based controller for V3 mechanistic bioreactor."""

    def __init__(self):
        self.name = "Baseline V3 (PID-style)"

    def get_action(self, state):
        """
        Control actions based on normalized state.

        Returns: (d_feed, d_agit, d_air, d_temp, d_base)
        """
        # Denormalize
        X     = state[0] * 20.0
        S     = state[1] * 10.0
        P     = state[2] * 10.0
        DO    = state[3] * 100.0
        pH    = state[4] * 1.5 + 6.5
        temp  = state[5] * 4.0 + 35.0
        lact  = state[6] * 5.0
        stress = state[7] * 100.0
        feed  = state[8] * 1.5
        phase = int(round(state[9] * 2.0))

        d_feed = 0.0
        d_agit = 0.0
        d_air  = 0.0
        d_temp = 0.0
        d_base = 0.0

        # --- DO control: target 50% ---
        if DO < 40:
            d_air = 0.05
            if DO < 25:
                d_agit = 5
        elif DO > 70:
            d_air = -0.05

        # --- pH control: target 7.0 ---
        if pH < 6.9:
            d_base = 0.03
        elif pH > 7.2:
            d_base = -0.03

        # --- Temperature: target 37C ---
        if temp < 36.5:
            d_temp = 0.1
        elif temp > 37.5:
            d_temp = -0.1

        # --- Glucose feeding (phase-aware) ---
        if phase == 0:  # Growth: maintain substrate
            if S < 2.5:
                d_feed = 0.05
            elif S > 5.0:
                d_feed = -0.05
        elif phase == 1:  # Production: moderate feed
            if S < 1.5:
                d_feed = 0.05
            elif S > 4.0:
                d_feed = -0.05
        else:  # Decline: minimal feed
            if S > 2.0:
                d_feed = -0.05

        # --- Stress management ---
        if stress > 50:
            d_agit = min(d_agit, -5)  # Reduce agitation

        # --- Lactate management ---
        if lact > 3.0:
            d_feed = min(d_feed, 0)  # Don't increase feed

        return (d_feed, d_agit, d_air, d_temp, d_base)


def run_baseline_v3_episode(env, controller, verbose=False):
    """Run one episode with baseline controller."""
    state = env.reset()
    total_reward = 0.0

    done = False
    while not done:
        action = controller.get_action(state)
        state, reward, done, info = env.step(action)
        total_reward += reward

        if verbose and info['step'] % 500 == 0:
            print(f"  Day {info['day']:.1f}: X={info['X']:.2f}, "
                  f"P={info['P']:.3f}, S={info['S']:.2f}, "
                  f"DO={info['DO']:.1f}")

    return {
        'total_reward': total_reward,
        'final_product': info['P'],
        'final_X': info['X'],
        'survival_steps': info['step'],
        'terminal_death': info['terminal_death'],
        'cumulative_feed': info['cumulative_feed'],
        'cumulative_energy': info['cumulative_energy'],
    }


def evaluate_baseline_v3(num_episodes=10, verbose=True):
    """Evaluate baseline across multiple episodes."""
    env = BioreactorV3Simulator()
    ctrl = BaselineV3Controller()

    rewards, products, feeds, energies = [], [], [], []

    for ep in range(num_episodes):
        stats = run_baseline_v3_episode(env, ctrl)
        rewards.append(stats['total_reward'])
        products.append(stats['final_product'])
        feeds.append(stats['cumulative_feed'])
        energies.append(stats['cumulative_energy'])

        if verbose:
            tag = "DIED" if stats['terminal_death'] else "SURVIVED"
            print(f"Episode {ep+1}: {tag}, "
                  f"product={stats['final_product']:.3f}, "
                  f"reward={stats['total_reward']:.1f}")

    avg = {
        'avg_reward':  sum(rewards)  / len(rewards),
        'avg_product': sum(products) / len(products),
        'avg_feed':    sum(feeds)    / len(feeds),
        'avg_energy':  sum(energies) / len(energies),
    }

    if verbose:
        print(f"\n=== BASELINE V3 ({num_episodes} eps) ===")
        print(f"Avg Reward:  {avg['avg_reward']:.1f}")
        print(f"Avg Product: {avg['avg_product']:.3f} g/L")
        print(f"Avg Feed:    {avg['avg_feed']:.1f}")
        print(f"Avg Energy:  {avg['avg_energy']:.1f}")

    return avg


if __name__ == "__main__":
    print("Evaluating Baseline V3...\n")
    evaluate_baseline_v3(num_episodes=5, verbose=True)
