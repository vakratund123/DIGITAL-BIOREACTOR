"""
Training Loop V3 - DQN Training for Mechanistic Bioreactor
"""

import time
from bioreactor_v3_simulator import BioreactorV3Simulator
from ai_agent_v3 import DQNAgentV3, run_agent_v3_episode
from safety_shield import SafetyShield
from audit_logger import AuditLogger


def train_agent_v3(num_episodes=500, log_interval=25, device='cpu', verbose=True):
    """Train Double DQN agent on V3 environment."""

    env = BioreactorV3Simulator()
    shield = SafetyShield()
    logger = AuditLogger() # Training log
    
    agent = DQNAgentV3(
        state_size=env.state_size,
        action_size=env.action_size,
        lr=3e-4, gamma=0.99,
        eps_start=1.0, eps_end=0.05, eps_decay=0.997,
        buffer_size=100000, batch_size=128,
        target_update=500, device=device,
    )

    history = {
        'episode': [], 'reward': [], 'product': [],
        'X': [], 'feed': [], 'energy': [],
        'epsilon': [], 'loss': [],
    }

    best_reward = float('-inf')
    best_product = 0.0

    if verbose:
        print("=" * 70)
        print("TRAINING DOUBLE DQN V3 (Mechanistic Kinetics)")
        print("=" * 70)
        print(f"Episodes: {num_episodes} | Steps/ep: {env.MAX_STEPS} "
              f"| Actions: {env.action_size} | Device: {device}")
        print("=" * 70)
        print()

    t0 = time.time()

    for ep in range(1, num_episodes + 1):
        # Shield is active during training for Redlines only
        stats = run_agent_v3_episode(env, agent, training=True, train_every=4, 
                                     shield=shield, logger=logger)

        history['episode'].append(ep)
        history['reward'].append(stats['total_reward'])
        history['product'].append(stats['final_product'])
        history['X'].append(stats['final_X'])
        history['feed'].append(stats['cumulative_feed'])
        history['energy'].append(stats['cumulative_energy'])
        history['epsilon'].append(agent.epsilon)
        history['loss'].append(stats['avg_loss'])

        if stats['total_reward'] > best_reward:
            best_reward = stats['total_reward']
        if stats['final_product'] > best_product:
            best_product = stats['final_product']

        if verbose and ep % log_interval == 0:
            recent_r = history['reward'][-log_interval:]
            recent_p = history['product'][-log_interval:]
            avg_r = sum(recent_r) / len(recent_r)
            avg_p = sum(recent_p) / len(recent_p)
            elapsed = time.time() - t0

            print(f"Ep {ep:4d} | "
                  f"R: {stats['total_reward']:8.1f} | "
                  f"Avg R: {avg_r:8.1f} | "
                  f"Prod: {stats['final_product']:6.3f} | "
                  f"Avg P: {avg_p:6.3f} | "
                  f"eps: {agent.epsilon:.3f} | "
                  f"Loss: {stats['avg_loss']:.4f}")

    elapsed = time.time() - t0
    if verbose:
        print()
        print("=" * 70)
        print("TRAINING COMPLETE")
        print(f"Time: {elapsed:.0f}s ({elapsed/60:.1f}min) | "
              f"Best R: {best_reward:.1f} | Best P: {best_product:.3f} g/L")
        print("=" * 70)

    return agent, history


def evaluate_agent_v3(agent, num_episodes=10, verbose=True):
    """Evaluate trained agent (greedy, no learning)."""
    env = BioreactorV3Simulator()
    shield = SafetyShield()
    logger = AuditLogger() # Eval log
    
    rewards, products, feeds, energies = [], [], [], []

    if verbose:
        print(f"\nEvaluating V3 agent ({num_episodes} episodes)...")

    for ep in range(num_episodes):
        stats = run_agent_v3_episode(env, agent, training=False, 
                                     shield=shield, logger=logger)
        rewards.append(stats['total_reward'])
        products.append(stats['final_product'])
        feeds.append(stats['cumulative_feed'])
        energies.append(stats['cumulative_energy'])

        if verbose:
            tag = "DIED" if stats['terminal_death'] else "SURVIVED"
            print(f"  Ep {ep+1}: {tag}, P={stats['final_product']:.3f}, "
                  f"R={stats['total_reward']:.1f}")

    avg = {
        'avg_reward':  sum(rewards)  / len(rewards),
        'avg_product': sum(products) / len(products),
        'avg_feed':    sum(feeds)    / len(feeds),
        'avg_energy':  sum(energies) / len(energies),
    }

    if verbose:
        print(f"\n=== AGENT V3 EVAL ({num_episodes} eps) ===")
        print(f"Avg Reward:  {avg['avg_reward']:.1f}")
        print(f"Avg Product: {avg['avg_product']:.3f} g/L")

    return avg


if __name__ == "__main__":
    agent, hist = train_agent_v3(num_episodes=50, log_interval=10, verbose=True)
    evaluate_agent_v3(agent, num_episodes=3)
