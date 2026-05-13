# IDSS Build Log — Supplementary Reference
Upload this alongside IDSS_Complete_Developer_Reference.pdf in new chats.
Last updated: April 30, 2026

---

## CRITICAL: READ THIS FIRST
This document is the continuation guide. The main PDF (IDSS_Complete_Developer_Reference.pdf) 
has the full spec. This document has what was actually built, what was changed from spec, 
and exactly where we stopped.

---

## Current Build Status
ALL 9 PHASES COMPLETE on synthetic data. Awaiting real data from Tasmay.
Phase 10 (UI polish) — FULLY COMPLETE.
NSSM deployment — NOT done yet. Deliberately deferred until real data arrives from Tasmay.

---

## What Is Built and Working
- FastAPI backend running on port 8000, all 5 endpoints working
- SQLite database with all 7 tables
- 150 synthetic training records in analogues table
- NLP Layer 1 fully working (8 entity types extracting correctly)
- NLP Layer 2 infrastructure ready (no training data yet — pending Tasmay)
- NLP Layer 3 infrastructure ready (no API key yet — pending Tasmay)
- nlp/engine.py orchestrating all 3 layers correctly
- FAISS index with 150 vectors at models/v1/faiss.index
- All 4 ML models trained and serialised at models/v1/
- Full 7-step pipeline working end-to-end (pipeline/run.py)
- Streamlit dashboard on port 8501 — ALL 7 PAGES WORKING
- xlsx ingestor at data/ingestion/xlsx_ingestor.py
- scripts/ingest_xlsx.py, scripts/retrain_all.py, scripts/evaluate_models.py all working
- Full UI polish complete (Phase 10) — all components and pages rewritten
- NSSM deployment NOT done yet — deferred until real data from Tasmay

---

## Verified Test Results
Running this curl against the API returns full predictions in 0.22s:
curl -X POST http://localhost:8000/analyse -H "Content-Type: application/json" \
-d "{\"enquiry_date\": \"2025-01-15\", \"client_name\": \"Test EPC Ltd\", 
\"project_description\": \"Supply and install 200 units of galvanised steel flanges 
for EPC contractor at refinery site in Rajasthan, delivery within 14 weeks, INR billing, 
compliance with ASME B16.5\", \"product_category\": \"Cat_B_Flanges\", 
\"region\": \"North_India\", \"sales_stage\": \"Proposal\", \"quoted_value\": 5000000, 
\"quote_date\": \"2025-01-15\", \"probability_tier\": \"High\", 
\"win_probability_pct\": 75, \"currency_overall\": \"INR\", \"fx_rate_overall\": 1.0, 
\"india_share_pct\": 100, \"currency_india\": \"INR\", \"fx_rate_india\": 1.0, 
\"total_sales_value_overall\": 5000000, \"total_sales_value_india\": 5000000}"

Expected response includes:
- cost P50 around 4.38M INR with all 4 components
- margin P50 around 15.8%
- risk label Low
- 10 analogues
- fallback_flags: []
- runtime_seconds under 1.0

---

## Bugs Fixed (Not In Original Spec)
1. models/m1_cost/predict.py
   WRONG:   from typing import dict as Dict, Optional
   FIXED:   from typing import Optional

2. pipeline/run.py
   WRONG:   total_revenue_inr = enquiry.total_sales_value_overall_inr or ...
   FIXED:   total_revenue_inr = getattr(enquiry, 'total_sales_value_overall_inr', None) or ...

3. models/m1_cost/train.py
   WRONG:   method="jackknife"  (MAPIE version changed)
   FIXED:   method="plus"

4. dashboard/app.py
   ADDED:   CSS to hide Streamlit auto-detected sidebar nav
   st.markdown('<style>[data-testid="stSidebarNav"]{display:none}</style>', 
               unsafe_allow_html=True)

---

## Model Evaluation Results (v1, synthetic data)
M1 Cost:          FAIL — materials 16.3%, labour 23.8%, logistics 43.9%, overhead 57.6%
M2 PO Cash Flow:  PASS — 1.89 weeks MAE
M2 Likely:        FAIL — 2.36 weeks MAE
M3 Margin:        PASS — 6.76pp MAE
M4 Risk:          FAIL — AUC 0.448
ALL FAILURES ARE EXPECTED — spec Section 20 explicitly states synthetic data 
will produce lower accuracy. Will improve with real data from Tasmay.

---

## UI Polish — COMPLETE (Phase 10)
All files rewritten in the industrial precision dark theme.

### Design Direction
- Theme: Industrial precision dark — mission-critical software aesthetic
- Background: #0D1117 (deep charcoal)
- Accent: #F59E0B (electric amber) for key numbers and CTAs
- Secondary: #60A5FA (cool blue) for info elements
- Fonts: DM Mono (numbers/IDs/mono), Outfit (headings/body)
- Both fonts loaded from Google Fonts CDN
- Aggressive st.markdown CSS injection used throughout
- Custom role selector screen on load (no default role — user must pick)
- Custom IDSS logo in sidebar with tagline

### All Files Rewritten
1. dashboard/app.py — DONE
   - Global CSS injected (all Streamlit components restyled)
   - Role selector screen (shows when no ?role= param in URL)
   - Sidebar hidden on login screen via CSS
   - Custom sidebar with IDSS branding and role badge
   - Button-based navigation (not st.radio)
   - Switch Role button at bottom of sidebar

2. dashboard/components/role_gate.py — DONE
   - get_role() reads from st.session_state
   - require_role() hierarchy check works same way

3. dashboard/components/currency_display.py — DONE

4. dashboard/components/cashflow_chart.py — DONE

5. dashboard/components/shap_display.py — DONE

6. dashboard/pages/01_new_enquiry.py — DONE

7. dashboard/pages/02_results.py — DONE

8. dashboard/pages/03_history.py — DONE

9. dashboard/pages/04_analogues.py — DONE

10. dashboard/pages/05_override.py — DONE

11. dashboard/pages/06_audit_log.py — DONE

12. dashboard/pages/07_admin.py — DONE

### Notes on Role Selector
The role selector screen appears when Streamlit is accessed directly (not via SharePoint).
In production, SharePoint iframes pass ?role=sales / ?role=engineering etc. in the URL —
users go straight in without ever seeing the selector. The selector is a dev/testing 
convenience only. Role gating is display-only (see spec Section 20) — actual access 
control is handled by SharePoint permissions at the organisational level.

---

## File Structure (complete)
D:\idss\
├── api\
│   ├── main.py
│   ├── routers\ (analyse.py, similar.py, override.py, history.py, health.py)
│   ├── schemas\ (enquiry.py, financial.py, prediction.py, override.py)
│   └── dependencies\ (db.py, models.py)
├── nlp\
│   ├── engine.py
│   ├── layer1_rules\ (ruler.py, patterns.jsonl, gazetteer\)
│   ├── layer2_ner\ (ner.py — skeleton only, no trained model)
│   ├── layer3_api\ (fallback.py, examples.yaml)
│   └── embeddings\ (composite.py)
├── models\
│   ├── m1_cost\ (features.py, train.py, predict.py)
│   ├── m2_cashflow\ (award_date.py, assembler.py, train.py)
│   ├── m3_margin\ (features.py, train.py, predict.py)
│   ├── m4_risk\ (features.py, train.py, predict.py)
│   └── v1\ (all .pkl files — gitignored)
├── retrieval\
│   ├── index_manager.py
│   ├── search.py
│   └── keyword_fallback.py
├── pipeline\
│   └── run.py
├── dashboard\
│   ├── app.py
│   ├── components\
│   │   ├── role_gate.py
│   │   ├── currency_display.py
│   │   ├── cashflow_chart.py
│   │   └── shap_display.py
│   └── pages\
│       ├── 01_new_enquiry.py
│       ├── 02_results.py
│       ├── 03_history.py
│       ├── 04_analogues.py
│       ├── 05_override.py
│       ├── 06_audit_log.py
│       └── 07_admin.py
├── data\
│   ├── models.py (SQLAlchemy ORM — all 7 tables)
│   └── ingestion\ (xlsx_ingestor.py)
├── scripts\
│   ├── generate_synthetic_data.py
│   ├── rebuild_index.py
│   ├── retrain_all.py
│   ├── evaluate_models.py
│   └── ingest_xlsx.py
├── config\
│   ├── app.yaml, nlp.yaml, models.yaml, retrieval.yaml
├── alembic\ (migrations — working)
├── docs\
│   └── IDSS_Build_Log.md (THIS FILE)
├── .env
└── requirements.txt

---

## How To Start The System
Terminal 1 (API):
  d:\idss\venv\Scripts\activate.bat
  uvicorn api.main:app --reload --port 8000

Terminal 2 (Dashboard):
  d:\idss\venv\Scripts\activate.bat
  streamlit run dashboard/app.py --server.port 8501

---

## Pending From Tasmay
- Real historical project records (xlsx) — CRITICAL, needed to retrain to v2
- Product category vocabulary (currently using Cat_A through Cat_H placeholders)
- Region vocabulary (currently using generic names)
- Annotated NLP training data (for Layer 2 fine-tuning)
- Anthropic API key (for NLP Layer 3)
- Columns U-AB documentation from the xlsx

## When Real Data Arrives
1. python scripts/ingest_xlsx.py --file path/to/file.xlsx --write-db
2. python scripts/rebuild_index.py --version v2
3. python scripts/retrain_all.py --version v2
4. Update CURRENT_MODEL_VERSION=v2 in .env
5. Restart API — done

## After Real Data is Ingested and v2 is Trained
- Proceed with NSSM deployment on Windows Server (see spec Section 13.4)
- Set up SharePoint iframe embed with correct ?role= params per team page
- NSSM was deliberately deferred until v2 is ready — no point deploying 
  synthetic-data models to production

venv\Scripts\activate
uvicorn api.main:app --reload --port 8000


streamlit run dashboard/app.py --server.port 8501




  Enquiry 3 — Government water treatment, low complexity:

Client Name: Maharashtra Jeevan Pradhikaran
Product Category: Cat_C_Pipework
Region: West_India
Sales Stage: Qualified
Channel: Tender
Enquiry Date: today
Quote Date: today
Probability Tier: Medium
Win Probability: 45
Project Description:

Supply of 500 metres of carbon steel pipework and fittings for water treatment plant in Pune, Maharashtra. Standard scope, BIS 1239 compliance mandatory. INR billing. Delivery within 8 weeks. No FAT required.

Quoted Value: 2500000
Currency Overall: INR
Total Sales Value Overall: 2500000
FX Rate Overall: 1.0
Currency India: INR
Total Sales Value India: 2500000
FX Rate India: 1.0
India Share %: 100


Enquiry 4 — Private mining client, high complexity:

Client Name: Vedanta Resources
Product Category: Cat_E_Electrical
Region: East_India
Sales Stage: Proposal
Channel: Direct
Enquiry Date: today
Quote Date: today
Probability Tier: High
Win Probability: 68
Project Description:

Design, supply and installation of high-voltage electrical distribution system for underground mining facility in Jharkhand. High complexity scope with ATEX certification required. Includes scope change for additional substations identified during site survey. Compliance with IEC 60079 mandatory. INR billing. Delivery 26 weeks.

Quoted Value: 18000000
Currency Overall: INR
Total Sales Value Overall: 18000000
FX Rate Overall: 1.0
Currency India: INR
Total Sales Value India: 18000000
FX Rate India: 1.0
India Share %: 100


Enquiry 5 — EPC contractor, Europe, USD billing:

Client Name: Technip Energies
Product Category: Cat_F_Instrumentation
Region: Europe
Sales Stage: Negotiation
Channel: Framework
Enquiry Date: today
Quote Date: today
Probability Tier: High
Win Probability: 88
Project Description:

Supply of 80 sets of field instrumentation packages including flow meters, pressure transmitters and control valves for petrochemical plant in Rotterdam. Compliance with ASME B16.5 and IEC 61511. FAT at factory mandatory. USD billing with hedging required due to FX exposure. Delivery 18 weeks.

Quoted Value: 8500000
Currency Overall: USD
Total Sales Value Overall: 8500000
FX Rate Overall: 84.5
Currency India: INR
Total Sales Value India: 200000000
FX Rate India: 1.0
India Share %: 28


Enquiry 6 — OEM structural, South India:

Client Name: Larsen & Toubro Ltd
Product Category: Cat_G_Structural
Region: South_India
Sales Stage: Proposal
Channel: Direct
Enquiry Date: today
Quote Date: today
Probability Tier: High
Win Probability: 72
Project Description:

Fabrication and supply of structural steel modules for LNG terminal in Kakinada, Andhra Pradesh. Scope includes engineering, fabrication, surface treatment and delivery to site. Compliance with ASME VIII and NACE standards mandatory. INR billing. Delivery 24 weeks. Standard complexity scope.

Quoted Value: 9500000
Currency Overall: INR
Total Sales Value Overall: 9500000
FX Rate Overall: 1.0
Currency India: INR
Total Sales Value India: 9500000
FX Rate India: 1.0
India Share %: 100


Enquiry 7 — Government defence, North India:

Client Name: Defence Research and Development Organisation
Product Category: Cat_H_Mechanical
Region: North_India
Sales Stage: Prospect
Channel: Tender
Enquiry Date: today
Quote Date: today
Probability Tier: Low
Win Probability: 35
Project Description:

Supply of 25 sets of precision mechanical assemblies for defence application in Delhi. Highly complex scope with stringent quality requirements. ASTM A106 and ISO 9001 compliance mandatory. INR billing. Delivery 32 weeks. FAT and third party inspection required at every stage.

Quoted Value: 7200000
Currency Overall: INR
Total Sales Value Overall: 7200000
FX Rate Overall: 1.0
Currency India: INR
Total Sales Value India: 7200000
FX Rate India: 1.0
India Share %: 100


Enquiry 8 — Private petrochemical, Middle East, EUR billing:

Client Name: SABIC
Product Category: Cat_A_Valves
Region: Middle_East
Sales Stage: Negotiation
Channel: Agent
Enquiry Date: today
Quote Date: today
Probability Tier: High
Win Probability: 79
Project Description:

Supply of 120 units of high pressure API 600 gate valves for petrochemical refinery expansion in Saudi Arabia. Duplex steel construction. Compliance with API 600 and ASME B16.5 mandatory. FAT required. EUR billing with FX exposure. Sea freight to Jubail port. Delivery 16 weeks.

Quoted Value: 3200000
Currency Overall: EUR
Total Sales Value Overall: 3200000
FX Rate Overall: 93.0
Currency India: INR
Total Sales Value India: 180000000
FX Rate India: 1.0
India Share %: 60


Enquiry 9 — Utility power, East India:

Client Name: NTPC Limited
Product Category: Cat_D_Control_Systems
Region: East_India
Sales Stage: Qualified
Channel: Tender
Enquiry Date: today
Quote Date: today
Probability Tier: Medium
Win Probability: 55
Project Description:

Supply and commissioning of distributed control system for 500MW thermal power plant in Odisha. Scope includes DCS hardware, software configuration, factory acceptance testing and site commissioning support. IEC 61511 compliance mandatory. INR billing. Moderate complexity. Delivery 30 weeks.

Quoted Value: 22000000
Currency Overall: INR
Total Sales Value Overall: 22000000
FX Rate Overall: 1.0
Currency India: INR
Total Sales Value India: 22000000
FX Rate India: 1.0
India Share %: 100


Enquiry 10 — EPC contractor, Southeast Asia, USD:

Client Name: Petrofac Limited
Product Category: Cat_B_Flanges
Region: Southeast_Asia
Sales Stage: Proposal
Channel: Framework
Enquiry Date: today
Quote Date: today
Probability Tier: Medium
Win Probability: 61
Project Description:

Supply of 350 units of stainless steel 316L flanges and fittings for offshore oil and gas platform in Malaysia. ASME B16.5 compliance mandatory. USD billing with hedging required due to FX exposure. Sea freight to Port Klang. FAT at factory. Delivery 12 weeks. Additional scope possible for piping spools.

Quoted Value: 1800000
Currency Overall: USD
Total Sales Value Overall: 1800000
FX Rate Overall: 84.5
Currency India: INR
Total Sales Value India: 90000000
FX Rate India: 1.0
India Share %: 60