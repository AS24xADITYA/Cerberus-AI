from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import os

from data.db import get_db
from attack_intelligence.knowledge_base import get_kb

app = FastAPI(title="Cerberus AI Defense Lab API")

@app.get("/api/dashboard/summary")
def get_summary():
    db = get_db()
    return db.get_dashboard_summary()

@app.get("/api/attacks")
def get_attacks():
    kb = get_kb()
    return [record.model_dump() for record in kb.records.values()]

@app.get("/api/attacks/{attack_id}")
def get_attack(attack_id: str):
    kb = get_kb()
    record = kb.get(attack_id)
    if not record:
        raise HTTPException(status_code=404, detail="Attack not found")
    return record.model_dump()

from fastapi import BackgroundTasks
import pandas as pd

class GenerateRequest(BaseModel):
    family: str
    count: int
    intensity: float

@app.post("/api/redteam/generate")
def generate_attacks(req: GenerateRequest):
    import ast
    try:
        customers = pd.read_csv("data/raw/customers.csv").head(10)
        merchants = pd.read_csv("data/raw/merchants.csv").head(10)
        
        # Convert stringified lists back to python lists
        for col in ['typical_amount_range', 'typical_merchants', 'typical_recipients', 'active_hours', 'typical_locations', 'device_ids']:
            if col in customers.columns:
                customers[col] = customers[col].apply(lambda x: ast.literal_eval(x) if isinstance(x, str) else x)
    except FileNotFoundError:
        raise HTTPException(status_code=400, detail="Baseline data not found! Please run the pipeline first.")
        
    recipients = pd.DataFrame([{"recipient_id": "r1", "account_id": "a1", "relationship_age_days": 10, "is_international": False}])
    
    from red_team.generator import generate_batch
    from attack_intelligence.taxonomy import AttackFamily
    fams = [f.value for f in AttackFamily] if req.family == "All" else [req.family]
    
    new_txns = generate_batch(customers, merchants, recipients, fams, 
                             count_per_family=int(req.count/len(fams)) if req.family == "All" else req.count, 
                             intensity=req.intensity, split="attack_gen")
                             
    db = get_db()
    db.insert_transactions(new_txns)
    
    return {"status": "success", "count": len(new_txns)}

@app.get("/api/transactions")
def get_transactions(limit: int = 100):
    db = get_db()
    # We want fraud transactions that have risk scores for the blue team lab
    df = db.get_transactions(limit=limit*5) # Fetch more to ensure we get fraud
    if df.empty:
        return []
    fraud_df = df[df['label_ground_truth'] == 'fraud']
    return fraud_df.head(limit).to_dict('records')

@app.get("/api/transactions/{transaction_id}")
def get_transaction(transaction_id: str):
    db = get_db()
    txn = db.get_transaction_by_id(transaction_id)
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn

@app.get("/api/evaluation/runs")
def get_evaluation_runs():
    db = get_db()
    df = db.get_evaluation_runs()
    return df.to_dict('records')

@app.post("/api/pipeline/run-full")
def run_full_pipeline(background_tasks: BackgroundTasks):
    import subprocess, sys
    def run_script():
        subprocess.run([sys.executable, "scripts/run_pipeline.py", "--reset"])
    background_tasks.add_task(run_script)
    return {"status": "success", "message": "Pipeline triggered with reset."}

@app.post("/api/pipeline/retrain")
def run_retrain_pipeline(background_tasks: BackgroundTasks):
    import subprocess, sys
    def run_script():
        subprocess.run([sys.executable, "scripts/run_pipeline.py"])
    background_tasks.add_task(run_script)
    return {"status": "success", "message": "Retraining triggered."}

# Serve Frontend static files
os.makedirs("frontend", exist_ok=True)
app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/{full_path:path}")
def serve_frontend(full_path: str):
    if full_path.startswith("api"):
        raise HTTPException(status_code=404, detail="API route not found")
    if not os.path.exists(f"frontend/{full_path}") and full_path != "":
        return FileResponse("frontend/index.html")
    file_path = f"frontend/{full_path}" if full_path else "frontend/index.html"
    return FileResponse(file_path)
