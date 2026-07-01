"""
Visualization V2 - Enhanced Plotting for Bioreactor Training

Creates plots for:
1. Training learning curves (reward, product, loss)
2. Baseline vs AI comparison
3. Process trajectory visualization
"""

import matplotlib.pyplot as plt
import numpy as np


def plot_training_curve_v2(history, save_path='training_curve_v2.png', show=True):
    """
    Plot learning curves for V2 training.
    
    Shows: reward, product, epsilon, loss over episodes.
    """
    episodes = history['episode']
    
    # Calculate moving averages
    window = 25
    def moving_avg(data):
        if len(data) < window:
            return data
        return [np.mean(data[max(0, i-window+1):i+1]) for i in range(len(data))]
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # Reward
    ax1 = axes[0, 0]
    ax1.plot(episodes, history['reward'], alpha=0.3, color='blue')
    ax1.plot(episodes, moving_avg(history['reward']), color='blue', linewidth=2)
    ax1.set_xlabel('Episode')
    ax1.set_ylabel('Total Reward')
    ax1.set_title('Learning Curve - Reward')
    ax1.grid(True, alpha=0.3)
    
    # Product
    ax2 = axes[0, 1]
    ax2.plot(episodes, history['product'], alpha=0.3, color='green')
    ax2.plot(episodes, moving_avg(history['product']), color='green', linewidth=2)
    ax2.set_xlabel('Episode')
    ax2.set_ylabel('Final Product (g/L)')
    ax2.set_title('Product Formation Over Training')
    ax2.grid(True, alpha=0.3)
    
    # Epsilon
    ax3 = axes[1, 0]
    ax3.plot(episodes, history['epsilon'], color='orange', linewidth=2)
    ax3.set_xlabel('Episode')
    ax3.set_ylabel('Epsilon')
    ax3.set_title('Exploration Rate Decay')
    ax3.grid(True, alpha=0.3)
    
    # Loss
    ax4 = axes[1, 1]
    ax4.plot(episodes, history['loss'], alpha=0.3, color='red')
    ax4.plot(episodes, moving_avg(history['loss']), color='red', linewidth=2)
    ax4.set_xlabel('Episode')
    ax4.set_ylabel('Training Loss')
    ax4.set_title('DQN Training Loss')
    ax4.grid(True, alpha=0.3)
    
    fig.suptitle('DQN Agent V2 Training Progress', fontsize=14, fontweight='bold')
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Training curve saved to {save_path}")
    
    if show:
        plt.show()
    else:
        plt.close()


def plot_comparison_v2(baseline_stats, agent_stats, save_path='comparison_v2.png', show=True):
    """
    Create comparison chart for V2 baseline vs AI.
    
    Compares: Product, Reward, Feed Cost, Energy Cost
    """
    fig, axes = plt.subplots(1, 4, figsize=(16, 5))
    
    colors = ['#3498db', '#2ecc71']  # Blue=baseline, Green=AI
    labels = ['Baseline', 'DQN Agent']
    
    # Product (higher is better)
    ax1 = axes[0]
    products = [baseline_stats['avg_product'], agent_stats['avg_product']]
    bars = ax1.bar(labels, products, color=colors, edgecolor='black')
    ax1.set_ylabel('Product (g/L)')
    ax1.set_title('Product Formation')
    for bar, val in zip(bars, products):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                f'{val:.2f}', ha='center', va='bottom', fontweight='bold')
    
    # Reward (higher is better)
    ax2 = axes[1]
    rewards = [baseline_stats['avg_reward'], agent_stats['avg_reward']]
    bars = ax2.bar(labels, rewards, color=colors, edgecolor='black')
    ax2.set_ylabel('Total Reward')
    ax2.set_title('Total Reward')
    for bar, val in zip(bars, rewards):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                f'{val:.0f}', ha='center', va='bottom', fontweight='bold')
    
    # Feed used (lower is better)
    ax3 = axes[2]
    feeds = [baseline_stats['avg_feed'], agent_stats['avg_feed']]
    bars = ax3.bar(labels, feeds, color=colors, edgecolor='black')
    ax3.set_ylabel('Feed Used')
    ax3.set_title('Feed Cost (lower=better)')
    for bar, val in zip(bars, feeds):
        ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                f'{val:.1f}', ha='center', va='bottom', fontweight='bold')
    
    # Energy used (lower is better)
    ax4 = axes[3]
    energy = [baseline_stats['avg_energy'], agent_stats['avg_energy']]
    bars = ax4.bar(labels, energy, color=colors, edgecolor='black')
    ax4.set_ylabel('Energy Used')
    ax4.set_title('Energy Cost (lower=better)')
    for bar, val in zip(bars, energy):
        ax4.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                f'{val:.0f}', ha='center', va='bottom', fontweight='bold')
    
    fig.suptitle('Baseline vs DQN Agent V2 Comparison', fontsize=14, fontweight='bold')
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Comparison saved to {save_path}")
    
    if show:
        plt.show()
    else:
        plt.close()


def plot_process_trajectory(env, controller_fn, title="Process Trajectory",
                            save_path=None, show=True):
    """
    Plot how key variables evolve during a single run.
    
    Args:
        env: BioreactorV2Simulator (will be reset)
        controller_fn: Function(state) -> action
        title: Plot title
        save_path: Where to save
        show: Display plot
    """
    state = env.reset()
    
    trajectory = {
        'day': [0],
        'VCD': [state[0] * 20],
        'product': [state[3] * 10],
        'glucose': [state[8] * 10],
        'lactate': [state[9] * 5],
        'DO': [state[6] * 100],
        'stress': [state[10] * 100],
        'phase': [int(state[11] * 2)],
    }
    
    done = False
    while not done:
        action = controller_fn(state)
        state, reward, done, info = env.step(action)
        
        trajectory['day'].append(info['day'])
        trajectory['VCD'].append(info['VCD'])
        trajectory['product'].append(info['product'])
        trajectory['glucose'].append(info['glucose'])
        trajectory['lactate'].append(info['lactate'])
        trajectory['DO'].append(info['DO'])
        trajectory['stress'].append(info['stress'])
        trajectory['phase'].append(info['phase'])
    
    # Plot
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    days = trajectory['day']
    
    # VCD and Product
    ax1 = axes[0, 0]
    ax1.plot(days, trajectory['VCD'], label='VCD', color='blue')
    ax1.set_xlabel('Day')
    ax1.set_ylabel('VCD (x10^6 cells/mL)', color='blue')
    ax1_twin = ax1.twinx()
    ax1_twin.plot(days, trajectory['product'], label='Product', color='green')
    ax1_twin.set_ylabel('Product (g/L)', color='green')
    ax1.set_title('Cell Density & Product')
    ax1.grid(True, alpha=0.3)
    
    # Glucose and Lactate
    ax2 = axes[0, 1]
    ax2.plot(days, trajectory['glucose'], label='Glucose', color='orange')
    ax2.plot(days, trajectory['lactate'], label='Lactate', color='red')
    ax2.set_xlabel('Day')
    ax2.set_ylabel('g/L')
    ax2.set_title('Nutrients & Waste')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # DO
    ax3 = axes[0, 2]
    ax3.plot(days, trajectory['DO'], color='cyan')
    ax3.axhline(y=30, color='red', linestyle='--', alpha=0.5, label='Low DO threshold')
    ax3.set_xlabel('Day')
    ax3.set_ylabel('DO (%)')
    ax3.set_title('Dissolved Oxygen')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # Stress
    ax4 = axes[1, 0]
    ax4.plot(days, trajectory['stress'], color='purple')
    ax4.axhline(y=40, color='orange', linestyle='--', alpha=0.5, label='Warning')
    ax4.axhline(y=60, color='red', linestyle='--', alpha=0.5, label='Critical')
    ax4.set_xlabel('Day')
    ax4.set_ylabel('Stress Level')
    ax4.set_title('Cell Stress')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    # Phase
    ax5 = axes[1, 1]
    ax5.plot(days, trajectory['phase'], color='brown', linewidth=2)
    ax5.set_xlabel('Day')
    ax5.set_ylabel('Phase (0=Growth, 1=Prod, 2=Decline)')
    ax5.set_title('Process Phase')
    ax5.set_yticks([0, 1, 2])
    ax5.set_yticklabels(['Growth', 'Production', 'Decline'])
    ax5.grid(True, alpha=0.3)
    
    # Summary
    ax6 = axes[1, 2]
    ax6.axis('off')
    
    final_product = trajectory['product'][-1]
    max_VCD = max(trajectory['VCD'])
    avg_stress = np.mean(trajectory['stress'])
    
    summary = f"""
    Run Summary
    ===========
    
    Duration: {days[-1]:.1f} days
    Final Product: {final_product:.2f} g/L
    Peak VCD: {max_VCD:.2f}
    Avg Stress: {avg_stress:.1f}
    
    Outcome: {'SURVIVED' if trajectory['VCD'][-1] > 0.01 else 'DIED'}
    """
    
    ax6.text(0.1, 0.5, summary, transform=ax6.transAxes,
             fontsize=11, verticalalignment='center',
             fontfamily='monospace',
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    fig.suptitle(title, fontsize=14, fontweight='bold')
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Trajectory saved to {save_path}")
    
    if show:
        plt.show()
    else:
        plt.close()


# Test
if __name__ == "__main__":
    print("Testing V2 visualization...")
    
    # Dummy history
    dummy_history = {
        'episode': list(range(1, 51)),
        'reward': [100 + i*2 + np.random.randn()*20 for i in range(50)],
        'product': [0.5 + i*0.05 + np.random.randn()*0.1 for i in range(50)],
        'epsilon': [1.0 * (0.99**i) for i in range(50)],
        'loss': [0.5 - i*0.005 + abs(np.random.randn()*0.05) for i in range(50)],
    }
    
    plot_training_curve_v2(dummy_history, save_path=None, show=False)
    print("Training curve plot: OK")
    
    # Dummy comparison
    baseline = {'avg_product': 2.5, 'avg_reward': 500, 'avg_feed': 30, 'avg_energy': 5000}
    agent = {'avg_product': 3.8, 'avg_reward': 800, 'avg_feed': 25, 'avg_energy': 4500}
    
    plot_comparison_v2(baseline, agent, save_path=None, show=False)
    print("Comparison plot: OK")
    
    print("\nVisualization V2 tests passed!")
