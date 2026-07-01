"""
Visualization V3 - Kinetics-Aware Plotting

Plots: learning curves, comparison charts, process trajectory with kinetics.
"""

import matplotlib.pyplot as plt
import numpy as np


def plot_training_curve_v3(history, save_path='training_curve_v3.png', show=True):
    """Learning curves: reward, product, epsilon, loss."""

    eps = history['episode']
    window = 25

    def ma(data):
        if len(data) < window:
            return data
        return [np.mean(data[max(0, i - window + 1):i + 1]) for i in range(len(data))]

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    ax = axes[0, 0]
    ax.plot(eps, history['reward'], alpha=0.3, color='blue')
    ax.plot(eps, ma(history['reward']), color='blue', lw=2)
    ax.set_xlabel('Episode'); ax.set_ylabel('Total Reward')
    ax.set_title('Reward'); ax.grid(True, alpha=0.3)

    ax = axes[0, 1]
    ax.plot(eps, history['product'], alpha=0.3, color='green')
    ax.plot(eps, ma(history['product']), color='green', lw=2)
    ax.set_xlabel('Episode'); ax.set_ylabel('Product (g/L)')
    ax.set_title('Product Titer'); ax.grid(True, alpha=0.3)

    ax = axes[1, 0]
    ax.plot(eps, history['epsilon'], color='orange', lw=2)
    ax.set_xlabel('Episode'); ax.set_ylabel('Epsilon')
    ax.set_title('Exploration Decay'); ax.grid(True, alpha=0.3)

    ax = axes[1, 1]
    ax.plot(eps, history['loss'], alpha=0.3, color='red')
    ax.plot(eps, ma(history['loss']), color='red', lw=2)
    ax.set_xlabel('Episode'); ax.set_ylabel('Loss')
    ax.set_title('Training Loss'); ax.grid(True, alpha=0.3)

    fig.suptitle('V3 Double DQN Training (Mechanistic Kinetics)',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved: {save_path}")
    if show:
        plt.show()
    else:
        plt.close()


def plot_comparison_v3(baseline, agent, save_path='comparison_v3.png', show=True):
    """Bar chart comparing baseline vs DQN agent."""

    fig, axes = plt.subplots(1, 4, figsize=(16, 5))
    colors = ['#3498db', '#2ecc71']
    labels = ['Baseline', 'DQN V3']

    def bar(ax, vals, ylabel, title):
        bars = ax.bar(labels, vals, color=colors, edgecolor='black')
        ax.set_ylabel(ylabel); ax.set_title(title)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(),
                    f'{v:.2f}', ha='center', va='bottom', fontweight='bold')

    bar(axes[0], [baseline['avg_product'], agent['avg_product']],
        'Product (g/L)', 'Product Yield')
    bar(axes[1], [baseline['avg_reward'], agent['avg_reward']],
        'Reward', 'Total Reward')
    bar(axes[2], [baseline['avg_feed'], agent['avg_feed']],
        'Feed', 'Feed Used (lower=better)')
    bar(axes[3], [baseline['avg_energy'], agent['avg_energy']],
        'Energy', 'Energy Used (lower=better)')

    fig.suptitle('V3 Baseline vs Double DQN', fontsize=14, fontweight='bold')
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved: {save_path}")
    if show:
        plt.show()
    else:
        plt.close()


def plot_process_trajectory_v3(env, controller_fn,
                                title="V3 Process Trajectory",
                                save_path=None, show=True):
    """Plot kinetics trajectory for a single run."""

    state = env.reset()
    traj = {'day': [0], 'X': [env.X], 'S': [env.S], 'P': [env.P],
            'DO': [env.DO], 'lactate': [env.lactate], 'stress': [env.stress],
            'mu': [0], 'phase': [0]}

    done = False
    while not done:
        action = controller_fn(state)
        state, reward, done, info = env.step(action)
        traj['day'].append(info['day'])
        traj['X'].append(info['X'])
        traj['S'].append(info['S'])
        traj['P'].append(info['P'])
        traj['DO'].append(info['DO'])
        traj['lactate'].append(info['lactate'])
        traj['stress'].append(info['stress'])
        traj['mu'].append(info['mu'])
        traj['phase'].append(info['phase'])

    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    days = traj['day']

    # Biomass + Product
    ax = axes[0, 0]
    ax.plot(days, traj['X'], color='blue', label='Biomass')
    ax.set_ylabel('X (g/L)', color='blue')
    ax2 = ax.twinx()
    ax2.plot(days, traj['P'], color='green', label='Product')
    ax2.set_ylabel('P (g/L)', color='green')
    ax.set_title('Biomass & Product'); ax.grid(True, alpha=0.3)

    # Substrate + Lactate
    ax = axes[0, 1]
    ax.plot(days, traj['S'], color='orange', label='Glucose')
    ax.plot(days, traj['lactate'], color='red', label='Lactate')
    ax.set_ylabel('g/L'); ax.set_title('Nutrients & Waste')
    ax.legend(); ax.grid(True, alpha=0.3)

    # DO
    ax = axes[0, 2]
    ax.plot(days, traj['DO'], color='cyan')
    ax.axhline(30, color='red', ls='--', alpha=0.5, label='Low threshold')
    ax.set_ylabel('DO (%)'); ax.set_title('Dissolved Oxygen')
    ax.legend(); ax.grid(True, alpha=0.3)

    # Growth rate (mu)
    ax = axes[1, 0]
    ax.plot(days, traj['mu'], color='purple')
    ax.set_ylabel('mu (1/h)'); ax.set_title('Specific Growth Rate (Monod)')
    ax.grid(True, alpha=0.3)

    # Stress
    ax = axes[1, 1]
    ax.plot(days, traj['stress'], color='brown')
    ax.axhline(40, color='orange', ls='--', alpha=0.5)
    ax.set_ylabel('Stress'); ax.set_title('Cell Stress')
    ax.grid(True, alpha=0.3)

    # Phase
    ax = axes[1, 2]
    ax.plot(days, traj['phase'], color='gray', lw=2)
    ax.set_yticks([0, 1, 2])
    ax.set_yticklabels(['Growth', 'Production', 'Decline'])
    ax.set_title('Process Phase'); ax.grid(True, alpha=0.3)

    for row in axes:
        for a in row:
            a.set_xlabel('Day')

    fig.suptitle(title, fontsize=14, fontweight='bold')
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved: {save_path}")
    if show:
        plt.show()
    else:
        plt.close()


if __name__ == "__main__":
    print("V3 visualization module loaded OK.")
