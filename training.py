"""
Training Loop for the AI Agent

This module handles the training process:
1. Run episodes in a loop
2. Track performance metrics
3. Log progress to console
4. Save training history for plotting

The training loop is the core of reinforcement learning -
it's where the agent repeatedly tries, fails, and learns.
"""

import time
from bioreactor_simulator import BioreactorSimulator
from ai_agent import QLearningAgent, run_agent_episode


def train_agent(num_episodes=200, log_interval=20, verbose=True):
    """
    Train the Q-learning agent on the bioreactor environment.
    
    Args:
        num_episodes: Number of training episodes
        log_interval: How often to print progress
        verbose: If True, print training progress
    
    Returns:
        tuple: (trained_agent, training_history)
    """
    # Initialize environment and agent
    env = BioreactorSimulator()
    agent = QLearningAgent(
        learning_rate=0.1,
        discount_factor=0.99,
        epsilon_start=1.0,
        epsilon_end=0.05,
        epsilon_decay=0.99  # Slower decay for more exploration
    )
    
    # Training history for plotting
    history = {
        'episode': [],
        'reward': [],
        'survival': [],
        'avg_production': [],
        'epsilon': []
    }
    
    # Track best performance
    best_reward = float('-inf')
    
    if verbose:
        print("=" * 60)
        print("TRAINING Q-LEARNING AGENT")
        print("=" * 60)
        print(f"Episodes: {num_episodes}")
        print(f"Max steps per episode: {env.MAX_STEPS}")
        print(f"Action space size: {len(agent.ACTIONS)}")
        print("=" * 60)
        print()
    
    start_time = time.time()
    
    for episode in range(1, num_episodes + 1):
        # Run one training episode
        stats = run_agent_episode(env, agent, training=True, verbose=False)
        
        # Record history
        history['episode'].append(episode)
        history['reward'].append(stats['total_reward'])
        history['survival'].append(stats['survival_time'])
        history['avg_production'].append(stats['avg_production'])
        history['epsilon'].append(agent.epsilon)
        
        # Track best
        if stats['total_reward'] > best_reward:
            best_reward = stats['total_reward']
        
        # Log progress
        if verbose and episode % log_interval == 0:
            # Calculate running average of last 20 episodes
            recent_rewards = history['reward'][-20:]
            avg_reward = sum(recent_rewards) / len(recent_rewards)
            recent_survival = history['survival'][-20:]
            avg_survival = sum(recent_survival) / len(recent_survival)
            
            elapsed = time.time() - start_time
            eps_per_sec = episode / elapsed
            
            print(f"Episode {episode:4d} | "
                  f"Reward: {stats['total_reward']:7.1f} | "
                  f"Avg(20): {avg_reward:7.1f} | "
                  f"Survival: {stats['survival_time']:4d} | "
                  f"Avg Surv: {avg_survival:6.0f} | "
                  f"eps: {agent.epsilon:.3f} | "
                  f"Q-size: {len(agent.q_table):5d}")
    
    elapsed = time.time() - start_time
    
    if verbose:
        print()
        print("=" * 60)
        print("TRAINING COMPLETE")
        print("=" * 60)
        print(f"Total time: {elapsed:.1f} seconds")
        print(f"Episodes per second: {num_episodes/elapsed:.2f}")
        print(f"Final epsilon: {agent.epsilon:.4f}")
        print(f"Q-table entries: {len(agent.q_table)}")
        print(f"Best reward: {best_reward:.1f}")
        print("=" * 60)
    
    return agent, history


def evaluate_agent(agent, num_episodes=10, verbose=True):
    """
    Evaluate a trained agent (no more learning, pure exploitation).
    
    Args:
        agent: Trained QLearningAgent
        num_episodes: Number of evaluation episodes
        verbose: If True, print results
    
    Returns:
        dict: Average performance metrics
    """
    env = BioreactorSimulator()
    
    all_rewards = []
    all_survival = []
    all_production = []
    
    if verbose:
        print(f"\nEvaluating agent over {num_episodes} episodes...")
    
    for ep in range(num_episodes):
        # Run episode without training (greedy actions only)
        stats = run_agent_episode(env, agent, training=False, verbose=False)
        
        all_rewards.append(stats['total_reward'])
        all_survival.append(stats['survival_time'])
        all_production.append(stats['avg_production'])
        
        if verbose:
            status = "DIED" if stats['terminal_death'] else "SURVIVED"
            print(f"  Episode {ep+1}: {status}, "
                  f"steps={stats['survival_time']}, "
                  f"reward={stats['total_reward']:.1f}")
    
    # Compute averages
    avg_stats = {
        'avg_reward': sum(all_rewards) / len(all_rewards),
        'avg_survival': sum(all_survival) / len(all_survival),
        'avg_production': sum(all_production) / len(all_production),
        'num_episodes': num_episodes,
        'rewards': all_rewards,
        'survivals': all_survival
    }
    
    if verbose:
        print(f"\n=== AGENT EVALUATION ({num_episodes} episodes) ===")
        print(f"Average Reward: {avg_stats['avg_reward']:.1f}")
        print(f"Average Survival: {avg_stats['avg_survival']:.0f} steps")
        print(f"Average Production: {avg_stats['avg_production']:.2f}")
    
    return avg_stats


# Test if run directly
if __name__ == "__main__":
    print("Running quick training test (50 episodes)...\n")
    
    agent, history = train_agent(num_episodes=50, log_interval=10, verbose=True)
    
    print("\nRunning evaluation...")
    eval_stats = evaluate_agent(agent, num_episodes=5, verbose=True)
