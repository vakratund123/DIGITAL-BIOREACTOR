"""
Offline RL Agent - Conservative Q-Learning (CQL)
Implements an offline agent that learns from the historical buffer.
Avoids online exploration by penalizing out-of-distribution (OOD) actions.
"""

import os
import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
import numpy as np
import random
import pickle

from ai_agent_v3 import DQN, DQNAgentV3

class OfflineCQLAgent:
    def __init__(self, state_dim=10, action_dim=27, 
                 lr=1e-4, gamma=0.99, tau=0.005, 
                 cql_weight=1.0, device='cpu'):
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.gamma = gamma
        self.tau = tau
        self.cql_weight = cql_weight
        self.device = device
        
        # Policy Network
        self.q_net = DQN(state_dim, action_dim).to(device)
        self.target_net = DQN(state_dim, action_dim).to(device)
        self.target_net.load_state_dict(self.q_net.state_dict())
        
        self.optimizer = optim.Adam(self.q_net.parameters(), lr=lr)
        
    def select_action(self, state, evaluation=True):
        """Select best action (no epsilon-greedy needed for pure offline eval)."""
        state_t = torch.FloatTensor(state).unsqueeze(0).to(self.device)
        with torch.no_grad():
            q_values = self.q_net(state_t)
            return q_values.argmax().item()

    def train_step(self, batch):
        """
        CQL Training Step:
        Loss = Bellman_Loss + cql_weight * (logsumexp(Q) - Q(s,a_dataset))
        """
        states, actions, rewards, next_states, dones = batch
        
        # 1. Standard DQN Bellman Loss
        with torch.no_grad():
            # Double DQN style target
            next_q_actions = self.q_net(next_states).argmax(dim=1, keepdim=True)
            next_q_values = self.target_net(next_states).gather(1, next_q_actions)
            target_q = rewards + (1 - dones) * self.gamma * next_q_values
            
        current_q = self.q_net(states)
        current_q_action = current_q.gather(1, actions)
        
        bellman_loss = F.mse_loss(current_q_action, target_q)
        
        # 2. CQL Loss: Penalize OOD actions, reward dataset actions
        # cql_loss = logsumexp(Q_values) - mean(Q_dataset_actions)
        # logsumexp gives a smooth maximum over all possible actions
        logsumexp_q = torch.logsumexp(current_q, dim=1, keepdim=True)
        cql_loss = (logsumexp_q - current_q_action).mean()
        
        # 3. Combined Loss
        total_loss = bellman_loss + self.cql_weight * cql_loss
        
        self.optimizer.zero_grad()
        total_loss.backward()
        self.optimizer.step()
        
        # Soft update target network
        for param, target_param in zip(self.q_net.parameters(), self.target_net.parameters()):
            target_param.data.copy_(self.tau * param.data + (1 - self.tau) * target_param.data)
            
        return {
            'total_loss': total_loss.item(),
            'bellman_loss': bellman_loss.item(),
            'cql_loss': cql_loss.item(),
            'q_mean': current_q.mean().item()
        }

    def save(self, path):
        torch.save(self.q_net.state_dict(), path)
        print(f"Model saved to {path}")

    def load(self, path):
        self.q_net.load_state_dict(torch.load(path, map_location=self.device))
        self.target_net.load_state_dict(self.q_net.state_dict())
        print(f"Model loaded from {path}")

def train_offline(buffer_path='data/offline_buffer.pkl', 
                  batch_size=128, 
                  epochs=100, 
                  steps_per_epoch=1000):
    """Orchestrate the offline training loop."""
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Training Offline RL (CQL) on {device}...")
    
    with open(buffer_path, 'rb') as f:
        transitions = pickle.load(f)
    
    # Simple transition buffer
    states = torch.FloatTensor(np.array([t[0] for t in transitions])).to(device)
    actions = torch.LongTensor(np.array([t[1] for t in transitions])).to(device).unsqueeze(1)
    rewards = torch.FloatTensor(np.array([t[2] for t in transitions])).to(device).unsqueeze(1)
    next_states = torch.FloatTensor(np.array([t[3] for t in transitions])).to(device)
    dones = torch.FloatTensor(np.array([t[4] for t in transitions])).to(device).unsqueeze(1)
    
    agent = OfflineCQLAgent(device=device)
    
    n_transitions = len(transitions)
    
    for epoch in range(epochs):
        epoch_losses = []
        for _ in range(steps_per_epoch):
            # Sample batch
            indices = np.random.randint(0, n_transitions, batch_size)
            batch = (
                states[indices], actions[indices], rewards[indices],
                next_states[indices], dones[indices]
            )
            
            metrics = agent.train_step(batch)
            epoch_losses.append(metrics['total_loss'])
            
        print(f"Epoch {epoch+1}/{epochs} - Avg Loss: {np.mean(epoch_losses):.4f}")
        
        # Save checkpoint every 10 epochs
        if (epoch + 1) % 10 == 0:
            agent.save(f'data/cql_agent_epoch_{epoch+1}.pth')
            
    # Final save
    agent.save('data/cql_agent_final.pth')
    return agent

if __name__ == "__main__":
    train_offline()
