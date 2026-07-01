"""
Visualization Utilities - Plots for training and comparison
"""

import matplotlib.pyplot as plt
import numpy as np


def plot_training_curve(history, save_path='training_curve.png', show=True):
    """Plot the learning curve showing rewards over episodes."""
    episodes = history['episode']
    rewards = history['reward']
    
    window = 20
    moving_avg = []
    for i in range(len(rewards)):
        start = max(0, i - window + 1)
        moving_avg.append(np.mean(rewards[start:i+1]))
    
    fig, axes = plt.subplots(2, 1, figsize=(10, 8))
    
    ax1 = axes[0]
    ax1.plot(episodes, rewards, alpha=0.3, color='blue', label='Per Episode')
    ax1.plot(episodes, moving_avg, color='blue', linewidth=2, label=f'Moving Avg ({window})')
    ax1.set_xlabel('Episode')
    ax1.set_ylabel('Total Reward')
    ax1.set_title('AI Agent Learning Curve')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    if 'survival' in history:
        ax2 = axes[1]
        survivals = history['survival']
        surv_avg = [np.mean(survivals[max(0,i-window+1):i+1]) for i in range(len(survivals))]
        ax2.plot(episodes, survivals, alpha=0.3, color='green', label='Per Episode')
        ax2.plot(episodes, surv_avg, color='green', linewidth=2, label=f'Moving Avg ({window})')
        ax2.axhline(y=1440, color='red', linestyle='--', label='Max (24h)', alpha=0.7)
        ax2.set_xlabel('Episode')
        ax2.set_ylabel('Survival (steps)')
        ax2.set_title('Agent Survival Over Training')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Training curve saved to {save_path}")
    if show:
        plt.show()
    else:
        plt.close()


def plot_comparison(baseline_stats, agent_stats, save_path='comparison.png', show=True):
    """Create bar chart comparing baseline vs AI agent."""
    fig, axes = plt.subplots(1, 3, figsize=(12, 5))
    colors = ['#3498db', '#2ecc71']
    labels = ['Baseline', 'AI Agent']
    
    # Reward
    rewards = [baseline_stats['avg_reward'], agent_stats['avg_reward']]
    axes[0].bar(labels, rewards, color=colors, edgecolor='black')
    axes[0].set_ylabel('Average Reward')
    axes[0].set_title('Total Reward')
    for i, v in enumerate(rewards):
        axes[0].text(i, v, f'{v:.0f}', ha='center', va='bottom', fontweight='bold')
    
    # Survival
    survivals = [baseline_stats['avg_survival'], agent_stats['avg_survival']]
    axes[1].bar(labels, survivals, color=colors, edgecolor='black')
    axes[1].set_ylabel('Survival (steps)')
    axes[1].set_title('Survival Time')
    axes[1].axhline(y=1440, color='red', linestyle='--', alpha=0.7)
    for i, v in enumerate(survivals):
        axes[1].text(i, v, f'{v:.0f}', ha='center', va='bottom', fontweight='bold')
    
    # Production
    prods = [baseline_stats['avg_production'], agent_stats['avg_production']]
    axes[2].bar(labels, prods, color=colors, edgecolor='black')
    axes[2].set_ylabel('Avg Production')
    axes[2].set_title('Production')
    for i, v in enumerate(prods):
        axes[2].text(i, v, f'{v:.2f}', ha='center', va='bottom', fontweight='bold')
    
    fig.suptitle('Baseline vs AI Agent Comparison', fontsize=14, fontweight='bold')
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Comparison saved to {save_path}")
    if show:
        plt.show()
    else:
        plt.close()
