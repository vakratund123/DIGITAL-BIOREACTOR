"""
AI7 Digital Bioreactor - Local Web Server Bridge (server.py)
Provides REST API endpoints to connect the interactive web dashboard 
directly to your Python simulators, PyTorch neural networks, and Safety Shield.
"""

import os
import sys
import torch
import numpy as np
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional

# Core Bioreactor imports
from bioreactor_v3_simulator import BioreactorV3Simulator
from safety_shield import SafetyShield
from ai_agent_v3 import DQNAgentV3, DQN
from baseline_v3_controller import BaselineV3Controller

app = FastAPI(
    title="AI7 Digital Bioreactor Web Bridge",
    description="REST API linking the live Web MVP to PyTorch models and Mechanistic ODEs.",
    version="1.0"
)

# CRITICAL: Enable CORS for file:// local loading and custom domains
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================================
# GLOBAL STATE
# =====================================================================
env = BioreactorV3Simulator()
shield = SafetyShield()
baseline_ctrl = BaselineV3Controller()

# Initialize AI agent
device = 'cuda' if torch.cuda.is_available() else 'cpu'
agent = None

model_paths = ['trained_agent_v3.pth', 'data/cql_agent_final.pth']
loaded_model_name = "None"

try:
    # Try loading V3 DQN model
    agent = DQNAgentV3(device=device)
    for p in model_paths:
        if os.path.exists(p):
            if p.endswith('.pth'):
                try:
                    # In ai_agent_v3.py, load loads a checkpoint dict
                    agent.load(p)
                    loaded_model_name = p
                    print(f"[SUCCESS] Loaded live model weights from: {p}")
                    break
                except Exception as ex:
                    print(f"Error loading checkpoint {p}: {ex}. Trying basic state dict...")
                    try:
                        agent.policy_net.load_state_dict(torch.load(p, map_location=device))
                        loaded_model_name = p
                        print(f"[SUCCESS] Loaded model state_dict from: {p}")
                        break
                    except Exception as ex2:
                        print(f"Fallback loading failed: {ex2}")
except Exception as e:
    print(f"[WARNING] Could not initialize DQNAgentV3: {e}. AI Mode will use heuristics.")

# =====================================================================
# API DATAMODELS
# =====================================================================
class StepRequest(BaseModel):
    # Action deltas
    d_feed: float
    d_agit: float
    d_air: float
    d_temp: float
    d_base: float
    # Control mode: "manual", "pid", "ai"
    mode: str

class SimulatorStateResponse(BaseModel):
    step: int
    day: float
    X: float
    S: float
    P: float
    DO: float
    pH: float
    temperature: float
    lactate: float
    stress: float
    phase: int
    mu: float
    kLa: float
    OUR: float
    cumulative_feed: float
    cumulative_energy: float
    # Safety tags
    safety_status: str  # SAFE, OVERRIDDEN, BREAKTHROUGH
    safety_reason: str
    action_executed: List[float]
    action_proposed: List[float]
    loaded_model: str

# =====================================================================
# ENDPOINTS
# =====================================================================

@app.get("/status")
def get_status():
    return {
        "status": "online",
        "loaded_model": loaded_model_name,
        "device": device
    }

@app.post("/reset", response_model=SimulatorStateResponse)
def reset_simulation():
    env.reset()
    state = env._get_state()
    return SimulatorStateResponse(
        step=0,
        day=0.0,
        X=env.X,
        S=env.S,
        P=env.P,
        DO=env.DO,
        pH=env.pH,
        temperature=env.temperature,
        lactate=env.lactate,
        stress=env.stress,
        phase=env.process_phase,
        mu=env.mu,
        kLa=env.kLa,
        OUR=env.OUR,
        cumulative_feed=0.0,
        cumulative_energy=0.0,
        safety_status="SAFE",
        safety_reason="Simulation initialized.",
        action_executed=[0.0, 0.0, 0.0, 0.0, 0.0],
        action_proposed=[0.0, 0.0, 0.0, 0.0, 0.0],
        loaded_model=loaded_model_name
    )

@app.post("/step", response_model=SimulatorStateResponse)
def step_simulation(req: StepRequest):
    current_state = env._get_state()
    
    proposed_action = (req.d_feed, req.d_agit, req.d_air, req.d_temp, req.d_base)
    
    # 1. Determine action based on mode
    if req.mode == "pid":
        # Rule-based autopilot
        proposed_action = baseline_ctrl.get_action(current_state)
        action_idx = 0
    elif req.mode == "ai":
        if agent is not None:
            # DRL Autopilot
            proposed_action, action_idx = agent.get_action(current_state, training=False)
        else:
            # Fallback to PID if agent not loaded
            proposed_action = baseline_ctrl.get_action(current_state)
            action_idx = 0
    else:
        # Manual Mode: use exact proposed sliders
        action_idx = 0

    # 2. Safety Shield Interception
    q_values = None
    if req.mode == "ai" and agent is not None:
        try:
            with torch.no_grad():
                t = torch.FloatTensor(current_state).unsqueeze(0).to(agent.device)
                q_values = agent.policy_net(t)
        except Exception:
            pass

    # Validate proposed action
    final_action, safety_status, safety_reason = shield.validate_action(
        current_state, proposed_action, action_idx, q_values
    )

    # 3. Step the physical digital twin
    next_state, reward, done, info = env.step(final_action)

    return SimulatorStateResponse(
        step=env.current_step,
        day=info['day'],
        X=info['X'],
        S=info['S'],
        P=info['P'],
        DO=info['DO'],
        pH=info['pH'],
        temperature=info['temperature'],
        lactate=info['lactate'],
        stress=info['stress'],
        phase=info['phase'],
        mu=info['mu'],
        kLa=info['kLa'],
        OUR=info['OUR'],
        cumulative_feed=info['cumulative_feed'],
        cumulative_energy=info['cumulative_energy'],
        safety_status=safety_status,
        safety_reason=safety_reason,
        action_executed=list(final_action),
        action_proposed=list(proposed_action),
        loaded_model=loaded_model_name
    )

@app.post("/analyze-file")
async def analyze_data_file(file: UploadFile = File(...)):
    """Simulate CSV dataset quality checking mimicking dataset_quality.py"""
    filename = file.filename
    content = await file.read()
    
    # Analyze CSV headers and stats
    try:
        import io
        import pandas as pd
        df = pd.read_csv(io.BytesIO(content), nrows=100)
        
        # Look for standard columns
        from dataset_parser import detect_columns
        mapping = detect_columns(df)
        
        from dataset_quality import score_coverage, score_completeness, score_resolution, score_length, score_replay
        available = list(mapping.keys())
        
        cov = score_coverage(available)
        comp = score_completeness(df, available)
        res = score_resolution(df)
        length_score = score_length(df)
        rep = score_replay(available)
        
        total = cov + comp + res + length_score + rep
        
        if total >= 80: grade = 'A'
        elif total >= 60: grade = 'B'
        elif total >= 40: grade = 'C'
        elif total >= 20: grade = 'D'
        else: grade = 'F'
        
        return {
            "success": True,
            "filename": filename,
            "columns": list(df.columns),
            "rows": len(df),
            "detected_variables": available,
            "quality_score": round(total, 1),
            "grade": grade,
            "breakdown": {
                "coverage": round(cov, 1),
                "completeness": round(comp, 1),
                "resolution": round(res, 1),
                "length": round(length_score, 1),
                "replay": round(rep, 1)
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

# Mount static files at root for direct local server viewing
@app.get("/")
def read_root():
    return {
        "message": "AI7 Digital Bioreactor Web API is running.",
        "endpoints": ["/status", "/reset", "/step", "/analyze-file"],
        "instructions": "Open index.html in your browser to view the Control Center."
    }

# Startup logic
if __name__ == "__main__":
    import uvicorn
    # Bind to port 8000
    print("[AI7 BRIDGE] Launching local FastAPI bridge on http://localhost:8000...")
    uvicorn.run(app, host="127.0.0.1", port=8000)
