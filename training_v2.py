"""
Training Loop V2 - DQN Training for Bioreactor Control

This module handles the complete training process:
- Episode loop with experience collection
- Batch training from replay buffer
- Progress logging and metrics tracking
- Learning curve generation
"""

import time
from bioreactor_v2_simulator import BioreactorV2Simulator
from ai_agent_v2 import DQNAgent, run_agent_v2_episode


def train_agent_v2(num_episodes=300, log_interval=25, device='cpu', verbose=True):
    """
    Train DQN agent on bioreactor environment.
    
    Args:
        num_episodes: Number of training episodes
        log_interval: How often to print progress
        device: 'cpu' or 'cuda'
        verbose: Print training progress
    
    Returns:
        tuple: (trained_agent, training_history)
    """
    # Initialize
    env = BioreactorV2Simulator()
    agent = DQNAgent(
        state_size=env.state_size,
        action_size=env.action_size,
        learning_rate=5e-4,
        gamma=0.99,
        epsilon_start=1.0,
        epsilon_end=0.05,
        epsilon_decay=0.995,
        buffer_size=100000,
        batch_size=64,
        target_update_freq=200,
        device=device
    )
    
    # History tracking
    history = {
        'episode': [],
        'reward': [],
        'product': [],
        'VCD': [],
        'feed': [],
        'energy': [],
        'epsilon': [],
        'loss': [],
    }
    
    best_reward = float('-inf')
    best_product = 0
    
    if verbose:
        print("=" * 70)
        print("TRAINING DQN AGENT V2")
        print("=" * 70)
        print(f"Episodes: {num_episodes}")
        print(f"Max steps per episode: {env.MAX_STEPS}")
        print(f"Action space: {env.action_size} discrete actions")
        print(f"Device: {device}")
        print("=" * 70)
        print()
    
    start_time = time.time()
    
    for episode in range(1, num_episodes + 1):
        # Run episode
        stats = run_agent_v2_episode(
            env, agent, training=True, train_every=4, verbose=False
        )
        
        # Record history
        history['episode'].append(episode)
        history['reward'].append(stats['total_reward'])
        history['product'].append(stats['final_product'])
        history['VCD'].append(stats['final_VCD'])
        history['feed'].append(stats['cumulative_feed'])
        history['energy'].append(stats['cumulative_energy'])
        history['epsilon'].append(agent.epsilon)
        history['loss'].append(stats['avg_loss'])
        
        # Track best
        if stats['total_reward'] > best_reward:
            best_reward = stats['total_reward']
        if stats['final_product'] > best_product:
            best_product = stats['final_product']
        
        # Log progress
        if verbose and episode % log_interval == 0:
            recent_rewards = history['reward'][-log_interval:]
            avg_reward = sum(recent_rewards) / len(recent_rewards)
            recent_products = history['product'][-log_interval:]
            avg_product = sum(recent_products) / len(recent_products)
            
            elapsed = time.time() - start_time
            eps_per_min = episode / (elapsed / 60) if elapsed > 0 else 0
            
            print(f"Ep {episode:4d} | "
                  f"Reward: {stats['total_reward']:8.1f} | "
                  f"Avg: {avg_reward:8.1f} | "
                  f"Product: {stats['final_product']:5.2f} | "
                  f"Avg Prod: {avg_product:5.2f} | "
                  f"eps: {agent.epsilon:.3f} | "
                  f"Loss: {stats['avg_loss']:.4f}")
    
    elapsed = time.time() - start_time
    
    if verbose:
        print()
        print("=" * 70)
        print("TRAINING COMPLETE")
        print("=" * 70)
        print(f"Total time: {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)")
        print(f"Episodes per minute: {num_episodes/(elapsed/60):.1f}")
        print(f"Final epsilon: {agent.epsilon:.4f}")
        print(f"Best reward: {best_reward:.1f}")
        print(f"Best product: {best_product:.2f} g/L")
        print(f"Buffer size: {len(agent.memory)}")
        print("=" * 70)
    
    return agent, history


def evaluate_agent_v2(agent, num_episodes=10, verbose=True):
    """
    Evaluate trained agent (no exploration, no learning).
    
    Args:
        agent: Trained DQNAgent
        num_episodes: Number of evaluation episodes
        verbose: Print results
    
    Returns:
        dict: Average performance metrics
    """
    env = BioreactorV2Simulator()
    
    all_rewards = []
    all_products = []
    all_VCDs = []
    all_feeds = []
    all_energy = []
    
    if verbose:
        print(f"\nEvaluating agent over {num_episodes} episodes...")
    
    for ep in range(num_episodes):
        stats = run_agent_v2_episode(env, agent, training=False, verbose=False)
        
        all_rewards.append(stats['total_reward'])
        all_products.append(stats['final_product'])
        all_VCDs.append(stats['final_VCD'])
        all_feeds.append(stats['cumulative_feed'])
        all_energy.append(stats['cumulative_energy'])
        
        if verbose:
            status = "DIED" if stats['terminal_death'] else "SURVIVED"
            print(f"  Episode {ep+1}: {status}, "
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
        print(f"\n=== AGENT V2 EVALUATION ({num_episodes} episodes) ===")
        print(f"Average Reward: {avg_stats['avg_reward']:.1f}")
        print(f"Average Product: {avg_stats['avg_product']:.2f} g/L")
        print(f"Average Feed Used: {avg_stats['avg_feed']:.1f}")
        print(f"Average Energy: {avg_stats['avg_energy']:.1f}")
    
    return avg_stats


# Test
if __name__ == "__main__":
    print("Running quick V2 training test (50 episodes)...\n")
    
    agent, history = train_agent_v2(num_episodes=50, log_interval=10, 
                                     device='cpu', verbose=True)
    
    print("\nRunning evaluation...")
    eval_stats = evaluate_agent_v2(agent, num_episodes=3, verbose=True)
