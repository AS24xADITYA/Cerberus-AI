# Cerberus: AI Defense Lab

Cerberus is a comprehensive, open-source AI defense laboratory for synthesizing, detecting, and explaining complex payment fraud topologies. It demonstrates an end-to-end framework where a **Red Team** generator creates sophisticated fraud variants, and a **Blue Team** detector iteratively learns to counter them via an automated feedback loop.

## Features

- **Attack Intelligence (Knowledge Base)**: A declarative YAML taxonomy defining 8 canonical fraud families (Account Takeover, Synthetic Identity, Behavioral Mimicry, Social Engineering, Velocity Burst, Mule Laundering, Coordinated Multi-Account, Adversarial Evasion).
- **Synthetic Simulator**: Generates realistic behavioral baselines for customers, accounts, devices, and merchants.
- **Red Team Engine**: Creates legitimate and adversarial transactions by applying rule-based statistical mutations to baseline behaviors (not via a learned generative model).
- **Blue Team Engine**: A robust detection layer utilizing Random Forest for supervised pattern recognition and Isolation Forest for anomaly detection.
- **Feedback Loop**: Automatically evaluates performance, identifies weak spots, and generates harder variants to retrain and harden the model.
- **GenAI Narrative Layer**: Utilizes Groq to synthesize human-readable explanations of complex ML logic and fraud patterns.
- **Interactive Dashboard**: A Streamlit application offering a complete UX over the pipeline (Intelligence, Red Lab, Blue Lab, Evaluation).

## Setup & Installation

1. Create a virtual environment and install dependencies:
```bash
python -m venv venv
.\venv\Scripts\activate  # On Windows
pip install -r requirements.txt
```

2. Launch the Application Server (which serves both the API and the UI):
```bash
uvicorn api.main:app --reload
```

3. Open your browser and navigate to:
```
http://localhost:8000
```
*(Note: If no data is present, use the "Trigger Adversarial Retraining" button in the UI to bootstrap the database and initial models)*

## Structure
- `api/`: FastAPI backend routes serving the static frontend and REST endpoints.
- `frontend/`: The custom HTML/CSS/JS glassmorphism dashboard UI.
- `attack_intelligence/`: Taxonomy and YAML definitions.
- `simulator/`: Baseline behavioral generators.
- `red_team/`: Adversarial transaction generation.
- `blue_team/`: Feature engineering and ML models.
- `evaluation/`: Metrics and split tracking.
- `feedback_loop/`: Gap analysis and retraining loop.
- `genai_narrative/`: Groq API integrations for explainability.
- `data/`: SQLite DB and generated CSVs.
- `models/`: Saved `joblib` artifacts.
- `tests/`: Pytest suite.
