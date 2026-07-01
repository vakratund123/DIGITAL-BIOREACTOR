"""
Main Offline Training & Evaluation Script
Orchestrates:
1. Training the CQL agent on the offline buffer
2. Evaluating the trained agent in the V3 mechanistic simulator
3. Comparing performance against a random/baseline policy
"""

import os
import torch
import numpy as np
import matplotlib.pyplot as plt
from offline_agent import OfflineCQLAgent, train_offline
from bioreactor_v3_simulator import BioreactorV3Simulator
from ai_agent_v3 import DQNAgentV3

def evaluate_agent(agent, episodes=1):
    """Run a full simulation using the trained offline agent."""
    env = BioreactorV3Simulator()
    
    all_results = []
    
    for ep in range(episodes):
        state = env.reset()
        done = False
        total_reward = 0
        
        history = {
            'states': [state],
            'rewards': [],
            'actions': []
        }
        
        while not done:
            # Select action index
            action_idx = agent.select_action(state, evaluation=True)
            action = DQNAgentV3.ACTION_SPACE[action_idx]
            
            # Step environment
            next_state, reward, done, info = env.step(action)
            
            state = next_state
            total_reward += reward
            
            history['states'].append(state)
            history['rewards'].append(reward)
            history['actions'].append(action_idx)
            
        print(f"Evaluation Episode {ep+1}: Total Reward = {total_reward:.2f}")
        all_results.append(history)
        
    return all_results

def plot_evaluation(history, title="Offline Agent Performance"):
    """Plot the results of the evaluation run."""
    states = np.array(history['states'])
    rewards = history['rewards']
    
    time_steps = np.arange(len(states)) * 0.5 # 30 min steps in V3
    
    fig, axes = plt.subplots(3, 1, figsize=(10, 12), sharex=True)
    
    # Plot 1: Biomass & Product
    # State mapping: [Time, X, S, P, DO, pH, T, L, F, N]
    axes[0].plot(time_steps, states[:, 1], label='Biomass (X)', color='green')
    axes[0].plot(time_steps, states[:, 3], label='Product (P)', color='blue')
    axes[0].set_ylabel('Concentration (g/L)')
    axes[0].legend()
    axes[0].set_title(title)
    
    # Plot 2: Glucose
    axes[1].plot(time_steps, states[:, 2], label='Glucose (S)', color='orange')
    axes[1].set_ylabel('Glucose (g/L)')
    axes[1].legend()
    
    # Plot 3: Cumulative Reward
    axes[2].plot(time_steps[1:], np.cumsum(rewards), label='Cum. Reward', color='purple')
    axes[2].set_xlabel('Time (hours)')
    axes[2].set_ylabel('Cumulative Reward')
    axes[2].legend()
    
    plt.tight_layout()
    plt.savefig('data/offline_evaluation.png')
    print("Evaluation plot saved to data/offline_evaluation.png")
    plt.show()

def main():
    # 1. Train Offline (if model doesn't exist)
    model_path = 'data/cql_agent_final.pth'
    if not os.path.exists(model_path):
        print("Starting offline training...")
        agent = train_offline(epochs=30) # 30 epochs for quick demo
    else:
        print(f"Loading existing model from {model_path}")
        agent = OfflineCQLAgent()
        agent.load(model_path)
    
    # 2. Evaluate in Simulator
    print("\nRunning evaluation in V3 Simulator...")
    histories = evaluate_agent(agent)
    
    # 3. Plot Results
    if histories:
        plot_evaluation(histories[0])

if __name__ == "__main__":
    main()
