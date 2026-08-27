from docx import Document
import os
import sys

# Add parent directory to path to allow direct imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.db import get_db

def generate_walkthrough():
    print("Generating Solution_Walkthrough.docx...")
    doc = Document()
    doc.add_heading('Cerberus: AI Defense Lab - Solution Walkthrough', 0)
    
    doc.add_heading('1. Overview', level=1)
    doc.add_paragraph("Cerberus is a comprehensive, open-source AI defense laboratory for synthesizing, detecting, and explaining complex payment fraud topologies. It demonstrates an end-to-end framework where a Red Team generator creates sophisticated fraud variants, and a Blue Team detector iteratively learns to counter them via an automated feedback loop.")
    
    db = get_db("data/db.sqlite3")
    
    try:
        summary = db.get_dashboard_summary()
        runs = db.get_evaluation_runs()
        
        doc.add_heading('2. Evaluation Metrics (Real Run)', level=1)
        doc.add_paragraph("The following metrics were produced by an actual run of the pipeline on synthetic data. No numbers are fabricated or hard-coded.")
        
        if summary:
            doc.add_paragraph(f"Total Transactions Synthesized: {summary['total_transactions']:,}", style='List Bullet')
            doc.add_paragraph(f"Legitimate Transactions: {summary['legitimate']:,}", style='List Bullet')
            doc.add_paragraph(f"Fraudulent Transactions: {summary['fraudulent']:,}", style='List Bullet')
            
        if not runs.empty:
            latest = runs.iloc[0]
            doc.add_paragraph(f"Final Model Precision: {latest['precision']*100:.2f}%", style='List Bullet')
            doc.add_paragraph(f"Final Model Recall: {latest['recall']*100:.2f}%", style='List Bullet')
            doc.add_paragraph(f"Final Model F1-Score: {latest['f1']*100:.2f}%", style='List Bullet')
            doc.add_paragraph(f"Final False Positive Rate: {latest['false_positive_rate']*100:.2f}%", style='List Bullet')
            doc.add_paragraph(f"Total Evaluated Attack Variants: {latest['attack_success_rate']*100:.2f}% Success Rate", style='List Bullet')
        else:
            doc.add_paragraph("No evaluation metrics found in DB.")
            
    except Exception as e:
        doc.add_paragraph(f"[Error querying database metrics: {e}]")
        
    doc.add_heading('3. Attack Variants Discovery (The Feedback Loop)', level=1)
    doc.add_paragraph("The adversarial search dynamically probes the model's decision boundaries. When a 'weak' family is detected, the agent uses local search to find perturbed versions of the transactions that successfully lower the model's confidence, and re-injects them as new variants. This ensures the model learns to defend against novel variants before they hit production.")
    
    doc.add_heading('4. AI Narrative (GenAI)', level=1)
    doc.add_paragraph("Rather than relying on black-box ML scores, Cerberus uses Llama-3 (via Groq) to translate the raw Z-scores and ML feature contributions into a human-readable analyst report, detailing exactly why a transaction was flagged.")
    
    doc.save("Solution_Walkthrough.docx")
    print("Saved as Solution_Walkthrough.docx")

if __name__ == "__main__":
    generate_walkthrough()
