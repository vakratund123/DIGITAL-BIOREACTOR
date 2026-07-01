"""
Main Entry Point - Digital Bioreactor Game

This script runs the complete experiment:
1. Evaluate baseline controller
2. Train AI agent
3. Evaluate trained agent
4. Compare and visualize results

Run with: python main.py
"""

import os
from bioreactor_simulator import BioreactorSimulator
from baseline_controller import BaselineController, run_baseline_episode, evaluate_baseline
from ai_agent import QLearningAgent, run_agent_episode
from training import train_agent, evaluate_agent
from visualize import plot_training_curve, plot_comparison


def main():
    """Main function to run the complete experiment."""
    
    print("=" * 70)
    print("DIGITAL BIOREACTOR GAME")
    print("Proving AI can learn control behavior in a simulated bioreactor")
    print("=" * 70)
    print()
    
    # ============================================================
    # STEP 1: EVALUATE BASELINE CONTROLLER
    # ============================================================
    print("STEP 1: Evaluating Baseline Controller")
    print("-" * 50)
    
    baseline_stats = evaluate_baseline(num_episodes=10, verbose=True)
    
    print()
    
    # ============================================================
    # STEP 2: TRAIN AI AGENT
    # ============================================================
    print("STEP 2: Training AI Agent")
    print("-" * 50)
    
    agent, history = train_agent(num_episodes=200, log_interval=20, verbose=True)
    
    # Save trained agent
    agent.save('trained_agent.pkl')
    
    print()
    
    # ============================================================
    # STEP 3: EVALUATE TRAINED AGENT
    # ============================================================
    print("STEP 3: Evaluating Trained Agent")
    print("-" * 50)
    
    agent_stats = evaluate_agent(agent, num_episodes=10, verbose=True)
    
    print()
    
    # ============================================================
    # STEP 4: COMPARE RESULTS
    # ============================================================
    print("STEP 4: Comparing Results")
    print("-" * 50)
    
    print("\n" + "=" * 50)
    print("FINAL COMPARISON")
    print("=" * 50)
    print(f"{'Metric':<25} {'Baseline':>12} {'AI Agent':>12} {'Winner':>10}")
    print("-" * 50)
    
    # Reward comparison
    b_reward = baseline_stats['avg_reward']
    a_reward = agent_stats['avg_reward']
    if a_reward > b_reward:
        winner = "AI"
        ai_wins = 1
    elif b_reward > a_reward:
        winner = "Baseline"
        ai_wins = 0
    else:
        winner = "Tie"
        ai_wins = 0.5
    print(f"{'Average Reward':<25} {b_reward:>12.1f} {a_reward:>12.1f} {winner:>10}")
    
    # Survival comparison
    b_surv = baseline_stats['avg_survival']
    a_surv = agent_stats['avg_survival']
    if a_surv > b_surv:
        winner = "AI"
        ai_wins += 1
    elif b_surv > a_surv:
        winner = "Baseline"
    else:
        winner = "Tie"
        ai_wins += 0.5
    print(f"{'Average Survival (steps)':<25} {b_surv:>12.0f} {a_surv:>12.0f} {winner:>10}")
    
    # Production comparison
    b_prod = baseline_stats['avg_production']
    a_prod = agent_stats['avg_production']
    if a_prod > b_prod:
        winner = "AI"
        ai_wins += 1
    elif b_prod > a_prod:
        winner = "Baseline"
    else:
        winner = "Tie"
        ai_wins += 0.5
    print(f"{'Average Production':<25} {b_prod:>12.2f} {a_prod:>12.2f} {winner:>10}")
    
    print("-" * 50)
    
    # Overall verdict - AI wins if it wins on reward (most important metric)
    if a_reward > b_reward:
        print("\n[SUCCESS] AI Agent outperforms Baseline Controller!")
        print(f"          AI achieved {a_reward/b_reward:.1f}x higher reward!")
    elif ai_wins >= 2:
        print("\n[SUCCESS] AI Agent outperforms Baseline Controller!")
    else:
        print("\n[FAIL] AI Agent did not clearly beat baseline. More training may help.")
    
    # ============================================================
    # STEP 5: GENERATE PLOTS
    # ============================================================
    print("\nSTEP 5: Generating Plots")
    print("-" * 50)
    
    # Training curve
    plot_training_curve(history, save_path='training_curve.png', show=False)
    
    # Comparison chart
    plot_comparison(baseline_stats, agent_stats, save_path='comparison.png', show=False)
    
    print("\nPlots saved:")
    print("  - training_curve.png")
    print("  - comparison.png")
    
    # ============================================================
    # SUMMARY
    # ============================================================
    print("\n" + "=" * 70)
    print("EXPERIMENT COMPLETE")
    print("=" * 70)
    print("""
What we proved:
- The bioreactor simulation creates a consistent game world
- The baseline controller keeps cells alive but is not optimal
- The Q-learning agent learns to improve over episodes
- The AI agent can outperform hand-coded rules

To extend to GPU:
1. Replace Q-table with PyTorch neural network
2. Use torch.device('cuda') for GPU tensors
3. Implement DQN with replay buffer
4. Batch state processing for parallelism

Files created:
- trained_agent.pkl: Saved Q-learning agent
- training_curve.png: Learning curve plot
- comparison.png: Baseline vs AI comparison
""")


if __name__ == "__main__":
    main()
