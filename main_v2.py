"""
Main V2 Entry Point - Digital Bioreactor V2 Experiment

This script runs the complete V2 experiment:
1. Evaluate industry-style baseline controller
2. Train DQN agent for 300 episodes
3. Evaluate trained agent
4. Compare and visualize results

Run with: python main_v2.py
"""

import torch
from bioreactor_v2_simulator import BioreactorV2Simulator
from baseline_v2_controller import BaselineV2Controller, evaluate_baseline_v2
from ai_agent_v2 import DQNAgent
from training_v2 import train_agent_v2, evaluate_agent_v2
from visualize_v2 import plot_training_curve_v2, plot_comparison_v2


def main():
    """Main function for V2 experiment."""
    
    print("=" * 70)
    print("DIGITAL BIOREACTOR V2")
    print("Realistic Stirred-Tank Bioreactor with DQN Control")
    print("=" * 70)
    
    # Check for GPU
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"\nDevice: {device}")
    if device == 'cuda':
        print(f"GPU: {torch.cuda.get_device_name(0)}")
    print()
    
    # ============================================================
    # STEP 1: EVALUATE BASELINE CONTROLLER
    # ============================================================
    print("STEP 1: Evaluating Baseline V2 Controller")
    print("-" * 50)
    
    baseline_stats = evaluate_baseline_v2(num_episodes=10, verbose=True)
    
    print()
    
    # ============================================================
    # STEP 2: TRAIN DQN AGENT
    # ============================================================
    print("STEP 2: Training DQN Agent")
    print("-" * 50)
    
    agent, history = train_agent_v2(
        num_episodes=500,
        log_interval=25,
        device=device,
        verbose=True
    )
    
    # Save trained agent
    agent.save('trained_agent_v2.pth')
    
    print()
    
    # ============================================================
    # STEP 3: EVALUATE TRAINED AGENT
    # ============================================================
    print("STEP 3: Evaluating Trained DQN Agent")
    print("-" * 50)
    
    agent_stats = evaluate_agent_v2(agent, num_episodes=10, verbose=True)
    
    print()
    
    # ============================================================
    # STEP 4: COMPARE RESULTS
    # ============================================================
    print("STEP 4: Comparing Results")
    print("-" * 50)
    
    print("\n" + "=" * 60)
    print("FINAL V2 COMPARISON")
    print("=" * 60)
    print(f"{'Metric':<25} {'Baseline':>12} {'DQN Agent':>12} {'Winner':>10}")
    print("-" * 60)
    
    metrics_won = 0
    
    # Product (higher is better)
    b_prod = baseline_stats['avg_product']
    a_prod = agent_stats['avg_product']
    if a_prod > b_prod:
        winner = "DQN"
        metrics_won += 1
    elif b_prod > a_prod:
        winner = "Baseline"
    else:
        winner = "Tie"
    print(f"{'Product (g/L)':<25} {b_prod:>12.2f} {a_prod:>12.2f} {winner:>10}")
    
    # Reward (higher is better)
    b_rew = baseline_stats['avg_reward']
    a_rew = agent_stats['avg_reward']
    if a_rew > b_rew:
        winner = "DQN"
        metrics_won += 1
    elif b_rew > a_rew:
        winner = "Baseline"
    else:
        winner = "Tie"
    print(f"{'Total Reward':<25} {b_rew:>12.1f} {a_rew:>12.1f} {winner:>10}")
    
    # Feed efficiency (lower is better, but normalize by product)
    b_eff = b_prod / (baseline_stats['avg_feed'] + 1)
    a_eff = a_prod / (agent_stats['avg_feed'] + 1)
    if a_eff > b_eff:
        winner = "DQN"
        metrics_won += 1
    elif b_eff > a_eff:
        winner = "Baseline"
    else:
        winner = "Tie"
    print(f"{'Feed Efficiency':<25} {b_eff:>12.3f} {a_eff:>12.3f} {winner:>10}")
    
    # Energy efficiency (lower is better, but normalize by product)
    b_eng = b_prod / (baseline_stats['avg_energy'] / 1000 + 1)
    a_eng = a_prod / (agent_stats['avg_energy'] / 1000 + 1)
    if a_eng > b_eng:
        winner = "DQN"
        metrics_won += 1
    elif b_eng > a_eng:
        winner = "Baseline"
    else:
        winner = "Tie"
    print(f"{'Energy Efficiency':<25} {b_eng:>12.3f} {a_eng:>12.3f} {winner:>10}")
    
    print("-" * 60)
    
    # Overall verdict
    if metrics_won >= 2:
        print("\n[SUCCESS] DQN Agent outperforms Baseline in", metrics_won, "of 4 metrics!")
        if a_prod > b_prod:
            improvement = (a_prod / b_prod - 1) * 100
            print(f"          Product improvement: +{improvement:.1f}%")
    else:
        print("\n[NEEDS IMPROVEMENT] DQN Agent won only", metrics_won, "of 4 metrics.")
        print("          Consider more training episodes or hyperparameter tuning.")
    
    # ============================================================
    # STEP 5: GENERATE PLOTS
    # ============================================================
    print("\nSTEP 5: Generating Plots")
    print("-" * 50)
    
    plot_training_curve_v2(history, save_path='training_curve_v2.png', show=False)
    plot_comparison_v2(baseline_stats, agent_stats, save_path='comparison_v2.png', show=False)
    
    print("\nPlots saved:")
    print("  - training_curve_v2.png")
    print("  - comparison_v2.png")
    
    # ============================================================
    # SUMMARY
    # ============================================================
    print("\n" + "=" * 70)
    print("V2 EXPERIMENT COMPLETE")
    print("=" * 70)
    print("""
What V2 demonstrates:
- Realistic stirred-tank bioreactor simulation
- 12 state variables (VCD, pH, DO, glucose, lactate, etc.)
- 6 real control knobs (air, O2, agitation, feed, pH, temp)
- Process phases (growth -> production -> decline)
- DQN with experience replay and target network
- Business-aware reward (product vs. operating costs)

Files created:
- trained_agent_v2.pth: Saved PyTorch model
- training_curve_v2.png: Learning progress plots
- comparison_v2.png: Baseline vs DQN comparison

To enable GPU training:
- The code auto-detects CUDA availability
- For explicit control: train_agent_v2(device='cuda')

To extend to NVIDIA Omniverse:
1. Export simulation as USD scene
2. Connect DQN agent via gRPC or Isaac Sim API
3. Use physics-accurate rendering for visualization
""")


if __name__ == "__main__":
    main()
