"""
Main V3 Entry Point - Mechanistic Bioreactor Experiment

Run:  python main_v3.py

This script:
1. Evaluates baseline PID controller on Monod-kinetics environment
2. Trains Double DQN for 500 episodes
3. Evaluates trained agent
4. Compares and generates plots
"""

import torch
from bioreactor_v3_simulator import BioreactorV3Simulator
from baseline_v3_controller import BaselineV3Controller, evaluate_baseline_v3
from ai_agent_v3 import DQNAgentV3
from training_v3 import train_agent_v3, evaluate_agent_v3
from visualize_v3 import plot_training_curve_v3, plot_comparison_v3


def main():
    print("=" * 70)
    print("DIGITAL BIOREACTOR V3 - Mechanistic Hybrid Model")
    print("Monod Growth | Luedeking-Piret | kLa Oxygen Transfer")
    print("=" * 70)

    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"\nDevice: {device}")
    if device == 'cuda':
        print(f"GPU: {torch.cuda.get_device_name(0)}")
    print()

    # ============================================================
    # STEP 1: BASELINE EVALUATION
    # ============================================================
    print("STEP 1: Evaluating Baseline V3 (PID-style)")
    print("-" * 50)
    baseline_stats = evaluate_baseline_v3(num_episodes=10, verbose=True)
    print()

    # ============================================================
    # STEP 2: TRAIN DQN
    # ============================================================
    print("STEP 2: Training Double DQN Agent")
    print("-" * 50)
    agent, history = train_agent_v3(
        num_episodes=500,
        log_interval=25,
        device=device,
        verbose=True,
    )
    agent.save('trained_agent_v3.pth')
    print()

    # ============================================================
    # STEP 3: EVALUATE DQN
    # ============================================================
    print("STEP 3: Evaluating Trained Agent")
    print("-" * 50)
    agent_stats = evaluate_agent_v3(agent, num_episodes=10, verbose=True)
    print()

    # ============================================================
    # STEP 4: COMPARE
    # ============================================================
    print("STEP 4: Comparison")
    print("-" * 50)

    print(f"\n{'='*60}")
    print("FINAL V3 COMPARISON")
    print(f"{'='*60}")
    print(f"{'Metric':<25} {'Baseline':>12} {'DQN V3':>12} {'Winner':>10}")
    print("-" * 60)

    wins = 0

    # Product (higher = better)
    bp = baseline_stats['avg_product']
    ap = agent_stats['avg_product']
    w = "DQN" if ap > bp else ("Baseline" if bp > ap else "Tie")
    if ap > bp: wins += 1
    print(f"{'Product (g/L)':<25} {bp:>12.3f} {ap:>12.3f} {w:>10}")

    # Reward (higher = better)
    br = baseline_stats['avg_reward']
    ar = agent_stats['avg_reward']
    w = "DQN" if ar > br else ("Baseline" if br > ar else "Tie")
    if ar > br: wins += 1
    print(f"{'Total Reward':<25} {br:>12.1f} {ar:>12.1f} {w:>10}")

    # Feed efficiency (product / feed, higher = better)
    be = bp / (baseline_stats['avg_feed'] + 0.1)
    ae = ap / (agent_stats['avg_feed'] + 0.1)
    w = "DQN" if ae > be else ("Baseline" if be > ae else "Tie")
    if ae > be: wins += 1
    print(f"{'Feed Efficiency':<25} {be:>12.3f} {ae:>12.3f} {w:>10}")

    # Energy efficiency (product / energy, higher = better)
    bk = bp / (baseline_stats['avg_energy'] / 1000 + 0.1)
    ak = ap / (agent_stats['avg_energy'] / 1000 + 0.1)
    w = "DQN" if ak > bk else ("Baseline" if bk > ak else "Tie")
    if ak > bk: wins += 1
    print(f"{'Energy Efficiency':<25} {bk:>12.3f} {ak:>12.3f} {w:>10}")

    print("-" * 60)

    if wins >= 2:
        print(f"\n[SUCCESS] DQN V3 wins {wins}/4 metrics!")
    else:
        print(f"\n[NEEDS WORK] DQN V3 won {wins}/4 metrics. More tuning needed.")

    # ============================================================
    # STEP 5: PLOTS
    # ============================================================
    print("\nSTEP 5: Generating Plots")
    print("-" * 50)

    plot_training_curve_v3(history, save_path='training_curve_v3.png', show=False)
    plot_comparison_v3(baseline_stats, agent_stats,
                       save_path='comparison_v3.png', show=False)

    print("\nOutput files:")
    print("  trained_agent_v3.pth")
    print("  training_curve_v3.png")
    print("  comparison_v3.png")

    # ============================================================
    # SUMMARY
    # ============================================================
    print(f"\n{'='*70}")
    print("V3 EXPERIMENT COMPLETE")
    print(f"{'='*70}")
    print("""
V3 Mechanistic Model Features:
  - Monod growth kinetics (substrate + O2 limitation)
  - Luedeking-Piret product formation (growth + non-growth)
  - kLa oxygen transfer (agitation/airflow dependent)
  - Yield-based substrate consumption
  - Lactate inhibition of cell growth
  - Stress-modified death rates
  - Euler ODE integration

To enable GPU:  python main_v3.py  (auto-detects CUDA)
To change episodes:  Edit train_agent_v3(num_episodes=N) in this file.
""")


if __name__ == "__main__":
    main()
