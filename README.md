# 🤝 Fair Hiring Network

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.29+-red.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **A Multi-Agent Fair Hiring Platform with Verifiable Credentials, Bias Detection, and Transparent Matching**

Built for the **ZYND AICKATHON 2025** - Future of Work Problem Statement

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Technology Stack](#-technology-stack)
- [Project Structure](#-project-structure)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Running the Application](#-running-the-application)
- [API Documentation](#-api-documentation)
- [Frontend Guide](#-frontend-guide)
- [Demo Flow](#-demo-flow)
- [Multi-Agent System](#-multi-agent-system)
- [Bias Detection](#-bias-detection)
- [Audit System](#-audit-system)
- [Testing](#-testing)
- [Future Enhancements](#-future-enhancements)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🎯 Overview

The **Fair Hiring Network** is a revolutionary multi-agent platform that transforms the hiring process by:

1. **Eliminating Bias**: Automated bias detection using disparate impact analysis and the 4/5ths rule
2. **Verifiable Credentials**: Skills and qualifications are cryptographically verified and tamper-proof
3. **Transparent Matching**: Every hiring decision is explainable and auditable
4. **Privacy-Preserving**: Developers control their data through decentralized identities (DIDs)
5. **Multi-Agent Collaboration**: Developer, Employer, and Verifier agents work together on a decentralized network

### The Problem We Solve

Traditional hiring processes suffer from:
- **Unconscious bias** in resume screening and candidate selection
- **Unverified claims** about skills and experience
- **Opaque decision-making** that can't be audited
- **Privacy violations** where candidate data is shared without consent
- **Centralized control** by single platforms

### Our Solution

Fair Hiring Network creates a **trust-based, transparent, and fair** hiring ecosystem where:
- AI agents operate on the P3/Zynd decentralized network
- Skills are verified by trusted third-party agents
- Every matching decision includes a bias analysis
- All events are logged in an append-only, tamper-evident audit trail
- Candidates own their credentials and control access

---

## ✨ Key Features

### 🧑‍💻 For Developers

| Feature | Description |
|---------|-------------|
| **Natural Language Skill Submission** | Describe your skills in plain English - AI extracts structured data |
| **Verifiable Credentials** | Get cryptographically signed credentials for your skills |
| **DID-Based Identity** | Own your identity with decentralized identifiers |
| **Privacy Control** | Share only what you want with employers |
| **Fair Matching** | Know that bias-free algorithms are used |

### 🏢 For Employers

| Feature | Description |
|---------|-------------|
| **Smart Job Posting** | Post jobs with intelligent skill matching |
| **AI-Powered Candidate Ranking** | Semantic similarity matching, not just keyword search |
| **Bias Reports** | Automatic fairness analysis with every match |
| **Credential Verification** | Trust that candidate claims are verified |
| **Explainable Decisions** | Clear reasoning for every ranking |

### 🔍 For Auditors & Regulators

| Feature | Description |
|---------|-------------|
| **Complete Audit Trail** | Every action is logged immutably |
| **Hash Chain Integrity** | Tamper-evident logging with cryptographic chaining |
| **Bias Metrics** | Disparate impact ratios and statistical parity |
| **Compliance Ready** | Designed for EEOC 4/5ths rule compliance |

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           FAIR HIRING NETWORK                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐           │
│  │   Developer     │   │    Employer     │   │    Verifier     │           │
│  │     Agent       │   │      Agent      │   │      Agent      │           │
│  │                 │   │                 │   │                 │           │
│  │ • Submit Skills │   │ • Post Jobs     │   │ • Issue Creds   │           │
│  │ • Get Creds     │   │ • Find Matches  │   │ • Verify Claims │           │
│  │ • Apply to Jobs │   │ • Bias Reports  │   │ • Sign Proofs   │           │
│  └────────┬────────┘   └────────┬────────┘   └────────┬────────┘           │
│           │                     │                     │                     │
│           └──────────────┬──────┴──────────────┬──────┘                     │
│                          │                     │                            │
│  ┌───────────────────────▼─────────────────────▼───────────────────────┐   │
│  │                     P3 / ZYND AI NETWORK                            │   │
│  │  • DID Registry  • MQTT Messaging  • Agent Discovery  • Identity   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        CORE SERVICES                                │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌────────────┐ │   │
│  │  │  Matching   │  │    Bias     │  │   Audit     │  │   LLM      │ │   │
│  │  │   Engine    │  │  Detector   │  │   Logger    │  │  Service   │ │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         API LAYER                                   │   │
│  │                      FastAPI REST API                               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                       FRONTEND                                      │   │
│  │                   Streamlit Web App                                 │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Data Flow

```
1. Developer submits skills (free text)
         │
         ▼
2. LLM extracts structured profile ──────────────────────┐
         │                                                │
         ▼                                                │
3. Developer Agent creates SkillCredential               │
         │                                                │
         ▼                                                │
4. Verifier Agent issues VerifiableCredential ◄──────────┘
         │
         ▼
5. Employer posts job with criteria
         │
         ▼
6. Matching Engine ranks candidates
         │
         ▼
7. Bias Detector analyzes fairness
         │
         ▼
8. Results returned with explanation
         │
         ▼
9. All events logged to Audit Trail
```

---

## 🛠 Technology Stack

### Backend

| Technology | Purpose |
|------------|---------|
| **Python 3.10+** | Core programming language |
| **FastAPI** | High-performance async REST API |
| **Pydantic v2** | Data validation and serialization |
| **LangChain** | LLM orchestration for skill extraction |
| **Google Gemini** | Primary LLM provider |
| **OpenAI** | Fallback LLM provider |
| **P3 AI Agent SDK** | Decentralized agent infrastructure |

### Frontend

| Technology | Purpose |
|------------|---------|
| **Streamlit** | Rapid web UI development |
| **Requests** | API communication |

### AI/ML

| Technology | Purpose |
|------------|---------|
| **Text Embeddings** | Semantic skill matching |
| **Cosine Similarity** | Candidate-job relevance scoring |
| **Disparate Impact Analysis** | Bias detection |

### Data & Storage

| Technology | Purpose |
|------------|---------|
| **JSONL Files** | Append-only audit logs |
| **JSON** | Credential storage |
| **Hash Chains** | Audit log integrity |

---

## 📁 Project Structure

```
fair-hiring-network/
│
├── README.md                          # This file
│
├── backend/                           # FastAPI Backend
│   ├── pyproject.toml                # Python project configuration
│   ├── requirements.txt              # Python dependencies
│   ├── README.md                     # Backend documentation
│   │
│   ├── fair_hiring/                  # Main package
│   │   ├── __init__.py
│   │   │
│   │   ├── config/                   # Configuration
│   │   │   ├── __init__.py
│   │   │   └── settings.py          # Pydantic settings (env vars)
│   │   │
│   │   ├── schemas/                  # Pydantic data models
│   │   │   ├── __init__.py
│   │   │   ├── credentials.py       # SkillProfile, VerifiableCredential
│   │   │   ├── jobs.py              # JobPosting, MatchingResult
│   │   │   ├── fairness.py          # BiasReport, BiasMetrics
│   │   │   ├── audit.py             # AuditEvent
│   │   │   └── messages.py          # MessageEnvelope for agent comms
│   │   │
│   │   ├── agents/                   # Multi-Agent System
│   │   │   ├── __init__.py
│   │   │   ├── base_agent.py        # BaseFairAgent (P3AIAgent wrapper)
│   │   │   ├── developer_agent.py   # Developer agent implementation
│   │   │   ├── employer_agent.py    # Employer agent implementation
│   │   │   └── verifier_agent.py    # Verifier agent implementation
│   │   │
│   │   ├── matching/                 # Matching Engine
│   │   │   ├── __init__.py
│   │   │   ├── engine.py            # MatchingEngine (semantic matching)
│   │   │   └── workflow.py          # Orchestrated matching flow
│   │   │
│   │   ├── fairness/                 # Bias Detection
│   │   │   ├── __init__.py
│   │   │   └── bias_detector.py     # BiasDetector implementation
│   │   │
│   │   ├── messaging/                # Agent Messaging
│   │   │   ├── __init__.py
│   │   │   └── router.py            # Message routing & parsing
│   │   │
│   │   ├── audit/                    # Audit System
│   │   │   ├── __init__.py
│   │   │   └── logger.py            # EventLogger (append-only)
│   │   │
│   │   ├── api/                      # REST API
│   │   │   ├── __init__.py
│   │   │   └── main.py              # FastAPI app & endpoints
│   │   │
│   │   └── utils/                    # Utilities
│   │       ├── __init__.py
│   │       └── langchain_utils.py   # LLM & embedding helpers
│   │
│   ├── tests/                        # Test Suite
│   │   ├── __init__.py
│   │   ├── test_credentials.py      # Credential tests
│   │   ├── test_agents.py           # Agent tests
│   │   ├── test_matching.py         # Matching engine tests
│   │   ├── test_fairness.py         # Bias detector tests
│   │   ├── test_audit.py            # Audit logger tests
│   │   └── test_end_to_end.py       # Integration tests
│   │
│   ├── data/                         # Runtime data
│   │   └── audit_events.jsonl       # Audit log file
│   │
│   └── audit/                        # Audit reports (generated)
│
├── frontend/                          # Streamlit Frontend
│   ├── app.py                        # Main Streamlit application
│   ├── requirements.txt              # Frontend dependencies
│   └── README.md                     # Frontend documentation
│
└── credentials/                       # Agent Identity Credentials
    ├── developer_credential.json     # Developer agent identity
    ├── employer_credential.json      # Employer agent identity
    └── verifier_credential.json      # Verifier agent identity
```

---

## 🚀 Installation

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- Git

### Step 1: Clone the Repository

```bash
git clone https://github.com/your-org/fair-hiring-network.git
cd fair-hiring-network
```

### Step 2: Set Up Backend

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Set Up Frontend

```bash
cd ../frontend
pip install -r requirements.txt
```

### Step 4: Configure Environment

Create a `.env` file in the `backend/` directory:

```bash
cd ../backend
cp .env.example .env
```

Edit `.env` with your API keys (see Configuration section below).

---

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the `backend/` directory with the following variables:

```env
# ──────────────────────────────────────────────────────────────────────
# P3 / ZYND NETWORK CONFIGURATION
# ──────────────────────────────────────────────────────────────────────

P3_REGISTRY_URL=https://registry.p3ai.network
P3_MQTT_BROKER_URL=mqtts://mqtt.p3ai.network:8883

# ──────────────────────────────────────────────────────────────────────
# AGENT IDENTITY CREDENTIALS
# ──────────────────────────────────────────────────────────────────────

DEVELOPER_IDENTITY_CREDENTIAL_PATH=../credentials/developer_credential.json
DEVELOPER_SECRET_SEED=your_developer_secret_seed_here

EMPLOYER_IDENTITY_CREDENTIAL_PATH=../credentials/employer_credential.json
EMPLOYER_SECRET_SEED=your_employer_secret_seed_here

VERIFIER_IDENTITY_CREDENTIAL_PATH=../credentials/verifier_credential.json
VERIFIER_SECRET_SEED=your_verifier_secret_seed_here

# ──────────────────────────────────────────────────────────────────────
# LLM CONFIGURATION (at least one required)
# ──────────────────────────────────────────────────────────────────────

# Google Gemini (recommended)
GOOGLE_API_KEY=your_google_api_key_here
LLM_MODEL=gemini-1.5-flash
EMBEDDING_MODEL=text-embedding-004

# OpenAI (fallback)
# OPENAI_API_KEY=your_openai_api_key_here
# LLM_MODEL=gpt-4o-mini

# ──────────────────────────────────────────────────────────────────────
# BIAS DETECTION CONFIGURATION
# ──────────────────────────────────────────────────────────────────────

BIAS_DISPARATE_IMPACT_THRESHOLD=0.8
BIAS_SELECTION_TOP_K=5

# ──────────────────────────────────────────────────────────────────────
# AUDIT CONFIGURATION
# ──────────────────────────────────────────────────────────────────────

AUDIT_LOG_PATH=./data/audit_events.jsonl

# ──────────────────────────────────────────────────────────────────────
# API CONFIGURATION
# ──────────────────────────────────────────────────────────────────────

CORS_ORIGINS=http://localhost:8501,http://localhost:3000,*
```

### Getting API Keys

#### Google Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create a new API key
3. Add to `.env` as `GOOGLE_API_KEY`

#### OpenAI API Key (Optional)

1. Go to [OpenAI Platform](https://platform.openai.com/api-keys)
2. Create a new API key
3. Add to `.env` as `OPENAI_API_KEY`

---

## 🏃 Running the Application

### Start the Backend API

```bash
cd backend

# Run with auto-reload for development
uvicorn fair_hiring.api.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API Base URL**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Start the Frontend

In a new terminal:

```bash
cd frontend

streamlit run app.py
```

The frontend will be available at:
- **Streamlit App**: http://localhost:8501

---

## 📚 API Documentation

### API Endpoints Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/developer/skills` | Submit skills & get credential |
| `GET` | `/developer/matches` | Get developer's matches |
| `POST` | `/employer/job` | Post a new job |
| `GET` | `/employer/jobs` | Get all job postings |
| `GET` | `/employer/matches/{job_id}` | Get matches for a job |
| `POST` | `/employer/job/{job_id}/candidates` | Add candidate to job |
| `GET` | `/audit/events` | Get audit events |
| `GET` | `/audit/summary` | Get audit summary |
| `GET` | `/audit/verify` | Verify audit log integrity |
| `POST` | `/demo/run` | Run full demo flow |

### Detailed Endpoint Documentation

#### `POST /developer/skills`

Submit developer skills in natural language and receive a verified credential.

**Request Body:**
```json
{
  "free_text": "I'm a senior Python developer with 8 years of experience. Expert in FastAPI, Django, PostgreSQL, and Docker.",
  "developer_name": "John Doe"
}
```

**Response:**
```json
{
  "developer_did": "did:p3ai:abc123...",
  "profile": {
    "skills": ["Python", "FastAPI", "Django", "PostgreSQL", "Docker"],
    "years_experience": 8,
    "primary_role": "Backend Developer"
  },
  "credential": {
    "credential_id": "vc:xyz789...",
    "subject_did": "did:p3ai:abc123...",
    "issuer_did": "did:p3ai:verifier...",
    "claims": { ... },
    "verified": true,
    "issued_at": "2025-11-30T12:00:00Z",
    "signature": "mock_signature..."
  },
  "status": "credential_issued"
}
```

#### `POST /employer/job`

Post a new job opening.

**Request Body:**
```json
{
  "title": "Senior Backend Developer",
  "description": "Build scalable APIs and microservices",
  "required_skills": ["Python", "FastAPI", "PostgreSQL"],
  "minimum_years_experience": 5,
  "preferred_roles": ["Backend Developer", "Software Engineer"],
  "location": "Remote",
  "salary_range": "$120,000 - $180,000"
}
```

**Response:**
```json
{
  "job_id": "job_abc123...",
  "job": {
    "job_id": "job_abc123...",
    "employer_did": "did:p3ai:employer...",
    "title": "Senior Backend Developer",
    "criteria": { ... },
    "status": "open"
  },
  "status": "posted"
}
```

#### `GET /employer/matches/{job_id}`

Get ranked candidates with bias analysis.

**Response:**
```json
{
  "matching_result": {
    "job": { ... },
    "candidates": [
      {
        "developer_did": "did:p3ai:dev1...",
        "job_id": "job_abc123",
        "score": 0.92,
        "reasoning": "Matches Python, FastAPI, PostgreSQL. 8 years experience exceeds requirement.",
        "credential": { ... }
      }
    ]
  },
  "bias_report": {
    "job_id": "job_abc123",
    "status": "PASS",
    "metrics": {
      "disparate_impact_ratio": 0.95,
      "four_fifths_rule_satisfied": true,
      "selection_rate_by_group": {
        "Group A": 0.6,
        "Group B": 0.57
      }
    },
    "explanation": "No significant bias detected. DI ratio of 0.95 exceeds threshold."
  }
}
```

---

## 🖥 Frontend Guide

The Streamlit frontend provides an intuitive interface for all users.

### Home Page

- System overview and status
- Quick stats (API health, audit events)
- Feature highlights

### Developer Portal

1. **Submit Skills Tab**
   - Enter skills as free-form text
   - AI extracts structured profile
   - Receive verified credential instantly

2. **My Credentials Tab**
   - View issued credentials
   - See verification status

### Employer Dashboard

1. **Post Job Tab**
   - Create job posting with requirements
   - Set required skills and experience
   - Specify location and salary

2. **My Jobs Tab**
   - View all posted jobs
   - Check job status

3. **Find Matches Tab**
   - Enter job ID
   - Get ranked candidates
   - View bias analysis report
   - See fairness metrics

### Audit Log

1. **Events Tab**
   - Filter by event type
   - View event details and payloads

2. **Summary Tab**
   - Total event count
   - Events by type breakdown
   - Unique actors list

3. **Verify Integrity Tab**
   - Check hash chain validity
   - Detect tampering

### Run Demo

- Execute complete demo flow
- See step-by-step progress
- View final results with metrics

---

## 🔄 Demo Flow

The demo endpoint (`POST /demo/run`) executes a complete hiring workflow:

### Step 1: Developer Registration

Three developers with different profiles are created:

1. **Senior Python Developer** - 8 years, Python, FastAPI, Django, PostgreSQL, Docker
2. **Full-Stack Developer** - 3 years, JavaScript, React, Node.js, MongoDB
3. **Data Scientist** - 5 years, Python, TensorFlow, PyTorch, Pandas

### Step 2: Credential Issuance

Each developer receives a `VerifiableCredential` from the Verifier Agent:
- Cryptographically signed
- Contains verified skill claims
- 1-year expiration

### Step 3: Job Posting

An employer posts a "Senior Backend Developer" position:
- Required: Python, FastAPI, PostgreSQL, Docker
- Minimum: 5 years experience
- Preferred: Backend Developer, Software Engineer

### Step 4: Candidate Matching

The Matching Engine:
1. Computes skill overlap (exact + semantic)
2. Evaluates experience requirements
3. Checks role alignment
4. Generates composite scores
5. Produces explanations

### Step 5: Bias Detection

The Bias Detector:
1. Assigns synthetic demographic groups
2. Calculates selection rates per group
3. Computes disparate impact ratio
4. Checks 4/5ths rule compliance
5. Generates fairness report

### Step 6: Audit Logging

All events are logged:
- `credential_request`
- `credential_issued`
- `job_posted`
- `matching_performed`
- `bias_report_generated`

---

## 🤖 Multi-Agent System

### BaseFairAgent

The abstract base class wrapping P3AIAgent:

```python
class BaseFairAgent(ABC):
    """Base class for all Fair Hiring Network agents."""
    
    @property
    def did(self) -> str:
        """Agent's Decentralized Identifier."""
        
    def search_agents_by_capability(self, capability: str) -> list[dict]:
        """Find other agents by capability."""
        
    def send_enveloped_message(self, target: dict, envelope: MessageEnvelope):
        """Send encrypted message to another agent."""
        
    @abstractmethod
    def handle_message(self, envelope: MessageEnvelope) -> None:
        """Handle incoming message (must be implemented)."""
```

### DeveloperAgent

Capabilities: `["fair_hiring_candidate", "developer_profile", "skills_credential"]`

**Key Methods:**
- `submit_skills_free_text(text)` → Extract skills using LLM
- `create_skill_credential(profile)` → Create unsigned credential
- `request_credential_verification(verifier, profile)` → Request verification
- `apply_to_job(job_id, credential)` → Apply with credential

### EmployerAgent

Capabilities: `["fair_hiring_employer", "job_poster", "talent_matching"]`

**Key Methods:**
- `create_job_posting(...)` → Create new job
- `post_job(job, logger)` → Publish and broadcast
- `add_candidate_credential(job_id, credential)` → Add candidate
- `get_candidates_for_job(job_id)` → Get all candidates

### VerifierAgent

Capabilities: `["credential_verifier", "bias_audit"]`

**Key Methods:**
- `issue_verifiable_credential(skill_cred)` → Sign and issue
- `verify_credential(vc)` → Validate credential
- `process_credential_request_sync(skill_cred, logger)` → Full verification flow

---

## ⚖️ Bias Detection

### How It Works

The BiasDetector analyzes candidate rankings for discriminatory patterns:

1. **Group Assignment**: Candidates are assigned to demographic groups (synthetic for demo)
2. **Selection Rate Calculation**: Percentage of each group in top-K candidates
3. **Disparate Impact Ratio**: `min(rate) / max(rate)` across groups
4. **4/5ths Rule Check**: DI ratio ≥ 0.8 is considered fair (EEOC guideline)

### Bias Status Values

| Status | Condition | Meaning |
|--------|-----------|---------|
| `PASS` | DI ≥ 0.8 | No significant bias detected |
| `WARN` | 0.6 ≤ DI < 0.8 | Potential bias, review recommended |
| `FAIL` | DI < 0.6 | Significant bias, intervention required |

### Example Bias Report

```json
{
  "status": "WARN",
  "metrics": {
    "disparate_impact_ratio": 0.72,
    "four_fifths_rule_satisfied": false,
    "selection_rate_by_group": {
      "Group A": 0.75,
      "Group B": 0.54
    }
  },
  "explanation": "Potential bias detected. Group B has lower selection rate (0.54) compared to Group A (0.75). Consider reviewing criteria for unintended discrimination.",
  "affected_groups": ["Group B"]
}
```

---

## 📋 Audit System

### Append-Only Logging

The EventLogger writes events to a JSONL file that:
- Cannot be modified after writing
- Each entry includes a hash of the previous entry
- Can be verified for tampering

### Event Types

| Event Type | Description |
|------------|-------------|
| `credential_request` | Developer requested skill verification |
| `credential_issued` | Verifier issued a verified credential |
| `job_posted` | Employer posted a new job |
| `matching_performed` | Matching engine ranked candidates |
| `bias_report_generated` | Bias detector analyzed results |
| `agent_registered` | New agent registered on network |

### Hash Chain Integrity

Each event contains:
```json
{
  "event_id": "evt_abc123",
  "previous_event_hash": "sha256:def456...",
  "...": "..."
}
```

Verification checks that `hash(event[n-1]) == event[n].previous_event_hash` for all events.

---

## 🧪 Testing

### Running Tests

```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=fair_hiring --cov-report=html

# Run specific test file
pytest tests/test_fairness.py

# Run with verbose output
pytest -v
```

### Test Structure

| Test File | Coverage |
|-----------|----------|
| `test_credentials.py` | SkillProfile, VerifiableCredential creation |
| `test_agents.py` | Agent message handling, credential requests |
| `test_matching.py` | MatchingEngine scoring and ranking |
| `test_fairness.py` | BiasDetector metrics and reporting |
| `test_audit.py` | EventLogger append and read |
| `test_end_to_end.py` | Full workflow integration |

---

## 🔮 Future Enhancements

### Short Term

- [ ] Real P3/Zynd network integration (currently mocked)
- [ ] Database persistence (PostgreSQL/MongoDB)
- [ ] User authentication & authorization
- [ ] Rate limiting & security hardening

### Medium Term

- [ ] Blockchain integration for audit logs
- [ ] Multi-language support
- [ ] Advanced bias detection (intersectionality)
- [ ] Skill assessment integrations (HackerRank, etc.)

### Long Term

- [ ] Federated learning for privacy-preserving analytics
- [ ] Zero-knowledge proofs for credential verification
- [ ] Decentralized governance for network rules
- [ ] Cross-platform interoperability

---

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Code Style

- Use `black` for Python formatting
- Use `isort` for import sorting
- Follow PEP 8 guidelines
- Add type hints to all functions
- Write docstrings for public methods

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **ZYND AICKATHON 2025** - For the inspiration and problem statement
- **P3 AI Network** - For the decentralized agent infrastructure
- **LangChain** - For LLM orchestration tools
- **FastAPI** - For the excellent web framework
- **Streamlit** - For rapid UI prototyping

---

## 📞 Contact

For questions or support, please open an issue on GitHub.

---

<p align="center">
  <strong>Built with ❤️ for Fair Hiring</strong><br>
  <em>ZYND AICKATHON 2025 - Future of Work</em>
</p>
