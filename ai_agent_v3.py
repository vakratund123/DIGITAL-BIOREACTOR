"""
AI Agent V3 - Double DQN for Mechanistic Bioreactor

Double DQN with:
- 10 state inputs (mechanistic state vector)
- 27 discrete actions (3 key controls x 3 options)
- Huber loss + gradient clipping
- Reward clipping for stability
- GPU-ready
"""

import numpy as np
import random
from collections import deque
import torch
import torch.nn as nn
import torch.optim as optim


class DQN(nn.Module):
    """State (10) -> 128 -> 128 -> Actions (27)"""

    def __init__(self, state_size=10, action_size=27, hidden_size=128):
        super(DQN, self).__init__()
        self.network = nn.Sequential(
            nn.Linear(state_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, action_size),
        )

    def forward(self, x):
        return self.network(x)


class ReplayBuffer:
    """Experience replay for stable DQN training."""

    def __init__(self, capacity=100000):
        self.buffer = deque(maxlen=capacity)

    def push(self, state, action, reward, next_state, done):
        self.buffer.append((state, action, reward, next_state, done))

    def sample(self, batch_size):
        batch = random.sample(self.buffer, batch_size)
        s, a, r, ns, d = zip(*batch)
        return (np.array(s), np.array(a), np.array(r),
                np.array(ns), np.array(d))

    def __len__(self):
        return len(self.buffer)


class DQNAgentV3:
    """
    Double DQN agent for V3 mechanistic bioreactor.

    Simplified action space (27):
    3 controls x 3 options each: feed, airflow, pH
    """

    # 27 actions: feed(-0.05,0,+0.05) x airflow(-0.05,0,+0.05) x pH(-0.03,0,+0.03)
    ACTION_SPACE = []
    for f in [-1, 0, 1]:
        for a in [-1, 0, 1]:
            for p in [-1, 0, 1]:
                ACTION_SPACE.append((
                    f * 0.05,   # feed_rate delta
                    0,          # agitation (auto from baseline)
                    a * 0.05,   # airflow delta
                    0,          # temperature (auto)
                    p * 0.03,   # base_addition delta
                ))

    def __init__(self, state_size=10, action_size=27,
                 lr=3e-4, gamma=0.99,
                 eps_start=1.0, eps_end=0.05, eps_decay=0.997,
                 buffer_size=100000, batch_size=128,
                 target_update=500, device='cpu'):

        self.state_size = state_size
        self.action_size = action_size
        self.gamma = gamma
        self.batch_size = batch_size
        self.target_update = target_update

        self.epsilon = eps_start
        self.eps_end = eps_end
        self.eps_decay = eps_decay

        self.device = torch.device(device)

        self.policy_net = DQN(state_size, action_size).to(self.device)
        self.target_net = DQN(state_size, action_size).to(self.device)
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()

        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=lr)
        self.memory = ReplayBuffer(buffer_size)

        self.steps = 0
        self.episodes = 0
        self.name = "Double DQN V3"

    def get_action(self, state, training=True):
        if training and random.random() < self.epsilon:
            idx = random.randint(0, self.action_size - 1)
        else:
            with torch.no_grad():
                t = torch.FloatTensor(state).unsqueeze(0).to(self.device)
                idx = self.policy_net(t).argmax(dim=1).item()
        return self.ACTION_SPACE[idx], idx

    def store(self, state, action_idx, reward, next_state, done):
        clipped = max(-10, min(10, reward))
        self.memory.push(state, action_idx, clipped, next_state, done)

    def train_step(self):
        if len(self.memory) < self.batch_size:
            return 0.0

        s, a, r, ns, d = self.memory.sample(self.batch_size)

        s  = torch.FloatTensor(s).to(self.device)
        a  = torch.LongTensor(a).to(self.device)
        r  = torch.FloatTensor(r).to(self.device)
        ns = torch.FloatTensor(ns).to(self.device)
        d  = torch.FloatTensor(d).to(self.device)

        current_q = self.policy_net(s).gather(1, a.unsqueeze(1))

        # Double DQN: policy selects, target evaluates
        with torch.no_grad():
            best_a = self.policy_net(ns).argmax(dim=1).unsqueeze(1)
            next_q = self.target_net(ns).gather(1, best_a).squeeze(1)
            target_q = r + self.gamma * next_q * (1 - d)

        loss = nn.SmoothL1Loss()(current_q.squeeze(), target_q)

        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.policy_net.parameters(), 10.0)
        self.optimizer.step()

        self.steps += 1
        if self.steps % self.target_update == 0:
            self.target_net.load_state_dict(self.policy_net.state_dict())

        return loss.item()

    def end_episode(self):
        self.episodes += 1
        self.epsilon = max(self.eps_end, self.epsilon * self.eps_decay)

    def save(self, path):
        torch.save({
            'policy': self.policy_net.state_dict(),
            'target': self.target_net.state_dict(),
            'optim':  self.optimizer.state_dict(),
            'eps':    self.epsilon,
            'eps_n':  self.episodes,
            'steps':  self.steps,
        }, path)
        print(f"Agent saved to {path}")

    def load(self, path):
        ckpt = torch.load(path, map_location=self.device)
        self.policy_net.load_state_dict(ckpt['policy'])
        self.target_net.load_state_dict(ckpt['target'])
        self.optimizer.load_state_dict(ckpt['optim'])
        self.epsilon = ckpt['eps']
        self.episodes = ckpt['eps_n']
        self.steps = ckpt['steps']
        print(f"Agent loaded from {path}")


def run_agent_v3_episode(env, agent, training=True, train_every=4, shield=None, logger=None):
    """Run one episode with DQN agent."""
    state = env.reset()
    total_reward = 0.0
    total_loss = 0.0
    train_count = 0

    done = False
    while not done:
        action, idx = agent.get_action(state, training=training)
        
        # --- PHASE 5: SAFETY SHIELD ---
        final_action = action
        if shield:
            # We pass q_values if available (for breakthroughs)
            q_values = None
            if not training: # Only breakthrough in evaluation/shadow mode
                 with torch.no_grad():
                     t = torch.FloatTensor(state).unsqueeze(0).to(agent.device)
                     q_values = agent.policy_net(t)
            
            final_action, status, reason = shield.validate_action(state, action, idx, q_values)
            
            if logger:
                logger.log_event(env.current_step, state, action, final_action, status, reason)
        
        next_state, reward, done, info = env.step(final_action)

        if training:
            agent.store(state, idx, reward, next_state, done)
            if env.current_step % train_every == 0:
                loss = agent.train_step()
                total_loss += loss
                train_count += 1

        total_reward += reward
        state = next_state

    if training:
        agent.end_episode()

    return {
        'total_reward': total_reward,
        'final_product': info['P'],
        'final_X': info['X'],
        'survival_steps': info['step'],
        'terminal_death': info['terminal_death'],
        'cumulative_feed': info['cumulative_feed'],
        'cumulative_energy': info['cumulative_energy'],
        'avg_loss': total_loss / max(1, train_count),
    }


if __name__ == "__main__":
    from bioreactor_v3_simulator import BioreactorV3Simulator

    print(f"V3 DQN Agent: {len(DQNAgentV3.ACTION_SPACE)} actions")
    env = BioreactorV3Simulator()
    agent = DQNAgentV3(device='cpu')

    for ep in range(3):
        stats = run_agent_v3_episode(env, agent)
        print(f"Ep {ep+1}: reward={stats['total_reward']:.1f}, "
              f"product={stats['final_product']:.3f}, eps={agent.epsilon:.3f}")

    print("V3 Agent test passed!")
