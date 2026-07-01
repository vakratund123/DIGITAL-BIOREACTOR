"""
AI Agent V2 - Deep Q-Network (DQN) with PyTorch (TUNED)

This module implements a DQN agent for learning bioreactor control:
- Neural network function approximation
- Experience replay buffer for stable learning
- Target network for reduced oscillation
- Epsilon-greedy exploration

TUNING NOTES:
- Reduced action space from 729 to 27 (3 key controls)
- Huber loss instead of MSE for stability
- Reward clipping to prevent exploding Q-values
- Larger hidden layers for expressiveness

GPU-ready: Set device='cuda' to use GPU acceleration.
"""

import numpy as np
import random
from collections import deque
import torch
import torch.nn as nn
import torch.optim as optim


class DQN(nn.Module):
    """
    Deep Q-Network architecture.
    
    State (12) -> 128 -> 128 -> Actions (27)
    """
    
    def __init__(self, state_size=12, action_size=27, hidden_size=128):
        super(DQN, self).__init__()
        
        self.network = nn.Sequential(
            nn.Linear(state_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, action_size)
        )
    
    def forward(self, x):
        return self.network(x)


class ReplayBuffer:
    """Experience replay buffer for stable DQN training."""
    
    def __init__(self, capacity=100000):
        self.buffer = deque(maxlen=capacity)
    
    def push(self, state, action, reward, next_state, done):
        self.buffer.append((state, action, reward, next_state, done))
    
    def sample(self, batch_size):
        batch = random.sample(self.buffer, batch_size)
        states, actions, rewards, next_states, dones = zip(*batch)
        return (np.array(states), np.array(actions), np.array(rewards),
                np.array(next_states), np.array(dones))
    
    def __len__(self):
        return len(self.buffer)


class DQNAgent:
    """
    Deep Q-Network agent for bioreactor control.
    
    SIMPLIFIED ACTION SPACE:
    Only controls 3 key variables: air_flow, glucose_feed, pH
    Each has 3 choices: decrease, maintain, increase
    Total: 3^3 = 27 actions
    """
    
    # Simplified action space: 27 actions instead of 729
    # Focus on most impactful controls: air, feed, pH
    ACTION_SPACE = []
    for a_air in [-1, 0, 1]:       # air_flow (-0.1, 0, +0.1)
        for a_feed in [-1, 0, 1]:  # glucose_feed (-0.1, 0, +0.1)
            for a_ph in [-1, 0, 1]: # pH adjustment (-0.05, 0, +0.05)
                # Other controls are set to sensible defaults
                ACTION_SPACE.append((
                    a_air * 0.1,     # air_flow delta
                    0,               # O2 enrichment (auto)
                    0,               # RPM (fixed moderate)
                    a_feed * 0.1,    # feed delta
                    a_ph * 0.05,     # pH delta
                    0                # temp (fixed at setpoint)
                ))
    
    def __init__(self, state_size=12, action_size=27,
                 learning_rate=3e-4, gamma=0.99,
                 epsilon_start=1.0, epsilon_end=0.05, epsilon_decay=0.997,
                 buffer_size=100000, batch_size=128,
                 target_update_freq=500, device='cpu'):
        """
        Initialize DQN agent with tuned hyperparameters.
        """
        self.state_size = state_size
        self.action_size = action_size
        self.gamma = gamma
        self.batch_size = batch_size
        self.target_update_freq = target_update_freq
        
        # Exploration
        self.epsilon = epsilon_start
        self.epsilon_end = epsilon_end
        self.epsilon_decay = epsilon_decay
        
        # Device
        self.device = torch.device(device)
        
        # Networks
        self.policy_net = DQN(state_size, action_size).to(self.device)
        self.target_net = DQN(state_size, action_size).to(self.device)
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()
        
        # Optimizer with lower learning rate
        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=learning_rate)
        
        # Replay buffer
        self.memory = ReplayBuffer(buffer_size)
        
        # Training stats
        self.training_steps = 0
        self.training_episodes = 0
        self.name = "DQN Agent (Tuned)"
    
    def get_action(self, state, training=True):
        """Select action using epsilon-greedy policy."""
        if training and random.random() < self.epsilon:
            action_idx = random.randint(0, self.action_size - 1)
        else:
            with torch.no_grad():
                state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
                q_values = self.policy_net(state_tensor)
                action_idx = q_values.argmax(dim=1).item()
        
        return self.ACTION_SPACE[action_idx], action_idx
    
    def store_transition(self, state, action_idx, reward, next_state, done):
        """Store transition with reward clipping."""
        # Clip reward to prevent extreme values
        clipped_reward = max(-10, min(10, reward))
        self.memory.push(state, action_idx, clipped_reward, next_state, done)
    
    def train_step(self):
        """Perform one training step with Huber loss."""
        if len(self.memory) < self.batch_size:
            return 0.0
        
        states, actions, rewards, next_states, dones = self.memory.sample(self.batch_size)
        
        states = torch.FloatTensor(states).to(self.device)
        actions = torch.LongTensor(actions).to(self.device)
        rewards = torch.FloatTensor(rewards).to(self.device)
        next_states = torch.FloatTensor(next_states).to(self.device)
        dones = torch.FloatTensor(dones).to(self.device)
        
        # Current Q values
        current_q = self.policy_net(states).gather(1, actions.unsqueeze(1))
        
        # Double DQN Logic
        # 1. Select best action using Policy Network
        with torch.no_grad():
            best_actions_next = self.policy_net(next_states).argmax(dim=1).unsqueeze(1)
            
            # 2. Get value of that action using Target Network
            next_q_values = self.target_net(next_states).gather(1, best_actions_next).squeeze(1)
            
            # 3. Compute target
            target_q = rewards + self.gamma * next_q_values * (1 - dones)
        
        # Huber loss is more stable than MSE for RL
        loss = nn.SmoothL1Loss()(current_q.squeeze(), target_q)
        
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.policy_net.parameters(), 10.0)
        self.optimizer.step()
        
        # Update target network
        self.training_steps += 1
        if self.training_steps % self.target_update_freq == 0:
            self.target_net.load_state_dict(self.policy_net.state_dict())
        
        return loss.item()
    
    def decay_epsilon(self):
        self.epsilon = max(self.epsilon_end, self.epsilon * self.epsilon_decay)
    
    def end_episode(self):
        self.training_episodes += 1
        self.decay_epsilon()
    
    def save(self, filepath):
        torch.save({
            'policy_net': self.policy_net.state_dict(),
            'target_net': self.target_net.state_dict(),
            'optimizer': self.optimizer.state_dict(),
            'epsilon': self.epsilon,
            'training_episodes': self.training_episodes,
            'training_steps': self.training_steps,
        }, filepath)
        print(f"Agent saved to {filepath}")
    
    def load(self, filepath):
        checkpoint = torch.load(filepath, map_location=self.device)
        self.policy_net.load_state_dict(checkpoint['policy_net'])
        self.target_net.load_state_dict(checkpoint['target_net'])
        self.optimizer.load_state_dict(checkpoint['optimizer'])
        self.epsilon = checkpoint['epsilon']
        self.training_episodes = checkpoint['training_episodes']
        self.training_steps = checkpoint['training_steps']
        print(f"Agent loaded from {filepath}")
    
    def get_stats(self):
        return {
            'name': self.name,
            'epsilon': self.epsilon,
            'training_episodes': self.training_episodes,
            'training_steps': self.training_steps,
            'buffer_size': len(self.memory),
            'device': str(self.device),
        }


def run_agent_v2_episode(env, agent, training=True, train_every=4, verbose=False):
    """Run one episode with DQN agent."""
    state = env.reset()
    total_reward = 0.0
    total_loss = 0.0
    train_count = 0
    
    done = False
    while not done:
        action, action_idx = agent.get_action(state, training=training)
        next_state, reward, done, info = env.step(action)
        
        if training:
            agent.store_transition(state, action_idx, reward, next_state, done)
            
            if env.current_step % train_every == 0:
                loss = agent.train_step()
                total_loss += loss
                train_count += 1
        
        total_reward += reward
        state = next_state
        
        if verbose and info['step'] % 500 == 0:
            print(f"  Day {info['day']:.1f}: VCD={info['VCD']:.2f}, "
                  f"product={info['product']:.2f}")
    
    if training:
        agent.end_episode()
    
    avg_loss = total_loss / train_count if train_count > 0 else 0
    
    return {
        'total_reward': total_reward,
        'final_product': info['product'],
        'final_VCD': info['VCD'],
        'survival_steps': info['step'],
        'terminal_death': info['terminal_death'],
        'cumulative_feed': info['cumulative_feed'],
        'cumulative_energy': info['cumulative_energy'],
        'avg_loss': avg_loss,
    }


# Test
if __name__ == "__main__":
    from bioreactor_v2_simulator import BioreactorV2Simulator
    
    print("Testing TUNED DQN Agent...")
    print(f"Action space size: {len(DQNAgent.ACTION_SPACE)}")
    
    env = BioreactorV2Simulator()
    agent = DQNAgent(device='cpu')
    
    print(f"Device: {agent.device}")
    print(f"Network: {agent.policy_net}")
    
    for ep in range(3):
        stats = run_agent_v2_episode(env, agent, training=True, verbose=False)
        print(f"Episode {ep+1}: reward={stats['total_reward']:.1f}, "
              f"product={stats['final_product']:.2f}, "
              f"epsilon={agent.epsilon:.3f}")
    
    print(f"\nBuffer size: {len(agent.memory)}")
    print("DQN Agent test passed!")
