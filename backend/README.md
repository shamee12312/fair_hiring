# Fair Hiring Network

A multi-agent Fair Hiring Network implementation for the **ZYND AICKATHON** using the P3 AI Agent SDK. This system provides verifiable skill credentials, bias detection, transparent matching processes, and trust-based multi-agent collaboration.

## 🎯 Overview

The Fair Hiring Network creates a decentralized ecosystem where:
- **Developers** can submit skills and receive verifiable credentials
- **Employers** can post jobs and receive fair, unbiased candidate matches
- **Verifiers** issue cryptographically signed credentials ensuring trust
- **Matching Engine** ranks candidates fairly with bias detection
- **Audit System** maintains immutable records for transparency

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Fair Hiring Network                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐              │
│  │  Developer  │    │  Employer   │    │  Verifier   │              │
│  │    Agent    │    │    Agent    │    │    Agent    │              │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘              │
│         │                  │                  │                     │
│         └──────────┬───────┴──────────┬───────┘                     │
│                    ▼                  ▼                             │
│         ┌─────────────────────────────────────────┐                 │
│         │        P3 AI Agent SDK Layer            │                 │
│         │  • DID Identity  • MQTT Messaging       │                 │
│         │  • Agent Registry • Secure Channels     │                 │
│         └─────────────────────────────────────────┘                 │
│                           │                                         │
│         ┌─────────────────┴─────────────────┐                       │
│         ▼                                   ▼                       │
│  ┌─────────────────┐             ┌─────────────────┐                │
│  │ Matching Engine │             │  Bias Detector  │                │
│  │ • Skill Match   │             │ • Disparate     │                │
│  │ • Experience    │             │   Impact        │                │
│  │ • Role Fit      │             │ • 4/5ths Rule   │                │
│  └─────────────────┘             └─────────────────┘                │
│                    │             │                                  │
│                    └──────┬──────┘                                  │
│                           ▼                                         │
│              ┌─────────────────────┐                                │
│              │    Audit Logger     │                                │
│              │  • Hash Chain       │                                │
│              │  • Immutable Logs   │                                │
│              └─────────────────────┘                                │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## ✨ Features

### 🔐 Verifiable Credentials
- W3C-compatible credential format
- Cryptographic signatures for authenticity
- Expiration and revocation support
- Privacy-preserving verification

### 🤖 Multi-Agent System
- **DeveloperAgent**: Skill submission, credential requests, job applications
- **EmployerAgent**: Job posting, candidate management, matching requests
- **VerifierAgent**: Credential issuance, verification, trust anchoring

### ⚖️ Fair Matching
- Multi-factor scoring (skills, experience, role fit)
- Semantic similarity with embeddings
- Configurable weight parameters
- Transparent reasoning

### 🎯 Bias Detection
- Disparate Impact analysis
- EEOC 4/5ths rule compliance
- Group-based selection rate analysis
- Detailed bias reporting

### 📋 Audit Trail
- Append-only JSONL logging
- SHA-256 hash chain integrity
- Event replay capability
- Ledger-ready export

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- P3 AI Agent SDK credentials
- OpenAI API key (optional, for advanced skill extraction)

### Installation

```bash
# Clone the repository
git clone https://github.com/example/fair-hiring-network.git
cd fair-hiring-network/backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.\.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your credentials
```

### Running the API

```bash
# Start the FastAPI server
uvicorn fair_hiring.api.main:app --reload --host 0.0.0.0 --port 8000
```

Visit `http://localhost:8000/docs` for the interactive API documentation.

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=fair_hiring --cov-report=html

# Run specific test file
pytest tests/test_matching.py -v
```

## 📁 Project Structure

```
fair-hiring-network/
├── backend/
│   ├── fair_hiring/
│   │   ├── __init__.py
│   │   ├── config/
│   │   │   ├── __init__.py
│   │   │   └── settings.py          # Pydantic settings
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── credentials.py       # Credential models
│   │   │   ├── jobs.py              # Job & match models
│   │   │   ├── messages.py          # Message envelope
│   │   │   ├── fairness.py          # Bias report models
│   │   │   └── audit.py             # Audit event models
│   │   ├── agents/
│   │   │   ├── __init__.py
│   │   │   ├── base_agent.py        # Base P3 wrapper
│   │   │   ├── developer_agent.py   # Developer logic
│   │   │   ├── employer_agent.py    # Employer logic
│   │   │   └── verifier_agent.py    # Verifier logic
│   │   ├── matching/
│   │   │   ├── __init__.py
│   │   │   ├── engine.py            # Matching algorithm
│   │   │   └── workflow.py          # Orchestration
│   │   ├── fairness/
│   │   │   ├── __init__.py
│   │   │   └── bias_detector.py     # Disparate impact
│   │   ├── audit/
│   │   │   ├── __init__.py
│   │   │   └── logger.py            # Event logging
│   │   ├── messaging/
│   │   │   ├── __init__.py
│   │   │   └── router.py            # Message routing
│   │   ├── utils/
│   │   │   ├── __init__.py
│   │   │   └── langchain_utils.py   # LLM helpers
│   │   └── api/
│   │       ├── __init__.py
│   │       └── main.py              # FastAPI app
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_credentials.py
│   │   ├── test_agents.py
│   │   ├── test_matching.py
│   │   ├── test_fairness.py
│   │   ├── test_audit.py
│   │   └── test_end_to_end.py
│   ├── requirements.txt
│   ├── pyproject.toml
│   ├── .env.example
│   └── README.md
└── .gitignore
```

## 🔌 API Endpoints

### Developer Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/developer/skills` | Submit skills for credential creation |
| GET | `/developer/credentials` | List developer's credentials |

### Employer Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/employer/job` | Create a new job posting |
| GET | `/employer/jobs` | List employer's jobs |
| POST | `/employer/matches/{job_id}` | Run matching for a job |

### Audit Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/audit/events` | Query audit events |
| GET | `/audit/summary` | Get audit statistics |
| GET | `/audit/verify` | Verify hash chain integrity |

### Demo Endpoint
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/demo/run` | Run complete demo flow |

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `P3_REGISTRY_URL` | P3 Agent Registry URL | Required |
| `P3_MQTT_BROKER_URL` | P3 MQTT Broker URL | Required |
| `OPENAI_API_KEY` | OpenAI API key | Optional |
| `SKILL_WEIGHT` | Weight for skill matching | 0.5 |
| `EXPERIENCE_WEIGHT` | Weight for experience | 0.3 |
| `ROLE_WEIGHT` | Weight for role fit | 0.2 |
| `BIAS_THRESHOLD` | Disparate impact threshold | 0.8 |

## 🔬 How It Works

### 1. Credential Flow
```
Developer → SubmitSkills → DeveloperAgent → SkillCredential
                                    ↓
                            VerifierAgent
                                    ↓
                         VerifiableCredential (signed)
                                    ↓
                          Developer receives VC
```

### 2. Matching Flow
```
Employer → PostJob → EmployerAgent → JobPosting
                                        ↓
             Candidates apply with VerifiableCredentials
                                        ↓
                              MatchingEngine.rank()
                                        ↓
                            BiasDetector.evaluate()
                                        ↓
                    Fair ranking with bias report → Employer
```

### 3. Bias Detection
The system implements **Disparate Impact Analysis** following EEOC guidelines:

```
Disparate Impact Ratio = Selection Rate (Protected Group) / Selection Rate (Reference Group)

If DI < 0.8 (4/5ths rule), potential adverse impact is flagged.
```

## 🧪 Testing

### Unit Tests
```bash
# Test credentials
pytest tests/test_credentials.py -v

# Test agents
pytest tests/test_agents.py -v

# Test matching
pytest tests/test_matching.py -v

# Test bias detection
pytest tests/test_fairness.py -v

# Test audit logging
pytest tests/test_audit.py -v
```

### Integration Tests
```bash
pytest tests/test_end_to_end.py -v
```

## 🔒 Security Considerations

1. **Credential Security**: All credentials use cryptographic signatures
2. **Message Encryption**: P3 SDK provides end-to-end encryption
3. **Audit Integrity**: Hash chain prevents tampering
4. **Privacy**: Only necessary data shared for matching

## 🚧 Future Enhancements

- [ ] Database persistence (PostgreSQL)
- [ ] Redis caching for embeddings
- [ ] WebSocket real-time updates
- [ ] Blockchain ledger integration
- [ ] More sophisticated bias metrics
- [ ] Credential revocation registry
- [ ] Multi-party verification

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

## 📞 Support

For questions or issues, please open a GitHub issue or contact the team.

---

**Built with ❤️ for ZYND AICKATHON**
