"""
FastAPI application for Fair Hiring Network.

Provides REST API endpoints for developers, employers,
and audit log access.
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Depends, Query, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ..config.settings import AppSettings, get_settings
from ..schemas.credentials import SkillProfile, SkillCredential, VerifiableCredential
from ..schemas.jobs import JobPosting, JobCriteria, MatchingResult
from ..schemas.fairness import BiasReport
from ..schemas.audit import AuditEvent, AuditEventType
from ..agents.developer_agent import DeveloperAgent
from ..agents.employer_agent import EmployerAgent
from ..agents.verifier_agent import VerifierAgent
from ..matching.engine import MatchingEngine
from ..matching.workflow import MatchingWorkflow
from ..fairness.bias_detector import BiasDetector
from ..audit.logger import EventLogger


# ─────────────────────────────────────────────────────────────────────────────
# Logging Setup
# ─────────────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Request/Response Models
# ─────────────────────────────────────────────────────────────────────────────

class SkillSubmissionRequest(BaseModel):
    """Request model for submitting developer skills."""
    free_text: str = Field(..., description="Free-form text describing skills")
    developer_name: Optional[str] = Field(None, description="Optional developer name")


class SkillSubmissionResponse(BaseModel):
    """Response model for skill submission."""
    developer_did: str
    profile: SkillProfile
    credential: Optional[VerifiableCredential] = None
    status: str


class JobPostingRequest(BaseModel):
    """Request model for posting a job."""
    title: str = Field(..., description="Job title")
    description: str = Field(..., description="Job description")
    required_skills: list[str] = Field(..., description="Required skills")
    minimum_years_experience: Optional[int] = Field(None, ge=0)
    preferred_roles: Optional[list[str]] = None
    location: Optional[str] = None
    salary_range: Optional[str] = None


class JobPostingResponse(BaseModel):
    """Response model for job posting."""
    job_id: str
    job: JobPosting
    status: str


class MatchingResultResponse(BaseModel):
    """Response model for matching results."""
    matching_result: MatchingResult
    bias_report: BiasReport


class AuditEventsResponse(BaseModel):
    """Response model for audit events."""
    events: list[AuditEvent]
    total_count: int


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    version: str
    timestamp: datetime


# ─────────────────────────────────────────────────────────────────────────────
# Application State
# ─────────────────────────────────────────────────────────────────────────────

class AppState:
    """Application state container."""
    
    def __init__(self) -> None:
        self.settings: Optional[AppSettings] = None
        self.developer_agent: Optional[DeveloperAgent] = None
        self.employer_agent: Optional[EmployerAgent] = None
        self.verifier_agent: Optional[VerifierAgent] = None
        self.matching_engine: Optional[MatchingEngine] = None
        self.bias_detector: Optional[BiasDetector] = None
        self.matching_workflow: Optional[MatchingWorkflow] = None
        self.event_logger: Optional[EventLogger] = None
        self.initialized: bool = False


app_state = AppState()


# ─────────────────────────────────────────────────────────────────────────────
# Initialization
# ─────────────────────────────────────────────────────────────────────────────

def initialize_app_state() -> None:
    """Initialize application state with all components."""
    global app_state
    
    if app_state.initialized:
        return
    
    logger.info("Initializing Fair Hiring Network application...")
    
    # Load settings
    settings = get_settings()
    app_state.settings = settings
    
    # Initialize event logger
    app_state.event_logger = EventLogger(
        log_path=Path(settings.AUDIT_LOG_PATH),
        include_hash_chain=True,
    )
    
    # Initialize matching engine
    app_state.matching_engine = MatchingEngine(
        skill_weight=0.5,
        experience_weight=0.3,
        role_weight=0.2,
        use_embeddings=bool(settings.OPENAI_API_KEY),
    )
    
    # Initialize bias detector
    app_state.bias_detector = BiasDetector(
        disparate_impact_threshold=settings.BIAS_DISPARATE_IMPACT_THRESHOLD,
        selection_top_k=settings.BIAS_SELECTION_TOP_K,
    )
    
    # Initialize matching workflow
    app_state.matching_workflow = MatchingWorkflow(
        matching_engine=app_state.matching_engine,
        bias_detector=app_state.bias_detector,
        event_logger=app_state.event_logger,
    )
    
    # Initialize agents (with error handling for missing credentials)
    try:
        app_state.developer_agent = DeveloperAgent(
            registry_url=settings.P3_REGISTRY_URL,
            mqtt_broker_url=settings.P3_MQTT_BROKER_URL,
            identity_credential_path=settings.DEVELOPER_IDENTITY_CREDENTIAL_PATH,
            secret_seed=settings.DEVELOPER_SECRET_SEED,
            name=settings.DEVELOPER_AGENT_NAME,
            auto_reconnect=settings.AUTO_RECONNECT,
            message_history_limit=settings.MESSAGE_HISTORY_LIMIT,
        )
        logger.info(f"Developer agent initialized: {app_state.developer_agent.did}")
    except Exception as e:
        logger.warning(f"Failed to initialize developer agent: {e}")
    
    try:
        app_state.employer_agent = EmployerAgent(
            registry_url=settings.P3_REGISTRY_URL,
            mqtt_broker_url=settings.P3_MQTT_BROKER_URL,
            identity_credential_path=settings.EMPLOYER_IDENTITY_CREDENTIAL_PATH,
            secret_seed=settings.EMPLOYER_SECRET_SEED,
            name=settings.EMPLOYER_AGENT_NAME,
            auto_reconnect=settings.AUTO_RECONNECT,
            message_history_limit=settings.MESSAGE_HISTORY_LIMIT,
        )
        logger.info(f"Employer agent initialized: {app_state.employer_agent.did}")
    except Exception as e:
        logger.warning(f"Failed to initialize employer agent: {e}")
    
    try:
        app_state.verifier_agent = VerifierAgent(
            registry_url=settings.P3_REGISTRY_URL,
            mqtt_broker_url=settings.P3_MQTT_BROKER_URL,
            identity_credential_path=settings.VERIFIER_IDENTITY_CREDENTIAL_PATH,
            secret_seed=settings.VERIFIER_SECRET_SEED,
            name=settings.VERIFIER_AGENT_NAME,
            auto_reconnect=settings.AUTO_RECONNECT,
            message_history_limit=settings.MESSAGE_HISTORY_LIMIT,
        )
        logger.info(f"Verifier agent initialized: {app_state.verifier_agent.did}")
    except Exception as e:
        logger.warning(f"Failed to initialize verifier agent: {e}")
    
    app_state.initialized = True
    logger.info("Fair Hiring Network application initialized successfully")


# ─────────────────────────────────────────────────────────────────────────────
# Lifespan Management
# ─────────────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    initialize_app_state()
    yield
    # Shutdown
    logger.info("Shutting down Fair Hiring Network application...")


# ─────────────────────────────────────────────────────────────────────────────
# FastAPI Application
# ─────────────────────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    
    application = FastAPI(
        title="Fair Hiring Network API",
        description=(
            "Multi-agent fair hiring platform with verifiable credentials, "
            "bias detection, and transparent matching processes."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )
    
    # Add CORS middleware
    settings = get_settings()
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    return application


app = create_app()


# ─────────────────────────────────────────────────────────────────────────────
# Dependencies
# ─────────────────────────────────────────────────────────────────────────────

def get_developer_agent() -> DeveloperAgent:
    """Dependency to get the developer agent."""
    if app_state.developer_agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Developer agent not initialized",
        )
    return app_state.developer_agent


def get_employer_agent() -> EmployerAgent:
    """Dependency to get the employer agent."""
    if app_state.employer_agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Employer agent not initialized",
        )
    return app_state.employer_agent


def get_verifier_agent() -> VerifierAgent:
    """Dependency to get the verifier agent."""
    if app_state.verifier_agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Verifier agent not initialized",
        )
    return app_state.verifier_agent


def get_event_logger() -> EventLogger:
    """Dependency to get the event logger."""
    if app_state.event_logger is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Event logger not initialized",
        )
    return app_state.event_logger


def get_matching_workflow() -> MatchingWorkflow:
    """Dependency to get the matching workflow."""
    if app_state.matching_workflow is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Matching workflow not initialized",
        )
    return app_state.matching_workflow


# ─────────────────────────────────────────────────────────────────────────────
# Health Check Endpoint
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check() -> HealthResponse:
    """Check the health status of the API."""
    return HealthResponse(
        status="healthy" if app_state.initialized else "initializing",
        version="0.1.0",
        timestamp=datetime.utcnow(),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Developer Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@app.post(
    "/developer/skills",
    response_model=SkillSubmissionResponse,
    tags=["Developer"],
    summary="Submit skills and request verification",
)
async def submit_developer_skills(
    request: SkillSubmissionRequest,
    developer_agent: DeveloperAgent = Depends(get_developer_agent),
    verifier_agent: VerifierAgent = Depends(get_verifier_agent),
    event_logger: EventLogger = Depends(get_event_logger),
) -> SkillSubmissionResponse:
    """
    Submit developer skills as free-form text.
    
    This endpoint:
    1. Extracts skills from the provided text
    2. Creates a skill credential
    3. Requests verification from the verifier agent
    4. Returns the verified credential (in demo mode, synchronously)
    """
    try:
        # Extract skills from text
        profile = developer_agent.submit_skills_free_text(request.free_text)
        
        # Create skill credential
        skill_credential = developer_agent.create_skill_credential(
            profile=profile,
            source="self_reported",
        )
        
        # In demo mode, verify synchronously
        verifiable_credential = verifier_agent.process_credential_request_sync(
            skill_credential=skill_credential,
            event_logger=event_logger,
        )
        
        return SkillSubmissionResponse(
            developer_did=developer_agent.did,
            profile=profile,
            credential=verifiable_credential,
            status="credential_issued",
        )
        
    except Exception as e:
        logger.error(f"Failed to submit skills: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process skills: {str(e)}",
        )


@app.get(
    "/developer/matches",
    tags=["Developer"],
    summary="Get matches for a developer",
)
async def get_developer_matches(
    developer_did: Optional[str] = Query(None, description="Developer DID (uses default if not provided)"),
    developer_agent: DeveloperAgent = Depends(get_developer_agent),
) -> dict[str, Any]:
    """
    Get matching results and job applications for a developer.
    """
    did = developer_did or developer_agent.did
    
    return {
        "developer_did": did,
        "credentials": [
            cred.model_dump() for cred in developer_agent.get_credentials()
        ],
        "job_applications": developer_agent.get_job_applications(),
        "current_profile": developer_agent.get_current_profile().model_dump() if developer_agent.get_current_profile() else None,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Employer Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@app.post(
    "/employer/job",
    response_model=JobPostingResponse,
    tags=["Employer"],
    summary="Post a new job",
)
async def post_job(
    request: JobPostingRequest,
    employer_agent: EmployerAgent = Depends(get_employer_agent),
    event_logger: EventLogger = Depends(get_event_logger),
) -> JobPostingResponse:
    """
    Post a new job opening.
    
    This endpoint:
    1. Creates a job posting
    2. Broadcasts to potential candidates
    3. Logs the event to the audit log
    """
    try:
        # Create job posting
        job = employer_agent.create_job_posting(
            title=request.title,
            description=request.description,
            required_skills=request.required_skills,
            minimum_years_experience=request.minimum_years_experience,
            preferred_roles=request.preferred_roles,
            location=request.location,
            salary_range=request.salary_range,
        )
        
        # Post the job
        job_id = employer_agent.post_job(
            job_posting=job,
            event_logger=event_logger,
        )
        
        return JobPostingResponse(
            job_id=job_id,
            job=job,
            status="posted",
        )
        
    except Exception as e:
        logger.error(f"Failed to post job: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to post job: {str(e)}",
        )


@app.get(
    "/employer/jobs",
    tags=["Employer"],
    summary="Get all job postings",
)
async def get_jobs(
    status_filter: Optional[str] = Query(None, description="Filter by status (open/closed)"),
    employer_agent: EmployerAgent = Depends(get_employer_agent),
) -> list[JobPosting]:
    """Get all job postings for the employer."""
    if status_filter == "open":
        return employer_agent.get_open_jobs()
    return employer_agent.get_all_job_postings()


@app.get(
    "/employer/matches/{job_id}",
    response_model=MatchingResultResponse,
    tags=["Employer"],
    summary="Get matching results for a job",
)
async def get_job_matches(
    job_id: str,
    employer_agent: EmployerAgent = Depends(get_employer_agent),
    matching_workflow: MatchingWorkflow = Depends(get_matching_workflow),
) -> MatchingResultResponse:
    """
    Get matching results for a job.
    
    This endpoint:
    1. Collects candidate credentials
    2. Runs the matching engine
    3. Performs bias detection
    4. Returns results with fairness report
    """
    try:
        job = employer_agent.get_job_posting(job_id)
        if job is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job not found: {job_id}",
            )
        
        credentials = employer_agent.get_candidates_for_job(job_id)
        
        # Run matching workflow
        matching_result, bias_report = matching_workflow.execute(
            job=job,
            credentials=credentials,
            actor_did=employer_agent.did,
        )
        
        return MatchingResultResponse(
            matching_result=matching_result,
            bias_report=bias_report,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get matches: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get matches: {str(e)}",
        )


@app.post(
    "/employer/job/{job_id}/candidates",
    tags=["Employer"],
    summary="Add a candidate to a job",
)
async def add_candidate(
    job_id: str,
    credential: VerifiableCredential,
    employer_agent: EmployerAgent = Depends(get_employer_agent),
) -> dict[str, str]:
    """Manually add a candidate credential to a job."""
    success = employer_agent.add_candidate_credential(job_id, credential)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job not found: {job_id}",
        )
    return {"status": "added", "job_id": job_id}


# ─────────────────────────────────────────────────────────────────────────────
# Audit Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@app.get(
    "/audit/events",
    response_model=AuditEventsResponse,
    tags=["Audit"],
    summary="Get audit events",
)
async def get_audit_events(
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum events to return"),
    event_logger: EventLogger = Depends(get_event_logger),
) -> AuditEventsResponse:
    """
    Get audit events from the log.
    
    Events are returned in chronological order (oldest first).
    """
    try:
        event_type_enum = AuditEventType(event_type) if event_type else None
        events = event_logger.read_events(
            limit=limit,
            event_type=event_type_enum,
        )
        
        return AuditEventsResponse(
            events=events,
            total_count=len(events),
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid event type: {event_type}",
        )
    except Exception as e:
        logger.error(f"Failed to get audit events: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get audit events: {str(e)}",
        )


@app.get(
    "/audit/summary",
    tags=["Audit"],
    summary="Get audit log summary",
)
async def get_audit_summary(
    event_logger: EventLogger = Depends(get_event_logger),
) -> dict[str, Any]:
    """Get a summary of the audit log."""
    return event_logger.get_summary()


@app.get(
    "/audit/verify",
    tags=["Audit"],
    summary="Verify audit log integrity",
)
async def verify_audit_integrity(
    event_logger: EventLogger = Depends(get_event_logger),
) -> dict[str, Any]:
    """Verify the integrity of the audit log hash chain."""
    is_valid, error = event_logger.verify_chain_integrity()
    return {
        "is_valid": is_valid,
        "error": error,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Demo Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@app.post(
    "/demo/run",
    tags=["Demo"],
    summary="Run the full demo flow",
)
async def run_demo(
    developer_agent: DeveloperAgent = Depends(get_developer_agent),
    employer_agent: EmployerAgent = Depends(get_employer_agent),
    verifier_agent: VerifierAgent = Depends(get_verifier_agent),
    matching_workflow: MatchingWorkflow = Depends(get_matching_workflow),
    event_logger: EventLogger = Depends(get_event_logger),
) -> dict[str, Any]:
    """
    Run a complete demo of the Fair Hiring Network.
    
    This creates sample developers, posts a job, and runs matching
    with bias detection.
    """
    results = {"steps": []}
    
    # Step 1: Create developer profiles
    developer_texts = [
        "I'm a senior Python developer with 8 years of experience. "
        "Expert in FastAPI, Django, PostgreSQL, and Docker. "
        "I've led teams and worked on distributed systems.",
        
        "Full-stack developer with 3 years experience. "
        "Skills include JavaScript, React, Node.js, and MongoDB. "
        "Familiar with AWS and CI/CD pipelines.",
        
        "Data scientist with 5 years experience in machine learning. "
        "Python, TensorFlow, PyTorch, and pandas expert. "
        "Published research in NLP.",
    ]
    
    credentials = []
    for i, text in enumerate(developer_texts):
        profile = developer_agent.submit_skills_free_text(text)
        skill_cred = SkillCredential(
            developer_did=f"did:demo:developer_{i}",
            profile=profile,
            source="self_reported",
        )
        vc = verifier_agent.process_credential_request_sync(
            skill_credential=skill_cred,
            event_logger=event_logger,
        )
        credentials.append(vc)
        results["steps"].append({
            "step": f"Developer {i + 1} registered",
            "profile": profile.model_dump(),
        })
    
    # Step 2: Post a job
    job = employer_agent.create_job_posting(
        title="Senior Backend Developer",
        description=(
            "We're looking for a senior backend developer to join our team. "
            "You'll work on building scalable APIs and microservices."
        ),
        required_skills=["Python", "Fastapi", "Postgresql", "Docker"],
        minimum_years_experience=5,
        preferred_roles=["Backend Developer", "Software Engineer"],
        location="Remote",
    )
    
    employer_agent.post_job(job_posting=job, event_logger=event_logger)
    results["steps"].append({
        "step": "Job posted",
        "job": job.model_dump(),
    })
    
    # Step 3: Add candidates to job
    for vc in credentials:
        employer_agent.add_candidate_credential(job.job_id, vc)
    
    results["steps"].append({
        "step": "Candidates added",
        "count": len(credentials),
    })
    
    # Step 4: Run matching
    matching_result, bias_report = matching_workflow.execute(
        job=job,
        credentials=credentials,
        actor_did=employer_agent.did,
    )
    
    results["steps"].append({
        "step": "Matching completed",
        "top_candidates": [
            {
                "did": c.developer_did,
                "score": c.score,
                "reasoning": c.reasoning,
            }
            for c in matching_result.candidates[:3]
        ],
    })
    
    results["steps"].append({
        "step": "Bias analysis",
        "status": bias_report.status.value,
        "disparate_impact": bias_report.metrics.disparate_impact_ratio,
        "explanation": bias_report.explanation,
    })
    
    # Summary
    results["summary"] = {
        "developers_registered": len(credentials),
        "job_posted": job.job_id,
        "candidates_matched": len(matching_result.candidates),
        "top_score": matching_result.candidates[0].score if matching_result.candidates else 0,
        "fairness_status": bias_report.status.value,
    }
    
    return results
