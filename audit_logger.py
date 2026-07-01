"""
Audit Logger - FDA-Compliant Event Tracking for AI7 Bioreactor
Records Safety Overrides, Breakthrough Events, and Control Decisions.
"""

import os
import csv
import datetime

class AuditLogger:
    def __init__(self, log_dir="data/audits"):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        self.log_file = os.path.join(
            log_dir, 
            f"audit_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        # Initialize headers
        self._init_log()

    def _init_log(self):
        headers = [
            "timestamp", "step", "status", "biomass", "DO", "pH", 
            "ai_action", "final_action", "reason"
        ]
        with open(self.log_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(headers)

    def log_event(self, step, state, ai_action, final_action, status, reason):
        """
        Record a control event.
        state mapping: [Time, X, S, P, DO, pH, T, L, F, N]
        """
        X, DO, pH = state[1], state[4], state[5]
        
        row = [
            datetime.datetime.now().isoformat(),
            step,
            status,
            round(X, 3),
            round(DO, 1),
            round(pH, 2),
            str(ai_action),
            str(final_action),
            reason
        ]
        
        with open(self.log_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(row)
        
        if status in ["OVERRIDDEN", "REJECTED"]:
            print(f"  [SAFETY EVENT] Step {step}: {reason}")
        elif status == "BREAKTHROUGH":
            print(f"  [BREAKTHROUGH] Step {step}: {reason}")

if __name__ == "__main__":
    # Test Logger
    logger = AuditLogger()
    mock_state = [0, 0.5, 5, 0, 50, 7.0, 37, 0, 0.2, 0]
    logger.log_event(1, mock_state, [0.05, 0, 0, 0, 0], [0, 0, 0, 0, 0], "OVERRIDDEN", "pH Redline")
    print(f"Audit log saved to: {logger.log_file}")
