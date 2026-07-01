"""
BioreactorV2Simulator - Realistic Stirred-Tank Bioreactor Simulation

This module simulates a stirred-tank bioreactor with realistic state variables
and process dynamics. It models cell growth, metabolism, and environmental
conditions that an AI agent must learn to control.

NOT biologically exact - but directionally correct for learning control strategies.

State Variables (12 total):
- Cell: viable_cell_density, growth_rate, death_rate, product_concentration
- Environment: temperature, pH, dissolved_oxygen, CO2
- Nutrients: glucose, lactate
- Operational: stress_level, process_phase

Process Phases:
- 0 = Growth phase (cells multiply, low product)
- 1 = Production phase (stable VCD, high product)
- 2 = Decline phase (VCD drops, harvest soon)

Control Actions (6 knobs):
- air_flow_rate, O2_enrichment, agitator_RPM
- glucose_feed_rate, acid_base_addition, temperature_setpoint
"""

import numpy as np
from reward_v2 import calculate_reward_v2


class BioreactorV2Simulator:
    """
    Realistic stirred-tank bioreactor simulation.
    
    Models a 14-day batch/fed-batch process with:
    - Cell growth and death dynamics
    - Nutrient consumption and waste production
    - Environmental control (temp, pH, DO)
    - Process phase transitions
    """
    
    # Time model
    STEP_MINUTES = 5  # One step = 5 minutes
    EPISODE_DAYS = 14
    MAX_STEPS = EPISODE_DAYS * 24 * 60 // STEP_MINUTES  # 4032 steps
    
    # Control ranges (safe operating limits)
    CONTROL_RANGES = {
        'air_flow_rate': (0.5, 2.0),      # vvm (volume per volume per minute)
        'O2_enrichment': (21, 60),         # % O2 in sparge gas
        'agitator_RPM': (100, 400),        # RPM
        'glucose_feed_rate': (0, 1.0),     # g/L/h
        'acid_base_addition': (-0.1, 0.1), # pH units adjustment
        'temperature_setpoint': (35, 39),  # Celsius
    }
    
    def __init__(self):
        """Initialize the V2 simulator."""
        self.reset()
    
    def reset(self):
        """
        Reset environment to initial fed-batch conditions.
        Returns initial state vector.
        """
        # === CELL STATE ===
        self.viable_cell_density = 0.5  # cells/mL (x10^6)
        self.growth_rate = 0.03         # per hour
        self.death_rate = 0.005         # per hour
        self.product_concentration = 0.0 # g/L (e.g., antibody titer)
        
        # === ENVIRONMENT STATE ===
        self.temperature = 37.0         # Celsius
        self.pH = 7.0                   # pH units
        self.dissolved_oxygen = 50.0    # % saturation
        self.CO2 = 5.0                  # % in headspace
        
        # === NUTRIENT STATE ===
        self.glucose = 5.0              # g/L
        self.lactate = 0.5              # g/L (waste)
        
        # === OPERATIONAL STATE ===
        self.stress_level = 10.0        # 0-100 scale
        self.process_phase = 0          # 0=growth, 1=production, 2=decline
        
        # === CONTROL SETPOINTS (starting values) ===
        self.air_flow_rate = 1.0
        self.O2_enrichment = 30.0
        self.agitator_RPM = 200.0
        self.glucose_feed_rate = 0.2
        self.temperature_setpoint = 37.0
        
        # === TRACKING ===
        self.current_step = 0
        self.previous_product = 0.0
        self.previous_VCD = self.viable_cell_density
        self.cumulative_feed = 0.0
        self.cumulative_energy = 0.0
        
        return self._get_state()
    
    def _get_state(self):
        """
        Package state into observation vector for agent.
        Normalized to roughly 0-1 range for neural network input.
        """
        return np.array([
            self.viable_cell_density / 20.0,      # Normalize by max expected VCD
            self.growth_rate / 0.1,               # Normalize by max growth
            self.death_rate / 0.05,               # Normalize by max death
            self.product_concentration / 10.0,    # Normalize by target titer
            (self.temperature - 35) / 5.0,        # Normalize around 37C
            (self.pH - 6.5) / 1.0,                # Normalize around 7.0
            self.dissolved_oxygen / 100.0,        # Already 0-100
            self.CO2 / 20.0,                      # Normalize by max
            self.glucose / 10.0,                  # Normalize by max
            self.lactate / 5.0,                   # Normalize by concerning level
            self.stress_level / 100.0,            # Already 0-100
            self.process_phase / 2.0,             # 0, 0.5, or 1.0
        ], dtype=np.float32)
    
    def _clamp(self, value, min_val, max_val):
        """Clamp value to range."""
        return max(min_val, min(max_val, value))
    
    def _apply_control_actions(self, action):
        """
        Apply agent's control adjustments.
        
        Action is tuple of 6 deltas:
        (d_airflow, d_O2, d_RPM, d_feed, d_pH, d_temp)
        """
        d_airflow, d_O2, d_RPM, d_feed, d_pH, d_temp = action
        
        # Apply deltas and clamp to safe ranges
        self.air_flow_rate = self._clamp(
            self.air_flow_rate + d_airflow * 0.1,
            *self.CONTROL_RANGES['air_flow_rate']
        )
        self.O2_enrichment = self._clamp(
            self.O2_enrichment + d_O2 * 2.0,
            *self.CONTROL_RANGES['O2_enrichment']
        )
        self.agitator_RPM = self._clamp(
            self.agitator_RPM + d_RPM,
            *self.CONTROL_RANGES['agitator_RPM']
        )
        self.glucose_feed_rate = self._clamp(
            self.glucose_feed_rate + d_feed,
            *self.CONTROL_RANGES['glucose_feed_rate']
        )
        self.temperature_setpoint = self._clamp(
            self.temperature_setpoint + d_temp,
            *self.CONTROL_RANGES['temperature_setpoint']
        )
        
        # pH adjustment is direct (simulates acid/base pump)
        self.pH = self._clamp(self.pH + d_pH, 6.5, 7.8)
        
        # Track resource usage
        self.cumulative_feed += self.glucose_feed_rate * (self.STEP_MINUTES / 60)
        self.cumulative_energy += (self.agitator_RPM / 400 + self.air_flow_rate)
    
    def _update_process_phase(self):
        """
        Transition between process phases based on time and conditions.
        
        - Growth (0): First 4 days, focus on building VCD
        - Production (1): Days 4-11, focus on product formation
        - Decline (2): Days 11+, declining VCD, prepare for harvest
        """
        day = (self.current_step * self.STEP_MINUTES) / (60 * 24)
        
        if day < 4:
            self.process_phase = 0  # Growth
        elif day < 11:
            self.process_phase = 1  # Production
        else:
            self.process_phase = 2  # Decline
    
    def _apply_process_dynamics(self):
        """
        Apply bioreactor process rules.
        These are simplified but directionally correct.
        """
        dt = self.STEP_MINUTES / 60.0  # Convert to hours for rate calculations
        
        # === UPDATE GROWTH RATE ===
        # Base growth depends on phase
        if self.process_phase == 0:
            base_growth = 0.04  # High in growth phase
        elif self.process_phase == 1:
            base_growth = 0.02  # Lower in production phase
        else:
            base_growth = 0.005  # Minimal in decline
        
        # Growth factors
        glucose_factor = min(1.0, self.glucose / 2.0)  # Needs glucose > 2 g/L
        DO_factor = min(1.0, self.dissolved_oxygen / 30.0)  # Needs DO > 30%
        lactate_inhibition = max(0, 1 - self.lactate / 4.0)  # High lactate inhibits
        
        self.growth_rate = base_growth * glucose_factor * DO_factor * lactate_inhibition
        self.growth_rate = max(0, self.growth_rate)
        
        # === UPDATE DEATH RATE ===
        base_death = 0.003
        
        # Death factors
        stress_death = (self.stress_level / 100) * 0.02
        pH_deviation = abs(self.pH - 7.1)
        pH_death = pH_deviation * 0.01 if pH_deviation > 0.3 else 0
        temp_deviation = abs(self.temperature - 37)
        temp_death = temp_deviation * 0.005 if temp_deviation > 1 else 0
        lactate_death = max(0, (self.lactate - 3) * 0.005)  # Toxic above 3 g/L
        
        # Decline phase accelerates death
        if self.process_phase == 2:
            base_death *= 2
        
        self.death_rate = base_death + stress_death + pH_death + temp_death + lactate_death
        self.death_rate = self._clamp(self.death_rate, 0, 0.1)
        
        # === UPDATE VCD ===
        net_growth = self.growth_rate - self.death_rate
        self.viable_cell_density *= (1 + net_growth * dt)
        self.viable_cell_density = max(0, self.viable_cell_density)
        
        # Cap VCD at realistic maximum
        self.viable_cell_density = min(self.viable_cell_density, 25.0)
        
        # === METABOLISM ===
        # Glucose consumption (proportional to VCD and growth)
        glucose_consumption = self.viable_cell_density * self.growth_rate * 0.5 * dt
        glucose_feed = self.glucose_feed_rate * dt
        self.glucose = self._clamp(self.glucose - glucose_consumption + glucose_feed, 0, 15)
        
        # Lactate production (metabolic waste)
        lactate_production = self.viable_cell_density * 0.02 * dt
        lactate_clearance = 0.01 * self.lactate * dt  # Some natural clearance
        self.lactate = self._clamp(self.lactate + lactate_production - lactate_clearance, 0, 8)
        
        # === PRODUCT FORMATION ===
        # Product mainly in production phase, depends on VCD and conditions
        if self.process_phase == 1:
            productivity = 0.02  # High in production phase
        elif self.process_phase == 0:
            productivity = 0.005  # Low in growth phase
        else:
            productivity = 0.01  # Medium in decline (cells still producing)
        
        # Product formation
        pH_productivity = 1.0 if 6.8 <= self.pH <= 7.4 else 0.5
        product_increase = self.viable_cell_density * productivity * pH_productivity * dt
        self.product_concentration += product_increase
        
        # === DISSOLVED OXYGEN ===
        # DO depends on air flow, O2 enrichment, agitation, and consumption
        O2_supply = (self.air_flow_rate * (self.O2_enrichment / 21) * 
                     (self.agitator_RPM / 200) * 2.0)
        O2_consumption = self.viable_cell_density * self.growth_rate * 5.0
        DO_change = (O2_supply - O2_consumption) * dt
        self.dissolved_oxygen = self._clamp(self.dissolved_oxygen + DO_change, 0, 100)
        
        # === CO2 ===
        # CO2 produced by metabolism, stripped by air
        CO2_production = self.viable_cell_density * 0.1 * dt
        CO2_stripping = self.air_flow_rate * 0.5 * dt
        self.CO2 = self._clamp(self.CO2 + CO2_production - CO2_stripping, 0, 20)
        
        # === TEMPERATURE ===
        # Temperature drifts toward setpoint (simulates jacket control)
        temp_diff = self.temperature_setpoint - self.temperature
        self.temperature += temp_diff * 0.1 * dt  # Slow response
        
        # Metabolic heat generation (small effect)
        metabolic_heat = self.viable_cell_density * 0.01 * dt
        self.temperature += metabolic_heat
        self.temperature = self._clamp(self.temperature, 30, 42)
        
        # === STRESS LEVEL ===
        # Stress from various sources
        stress_sources = 0
        
        # Low DO stress
        if self.dissolved_oxygen < 30:
            stress_sources += (30 - self.dissolved_oxygen) * 0.1
        
        # High agitation stress (shear)
        if self.agitator_RPM > 300:
            stress_sources += (self.agitator_RPM - 300) * 0.02
        
        # pH stress
        if abs(self.pH - 7.0) > 0.3:
            stress_sources += abs(self.pH - 7.0) * 5
        
        # Temperature stress
        if abs(self.temperature - 37) > 1:
            stress_sources += abs(self.temperature - 37) * 3
        
        # Natural stress recovery
        stress_recovery = 2.0 * dt
        
        self.stress_level += (stress_sources - stress_recovery) * dt
        self.stress_level = self._clamp(self.stress_level, 0, 100)
    
    def step(self, action):
        """
        Execute one time step.
        
        Args:
            action: Tuple of 6 control deltas
        
        Returns:
            next_state, reward, done, info
        """
        # Store previous values for reward calculation
        self.previous_product = self.product_concentration
        self.previous_VCD = self.viable_cell_density
        
        # Apply control actions
        self._apply_control_actions(action)
        
        # Update process phase
        self._update_process_phase()
        
        # Apply process dynamics
        self._apply_process_dynamics()
        
        # Increment step
        self.current_step += 1
        
        # Check termination
        done = False
        terminal_death = False
        
        if self.viable_cell_density <= 0.01:  # Essentially dead
            done = True
            terminal_death = True
        elif self.current_step >= self.MAX_STEPS:
            done = True
        
        # Calculate reward
        reward = calculate_reward_v2(
            VCD=self.viable_cell_density,
            previous_VCD=self.previous_VCD,
            product=self.product_concentration,
            previous_product=self.previous_product,
            stress=self.stress_level,
            lactate=self.lactate,
            process_phase=self.process_phase,
            glucose_feed=self.glucose_feed_rate,
            agitator_RPM=self.agitator_RPM,
            air_flow=self.air_flow_rate,
            pH=self.pH,
            terminal_death=terminal_death
        )
        
        # Get next state
        next_state = self._get_state()
        
        # Info for logging
        info = {
            'step': self.current_step,
            'day': (self.current_step * self.STEP_MINUTES) / (60 * 24),
            'VCD': self.viable_cell_density,
            'product': self.product_concentration,
            'glucose': self.glucose,
            'lactate': self.lactate,
            'DO': self.dissolved_oxygen,
            'pH': self.pH,
            'stress': self.stress_level,
            'phase': self.process_phase,
            'terminal_death': terminal_death,
            'cumulative_feed': self.cumulative_feed,
            'cumulative_energy': self.cumulative_energy,
        }
        
        return next_state, reward, done, info
    
    @property
    def state_size(self):
        """Size of state vector."""
        return 12
    
    @property
    def action_size(self):
        """Number of discrete actions (3^3 = 27 for simplified agent)."""
        return 27


# Test if run directly
if __name__ == "__main__":
    print("Testing BioreactorV2Simulator...")
    
    env = BioreactorV2Simulator()
    state = env.reset()
    
    print(f"State size: {len(state)}")
    print(f"Max steps: {env.MAX_STEPS}")
    print(f"Initial state: {state}")
    
    # Run a few steps with neutral action
    neutral_action = (0, 0, 0, 0, 0, 0)
    for i in range(10):
        state, reward, done, info = env.step(neutral_action)
        print(f"Step {i+1}: VCD={info['VCD']:.3f}, product={info['product']:.3f}, "
              f"reward={reward:.2f}")
    
    print("\nSimulator test passed!")
