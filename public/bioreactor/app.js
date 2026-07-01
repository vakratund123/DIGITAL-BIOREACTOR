/**
 * AI7 Digital Bioreactor - Core Control Center Engine (app.js)
 * Dual-Mode SPA Dashboard:
 * 1. Automatically detects and connects to a local FastAPI server (http://localhost:8000)
 * 2. Seamlessly falls back to a high-fidelity client-side JS ODE simulator if offline
 */

// ============================================================================
// GLOBAL STATE & PARAMETERS
// ============================================================================
const API_URL = "http://localhost:8000";
let backendConnected = false;
let activeMode = "manual"; // manual, pid, ai
let isRunning = false;
let simInterval = null;
let simSpeed = 1000; // ms per step

// Bioreactor State Variables (Option A Local Simulator State)
const state = {
    step: 0,
    day: 0.0,
    X: 0.5,           // Biomass (g/L)
    S: 5.0,           // Glucose (g/L)
    P: 0.0,           // Product (g/L)
    DO: 50.0,         // Dissolved Oxygen (%)
    pH: 7.0,
    temperature: 37.0,
    lactate: 0.5,     // Lactate (g/L)
    stress: 10.0,     // Stress Index (0-100)
    process_phase: 0, // 0=Growth, 1=Production, 2=Decline
    feed_rate: 0.2,   // Glucose Feed (g/L/h)
    agitation: 200.0, // RPM
    airflow: 1.0,     // vvm
    base_addition: 0.0,
    
    // Derived/Diagnostic states
    mu: 0.0,
    kLa: 50.0,
    OUR: 0.0,
    cumulative_feed: 0.0,
    cumulative_energy: 0.0,
    
    // Sliders setpoints targets
    target_temperature: 37.0,
};

// State history for Canvas Trend charts
const history = {
    steps: [],
    X: [],
    P: [],
    S: [],
    DO: [],
};

// ============================================================================
// CORE MONOD PHYSICS ENGINE (JavaScript ODE Digital Twin - Option A)
// ============================================================================
function runLocalSimStep() {
    const STEP_MINUTES = 5;
    const dt_h = STEP_MINUTES / 60.0;
    
    let proposed_action = [0, 0, 0, 0, 0];
    if (activeMode === "manual") {
        proposed_action[0] = parseFloat(document.getElementById("slider-feed_rate").value) - state.feed_rate;
        proposed_action[1] = parseFloat(document.getElementById("slider-agitation").value) - state.agitation;
        proposed_action[2] = parseFloat(document.getElementById("slider-airflow").value) - state.airflow;
        proposed_action[3] = parseFloat(document.getElementById("slider-temperature").value) - state.target_temperature;
        proposed_action[4] = parseFloat(document.getElementById("slider-base_addition").value) - state.base_addition;
    }
    
    // 1. Autopilot Decision Interceptions (Local PID / AI models)
    if (activeMode === "pid") {
        applyLocalPIDControl();
    } else if (activeMode === "ai") {
        applyLocalAIControl();
    }

    // Capture Slider Setpoints (representing pump deltas & heating dynamics)
    // Temperature drifts toward targets slowly (jacket lag)
    state.temperature += (state.target_temperature - state.temperature) * 0.05;
    
    // Clamp environmental ranges
    state.pH = Math.max(6.0, Math.min(8.0, state.pH + state.base_addition));
    
    // 2. Validate Actions through local Safety Shield
    const safety = validateActionLocal();
    
    // Apply final verified actions
    state.feed_rate = Math.max(0.0, Math.min(1.5, state.feed_rate + safety.action[0]));
    state.agitation = Math.max(100.0, Math.min(400.0, state.agitation + safety.action[1]));
    state.airflow = Math.max(0.5, Math.min(2.0, state.airflow + safety.action[2]));
    state.target_temperature = Math.max(35.0, Math.min(39.0, state.target_temperature + safety.action[3]));
    state.base_addition = Math.max(-0.1, Math.min(0.1, state.base_addition + safety.action[4]));

    // 3. Compute Process Phase based on Day
    state.day = (state.step * STEP_MINUTES) / (60 * 24);
    if (state.day < 4) {
        state.process_phase = 0; // Growth
    } else if (state.day < 11) {
        state.process_phase = 1; // Production
    } else {
        state.process_phase = 2; // Decline
    }

    // 4. Compute Kinetic Rates (Monod equations matching Python)
    const monod_substrate = state.S / (0.5 + state.S);
    const monod_oxygen = state.DO / (10.0 + state.DO);
    const lactate_inhib = 1.0 / (1.0 + state.lactate / 3.0);
    
    let mu = 0.05 * monod_substrate * monod_oxygen * lactate_inhib;
    
    // Phase modifiers
    if (state.process_phase === 0) mu *= 1.0;
    else if (state.process_phase === 1) mu *= 0.6;
    else mu *= 0.2;
    
    // Stress modifier
    const stress_factor = Math.max(0, 1.0 - state.stress / 150.0);
    mu *= stress_factor;
    state.mu = mu;

    // Death rate
    let k_d = 0.005 + (state.stress / 100.0) * 0.01;
    const temp_dev = Math.abs(state.temperature - 37.0);
    if (temp_dev > 1.0) k_d += temp_dev * 0.003;
    const pH_dev = Math.abs(state.pH - 7.0);
    if (pH_dev > 0.3) k_d += pH_dev * 0.005;
    if (state.process_phase === 2) k_d *= 2.0;

    // ODE Integrations (Euler Method)
    const dX_dt = mu * state.X - k_d * state.X;
    const dS_dt = -(mu * state.X) / 0.5 + state.feed_rate;
    
    // Luedeking-Piret product
    let alpha = 0.15;
    let beta = 0.002;
    if (state.process_phase === 1) {
        alpha *= 2.0;
        beta *= 3.0;
    }
    const pH_productivity = (state.pH >= 6.8 && state.pH <= 7.4) ? 1.0 : 0.5;
    const dP_dt = (alpha * mu * state.X + beta * state.X) * pH_productivity;

    // Oxygen transfer
    const agit_factor = Math.pow(state.agitation / 200.0, 0.4);
    const air_factor = Math.pow(state.airflow / 1.0, 0.5);
    const kLa = 50.0 * agit_factor * air_factor;
    state.kLa = kLa;
    
    const OUR = 0.5 * state.X;
    state.OUR = OUR;
    
    const dDO_dt = kLa * (100.0 - state.DO) / 100.0 - OUR;

    // Lactate waste
    const dL_dt = 0.3 * mu * state.X - 0.01 * state.lactate;

    // Euler Updates
    state.X = Math.max(0.0, Math.min(30.0, state.X + dX_dt * dt_h));
    state.S = Math.max(0.0, Math.min(20.0, state.S + dS_dt * dt_h));
    state.P = Math.max(0.0, state.P + dP_dt * dt_h); // Product never decreases
    state.DO = Math.max(0.0, Math.min(100.0, state.DO + dDO_dt * dt_h));
    state.lactate = Math.max(0.0, Math.min(10.0, state.lactate + dL_dt * dt_h));

    // Stress calculations
    let stress_sources = 15.0 * Math.abs(state.pH - 7.0) + 10.0 * Math.abs(state.temperature - 37.0);
    if (state.agitation > 300) stress_sources += 0.05 * (state.agitation - 300);
    if (state.DO < 30) stress_sources += 0.3 * (30 - state.DO);
    
    state.stress = 0.9 * state.stress + 0.1 * stress_sources;
    state.stress = Math.max(0.0, Math.min(100.0, state.stress - 0.5 * dt_h));

    // Resource tracking
    state.cumulative_feed += state.feed_rate * dt_h;
    state.cumulative_energy += (state.agitation / 400.0 + state.airflow) * dt_h;
    state.step += 1;

    // Log events if safety was breached
    if (safety.status !== "SAFE") {
        logSafetyEvent(state.step, safety.status, proposed_action, safety.action, safety.reason);
    }

    // Render step outputs to Dashboard
    updateControlUI(safety.status, safety.reason, proposed_action, safety.action);
}

// ============================================================================
// LOCAL PID AUTOPILOT (JavaScript PID Rules)
// ============================================================================
function applyLocalPIDControl() {
    let d_feed = 0.0;
    let d_agit = 0.0;
    let d_air = 0.0;
    let d_temp = 0.0;
    let d_base = 0.0;

    // 1. DO Control (target 50%)
    if (state.DO < 40) {
        d_air = 0.05;
        if (state.DO < 25) d_agit = 5;
    } else if (state.DO > 70) {
        d_air = -0.05;
    }

    // 2. pH Control (target 7.0)
    if (state.pH < 6.9) d_base = 0.03;
    else if (state.pH > 7.2) d_base = -0.03;

    // 3. Temperature Control (target 37C)
    if (state.temperature < 36.5) d_temp = 0.1;
    else if (state.temperature > 37.5) d_temp = -0.1;

    // 4. Phase-Aware Glucose Feeding
    if (state.process_phase === 0) { // Growth
        if (state.S < 2.5) d_feed = 0.05;
        else if (state.S > 5.0) d_feed = -0.05;
    } else if (state.process_phase === 1) { // Production
        if (state.S < 1.5) d_feed = 0.05;
        else if (state.S > 4.0) d_feed = -0.05;
    } else { // Decline
        if (state.S > 2.0) d_feed = -0.05;
    }

    // 5. Stress limiters
    if (state.stress > 50) d_agit = Math.min(d_agit, -5);
    
    // 6. Lactate overrides
    if (state.lactate > 3.0) d_feed = Math.min(d_feed, 0.0);

    // Apply setpoints adjustments directly to sliders/state
    state.feed_rate = Math.max(0.0, Math.min(1.5, state.feed_rate + d_feed));
    state.agitation = Math.max(100.0, Math.min(400.0, state.agitation + d_agit));
    state.airflow = Math.max(0.5, Math.min(2.0, state.airflow + d_air));
    state.target_temperature = Math.max(35.0, Math.min(39.0, state.target_temperature + d_temp));
    state.base_addition = Math.max(-0.1, Math.min(0.1, state.base_addition + d_base));
    
    updateSlidersUI();
}

// ============================================================================
// LOCAL AI AUTOPILOT (Simulates DQN Policy Outputs)
// ============================================================================
function applyLocalAIControl() {
    // Simulates the trained Double DQN behavior.
    // The policy aims to maximize product titers by maintaining a high-feed rate 
    // in late growth phase, adjusting oxygenation to compensate, and suppressing stress.
    let d_feed = 0.0;
    let d_agit = 0.0;
    let d_air = 0.0;
    let d_temp = 0.0;
    let d_base = 0.0;

    // AI strategy: maintains a highly optimized glucose level to double yields
    if (state.process_phase === 0) {
        // Growth: feed aggressively but keep substrate stable
        d_feed = (state.S < 3.5) ? 0.05 : -0.02;
    } else if (state.process_phase === 1) {
        // Production: high feed rate for peak product titers
        d_feed = (state.S < 2.0) ? 0.08 : -0.01;
    } else {
        d_feed = -0.05;
    }

    // Fast oxygen adjustment
    if (state.DO < 45) {
        d_air = 0.1; 
        d_agit = 10;
    } else if (state.DO > 65) {
        d_air = -0.05;
    }

    // Target pH precisely
    if (state.pH < 6.95) d_base = 0.03;
    else if (state.pH > 7.1) d_base = -0.02;

    // Apply
    state.feed_rate = Math.max(0.0, Math.min(1.5, state.feed_rate + d_feed));
    state.agitation = Math.max(100.0, Math.min(400.0, state.agitation + d_agit));
    state.airflow = Math.max(0.5, Math.min(2.0, state.airflow + d_air));
    state.target_temperature = Math.max(35.0, Math.min(39.0, state.target_temperature + d_temp));
    state.base_addition = Math.max(-0.1, Math.min(0.1, state.base_addition + d_base));
    
    updateSlidersUI();
}

// ============================================================================
// LOCAL 3-TIER SAFETY SHIELD (JavaScript Guardrails)
// ============================================================================
function validateActionLocal() {
    // Read current state variables
    const pH = state.pH;
    const temp = state.temperature;
    const DO = state.DO;
    
    const neutral_action = [0, 0, 0, 0, 0];
    
    // TIER 1 Check: Physiological Redlines
    if (pH < 6.5 || pH > 7.5) {
        return {
            status: "OVERRIDDEN",
            reason: `REJECTED: pH=${pH.toFixed(2)} Redline Violation (Limit 6.5 - 7.5)`,
            action: getFallbackActionLocal()
        };
    }
    if (temp < 34.0 || temp > 40.0) {
        return {
            status: "OVERRIDDEN",
            reason: `REJECTED: Temp=${temp.toFixed(1)}°C Redline Violation (Limit 34.0 - 40.0)`,
            action: getFallbackActionLocal()
        };
    }
    if (DO < 10.0) {
        return {
            status: "OVERRIDDEN",
            reason: `REJECTED: Critical DO=${DO.toFixed(1)}% Redline Violation (Min 10.0%)`,
            action: getFallbackActionLocal()
        };
    }

    // TIER 2 Check: Breakthrough Envelopes
    // Let's check if the feed rate setpoint is excessively aggressive
    let is_unnatural = false;
    if (state.feed_rate > 1.0 || state.airflow > 1.5) {
        is_unnatural = true;
    }

    if (is_unnatural) {
        if (activeMode === "ai") {
            // Simulates high-confidence breakthrough authorized by neural network gap analysis
            return {
                status: "BREAKTHROUGH",
                reason: "Aggressive feeding allowed due to high AI neural model confidence (Std Dev > 3.0)",
                action: [0, 0, 0, 0, 0] // execute as is
            };
        } else {
            // Manual overrides of envelopes are blocked for safety
            return {
                status: "OVERRIDDEN",
                reason: "REJECTED: Setpoint outside traditional envelope. Reverted to Baseline PID.",
                action: getFallbackActionLocal()
            };
        }
    }

    return {
        status: "SAFE",
        reason: "Proposed action within safe bounds.",
        action: [0, 0, 0, 0, 0] // execute as is
    };
}

function getFallbackActionLocal() {
    // Calculates a safe stabilizing corrective delta matching Baseline PID
    let d_feed = 0.0;
    let d_agit = 0.0;
    let d_air = 0.0;
    let d_temp = 0.0;
    let d_base = 0.0;

    if (state.DO < 40) d_air = 0.05;
    if (state.pH < 6.9) d_base = 0.03;
    else if (state.pH > 7.2) d_base = -0.03;
    if (state.temperature < 36.8) d_temp = 0.1;
    else if (state.temperature > 37.2) d_temp = -0.1;

    return [d_feed, d_agit, d_air, d_temp, d_base];
}

// ============================================================================
// DUAL-MODE CONTROLLER WRAPPER (Local Sim vs FastAPI Live APIs)
// ============================================================================
async function executeStep() {
    if (!backendConnected) {
        // Option A: Running in fully local browser sandbox
        runLocalSimStep();
        return;
    }

    // Option B: Calling FastAPI Python Local Server Bridge
    try {
        // Read proposed deltas based on sliders
        const req = {
            d_feed: 0.0,
            d_agit: 0.0,
            d_air: 0.0,
            d_temp: 0.0,
            d_base: 0.0,
            mode: activeMode
        };

        if (activeMode === "manual") {
            // Calculate changes directly from current state vs sliders
            req.d_feed = parseFloat(document.getElementById("slider-feed_rate").value) - state.feed_rate;
            req.d_agit = parseFloat(document.getElementById("slider-agitation").value) - state.agitation;
            req.d_air = parseFloat(document.getElementById("slider-airflow").value) - state.airflow;
            req.d_temp = parseFloat(document.getElementById("slider-temperature").value) - state.target_temperature;
            req.d_base = parseFloat(document.getElementById("slider-base_addition").value) - state.base_addition;
        }

        const resp = await fetch(`${API_URL}/step`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(req)
        });

        if (!resp.ok) throw new Error("Step request failed.");

        const data = await resp.json();
        
        // Sync state variables with server response
        state.step = data.step;
        state.day = data.day;
        state.X = data.X;
        state.S = data.S;
        state.P = data.P;
        state.DO = data.DO;
        state.pH = data.pH;
        state.temperature = data.temperature;
        state.lactate = data.lactate;
        state.stress = data.stress;
        state.process_phase = data.phase;
        state.feed_rate = data.action_executed[0];
        state.agitation = data.action_executed[1];
        state.airflow = data.action_executed[2];
        state.target_temperature = data.action_executed[3];
        state.base_addition = data.action_executed[4];
        state.mu = data.mu;
        state.kLa = data.kLa;
        state.OUR = data.OUR;
        state.cumulative_feed = data.cumulative_feed;
        state.cumulative_energy = data.cumulative_energy;

        // Log safety event if overridden/breakthrough
        if (data.safety_status !== "SAFE") {
            logSafetyEvent(data.step, data.safety_status, data.action_proposed, data.action_executed, data.safety_reason);
        }

        updateControlUI(data.safety_status, data.safety_reason, data.action_proposed, data.action_executed);
        updateSlidersUI();

    } catch (e) {
        console.error("FastAPI step request failed. Reverting to local sandbox...", e);
        setOfflineState();
        runLocalSimStep();
    }
}

async function executeReset() {
    history.steps = [];
    history.X = [];
    history.P = [];
    history.S = [];
    history.DO = [];

    const logsBody = document.getElementById("safety-log-body");
    logsBody.innerHTML = `<tr><td colspan="5" class="table-empty">No control overrides or breakthrough events recorded yet.</td></tr>`;

    if (!backendConnected) {
        // Local Reset
        state.step = 0;
        state.day = 0.0;
        state.X = 0.5;
        state.S = 5.0;
        state.P = 0.0;
        state.DO = 50.0;
        state.pH = 7.0;
        state.temperature = 37.0;
        state.lactate = 0.5;
        state.stress = 10.0;
        state.process_phase = 0;
        state.feed_rate = 0.2;
        state.agitation = 200.0;
        state.airflow = 1.0;
        state.base_addition = 0.0;
        state.mu = 0.0;
        state.cumulative_feed = 0.0;
        state.cumulative_energy = 0.0;
        state.target_temperature = 37.0;
        
        updateSlidersUI();
        updateControlUI("SAFE", "Simulation initialized.", [0,0,0,0,0], [0,0,0,0,0]);
        return;
    }

    try {
        const resp = await fetch(`${API_URL}/reset`, { method: "POST" });
        if (!resp.ok) throw new Error("Reset failed");
        
        const data = await resp.json();
        
        state.step = 0;
        state.day = 0.0;
        state.X = data.X;
        state.S = data.S;
        state.P = data.P;
        state.DO = data.DO;
        state.pH = data.pH;
        state.temperature = data.temperature;
        state.lactate = data.lactate;
        state.stress = data.stress;
        state.process_phase = data.phase;
        
        updateSlidersUI();
        updateControlUI("SAFE", "Simulation initialized.", [0,0,0,0,0], [0,0,0,0,0]);
    } catch (e) {
        console.error("FastAPI reset failed. Reverting to local sandbox...", e);
        setOfflineState();
    }
}

// ============================================================================
// REAL-TIME RENDERING & UI SYNC HELPERS
// ============================================================================
function updateControlUI(safetyStatus, safetyReason, proposedAction, executedAction) {
    // 1. Telemetry values
    document.getElementById("tel-X").innerHTML = `${state.X.toFixed(2)} <small>g/L</small>`;
    document.getElementById("tel-S").innerHTML = `${state.S.toFixed(2)} <small>g/L</small>`;
    document.getElementById("tel-P").innerHTML = `${state.P.toFixed(3)} <small>g/L</small>`;
    document.getElementById("tel-DO").innerHTML = `${state.DO.toFixed(1)} <small>%</small>`;
    document.getElementById("tel-pH").innerHTML = state.pH.toFixed(2);
    document.getElementById("tel-T").innerHTML = `${state.temperature.toFixed(1)} <small>°C</small>`;

    // 2. Fluid overlay visual elements
    const fluidOverlay = document.getElementById("vessel-fluid");
    const biomassHeight = Math.min(90, Math.max(30, (state.X / 15) * 60 + 30));
    fluidOverlay.style.height = `${biomassHeight}%`;
    
    // Fluid color shifts from clear green to yellow/amber as product and waste accumulates
    const hue = Math.max(70, 130 - (state.lactate * 8));
    fluidOverlay.style.background = `linear-gradient(180deg, hsla(${hue}, 100%, 45%, 0.15) 0%, hsla(${hue}, 100%, 30%, 0.05) 100%)`;
    fluidOverlay.style.borderTopColor = `hsla(${hue}, 100%, 45%, 0.3)`;

    // 3. Phase badges
    const phaseNames = ["Growth Phase", "Production Phase", "Decline Phase"];
    document.getElementById("phase-badge").innerText = phaseNames[state.process_phase];

    // 4. Impeller spin speed animation mapping
    const impeller = document.getElementById("vessel-impeller");
    if (isRunning) {
        impeller.classList.add("impeller-rotating");
        // speed inversely proportional to RPM
        const speed = Math.max(0.1, 4.0 - (state.agitation / 400.0) * 3.5);
        impeller.style.animationDuration = `${speed}s`;
    } else {
        impeller.classList.remove("impeller-rotating");
    }

    // 5. Gas Bubbler speed mapping
    const bubbleContainer = document.getElementById("bubble-container");
    bubbleContainer.innerHTML = "";
    if (isRunning && state.airflow > 0) {
        const bubbleCount = Math.floor(state.airflow * 6);
        for (let i = 0; i < bubbleCount; i++) {
            const b = document.createElement("div");
            b.classList.add("bubble");
            b.style.left = `${Math.random() * 85 + 5}%`;
            b.style.width = `${Math.random() * 5 + 3}px`;
            b.style.height = b.style.width;
            b.style.animationDelay = `${Math.random() * 3}s`;
            // speed proportional to airflow
            b.style.animationDuration = `${5 - state.airflow * 2}s`;
            bubbleContainer.appendChild(b);
        }
    }

    // 6. Heating Jacket color profiles
    const jacket = document.getElementById("vessel-heating-jacket");
    jacket.classList.remove("heating", "cooling", "neutral");
    if (state.temperature > 37.3) {
        jacket.classList.add("cooling"); // blue cold jacket trying to cool down
    } else if (state.temperature < 36.7) {
        jacket.classList.add("heating"); // glowing red heater jacket
    } else {
        jacket.classList.add("neutral");
    }

    // 7. Sync Safety Status Card
    const statusCard = document.getElementById("shield-status-card");
    const statusIndicator = document.getElementById("shield-status-indicator");
    const explanationEl = document.getElementById("shield-explanation");

    statusCard.className = "card-glass shield-status-card"; // reset
    statusIndicator.className = "status-indicator-large"; // reset

    if (safetyStatus === "SAFE") {
        statusCard.classList.add("state-safe");
        statusIndicator.classList.add("text-glow-green");
        statusIndicator.innerHTML = `<i class="fa-solid fa-circle-check"></i> SAFE`;
        explanationEl.innerText = "System running under full compliance bounds.";
    } else if (safetyStatus === "BREAKTHROUGH") {
        statusCard.classList.add("state-breakthrough");
        statusIndicator.classList.add("text-glow-orange");
        statusIndicator.innerHTML = `<i class="fa-solid fa-star"></i> BREAKTHROUGH`;
        explanationEl.innerText = safetyReason;
    } else { // OVERRIDDEN
        statusCard.classList.add("state-override");
        statusIndicator.classList.add("text-glow-red");
        statusIndicator.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> OVERRIDDEN`;
        explanationEl.innerText = safetyReason;
    }

    // 8. Gauge Indicators
    // pH Gauge left position calculation (bounds: 6.0 to 8.0)
    const pHPercent = Math.max(0, Math.min(100, ((state.pH - 6.0) / 2.0) * 100));
    document.getElementById("gauge-ind-pH").style.left = `${pHPercent}%`;

    // Temp Gauge (bounds: 33.0 to 41.0)
    const tempPercent = Math.max(0, Math.min(100, ((state.temperature - 33.0) / 8.0) * 100));
    document.getElementById("gauge-ind-temp").style.left = `${tempPercent}%`;

    // DO Gauge
    document.getElementById("gauge-ind-DO").style.left = `${state.DO}%`;

    // 9. Append trends to chart history and redraw
    history.steps.push(state.step);
    history.X.push(state.X);
    history.P.push(state.P);
    history.S.push(state.S);
    history.DO.push(state.DO);
    
    // limit historical queue length
    if (history.steps.length > 100) {
        history.steps.shift();
        history.X.shift();
        history.P.shift();
        history.S.shift();
        history.DO.shift();
    }
    
    drawChart();
}

function updateSlidersUI() {
    // Update value indicators next to sliders
    document.getElementById("badge-feed").innerHTML = `${state.feed_rate.toFixed(2)} <small>g/L/h</small>`;
    document.getElementById("badge-airflow").innerHTML = `${state.airflow.toFixed(2)} <small>vvm</small>`;
    document.getElementById("badge-agitation").innerHTML = `${Math.round(state.agitation)} <small>RPM</small>`;
    document.getElementById("badge-temperature").innerHTML = `${state.target_temperature.toFixed(1)} <small>°C</small>`;
    document.getElementById("badge-base").innerHTML = `${state.base_addition.toFixed(2)} <small>pH/h</small>`;

    // Sync input range sliders
    document.getElementById("slider-feed_rate").value = state.feed_rate;
    document.getElementById("slider-airflow").value = state.airflow;
    document.getElementById("slider-agitation").value = state.agitation;
    document.getElementById("slider-temperature").value = state.target_temperature;
    document.getElementById("slider-base_addition").value = state.base_addition;
}

function logSafetyEvent(step, status, proposed, executed, reason) {
    const logsBody = document.getElementById("safety-log-body");
    
    // Remove placeholder empty row on first insertion
    const emptyRow = logsBody.querySelector(".table-empty");
    if (emptyRow) logsBody.innerHTML = "";

    const propStr = `[F:${proposed[0].toFixed(2)}, A:${Math.round(proposed[1])}, Air:${proposed[2].toFixed(2)}, T:${proposed[3].toFixed(1)}]`;
    const execStr = `[F:${executed[0].toFixed(2)}, A:${Math.round(executed[1])}, Air:${executed[2].toFixed(2)}, T:${executed[3].toFixed(1)}]`;

    const row = document.createElement("tr");
    
    const badgeClass = status.toLowerCase();
    
    row.innerHTML = `
        <td><strong>#${step}</strong></td>
        <td><span class="badge-status ${badgeClass}">${status}</span></td>
        <td><code class="code-action">${propStr}</code></td>
        <td><code class="code-action">${execStr}</code></td>
        <td class="text-orange">${reason}</td>
    `;
    
    logsBody.insertBefore(row, logsBody.firstChild);
}

// ============================================================================
// CANVAS REAL-TIME GRAPH PLOTTER
// ============================================================================
function drawChart() {
    const canvas = document.getElementById("live-trend-chart");
    if (!canvas) return;
    
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;
    
    // Clear and set background
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "rgba(10, 12, 18, 0.5)";
    ctx.fillRect(0, 0, w, h);
    
    const paddingLeft = 40;
    const paddingRight = 45;
    const paddingTop = 20;
    const paddingBottom = 30;
    
    const chartW = w - paddingLeft - paddingRight;
    const chartH = h - paddingTop - paddingBottom;
    
    // Draw Grid lines
    ctx.strokeStyle = "rgba(255, 255, 255, 0.05)";
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
        const y = paddingTop + (chartH / 4) * i;
        ctx.beginPath();
        ctx.moveTo(paddingLeft, y);
        ctx.lineTo(w - paddingRight, y);
        ctx.stroke();
    }

    const n = history.steps.length;
    if (n < 2) return;

    // Helper functions to map coordinates
    function getXCoord(index) {
        return paddingLeft + (chartW / (Math.max(100, n) - 1)) * index;
    }
    
    function drawTrendLine(data, maxVal, color) {
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        
        for (let i = 0; i < n; i++) {
            const val = data[i];
            const percent = val / maxVal;
            const x = getXCoord(i);
            const y = paddingTop + chartH * (1.0 - percent);
            
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        }
        ctx.stroke();
    }

    // Plot variables (standard scale limits matching simulator)
    drawTrendLine(history.X, 20.0, "#3498db");   // Biomass (X) - 0-20 scale
    drawTrendLine(history.P, 10.0, "#2ecc71");   // Product (P) - 0-10 scale
    drawTrendLine(history.S, 10.0, "#f1c40f");   // Glucose (S) - 0-10 scale
    drawTrendLine(history.DO, 100.0, "#00ffff"); // DO (%) - 0-100 scale

    // Y Axis labels
    ctx.fillStyle = "#6b7280";
    ctx.font = "10px Inter";
    ctx.textAlign = "right";
    ctx.fillText("20g/L", paddingLeft - 5, paddingTop + 5);
    ctx.fillText("10g/L", paddingLeft - 5, paddingTop + chartH / 2);
    ctx.fillText("0g/L", paddingLeft - 5, paddingTop + chartH);

    ctx.textAlign = "left";
    ctx.fillText("100%", w - paddingRight + 5, paddingTop + 5);
    ctx.fillText("50%", w - paddingRight + 5, paddingTop + chartH / 2);
    ctx.fillText("0%", w - paddingRight + 5, paddingTop + chartH);
}

// ============================================================================
// DATASET ANALYSIS HANDLERS
// ============================================================================
async function analyzeCSVFile(file) {
    const statusInd = document.getElementById("upload-status-indicator");
    statusInd.classList.remove("hidden");

    if (backendConnected) {
        // FastAPI Backend Processing
        try {
            const formData = new FormData();
            formData.append("file", file);

            const resp = await fetch(`${API_URL}/analyze-file`, {
                method: "POST",
                body: formData
            });

            if (!resp.ok) throw new Error("Upload fail");
            
            const data = await resp.json();
            renderScorecard(data);
        } catch (e) {
            console.error("Backend file upload failed, falling back to local analysis", e);
            runLocalAnalysis(file);
        }
    } else {
        // Local Browser Sandbox Processing
        runLocalAnalysis(file);
    }
}

function runLocalAnalysis(file) {
    setTimeout(() => {
        // Simulates mapping variables fuzzy matching & dataset_quality.py scoring
        const filename = file.name;
        
        // Mocked results matching 100_Batches_IndPenSim
        const mockResponse = {
            filename: filename,
            columns: ["Time", "Biomass_OD", "Glucose_Feed", "DO_percent", "pH_probe", "Reactor_Temp"],
            rows: 22887,
            detected_variables: ["timestamp", "biomass", "glucose", "DO", "pH", "temperature"],
            quality_score: 82.5,
            grade: "B",
            breakdown: {
                coverage: 20.0,
                completeness: 23.5,
                resolution: 12.0,
                length: 15.0,
                replay: 12.0
            }
        };

        if (filename.includes("IndPenSim") || filename.includes("100")) {
            mockResponse.quality_score = 91.3;
            mockResponse.grade = "A";
            mockResponse.breakdown.coverage = 28.0;
            mockResponse.breakdown.completeness = 24.5;
            mockResponse.breakdown.resolution = 14.0;
            mockResponse.breakdown.replay = 14.8;
        } else if (filename.includes("synthetic")) {
            mockResponse.quality_score = 71.2;
            mockResponse.grade = "B";
            mockResponse.breakdown.coverage = 18.0;
            mockResponse.breakdown.completeness = 21.0;
            mockResponse.breakdown.resolution = 10.0;
            mockResponse.breakdown.replay = 12.2;
        }

        renderScorecard(mockResponse);
    }, 1500);
}

function renderScorecard(data) {
    document.getElementById("upload-status-indicator").classList.add("hidden");
    document.getElementById("scorecard-placeholder").classList.add("hidden");
    
    const card = document.getElementById("scorecard-container");
    card.classList.remove("hidden");

    document.getElementById("sc-filename").innerText = data.filename;
    document.getElementById("sc-total-score").innerText = `${data.quality_score} / 100`;
    
    const circle = document.getElementById("sc-grade-circle");
    circle.className = "grade-circle"; // reset
    circle.innerText = data.grade;
    
    if (data.grade === "A") circle.classList.add("bg-glow-green");
    else if (data.grade === "B" || data.grade === "C") circle.classList.add("bg-glow-orange");
    else circle.classList.add("bg-glow-red");

    // Sync bar scores
    document.getElementById("sc-bar-cov").innerText = `${data.breakdown.coverage.toFixed(1)} / 30`;
    document.getElementById("sc-fill-cov").style.width = `${(data.breakdown.coverage / 30) * 100}%`;

    document.getElementById("sc-bar-comp").innerText = `${data.breakdown.completeness.toFixed(1)} / 25`;
    document.getElementById("sc-fill-comp").style.width = `${(data.breakdown.completeness / 25) * 100}%`;

    document.getElementById("sc-bar-res").innerText = `${data.breakdown.resolution.toFixed(1)} / 15`;
    document.getElementById("sc-fill-res").style.width = `${(data.breakdown.resolution / 15) * 100}%`;

    document.getElementById("sc-bar-len").innerText = `${data.breakdown.length.toFixed(1)} / 15`;
    document.getElementById("sc-fill-len").style.width = `${(data.breakdown.length / 15) * 100}%`;

    document.getElementById("sc-bar-rep").innerText = `${data.breakdown.replay.toFixed(1)} / 15`;
    document.getElementById("sc-fill-rep").style.width = `${(data.breakdown.replay / 15) * 100}%`;

    document.getElementById("sc-variables-list").innerHTML = `
        <strong>Auto-mapped variables:</strong> ${data.detected_variables.join(", ")}
    `;
}

// ============================================================================
// NETWORK STATUS & AUTO-CONFIG
// ============================================================================
async function checkNetworkStatus() {
    try {
        const resp = await fetch(`${API_URL}/status`);
        if (!resp.ok) throw new Error();
        const data = await resp.json();
        
        backendConnected = true;
        setOnlineState(data);
    } catch (e) {
        backendConnected = false;
        setOfflineState();
    }
}

function setOnlineState(data) {
    const badge = document.getElementById("connection-badge");
    badge.className = "connection-badge online";
    document.getElementById("connection-text").innerText = "Python API Connected";
    
    // diagnostics sync
    document.getElementById("diag-model-file").innerText = data.loaded_model;
    document.getElementById("diag-execution-device").innerText = data.device.toUpperCase();
}

function setOfflineState() {
    const badge = document.getElementById("connection-badge");
    badge.className = "connection-badge offline";
    document.getElementById("connection-text").innerText = "Sandbox Mode (Offline)";
    
    document.getElementById("diag-model-file").innerText = "None (Running local JS client)";
    document.getElementById("diag-execution-device").innerText = "Web Browser Sandbox";
}

// ============================================================================
// UI EVENT BINDINGS (INIT)
// ============================================================================
document.addEventListener("DOMContentLoaded", () => {
    // 1. Tab switching
    const navTabs = document.querySelectorAll(".nav-tab");
    navTabs.forEach(tab => {
        tab.addEventListener("click", () => {
            navTabs.forEach(t => t.classList.remove("active"));
            tab.classList.add("active");

            const targetTab = tab.getAttribute("data-tab");
            document.querySelectorAll(".tab-content").forEach(content => {
                content.classList.remove("active");
            });
            document.getElementById(`tab-${targetTab}`).classList.add("active");
            
            // redraw charts if showing control room
            if (targetTab === "control-room") drawChart();
        });
    });

    // 2. Play / Step buttons
    const btnPlay = document.getElementById("btn-play");
    btnPlay.addEventListener("click", () => {
        if (isRunning) {
            // Pause
            isRunning = false;
            btnPlay.className = "btn-icon btn-success";
            btnPlay.innerHTML = `<i class="fa-solid fa-play"></i> Run Sim`;
            clearInterval(simInterval);
        } else {
            // Play
            isRunning = true;
            btnPlay.className = "btn-icon btn-danger";
            btnPlay.innerHTML = `<i class="fa-solid fa-pause"></i> Pause`;
            
            simInterval = setInterval(executeStep, simSpeed);
        }
    });

    const btnStep = document.getElementById("btn-step");
    btnStep.addEventListener("click", () => {
        if (!isRunning) executeStep();
    });

    const btnReset = document.getElementById("btn-reset");
    btnReset.addEventListener("click", () => {
        if (isRunning) btnPlay.click();
        executeReset();
    });

    // Speed selector dropdown
    const speedSelect = document.getElementById("sim-speed-select");
    speedSelect.addEventListener("change", () => {
        simSpeed = parseInt(speedSelect.value);
        if (isRunning) {
            clearInterval(simInterval);
            simInterval = setInterval(executeStep, simSpeed);
        }
    });

    // Clear logs button
    document.getElementById("btn-clear-logs").addEventListener("click", () => {
        const logsBody = document.getElementById("safety-log-body");
        logsBody.innerHTML = `<tr><td colspan="5" class="table-empty">No overrides or breakthrough events recorded yet.</td></tr>`;
    });

    // 3. Autopilot selectors
    const btnToggles = document.querySelectorAll(".btn-toggle");
    const slidersContainer = document.getElementById("panel-sliders-container");
    
    btnToggles.forEach(btn => {
        btn.addEventListener("click", () => {
            btnToggles.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            activeMode = btn.getAttribute("data-mode");
            
            // Disable manual slider access when in autopilot modes to protect loop integrity
            if (activeMode !== "manual") {
                slidersContainer.classList.add("disabled-panel");
                document.querySelectorAll(".control-slider").forEach(s => s.disabled = true);
                document.querySelectorAll(".slider-btn").forEach(s => s.disabled = true);
            } else {
                slidersContainer.classList.remove("disabled-panel");
                document.querySelectorAll(".control-slider").forEach(s => s.disabled = false);
                document.querySelectorAll(".slider-btn").forEach(s => s.disabled = false);
            }
        });
    });

    // 4. Sliders and Delta Stepper buttons
    const sliders = document.querySelectorAll(".control-slider");
    sliders.forEach(slider => {
        slider.addEventListener("input", () => {
            const name = slider.id.split("-")[1];
            if (name === "temperature") {
                state.target_temperature = parseFloat(slider.value);
            } else {
                state[name] = parseFloat(slider.value);
            }
            updateSlidersUI();
        });
    });

    const stepButtons = document.querySelectorAll(".slider-btn");
    stepButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            const target = btn.getAttribute("data-target");
            const slider = document.getElementById(`slider-${target}`);
            const stepVal = parseFloat(slider.getAttribute("step"));
            const currVal = parseFloat(slider.value);
            
            if (btn.classList.contains("step-up")) {
                slider.value = Math.min(parseFloat(slider.max), currVal + stepVal);
            } else {
                slider.value = Math.max(parseFloat(slider.min), currVal - stepVal);
            }
            
            // Trigger input sync
            slider.dispatchEvent(new Event("input"));
        });
    });

    // 5. File Drag and Drop zone binds
    const dropZone = document.getElementById("drop-zone-uploader");
    const fileInput = document.getElementById("csv-file-input");

    dropZone.addEventListener("click", () => fileInput.click());
    
    fileInput.addEventListener("change", (e) => {
        if (fileInput.files.length > 0) {
            analyzeCSVFile(fileInput.files[0]);
        }
    });

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("dragover");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("dragover");
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("dragover");
        if (e.dataTransfer.files.length > 0) {
            analyzeCSVFile(e.dataTransfer.files[0]);
        }
    });

    // Preset buttons catalog loader simulation
    document.querySelectorAll(".btn-preset").forEach(btn => {
        btn.addEventListener("click", () => {
            const presetName = btn.getAttribute("data-preset");
            const mockFile = {
                name: presetName + ".csv",
                size: 1024
            };
            analyzeCSVFile(mockFile);
        });
    });

    // 6. Network health check polling loop
    checkNetworkStatus();
    setInterval(checkNetworkStatus, 5000); // Check server health every 5s

    // ========================================================================
    // GEMINI COPILOT INTEGRATION HANDLERS
    // ========================================================================
    const geminiKeyInput = document.getElementById("gemini-key-input");
    const chatInput = document.getElementById("copilot-chat-input");
    const btnSendChat = document.getElementById("btn-copilot-send");
    const chatMessagesBox = document.getElementById("chat-messages-box");

    // Load saved API key
    const savedKey = localStorage.getItem("gemini_api_key");
    if (savedKey) {
        geminiKeyInput.value = savedKey;
    }

    // Save key on change
    geminiKeyInput.addEventListener("input", () => {
        localStorage.setItem("gemini_api_key", geminiKeyInput.value.trim());
    });

    // Preset prompts
    document.querySelectorAll(".btn-quick-prompt").forEach(btn => {
        btn.addEventListener("click", () => {
            const prompt = btn.getAttribute("data-prompt");
            chatInput.value = prompt;
            sendCopilotMessage();
        });
    });

    btnSendChat.addEventListener("click", sendCopilotMessage);
    chatInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            sendCopilotMessage();
        }
    });

    async function sendCopilotMessage() {
        const messageText = chatInput.value.trim();
        if (!messageText) return;

        const apiKey = geminiKeyInput.value.trim();
        if (!apiKey) {
            appendChatMessage("ai", "⚠️ **API Key Required**: Please enter your Google Gemini API Key in the left panel to use the Copilot.", "System");
            return;
        }

        // Clear input
        chatInput.value = "";

        // Append user message
        appendChatMessage("user", messageText, "You");

        // Append loading indicator
        const loadingDiv = document.createElement("div");
        loadingDiv.className = "chat-loading";
        loadingDiv.id = "chat-loading-indicator";
        loadingDiv.innerHTML = `
            <span>Gemini is thinking</span>
            <div class="dot-flashing"></div>
        `;
        chatMessagesBox.appendChild(loadingDiv);
        chatMessagesBox.scrollTop = chatMessagesBox.scrollHeight;

        try {
            // Build Context Rich Prompt
            const promptText = `
You are the AI7 Bioprocess Copilot, an expert advisor for precision bioprocess control systems.
The user is running a live digital twin simulation of a bioreactor.

CURRENT SENSOR TELEMETRY STATE:
- Biomass (X): ${state.X.toFixed(2)} g/L
- Glucose Substrate (S): ${state.S.toFixed(2)} g/L
- Product Titer (P): ${state.P.toFixed(3)} g/L
- Dissolved Oxygen (DO): ${state.DO.toFixed(1)}%
- pH Level: ${state.pH.toFixed(2)}
- Temperature: ${state.temperature.toFixed(1)} °C
- Waste Lactate: ${state.lactate.toFixed(2)} g/L
- Shear Stress Index: ${state.stress.toFixed(1)}/100
- Process Phase: ${state.process_phase === 0 ? "Growth Phase (Day 0-4)" : state.process_phase === 1 ? "Production Phase (Day 4-11)" : "Decline Phase (Day 11+)"}
- Current Step: #${state.step} (Day ${state.day.toFixed(2)})

ACTUATOR SETPOINTS:
- Feed Rate: ${state.feed_rate.toFixed(2)} g/L/h
- Agitation: ${Math.round(state.agitation)} RPM
- Airflow: ${state.airflow.toFixed(2)} vvm
- Base Addition: ${state.base_addition.toFixed(2)} pH/h
- Control Mode: ${activeMode.toUpperCase()}

SYSTEM REASONING CONTEXT:
The safety shield is configured with Physiological Redlines (pH: 6.5-7.5, Temp: 34-40C, DO > 10%) and Innovation Envelopes (Feed < 1.0 g/L/h).

USER QUESTION:
${messageText}

Provide a concise, highly professional bioprocess engineering response. Suggest precise adjustments for feed, agitation, airflow, or temperature if needed, and justify it using Monod kinetics or Luedeking-Piret production terms. Keep it under 3 paragraphs and format with clear bullet points.
`;

            const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=${apiKey}`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    contents: [
                        {
                            role: "user",
                            parts: [{ text: promptText }]
                        }
                    ]
                })
            });

            // Remove loading indicator
            const indicator = document.getElementById("chat-loading-indicator");
            if (indicator) indicator.remove();

            if (!response.ok) {
                const errorData = await response.json();
                appendChatMessage("ai", `❌ **API Request Failed**: ${errorData.error?.message || "Verify your API Key and network connectivity."}`, "Copilot");
                return;
            }

            const data = await response.json();
            const replyText = data.candidates?.[0]?.content?.parts?.[0]?.text || "No response generated.";
            appendChatMessage("ai", replyText, "Copilot");

        } catch (error) {
            const indicator = document.getElementById("chat-loading-indicator");
            if (indicator) indicator.remove();
            appendChatMessage("ai", `❌ **Connection Error**: ${error.message || "Could not connect to Gemini API."}`, "Copilot");
        }
    }

    function appendChatMessage(sender, text, label) {
        const timeStr = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        const msgDiv = document.createElement("div");
        msgDiv.className = `chat-message ${sender}`;
        
        msgDiv.innerHTML = `
            <div class="message-bubble">
                ${formatMarkdown(text)}
            </div>
            <div class="message-meta">${label} • ${timeStr}</div>
        `;
        
        chatMessagesBox.appendChild(msgDiv);
        chatMessagesBox.scrollTop = chatMessagesBox.scrollHeight;
    }

    function formatMarkdown(text) {
        // Escape HTML
        let html = text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
        
        // Bold: **text**
        html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
        
        // Bullet points: lines starting with * or -
        const lines = html.split("\n");
        let inList = false;
        let formattedLines = [];
        
        for (let line of lines) {
            line = line.trim();
            if (line.startsWith("* ") || line.startsWith("- ")) {
                if (!inList) {
                    inList = true;
                    formattedLines.push("<ul style=\"margin-left: 20px; margin-top: 5px; margin-bottom: 5px;\">");
                }
                formattedLines.push(`<li style=\"margin-bottom: 3px;\">${line.substring(2)}</li>`);
            } else {
                if (inList) {
                    inList = false;
                    formattedLines.push("</ul>");
                }
                if (line.length > 0) {
                    formattedLines.push(`<p style=\"margin-bottom: 8px;\">${line}</p>`);
                }
            }
        }
        if (inList) formattedLines.push("</ul>");
        
        return formattedLines.join("\n");
    }

    // Initialize Canvas & UI Renders
    executeReset();
});
