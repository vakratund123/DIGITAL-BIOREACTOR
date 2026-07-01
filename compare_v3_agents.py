"""
Final Agent Comparison Script
Compares:
1. Baseline mechanistic controller
2. Offline CQL agent (learned from 100 IndPenSim batches)
3. Random agent (reference point)

Generates comparison metrics and charts.
"""

import os
import torch
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from bioreactor_v3_simulator import BioreactorV3Simulator
from baseline_v3_controller import BaselineV3Controller
from offline_agent import OfflineCQLAgent
from ai_agent_v3 import DQNAgentV3

def run_simulation(env, controller, agent_type="baseline"):
    """Run one episode and return statistics + history."""
    state = env.reset()
    done = False
    total_reward = 0
    
    history = {
        'states': [state],
        'rewards': []
    }
    
    while not done:
        if agent_type == "baseline":
            action = controller.get_action(state)
        elif agent_type == "offline":
            action_idx = controller.select_action(state, evaluation=True)
            action = DQNAgentV3.ACTION_SPACE[action_idx]
        else: # Random
            action = DQNAgentV3.ACTION_SPACE[np.random.randint(0, 27)]
            
        next_state, reward, done, info = env.step(action)
        state = next_state
        total_reward += reward
        
        history['states'].append(state)
        history['rewards'].append(reward)
        
    return total_reward, info, history

def compare_agents(num_episodes=5):
    env = BioreactorV3Simulator()
    baseline_ctrl = BaselineV3Controller()
    
    offline_agent = OfflineCQLAgent()
    if os.path.exists('data/cql_agent_final.pth'):
        offline_agent.load('data/cql_agent_final.pth')
    else:
        print("Warning: Offline agent weights not found at data/cql_agent_final.pth")
        
    results = []
    
    agent_types = ["baseline", "offline", "random"]
    controllers = [baseline_ctrl, offline_agent, None]
    
    all_histories = {}
    
    for agent_name, ctrl in zip(agent_types, controllers):
        print(f"Evaluating {agent_name}...")
        agent_rewards = []
        agent_products = []
        
        for ep in range(num_episodes):
            reward, info, history = run_simulation(env, ctrl, agent_type=agent_name)
            agent_rewards.append(reward)
            agent_products.append(info['P'])
            
            if ep == 0:
                all_histories[agent_name] = history
                
        results.append({
            'Agent': agent_name,
            'Avg Reward': np.mean(agent_rewards),
            'Max Product': np.max(agent_products),
            'Avg Product': np.mean(agent_products)
        })
        
    df_results = pd.DataFrame(results)
    print("\nComparison Results:")
    print(df_results)
    
    # Save results
    df_results.to_csv('data/agent_comparison.csv', index=False)
    
    # Plotting comparison
    plot_histories(all_histories)
    
    return df_results

def plot_histories(histories):
    """Plot biomass and product for all agents on one chart."""
    plt.figure(figsize=(10, 6))
    
    colors = {'baseline': 'green', 'offline': 'blue', 'random': 'red'}
    
    for name, hist in histories.items():
        states = np.array(hist['states'])
        time_steps = np.arange(len(states)) * 0.5
        
        plt.plot(time_steps, states[:, 1], label=f'{name} - Biomass', color=colors[name], linestyle='--')
        plt.plot(time_steps, states[:, 3], label=f'{name} - Product', color=colors[name])
        
    plt.xlabel('Time (hours)')
    plt.ylabel('Concentration (g/L)')
    plt.title('Offline RL vs Baseline vs Random')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.savefig('data/final_comparison.png')
    print("Comparison plot saved to data/final_comparison.png")
    plt.show()

if __name__ == "__main__":
    compare_agents()
