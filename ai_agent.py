"""
AI Agent - Q-Learning Based Learner

This agent learns to control the bioreactor through trial and error.
It uses Q-learning, a simple reinforcement learning algorithm that:
1. Maintains a table of state-action values (Q-table)
2. Explores the environment to discover good actions
3. Updates its Q-values based on rewards received
4. Gradually shifts from exploration to exploitation

Why Q-learning?
- Simple to implement and debug
- Works well for discrete state/action spaces
- CPU-friendly (just table lookups)
- Easy to extend to Deep Q-Networks (DQN) for GPU later

State Discretization:
Since Q-learning needs discrete states, we bin continuous values into buckets.
This trades off precision for tractability.
"""

import numpy as np
from collections import defaultdict
import pickle


class QLearningAgent:
    """
    A Q-learning agent for the bioreactor environment.
    
    The agent learns a policy by maintaining a Q-table that maps
    (discrete_state, action) pairs to expected future rewards.
    """
    
    # Action space: 3 choices for each of 3 controls = 27 possible actions
    # Each control can be: -5, 0, or +5
    ACTIONS = []
    for d_oxygen in [-5, 0, 5]:
        for d_food in [-5, 0, 5]:
            for d_mixing in [-5, 0, 5]:
                ACTIONS.append((d_oxygen, d_food, d_mixing))
    
    def __init__(self, learning_rate=0.1, discount_factor=0.99, 
                 epsilon_start=1.0, epsilon_end=0.05, epsilon_decay=0.995):
        """
        Initialize the Q-learning agent.
        
        Args:
            learning_rate: How much to update Q-values (alpha)
            discount_factor: How much to value future rewards (gamma)
            epsilon_start: Initial exploration rate
            epsilon_end: Minimum exploration rate
            epsilon_decay: How fast epsilon decays each episode
        """
        # Learning parameters
        self.lr = learning_rate
        self.gamma = discount_factor
        
        # Exploration parameters (epsilon-greedy)
        self.epsilon = epsilon_start
        self.epsilon_end = epsilon_end
        self.epsilon_decay = epsilon_decay
        
        # Q-table: maps (state_tuple, action_index) -> Q-value
        # Using defaultdict so unseen states start at 0
        self.q_table = defaultdict(float)
        
        # For statistics
        self.name = "Q-Learning Agent"
        self.training_episodes = 0
    
    def _discretize_state(self, state):
        """
        Convert continuous state to discrete buckets.
        
        We divide each state variable into a small number of bins.
        This makes the state space manageable for Q-learning.
        
        Args:
            state: numpy array of 7 continuous values
        
        Returns:
            tuple: Discretized state that can be used as dict key
        """
        # Unpack state
        cell_health = state[0]
        cell_count = state[1]
        production_rate = state[2]
        oxygen_level = state[3]
        food_level = state[4]
        mixing_speed = state[5]
        stress_level = state[6]
        
        # Discretize each variable into bins
        # More bins = more precision but larger Q-table
        
        # Health: 5 levels (0-20, 20-40, 40-60, 60-80, 80-100)
        health_bin = min(4, int(cell_health / 20))
        
        # Cell count: 3 levels (low, medium, high)
        # Normalize by initial count (1 million)
        count_normalized = cell_count / 1_000_000
        if count_normalized < 0.5:
            count_bin = 0
        elif count_normalized < 1.5:
            count_bin = 1
        else:
            count_bin = 2
        
        # Production: 4 levels
        if production_rate < 5:
            prod_bin = 0
        elif production_rate < 10:
            prod_bin = 1
        elif production_rate < 15:
            prod_bin = 2
        else:
            prod_bin = 3
        
        # Oxygen: 5 levels (matches the "good range" logic)
        oxygen_bin = min(4, int(oxygen_level / 20))
        
        # Food: 5 levels
        food_bin = min(4, int(food_level / 20))
        
        # Mixing: 5 levels
        mixing_bin = min(4, int(mixing_speed / 20))
        
        # Stress: 4 levels (we care most about >60)
        if stress_level < 30:
            stress_bin = 0
        elif stress_level < 50:
            stress_bin = 1
        elif stress_level < 70:
            stress_bin = 2
        else:
            stress_bin = 3
        
        return (health_bin, count_bin, prod_bin, oxygen_bin, 
                food_bin, mixing_bin, stress_bin)
    
    def get_action(self, state, training=True):
        """
        Choose an action using epsilon-greedy policy.
        
        During training: explore randomly with probability epsilon.
        During evaluation: always choose best action (epsilon=0).
        
        Args:
            state: numpy array of current state
            training: If True, use epsilon-greedy; if False, be greedy
        
        Returns:
            tuple: (delta_oxygen, delta_food, delta_mixing)
        """
        discrete_state = self._discretize_state(state)
        
        # Epsilon-greedy exploration
        if training and np.random.random() < self.epsilon:
            # Random action (exploration)
            action_idx = np.random.randint(len(self.ACTIONS))
        else:
            # Best action (exploitation)
            # Find action with highest Q-value for this state
            q_values = [self.q_table[(discrete_state, i)] 
                       for i in range(len(self.ACTIONS))]
            action_idx = np.argmax(q_values)
        
        return self.ACTIONS[action_idx], action_idx
    
    def update(self, state, action_idx, reward, next_state, done):
        """
        Update Q-value using the Q-learning update rule.
        
        Q(s,a) <- Q(s,a) + lr * (reward + gamma * max_a' Q(s',a') - Q(s,a))
        
        Args:
            state: Current state (before action)
            action_idx: Index of action taken
            reward: Reward received
            next_state: State after action
            done: Whether episode ended
        """
        discrete_state = self._discretize_state(state)
        discrete_next_state = self._discretize_state(next_state)
        
        # Current Q-value
        current_q = self.q_table[(discrete_state, action_idx)]
        
        # Target Q-value
        if done:
            # No future value if episode ended
            target_q = reward
        else:
            # Bellman equation: reward + discounted future value
            future_q_values = [self.q_table[(discrete_next_state, i)] 
                              for i in range(len(self.ACTIONS))]
            max_future_q = max(future_q_values)
            target_q = reward + self.gamma * max_future_q
        
        # Update Q-value
        self.q_table[(discrete_state, action_idx)] += \
            self.lr * (target_q - current_q)
    
    def decay_epsilon(self):
        """
        Decay exploration rate after each episode.
        This shifts the agent from exploration to exploitation over time.
        """
        self.epsilon = max(self.epsilon_end, 
                          self.epsilon * self.epsilon_decay)
    
    def end_episode(self):
        """Called at the end of each training episode."""
        self.training_episodes += 1
        self.decay_epsilon()
    
    def save(self, filepath):
        """Save the Q-table to a file."""
        with open(filepath, 'wb') as f:
            pickle.dump({
                'q_table': dict(self.q_table),
                'epsilon': self.epsilon,
                'training_episodes': self.training_episodes
            }, f)
        print(f"Agent saved to {filepath}")
    
    def load(self, filepath):
        """Load the Q-table from a file."""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        self.q_table = defaultdict(float, data['q_table'])
        self.epsilon = data['epsilon']
        self.training_episodes = data['training_episodes']
        print(f"Agent loaded from {filepath}")
    
    def get_stats(self):
        """Return statistics about the agent."""
        return {
            'name': self.name,
            'q_table_size': len(self.q_table),
            'epsilon': self.epsilon,
            'training_episodes': self.training_episodes
        }


def run_agent_episode(env, agent, training=True, verbose=False):
    """
    Run one episode with the AI agent.
    
    Args:
        env: BioreactorSimulator instance
        agent: QLearningAgent instance
        training: If True, agent learns from experience
        verbose: If True, print step-by-step info
    
    Returns:
        dict: Episode statistics
    """
    state = env.reset()
    total_reward = 0.0
    total_production = 0.0
    steps = 0
    
    done = False
    while not done:
        # Get action from agent
        action, action_idx = agent.get_action(state, training=training)
        
        # Take step in environment
        next_state, reward, done, info = env.step(action)
        
        # Learn from experience (if training)
        if training:
            agent.update(state, action_idx, reward, next_state, done)
        
        # Accumulate stats
        total_reward += reward
        total_production += info['production_rate']
        steps += 1
        
        # Verbose logging
        if verbose and steps % 100 == 0:
            print(f"  Step {steps}: health={info['cell_health']:.1f}, "
                  f"production={info['production_rate']:.2f}, "
                  f"stress={info['stress_level']:.1f}, "
                  f"reward={reward:.1f}")
        
        state = next_state
    
    # End of episode processing
    if training:
        agent.end_episode()
    
    # Calculate final stats
    avg_production = total_production / steps if steps > 0 else 0
    
    return {
        'total_reward': total_reward,
        'survival_time': steps,
        'avg_production': avg_production,
        'final_health': info['cell_health'],
        'terminal_death': info['terminal_death']
    }


# Test if run directly
if __name__ == "__main__":
    from bioreactor_simulator import BioreactorSimulator
    
    print("Testing Q-Learning Agent...\n")
    
    env = BioreactorSimulator()
    agent = QLearningAgent()
    
    # Run a few training episodes
    for ep in range(5):
        stats = run_agent_episode(env, agent, training=True, verbose=False)
        print(f"Episode {ep+1}: reward={stats['total_reward']:.1f}, "
              f"survival={stats['survival_time']}, "
              f"epsilon={agent.epsilon:.3f}")
    
    print(f"\nQ-table size: {len(agent.q_table)} entries")
    print("Agent test passed!")
