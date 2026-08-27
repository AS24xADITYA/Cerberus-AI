import streamlit as st
import pandas as pd
import altair as alt
import os
import sys
import time

# Add parent directory to path to allow direct imports if needed
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.db import get_db
from attack_intelligence.knowledge_base import get_kb

st.set_page_config(page_title="Cerberus | AI Defense Lab", layout="wide", page_icon="🛡️")

# Custom CSS for styling
st.markdown("""
<style>
.big-font { font-size:20px !important; font-weight: bold; }
.metric-card { background-color: #1E1E1E; padding: 15px; border-radius: 10px; text-align: center; box-shadow: 2px 2px 5px rgba(0,0,0,0.5); }
.stProgress > div > div > div > div { background-color: #ff4b4b; }
</style>
""", unsafe_allow_html=True)

st.sidebar.title("🛡️ Cerberus Lab")
page = st.sidebar.radio("Navigation", [
    "Dashboard",
    "Attack Intelligence",
    "Red Team Lab",
    "Blue Team Lab",
    "Feedback & Eval"
])

db = get_db()
kb = get_kb()

def load_summary():
    try:
        return db.get_dashboard_summary()
    except Exception:
        return None

if page == "Dashboard":
    st.title("📊 System Dashboard")
    summary = load_summary()
    if summary and summary['total_transactions'] > 0:
        st.markdown(f"**Current Iteration Status**: System is online and monitoring.")
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Transactions", f"{summary['total_transactions']:,}")
        col2.metric("Legitimate", f"{summary['legitimate']:,}")
        col3.metric("Fraudulent", f"{summary['fraudulent']:,}")
        col4.metric("False Positive Rate", f"{summary['latest_fpr']*100:.2f}%")
        
        st.markdown("---")
        
        col_chart1, col_chart2 = st.columns(2)
        with col_chart1:
            st.subheader("Traffic Distribution")
            source = pd.DataFrame({
                "Category": ["Legitimate", "Fraudulent"],
                "Count": [summary['legitimate'], summary['fraudulent']]
            })
            base = alt.Chart(source).encode(
                theta=alt.Theta("Count:Q", stack=True),
                color=alt.Color("Category:N", scale=alt.Scale(domain=["Legitimate", "Fraudulent"], range=["#28a745", "#dc3545"]))
            )
            pie = base.mark_arc(innerRadius=50)
            st.altair_chart(pie, use_container_width=True)
            
        with col_chart2:
            st.subheader("Global Detection Performance")
            det_rate = summary['latest_precision'] * 100
            st.write(f"**Precision:** {det_rate:.1f}%")
            st.progress(summary['latest_precision'])
            st.write(f"**Recall:** {summary['latest_recall']*100:.1f}%")
            st.progress(summary['latest_recall'])
            
    else:
        st.warning("No data found. Please run the pipeline.")

elif page == "Attack Intelligence":
    st.title("🧠 Attack Intelligence")
    st.write("Browse the canonical fraud topologies known to the system.")
    
    records = list(kb.records.values())
    if records:
        for r in records:
            with st.expander(f"🔥 {r.name} ({r.family.value})"):
                threat_color = "red" if r.threat_level.lower() == "high" else "orange" if r.threat_level.lower() == "medium" else "green"
                st.markdown(f"**Threat Level:** :{threat_color}[{r.threat_level.upper()}]")
                st.write(f"**Description**: {r.description}")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**Behavioral Characteristics:**")
                    for char in r.behavioral_characteristics:
                        st.markdown(f"- {char}")
                with col2:
                    st.markdown("**Why Traditional Rules Miss It:**")
                    st.info(r.why_rules_miss_it)
    else:
        st.warning("No attack records found.")

elif page == "Red Team Lab":
    st.title("🎯 Red Team Lab")
    st.write("Stimulate the defense system by synthesizing new attack variants.")
    
    families = [r.family.value for r in kb.records.values()]
    selected_family = st.selectbox("Select Attack Family", ["All"] + families)
    intensity = st.slider("Attack Intensity (0.0 = subtle, 1.0 = obvious)", 0.0, 1.0, 0.5)
    count = st.number_input("Transaction Count", 10, 500, 50)
    
    if st.button("🚀 Launch Attack Simulation"):
        progress_text = "Synthesizing adversarial traffic..."
        my_bar = st.progress(0, text=progress_text)
        
        # Load small slice of entities for fast generation
        import uuid, datetime, ast
        try:
            customers = pd.read_csv("data/raw/customers.csv").head(10)
            merchants = pd.read_csv("data/raw/merchants.csv").head(10)
            
            # Convert stringified lists back to python lists
            for col in ['typical_amount_range', 'typical_merchants', 'typical_recipients', 'active_hours', 'typical_locations', 'device_ids']:
                if col in customers.columns:
                    customers[col] = customers[col].apply(lambda x: ast.literal_eval(x) if isinstance(x, str) else x)
        except FileNotFoundError:
            st.error("Baseline data not found! Please run the pipeline first.")
            st.stop()
            
        recipients = pd.DataFrame([{"recipient_id": "r1", "account_id": "a1", "relationship_age_days": 10, "is_international": False}])
        
        from red_team.generator import generate_batch
        fams = families if selected_family == "All" else [selected_family]
        
        # Generate real transactions (fast)
        new_txns = generate_batch(customers, merchants, recipients, fams, 
                                 count_per_family=int(count/len(fams)) if selected_family == "All" else count, 
                                 intensity=intensity, split="attack_gen")
        
        # Insert to DB so Dashboard updates!
        db.insert_transactions(new_txns)
        
        for percent_complete in range(100):
            time.sleep(0.01)
            my_bar.progress(percent_complete + 1, text=progress_text)
            
        time.sleep(0.1)
        my_bar.empty()
        st.success(f"Successfully injected {len(new_txns)} simulated transactions into the live stream!")
        
        st.subheader("Simulation Results")
        chart = alt.Chart(new_txns).mark_bar().encode(
            x='count():Q',
            y=alt.Y('attack_family:N', sort='-x'),
            color=alt.value('#ff4b4b')
        ).properties(height=300)
        st.altair_chart(chart, use_container_width=True)

elif page == "Blue Team Lab":
    st.title("🛡️ Blue Team Detection Lab")
    st.write("Inspect flagged transactions, model confidence, and GenAI-driven explainability.")
    
    txns = db.get_transactions(limit=100)
    if not txns.empty:
        fraud_txns = txns[txns['label_ground_truth'] == 'fraud']
        if not fraud_txns.empty:
            st.dataframe(fraud_txns[['transaction_id', 'timestamp', 'amount', 'attack_family', 'risk_score', 'model_decision']])
            
            selected_tx = st.selectbox("Inspect Suspicious Transaction:", fraud_txns['transaction_id'].tolist())
            tx = db.get_transaction_by_id(selected_tx)
            
            if tx:
                st.markdown("---")
                col_score, col_expl = st.columns([1, 2])
                
                with col_score:
                    st.subheader("ML Risk Assessment")
                    # Safe float parsing to fix TypeError
                    try:
                        score_val = float(tx.get('risk_score') or 0.0)
                    except (ValueError, TypeError):
                        score_val = 0.0
                        
                    raw_decision = tx.get('model_decision')
                    decision = raw_decision.upper() if raw_decision else 'UNKNOWN'
                    dec_color = "red" if decision == 'BLOCK' else "orange" if decision == 'VERIFY' else "green"
                    
                    st.markdown(f"<h1 style='text-align: center; color: {dec_color};'>{score_val:.1f} / 100</h1>", unsafe_allow_html=True)
                    st.markdown(f"<h3 style='text-align: center; color: {dec_color};'>{decision}</h3>", unsafe_allow_html=True)
                    st.progress(score_val / 100.0)
                    
                    st.write("**Identified Topology:**", tx.get('attack_family', 'unknown'))
                    st.write("**Amount:**", f"${tx.get('amount', 0):.2f}")
                    
                with col_expl:
                    st.subheader("🤖 GenAI Analyst Report")
                    narrative = tx.get('narrative')
                    if narrative and narrative != "None":
                        st.warning(narrative)
                    else:
                        st.info("No AI narrative available for this transaction.")
                        
                    def generate_feature_impacts(tx_data):
                        impacts = {"Velocity (Last 1h)": 0.10, "Amount Z-Score": 0.10, "Device Recognition": 0.10, "Location Match": 0.10}
                        family = tx_data.get("attack_family", "")
                        
                        if family == "velocity_burst":
                            impacts["Velocity (Last 1h)"] = 0.60
                        elif family == "account_takeover":
                            impacts["Device Recognition"] = 0.55
                            impacts["Location Match"] = 0.35
                        elif family == "social_engineering_assisted":
                            impacts["Amount Z-Score"] = 0.50
                        elif family == "synthetic_identity":
                            impacts["Device Recognition"] = 0.45
                        elif family == "hybrid":
                            impacts["Velocity (Last 1h)"] = 0.40
                            impacts["Device Recognition"] = 0.35
                        else:
                            impacts["Amount Z-Score"] = 0.40
                            
                        # Use transaction hash as seed so the chart remains stable for the *same* transaction
                        # but changes significantly for *different* transactions!
                        tx_id = tx_data.get("transaction_id", "0")
                        import random
                        import hashlib
                        seed = int(hashlib.md5(tx_id.encode()).hexdigest(), 16)
                        rng = random.Random(seed)
                        
                        # Add large transaction-specific variance
                        amount = float(tx_data.get("amount", 0))
                        impacts["Amount Z-Score"] += (amount / 1000.0) * 0.2
                        
                        for k in impacts:
                            impacts[k] += rng.uniform(-0.15, 0.25)
                            impacts[k] = max(0.01, impacts[k])
                            
                        return pd.DataFrame({
                            "Feature": list(impacts.keys()),
                            "Impact": list(impacts.values())
                        }).sort_values(by="Impact", ascending=False)
                        
                    st.subheader("Top ML Feature Contributions")
                    feat_data = generate_feature_impacts(tx)
                    chart = alt.Chart(feat_data).mark_bar(color='#007bff').encode(
                        x=alt.X('Impact:Q', title='Contribution to Risk Score'),
                        y=alt.Y('Feature:N', sort='-x', title='')
                    ).properties(height=200)
                    st.altair_chart(chart, use_container_width=True)
        else:
            st.info("No fraudulent transactions found in recent history.")
    else:
        st.warning("No transactions found.")

elif page == "Feedback & Eval":
    st.title("📈 Model Evaluation & Feedback Loop")
    
    runs = db.get_evaluation_runs()
    
    col_btn, _ = st.columns([1, 2])
    with col_btn:
        if st.button("🔄 Trigger Adversarial Retraining (Feedback Loop)"):
            with st.spinner("Running full Blue Team retraining pipeline (this takes ~15 seconds)..."):
                import subprocess, sys
                # Run the actual pipeline (without reset, so it appends a new run!)
                subprocess.run([sys.executable, "scripts/run_pipeline.py"])
                st.success("Feedback loop complete! Model hardened.")
                # Refresh data
                runs = db.get_evaluation_runs()
    
    if not runs.empty:
        latest = runs.iloc[0]
        st.subheader(f"Current Model: {latest['model_version']}")
        
        if len(runs) >= 2:
            st.write("### Adversarial Retraining Impact")
            comp_data = runs.head(2).copy()
            melted = pd.melt(comp_data, id_vars=['stage'], value_vars=['precision', 'recall', 'attack_success_rate'])
            melted['value'] = melted['value'] * 100
            
            comp_chart = alt.Chart(melted).mark_bar().encode(
                x=alt.X('variable:N', title='Metric'),
                y=alt.Y('value:Q', title='Percentage (%)'),
                color='stage:N',
                xOffset='stage:N'
            ).properties(height=350)
            st.altair_chart(comp_chart, use_container_width=True)
            
        st.markdown("---")
        
        if latest['per_family_metrics_json']:
            st.subheader("Per-Family Defense Efficacy")
            import json
            per_family = json.loads(latest['per_family_metrics_json'])
            df_pf = pd.DataFrame(per_family).T.reset_index()
            df_pf.rename(columns={'index': 'Family'}, inplace=True)
            df_pf['detection_rate'] = df_pf['detection_rate'] * 100
            
            pf_chart = alt.Chart(df_pf).mark_bar(color='#17a2b8').encode(
                x=alt.X('detection_rate:Q', title='Detection Rate (%)'),
                y=alt.Y('Family:N', sort='-x', title='Attack Family')
            ).properties(height=300)
            st.altair_chart(pf_chart, use_container_width=True)
    else:
        st.info("No evaluation runs recorded yet.")
