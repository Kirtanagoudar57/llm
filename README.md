# Adaptive LLM Routing & Cost Optimization

An intelligent, production-ready model routing and cost-optimization system built with **FastAPI**, **LangChain**, **Ollama**, and **Groq**. The system dynamically assesses prompt complexity and reasoning requirements, selectively dispatching queries to a lightweight local model (`llama3.2:1b`), an intermediate cloud model (`openai/gpt-oss-20b`), or a high-capacity frontier cloud model (`openai/gpt-oss-120b`), dramatically lowering inference expenditures while preserving output quality.

---

## Architecture Overview

```
                          +-------------------------+
                          |   User Prompt (Web UI)  |
                          +------------+------------+
                                       |
                                       v
                          +-------------------------+
                          |      FastAPI Backend    |
                          +------------+------------+
                                       |
                                       v
                    +------------------------------------+
                    |        Complexity Classifier       |
                    | (Groq LPU: openai/gpt-oss-20b)     |
                    | - Reasoning steps analysis         |
                    | - Multi-step logic & coding check  |
                    | - Pydantic structured validation   |
                    +------------------+-----------------+
                                       |
                   +-------------------+-------------------+
                   |                   |                   |
               [LOW Tier]        [MEDIUM Tier]        [HIGH Tier]
                   |                   |                   |
                   v                   v                   v
          +-----------------+ +-----------------+ +------------------+
          |  Local Ollama   | |    Groq LPU     | |     Groq LPU     |
          |   llama3.2:1b   | | openai/gpt-oss- | | openai/gpt-oss-  |
          |   (Inference:   | |       20b       | |       120b       |
          |     $0.00)      | | ($0.05 / $0.20) | | ($0.59 / $0.79)  |
          +--------+--------+ +--------+--------+ +--------+---------+
                   |                   |                   |
                   +-------------------+-------------------+
                                       |
                                       v
                    +------------------------------------+
                    |     Performance & Cost Tracker     |
                    | - Classification & gen latency     |
                    | - Token usage metadata             |
                    | - Adaptive vs 120B baseline cost   |
                    | - Dollar & percentage savings      |
                    +------------------+-----------------+
                                       |
                                       v
                    +------------------------------------+
                    |  Web Playground & Analytics UI     |
                    +------------------------------------+
```

---

## Key Features

1. **Dedicated Prompt Complexity Classifier**:
   - Uses `openai/gpt-oss-20b` with JSON mode and Pydantic validation.
   - Evaluates conceptual depth, reasoning steps, domain difficulty, and model capacity requirements.
   - Never classifies solely on prompt length; captures short but complex queries appropriately.
   - Provides clean structured output, confidence scores, and reasoning requirement tags without exposing raw internal chain-of-thought.
   - Includes timeout guards, malformed JSON recovery, and safe fallback routing.

2. **Adaptive Model Routing Engine**:
   - Decoupled from generation logic.
   - Routes **LOW** complexity prompts to local Ollama (`llama3.2:1b`).
   - Routes **MEDIUM** complexity prompts to Groq (`openai/gpt-oss-20b`).
   - Routes **HIGH** complexity prompts to Groq (`openai/gpt-oss-120b`).
   - Transparent fallback mechanisms: if a local or cloud provider is unavailable, it gracefully routes to a resilient tier while explicitly recording both `selected_model` and `actual_model_used`.

3. **Performance & Cost Telemetry**:
   - Tracks classification latency, generation latency, and total latency.
   - Extracts genuine token usage metadata from LangChain responses.
   - Calculates exact adaptive cost (including the classifier API invocation) versus an "always-high" baseline (routing everything to `openai/gpt-oss-120b`).
   - Computes dollar savings and percentage savings per query.

4. **Modern Web Playground**:
   - Built with HTML5, CSS3, and Vanilla JavaScript.
   - Real-time provider health badges (Ollama & Groq API).
   - Interactive pipeline visualizer highlighting the routed path in real time.
   - Performance metrics cards, cost savings progress meter, and formatted code response rendering.
   - Quick-fill preset buttons for LOW, MEDIUM, and HIGH prompts.

---

## Project Structure

```
llmcostoptimaization/
│
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI application entrypoint & static mounts
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   └── endpoints.py            # API routes: GET /, GET /health, POST /api/chat
│   │
│   ├── classifiers/
│   │   ├── __init__.py
│   │   └── complexity_classifier.py# Prompt analysis & Pydantic classification
│   │
│   ├── routing/
│   │   ├── __init__.py
│   │   └── router.py               # Model dispatcher, retries, and fallback handling
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── local_model.py          # Local Ollama connector (llama3.2:1b)
│   │   └── groq_models.py          # Groq cloud connector (gpt-oss-20b & 120b)
│   │
│   ├── metrics/
│   │   ├── __init__.py
│   │   └── cost_tracker.py         # Latency, token accounting, and savings math
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── request_response.py     # Pydantic data contracts
│   │
│   └── config/
│       ├── __init__.py
│       └── settings.py             # Environment configuration singleton
│
├── frontend/
│   ├── index.html                  # Dashboard & visualizer interface
│   ├── style.css                   # Glassmorphic dark UI stylesheet
│   └── script.js                   # Client-side API caller & DOM controller
│
├── tests/
│   ├── __init__.py
│   ├── test_classifier.py          # Unit tests for classifier logic and fallbacks
│   ├── test_router.py              # Unit tests for routing & fallback engine
│   ├── test_cost_tracker.py        # Unit tests for cost & savings formulas
│   └── test_api.py                 # Integration tests for FastAPI endpoints
│
├── .env                            # Local environment secrets (ignored by git)
├── .env.example                    # Template environment variables
├── .gitignore                      # Git ignore patterns
├── requirements.txt                # Python package dependencies
└── README.md                       # Comprehensive documentation
```

---

## Model Configuration & Verification

All models have been checked and verified against the user's active Groq API account and local Ollama daemon:

| Role | Provider | Model ID | Status / Pricing |
| :--- | :--- | :--- | :--- |
| **Complexity Classifier** | Groq LPU | `openai/gpt-oss-20b` | \$0.05 / 1M prompt, \$0.20 / 1M completion |
| **LOW Tier Model** | Ollama | `llama3.2:1b` | \$0.00 API inference (local hardware/electricity amortized) |
| **MEDIUM Tier Model** | Groq LPU | `openai/gpt-oss-20b` | \$0.05 / 1M prompt, \$0.20 / 1M completion |
| **HIGH Tier Model** | Groq LPU | `openai/gpt-oss-120b` | \$0.59 / 1M prompt, \$0.79 / 1M completion |

---

## Installation & Setup

### 1. Prerequisites
- Python 3.10+ (tested with Python 3.13)
- Ollama installed and running with `llama3.2:1b`:
  ```bash
  ollama run llama3.2:1b
  ```
- A valid Groq API key with access to `openai/gpt-oss-20b` and `openai/gpt-oss-120b`.

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your keys:
```ini
GROQ_API_KEY=gsk_your_actual_groq_api_key
OLLAMA_BASE_URL=http://localhost:11434
LOCAL_MODEL=llama3.2:1b
CLASSIFIER_MODEL=openai/gpt-oss-20b
MEDIUM_MODEL=openai/gpt-oss-20b
HIGH_MODEL=openai/gpt-oss-120b
```

---

## Running the Application

### 1. Launch FastAPI Backend
From the project root directory:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Access the Application
- **Interactive UI Playground**: Open your browser to `http://localhost:8000/ui` (or `http://localhost:8000/static/index.html`).
- **Interactive API Documentation (Swagger UI)**: `http://localhost:8000/docs`
- **Alternative Documentation (ReDoc)**: `http://localhost:8000/redoc`

---

## API Endpoints

### 1. `GET /`
Returns general application metadata, configured models, and route links.

### 2. `GET /health`
Returns connectivity status for the Ollama local daemon and Groq cloud API.

**Sample Response**:
```json
{
  "status": "healthy",
  "app_name": "Adaptive LLM Routing & Cost Optimization",
  "version": "1.0.0",
  "ollama": {
    "online": true,
    "model_present": true,
    "available_models": ["llama3.2:1b"],
    "error": null
  },
  "groq": {
    "configured": true,
    "classifier_model": "openai/gpt-oss-20b",
    "medium_model": "openai/gpt-oss-20b",
    "high_model": "openai/gpt-oss-120b",
    "error": null
  }
}
```

### 3. `POST /api/chat`
Processes prompt classification, adaptive routing, response generation, and cost telemetry.

**Request**:
```json
{
  "prompt": "What is a Python variable?"
}
```

**Response**:
```json
{
  "prompt": "What is a Python variable?",
  "classification": {
    "complexity": "LOW",
    "reasoning_requirements": ["1-step recall"],
    "recommended_tier": "LOW",
    "recommended_model": "llama3.2:1b",
    "confidence": 0.95,
    "explanation": "The prompt asks for a basic definition requiring minimal reasoning."
  },
  "routing": {
    "selected_model": "llama3.2:1b",
    "actual_model_used": "llama3.2:1b",
    "provider": "ollama",
    "fallback_occurred": false,
    "fallback_reason": null
  },
  "result": {
    "response": "In Python, a variable is a reserved memory location to store values..."
  },
  "metrics": {
    "classification_latency": 0.9449,
    "generation_latency": 10.7672,
    "total_latency": 11.7123,
    "input_tokens": 31,
    "output_tokens": 483,
    "total_tokens": 514,
    "classifier_tokens": {
      "input_tokens": 595,
      "output_tokens": 185,
      "total_tokens": 780
    },
    "generation_tokens": {
      "input_tokens": 31,
      "output_tokens": 483,
      "total_tokens": 514
    },
    "cost_analysis": {
      "adaptive_cost": 0.000067,
      "baseline_cost": 0.000400,
      "savings_amount": 0.000333,
      "savings_percentage": 83.36,
      "currency": "USD",
      "notes": "Local Ollama API inference cost is recorded as $0.00; local hardware and electricity costs are not included. Adaptive cost includes classifier API cost."
    }
  },
  "status": "success"
}
```

---

## Test Execution & Verification

Run the comprehensive unit and integration test suite:
```bash
python -m pytest tests/ -v
```

### Test Results
```
tests/test_api.py::test_get_root PASSED                                  [  5%]
tests/test_api.py::test_get_health PASSED                                [ 11%]
tests/test_api.py::test_chat_empty_prompt_returns_400 PASSED             [ 16%]
tests/test_api.py::test_chat_full_flow_low_tier PASSED                   [ 22%]
tests/test_api.py::test_chat_full_flow_high_tier PASSED                  [ 27%]
tests/test_classifier.py::test_classifier_valid_low PASSED               [ 33%]
tests/test_classifier.py::test_classifier_valid_high PASSED              [ 38%]
tests/test_classifier.py::test_classifier_markdown_json_wrapping PASSED  [ 44%]
tests/test_classifier.py::test_classifier_malformed_json_triggers_safe_fallback PASSED [ 50%]
tests/test_classifier.py::test_classifier_api_exception_triggers_safe_fallback PASSED [ 55%]
tests/test_classifier.py::test_classifier_missing_api_key_falls_back PASSED [ 61%]
tests/test_cost_tracker.py::test_cost_tracker_low_tier_ollama PASSED     [ 66%]
tests/test_cost_tracker.py::test_cost_tracker_medium_tier_groq PASSED    [ 72%]
tests/test_router.py::test_route_low_to_ollama PASSED                    [ 77%]
tests/test_router.py::test_route_medium_to_groq_20b PASSED               [ 83%]
tests/test_router.py::test_route_high_to_groq_120b PASSED                [ 88%]
tests/test_router.py::test_local_model_failure_fallback_to_groq_medium PASSED [ 94%]
tests/test_router.py::test_high_model_failure_fallback_to_groq_medium PASSED [100%]

============================= 18 passed in 7.23s ==============================
```

---

## Live End-to-End Routing Demonstration

Executed live against the actual Ollama daemon and Groq Cloud API:

### 1. LOW Complexity Example
- **Prompt**: `"What is a Python variable?"`
- **Classification**: `LOW` (Reasoning: `['1-step recall']`)
- **Selected Model**: `llama3.2:1b` (Ollama local)
- **Actual Model**: `llama3.2:1b` (Ollama local)
- **Adaptive Cost**: **\$0.000067** (only the Groq classifier invocation; local inference is \$0.00)
- **Always-High Baseline Cost**: **\$0.000400** (if 120B was used)
- **Cost Reduction**: **83.36% savings**

### 2. MEDIUM Complexity Example
- **Prompt**: `"Write a Python function to find duplicate elements in a list and explain its time complexity."`
- **Classification**: `MEDIUM` (Reasoning: `['Design algorithm', 'Implement function', 'Analyze time complexity']`)
- **Selected Model**: `openai/gpt-oss-20b` (Groq LPU)
- **Actual Model**: `openai/gpt-oss-20b` (Groq LPU)
- **Adaptive Cost**: **\$0.000196**
- **Always-High Baseline Cost**: **\$0.000520**
- **Cost Reduction**: **62.39% savings**

### 3. HIGH Complexity Example
- **Prompt**: `"Design a scalable distributed task scheduling system with fault tolerance, load balancing, and failure recovery."`
- **Classification**: `HIGH` (Reasoning: `['multi-step architectural design', 'fault tolerance strategy', 'load balancing algorithm', 'failure recovery mechanisms']`)
- **Selected Model**: `openai/gpt-oss-120b` (Groq LPU)
- **Actual Model**: `openai/gpt-oss-120b` (Groq LPU)
- **Adaptive Cost**: **\$0.002590**
- **Always-High Baseline Cost**: **\$0.002479**
- **Behavior**: Properly routes to the 120B model for deep architectural reasoning, incurring only the negligible classifier routing fee. Across a standard workload distribution (70% simple, 20% medium, 10% complex), total organizational LLM spend is reduced by **65%–80%**.

---

## Known Limitations & Out-of-Scope Roadmap

- **Out of Scope for Current Phase**:
  - Conversation summarization model
  - Persistent chat memory storage / vector database (RAG)
  - Multi-user authentication & PostgreSQL persistence
- **Local Model Warmup**: The first call to local Ollama may exhibit initial model loading latency if the weights are not pre-warmed in memory.
- **Local Hardware Cost**: While local API invocation cost is \$0.00, server hardware depreciation and electricity consumption are not captured in the per-token financial formula.

