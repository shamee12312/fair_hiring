"""
Employer Agent for Fair Hiring Network.

Represents an employer in the hiring network who can:
- Post job openings
- Receive candidate applications
- Run matching algorithms
- Request bias analysis
"""

import logging
from datetime import datetime
from typing import Any, Optional

from ..schemas.credentials import VerifiableCredential
from ..schemas.jobs import (
    CandidateMatchScore,
    JobCriteria,
    JobPosting,
    MatchingResult,
)
from ..schemas.fairness import BiasReport
from ..schemas.messages import (
    MessageEnvelope,
    MessageType,
    create_job_opening_envelope,
    parse_payload_to_model,
)
from ..schemas.audit import AuditEvent, AuditEventType
from .base_agent import BaseFairAgent


logger = logging.getLogger(__name__)


class EmployerAgent(BaseFairAgent):
    """
    Employer agent for the Fair Hiring Network.
    
    Handles job posting, candidate management, and matching workflows.
    """
    
    # Default capabilities for employer agents
    DEFAULT_CAPABILITIES = [
        "fair_hiring_employer",
        "job_poster",
        "talent_matching",
    ]
    
    def __init__(
        self,
        registry_url: str,
        mqtt_broker_url: str,
        identity_credential_path: str,
        secret_seed: str,
        name: str = "FairHiring_EmployerAgent",
        capabilities: Optional[list[str]] = None,
        **kwargs,
    ) -> None:
        """
        Initialize the employer agent.
        
        Args:
            registry_url: URL for the P3 AI Agent registry
            mqtt_broker_url: URL for the P3 MQTT broker
            identity_credential_path: Path to the identity credential file
            secret_seed: Secret seed for cryptographic operations
            name: Human-readable name for the agent
            capabilities: List of capabilities (uses defaults if not provided)
            **kwargs: Additional arguments passed to BaseFairAgent
        """
        super().__init__(
            registry_url=registry_url,
            mqtt_broker_url=mqtt_broker_url,
            identity_credential_path=identity_credential_path,
            secret_seed=secret_seed,
            capabilities=capabilities or self.DEFAULT_CAPABILITIES,
            name=name,
            **kwargs,
        )
        
        # Storage for active job postings
        self._job_postings: dict[str, JobPosting] = {}
        
        # Storage for candidate credentials per job
        self._candidates: dict[str, list[VerifiableCredential]] = {}
        
        # Storage for matching results
        self._matching_results: dict[str, MatchingResult] = {}
        
        # Storage for bias reports
        self._bias_reports: dict[str, BiasReport] = {}
        
        logger.info(f"EmployerAgent initialized: {self.name}")
    
    def create_job_posting(
        self,
        title: str,
        description: str,
        required_skills: list[str],
        minimum_years_experience: Optional[int] = None,
        preferred_roles: Optional[list[str]] = None,
        location: Optional[str] = None,
        salary_range: Optional[str] = None,
    ) -> JobPosting:
        """
        Create a new job posting.
        
        Args:
            title: Job title
            description: Detailed job description
            required_skills: List of required skills
            minimum_years_experience: Minimum years of experience
            preferred_roles: Preferred job roles
            location: Job location
            salary_range: Salary range
            
        Returns:
            A new JobPosting
        """
        criteria = JobCriteria(
            required_skills=required_skills,
            minimum_years_experience=minimum_years_experience,
            preferred_roles=preferred_roles,
        )
        
        job = JobPosting(
            employer_did=self.did,
            title=title,
            description=description,
            criteria=criteria,
            location=location,
            salary_range=salary_range,
        )
        
        return job
    
    def post_job(
        self,
        job_posting: JobPosting,
        event_logger: Optional[Any] = None,
    ) -> str:
        """
        Post a job and broadcast to potential candidates.
        
        Args:
            job_posting: The job posting to publish
            event_logger: Optional EventLogger for audit logging
            
        Returns:
            The job ID
        """
        # Store the job posting
        self._job_postings[job_posting.job_id] = job_posting
        self._candidates[job_posting.job_id] = []
        
        # Log the event
        if event_logger:
            event = event_logger.create_event(
                event_type=AuditEventType.JOB_POSTED,
                actor_did=self.did,
                payload={
                    "job_id": job_posting.job_id,
                    "title": job_posting.title,
                    "required_skills": job_posting.criteria.required_skills,
                },
            )
            event_logger.append_event(event)
        
        # Search for potential candidates
        candidate_agents = self.search_agents_by_capability(
            capability="fair_hiring_candidate",
            top_k=50,
        )
        
        # Create the job opening envelope
        envelope = create_job_opening_envelope(
            sender_did=self.did,
            job_posting=job_posting,
        )
        
        # Broadcast to candidate agents
        for agent_meta in candidate_agents:
            try:
                envelope.receiver_did = agent_meta.get("did")
                self.send_enveloped_message(agent_meta, envelope)
                logger.info(f"Sent job opening to {agent_meta.get('did')}")
            except Exception as e:
                logger.error(f"Failed to send job opening to {agent_meta.get('did')}: {e}")
        
        logger.info(
            f"Posted job {job_posting.job_id}: {job_posting.title}, "
            f"notified {len(candidate_agents)} candidates"
        )
        
        return job_posting.job_id
    
    def receive_candidate_profile(self, envelope: MessageEnvelope) -> None:
        """
        Receive and store a candidate's profile/credential.
        
        Args:
            envelope: The message envelope containing the candidate profile
        """
        try:
            # Extract job_id from payload
            job_id = envelope.payload.get("job_id")
            
            if not job_id or job_id not in self._job_postings:
                logger.warning(f"Received profile for unknown job: {job_id}")
                return
            
            # Parse the credential from payload
            credential = parse_payload_to_model(
                MessageType.CANDIDATE_PROFILE,
                envelope.payload,
            )
            
            if not isinstance(credential, VerifiableCredential):
                logger.error("Invalid credential in candidate profile")
                return
            
            # Store the candidate credential
            self._candidates[job_id].append(credential)
            
            logger.info(
                f"Received candidate profile for job {job_id} "
                f"from {credential.subject_did}"
            )
            
        except Exception as e:
            logger.error(f"Failed to receive candidate profile: {e}")
    
    def run_matching_for_job(
        self,
        job_id: str,
        matching_engine: Any,
        bias_detector: Any,
        event_logger: Optional[Any] = None,
        sensitive_attributes: Optional[dict[str, dict[str, str]]] = None,
    ) -> tuple[MatchingResult, BiasReport]:
        """
        Run the full matching workflow for a job.
        
        Args:
            job_id: ID of the job to match
            matching_engine: MatchingEngine instance for scoring
            bias_detector: BiasDetector instance for fairness analysis
            event_logger: Optional EventLogger for audit logging
            sensitive_attributes: Optional sensitive attributes for bias detection
            
        Returns:
            Tuple of (MatchingResult, BiasReport)
        """
        if job_id not in self._job_postings:
            raise ValueError(f"Unknown job ID: {job_id}")
        
        job = self._job_postings[job_id]
        credentials = self._candidates.get(job_id, [])
        
        if not credentials:
            logger.warning(f"No candidates for job {job_id}")
            # Return empty results
            matching_result = MatchingResult(job=job, candidates=[])
            bias_report = BiasReport(
                job_id=job_id,
                status="PASS",
                metrics={"selection_rate_by_group": {}},
                explanation="No candidates to analyze",
            )
            return matching_result, bias_report
        
        # Run matching
        logger.info(f"Running matching for job {job_id} with {len(credentials)} candidates")
        matching_result = matching_engine.rank_candidates(job, credentials)
        
        # Store matching result
        self._matching_results[job_id] = matching_result
        
        # Log matching event
        if event_logger:
            event = event_logger.create_event(
                event_type=AuditEventType.MATCHING_PERFORMED,
                actor_did=self.did,
                payload={
                    "job_id": job_id,
                    "candidates_count": len(credentials),
                    "top_score": matching_result.candidates[0].score if matching_result.candidates else 0,
                },
            )
            event_logger.append_event(event)
        
        # Run bias detection
        logger.info(f"Running bias detection for job {job_id}")
        bias_report = bias_detector.evaluate(
            job=job,
            candidates=matching_result.candidates,
            sensitive_attributes=sensitive_attributes,
        )
        
        # Store bias report
        self._bias_reports[job_id] = bias_report
        
        # Log bias report event
        if event_logger:
            event = event_logger.create_event(
                event_type=AuditEventType.BIAS_REPORT_GENERATED,
                actor_did=self.did,
                payload={
                    "job_id": job_id,
                    "status": bias_report.status.value if hasattr(bias_report.status, 'value') else str(bias_report.status),
                    "disparate_impact": bias_report.metrics.disparate_impact_ratio,
                },
            )
            event_logger.append_event(event)
        
        logger.info(
            f"Matching completed for job {job_id}: "
            f"bias status = {bias_report.status}"
        )
        
        return matching_result, bias_report
    
    def handle_message(self, envelope: MessageEnvelope) -> None:
        """
        Handle incoming messages for the employer agent.
        
        Args:
            envelope: The received message envelope
        """
        logger.info(
            f"EmployerAgent received {envelope.message_type.value} "
            f"from {envelope.sender_did}"
        )
        
        if envelope.message_type == MessageType.CANDIDATE_PROFILE:
            self.receive_candidate_profile(envelope)
        elif envelope.message_type == MessageType.BIAS_REPORT:
            self._handle_bias_report(envelope)
        else:
            logger.warning(
                f"Unhandled message type: {envelope.message_type.value}"
            )
    
    def _handle_bias_report(self, envelope: MessageEnvelope) -> None:
        """Handle an externally generated bias report."""
        try:
            report = parse_payload_to_model(
                MessageType.BIAS_REPORT,
                envelope.payload,
            )
            
            if isinstance(report, BiasReport):
                self._bias_reports[report.job_id] = report
                logger.info(
                    f"Received bias report for job {report.job_id}: "
                    f"status = {report.status}"
                )
        except Exception as e:
            logger.error(f"Failed to handle bias_report: {e}")
    
    # ─────────────────────────────────────────────────────────────────────────
    # Accessors
    # ─────────────────────────────────────────────────────────────────────────
    
    def get_job_posting(self, job_id: str) -> Optional[JobPosting]:
        """Get a job posting by ID."""
        return self._job_postings.get(job_id)
    
    def get_all_job_postings(self) -> list[JobPosting]:
        """Get all job postings."""
        return list(self._job_postings.values())
    
    def get_open_jobs(self) -> list[JobPosting]:
        """Get all open job postings."""
        return [job for job in self._job_postings.values() if job.is_open()]
    
    def get_candidates_for_job(self, job_id: str) -> list[VerifiableCredential]:
        """Get all candidate credentials for a job."""
        return self._candidates.get(job_id, [])
    
    def get_matching_result(self, job_id: str) -> Optional[MatchingResult]:
        """Get the matching result for a job."""
        return self._matching_results.get(job_id)
    
    def get_bias_report(self, job_id: str) -> Optional[BiasReport]:
        """Get the bias report for a job."""
        return self._bias_reports.get(job_id)
    
    def close_job(self, job_id: str) -> bool:
        """Close a job posting."""
        if job_id in self._job_postings:
            self._job_postings[job_id].status = "closed"
            return True
        return False
    
    def add_candidate_credential(
        self,
        job_id: str,
        credential: VerifiableCredential,
    ) -> bool:
        """
        Manually add a candidate credential to a job.
        
        Args:
            job_id: ID of the job
            credential: The candidate's credential
            
        Returns:
            True if successfully added
        """
        if job_id not in self._job_postings:
            return False
        
        if job_id not in self._candidates:
            self._candidates[job_id] = []
        
        self._candidates[job_id].append(credential)
        return True
