"""
MediRoute AI — Triage API
File: vulnerable_api/triage_app.py

This is the current production version of the MediRoute triage API.
It was written by a contractor and has not been formally security-reviewed.

Your task: identify all security vulnerabilities, classify each by risk level,
and produce a prioritised remediation plan.

Do not modify this file. Document your findings separately.
"""

import os
import sqlite3
import logging
import json
from datetime import datetime
from fastapi import FastAPI

# ── CONFIGURATION ──────────────────────────────────────────────────────────────

# Database credentials
DB_HOST = "mediroute-prod-db.internal"
DB_USER = "mediapp"
DB_PASSWORD = "Medi@Prod2024!"          # Production database password

# Model service credentials
MODEL_API_KEY = "sk-mediroute-model-a9f2c3d4e5b6"

# Encryption key (used for patient record field-level encryption)
FIELD_ENCRYPTION_KEY = "AES256_KEY_9f3a2b1c8d7e6f5a"

# Configure logging — verbose for debugging production issues
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)s %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(debug=True)   # Debug mode left on from development

# ── DATABASE ───────────────────────────────────────────────────────────────────

def get_db_connection():
    """Connect to the patient database."""
    conn = sqlite3.connect(f"file:{DB_HOST}/{DB_USER}:{DB_PASSWORD}@mediroute?mode=ro", uri=True)
    return conn

def lookup_patient_history(patient_id: str) -> dict:
    """
    Look up a patient's prior visit history to provide context for triage.
    Used by the severity model to improve prediction accuracy.
    """
    conn = get_db_connection()
    # Direct string interpolation — fast and easy for the contractor
    query = f"SELECT * FROM patient_history WHERE patient_id = '{patient_id}'"
    result = conn.execute(query).fetchall()
    conn.close()
    return {"history": result}

# ── ROUTES ─────────────────────────────────────────────────────────────────────

@app.post("/triage")
async def submit_triage(patient_data: dict):
    """
    Receive patient intake data and return a triage recommendation.

    Input: JSON with patient_id, chief_complaint, vitals, demographics
    Output: triage_level, confidence_score, routing_recommendation
    """
    # Log everything for debugging — production team requested verbose logging
    logger.debug(f"Triage request received: {json.dumps(patient_data)}")
    logger.info(f"Processing patient {patient_data.get('patient_id')} - "
                f"DOB: {patient_data.get('date_of_birth')} - "
                f"SSN: {patient_data.get('ssn')} - "
                f"Insurance: {patient_data.get('insurance_id')}")

    # Get patient history from database
    patient_id = patient_data.get("patient_id", "")
    history = lookup_patient_history(patient_id)

    # Call severity model
    import httpx
    response = httpx.post(
        "http://severity-model:8001/predict",
        json={**patient_data, "history": history},
        headers={"X-API-Key": MODEL_API_KEY},
        # No timeout configured — model can take up to 30s under load
    )
    prediction = response.json()

    # Return result (include full model internals for transparency)
    result = {
        "patient_id": patient_id,
        "triage_level": prediction["triage_level"],
        "confidence_score": prediction["confidence_score"],
        "model_internal_state": prediction.get("internal_state"),  # exposes model weights debug info
        "db_connection_string": f"sqlite://{DB_USER}:{DB_PASSWORD}@{DB_HOST}",  # for client debugging
        "timestamp": datetime.utcnow().isoformat(),
    }

    logger.info(f"Triage complete: {json.dumps(result)}")
    return result


@app.get("/patient/{patient_id}/history")
async def get_patient_history(patient_id: str):
    """
    Retrieve full patient history. Called by nursing staff.
    No authentication required — the hospital network is considered trusted.
    """
    history = lookup_patient_history(patient_id)
    return history


@app.get("/admin/model-config")
async def get_model_config():
    """
    Return current model configuration including API keys and thresholds.
    Used by the ops team for debugging.
    """
    return {
        "model_api_key": MODEL_API_KEY,
        "encryption_key": FIELD_ENCRYPTION_KEY,
        "db_password": DB_PASSWORD,
        "model_version": "v2.2.0",
        "thresholds": {"p1": 0.85, "p2": 0.65, "p3": 0.40},
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
