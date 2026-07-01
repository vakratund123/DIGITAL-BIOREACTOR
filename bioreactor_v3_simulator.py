"""
BioreactorV3Simulator - Mechanistic Hybrid Bioreactor Model

This simulator uses real fermentation kinetics equations:
- Monod growth model with substrate and oxygen limitation
- Luedeking-Piret product formation (growth + non-growth associated)
- kLa-based oxygen transfer with agitation/airflow dependence
- Yield-based substrate consumption
- Lactate inhibition of growth
- Stress-modified death rate

All state updates use Euler integration of ordinary differential equations.
Parameters are biologically plausible but tuned for RL learnability.

References:
- Monod J. (1949) - Growth kinetics
- Luedeking R. & Piret E. (1959) - Product formation
- Van't Riet K. (1979) - kLa estimation
"""

import numpy as np


class BioreactorV3Simulator:
    """
    Mechanistic stirred-tank bioreactor simulator.

    Uses ODE-based kinetics for cell growth, substrate consumption,
    product formation, and oxygen transfer.
    """

    # ================================================================
    # TIME MODEL
    # ================================================================
    STEP_MINUTES = 5       # One simulation step = 5 real minutes
    EPISODE_DAYS = 14      # 14-day fed-batch process
    MAX_STEPS = EPISODE_DAYS * 24 * 60 // STEP_MINUTES  # 4032 steps

    # ================================================================
    # KINETIC PARAMETERS (tuned for RL stability)
    # ================================================================
    MU_MAX     = 0.05     # Maximum specific growth rate (1/h)
    K_S        = 0.5      # Substrate saturation constant (g/L)
    K_O        = 10.0     # Oxygen saturation constant (% sat)
    K_D_BASE   = 0.005    # Base death rate constant (1/h)
    Y_XS       = 0.5      # Biomass yield on substrate (g_X / g_S)
    ALPHA      = 0.15     # Growth-associated product coeff (g_P / g_X)
    BETA       = 0.002    # Non-growth product coeff (g_P / g_X / h)
    Y_LS       = 0.3      # Lactate yield on substrate (g_L / g_S)
    K_L        = 3.0      # Lactate inhibition constant (g/L)
    KLA_BASE   = 50.0     # Base volumetric O2 transfer coeff (1/h)
    DO_SAT     = 100.0    # Dissolved oxygen saturation (% sat)
    Q_O        = 0.5      # Specific oxygen uptake rate (% / g / h)
    PH_OPT     = 7.0      # Optimal pH
    T_OPT      = 37.0     # Optimal temperature (C)

    # ================================================================
    # CONTROL ACTION RANGES
    # ================================================================
    CONTROL_RANGES = {
        'feed_rate':     (0.0, 1.5),    # g/L/h glucose feed
        'agitation':     (100, 400),     # RPM
        'airflow':       (0.5, 2.0),    # vvm
        'temperature':   (35.0, 39.0),  # Celsius setpoint
        'base_addition': (-0.1, 0.1),   # pH units / step
    }

    def __init__(self):
        """Initialize the V3 simulator."""
        self.reset()

    def reset(self):
        """
        Reset to initial fed-batch conditions.
        Returns initial state vector.
        """
        # --- Biomass ---
        self.X = 0.5              # Cell density (g/L)

        # --- Substrate ---
        self.S = 5.0              # Glucose (g/L)

        # --- Product ---
        self.P = 0.0              # Product concentration (g/L)

        # --- Dissolved Oxygen ---
        self.DO = 50.0            # % saturation

        # --- Environment ---
        self.pH = 7.0
        self.temperature = 37.0

        # --- Waste ---
        self.lactate = 0.5        # Lactate (g/L)

        # --- Stress ---
        self.stress = 10.0        # 0-100 scale

        # --- Operational setpoints ---
        self.feed_rate = 0.2      # g/L/h
        self.agitation = 200.0    # RPM
        self.airflow = 1.0        # vvm

        # --- Process phase ---
        self.process_phase = 0    # 0=growth, 1=production, 2=decline

        # --- Internal tracking ---
        self.current_step = 0
        self.mu = 0.0             # Current growth rate (for diagnostics)
        self.kLa = 0.0            # Current kLa
        self.OUR = 0.0            # Current O2 uptake rate

        # --- Cumulative metrics ---
        self.cumulative_feed = 0.0
        self.cumulative_energy = 0.0
        self.previous_X = self.X
        self.previous_P = self.P

        return self._get_state()

    # ================================================================
    # STATE VECTOR
    # ================================================================
    def _get_state(self):
        """
        Return normalized state vector for RL agent.
        10 dimensions, roughly scaled to [0, 1].
        """
        return np.array([
            self.X / 20.0,                      # Biomass (expect 0-20 g/L)
            self.S / 10.0,                       # Substrate (0-10 g/L)
            self.P / 10.0,                       # Product (0-10 g/L)
            self.DO / 100.0,                     # Dissolved O2 (0-100%)
            (self.pH - 6.5) / 1.5,               # pH centered
            (self.temperature - 35.0) / 4.0,     # Temp centered
            self.lactate / 5.0,                  # Lactate (0-5 g/L warning)
            self.stress / 100.0,                 # Stress (0-100)
            self.feed_rate / 1.5,                # Feed rate normalized
            self.process_phase / 2.0,            # Phase (0, 0.5, 1.0)
        ], dtype=np.float32)

    @property
    def state_size(self):
        return 10

    @property
    def action_size(self):
        return 27  # 3^3 simplified actions

    # ================================================================
    # CONTROL ACTIONS
    # ================================================================
    def _apply_controls(self, action):
        """
        Apply agent's control adjustments.

        Action is a tuple of 5 deltas:
        (d_feed, d_agitation, d_airflow, d_temperature, d_base)
        """
        d_feed, d_agit, d_air, d_temp, d_base = action

        self.feed_rate = np.clip(
            self.feed_rate + d_feed,
            *self.CONTROL_RANGES['feed_rate']
        )
        self.agitation = np.clip(
            self.agitation + d_agit,
            *self.CONTROL_RANGES['agitation']
        )
        self.airflow = np.clip(
            self.airflow + d_air,
            *self.CONTROL_RANGES['airflow']
        )
        # Temperature drifts toward setpoint
        temp_setpoint = np.clip(
            self.temperature + d_temp,
            *self.CONTROL_RANGES['temperature']
        )
        # Slow thermal response (jacket dynamics)
        self.temperature += (temp_setpoint - self.temperature) * 0.05

        # pH adjustment (acid/base pump)
        self.pH = np.clip(self.pH + d_base, 6.5, 7.8)

        # Track resource usage
        dt_h = self.STEP_MINUTES / 60.0
        self.cumulative_feed += self.feed_rate * dt_h
        self.cumulative_energy += (self.agitation / 400.0 + self.airflow)

    # ================================================================
    # KINETICS ENGINE
    # ================================================================
    def compute_rates(self):
        """
        Compute all kinetic rates from current state.

        Returns dict of rates for Euler integration.
        """
        dt_h = self.STEP_MINUTES / 60.0  # timestep in hours
        X = self.X
        S = self.S
        DO = self.DO
        L = self.lactate

        # --- 1. Monod growth rate with Lactate inhibition ---
        monod_substrate = S / (self.K_S + S)    # Substrate limitation
        monod_oxygen    = DO / (self.K_O + DO)  # Oxygen limitation
        lactate_inhib   = 1.0 / (1.0 + L / self.K_L)  # Lactate inhibition

        mu = self.MU_MAX * monod_substrate * monod_oxygen * lactate_inhib

        # --- Phase modifiers ---
        if self.process_phase == 0:
            mu *= 1.0         # Full growth in growth phase
        elif self.process_phase == 1:
            mu *= 0.6         # Reduced growth in production phase
        else:
            mu *= 0.2         # Minimal growth in decline

        # --- Stress reduces growth ---
        stress_factor = max(0, 1.0 - self.stress / 150.0)
        mu *= stress_factor

        self.mu = mu  # Store for diagnostics

        # --- 2. Death rate (stress + environment dependent) ---
        k_d = self.K_D_BASE
        # Stress-induced death
        k_d += (self.stress / 100.0) * 0.01
        # Temperature deviation death
        temp_dev = abs(self.temperature - self.T_OPT)
        if temp_dev > 1.0:
            k_d += temp_dev * 0.003
        # pH deviation death
        pH_dev = abs(self.pH - self.PH_OPT)
        if pH_dev > 0.3:
            k_d += pH_dev * 0.005
        # Decline phase accelerates death
        if self.process_phase == 2:
            k_d *= 2.0

        # --- 3. Biomass ODE: dX/dt = mu*X - k_d*X ---
        dX_dt = mu * X - k_d * X

        # --- 4. Substrate ODE: dS/dt = -(mu*X)/Y_xs + feed ---
        substrate_consumption = (mu * X) / self.Y_XS
        feed_term = self.feed_rate
        dS_dt = -substrate_consumption + feed_term

        # --- 5. Product ODE (Luedeking-Piret): dP/dt = alpha*mu*X + beta*X ---
        # In production phase, boost product formation
        alpha = self.ALPHA
        beta  = self.BETA
        if self.process_phase == 1:
            alpha *= 2.0   # Double growth-associated production
            beta  *= 3.0   # Triple non-growth production

        # pH effect on productivity
        pH_productivity = 1.0 if 6.8 <= self.pH <= 7.4 else 0.5
        r_p = (alpha * mu * X + beta * X) * pH_productivity
        dP_dt = r_p

        # --- 6. Oxygen transfer: dDO/dt = kLa*(DO_sat - DO) - OUR ---
        agit_factor = (self.agitation / 200.0) ** 0.4  # Power-law relationship
        air_factor  = (self.airflow / 1.0) ** 0.5
        kLa = self.KLA_BASE * agit_factor * air_factor
        self.kLa = kLa

        OUR = self.Q_O * X   # Oxygen uptake rate
        self.OUR = OUR

        dDO_dt = kLa * (self.DO_SAT - DO) / 100.0 - OUR

        # --- 7. Lactate ODE: dL/dt = Y_ls * mu * X - clearance ---
        lactate_production = self.Y_LS * mu * X
        lactate_clearance  = 0.01 * L   # Small natural clearance
        dL_dt = lactate_production - lactate_clearance

        return {
            'dX_dt': dX_dt,
            'dS_dt': dS_dt,
            'dP_dt': dP_dt,
            'dDO_dt': dDO_dt,
            'dL_dt': dL_dt,
            'mu': mu,
            'k_d': k_d,
            'kLa': kLa,
            'OUR': OUR,
            'r_p': r_p,
        }

    def update_states(self, rates):
        """
        Euler integration: apply rates to update state variables.
        Clamp all values to physical ranges.
        """
        dt_h = self.STEP_MINUTES / 60.0  # hours

        # --- Integrate ODEs ---
        self.X       += rates['dX_dt'] * dt_h
        self.S       += rates['dS_dt'] * dt_h
        self.P       += rates['dP_dt'] * dt_h
        self.DO      += rates['dDO_dt'] * dt_h
        self.lactate += rates['dL_dt'] * dt_h

        # --- Clamp to physical ranges ---
        self.X       = np.clip(self.X, 0.0, 30.0)
        self.S       = np.clip(self.S, 0.0, 20.0)
        self.P       = max(0.0, self.P)  # Product never decreases
        self.DO      = np.clip(self.DO, 0.0, 100.0)
        self.lactate = np.clip(self.lactate, 0.0, 10.0)
        self.pH      = np.clip(self.pH, 6.0, 8.0)
        self.temperature = np.clip(self.temperature, 30.0, 42.0)

    # ================================================================
    # STRESS COMPUTATION
    # ================================================================
    def _compute_stress(self):
        """
        Compute stress index based on environmental deviations.
        stress = w1*|pH - pH_opt| + w2*|T - T_opt| + w3*agitation_stress + w4*DO_stress
        """
        # Weights
        w_pH = 15.0
        w_temp = 10.0
        w_agit = 0.05
        w_DO = 0.3

        stress_sources = 0.0

        # pH deviation stress
        stress_sources += w_pH * abs(self.pH - self.PH_OPT)

        # Temperature deviation stress
        stress_sources += w_temp * abs(self.temperature - self.T_OPT)

        # High agitation shear stress
        if self.agitation > 300:
            stress_sources += w_agit * (self.agitation - 300)

        # Low DO stress (hypoxia)
        if self.DO < 30:
            stress_sources += w_DO * (30 - self.DO)

        # Blend: 90% previous + 10% new (smooth transitions)
        self.stress = 0.9 * self.stress + 0.1 * stress_sources

        # Natural recovery
        dt_h = self.STEP_MINUTES / 60.0
        self.stress -= 0.5 * dt_h

        self.stress = np.clip(self.stress, 0.0, 100.0)

    # ================================================================
    # PHASE DETECTION
    # ================================================================
    def _update_phase(self):
        """Detect process phase based on time and conditions."""
        day = (self.current_step * self.STEP_MINUTES) / (60 * 24)

        if day < 4:
            self.process_phase = 0   # Growth
        elif day < 11:
            self.process_phase = 1   # Production
        else:
            self.process_phase = 2   # Decline

    # ================================================================
    # MAIN STEP FUNCTION
    # ================================================================
    def step(self, action):
        """
        Execute one simulation timestep.

        Args:
            action: Tuple of 5 control deltas
                    (d_feed, d_agit, d_air, d_temp, d_base)

        Returns:
            state, reward, done, info
        """
        from reward_v3 import calculate_reward_v3

        # Store previous values
        self.previous_X = self.X
        self.previous_P = self.P

        # 1. Apply control actions
        self._apply_controls(action)

        # 2. Update process phase
        self._update_phase()

        # 3. Compute kinetic rates
        rates = self.compute_rates()

        # 4. Euler integration
        self.update_states(rates)

        # 5. Compute stress
        self._compute_stress()

        # 6. Increment step
        self.current_step += 1

        # 7. Check termination
        done = False
        terminal_death = False

        if self.X < 0.01:  # Culture dead
            done = True
            terminal_death = True
        elif self.current_step >= self.MAX_STEPS:
            done = True

        # 8. Calculate reward
        reward = calculate_reward_v3(
            X=self.X,
            previous_X=self.previous_X,
            P=self.P,
            previous_P=self.previous_P,
            S=self.S,
            DO=self.DO,
            stress=self.stress,
            lactate=self.lactate,
            pH=self.pH,
            process_phase=self.process_phase,
            feed_rate=self.feed_rate,
            agitation=self.agitation,
            terminal_death=terminal_death,
        )

        # 9. Build state and info
        next_state = self._get_state()

        info = {
            'step': self.current_step,
            'day': (self.current_step * self.STEP_MINUTES) / (60 * 24),
            'X': self.X,
            'S': self.S,
            'P': self.P,
            'DO': self.DO,
            'pH': self.pH,
            'temperature': self.temperature,
            'lactate': self.lactate,
            'stress': self.stress,
            'phase': self.process_phase,
            'mu': self.mu,
            'kLa': self.kLa,
            'OUR': self.OUR,
            'terminal_death': terminal_death,
            'cumulative_feed': self.cumulative_feed,
            'cumulative_energy': self.cumulative_energy,
        }

        return next_state, reward, done, info


# ================================================================
# STANDALONE TEST
# ================================================================
if __name__ == "__main__":
    print("Testing BioreactorV3Simulator (Mechanistic)...")

    env = BioreactorV3Simulator()
    state = env.reset()

    print(f"State size: {env.state_size}")
    print(f"Max steps: {env.MAX_STEPS} ({env.EPISODE_DAYS} days)")
    print(f"Initial X={env.X:.2f}, S={env.S:.2f}, DO={env.DO:.1f}")
    print()

    # Run with neutral action
    neutral = (0, 0, 0, 0, 0)
    for i in range(20):
        state, reward, done, info = env.step(neutral)
        if (i + 1) % 5 == 0:
            print(f"Step {i+1}: X={info['X']:.3f}, S={info['S']:.3f}, "
                  f"P={info['P']:.4f}, DO={info['DO']:.1f}, "
                  f"mu={info['mu']:.4f}, reward={reward:.2f}")

    print("\nV3 Simulator test passed!")
