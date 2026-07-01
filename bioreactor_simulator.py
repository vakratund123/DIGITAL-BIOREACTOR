"""
BioreactorSimulator - The Game World

This module defines the bioreactor environment where cells live and produce.
The simulator maintains state variables and applies simple deterministic rules
to update the state based on agent actions.

State Variables (all floats):
- cell_health: How healthy the cells are (0-100, dies at 0)
- cell_count: Number of cells in the reactor
- production_rate: How much product cells are making
- oxygen_level: Oxygen in the reactor (0-100)
- food_level: Nutrients available (0-100)
- mixing_speed: How fast the mixer runs (0-100)
- stress_level: How stressed the cells are (0-100)

Actions:
- Tuple of (delta_oxygen, delta_food, delta_mixing)
- Each delta is typically -5, 0, or +5
"""

import numpy as np
from reward import calculate_reward


class BioreactorSimulator:
    """
    The game world - a simulated bioreactor containing cells.
    
    The agent interacts with this environment by adjusting oxygen, food,
    and mixing levels. The environment responds according to simple rules
    that determine cell health, stress, and production.
    """
    
    # Episode settings
    MAX_STEPS = 1440  # 24 hours * 60 minutes = 1440 steps
    
    def __init__(self):
        """Initialize the simulator."""
        self.reset()
    
    def reset(self):
        """
        Reset the environment to initial conditions.
        Called at the start of each episode.
        
        Returns:
            numpy array: The initial state vector
        """
        # Core state variables - starting values
        self.cell_health = 80.0
        self.cell_count = 1_000_000.0
        self.production_rate = 10.0
        self.oxygen_level = 50.0
        self.food_level = 50.0
        self.mixing_speed = 40.0
        self.stress_level = 10.0
        
        # Track previous production for reward calculation
        self.previous_production = self.production_rate
        
        # Step counter
        self.current_step = 0
        
        return self._get_state()
    
    def _get_state(self):
        """
        Package current state into a numpy array.
        This is what the agent observes.
        
        Returns:
            numpy array: [cell_health, cell_count, production_rate, 
                         oxygen_level, food_level, mixing_speed, stress_level]
        """
        return np.array([
            self.cell_health,
            self.cell_count,
            self.production_rate,
            self.oxygen_level,
            self.food_level,
            self.mixing_speed,
            self.stress_level
        ], dtype=np.float32)
    
    def _clamp(self, value, min_val=0.0, max_val=100.0):
        """Keep a value within bounds."""
        return max(min_val, min(max_val, value))
    
    def _apply_environment_rules(self):
        """
        Apply the game's physics rules.
        These rules are simple and deterministic - not biologically accurate.
        They just need to be consistent so the agent can learn patterns.
        """
        
        # === OXYGEN EFFECTS ===
        # Low oxygen hurts cells (but not too fast)
        if self.oxygen_level < 40:
            oxygen_deficit = (40 - self.oxygen_level) / 40  # 0 to 1
            self.cell_health -= 0.5 * oxygen_deficit  # Reduced from 2.0
        
        # High oxygen causes stress
        if self.oxygen_level > 80:
            oxygen_excess = (self.oxygen_level - 80) / 20  # 0 to 1
            self.stress_level += 0.5 * oxygen_excess  # Reduced from 1.5
        
        # Balanced oxygen helps production
        if 40 <= self.oxygen_level <= 80:
            # Bonus peaks at 60 (middle of range)
            balance_bonus = 1 - abs(self.oxygen_level - 60) / 20
            self.production_rate += 0.5 * balance_bonus
        
        # === FOOD EFFECTS ===
        # Low food kills production
        if self.food_level < 30:
            food_deficit = (30 - self.food_level) / 30  # 0 to 1
            self.production_rate -= 1.0 * food_deficit
        
        # Excess food causes stress (waste buildup)
        if self.food_level > 70:
            food_excess = (self.food_level - 70) / 30  # 0 to 1
            self.stress_level += 1.0 * food_excess
        
        # === MIXING EFFECTS ===
        # High mixing stresses cells (shear force)
        if self.mixing_speed > 70:
            mixing_excess = (self.mixing_speed - 70) / 30  # 0 to 1
            self.stress_level += 0.5 * mixing_excess  # Reduced from 1.5
        
        # Moderate mixing helps oxygen distribution
        if 30 <= self.mixing_speed <= 60:
            # Slightly boost effective oxygen if mixing is good
            # (simulated by reducing oxygen consumption penalty)
            if self.oxygen_level < 50:
                self.oxygen_level += 0.5  # Mixing helps distribute oxygen
        
        # === STRESS EFFECTS ===
        # High stress damages health
        if self.stress_level > 60:
            stress_damage = (self.stress_level - 60) / 40  # 0 to 1
            self.cell_health -= 0.5 * stress_damage  # Reduced from 2.0
        
        # Low stress allows recovery
        if self.stress_level < 30:
            recovery_rate = (30 - self.stress_level) / 30  # 0 to 1
            self.cell_health += 0.5 * recovery_rate
        
        # Natural stress decay (cells adapt)
        self.stress_level -= 0.3
        
        # === PRODUCTION CALCULATION ===
        # Production depends on health and conditions
        health_factor = self.cell_health / 100.0
        
        # Base production rate influenced by cell health
        base_production = 10.0 * health_factor
        
        # Conditions modifier (oxygen and food balance)
        oxygen_ok = 40 <= self.oxygen_level <= 80
        food_ok = 30 <= self.food_level <= 70
        
        conditions_bonus = 0.0
        if oxygen_ok:
            conditions_bonus += 0.3
        if food_ok:
            conditions_bonus += 0.3
        
        # Apply conditions to production
        self.production_rate = base_production * (1.0 + conditions_bonus)
        
        # === CELL COUNT ===
        # Cells die if unhealthy, multiply if healthy
        if self.cell_health > 60:
            # Slow growth when healthy
            growth_rate = (self.cell_health - 60) / 400  # Max ~0.1% per step
            self.cell_count *= (1.0 + growth_rate)
        elif self.cell_health < 40:
            # Die off when unhealthy
            death_rate = (40 - self.cell_health) / 400
            self.cell_count *= (1.0 - death_rate)
        
        # Cap cell count to prevent overflow
        self.cell_count = min(self.cell_count, 1e12)
        
        # === RESOURCE CONSUMPTION ===
        # Cells consume oxygen and food each step (reduced rates)
        consumption_rate = self.cell_count / 1_000_000  # Normalized by initial count
        self.oxygen_level -= 0.15 * consumption_rate  # Reduced from 0.5
        self.food_level -= 0.1 * consumption_rate  # Reduced from 0.3
        
        # === CLAMP ALL VALUES ===
        self.cell_health = self._clamp(self.cell_health)
        self.cell_count = max(0, self.cell_count)  # Can't go negative
        self.production_rate = max(0, self.production_rate)
        self.oxygen_level = self._clamp(self.oxygen_level)
        self.food_level = self._clamp(self.food_level)
        self.mixing_speed = self._clamp(self.mixing_speed)
        self.stress_level = self._clamp(self.stress_level)
    
    def step(self, action):
        """
        Execute one time step in the environment.
        
        Args:
            action: Tuple of (delta_oxygen, delta_food, delta_mixing)
                   Each value is typically -5, 0, or +5
        
        Returns:
            next_state: numpy array of the new state
            reward: float, the reward for this step
            done: bool, True if episode ended (cells died or max steps)
            info: dict with additional information
        """
        # Unpack action
        delta_oxygen, delta_food, delta_mixing = action
        
        # Apply agent's control actions
        self.oxygen_level = self._clamp(self.oxygen_level + delta_oxygen)
        self.food_level = self._clamp(self.food_level + delta_food)
        self.mixing_speed = self._clamp(self.mixing_speed + delta_mixing)
        
        # Store previous production for reward calculation
        self.previous_production = self.production_rate
        
        # Apply environment physics
        self._apply_environment_rules()
        
        # Increment step counter
        self.current_step += 1
        
        # Check if episode is done
        done = False
        terminal_death = False
        
        if self.cell_health <= 0:
            done = True
            terminal_death = True
        elif self.current_step >= self.MAX_STEPS:
            done = True
        
        # Calculate reward
        reward = calculate_reward(
            cell_health=self.cell_health,
            production_rate=self.production_rate,
            previous_production=self.previous_production,
            stress_level=self.stress_level,
            terminal_death=terminal_death
        )
        
        # Get new state
        next_state = self._get_state()
        
        # Additional info for logging
        info = {
            'step': self.current_step,
            'cell_health': self.cell_health,
            'production_rate': self.production_rate,
            'stress_level': self.stress_level,
            'terminal_death': terminal_death
        }
        
        return next_state, reward, done, info


# Quick test if run directly
if __name__ == "__main__":
    print("Testing BioreactorSimulator...")
    
    env = BioreactorSimulator()
    state = env.reset()
    
    print(f"Initial state: {state}")
    print(f"State shape: {state.shape}")
    
    # Test a few steps with no action
    total_reward = 0
    for i in range(10):
        next_state, reward, done, info = env.step((0, 0, 0))
        total_reward += reward
        print(f"Step {i+1}: reward={reward:.2f}, health={info['cell_health']:.1f}, "
              f"production={info['production_rate']:.2f}, stress={info['stress_level']:.1f}")
        if done:
            break
    
    print(f"\nTotal reward after 10 steps: {total_reward:.2f}")
    print("Test passed!")
