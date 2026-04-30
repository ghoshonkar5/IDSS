# IDSS — Intelligent Decision Support System

> From project requirement to full financial intelligence in under 6 seconds.  
> Deployed as a single-server Python application, accessible via SharePoint.

IDSS is an internal AI platform for industrial project companies. It ingests a project requirement — either typed as free text or submitted as a structured Sales Projection record — retrieves the most financially relevant historical analogues from the company's project database, and returns cost estimates, cash flow projections, margin forecasts, and loss probability in a single pass. Every output includes a calibrated confidence interval and a plain-language SHAP explanation of what drove the result.

The system runs entirely in Python on a single internal VM. There is no Docker, no cloud infrastructure, no frontend build step, and no managed database service. The UI is a Streamlit application accessible as an embedded iframe inside SharePoint. Authentication is handled by SharePoint and Microsoft 365 — no separate login system is implemented.

---

## Table of Contents

1. [Problem Statement](#1-problem-statement)
2. [System Architecture](#2-system-architecture)
3. [Data Schema](#3-data-schema)
   - [Core Enquiry Fields](#31-core-enquiry-fields)
   - [Financial Fields](#32-financial-fields)
   - [Award Fields](#33-award-fields)
   - [Extended Fields — Phase 1 Discovery](#34-extended-fields--phase-1-discovery)
4. [Intelligence Pipeline](#4-intelligence-pipeline)
   - [NLP Engine](#41-nlp-engine)
   - [Vector Similarity Search](#42-vector-similarity-search)
   - [Cost Intelligence — M1](#43-cost-intelligence--m1)
   - [Cash Flow Model — M2](#44-cash-flow-model--m2)
   - [Margin Forecast — M3](#45-margin-forecast--m3)
   - [Loss Probability Classifier — M4](#46-loss-probability-classifier--m4)
5. [Multi-Currency Handling](#5-multi-currency-handling)
6. [Tech Stack](#6-tech-stack)
   - [Full Dependency List](#61-full-dependency-list)
7. [Project Structure](#7-project-structure)
   - [File-by-File Reference](#72-file-by-file-reference)
8. [Database Schema](#8-database-schema)
9. [API Reference](#9-api-reference)
10. [Setup and Deployment](#10-setup-and-deployment)
    - [Prerequisites](#101-prerequisites)
    - [First-Time Setup](#102-first-time-setup)
    - [Running the Application](#103-running-the-application)
    - [SharePoint Embedding](#104-sharepoint-embedding)
    - [Nginx Reverse Proxy (Optional)](#105-nginx-reverse-proxy-optional)
    - [Windows Server Deployment](#106-windows-server-deployment)
11. [Model Training](#11-model-training)
    - [Training Data Requirements](#111-training-data-requirements)
    - [Training Each Model](#112-training-each-model)
    - [Rebuilding the FAISS Index](#113-rebuilding-the-faiss-index)
    - [Model Versioning](#114-model-versioning)
12. [Ingesting Sales Projection Data](#12-ingesting-sales-projection-data)
13. [Governance](#13-governance)
    - [Fallback System](#131-fallback-system)
    - [Override Log](#132-override-log)
    - [SHAP Explainability and Role Gating](#133-shap-explainability-and-role-gating)
    - [MVT Targets](#134-mvt-targets)
    - [Data Quality Flags](#135-data-quality-flags)
14. [Roadmap](#14-roadmap)
15. [Configuration Reference](#15-configuration-reference)
16. [Known Limitations](#16-known-limitations)
17. [Contributing](#17-contributing)
18. [License](#18-license)

---

## 1. Problem Statement

Industrial project companies accumulate years of institutional knowledge across hundreds of completed bids, cost records, delivery timelines, and project outcomes. This knowledge exists but is fragmented across ERP systems, spreadsheet archives, and email threads. When a new bid arrives, teams start from scratch every time.

**Four compounding failures drive the need for IDSS:**

**1.1 Estimation latency kills competitiveness.**
Manual cost estimation requires cross-referencing spreadsheets, hunting for comparable past projects, and coordinating with multiple departments. This takes 2–5 working days per bid. By the time a number is produced, competitors have already responded or the client has moved on. Response time is a direct commercial disadvantage regardless of estimate quality.

**1.2 Historical data is unstructured and unsearchable.**
Completed project records — the only honest ground truth for what things cost — exist in formats that cannot be queried meaningfully. A senior estimator with 15 years of experience can recall relevant analogues intuitively. That capability does not scale, cannot be documented fully, and is lost when the person leaves. The institutional memory lives in people, not systems.

**1.3 Financial risk is invisible before contract commitment.**
At bid stage, cash flow timing is rarely modelled, margin is estimated as a single point with no uncertainty band, and loss probability is not computed at all. These figures only become visible during project execution — often after the window for meaningful intervention has closed. Contracts are signed before anyone understands the financial profile of what is being committed to.

**1.4 No feedback loop from outcomes to future estimates.**
When a project closes at a loss or overruns a cost component, that signal is never systematically routed back into the estimating process. Each bid cycle independently repeats the same structural errors because there is no mechanism to learn from outcomes at scale.

**Additional constraint: multi-currency, multi-geography tracking.**
Enquiries span five currencies (CNY, EUR, GBP, INR, USD) with India-specific revenue tracked separately from overall deal value. The existing Sales Projection tracker handles this with manual FX conversion columns and no cross-validation. Conversion errors accumulate silently.

---

## 2. System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    IDSS — Single-Server Python Architecture                  │
└─────────────────────────────────────────────────────────────────────────────┘

  SharePoint Page (Microsoft 365)
  ┌──────────────────────────────────────────────────────┐
  │  Embedded iframe → http://internal-server:8501       │
  │                                                      │
  │  ┌─────────────────────────────────────────────┐    │
  │  │          Streamlit Application               │    │
  │  │  - Enquiry input form                        │    │
  │  │  - Results dashboard                         │    │
  │  │  - Cash flow chart (P10/P50/P90)             │    │
  │  │  - SHAP explanation table                    │    │
  │  │  - Override form                             │    │
  │  │  - Audit log view                            │    │
  │  │  - Historical analogue viewer                │    │
  │  └──────────────┬──────────────────────────────┘    │
  └─────────────────┼────────────────────────────────────┘
                    │ HTTP (httpx, internal only)
                    ▼
  ┌─────────────────────────────────────────────────────┐
  │              FastAPI Application                     │
  │              (uvicorn, port 8000)                    │
  │                                                      │
  │  POST /analyse      — full pipeline for one enquiry  │
  │  GET  /similar      — retrieve top-K analogues       │
  │  POST /override     — log analyst override           │
  │  GET  /history      — paginated enquiry history      │
  │  GET  /health       — liveness check                 │
  └──────┬──────────────────────┬───────────────────────┘
         │                      │
         ▼                      ▼
  ┌─────────────┐      ┌────────────────────────────────┐
  │  SQLite DB  │      │     Intelligence Pipeline      │
  │  (data/)    │      │                                │
  │             │      │  Step 1: NLP Engine            │
  │  enquiries  │      │    L1: spaCy EntityRuler       │
  │  predictions│      │    L2: spaCy transformer NER   │
  │  overrides  │      │    L3: Claude API (fallback)   │
  │  fx_rates   │      │                                │
  │  analogues  │      │  Step 2: FAISS Vector Search   │
  └─────────────┘      │    Composite embeddings        │
                       │    Top-K retrieval             │
                       │                                │
                       │  Step 3: M1 Cost Model         │
                       │    XGBoost + MAPIE             │
                       │                                │
                       │  Step 4: M2 Cash Flow          │
                       │    lifelines AFT model         │
                       │                                │
                       │  Step 5: M3 Margin             │
                       │    CatBoost quantile           │
                       │                                │
                       │  Step 6: M4 Loss Risk          │
                       │    XGBoost classifier          │
                       │                                │
                       │  Step 7: SHAP Assembly         │
                       │    Role-gated output           │
                       └────────────────────────────────┘
                                     │
                                     ▼
                       ┌────────────────────────────────┐
                       │  /models/                       │
                       │    v{n}/m1_cost.pkl             │
                       │    v{n}/m2_cashflow.pkl         │
                       │    v{n}/m3_margin.pkl           │
                       │    v{n}/m4_risk.pkl             │
                       │    v{n}/nlp_layer2/  (spaCy)    │
                       │    v{n}/faiss.index             │
                       │    v{n}/faiss_metadata.pkl      │
                       └────────────────────────────────┘

  Fallback chain (never returns an error if a fallback is available):
    ML inference fails    → retrieval-based estimate from top-K analogues
    Milestones sparse     → statistical template (historical distributions)
    NER low confidence    → Layer 1 rule-based extraction only
    FAISS index absent    → keyword search over SQLite analogues table
```

---

## 3. Data Schema

The canonical record in IDSS maps directly to the 2026 Sales Projection template. Every field name used in code corresponds to a column in the spreadsheet. The mapping is enforced in `data/ingestion/xlsx_ingestor.py`.

### 3.1 Core Enquiry Fields

| Field Name | Template Col | Source | Type | Input Method | Notes |
|---|---|---|---|---|---|
| `enquiry_id` | A | Auto-generated | `str` | System | Sequential ID, format `ENQ-YYYY-NNNN` |
| `enquiry_date` | B | Manual | `date` | User | Date record was entered |
| `client_name` | C | Manual | `str` | User | Customer or client organisation name |
| `project_description` | D | Manual | `str` | User | Free-text project scope — **primary NLP input** |
| `product_category` | E | Dropdown | `str` | User | Product or service type from controlled vocabulary |
| `region` | F | Dropdown | `str` | User | Geographic region of project delivery |
| `sales_stage` | G | Dropdown | `str` | User | Pipeline stage — Prospect / Qualified / Proposal / Negotiation / Closed |
| `channel` | H | Dropdown | `str` | User | Sales channel or route to market |
| `quoted_value` | I | Manual | `float` | User | Sales-quoted project value in transaction currency |
| `quote_date` | J | Date, Manual | `date` | User | Date of formal quote submission to client |
| `expected_decision_date` | K | Date, Manual | `date` | User | Client's indicated decision date |
| `probability_tier` | L | Dropdown | `str` | User | Win likelihood band — High / Medium / Low |
| `win_probability_pct` | M | Percentage | `float` | User | Explicit win probability (0–100). Used as **input feature** in M4, not predicted by it |

### 3.2 Financial Fields

| Field Name | Template Col | Type | Notes |
|---|---|---|---|
| `total_sales_value_overall` | N | `float` | Full deal value in the transaction currency |
| `currency_overall` | O | `str` (Enum) | One of: `CNY`, `EUR`, `GBP`, `INR`, `USD` |
| `total_sales_value_india` | P | `float` | India-specific portion of deal value |
| `currency_india` | Q | `str` (Enum) | One of: `CNY`, `EUR`, `GBP`, `INR`, `USD` |
| `fx_rate_overall` | R | `float` | Conversion rate from `currency_overall` to INR at time of record |
| `india_share_pct` | S | `float` | India revenue as a percentage of overall deal value |
| `fx_rate_india` | T | `float` | Conversion rate from `currency_india` to INR at time of record |
| `total_sales_value_overall_inr` | Computed | `float` | `total_sales_value_overall × fx_rate_overall` — stored on ingestion |
| `total_sales_value_india_inr` | Computed | `float` | `total_sales_value_india × fx_rate_india` — stored on ingestion |
| `fx_snapshot_date` | System | `date` | Date on which FX rates were recorded — persisted for historical accuracy |

### 3.3 Award Fields

| Field Name | Template Col | Type | Logic |
|---|---|---|---|
| `probable_award_date` | AC | `date` | Conditional: if `po_date` is not null, use `po_date`; otherwise use `likely_award_date` |
| `po_date` | Derived from AC | `date` | Purchase order date when PO has been received |
| `likely_award_date` | Derived from AC | `date` | Sales team's best estimate of award date when no PO exists |
| `award_date_type` | System | `str` | `"po_confirmed"` or `"likely"` — recorded so M2 can select the correct trained subset |

The conditional logic for `probable_award_date` is implemented in `models/m2_cashflow/award_date.py`. The M2 model is trained separately on PO-confirmed and likely-award subsets because their timing distributions are structurally different. At inference time, `award_date_type` determines which trained variant is loaded.

### 3.4 Extended Fields — Phase 1 Discovery Required

Columns U–AB in the projection template link to source columns W–AD in the 2026 tracker. The content of these columns is not yet known and must be mapped during Phase 1 before the pipeline schema is finalised.

| Template Col | Source Col | Current Status | Action Required |
|---|---|---|---|
| U | W | Unknown | Phase 1 discovery |
| V | X | Unknown | Phase 1 discovery |
| W | Y | Unknown | Phase 1 discovery |
| X | Z | Unknown | Phase 1 discovery |
| Y | AA | Unknown | Phase 1 discovery |
| Z | AB | Unknown | Phase 1 discovery |
| AA | AC | Unknown | Phase 1 discovery |
| AB | AD | Unknown | Phase 1 discovery |

> **Phase 1 blocker — Week 1, Day 1:** obtain `[1]2026.xlsx` and read columns W–AD in full. These fields may contain delivery milestones, payment terms, project duration, or cost breakdown categories — all of which are direct inputs to M2 and potentially M3. The data pipeline schema cannot be finalised until these are mapped. File the mapping in `data/schema/extended_fields.md`.

---

## 4. Intelligence Pipeline

The pipeline executes as a sequential chain of seven steps inside `pipeline/run.py`. Each step receives the output of the previous step as context. Failures at any step trigger the fallback for that step rather than propagating an error to the caller.

### 4.1 NLP Engine

**Location:** `nlp/`

The NLP engine extracts structured entities from the `project_description` free-text field. It operates in three layers, applied in sequence with escalating confidence checks. The output is a dictionary of extracted entities that feeds into both the embedding construction (step 2) and the feature engineering for M1–M4.

#### Layer 1 — EntityRuler (rule-based)

**File:** `nlp/layer1_rules/ruler.py`  
**Pattern file:** `nlp/layer1_rules/patterns.jsonl`  
**Gazetteer files:** `nlp/layer1_rules/gazetteer/`

spaCy's `EntityRuler` applies deterministic regex patterns and gazetteer lookups. It runs first on every input regardless of what the other layers produce. Its output is always present in the final extraction result — if a later layer contradicts it, both results are flagged for review rather than silently overwritten.

Characteristics:
- Zero latency — no model loading, no API call
- Zero external dependency — runs offline
- Deterministic — same input always produces same output
- Coverage: high for structured or formulaic descriptions, lower for ambiguous or novel phrasings

The patterns file uses spaCy's JSONL format. Each pattern entry has a `label` (entity class), a `pattern` (list of token matchers or regex), and an optional `id` for traceability. The gazetteer folder contains plain text files, one per entity class, listing known values — e.g. `currency_codes.txt` contains `CNY`, `EUR`, `GBP`, `INR`, `USD`.

#### Layer 2 — spaCy Transformer NER

**File:** `nlp/layer2_ner/ner.py`  
**Model directory:** `models/v{n}/nlp_layer2/`

A fine-tuned spaCy transformer model (`en_core_web_trf` as base) trained on annotated project descriptions from the company's historical records. Handles contextual resolution of entity spans that rules miss — for example distinguishing `galvanised steel` from `galvanic protection` in a materials specification.

Layer 2 runs after Layer 1. Its predictions are compared against Layer 1 output span by span. Where they agree, confidence is high. Where they disagree, the span is flagged and passed to Layer 3.

Fine-tuning data is stored in `nlp/layer2_ner/training_data/` in spaCy's `.spacy` binary format. The training script is `nlp/layer2_ner/train.py`.

#### Layer 3 — Claude API Few-Shot Fallback

**File:** `nlp/layer3_api/fallback.py`  
**Model:** `claude-sonnet-4-6` via Anthropic API

Invoked only when Layers 1 and 2 produce disagreeing spans, or when either layer returns a confidence score below the threshold defined in `config/nlp.yaml` (`layer2_confidence_threshold`, default `0.72`). A structured few-shot prompt with 5–8 domain-specific examples is sent to the Claude API. The response is parsed into the same entity schema as Layers 1 and 2.

Layer 3 is never invoked for entity spans where Layers 1 and 2 agree above threshold. This keeps API cost near zero for typical inputs.

The few-shot examples are maintained in `nlp/layer3_api/examples.yaml`. They must be reviewed and updated whenever a new product category or sector is added to the system.

#### Entity Classes — 16 Total

| Entity Class | Description | Primary Source |
|---|---|---|
| `PRODUCT_CODE` | Part number or product identifier | Layer 1 gazetteer |
| `QUANTITY` | Volume, count, or unit specification | Layer 1 regex |
| `MATERIAL` | Material type or specification string | Layer 2 NER |
| `CURRENCY` | Currency code or symbol — CNY/EUR/GBP/INR/USD | Layer 1 gazetteer |
| `CURRENCY_AMOUNT` | Numeric value with associated currency | Layer 1 regex |
| `FX_RATE` | Explicit or implied conversion rate | Layer 1 regex |
| `LOCATION` | Delivery region, site, or country | Layer 2 NER |
| `DEADLINE` | Hard delivery or milestone deadline | Layer 2 NER |
| `COMPLEXITY` | Complexity qualifier or classification signal | Layer 2 NER |
| `SECTOR` | Industry sector or application domain | Layer 2 NER |
| `CLIENT_TYPE` | Client category — OEM / EPC / Government / Private | Layer 2 NER |
| `SCOPE_CHANGE` | Scope addition, reduction, or amendment signal | Layer 2 NER |
| `CURRENCY_RISK` | FX risk exposure or hedging requirement mentioned in text | Layer 2 NER |
| `STANDARD` | Applicable technical or regulatory standard | Layer 1 gazetteer |
| `MILESTONE` | Named project milestone or payment trigger | Layer 2 NER |
| `SALES_STAGE` | Stage reference extracted from free text | Layer 1 gazetteer |

#### Composite Embedding Construction

**File:** `nlp/embeddings/composite.py`

After entity extraction, four embedding vectors are constructed and concatenated:
1. **Text vector** — `all-MiniLM-L6-v2` sentence embedding of the full `project_description`
2. **Product vector** — one-hot encoding of `product_category` from the structured schema
3. **Sector vector** — one-hot encoding of `SECTOR` entity (extracted or from schema `region` field)
4. **Geography vector** — one-hot encoding of `LOCATION` entity or schema `region` field

The concatenated vector is L2-normalised before storage in the FAISS index. Dimensionality: 384 (MiniLM) + len(product_vocab) + len(sector_vocab) + len(region_vocab). Typical total: ~420–440 dimensions depending on controlled vocabulary sizes.

---

### 4.2 Vector Similarity Search

**Location:** `retrieval/`  
**Index file:** `models/v{n}/faiss.index`  
**Metadata file:** `models/v{n}/faiss_metadata.pkl`

After embedding construction, FAISS performs an approximate nearest-neighbour search over the historical project corpus to retrieve the top-K most similar completed projects (default K=10, configurable in `config/retrieval.yaml`).

**Index type:** `IndexFlatL2` for corpora under 10,000 records (exact search). Automatically upgraded to `IndexIVFFlat` with `nlist=100` when the corpus exceeds 10,000 records. The upgrade is handled transparently in `retrieval/index_manager.py`.

**Metadata:** the FAISS index stores only integer IDs. `faiss_metadata.pkl` maps each integer ID to the corresponding `enquiry_id` in SQLite. The full historical record — including realised costs, outcome, and margin — is fetched from the `analogues` table in SQLite using these IDs after the search.

**Fallback:** if the FAISS index file is absent or corrupted, `retrieval/keyword_fallback.py` performs a SQLite FTS5 keyword search over the `project_description` column of the `analogues` table. This fallback always returns something.

**Index rebuild:** the FAISS index is rebuilt nightly by `scripts/rebuild_index.py`. This script reads all records from the `analogues` table, recomputes embeddings, and writes a new `faiss.index` and `faiss_metadata.pkl` to `models/v{current}/`. The previous versions are retained.

---

### 4.3 Cost Intelligence — M1

**Location:** `models/m1_cost/`  
**Serialised model:** `models/v{n}/m1_cost.pkl`  
**Training script:** `models/m1_cost/train.py`

**Algorithm:** XGBoost gradient boosted regressor, trained independently per cost component. There are four component models: materials, labour, logistics, and overhead. Each is a separate `.pkl` file. Total cost is the sum of the four component predictions.

**Feature set — 14 features:**

| Feature | Derivation | Type |
|---|---|---|
| `complexity_score` | Extracted `COMPLEXITY` entity, mapped to ordinal scale 1–5 | Numeric |
| `sector_encoded` | `SECTOR` entity, label-encoded | Categorical |
| `client_type_encoded` | `CLIENT_TYPE` entity, label-encoded | Categorical |
| `scope_change_flag` | 1 if `SCOPE_CHANGE` entity present, else 0 | Binary |
| `currency_overall_encoded` | `currency_overall` field, one-hot (5 categories) | Categorical |
| `currency_india_encoded` | `currency_india` field, one-hot (5 categories) | Categorical |
| `fx_rate_overall` | Direct from schema, float | Numeric |
| `fx_rate_india` | Direct from schema, float | Numeric |
| `india_share_pct` | Direct from schema, float (0–100) | Numeric |
| `region_encoded` | `region` field, label-encoded | Categorical |
| `sales_stage_encoded` | `sales_stage` field, ordinal-encoded | Categorical |
| `analogue_cost_deviation_mean` | Mean cost deviation (actual vs quoted) across top-K analogues | Numeric |
| `milestone_density` | Number of `MILESTONE` entities extracted divided by estimated project duration | Numeric |
| `quote_to_decision_days` | `expected_decision_date - quote_date` in calendar days | Numeric |

**Normalisation:** all monetary values in training data are converted to INR at `fx_rate_overall` and `fx_rate_india` before feature construction. Model outputs are in INR and converted back to `currency_overall` and `currency_india` for display using the same snapshot rates.

**Uncertainty quantification:** MAPIE (`mapie.regression.MapieRegressor`) wraps each XGBoost component model. Fitted with the `"jackknife+"` conformalization method on the held-out validation set. Produces empirical P10/P90 intervals with guaranteed ≥ 80% coverage on the holdout. The MAPIE wrapper and the base XGBoost model are serialised together in a single `.pkl` file.

**Structural shift detector:** `models/m1_cost/shift_detector.py` computes a rolling 30-day MAPE over recent predictions versus actuals (when actuals are available from closed projects). If rolling MAPE exceeds `1.5 × launch_mape`, a warning is written to the `model_alerts` table in SQLite and displayed on the admin panel in Streamlit.

**MVT target at launch:** MAPE < 12% on the held-out test set (minimum 80 records).  
**6-month target:** MAPE < 8% after incorporation of first-wave actual outcomes.

---

### 4.4 Cash Flow Model — M2

**Location:** `models/m2_cashflow/`  
**Serialised models:** `models/v{n}/m2_cashflow_po.pkl` and `models/v{n}/m2_cashflow_likely.pkl`  
**Training script:** `models/m2_cashflow/train.py`

**Algorithm:** Accelerated Failure Time (AFT) survival model from the `lifelines` library (`WeibullAFTFitter` or `LogNormalAFTFitter`, selected per milestone type by AIC/BIC comparison on training data).

**Two trained variants:** the model is trained separately for PO-confirmed records (`award_date_type == "po_confirmed"`) and for likely-award records (`award_date_type == "likely"`). Their timing distributions are structurally different — PO-confirmed projects have tighter timelines — so conflating them degrades accuracy on both subsets. At inference time, `award_date.py` reads the `award_date_type` field and loads the appropriate variant.

**Time anchor:** `probable_award_date` is the time zero for the cash flow projection. All milestone timing is modelled as elapsed days from this anchor.

**Date features used:**
- `quote_to_award_days` — `probable_award_date - quote_date`
- `enquiry_to_quote_days` — `quote_date - enquiry_date`
- `decision_window_days` — `expected_decision_date - quote_date`
- `sales_stage_at_quote` — ordinal encoding of `sales_stage`

**Output construction:** per-milestone spend profiles are assembled in `models/m2_cashflow/assembler.py`. Each milestone's timing distribution produces a P10, P50, and P90 elapsed-day estimate. Milestone spend amounts come from the cost model M1 output (component costs distributed across milestones using historical proportion distributions from the analogue set). The assembler aggregates these into a weekly net cash DataFrame with columns `week`, `net_cash_p10`, `net_cash_p50`, `net_cash_p90`.

**FX handling:** cash flow output is produced in INR. `models/m2_cashflow/fx_forward.py` converts to `currency_overall` using either a flat carry from `fx_rate_overall` (default) or a user-supplied forward rate curve (loaded from `data/fx_curves/` if present).

**Working capital flag:** if the minimum value in `net_cash_p50` falls below the threshold defined in `config/models.yaml` (`wc_warning_threshold_inr`, default -5,000,000 INR), a `wc_warning` flag is set to `True` in the prediction record and displayed prominently in the Streamlit dashboard.

**Fallback:** `models/m2_cashflow/template_fallback.py` is used when the project has fewer than `min_milestone_records` (default 5) analogues with milestone data. It applies historical mean timing distributions per milestone type and per sector, loaded from `data/templates/milestone_templates.csv`.

---

### 4.5 Margin Forecast — M3

**Location:** `models/m3_margin/`  
**Serialised model:** `models/v{n}/m3_margin.pkl`  
**Training script:** `models/m3_margin/train.py`

**Algorithm:** CatBoost quantile regressor (`CatBoostRegressor` with `loss_function="MultiQuantile"`, `multiquantile=[0.1, 0.5, 0.9]`). Produces P10, P50, and P90 margin estimates in a single forward pass. CatBoost is chosen over XGBoost for this model because of its native handling of the high-cardinality categorical features (`client_name`, `sector`) and its superior performance on datasets with mixed numeric and categorical inputs at low-to-medium sample sizes.

**Feature set:** all 14 features from M1, plus:
- `analogue_margin_mean` — mean realised margin across top-K analogues
- `analogue_margin_std` — standard deviation of realised margin across top-K analogues
- `analogue_cost_variance_mean` — mean of (actual cost / quoted cost) across analogues
- `india_share_pct` — included because India vs export margin structures differ systematically

**Geography split:** `models/m3_margin/geography_split.py` decomposes the overall predicted margin into India and non-India components using the `india_share_pct` field and historical India-vs-overall margin ratios from the analogue set. Both are reported in the dashboard.

**Explainability:** SHAP TreeExplainer is run on the P50 output. Role-gated display is handled in `dashboard/components/shap_display.py`:
- **Sales role:** composite Low / Medium / High label derived from P10/P50/P90 spread
- **Engineering role:** full SHAP waterfall, all features, descending by absolute value
- **Management role:** top-3 SHAP drivers in plain language, templated in `nlp/shap_text_templates.yaml`
- **Admin role:** full SHAP waterfall plus raw feature values and prediction metadata

**MVT target at launch:** P50 margin error ≤ 8 percentage points on the held-out test set.  
**6-month target:** P50 margin error ≤ 5 percentage points.

---

### 4.6 Loss Probability Classifier — M4

**Location:** `models/m4_risk/`  
**Serialised model:** `models/v{n}/m4_risk.pkl`  
**Training script:** `models/m4_risk/train.py`

**Algorithm:** XGBoost binary classifier (`XGBClassifier`). Target variable: `project_loss` — 1 if the project closed with a negative margin or a cost overrun exceeding the threshold in `config/models.yaml` (`loss_threshold_pct`, default 5%), else 0.

**Critical design note:** `win_probability_pct` (col M of the Sales Projection schema) is an input **feature**, not a prediction target. M4 answers the question *"given that this project is awarded, what is the probability it ends in a loss?"* — which is categorically different from the win probability the sales team already tracks. Including `win_probability_pct` as a feature captures the signal that overconfident bids (high win probability, low scrutiny) correlate with eventual losses in the training data.

**Feature set:** all 14 features from M1, plus:
- `win_probability_pct` — direct from schema field M
- `probability_tier_encoded` — ordinal encoding of `probability_tier` (High=3, Medium=2, Low=1)
- `india_share_pct`
- `quote_to_decision_days`
- `analogue_loss_rate` — proportion of top-K analogues that were loss projects

**Class imbalance handling:** loss projects are typically 10–25% of the training set. SMOTE oversampling (from `imbalanced-learn`) is applied to the minority class in the training pipeline. `scale_pos_weight` is additionally set in the XGBoost config to the ratio of negative to positive samples after SMOTE.

**SHAP explainability:** same SHAP TreeExplainer approach as M3, applied to the classifier output probability. The top-3 risk drivers are surfaced as plain-language strings using templates in `nlp/shap_text_templates.yaml`.

**MVT targets:**  
- Launch: AUC ≥ 0.70 on held-out test set  
- 6 months: AUC ≥ 0.78 after first-wave outcome incorporation

---

## 5. Multi-Currency Handling

The system natively supports five currencies: **CNY, EUR, GBP, INR, USD**.

### Normalisation Policy

All model inputs are converted to INR at the FX rates recorded in `fx_rate_overall` and `fx_rate_india` at the time the enquiry record is created. Models are trained on INR-normalised values. This preserves historical accuracy — a record from 2022 is evaluated at 2022 rates, not current spot rates, which would distort comparison with analogues.

### Computed Fields on Ingestion

```python
record["total_sales_value_overall_inr"] = (
    record["total_sales_value_overall"] * record["fx_rate_overall"]
)
record["total_sales_value_india_inr"] = (
    record["total_sales_value_india"] * record["fx_rate_india"]
)
record["fx_snapshot_date"] = date.today()
```

### India Share Validation

On every ingestion, the ingestor computes the expected `india_share_pct` from the stored values and compares it to the value in col S:

```python
computed = (
    record["total_sales_value_india_inr"]
    / record["total_sales_value_overall_inr"]
) * 100

if abs(computed - record["india_share_pct"]) > 1.0:
    flag_record(record["enquiry_id"], "india_share_mismatch", computed)
```

Records where the divergence exceeds 1 percentage point are written to the `data_quality_flags` table in SQLite and shown in the admin panel. They are not rejected — they proceed through the pipeline with a warning attached.

### Output Display

The Streamlit dashboard displays all monetary outputs in two columns: INR and the original `currency_overall` of the deal. When `currency_overall` differs from `currency_india`, both conversion views are shown in the financial summary panel. The `fx_snapshot_date` is shown alongside all monetary figures so users understand which date the rates reflect.

### FX Rate Source

FX rates are not fetched automatically. They are either:
1. Read directly from the `fx_rate_overall` and `fx_rate_india` columns of the Sales Projection xlsx on ingestion (primary path), or
2. Entered manually in the Streamlit input form for ad-hoc enquiries not originating from the xlsx

A future enhancement (post-launch Phase 9) could add automatic rate fetching from a configurable API source. This is deliberately excluded from the v1 scope to avoid external network dependencies on the internal server.

---

## 6. Tech Stack

All components are pure Python. No Docker, no containers, no cloud services, no frontend build toolchain.

### 6.1 Full Dependency List

```
# ── Web framework ────────────────────────────────────────────────────────────
fastapi==0.111.0             # REST API — async, typed, auto-generates OpenAPI docs
uvicorn[standard]==0.30.1    # ASGI server — runs FastAPI as a bare process
streamlit==1.35.0            # Frontend dashboard — pure Python, embeds in SharePoint
httpx==0.27.0                # Async HTTP client — Streamlit calls FastAPI internally

# ── Data and validation ──────────────────────────────────────────────────────
pydantic==2.7.1              # Schema validation and serialisation
sqlalchemy==2.0.30           # ORM — maps Python classes to SQLite tables
alembic==1.13.1              # Database migration management
pandas==2.2.2                # DataFrames — used in pipeline and feature engineering
numpy==1.26.4                # Numerical operations
openpyxl==3.1.2              # Reads Sales Projection .xlsx files directly
python-dotenv==1.0.1         # Loads .env file for config and secrets

# ── NLP ──────────────────────────────────────────────────────────────────────
spacy==3.7.4                 # NLP layers 1 and 2 — EntityRuler + transformer NER
# After pip install: python -m spacy download en_core_web_trf
anthropic==0.28.0            # Claude API client — NLP layer 3 fallback
sentence-transformers==3.0.1 # all-MiniLM-L6-v2 — sentence embeddings for FAISS

# ── Vector search ────────────────────────────────────────────────────────────
faiss-cpu==1.8.0             # In-memory vector index — no server required

# ── Machine learning ─────────────────────────────────────────────────────────
xgboost==2.0.3               # M1 cost model + M4 loss classifier
catboost==1.2.5              # M3 margin quantile regressor
lifelines==0.29.0            # M2 cash flow — AFT survival models
mapie==0.8.6                 # Conformal prediction intervals wrapping M1
shap==0.45.1                 # SHAP explainability for M1–M4
scikit-learn==1.5.0          # Preprocessing, label encoding, train/test split
imbalanced-learn==0.12.3     # SMOTE oversampling for M4 class imbalance

# ── Model serialisation ──────────────────────────────────────────────────────
joblib==1.4.2                # Serialise and deserialise all model objects to .pkl

# ── Utilities ────────────────────────────────────────────────────────────────
pyyaml==6.0.1                # Reads all config/*.yaml files
python-multipart==0.0.9      # FastAPI form data parsing
```

**Python version:** 3.11.x (required — spaCy transformer models require 3.9+, MAPIE jackknife+ requires 3.10+, 3.11 is the stable intersection).

**Not included and not needed:**
- Docker / docker-compose
- Redis
- Qdrant
- MLflow
- PostgreSQL (unless you outgrow SQLite — see [Known Limitations](#16-known-limitations))
- Node.js / npm / any frontend build tool
- Any AWS, Azure, or GCP SDK

---

## 7. Project Structure

```
idss/
│
├── api/                            # FastAPI application
│   ├── __init__.py
│   ├── main.py                     # App factory, router registration, startup events
│   ├── routers/
│   │   ├── analyse.py              # POST /analyse — full pipeline
│   │   ├── similar.py              # GET  /similar — analogue retrieval
│   │   ├── override.py             # POST /override — log analyst override
│   │   ├── history.py              # GET  /history — paginated enquiry history
│   │   └── health.py               # GET  /health — liveness check
│   ├── schemas/
│   │   ├── enquiry.py              # Pydantic model — all 29 Sales Projection fields
│   │   ├── financial.py            # Multi-currency value types + FX snapshot
│   │   ├── prediction.py           # M1–M4 combined output contract
│   │   └── override.py             # Override request and response schema
│   └── dependencies/
│       ├── db.py                   # SQLAlchemy session injection
│       └── models.py               # Loads serialised models on startup, caches in memory
│
├── nlp/
│   ├── __init__.py
│   ├── engine.py                   # Orchestrates all three layers, returns entity dict
│   ├── layer1_rules/
│   │   ├── ruler.py                # Initialises and runs spaCy EntityRuler
│   │   ├── patterns.jsonl          # All EntityRuler token/regex patterns
│   │   └── gazetteer/
│   │       ├── currency_codes.txt
│   │       ├── product_categories.txt
│   │       ├── regions.txt
│   │       ├── standards.txt
│   │       └── sales_stages.txt
│   ├── layer2_ner/
│   │   ├── ner.py                  # Runs fine-tuned spaCy model, returns spans + scores
│   │   ├── train.py                # Fine-tuning script — reads training_data/
│   │   ├── evaluate.py             # Computes per-class precision/recall on test split
│   │   └── training_data/          # .spacy binary annotation files
│   ├── layer3_api/
│   │   ├── fallback.py             # Claude API call, prompt construction, response parsing
│   │   └── examples.yaml           # Few-shot examples — must be updated per new sector
│   ├── embeddings/
│   │   └── composite.py            # Constructs and L2-normalises composite vector
│   └── shap_text_templates.yaml    # Plain-language templates for SHAP driver descriptions
│
├── models/
│   ├── m1_cost/
│   │   ├── features.py             # Feature engineering — 14 features, FX normalisation
│   │   ├── train.py                # Training script — trains 4 component models + MAPIE
│   │   ├── predict.py              # Inference — loads pkl, returns P10/P50/P90 per component
│   │   └── shift_detector.py       # Rolling MAPE monitor, writes to model_alerts table
│   ├── m2_cashflow/
│   │   ├── award_date.py           # PO / Likely Award Date conditional handler
│   │   ├── assembler.py            # Assembles milestone profiles into weekly cash flow df
│   │   ├── fx_forward.py           # Converts INR cash flow to transaction currency
│   │   ├── template_fallback.py    # Statistical template when milestone data is sparse
│   │   └── train.py                # Trains po_confirmed and likely variants separately
│   ├── m3_margin/
│   │   ├── features.py             # Feature engineering — M1 features + 4 analogue features
│   │   ├── geography_split.py      # Decomposes overall margin into India + non-India
│   │   ├── train.py                # CatBoost MultiQuantile training
│   │   └── predict.py              # Inference + SHAP computation
│   ├── m4_risk/
│   │   ├── features.py             # Feature engineering — M1 features + 3 additional
│   │   ├── train.py                # XGBoost training with SMOTE + scale_pos_weight
│   │   └── predict.py              # Inference + SHAP computation
│   └── conformal/
│       └── wrapper.py              # MAPIE wrapper utilities shared across models
│
├── retrieval/
│   ├── __init__.py
│   ├── search.py                   # Main entry point — runs FAISS search, fetches metadata
│   ├── index_manager.py            # Handles IndexFlatL2 / IndexIVFFlat selection + build
│   └── keyword_fallback.py         # SQLite FTS5 fallback when FAISS index is absent
│
├── pipeline/
│   ├── __init__.py
│   └── run.py                      # Orchestrates all 7 steps in sequence with fallback logic
│
├── dashboard/
│   ├── app.py                      # Streamlit entry point — page routing
│   ├── pages/
│   │   ├── 01_new_enquiry.py       # Input form — maps to full Sales Projection schema
│   │   ├── 02_results.py           # Output dashboard — cost, cash flow, margin, risk
│   │   ├── 03_history.py           # Paginated enquiry history with filter/sort
│   │   ├── 04_analogues.py         # View top-K similar historical projects
│   │   ├── 05_override.py          # Override form + confirmation
│   │   ├── 06_audit_log.py         # Full override and prediction audit log
│   │   └── 07_admin.py             # Model accuracy tracker, alert viewer, index rebuild
│   └── components/
│       ├── shap_display.py         # Role-gated SHAP table rendering
│       ├── cashflow_chart.py       # P10/P50/P90 band chart (Streamlit native chart)
│       ├── currency_display.py     # Dual-currency value rendering (INR + original)
│       └── role_gate.py            # Reads user role from session state, gates component
│
├── data/
│   ├── schema/
│   │   ├── sales_projection.md     # Full column-to-field mapping, all 29 template fields
│   │   └── extended_fields.md      # Cols W–AD from [1]2026 — populated in Phase 1
│   ├── ingestion/
│   │   ├── xlsx_ingestor.py        # Reads Sales Projection .xlsx, maps to canonical schema
│   │   ├── fx_validator.py         # india_share_pct cross-validation on ingestion
│   │   └── quality_flags.py        # Writes flags to data_quality_flags table
│   ├── templates/
│   │   └── milestone_templates.csv # Historical milestone timing distributions per sector
│   └── fx_curves/                  # Optional user-supplied forward rate files (CSV)
│
├── config/
│   ├── app.yaml                    # Server ports, log level, environment name
│   ├── nlp.yaml                    # Layer thresholds, few-shot example counts
│   ├── models.yaml                 # MVT thresholds, MAPE targets, wc_warning_threshold_inr
│   └── retrieval.yaml              # FAISS top-K, IndexIVFFlat threshold, rebuild schedule
│
├── scripts/
│   ├── rebuild_index.py            # Nightly FAISS index rebuild from SQLite analogues
│   ├── retrain_all.py              # Retrains all four models from current SQLite data
│   ├── evaluate_models.py          # Runs retrodiction suite, writes results to eval_results/
│   └── ingest_xlsx.py              # CLI wrapper around data/ingestion/xlsx_ingestor.py
│
├── tests/
│   ├── unit/
│   │   ├── test_nlp_layer1.py
│   │   ├── test_nlp_layer2.py
│   │   ├── test_embeddings.py
│   │   ├── test_m1_features.py
│   │   ├── test_m2_award_date.py
│   │   ├── test_fx_validator.py
│   │   └── test_india_share.py
│   ├── integration/
│   │   ├── test_pipeline_end_to_end.py
│   │   ├── test_api_analyse.py
│   │   └── test_api_override.py
│   └── retrodiction/
│       └── test_holdout_accuracy.py  # Asserts MVT targets on held-out test set
│
├── docs/
│   ├── architecture.md
│   ├── data_schema.md
│   ├── currency_policy.md
│   ├── governance.md
│   └── model_cards/
│       ├── m1_cost.md
│       ├── m2_cashflow.md
│       ├── m3_margin.md
│       └── m4_risk.md
│
├── models/                         # Serialised model artefacts (gitignored)
│   └── v1/
│       ├── m1_cost_materials.pkl
│       ├── m1_cost_labour.pkl
│       ├── m1_cost_logistics.pkl
│       ├── m1_cost_overhead.pkl
│       ├── m2_cashflow_po.pkl
│       ├── m2_cashflow_likely.pkl
│       ├── m3_margin.pkl
│       ├── m4_risk.pkl
│       ├── nlp_layer2/             # spaCy model directory
│       ├── faiss.index
│       └── faiss_metadata.pkl
│
├── data/
│   └── idss.db                     # SQLite database file (gitignored)
│
├── eval_results/                   # Retrodiction output CSVs (gitignored)
│
├── logs/                           # Application logs (gitignored)
│
├── .env                            # Secrets — gitignored
├── .env.example                    # Template — committed to repo
├── .gitignore
├── pyproject.toml
├── requirements.txt
└── README.md
```

### 7.2 File-by-File Reference

**`api/main.py`** — creates the FastAPI app instance, registers all routers, and runs two startup events: (1) load all serialised models into memory via `api/dependencies/models.py`, and (2) load the FAISS index into memory via `retrieval/index_manager.py`. Both are loaded once at startup and shared across all requests. Cold start takes approximately 8–12 seconds depending on model sizes.

**`pipeline/run.py`** — the single function `run_pipeline(enquiry: EnquirySchema) -> PredictionSchema` that executes all seven steps in sequence. Each step is wrapped in a try/except that logs the failure and calls the appropriate fallback. The function always returns a `PredictionSchema` object, never raises an exception to the caller.

**`api/dependencies/models.py`** — singleton loader. On first import, loads all `.pkl` files from `models/v{current}/` into a module-level dict. Subsequent imports reuse the cached objects. The current model version is read from `config/app.yaml` (`current_model_version`, default `"v1"`).

**`dashboard/app.py`** — Streamlit multi-page app. Reads `IDSS_USER_ROLE` from Streamlit session state (set on first load from a URL query param `?role=sales` / `?role=engineering` / `?role=management` / `?role=admin`). All role-gated components read from this session variable.

**`data/ingestion/xlsx_ingestor.py`** — reads a Sales Projection `.xlsx` file using `openpyxl`, maps each column letter to the canonical field name using the mapping table in `data/schema/sales_projection.md`, validates FX fields, computes INR totals, and writes each row to the `enquiries` table in SQLite via SQLAlchemy. Handles both the template format (29 named + linked columns) and direct rows from `[1]2026.xlsx`.

---

## 8. Database Schema

SQLite database file: `data/idss.db`. Managed by SQLAlchemy ORM with Alembic for migrations.

### Table: `enquiries`

Stores one row per submitted enquiry. Fields match the canonical schema in Section 3 exactly. Primary key: `enquiry_id` (string, format `ENQ-YYYY-NNNN`). The `project_description` column has FTS5 virtual table support for the keyword fallback search.

### Table: `predictions`

Stores one row per pipeline run. Foreign key to `enquiries.enquiry_id`.

| Column | Type | Notes |
|---|---|---|
| `prediction_id` | TEXT PK | Format `PRD-YYYY-NNNN` |
| `enquiry_id` | TEXT FK | References `enquiries.enquiry_id` |
| `created_at` | DATETIME | UTC timestamp |
| `model_version` | TEXT | e.g. `"v1"` — from `config/app.yaml` |
| `m1_cost_inr_p10` | REAL | |
| `m1_cost_inr_p50` | REAL | |
| `m1_cost_inr_p90` | REAL | |
| `m1_cost_materials_inr` | REAL | Component breakdown |
| `m1_cost_labour_inr` | REAL | |
| `m1_cost_logistics_inr` | REAL | |
| `m1_cost_overhead_inr` | REAL | |
| `m1_mape_at_inference` | REAL | Rolling MAPE at time of prediction |
| `m2_cashflow_json` | TEXT | JSON-serialised weekly cash flow DataFrame |
| `m2_wc_warning` | INTEGER | 0 or 1 |
| `m2_award_date_type` | TEXT | `"po_confirmed"` or `"likely"` |
| `m3_margin_p10` | REAL | |
| `m3_margin_p50` | REAL | |
| `m3_margin_p90` | REAL | |
| `m3_margin_india_p50` | REAL | India-specific margin |
| `m3_margin_overall_p50` | REAL | |
| `m4_loss_probability` | REAL | 0.0–1.0 |
| `m4_risk_label` | TEXT | `"Low"` / `"Medium"` / `"High"` |
| `shap_top3_json` | TEXT | JSON list of top-3 SHAP drivers with plain-language text |
| `shap_full_json` | TEXT | Full SHAP values dict — shown to Engineering and Admin only |
| `analogue_ids_json` | TEXT | JSON list of `enquiry_id` values for the top-K analogues used |
| `fallback_flags_json` | TEXT | JSON dict of which fallbacks were triggered, if any |
| `runtime_seconds` | REAL | Total pipeline execution time |

### Table: `analogues`

The historical project corpus used for similarity search and feature engineering. Populated from historical closed projects. Structure mirrors `enquiries` but adds outcome fields:

| Column | Type | Notes |
|---|---|---|
| `enquiry_id` | TEXT PK | |
| `actual_cost_inr` | REAL | Realised total cost in INR |
| `actual_margin_pct` | REAL | Realised margin percentage |
| `project_outcome` | TEXT | `"profit"` / `"loss"` / `"breakeven"` |
| `project_duration_days` | INTEGER | Actual calendar days from award to close |
| `milestone_actuals_json` | TEXT | JSON of actual milestone dates and spend |

### Table: `overrides`

| Column | Type | Notes |
|---|---|---|
| `override_id` | TEXT PK | |
| `prediction_id` | TEXT FK | |
| `user_id` | TEXT | SharePoint user identity (from URL param or session) |
| `field_overridden` | TEXT | e.g. `"m1_cost_inr_p50"` |
| `original_value` | REAL | |
| `override_value` | REAL | |
| `reason_text` | TEXT | Free-text reason — required field |
| `created_at` | DATETIME | |

### Table: `data_quality_flags`

| Column | Type | Notes |
|---|---|---|
| `flag_id` | TEXT PK | |
| `enquiry_id` | TEXT FK | |
| `flag_type` | TEXT | e.g. `"india_share_mismatch"`, `"missing_quote_date"` |
| `detail_text` | TEXT | Human-readable description |
| `created_at` | DATETIME | |
| `resolved` | INTEGER | 0 or 1 |

### Table: `model_alerts`

| Column | Type | Notes |
|---|---|---|
| `alert_id` | TEXT PK | |
| `model_name` | TEXT | e.g. `"m1_cost"` |
| `alert_type` | TEXT | e.g. `"mape_threshold_exceeded"` |
| `detail_text` | TEXT | |
| `created_at` | DATETIME | |
| `acknowledged` | INTEGER | 0 or 1 |

### Table: `fx_rates`

| Column | Type | Notes |
|---|---|---|
| `rate_id` | TEXT PK | |
| `from_currency` | TEXT | |
| `to_currency` | TEXT | Always `"INR"` |
| `rate` | REAL | |
| `snapshot_date` | DATE | |
| `source` | TEXT | `"xlsx_import"` or `"manual"` |

---

## 9. API Reference

Base URL: `http://internal-server:8000`

All endpoints return JSON. All request bodies use `application/json`. Error responses follow the schema `{"detail": "error message"}`.

### `POST /analyse`

Runs the full 7-step intelligence pipeline for one enquiry.

**Request body:** `EnquirySchema` — all fields defined in Section 3. Only `project_description` and `enquiry_date` are required at minimum; all other fields default to `null` and degrade gracefully.

**Response body:** `PredictionSchema` — all fields defined in the `predictions` table in Section 8, plus `analogues: list[AnalogueSchema]` for the top-K similar projects.

**Typical response time:** 3–8 seconds (dominated by Layer 2 NER inference and SHAP computation). Layer 3 Claude API adds 1–3 seconds when invoked.

### `GET /similar`

Returns the top-K analogues for a given enquiry without running the full model pipeline.

**Query params:** `enquiry_id` (str) or `description` (str, ad-hoc query). Returns `list[AnalogueSchema]`.

### `POST /override`

Logs an analyst override for a specific field in an existing prediction.

**Request body:** `OverrideSchema` — `prediction_id`, `field_overridden`, `original_value`, `override_value`, `reason_text`, `user_id`.

### `GET /history`

Returns a paginated list of past enquiries and their most recent predictions.

**Query params:** `page` (int, default 1), `page_size` (int, default 20), `sales_stage` (str, optional filter), `date_from` (date, optional), `date_to` (date, optional).

### `GET /health`

Returns `{"status": "ok", "model_version": "v1", "db_path": "data/idss.db", "faiss_index_size": 1234}`. Used by any monitoring or uptime check.

---

## 10. Setup and Deployment

### 10.1 Prerequisites

- Python **3.11.x** — verify with `python --version`
- Git
- ~4 GB of disk space (spaCy transformer model is ~800 MB, FAISS index grows with corpus)
- Network access to `api.anthropic.com` from the internal server (for Layer 3 fallback only — the system functions without it if the network is blocked, using Layer 1/2 only)
- The internal server must be reachable from SharePoint on ports 8000 (API) and 8501 (Streamlit). Confirm this with your IT/network team before starting setup.

### 10.2 First-Time Setup

```bash
# Clone the repository
git clone https://github.com/your-org/idss.git
cd idss

# Create and activate virtual environment
python -m venv venv

# Linux / macOS
source venv/bin/activate

# Windows
venv\Scripts\activate

# Install all dependencies
pip install -r requirements.txt

# Download spaCy transformer model (~800 MB, one-time only)
python -m spacy download en_core_web_trf

# Copy environment config and fill in your values
cp .env.example .env
```

Open `.env` and set the following:

```
ANTHROPIC_API_KEY=sk-ant-...         # Required for NLP Layer 3
DB_PATH=data/idss.db                 # Path to SQLite file
MODELS_DIR=models                    # Root directory for serialised models
CURRENT_MODEL_VERSION=v1             # Must match a subfolder in MODELS_DIR/
LOG_LEVEL=INFO                       # DEBUG, INFO, WARNING, ERROR
APP_ENV=production                   # development or production
IDSS_API_BASE_URL=http://localhost:8000   # Used by Streamlit to call FastAPI
```

```bash
# Initialise the SQLite database and run all migrations
alembic upgrade head

# Verify setup — should print {"status": "ok"}
python -c "from api.main import app; print('Import OK')"
```

### 10.3 Running the Application

Start both processes in separate terminals (or as background services — see Windows section below):

**Terminal 1 — FastAPI:**
```bash
source venv/bin/activate
uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 2 --log-level info
```

`--workers 2` runs two uvicorn worker processes. Sufficient for up to ~20 concurrent users. Increase to 4 if you have more than 20 simultaneous users.

**Terminal 2 — Streamlit:**
```bash
source venv/bin/activate
streamlit run dashboard/app.py \
  --server.port 8501 \
  --server.address 0.0.0.0 \
  --server.headless true \
  --server.enableCORS false
```

Verify both are running:
- API docs: `http://internal-server:8000/docs`
- Streamlit: `http://internal-server:8501`

### 10.4 SharePoint Embedding

1. Navigate to the SharePoint page where you want to embed IDSS
2. Edit the page → Add a web part → search for **Embed**
3. In the embed code field, enter:
   ```html
   <iframe src="http://internal-server:8501?role=sales"
           width="100%" height="900" frameborder="0">
   </iframe>
   ```
4. Adjust the `role` query parameter per user group: `sales`, `engineering`, `management`, `admin`
5. If you have separate SharePoint pages per team, create one embed per page with the appropriate role

If SharePoint blocks `http://` embeds (common in stricter Microsoft 365 tenants), you will need to put nginx in front with a self-signed certificate so the URL becomes `https://`. See Section 10.5.

### 10.5 Nginx Reverse Proxy (Optional)

Only needed if SharePoint requires HTTPS. Install nginx on the same server:

```nginx
# /etc/nginx/sites-available/idss
server {
    listen 443 ssl;
    server_name internal-server;

    ssl_certificate     /etc/nginx/ssl/idss.crt;
    ssl_certificate_key /etc/nginx/ssl/idss.key;

    # Streamlit dashboard
    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }

    # FastAPI — internal only, not exposed to SharePoint users directly
    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
    }
}
```

Generate a self-signed certificate:
```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/nginx/ssl/idss.key \
  -out /etc/nginx/ssl/idss.crt
```

After this, the SharePoint embed URL becomes `https://internal-server`.

### 10.6 Windows Server Deployment

If the internal server runs Windows Server, use NSSM (Non-Sucking Service Manager) to run both processes as Windows services so they restart on reboot:

```bat
# Download NSSM from nssm.cc, place nssm.exe in C:\tools\

# Register FastAPI as a service
C:\tools\nssm.exe install IDSS-API "C:\idss\venv\Scripts\uvicorn.exe"
C:\tools\nssm.exe set IDSS-API AppParameters "api.main:app --host 0.0.0.0 --port 8000 --workers 2"
C:\tools\nssm.exe set IDSS-API AppDirectory "C:\idss"
C:\tools\nssm.exe set IDSS-API AppEnvironmentExtra "PYTHONPATH=C:\idss"
C:\tools\nssm.exe start IDSS-API

# Register Streamlit as a service
C:\tools\nssm.exe install IDSS-Dashboard "C:\idss\venv\Scripts\streamlit.exe"
C:\tools\nssm.exe set IDSS-Dashboard AppParameters "run dashboard/app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true"
C:\tools\nssm.exe set IDSS-Dashboard AppDirectory "C:\idss"
C:\tools\nssm.exe start IDSS-Dashboard
```

---

## 11. Model Training

### 11.1 Training Data Requirements

Before training any model, the `analogues` table in SQLite must contain a minimum number of completed project records with outcome data:

| Model | Minimum Records | Required Fields |
|---|---|---|
| M1 — Cost | 80 records with `actual_cost_inr` | All 14 feature fields + `actual_cost_inr` |
| M2 — Cash Flow | 50 records with `milestone_actuals_json` | `probable_award_date`, `award_date_type`, milestone data |
| M3 — Margin | 80 records with `actual_margin_pct` | M1 features + `actual_margin_pct` |
| M4 — Loss | 60 records with `project_outcome` | M1 features + `win_probability_pct` + `project_outcome` |

If the analogue table does not meet these minimums at Phase 1, historical records must be loaded from the existing ERP or spreadsheet archive before training can begin.

### 11.2 Training Each Model

All training scripts write the output `.pkl` files to `models/v{new_version}/` where `new_version` is incremented from the current version. The previous version's files are retained.

```bash
# Train all models in sequence
python scripts/retrain_all.py --version v2

# Train individual models
python -m models.m1_cost.train --version v2 --min-records 80
python -m models.m2_cashflow.train --version v2 --min-records 50
python -m models.m3_margin.train --version v2 --min-records 80
python -m models.m4_risk.train --version v2 --min-records 60

# Fine-tune spaCy NER (Layer 2)
python -m nlp.layer2_ner.train --version v2 --epochs 20

# Evaluate all models against holdout
python scripts/evaluate_models.py --version v2
# Output written to eval_results/v2_evaluation.csv
# Prints pass/fail against MVT targets
```

### 11.3 Rebuilding the FAISS Index

The FAISS index must be rebuilt whenever new records are added to the `analogues` table:

```bash
# Manual rebuild
python scripts/rebuild_index.py --version v2

# Schedule nightly via cron (Linux)
# Add to crontab: crontab -e
0 2 * * * /home/user/idss/venv/bin/python /home/user/idss/scripts/rebuild_index.py

# Schedule nightly via Windows Task Scheduler
# Action: C:\idss\venv\Scripts\python.exe C:\idss\scripts\rebuild_index.py
```

### 11.4 Model Versioning

Model versions are simple numbered directories: `models/v1/`, `models/v2/`, etc. The active version is set in `.env` under `CURRENT_MODEL_VERSION`. To roll back to a previous version, change this value and restart the API process — no redeployment required.

Every prediction record stores the `model_version` that produced it, so historical predictions are always traceable to the exact model state that generated them.

---

## 12. Ingesting Sales Projection Data

```bash
# Full ingest from Sales Projection template + source workbook
python scripts/ingest_xlsx.py \
  --file "path/to/Sales_Projection.xlsx" \
  --source-workbook "path/to/[1]2026.xlsx" \
  --validate-fx \
  --write-db

# Dry run — validate schema and FX fields without writing anything
python scripts/ingest_xlsx.py \
  --file "path/to/Sales_Projection.xlsx" \
  --dry-run

# Ingest only new rows (skip rows where enquiry_id already exists in DB)
python scripts/ingest_xlsx.py \
  --file "path/to/Sales_Projection.xlsx" \
  --source-workbook "path/to/[1]2026.xlsx" \
  --write-db \
  --skip-existing
```

The ingestor performs the following on each row:
1. Maps all 29 column letters to canonical field names using the mapping in `data/schema/sales_projection.md`
2. Computes `total_sales_value_overall_inr` and `total_sales_value_india_inr`
3. Validates `india_share_pct` against computed value — flags if divergence > 1%
4. Resolves `probable_award_date` conditional: checks if `po_date` is present; sets `award_date_type` accordingly
5. Writes the record to the `enquiries` table
6. If the record is a closed project with outcome data, additionally writes to the `analogues` table
7. Any data quality flags are written to `data_quality_flags` table

After ingestion, run `scripts/rebuild_index.py` to include new records in the FAISS similarity search.

---

## 13. Governance

### 13.1 Fallback System

The pipeline never returns an error to the user when a fallback is available. Fallbacks are applied per step and logged in `fallback_flags_json` on the prediction record.

| Condition | Fallback | Logged Flag |
|---|---|---|
| M1/M3/M4 model inference error | Retrieval-based estimate: weighted average of top-K analogue outcomes | `"m1_fallback_retrieval"` |
| M2 milestone data sparse (< 5 analogues with milestone data) | Statistical template from `data/templates/milestone_templates.csv` | `"m2_fallback_template"` |
| Layer 2 NER confidence below threshold | Layer 1 rule-based output only — Layer 3 not called | `"nlp_l2_low_confidence"` |
| Layer 3 Claude API timeout or error | Layer 1 + Layer 2 output used as-is, with lower confidence score | `"nlp_l3_api_error"` |
| FAISS index absent or corrupted | SQLite FTS5 keyword search over `analogues.project_description` | `"faiss_fallback_fts5"` |

Fallback flags are visible in the prediction detail view in Streamlit (Engineering and Admin roles) and in the raw prediction JSON from the API.

### 13.2 Override Log

Every analyst override is a permanent record in the `overrides` table. Overrides cannot be deleted. The `reason_text` field is required — the override form in Streamlit enforces a minimum of 20 characters before submission is enabled.

Overrides feed back into the model improvement pipeline: `scripts/evaluate_models.py` includes a separate analysis of predictions that were subsequently overridden, tracking whether overrides consistently moved estimates in a particular direction (a signal of systematic model bias).

### 13.3 SHAP Explainability and Role Gating

SHAP values are computed for M3 (margin) and M4 (loss probability) on every prediction. M1 SHAP is computed on request (not by default, to keep latency under 6 seconds).

Role gating is enforced in `dashboard/components/role_gate.py`. The user role is read from Streamlit session state, set on page load from the `?role=` URL parameter. This is a soft gate — it controls display only, not data access. If your organisation requires hard access control, route users through separate SharePoint pages with role-specific embed URLs, and consider adding a server-side role check to the `/analyse` API endpoint using the `user_id` field.

| Role | SHAP Display | Override Access | Audit Log | Admin Panel |
|---|---|---|---|---|
| `sales` | Low / Medium / High label only | Own overrides | No | No |
| `engineering` | Full SHAP waterfall, all features | Own overrides | Own overrides | No |
| `management` | Top-3 drivers, plain language | Read-only | Full log | No |
| `admin` | Full SHAP + feature values + metadata | Full access | Full log | Yes |

### 13.4 MVT Targets

| Model | Launch Threshold | 6-Month Target | Metric |
|---|---|---|---|
| M1 — Cost | MAPE < 12% | MAPE < 8% | Mean Absolute Percentage Error on holdout |
| M2 — Cash Flow | P50 within ± 2 weeks of actual award | P50 within ± 1 week | Median absolute week error |
| M3 — Margin | P50 error ≤ 8 pp | P50 error ≤ 5 pp | Absolute error in percentage points on holdout |
| M4 — Loss | AUC ≥ 0.70 | AUC ≥ 0.78 | ROC-AUC on holdout |

Models that fall below their launch threshold during production monitoring trigger a `model_alert` record in SQLite and display a warning banner in the Streamlit admin panel. They do not automatically stop serving predictions — this is a deliberate choice to maintain continuity. The alert is a prompt for the admin to retrain, not an automatic shutdown.

### 13.5 Data Quality Flags

The following conditions trigger a data quality flag on ingestion or on prediction:

| Flag Type | Condition |
|---|---|
| `india_share_mismatch` | Computed India share differs from stored `india_share_pct` by > 1 pp |
| `missing_quote_date` | `quote_date` is null — reduces M2 date feature quality |
| `missing_decision_date` | `expected_decision_date` is null |
| `fx_rate_zero` | `fx_rate_overall` or `fx_rate_india` is 0 or null |
| `award_date_unresolvable` | Neither `po_date` nor `likely_award_date` can be derived from col AC |
| `win_prob_out_of_range` | `win_probability_pct` is outside 0–100 |
| `negative_quoted_value` | `quoted_value` is negative |

Flagged records proceed through the pipeline with their flag attached. The admin panel shows all unresolved flags with the option to mark them resolved after manual correction.

---

## 14. Roadmap

| Phase | Weeks | Key Deliverables |
|---|---|---|
| **1 — Data Foundation** | W1 | Full Sales Projection schema mapping; cols W–AD discovery from `[1]2026.xlsx`; SQLite setup with all tables and Alembic migrations; FX validator and India Share % cross-check; xlsx ingestor for both template and source workbook formats; data quality flag system; spaCy EntityRuler patterns and gazetteer files for 16 entity classes; security review of internal server configuration |
| **2 — NLP Core** | W2–3 | Layer 1 EntityRuler tested end-to-end on 50 sample descriptions; Layer 2 spaCy transformer fine-tuned on annotated project descriptions (target: ≥ 0.75 F1 per class); Layer 3 Claude API fallback with few-shot examples validated; composite embedding construction (text + product + sector + geography); FAISS index built and loaded on API startup; `/similar` endpoint live; keyword FTS5 fallback tested |
| **3 — Cost Model M1** | W4 | Feature engineering pipeline for all 14 features including FX normalisation and `india_share_pct`; XGBoost trained per cost component on historical analogues; MAPIE conformal prediction wrapping each component model; M1 retrodiction report passing MAPE < 12% threshold; structural shift detector operational; `/analyse` endpoint returning M1 outputs; MLflow-free versioning in `models/v1/` |
| **4 — Cash Flow M2** | W5 | `award_date.py` conditional handler tested on all edge cases (null PO, null likely date, both present); AFT model trained separately on PO-confirmed and likely-award subsets; model selection (Weibull vs LogNormal) per milestone type via AIC/BIC; spend profile assembler producing weekly DataFrame; FX forward rate module; working capital warning flag; M2 retrodiction report; M2 output added to `/analyse` response |
| **5+6 — Margin, Risk, Dashboard** | W6 | CatBoost MultiQuantile trained for M3; geography split (India vs overall) implemented and validated; M3 SHAP computed and role-gated display implemented in Streamlit; M4 XGBoost trained with SMOTE + `win_probability_pct` as input feature; M4 SHAP computed and plain-language templates written; all four models integrated into `pipeline/run.py`; Streamlit dashboard live with all pages (input form, results, history, analogues, override, audit log, admin); dual-currency display in all monetary outputs; SharePoint iframe embed tested |
| **7 — Integration and Hardening** | W7 | xlsx ingestor handling both Sales Projection template and `[1]2026.xlsx` source format; cols W–AD integrated into schema after Phase 1 discovery; nightly FAISS index rebuild scheduled; all data quality flags operational; end-to-end integration tests passing; load test at 20 concurrent users; security review of API endpoints; user acceptance testing with sales and engineering teams (× 2 sessions); override log tested by management; NSSM service configuration on Windows Server |
| **8 — Launch and Stabilisation** | W8 | Both services running as NSSM services on internal VM; nginx HTTPS reverse proxy configured if required; SharePoint embed pages live per role; onboarding sessions for sales, engineering, and management; 5-day stabilisation period with admin monitoring model alerts and data quality flags daily; any MVT threshold failures addressed before end of stabilisation |

**Target launch date: 28 April 2026**

**Post-launch (Phase 9 — not in scope for v1):**
- Automatic FX rate fetching from configurable API source
- Power Automate webhook trigger from SharePoint List new-item event
- PostgreSQL migration if SQLite concurrency becomes a bottleneck
- Active learning loop: high-uncertainty predictions flagged for human annotation and routed back into NLP fine-tuning pipeline

---

## 15. Configuration Reference

All configuration is in `config/`. No configuration is hardcoded in application code.

### `config/app.yaml`
```yaml
api_port: 8000
dashboard_port: 8501
log_level: INFO                     # DEBUG | INFO | WARNING | ERROR
app_env: production                 # development | production
current_model_version: v1           # Must match a subfolder in models/
db_path: data/idss.db
models_dir: models
log_dir: logs
```

### `config/nlp.yaml`
```yaml
layer2_confidence_threshold: 0.72   # Below this, Layer 3 is invoked
layer3_max_retries: 2               # Retry attempts for Claude API
layer3_timeout_seconds: 10          # Timeout before falling back to L1+L2 only
few_shot_example_count: 6           # Number of examples sent to Claude API
embedding_model: all-MiniLM-L6-v2
embedding_dim: 384
```

### `config/models.yaml`
```yaml
faiss_top_k: 10                     # Number of analogues retrieved per query
min_milestone_records: 5            # Below this, M2 uses template fallback
wc_warning_threshold_inr: -5000000  # Working capital warning level
loss_threshold_pct: 5               # Cost overrun % that defines a loss project
m1_mape_alert_multiplier: 1.5       # Rolling MAPE / launch MAPE ratio that triggers alert
mvt_targets:
  m1_mape_launch: 0.12
  m1_mape_6month: 0.08
  m3_margin_error_launch: 8.0       # percentage points
  m3_margin_error_6month: 5.0
  m4_auc_launch: 0.70
  m4_auc_6month: 0.78
```

### `config/retrieval.yaml`
```yaml
faiss_top_k: 10
ivf_threshold: 10000                # Switch from IndexFlatL2 to IndexIVFFlat above this
ivf_nlist: 100
rebuild_schedule: "0 2 * * *"      # Cron expression for nightly rebuild
```

### `.env.example`
```
ANTHROPIC_API_KEY=                  # Required for NLP Layer 3
DB_PATH=data/idss.db
MODELS_DIR=models
CURRENT_MODEL_VERSION=v1
LOG_LEVEL=INFO
APP_ENV=production
IDSS_API_BASE_URL=http://localhost:8000
```

---

## 16. Known Limitations

**SQLite concurrency.** SQLite uses file-level locking. Under normal internal usage (< 20 concurrent users), this is not a problem. If the organisation scales to 50+ simultaneous users running analyses, write contention on the `predictions` table will cause latency. The fix is a straight migration to PostgreSQL — SQLAlchemy's ORM makes this a one-line change in `config/app.yaml` plus a connection string update in `.env`. No application code changes are required.

**FAISS index size.** `IndexFlatL2` performs exact search and scales well to ~50,000 vectors. Above this, it becomes slow (> 1 second per query). `index_manager.py` automatically switches to `IndexIVFFlat` above the threshold in `config/retrieval.yaml`, which trades a small accuracy loss for much faster search. At typical industrial company project volumes (hundreds to low thousands of historical projects), this limit will not be reached in v1.

**Model cold start.** The FastAPI process loads all four serialised models and the FAISS index into memory on startup. This takes 8–12 seconds. During this window, the `/health` endpoint returns `503`. Streamlit shows a loading state. This is acceptable for an internal tool where restarts are planned.

**No automatic FX rate fetching.** FX rates must be supplied in the Sales Projection xlsx or entered manually. There is no live rate feed in v1. Stale rates on historical records are acceptable (and intentional — see Section 5). For new ad-hoc enquiries in Streamlit, the user must enter current rates manually.

**Role gating is display-only.** The `?role=` URL parameter controls what is shown in the Streamlit UI but does not enforce server-side data access control. All API endpoints return full prediction data to any caller. If your security requirements mandate hard access control, add a middleware layer to the FastAPI app that validates a user identity token against a role map before returning sensitive fields (full SHAP values, raw model outputs).

**Layer 3 fallback requires internet access.** If the internal server cannot reach `api.anthropic.com`, Layer 3 is automatically skipped. The NLP engine continues to function using Layers 1 and 2 only, with a `"nlp_l3_api_error"` fallback flag on affected predictions. This is not a failure — it is a graceful degradation.

---

## 17. Contributing

1. Fork the repository and create a feature branch from `main`. Branch naming: `feature/short-description` or `fix/short-description`.
2. Run `pre-commit install` after cloning. All commits are checked against `ruff` (linting), `black` (formatting), and `mypy` (type checking). The pre-commit config is in `.pre-commit-config.yaml`.
3. Write tests for any new functionality. The minimum bar is:
   - Unit test for any new function in `nlp/`, `models/`, or `data/ingestion/`
   - Integration test for any new or modified API endpoint
   - Retrodiction test coverage is required for any change to model training code — attach the output of `scripts/evaluate_models.py` to the pull request showing holdout performance before and after the change
4. Update `docs/model_cards/` if you change the feature set, algorithm, or training procedure of any model
5. Update `data/schema/sales_projection.md` if you change any field mapping
6. Open a pull request against `main` with a description covering: what changed, why it changed, and what tests were added or updated

---

## 18. License

MIT License — see [LICENSE](LICENSE) for details.
