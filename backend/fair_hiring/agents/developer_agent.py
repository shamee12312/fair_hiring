"""
Developer Agent for Fair Hiring Network.

Represents a developer/candidate in the hiring network who can:
- Submit their skills for verification
- Request credential verification from verifier agents
- Receive and store verified credentials
- Apply to job openings
"""

import logging
from datetime import datetime
from typing import Any, Optional

from ..schemas.credentials import SkillCredential, SkillProfile, VerifiableCredential
from ..schemas.messages import (
    MessageEnvelope,
    MessageType,
    create_candidate_profile_envelope,
    create_credential_request_envelope,
    parse_payload_to_model,
)
from ..schemas.jobs import JobPosting
from ..utils.langchain_utils import extract_skills_from_text
from .base_agent import BaseFairAgent


logger = logging.getLogger(__name__)


class DeveloperAgent(BaseFairAgent):
    """
    Developer agent for the Fair Hiring Network.
    
    Handles skill submission, credential verification, and job applications.
    """
    
    # Default capabilities for developer agents
    DEFAULT_CAPABILITIES = [
        "fair_hiring_candidate",
        "developer_profile",
        "skills_credential",
    ]
    
    def __init__(
        self,
        registry_url: str,
        mqtt_broker_url: str,
        identity_credential_path: str,
        secret_seed: str,
        name: str = "FairHiring_DeveloperAgent",
        capabilities: Optional[list[str]] = None,
        **kwargs,
    ) -> None:
        """
        Initialize the developer agent.
        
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
        
        # Storage for received credentials
        self._credentials: dict[str, VerifiableCredential] = {}
        
        # Storage for current skill profile
        self._current_profile: Optional[SkillProfile] = None
        
        # Storage for pending credential requests
        self._pending_requests: dict[str, SkillCredential] = {}
        
        # Storage for job applications
        self._job_applications: dict[str, dict] = {}
        
        logger.info(f"DeveloperAgent initialized: {self.name}")
    
    def submit_skills_free_text(self, text: str) -> SkillProfile:
        """
        Submit skills as free-form text and extract structured profile.
        
        Uses LangChain/LLM to extract skills, experience, and role
        from natural language text.
        
        Args:
            text: Free-form text describing the developer's skills
            
        Returns:
            Extracted SkillProfile
        """
        logger.info(f"Extracting skills from free text for {self.did}")
        
        try:
            profile = extract_skills_from_text(text)
            self._current_profile = profile
            
            logger.info(
                f"Extracted profile: {len(profile.skills)} skills, "
                f"{profile.years_experience} years experience"
            )
            
            return profile
            
        except Exception as e:
            logger.error(f"Failed to extract skills from text: {e}")
            # Return a minimal profile on error
            profile = SkillProfile(
                skills=["Unknown"],
                years_experience=None,
                primary_role=None,
            )
            self._current_profile = profile
            return profile
    
    def create_skill_credential(
        self,
        profile: Optional[SkillProfile] = None,
        source: str = "self_reported",
    ) -> SkillCredential:
        """
        Create a skill credential from a profile.
        
        Args:
            profile: The skill profile (uses current if not provided)
            source: Source of the skill claims
            
        Returns:
            A new SkillCredential
        """
        if profile is None:
            if self._current_profile is None:
                raise ValueError("No profile available. Call submit_skills_free_text first.")
            profile = self._current_profile
        
        credential = SkillCredential(
            developer_did=self.did,
            profile=profile,
            source=source,
        )
        
        return credential
    
    def request_credential_verification(
        self,
        verifier_agent_meta: dict[str, Any],
        profile: Optional[SkillProfile] = None,
    ) -> str:
        """
        Request credential verification from a verifier agent.
        
        Args:
            verifier_agent_meta: Metadata of the verifier agent
            profile: The skill profile to verify (uses current if not provided)
            
        Returns:
            The message ID of the request
        """
        skill_credential = self.create_skill_credential(profile)
        
        verifier_did = verifier_agent_meta.get("did", "")
        
        envelope = create_credential_request_envelope(
            sender_did=self.did,
            receiver_did=verifier_did,
            skill_credential=skill_credential,
        )
        
        # Store pending request
        self._pending_requests[envelope.message_id] = skill_credential
        
        # Send the message
        self.send_enveloped_message(verifier_agent_meta, envelope)
        
        logger.info(
            f"Sent credential verification request to {verifier_did}, "
            f"message_id: {envelope.message_id}"
        )
        
        return envelope.message_id
    
    def apply_to_job(
        self,
        employer_agent_meta: dict[str, Any],
        job_posting: JobPosting,
        credential: Optional[VerifiableCredential] = None,
    ) -> str:
        """
        Apply to a job posting by sharing credentials.
        
        Args:
            employer_agent_meta: Metadata of the employer agent
            job_posting: The job posting to apply to
            credential: The credential to share (uses latest if not provided)
            
        Returns:
            The message ID of the application
        """
        # Use provided credential or the most recent one
        if credential is None:
            if not self._credentials:
                raise ValueError("No verified credentials available")
            credential = list(self._credentials.values())[-1]
        
        employer_did = employer_agent_meta.get("did", "")
        
        envelope = create_candidate_profile_envelope(
            sender_did=self.did,
            receiver_did=employer_did,
            credential=credential,
            job_id=job_posting.job_id,
        )
        
        # Store job application
        self._job_applications[job_posting.job_id] = {
            "job": job_posting,
            "message_id": envelope.message_id,
            "applied_at": datetime.utcnow(),
            "credential": credential,
        }
        
        # Send the message
        self.send_enveloped_message(employer_agent_meta, envelope)
        
        logger.info(
            f"Applied to job {job_posting.job_id} at {employer_did}, "
            f"message_id: {envelope.message_id}"
        )
        
        return envelope.message_id
    
    def handle_message(self, envelope: MessageEnvelope) -> None:
        """
        Handle incoming messages for the developer agent.
        
        Args:
            envelope: The received message envelope
        """
        logger.info(
            f"DeveloperAgent received {envelope.message_type.value} "
            f"from {envelope.sender_did}"
        )
        
        if envelope.message_type == MessageType.CREDENTIAL_ISSUED:
            self._handle_credential_issued(envelope)
        elif envelope.message_type == MessageType.JOB_OPENING:
            self._handle_job_opening(envelope)
        elif envelope.message_type == MessageType.MATCHING_RESULT:
            self._handle_matching_result(envelope)
        else:
            logger.warning(
                f"Unhandled message type: {envelope.message_type.value}"
            )
    
    def _handle_credential_issued(self, envelope: MessageEnvelope) -> None:
        """Handle a credential issued message."""
        try:
            credential = parse_payload_to_model(
                MessageType.CREDENTIAL_ISSUED,
                envelope.payload,
            )
            
            if not isinstance(credential, VerifiableCredential):
                logger.error("Invalid credential payload")
                return
            
            # Store the credential
            self._credentials[credential.credential_id] = credential
            
            # Remove from pending if correlated
            if envelope.correlation_id and envelope.correlation_id in self._pending_requests:
                del self._pending_requests[envelope.correlation_id]
            
            logger.info(
                f"Received verified credential: {credential.credential_id} "
                f"from issuer {credential.issuer_did}"
            )
            
        except Exception as e:
            logger.error(f"Failed to handle credential_issued: {e}")
    
    def _handle_job_opening(self, envelope: MessageEnvelope) -> None:
        """Handle a job opening broadcast."""
        try:
            job = parse_payload_to_model(
                MessageType.JOB_OPENING,
                envelope.payload,
            )
            
            if not isinstance(job, JobPosting):
                logger.error("Invalid job posting payload")
                return
            
            logger.info(
                f"Received job opening: {job.title} ({job.job_id}) "
                f"from {job.employer_did}"
            )
            
            # In a real implementation, this could trigger auto-application
            # or notification to the developer
            
        except Exception as e:
            logger.error(f"Failed to handle job_opening: {e}")
    
    def _handle_matching_result(self, envelope: MessageEnvelope) -> None:
        """Handle matching result notification."""
        try:
            # Just log for now - in real implementation would update UI
            logger.info(f"Received matching result from {envelope.sender_did}")
        except Exception as e:
            logger.error(f"Failed to handle matching_result: {e}")
    
    # ─────────────────────────────────────────────────────────────────────────
    # Accessors
    # ─────────────────────────────────────────────────────────────────────────
    
    def get_credentials(self) -> list[VerifiableCredential]:
        """Get all verified credentials."""
        return list(self._credentials.values())
    
    def get_latest_credential(self) -> Optional[VerifiableCredential]:
        """Get the most recently issued credential."""
        if not self._credentials:
            return None
        return list(self._credentials.values())[-1]
    
    def get_current_profile(self) -> Optional[SkillProfile]:
        """Get the current skill profile."""
        return self._current_profile
    
    def get_pending_requests(self) -> list[str]:
        """Get IDs of pending credential requests."""
        return list(self._pending_requests.keys())
    
    def get_job_applications(self) -> dict[str, dict]:
        """Get all job applications."""
        return self._job_applications.copy()
